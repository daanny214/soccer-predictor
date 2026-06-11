"""Backtest: train on history up to the eve of Qatar 2022, predict all 64
matches, score against what happened (PROJECT_SPEC.md §5.4).

Everything — Elo ratings AND the goals model — is fitted only on data
strictly before the tournament. Knockout results are scored as recorded in
the dataset (a draw after extra time counts as a draw, matching the 90-min
framing of the model).
"""

import json

import numpy as np
import pandas as pd

import elo
import match_model

CUTOFF = "2022-11-20"  # Qatar 2022 opening day
TOURNAMENT_END = "2022-12-19"


def predictions_for(
    matches: pd.DataFrame, ratings: dict[str, float], model: match_model.MatchModel
) -> pd.DataFrame:
    rows = []
    for m in matches.itertuples(index=False):
        r_h = ratings.get(m.home_team, elo.START_RATING)
        r_a = ratings.get(m.away_team, elo.START_RATING)
        h = 0.0 if m.neutral else elo.HOME_ADV
        p = model.predict(r_h + h - r_a)["probs"]
        outcome = (
            "home" if m.home_score > m.away_score
            else "away" if m.home_score < m.away_score
            else "draw"
        )
        rows.append({
            "date": m.date, "home": m.home_team, "away": m.away_team,
            "score": f"{m.home_score}-{m.away_score}", "outcome": outcome,
            "p_home": p["home"], "p_draw": p["draw"], "p_away": p["away"],
        })
    return pd.DataFrame(rows)


def brier(preds: pd.DataFrame) -> float:
    """Multiclass Brier: mean squared error over the 3-way outcome vector."""
    p = preds[["p_home", "p_draw", "p_away"]].to_numpy()
    y = np.zeros_like(p)
    idx = preds["outcome"].map({"home": 0, "draw": 1, "away": 2}).to_numpy()
    y[np.arange(len(preds)), idx] = 1.0
    return float(np.mean(np.sum((p - y) ** 2, axis=1)))


def log_loss(preds: pd.DataFrame) -> float:
    p = preds[["p_home", "p_draw", "p_away"]].to_numpy()
    idx = preds["outcome"].map({"home": 0, "draw": 1, "away": 2}).to_numpy()
    return float(-np.mean(np.log(np.clip(p[np.arange(len(preds)), idx], 1e-12, 1))))


def calibration(preds: pd.DataFrame, n_bins: int = 5) -> list[dict]:
    """Reliability over all outcome probabilities (3 per match)."""
    p = preds[["p_home", "p_draw", "p_away"]].to_numpy().ravel()
    y = np.zeros((len(preds), 3))
    idx = preds["outcome"].map({"home": 0, "draw": 1, "away": 2}).to_numpy()
    y[np.arange(len(preds)), idx] = 1.0
    y = y.ravel()

    edges = np.linspace(0, 1, n_bins + 1)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (p >= lo) & (p < hi if hi < 1 else p <= hi)
        if mask.sum() == 0:
            continue
        out.append({
            "bucket": f"{lo:.0%}-{hi:.0%}",
            "n": int(mask.sum()),
            "predicted": float(p[mask].mean()),
            "actual": float(y[mask].mean()),
        })
    return out


def uniform_baseline(preds: pd.DataFrame) -> float:
    u = preds.copy()
    u[["p_home", "p_draw", "p_away"]] = 1 / 3
    return brier(u)


def base_rate_baseline(preds: pd.DataFrame, train: pd.DataFrame) -> float:
    """Constant historical W/D/L base rates — what 'no skill' looks like."""
    hg, ag = train["home_goals"], train["away_goals"]
    rates = [(hg > ag).mean(), (hg == ag).mean(), (hg < ag).mean()]
    b = preds.copy()
    b[["p_home", "p_draw", "p_away"]] = rates
    return brier(b)


def run(verbose: bool = True) -> dict:
    df = elo.load_results()
    ratings, train = elo.replay(df, until=CUTOFF, collect_from=match_model.TRAIN_FROM)
    model = match_model.fit(train)

    wc = df[
        (df["date"] >= CUTOFF)
        & (df["date"] < TOURNAMENT_END)
        & (df["tournament"] == "FIFA World Cup")
    ]
    assert len(wc) == 64, f"expected 64 Qatar 2022 matches, got {len(wc)}"

    preds = predictions_for(wc, ratings, model)
    result = {
        "tournament_tested": "2022",
        "n_matches": len(preds),
        "model": {"a": model.a, "b": model.b, "rho": model.rho},
        "brier": round(brier(preds), 4),
        "log_loss": round(log_loss(preds), 4),
        "brier_uniform_baseline": round(uniform_baseline(preds), 4),
        "brier_base_rate_baseline": round(base_rate_baseline(preds, train), 4),
        "calibration": calibration(preds),
    }
    if verbose:
        print(json.dumps(result, indent=2))
        favs = preds.assign(
            fav_p=preds[["p_home", "p_draw", "p_away"]].max(axis=1)
        ).nlargest(5, "fav_p")
        print("\nMost confident calls:")
        for r in favs.itertuples():
            print(f"  {r.home} v {r.away} ({r.score}, {r.outcome}) "
                  f"p=[{r.p_home:.2f} {r.p_draw:.2f} {r.p_away:.2f}]")
    return result


if __name__ == "__main__":
    run()
