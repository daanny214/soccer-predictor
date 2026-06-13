"""Overlay fresh final scores onto results.csv from ESPN's public scoreboard.

The martj42 dataset is volunteer-updated and can lag a match day behind.
This patches engine/data/results.csv in place with FULL-TIME scores for
2026 World Cup fixtures that the CSV still has as NA, so ratings, fixtures
and the simulation all see results within hours of the final whistle.

Fail-soft by design: if ESPN is unreachable or changes shape, we print a
warning and leave the CSV untouched — the pipeline still runs on martj42
data alone.
"""

import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

from fixtures_2026 import TEAM_TO_GROUP

FIFA_TEAMS = set(TEAM_TO_GROUP)

RESULTS_CSV = Path(__file__).parent / "data" / "results.csv"
KNOCKOUTS_JSON = Path(__file__).parent / "data" / "knockouts.json"
KICKOFFS_JSON = Path(__file__).parent / "data" / "kickoffs.json"

SCOREBOARD = (
    "https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/"
    "scoreboard?dates=20260611-20260719&limit=200"
)
KNOCKOUT_SCOREBOARD = (
    "https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/"
    "scoreboard?dates=20260627-20260720&limit=200"
)

FINAL_STATUSES = {
    "STATUS_FULL_TIME",
    "STATUS_FINAL",
    "STATUS_FULL_TIME_AET",
    "STATUS_FINAL_AET",
    "STATUS_FINAL_PEN",
}

# ESPN display names that differ from martj42's canonical spellings.
NAME_ALIASES = {
    "Czechia": "Czech Republic",
    "Bosnia-Herzegovina": "Bosnia and Herzegovina",
    "Türkiye": "Turkey",
    "Côte d'Ivoire": "Ivory Coast",
    "Cabo Verde": "Cape Verde",
    "Congo DR": "DR Congo",
    "USA": "United States",
    "South Korea": "South Korea",
}


def canonical(team: dict) -> str:
    name = team.get("displayName", "")
    return NAME_ALIASES.get(name, name)


def fetch_finals() -> list[dict]:
    with urllib.request.urlopen(SCOREBOARD, timeout=30) as resp:
        payload = json.load(resp)
    finals = []
    for event in payload.get("events", []):
        comp = event["competitions"][0]
        if comp["status"]["type"]["name"] not in FINAL_STATUSES:
            continue
        sides = {c["homeAway"]: c for c in comp["competitors"]}
        finals.append({
            "home": canonical(sides["home"]["team"]),
            "away": canonical(sides["away"]["team"]),
            "home_score": int(sides["home"]["score"]),
            "away_score": int(sides["away"]["score"]),
        })
    return finals


def apply(finals: list[dict], csv_path: Path = RESULTS_CSV) -> int:
    """Fill NA scores for matching 2026 WC rows. Returns rows patched."""
    # dtype=str + keep_default_na=False preserves the file byte-for-byte
    # except the cells we patch ("NA" stays literal).
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    wc = (df["tournament"] == "FIFA World Cup") & (df["date"] >= "2026-06-01")

    patched = 0
    unmatched = []
    for f in finals:
        row = wc & (df["home_team"] == f["home"]) & (df["away_team"] == f["away"])
        if not row.any():
            unmatched.append(f"{f['home']} vs {f['away']}")
            continue
        needs = row & (df["home_score"] == "NA")
        if needs.any():
            df.loc[needs, "home_score"] = str(f["home_score"])
            df.loc[needs, "away_score"] = str(f["away_score"])
            patched += int(needs.sum())

    if unmatched:
        print(f"WARNING: {len(unmatched)} ESPN results matched no CSV fixture "
              f"(name mapping?): {unmatched}", file=sys.stderr)
    if patched:
        df.to_csv(csv_path, index=False)
    return patched


