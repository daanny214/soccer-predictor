"""Monte Carlo season simulation for a league.

Given a league's fixtures (some played, some not) and a snapshot of team ratings,
sample every unplayed match from its Dixon-Coles scoreline matrix N times, build
the final table each time (points -> goal difference -> goals scored), and
aggregate per-team probabilities: win title, top-4, European places, relegation,
plus expected points and finishing position.

Scoreline sampling mirrors the World Cup engine (simulate.py); the per-league
Dixon-Coles model (baseline.py) supplies the matrices.
"""

import numpy as np
import pandas as pd

from leagues import LEAGUES


def simulate_table(games: pd.DataFrame, ratings: dict, model, home_adv: float,
                   relegation: int, europe: int, n: int = 20000, seed: int = 0) -> pd.DataFrame:
    """games needs: home, away, played(bool), home_goals, away_goals (played only)."""
    rng = np.random.default_rng(seed)
    teams = sorted(set(games.home) | set(games.away))
    tid = {t: i for i, t in enumerate(teams)}
    T = len(teams)

    # played matches contribute the same to every simulation -> add once as a base
    pts0, gd0, gf0 = np.zeros(T), np.zeros(T), np.zeros(T)
    for g in games[games.played].itertuples():
        h, a, hg, ag = tid[g.home], tid[g.away], int(g.home_goals), int(g.away_goals)
        pts0[h] += 3 if hg > ag else 1 if hg == ag else 0
        pts0[a] += 3 if ag > hg else 1 if hg == ag else 0
        gd0[h] += hg - ag; gd0[a] += ag - hg
        gf0[h] += hg; gf0[a] += ag

    pts = np.tile(pts0, (n, 1))
    gd = np.tile(gd0, (n, 1))
    gf = np.tile(gf0, (n, 1))

    for g in games[~games.played].itertuples():
        h, a = tid[g.home], tid[g.away]
        diff = ratings.get(g.home, 1500.0) + home_adv - ratings.get(g.away, 1500.0)
        m = model.scoreline_matrix(diff)
        side = m.shape[0]
        idx = rng.choice(m.size, size=n, p=m.ravel())
        hg, ag = idx // side, idx % side
        gf[:, h] += hg; gf[:, a] += ag
        gd[:, h] += hg - ag; gd[:, a] += ag - hg
        hw, aw = hg > ag, hg < ag
        dr = ~(hw | aw)
        pts[hw, h] += 3; pts[aw, a] += 3
        pts[dr, h] += 1; pts[dr, a] += 1

    # rank each simulation: points, then goal difference, then goals scored
    key = pts * 1e6 + (gd + 1000) * 100 + gf + rng.random((n, T)) * 1e-3
    order = np.argsort(-key, axis=1)
    ranks = np.empty_like(order)
    ranks[np.arange(n)[:, None], order] = np.arange(1, T + 1)

    rows = []
    for t, j in tid.items():
        r = ranks[:, j]
        rows.append({
            "team": t,
            "exp_points": round(float(pts[:, j].mean()), 1),
            "exp_rank": round(float(r.mean()), 2),
            "title": round(float((r == 1).mean()), 4),
            "top4": round(float((r <= 4).mean()), 4),
            "europe": round(float((r <= europe).mean()), 4),
            "relegation": round(float((r > T - relegation).mean()), 4),
        })
    return pd.DataFrame(rows).sort_values("exp_points", ascending=False).reset_index(drop=True)


def _actual_standings(season: pd.DataFrame) -> list[str]:
    """Final table (team order) from a completed season's real results."""
    pts, gd, gf = {}, {}, {}
    for t in set(season.home) | set(season.away):
        pts[t] = gd[t] = gf[t] = 0
    for g in season.itertuples():
        hg, ag = int(g.home_goals), int(g.away_goals)
        pts[g.home] += 3 if hg > ag else 1 if hg == ag else 0
        pts[g.away] += 3 if ag > hg else 1 if hg == ag else 0
        gd[g.home] += hg - ag; gd[g.away] += ag - hg
        gf[g.home] += hg; gf[g.away] += ag
    return sorted(pts, key=lambda t: (pts[t], gd[t], gf[t]), reverse=True)


if __name__ == "__main__":
    from baseline import fit_baselines
    from league_data import load_matches
    from ratings import add_ratings

    matches, _ = add_ratings(load_matches())
    CODE, TARGET, FRAC = "E0", 2024, 0.70          # Premier League 2024/25, 70% played
    cfg = LEAGUES[CODE]

    season = (matches[(matches.league == CODE) & (matches.season_start == TARGET)]
              .sort_values("date").reset_index(drop=True))
    # rating snapshot: each team's pre-match Elo at its first game of the season
    ratings = {}
    for g in season.itertuples():
        ratings.setdefault(g.home, g.home_elo)
        ratings.setdefault(g.away, g.away_elo)

    season["played"] = np.arange(len(season)) < int(len(season) * FRAC)
    model = fit_baselines(matches[matches.season_start < TARGET])[CODE]   # no leakage
    fc = simulate_table(season, ratings, model, cfg.home_adv, cfg.relegation, cfg.europe)

    actual = _actual_standings(season)
    print(f"\n{cfg.name} {TARGET}/{(TARGET+1)%100} — forecast at {int(FRAC*100)}% played "
          f"({int(season.played.sum())}/{len(season)} games)\n")
    print(f"  {'#':>2} {'team':<22}{'exp_pts':>8}{'title':>7}{'top4':>7}{'releg':>7}   actual")
    for i, row in fc.head(6).iterrows():
        pos = actual.index(row.team) + 1
        print(f"  {i+1:>2} {row.team:<22}{row.exp_points:>8.1f}{row.title:>7.1%}"
              f"{row.top4:>7.1%}{row.relegation:>7.1%}   finished {pos}")
    print("  ...")
    for i, row in fc.tail(3).iterrows():
        pos = actual.index(row.team) + 1
        print(f"  {i+1:>2} {row.team:<22}{row.exp_points:>8.1f}{row.title:>7.1%}"
              f"{row.top4:>7.1%}{row.relegation:>7.1%}   finished {pos}")

    predicted_champ = fc.iloc[0].team
    print(f"\n  predicted champion: {predicted_champ}  |  actual champion: {actual[0]}  "
          f"->  {'MATCH ✅' if predicted_champ == actual[0] else 'miss'}")
