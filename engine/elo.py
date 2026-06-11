"""Elo ratings for national teams, replayed over the full match history.

Formula (per PROJECT_SPEC.md §5.1):
    R_new = R_old + K · G · (S_actual − S_expected)
    E_A   = 1 / (1 + 10^((R_B − R_A + H) / 400))

- H: home advantage in Elo points (HOME_ADV for a true home side, 0 neutral).
- K: scaled by match importance, parsed from the tournament column.
- G: goal-difference multiplier (1 / 1.5 / (11+GD)/8).
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
RESULTS_CSV = DATA_DIR / "results.csv"

START_RATING = 1500.0
HOME_ADV = 100.0

K_WORLD_CUP = 60.0
K_CONTINENTAL = 50.0
K_QUALIFIER = 40.0
K_MINOR = 30.0
K_FRIENDLY = 20.0

_CONTINENTAL_FINALS = (
    "uefa euro",
    "copa américa",
    "copa america",
    "african cup of nations",
    "africa cup of nations",
    "afc asian cup",
    "concacaf championship",
    "gold cup",
    "oceania nations cup",
    "ofc nations cup",
    "confederations cup",
)


def k_factor(tournament: str) -> float:
    t = tournament.lower()
    if "friendly" in t:
        return K_FRIENDLY
    if t == "fifa world cup":
        return K_WORLD_CUP
    if "qualification" in t or "qualifier" in t:
        return K_QUALIFIER
    if any(name in t for name in _CONTINENTAL_FINALS):
        return K_CONTINENTAL
    return K_MINOR


def goal_multiplier(goal_diff: int) -> float:
    gd = abs(goal_diff)
    if gd <= 1:
        return 1.0
    if gd == 2:
        return 1.5
    return (11.0 + gd) / 8.0


def expected_score(r_a: float, r_b: float, h: float = 0.0) -> float:
    """P-ish win expectancy for team A given ratings and A's home bonus h."""
    return 1.0 / (1.0 + 10.0 ** ((r_b - (r_a + h)) / 400.0))


def load_results(results_csv: Path = RESULTS_CSV) -> pd.DataFrame:
    df = pd.read_csv(results_csv, parse_dates=["date"])
    df = df.dropna(subset=["home_score", "away_score"]).copy()
    df["home_score"] = df["home_score"].astype(int)
    df["away_score"] = df["away_score"].astype(int)
    return df.sort_values("date", kind="stable").reset_index(drop=True)


def replay(
    df: pd.DataFrame,
    until: str | None = None,
    collect_from: str | None = None,
    home_adv: float = HOME_ADV,
    k_scale: float = 1.0,
) -> tuple[dict[str, float], pd.DataFrame | None]:
    """Replay history chronologically, returning final ratings.

    until:        only matches strictly before this date are replayed.
    collect_from: if set, also return a per-match training frame (matches on
                  or after this date) with pre-match ratings — used to fit
                  the goals model and to backtest.
    home_adv:     Elo bonus for a true home side (tunable).
    k_scale:      multiplier on all K factors (tunable).
    """
    if until is not None:
        df = df[df["date"] < pd.Timestamp(until)]

    ratings: dict[str, float] = {}
    collect = []
    collect_ts = pd.Timestamp(collect_from) if collect_from else None

    cols = ["date", "home_team", "away_team", "home_score", "away_score",
            "tournament", "neutral"]
    for date, home, away, hs, as_, tourn, neutral in df[cols].itertuples(index=False):
        r_h = ratings.get(home, START_RATING)
        r_a = ratings.get(away, START_RATING)
        h = 0.0 if neutral else home_adv

        e_h = expected_score(r_h, r_a, h)
        s_h = 1.0 if hs > as_ else 0.0 if hs < as_ else 0.5
        delta = k_scale * k_factor(tourn) * goal_multiplier(hs - as_) * (s_h - e_h)

        if collect_ts is not None and date >= collect_ts:
            collect.append((date, home, away, r_h, r_a, h, hs, as_, tourn))

        ratings[home] = r_h + delta
        ratings[away] = r_a - delta

    train = None
    if collect_ts is not None:
        train = pd.DataFrame(
            collect,
            columns=["date", "home", "away", "elo_home", "elo_away",
                     "home_adv", "home_goals", "away_goals", "tournament"],
        )
    return ratings, train


def recent_form(df: pd.DataFrame, teams: list[str], n: int = 5) -> dict[str, list[str]]:
    """Last n results per team as W/D/L strings, most recent first."""
    form: dict[str, list[str]] = {}
    for team in teams:
        played = df[(df["home_team"] == team) | (df["away_team"] == team)].tail(n)
        results = []
        for _, m in played.iterrows():
            us = m["home_score"] if m["home_team"] == team else m["away_score"]
            them = m["away_score"] if m["home_team"] == team else m["home_score"]
            results.append("W" if us > them else "L" if us < them else "D")
        form[team] = results[::-1]
    return form


if __name__ == "__main__":
    df = load_results()
    ratings, _ = replay(df)
    from fixtures_2026 import ALL_TEAMS

    table = sorted(
        ((ratings.get(t, START_RATING), t) for t in ALL_TEAMS), reverse=True
    )
    print(f"{len(df)} matches replayed. 2026 WC teams by Elo:")
    for i, (r, t) in enumerate(table, 1):
        print(f"{i:2d}. {t:25s} {r:7.1f}")
