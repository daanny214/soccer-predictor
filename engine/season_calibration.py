"""Is the season forecast honest? Score it against seasons that have finished.

The site says "Barcelona 93% to win the league". That number is only worth
publishing if, across every time the model says ~93%, the thing happens ~93%
of the time. This replays finished seasons exactly the way the live build
forecasts the current one, and checks.

For each league and each finished season in TARGETS, at each CUTOFF (share of
the season played):
  - the goals model is fitted on earlier seasons only
  - ratings are each team's Elo after the matches played so far, nothing later
  - the rest of the season is simulated with simulate_table, as live
Then every (team, market) probability is set against what really happened.

Measure only — this changes nothing in the forecast. It is the yardstick for
the calibration work: run it before and after any change to the simulation.
    engine/.venv/bin/python engine/season_calibration.py

First reading (2026-10-09, 160 forecasts): NOT overconfident at the top end.
Every title call at >= 90% came true (44 of 44), including 6 of 6 made only
~7 games in. Top-4 sure things land 96-100%. Mild drift in the middle: title
chances of 10-30% happen 13% against 18% predicted. Small samples at the top,
so this says "no sign of a problem", not "proven calibrated".
"""

import numpy as np
import pandas as pd

from baseline import fit_baselines
from leagues import LEAGUES
from ratings import _replay_one
from simulate_season import _actual_standings, simulate_table

TARGETS = range(2021, 2026)          # 2021/22 .. 2025/26, all finished
CUTOFFS = (0.18, 0.25, 0.50, 0.75)   # share played; 0.18 ~ 7 games, when the site said 93%
N_SIMS = 5000                        # plenty for a probability to 2 places
BINS = [0, .02, .10, .30, .50, .70, .90, .98, 1.0]
MARKETS = ("win_title", "top4", "relegation")


def ratings_at(history: pd.DataFrame, season: pd.DataFrame, n_played: int) -> dict:
    """Each team's Elo as it stood after the first n_played games of the season.

    Replays the league's earlier seasons plus only those games, so no result
    after the cutoff can leak into the ratings the forecast starts from.
    """
    known = pd.concat([history[history.date < season.date.min()],
                       season.iloc[:n_played]], ignore_index=True)
    _, ratings = _replay_one(known)
    return ratings


def reliability(p: np.ndarray, hit: np.ndarray, bins=BINS) -> pd.DataFrame:
    """Predicted vs actual frequency per probability band.

    Calibrated means the two columns agree. 'actual' below 'predicted' at the
    top end is overconfidence: the model's sure things happen less than it says.
    """
    d = pd.DataFrame({"p": p, "hit": hit.astype(float)})
    return (d.groupby(pd.cut(d.p, bins, include_lowest=True), observed=True)
             .agg(n=("hit", "size"), predicted=("p", "mean"), actual=("hit", "mean")))


def forecast_rows(matches: pd.DataFrame, code: str, target: int,
                  frac: float, n: int = N_SIMS) -> pd.DataFrame:
    """One forecast of one finished season, joined to what actually happened."""
    cfg = LEAGUES[code]
    league = matches[matches.league == code]
    season = (league[league.season_start == target]
              .sort_values("date", kind="stable").reset_index(drop=True))
    k = int(len(season) * frac)

    ratings = ratings_at(league, season, k)
    model = fit_baselines(matches[matches.season_start < target])[code]
    games = season.assign(played=np.arange(len(season)) < k)
    fc = simulate_table(games, ratings, model, cfg.home_adv, cfg.relegation, n=n)

    final = _actual_standings(season)
    pos = {t: i + 1 for i, t in enumerate(final)}
    T = len(final)
    fc["league"], fc["season"], fc["cutoff"] = code, target, frac
    fc["won_title"] = fc.team.map(pos) == 1
    fc["made_top4"] = fc.team.map(pos) <= 4
    fc["relegated"] = fc.team.map(pos) > T - cfg.relegation
    return fc


OUTCOME = {"win_title": "won_title", "top4": "made_top4", "relegation": "relegated"}


if __name__ == "__main__":
    from league_data import load_matches
    from ratings import add_ratings

    matches, _ = add_ratings(load_matches())
    rows = []
    for code in LEAGUES:
        for target in TARGETS:
            for frac in CUTOFFS:
                rows.append(forecast_rows(matches, code, target, frac))
        print(f"  {LEAGUES[code].name:<15} done")
    allf = pd.concat(rows, ignore_index=True)
    n_fc = len(allf.groupby(["league", "season", "cutoff"]))
    print(f"\n{n_fc} season forecasts, {len(allf):,} team-forecasts "
          f"({len(LEAGUES)} leagues x {len(TARGETS)} seasons x {len(CUTOFFS)} cutoffs)")

    for mkt in MARKETS:
        p, hit = allf[mkt].to_numpy(), allf[OUTCOME[mkt]].to_numpy()
        brier = float(((p - hit) ** 2).mean())
        print(f"\n{mkt} — Brier {brier:.4f}")
        print(reliability(p, hit).to_string(float_format=lambda x: f"{x:.3f}"))

    # The headline: when the model is near-certain, how often is it right?
    print("\nsure things (p >= 0.90), by cutoff:")
    print(f"  {'cutoff':<8}{'market':<12}{'n':>5}{'predicted':>11}{'actual':>8}")
    for frac in CUTOFFS:
        for mkt in MARKETS:
            s = allf[(allf.cutoff == frac) & (allf[mkt] >= 0.90)]
            if len(s):
                print(f"  {frac:<8.0%}{mkt:<12}{len(s):>5}{s[mkt].mean():>11.3f}"
                      f"{s[OUTCOME[mkt]].mean():>8.3f}")
