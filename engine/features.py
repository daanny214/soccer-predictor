"""Pre-match feature engineering for the ML model.

Every feature is known BEFORE kickoff — rolling windows are shifted by one match
so a game never sees its own result (no leakage). Features come from Elo ratings
and goals/results only: signals present for ~100% of matches in every league
(detailed match stats are too sparse in the smaller leagues to rely on).

build_features() returns (X, y, matches) where y is 0=home win, 1=draw, 2=away.
"""

import numpy as np
import pandas as pd

FEATURES = [
    "elo_home", "elo_away", "elo_diff",
    "home_form", "away_form",              # points/game, last 5 (any venue)
    "home_venue_form", "away_venue_form",  # points/game, last 5 at this venue
    "home_gf", "home_ga", "away_gf", "away_ga",   # rolling goals for/against
    "home_rest", "away_rest",              # days since last match (capped)
]
WINDOW = 5


def _team_rows(m: pd.DataFrame) -> pd.DataFrame:
    """One row per team per match (home + away perspectives), for rolling stats."""
    cols = lambda team, gf, ga, venue: pd.DataFrame({
        "mid": m.index, "league": m["league"], "team": m[team], "date": m["date"],
        "venue": venue, "gf": m[gf], "ga": m[ga],
    })
    tv = pd.concat([cols("home", "home_goals", "away_goals", "H"),
                    cols("away", "away_goals", "home_goals", "A")], ignore_index=True)
    tv["points"] = np.where(tv.gf > tv.ga, 3, np.where(tv.gf < tv.ga, 0, 1))
    return tv.sort_values(["league", "team", "date"], kind="stable")


def build_features(matches: pd.DataFrame):
    m = matches.reset_index(drop=True)
    tv = _team_rows(m)

    def roll(col, keys):
        # shift() drops the current match; rolling mean over the prior WINDOW
        return (tv.groupby(keys, sort=False)[col]
                .transform(lambda s: s.shift().rolling(WINDOW, min_periods=1).mean()))

    tv["form"] = roll("points", ["league", "team"])
    tv["gf_r"] = roll("gf", ["league", "team"])
    tv["ga_r"] = roll("ga", ["league", "team"])
    tv["venue_form"] = roll("points", ["league", "team", "venue"])
    tv["rest"] = (tv.groupby(["league", "team"], sort=False)["date"]
                  .transform(lambda s: s.diff().dt.days)).clip(upper=14)

    h = tv[tv.venue == "H"].set_index("mid")
    a = tv[tv.venue == "A"].set_index("mid")

    f = pd.DataFrame(index=m.index)
    f["elo_home"], f["elo_away"], f["elo_diff"] = m.home_elo, m.away_elo, m.elo_diff
    f["home_form"], f["away_form"] = h["form"], a["form"]
    f["home_venue_form"], f["away_venue_form"] = h["venue_form"], a["venue_form"]
    f["home_gf"], f["home_ga"] = h["gf_r"], h["ga_r"]
    f["away_gf"], f["away_ga"] = a["gf_r"], a["ga_r"]
    f["home_rest"], f["away_rest"] = h["rest"], a["rest"]

    y = np.where(m.home_goals > m.away_goals, 0,
                 np.where(m.home_goals < m.away_goals, 2, 1))
    return f[FEATURES], y, m
