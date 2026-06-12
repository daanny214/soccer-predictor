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

RESULTS_CSV = Path(__file__).parent / "data" / "results.csv"

SCOREBOARD = (
    "https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/"
    "scoreboard?dates=20260611-20260719&limit=200"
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


def main() -> None:
    try:
        finals = fetch_finals()
    except Exception as exc:  # noqa: BLE001 — fail-soft on any fetch problem
        print(f"WARNING: live results unavailable, continuing without overlay "
              f"({exc})", file=sys.stderr)
        return
    patched = apply(finals)
    print(f"live overlay: {len(finals)} finals from ESPN, {patched} rows patched")


if __name__ == "__main__":
    main()
