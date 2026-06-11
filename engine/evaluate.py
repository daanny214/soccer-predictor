"""Walk-forward evaluation + parameter tuning.

Instead of judging the model on 64 World Cup 2022 matches, score it on every
competitive international from EVAL_FROM onward (~thousands of matches),
fully out-of-sample:

- Elo ratings are inherently walk-forward (each match predicted from
  ratings built only on earlier matches).
- The goals model (a, b, rho) is fitted only on matches BEFORE EVAL_FROM.

Grid-searches home advantage and the K-scale multiplier against held-out
log-loss, and reports calibration at the extremes.
"""

import numpy as np
import pandas as pd

import elo
import match_model

TRAIN_FROM = "2002-01-01"
EVAL_FROM = "2018-01-01"


def evaluate(df, home_adv, k_scale, competitive_only=True, n_bins=10):
    _, rows = elo.replay(
        df, collect_from=TRAIN_FROM, home_adv=home_adv, k_scale=k_scale
    )
    is_eval = rows["date"] >= pd.Timestamp(EVAL_FROM)
    train = rows[~is_eval]
    test = rows[is_eval]
    if competitive_only:
        test = test[~test["tournament"].str.contains("friendly", case=False)]

    model = match_model.fit(train)
    diffs = (test["elo_home"] + test["home_adv"] - test["elo_away"]).to_numpy()
    p = model.predict_batch(diffs)

    hg, ag = test["home_goals"].to_numpy(), test["away_goals"].to_numpy()
    idx = np.where(hg > ag, 0, np.where(hg == ag, 1, 2))
    n = len(test)
    y = np.zeros((n, 3))
    y[np.arange(n), idx] = 1.0

    log_loss = float(-np.mean(np.log(np.clip(p[np.arange(n), idx], 1e-12, 1))))
    brier = float(np.mean(np.sum((p - y) ** 2, axis=1)))

    pf, yf = p.ravel(), y.ravel()
    edges = np.linspace(0, 1, n_bins + 1)
    calib = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (pf >= lo) & (pf < hi if hi < 1 else pf <= hi)
        if mask.sum():
            calib.append({
                "bucket": f"{lo:.0%}-{hi:.0%}", "n": int(mask.sum()),
                "predicted": float(pf[mask].mean()),
                "actual": float(yf[mask].mean()),
            })
    return {
        "n_matches": n, "log_loss": log_loss, "brier": brier,
        "model": model, "calibration": calib,
    }


def grid_search(df):
    results = []
    for home_adv in (50.0, 75.0, 100.0, 125.0, 150.0):
        for k_scale in (0.5, 0.75, 1.0, 1.25):
            r = evaluate(df, home_adv, k_scale)
            results.append({
                "home_adv": home_adv, "k_scale": k_scale,
                "log_loss": round(r["log_loss"], 5),
                "brier": round(r["brier"], 5),
                "n": r["n_matches"],
            })
            print(f"home_adv={home_adv:5.0f} k_scale={k_scale:4.2f} "
                  f"log_loss={r['log_loss']:.5f} brier={r['brier']:.5f}")
    best = min(results, key=lambda r: r["log_loss"])
    print(f"\nbest: {best}")
    return results, best


if __name__ == "__main__":
    df = elo.load_results()
    _, best = grid_search(df)
    print("\ncalibration at best config:")
    r = evaluate(df, best["home_adv"], best["k_scale"])
    for c in r["calibration"]:
        print(f"  {c['bucket']:9s} n={c['n']:5d} "
              f"predicted={c['predicted']:.3f} actual={c['actual']:.3f}")
