"""Per-league Elo ratings for club football, replayed over every season.

Each league is its own rating pool — our data only has intra-league matches, so
a La Liga side and a Premier League side never share a scale. Between seasons,
continuing teams' ratings regress toward the mean and newly-promoted teams start
below average; this absorbs promotion/relegation churn.

For every match we record the two teams' PRE-match Elo (recorded before the
result updates them, so there's no leakage) plus a home-adjusted `elo_diff` —
the core signal for both the Dixon-Coles baseline and the ML model. The Elo
formula itself is reused from the World Cup engine (elo.py).
"""

import numpy as np
import pandas as pd

from elo import expected_score, goal_multiplier  # proven formulas, reused
from leagues import LEAGUES

START = 1500.0        # baseline rating
K = 20.0              # update speed (fixed — all league games matter equally)
CARRYOVER = 0.80      # season-boundary regression toward the mean
PROMOTED = 1400.0     # starting rating for a newly promoted / returning team


def _replay_one(g: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Replay one league chronologically; add home_elo/away_elo/elo_diff."""
    g = g.sort_values("date", kind="stable").reset_index(drop=True)
    home_adv = LEAGUES[g["league"].iat[0]].home_adv
    ratings: dict[str, float] = {}
    n = len(g)
    he = np.empty(n)
    ae = np.empty(n)
    prev_teams: set[str] = set()

    for season in sorted(g["season_start"].unique()):
        sdf = g[g["season_start"] == season]
        teams = set(sdf["home"]) | set(sdf["away"])
        first_season = not prev_teams
        for t in teams:                       # season-boundary adjustment
            if first_season:
                ratings.setdefault(t, START)
            elif t in prev_teams:             # continuing side: regress to mean
                ratings[t] = START + CARRYOVER * (ratings.get(t, START) - START)
            else:                             # promoted / returning side
                ratings[t] = PROMOTED

        for row in sdf.itertuples():
            i = row.Index
            rh = ratings.get(row.home, START)
            ra = ratings.get(row.away, START)
            he[i] = rh                        # pre-match (no leakage)
            ae[i] = ra
            eh = expected_score(rh, ra, home_adv)
            sh = (1.0 if row.home_goals > row.away_goals
                  else 0.0 if row.home_goals < row.away_goals else 0.5)
            delta = K * goal_multiplier(row.home_goals - row.away_goals) * (sh - eh)
            ratings[row.home] = rh + delta
            ratings[row.away] = ra - delta

        prev_teams = teams

    g["home_elo"] = he.round(1)
    g["away_elo"] = ae.round(1)
    g["elo_diff"] = (he + home_adv - ae).round(1)   # home-adjusted edge
    return g, ratings


def add_ratings(matches: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, dict]]:
    """Add pre-match Elo columns to the whole table (per-league pools).

    Returns (matches_with_elo, final_ratings_by_league_code).
    """
    groups, finals = [], {}
    for code, g in matches.groupby("league", sort=False):
        gg, ratings = _replay_one(g)
        groups.append(gg)
        finals[code] = ratings
    out = (pd.concat(groups, ignore_index=True)
           .sort_values(["date", "league"], kind="stable")
           .reset_index(drop=True))
    return out, finals


if __name__ == "__main__":
    from league_data import load_matches

    m, finals = add_ratings(load_matches())

    print("top 4 by final Elo per league (sanity check — should be the giants):")
    for code, ratings in finals.items():
        top = sorted(ratings.items(), key=lambda x: -x[1])[:4]
        print(f"  {LEAGUES[code].name:<15} " + ", ".join(f"{t} {r:.0f}" for t, r in top))

    m["home_win"] = (m.home_goals > m.away_goals).astype(int)
    bins = [-1e9, -200, -100, -50, 0, 50, 100, 200, 1e9]
    m["bucket"] = pd.cut(m.elo_diff, bins)
    cal = m.groupby("bucket", observed=True).agg(
        n=("home_win", "size"), home_win_rate=("home_win", "mean"))
    print("\nhome-win rate by home-adjusted Elo diff (should rise monotonically):")
    print(cal.to_string(float_format=lambda x: f"{x:.3f}"))
