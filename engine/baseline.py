"""Per-league Dixon-Coles baseline — Elo turned into calibrated match odds.

This is the statistical model the ML model must beat. For each league we fit a
Poisson + Dixon-Coles goals model (match_model.fit, reused from the World Cup
engine) on that league's own history, so each captures its own scoring rate.
It's only 3 parameters per league (a, b, rho), so fitting on all matches barely
overfits — the honest out-of-sample ML-vs-baseline comparison is the benchmark
step; here we just build the baseline and confirm it's well-calibrated.
"""

import numpy as np
import pandas as pd

import match_model
from leagues import LEAGUES


def _train_frame(g: pd.DataFrame) -> pd.DataFrame:
    """The frame match_model.fit expects, from a league's rated matches."""
    return pd.DataFrame({
        "elo_home": g["home_elo"].to_numpy(),
        "elo_away": g["away_elo"].to_numpy(),
        "home_adv": LEAGUES[g["league"].iat[0]].home_adv,
        "home_goals": g["home_goals"].to_numpy(),
        "away_goals": g["away_goals"].to_numpy(),
    })


def fit_baselines(matches: pd.DataFrame) -> dict[str, match_model.MatchModel]:
    """Fit one Dixon-Coles model per league. Returns {league_code: model}."""
    return {code: match_model.fit(_train_frame(g))
            for code, g in matches.groupby("league", sort=False)}


def predict_probs(matches: pd.DataFrame,
                  models: dict[str, match_model.MatchModel]) -> pd.DataFrame:
    """Add baseline p_home / p_draw / p_away to every match (per-league model)."""
    ph = np.empty(len(matches)); pd_ = np.empty(len(matches)); pa = np.empty(len(matches))
    for code, g in matches.groupby("league", sort=False):
        probs = models[code].predict_batch(g["elo_diff"].to_numpy())  # (n,3)
        # Positions, not index labels: the two only coincide on a fresh
        # 0..n-1 index. Filter the frame first — the obvious thing to do —
        # and label indexing either runs off the end or, worse, writes a
        # league's probabilities onto another league's rows.
        idx = matches.index.get_indexer(g.index)
        ph[idx], pd_[idx], pa[idx] = probs[:, 0], probs[:, 1], probs[:, 2]
    out = matches.copy()
    out["p_home"], out["p_draw"], out["p_away"] = ph, pd_, pa
    return out


def multiclass_brier(p: np.ndarray, y: np.ndarray) -> float:
    """Mean squared error of the 3-way probability vs the one-hot outcome."""
    onehot = np.zeros_like(p)
    onehot[np.arange(len(y)), y] = 1.0
    return float(((p - onehot) ** 2).sum(axis=1).mean())


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    return float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean())


if __name__ == "__main__":
    from league_data import load_matches
    from ratings import add_ratings

    matches, _ = add_ratings(load_matches())
    models = fit_baselines(matches)

    print("fitted Dixon-Coles per league (implied vs actual goals/game):")
    print(f"  {'League':<15}{'a':>7}{'b':>7}{'rho':>8}{'implied':>9}{'actual':>8}")
    for code, m in models.items():
        g = matches[matches.league == code]
        implied = 2 * np.exp(m.a)                       # total goals in an even match
        actual = (g.home_goals + g.away_goals).mean()
        print(f"  {LEAGUES[code].name:<15}{m.a:7.3f}{m.b:7.3f}{m.rho:8.3f}"
              f"{implied:9.2f}{actual:8.2f}")

    pred = predict_probs(matches, models)
    P = pred[["p_home", "p_draw", "p_away"]].to_numpy()
    y = np.where(pred.home_goals > pred.away_goals, 0,
                 np.where(pred.home_goals < pred.away_goals, 2, 1))  # 0=H,1=D,2=A

    base = np.tile(np.bincount(y, minlength=3) / len(y), (len(y), 1))  # base-rate
    print(f"\nBrier  — baseline {multiclass_brier(P, y):.4f}  "
          f"vs base-rate {multiclass_brier(base, y):.4f}  vs uniform 0.6667")
    print(f"LogLoss— baseline {log_loss(P, y):.4f}  vs base-rate {log_loss(base, y):.4f}")

    print("\ncalibration — P(home win) predicted vs actual:")
    b = pd.cut(pred.p_home, [0, .2, .4, .5, .6, .8, 1])
    cal = pred.assign(hw=(y == 0).astype(int)).groupby(b, observed=True).agg(
        n=("hw", "size"), predicted=("p_home", "mean"), actual=("hw", "mean"))
    print(cal.to_string(float_format=lambda x: f"{x:.3f}"))
