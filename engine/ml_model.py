"""Gradient-boosting ML match model — the real machine learning.

A HistGradientBoostingClassifier learns home/draw/away probabilities from the
pre-match features. It is trained on older seasons and evaluated strictly
out-of-sample on the most recent ones, head-to-head against the Dixon-Coles
baseline on the very same matches. (The full formal benchmark is the next step;
this confirms the model trains and is competitive.)
"""

from sklearn.ensemble import HistGradientBoostingClassifier

from features import build_features


def train(X, y, train_mask, **kw):
    clf = HistGradientBoostingClassifier(
        loss="log_loss",
        learning_rate=0.05,
        max_iter=500,
        max_leaf_nodes=31,
        min_samples_leaf=200,     # strong regularisation — football is noisy
        l2_regularization=1.0,
        early_stopping=True,
        validation_fraction=0.15,
        random_state=0,
        **kw,
    )
    clf.fit(X[train_mask], y[train_mask])
    return clf


if __name__ == "__main__":
    import baseline
    from league_data import load_matches
    from ratings import add_ratings

    matches, _ = add_ratings(load_matches())
    X, y, m = build_features(matches)

    SPLIT = 2021                       # train <= 2021/22, test 2022/23–2024/25
    tr = (m.season_start <= SPLIT).to_numpy()
    te = ~tr
    yte = y[te]

    clf = train(X, y, tr)
    P_ml = clf.predict_proba(X[te])

    # Dixon-Coles baseline fit on the SAME training seasons, scored on the test set
    bmodels = baseline.fit_baselines(matches[tr])
    P_bl = baseline.predict_probs(matches, bmodels).loc[te, ["p_home", "p_draw", "p_away"]].to_numpy()

    def report(name, P):
        print(f"  {name:<22} Brier {baseline.multiclass_brier(P, yte):.4f}   "
              f"LogLoss {baseline.log_loss(P, yte):.4f}   "
              f"Acc {(P.argmax(1) == yte).mean():.3f}")

    print(f"\nout-of-sample test: {te.sum():,} matches (seasons after {SPLIT})\n")
    report("Dixon-Coles (stats)", P_bl)
    report("ML (gradient boost)", P_ml)
    print("\n  (uniform Brier 0.6667 for reference)")