def fetch_knockouts() -> list[dict]:
    """Knockout-stage matches (June 28+) from ESPN: scheduled, live, and
    finished — with the advancing team (covers extra time and penalties via
    ESPN's winner flag). Group results live in results.csv; knockouts get
    their own file because their rows don't pre-exist in the dataset."""
    with urllib.request.urlopen(KNOCKOUT_SCOREBOARD, timeout=30) as resp:
        payload = json.load(resp)
    out = []
    for event in payload.get("events", []):
        comp = event["competitions"][0]
        date = event.get("date", "")
        # last group games kick off 02:00 UTC Jun 28; first knockout 19:00 UTC
        if date < "2026-06-28T06":
            continue
        sides = {c["homeAway"]: c for c in comp.get("competitors", [])}
        if "home" not in sides or "away" not in sides:
            continue
        home = canonical(sides["home"]["team"])
        away = canonical(sides["away"]["team"])
        if home not in FIFA_TEAMS or away not in FIFA_TEAMS:
            continue  # pairing not decided yet (TBD placeholders)

        state = comp.get("status", {}).get("type", {}).get("state", "pre")
        hs = int(sides["home"].get("score") or 0)
        as_ = int(sides["away"].get("score") or 0)
        winner = None
        if state == "post":
            if sides["home"].get("winner"):
                winner = home
            elif sides["away"].get("winner"):
                winner = away
            elif hs != as_:
                winner = home if hs > as_ else away
        out.append({
            "espn_id": str(event.get("id", "")),
            "date": date,
            "city": (comp.get("venue", {}).get("address", {}) or {}).get("city", ""),
            "state": state,
            "home": home,
            "away": away,
            "home_score": hs,
            "away_score": as_,
            "winner": winner,  # the team that advanced (None until final whistle)
        })
    return out


def write_knockouts(path: Path = KNOCKOUTS_JSON) -> int:
    """Refresh knockouts.json; on fetch failure keep the previous file."""
    try:
        knockouts = fetch_knockouts()
    except Exception as exc:  # noqa: BLE001 — fail-soft
        print(f"WARNING: knockout feed unavailable, keeping previous file "
              f"({exc})", file=sys.stderr)
        return -1
    path.write_text(json.dumps(knockouts, indent=1, ensure_ascii=False))
    return len(knockouts)


def load_knockouts(path: Path = KNOCKOUTS_JSON) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text())


def _pair_key(a: str, b: str) -> str:
    """Order-independent key for a fixture (each WC pairing is unique)."""
    return "|".join(sorted((a, b)))


def write_kickoffs(path: Path = KICKOFFS_JSON) -> int:
    """Real kickoff datetimes for every 2026 WC match from ESPN, keyed by
    the team pair. The martj42 dataset is date-only, so this is the only
    source of actual kickoff times. Fail-soft: keep the previous file."""
    try:
        with urllib.request.urlopen(SCOREBOARD, timeout=30) as resp:
            payload = json.load(resp)
        kickoffs = {}
        for event in payload.get("events", []):
            comp = event["competitions"][0]
            sides = {c["homeAway"]: c for c in comp.get("competitors", [])}
            if "home" not in sides or "away" not in sides:
                continue
            home = canonical(sides["home"]["team"])
            away = canonical(sides["away"]["team"])
            date = event.get("date", "")
            if home in FIFA_TEAMS and away in FIFA_TEAMS and date:
                kickoffs[_pair_key(home, away)] = date
    except Exception as exc:  # noqa: BLE001 — fail-soft
        print(f"WARNING: kickoff feed unavailable, keeping previous file "
              f"({exc})", file=sys.stderr)
        return -1
    path.write_text(json.dumps(kickoffs, indent=1, ensure_ascii=False))
    return len(kickoffs)


def load_kickoffs(path: Path = KICKOFFS_JSON) -> dict[str, str]:
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def main() -> None:
    try:
        finals = fetch_finals()
    except Exception as exc:  # noqa: BLE001 — fail-soft on any fetch problem
        print(f"WARNING: live results unavailable, continuing without overlay "
              f"({exc})", file=sys.stderr)
        return
    patched = apply(finals)
    n_ko = write_knockouts()
    n_ko_kick = write_kickoffs()
    print(f"live overlay: {len(finals)} finals from ESPN, {patched} rows "
          f"patched, {n_ko} knockout entries, {n_ko_kick} kickoff times")


if __name__ == "__main__":
    main()
