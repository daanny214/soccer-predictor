"""2026 FIFA World Cup structure: groups, hosts, knockout bracket.

Team names use the canonical spellings from the martj42 results.csv dataset
(e.g. "Czech Republic" not "Czechia", "Turkey" not "Türkiye").

Group fixtures (matches 1-72) are NOT hardcoded here — they are read from
results.csv, which carries the full 2026 schedule with dates/venues and
NA scores for unplayed matches. This module validates that what's in the
CSV matches the group structure encoded below.

Sources: FIFA / Wikipedia "2026 FIFA World Cup" + knockout-stage page
(fetched 2026-06-11, post-March-playoffs final composition).
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
RESULTS_CSV = DATA_DIR / "results.csv"

# --- Groups (final composition incl. March 2026 playoff winners) ---------

GROUPS: dict[str, list[str]] = {
    "A": ["Mexico", "South Africa", "South Korea", "Czech Republic"],
    "B": ["Canada", "Bosnia and Herzegovina", "Qatar", "Switzerland"],
    "C": ["Brazil", "Morocco", "Haiti", "Scotland"],
    "D": ["United States", "Paraguay", "Australia", "Turkey"],
    "E": ["Germany", "Curaçao", "Ivory Coast", "Ecuador"],
    "F": ["Netherlands", "Japan", "Sweden", "Tunisia"],
    "G": ["Belgium", "Egypt", "Iran", "New Zealand"],
    "H": ["Spain", "Cape Verde", "Saudi Arabia", "Uruguay"],
    "I": ["France", "Senegal", "Iraq", "Norway"],
    "J": ["Argentina", "Algeria", "Austria", "Jordan"],
    "K": ["Portugal", "DR Congo", "Uzbekistan", "Colombia"],
    "L": ["England", "Croatia", "Ghana", "Panama"],
}

TEAM_TO_GROUP: dict[str, str] = {
    team: g for g, teams in GROUPS.items() for team in teams
}

ALL_TEAMS: list[str] = sorted(TEAM_TO_GROUP)

# Host nations get a (small) home-advantage Elo boost when playing in their
# own country; all other matches are neutral.
HOSTS = {"Mexico", "United States", "Canada"}

# --- Knockout bracket -----------------------------------------------------
# Slot grammar:
#   "1A"        winner of group A
#   "2A"        runner-up of group A
#   "3:ABCDF"   a third-placed team drawn from one of groups A/B/C/D/F
#               (actual assignment depends on which 8 thirds qualify;
#               simulate.py resolves it by bipartite constraint matching)
#   "W73"       winner of knockout match 73
# Matches 73-88: Round of 32. 89-96: R16. 97-100: QF. 101-102: SF.
# 103: third-place play-off. 104: final.

ROUND_OF_32 = [
    # (match_no, date, venue_city, slot_home, slot_away)
    (73, "2026-06-28", "Inglewood", "2A", "2B"),
    (74, "2026-06-29", "Foxborough", "1E", "3:ABCDF"),
    (75, "2026-06-29", "Guadalupe", "1F", "2C"),
    (76, "2026-06-29", "Houston", "1C", "2F"),
    (77, "2026-06-30", "East Rutherford", "1I", "3:CDFGH"),
    (78, "2026-06-30", "Arlington", "2E", "2I"),
    (79, "2026-06-30", "Mexico City", "1A", "3:CEFHI"),
    (80, "2026-07-01", "Atlanta", "1L", "3:EHIJK"),
    (81, "2026-07-01", "Santa Clara", "1D", "3:BEFIJ"),
    (82, "2026-07-01", "Seattle", "1G", "3:AEHIJ"),
    (83, "2026-07-02", "Toronto", "2K", "2L"),
    (84, "2026-07-02", "Inglewood", "1H", "2J"),
    (85, "2026-07-02", "Vancouver", "1B", "3:EFGIJ"),
    (86, "2026-07-03", "Miami Gardens", "1J", "2H"),
    (87, "2026-07-03", "Kansas City", "1K", "3:DEIJL"),
    (88, "2026-07-03", "Arlington", "2D", "2G"),
]

ROUND_OF_16 = [
    (89, "2026-07-04", "Philadelphia", "W74", "W77"),
    (90, "2026-07-04", "Houston", "W73", "W75"),
    (91, "2026-07-05", "East Rutherford", "W76", "W78"),
    (92, "2026-07-05", "Mexico City", "W79", "W80"),
    (93, "2026-07-06", "Arlington", "W83", "W84"),
    (94, "2026-07-06", "Seattle", "W81", "W82"),
    (95, "2026-07-07", "Atlanta", "W86", "W88"),
    (96, "2026-07-07", "Vancouver", "W85", "W87"),
]

QUARTER_FINALS = [
    (97, "2026-07-09", "Foxborough", "W89", "W90"),
    (98, "2026-07-10", "Inglewood", "W93", "W94"),
    (99, "2026-07-11", "Miami Gardens", "W91", "W92"),
    (100, "2026-07-11", "Kansas City", "W95", "W96"),
]

SEMI_FINALS = [
    (101, "2026-07-14", "Arlington", "W97", "W98"),
    (102, "2026-07-15", "Atlanta", "W99", "W100"),
]

THIRD_PLACE = (103, "2026-07-18", "Miami Gardens", "L101", "L102")
FINAL = (104, "2026-07-19", "East Rutherford", "W101", "W102")

KNOCKOUT_ROUNDS = {
    "r32": ROUND_OF_32,
    "r16": ROUND_OF_16,
    "qf": QUARTER_FINALS,
    "sf": SEMI_FINALS,
}

# Venue city -> host country, for the host home-advantage boost in knockouts.
VENUE_COUNTRY = {
    "Mexico City": "Mexico",
    "Zapopan": "Mexico",
    "Guadalupe": "Mexico",
    "Monterrey": "Mexico",
    "Toronto": "Canada",
    "Vancouver": "Canada",
    "Inglewood": "United States",
    "Foxborough": "United States",
    "Houston": "United States",
    "East Rutherford": "United States",
    "Arlington": "United States",
    "Atlanta": "United States",
    "Santa Clara": "United States",
    "Seattle": "United States",
    "Miami Gardens": "United States",
    "Kansas City": "United States",
    "Philadelphia": "United States",
}


def load_group_fixtures(results_csv: Path = RESULTS_CSV) -> pd.DataFrame:
    """All 72 group-stage fixtures from the dataset, with group + match ids.

    Returns columns: id, match_no, date, group, home, away, home_score,
    away_score, city, country, neutral, played.
    """
    df = pd.read_csv(results_csv, parse_dates=["date"])
    wc = df[
        (df["date"] >= "2026-06-01")
        & (df["date"] < "2026-06-28")  # group stage only; knockouts appear later
        & (df["tournament"] == "FIFA World Cup")
    ].copy()

    unknown = set(wc["home_team"]) | set(wc["away_team"]) - set(TEAM_TO_GROUP)
    unknown -= set(TEAM_TO_GROUP)
    if unknown:
        raise ValueError(f"Teams in CSV not in encoded groups: {sorted(unknown)}")

    wc["group"] = wc["home_team"].map(TEAM_TO_GROUP)
    away_group = wc["away_team"].map(TEAM_TO_GROUP)
    cross = wc[wc["group"] != away_group]
    if not cross.empty:
        raise ValueError(f"Cross-group pairings found:\n{cross}")

    wc = wc.sort_values(["date", "group"]).reset_index(drop=True)
    wc["match_no"] = wc.index + 1
    wc["id"] = wc["match_no"].map(lambda n: f"M{n:02d}")
    wc["played"] = wc["home_score"].notna() & wc["away_score"].notna()
    wc = wc.rename(columns={"home_team": "home", "away_team": "away"})
    return wc[
        ["id", "match_no", "date", "group", "home", "away",
         "home_score", "away_score", "city", "country", "neutral", "played"]
    ]


def validate(results_csv: Path = RESULTS_CSV) -> dict:
    """Cross-check encoded structure against the dataset. Returns a summary."""
    fx = load_group_fixtures(results_csv)
    problems = []

    if len(fx) != 72:
        problems.append(f"expected 72 group fixtures, found {len(fx)}")

    for g, teams in GROUPS.items():
        gf = fx[fx["group"] == g]
        if len(gf) != 6:
            problems.append(f"group {g}: {len(gf)} fixtures, expected 6")
        pairs = {frozenset(p) for p in zip(gf["home"], gf["away"])}
        want = {
            frozenset({a, b})
            for i, a in enumerate(teams)
            for b in teams[i + 1:]
        }
        if pairs != want:
            problems.append(f"group {g}: pairings mismatch {pairs ^ want}")

    # every third-place candidate set references real groups
    for _, _, _, _, away in ROUND_OF_32:
        if away.startswith("3:"):
            bad = set(away[2:]) - set(GROUPS)
            if bad:
                problems.append(f"bad groups in slot {away}: {bad}")

    # each group winner/runner-up feeds exactly one R32 slot
    slots = [s for m in ROUND_OF_32 for s in (m[3], m[4]) if not s.startswith("3:")]
    want_slots = {f"{pos}{g}" for pos in "12" for g in GROUPS}
    if set(slots) != want_slots or len(slots) != len(set(slots)):
        problems.append(f"R32 winner/runner-up slots wrong: {sorted(set(slots) ^ want_slots)}")

    return {
        "fixtures": len(fx),
        "played": int(fx["played"].sum()),
        "teams": len(ALL_TEAMS),
        "problems": problems,
    }


if __name__ == "__main__":
    summary = validate()
    print(summary)
    if summary["problems"]:
        raise SystemExit(1)
    print("OK: encoded structure matches dataset.")
