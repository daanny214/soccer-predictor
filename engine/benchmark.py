"""Formal benchmark — ML vs the Dixon-Coles baseline vs the bookmaker.

Strict out-of-sample split (train seasons <= 2021, test 2022/23-2024/25). Every
predictor is scored on the same test matches (those with bookmaker odds, ~all):

  base rate      constant H/D/A frequencies (a sanity floor)
  Dixon-Coles    the statistical baseline (Elo only)
  Market         bookmaker odds implied — the practical ceiling
  ML             gradient boosting on Elo + rolling form
  ML + odds      the same model, also fed the market's implied probabilities

The last one is the point: ML's real edge is fusing signals the stats model
can't use. Reports overall metrics, a per-league Brier table, and a calibration
read on ML + odds.
"""

import numpy as np
import pandas as pd

import baseline
from features import build_features
from league_data import load_matches
from leagues import LEAGUES
from ml_model import train
from ratings import add_ratings

SPLIT = 2021


def implied_probs(m: pd.DataFrame) -> np.ndarray:
    """Bookmaker odds -> overround-removed implied probabilities (n, 3)."""
    raw = np.c_[1 / m.odds_home, 1 / m.odds_draw, 1 / m.odds_away]
    return raw / raw.sum(axis=1, keepdims=True)


def metrics(P, y):
    return (baseline.multiclass_brier(P, y), baseline.log_loss(P, y),
            (P.argmax(1) == y).mean())


if __name__ == "__main__":
    matches, _ = add_ratings(load_matches())
    X, y, m = build_features(matches)
    imp = implied_probs(m)

    tr = (m.season_start <= SPLIT).to_numpy()
    te = (~tr) & ~np.isnan(imp).any(axis=1)      # same test set for everyone
    yte = y[te]

    # predictors
    base = np.tile(np.bincount(y[tr], minlength=3) / tr.sum(), (te.sum(), 1))

    bmodels = baseline.fit_baselines(matches[tr])
    P_bl = baseline.predict_probs(matches, bmodels).loc[te, ["p_home", "p_draw", "p_away"]].to_numpy()

    P_mkt = imp[te]

    P_ml = train(X, y, tr).predict_proba(X[te])

    Xo = X.assign(imp_home=imp[:, 0], imp_draw=imp[:, 1], imp_away=imp[:, 2])
    P_mlo = train(Xo, y, tr).predict_proba(Xo[te])

    preds = {"base rate": base, "Dixon-Coles (stats)": P_bl, "Market (bookmaker)": P_mkt,
             "ML (Elo+form)": P_ml, "ML + odds": P_mlo}

    print(f"\nout-of-sample: {te.sum():,} matches, seasons after {SPLIT}\n")
    print(f"  {'predictor':<22}{'Brier':>9}{'LogLoss':>10}{'Acc':>8}")
    print("  " + "-" * 47)
    for name, P in preds.items():
        br, ll, acc = metrics(P, yte)
        print(f"  {name:<22}{br:>9.4f}{ll:>10.4f}{acc:>8.3f}")

    # per-league Brier
    print("\nper-league Brier (lower = better):")
    print(f"  {'League':<15}{'Stats':>8}{'ML':>8}{'ML+odds':>9}{'Market':>8}")
    leagues_te = m.loc[te, "league"].to_numpy()
    for code in LEAGUES:
        sel = leagues_te == code
        if sel.sum() == 0:
            continue
        row = {k: baseline.multiclass_brier(P[sel], yte[sel])
               for k, P in [("s", P_bl), ("m", P_ml), ("mo", P_mlo), ("mk", P_mkt)]}
        print(f"  {LEAGUES[code].name:<15}{row['s']:>8.4f}{row['m']:>8.4f}"
              f"{row['mo']:>9.4f}{row['mk']:>8.4f}")

    # calibration of ML + odds
    print("\nML + odds calibration — P(home win) predicted vs actual:")
    d = pd.DataFrame({"p": P_mlo[:, 0], "hw": (yte == 0).astype(int)})
    b = pd.cut(d.p, [0, .2, .4, .5, .6, .8, 1])
    cal = d.groupby(b, observed=True).agg(n=("hw", "size"), predicted=("p", "mean"),
                                          actual=("hw", "mean"))
    print(cal.to_string(float_format=lambda x: f"{x:.3f}"))

    bl_br = baseline.multiclass_brier(P_bl, yte)
    mo_br = baseline.multiclass_brier(P_mlo, yte)
    mk_br = baseline.multiclass_brier(P_mkt, yte)
    print(f"\nverdict: ML+odds Brier {mo_br:.4f} vs stats {bl_br:.4f} "
          f"({(bl_br-mo_br)/bl_br*100:+.1f}%), bookmaker {mk_br:.4f}")
