"""Elo difference → expected goals → Dixon-Coles-corrected scoreline matrix.

Two-step fit (PROJECT_SPEC.md §5.2):
1. Poisson regression: log(λ_side) = a + b · (own_elo_adj − opp_elo_adj)/400,
   fitted by MLE on the modern era. Symmetric — one (a, b) for both sides;
   home advantage enters through the Elo adjustment, as in elo.py.
2. Dixon-Coles ρ: low-score correction fitted by scoreline MLE with λs fixed.

predict() returns the full scoreline matrix plus the derived markets.
"""

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar

MAX_GOALS = 10  # matrix is (MAX_GOALS+1) x (MAX_GOALS+1)
TRAIN_FROM = "2002-01-01"  # modern era — pre-fit ratings are converged by then


@dataclass
class MatchModel:
    a: float  # baseline log expected goals
    b: float  # sensitivity to Elo difference (per 400 points)
    rho: float  # Dixon-Coles low-score correction

    def expected_goals(self, elo_diff: float) -> tuple[float, float]:
        """(λ_home, λ_away) for a home-minus-away adjusted-Elo difference."""
        d = elo_diff / 400.0
        lam_h = float(np.exp(self.a + self.b * d))
        lam_a = float(np.exp(self.a - self.b * d))
        return lam_h, lam_a

    def scoreline_matrix(self, elo_diff: float) -> np.ndarray:
        """P[home_goals, away_goals], Dixon-Coles corrected, sums to 1."""
        lam_h, lam_a = self.expected_goals(elo_diff)
        g = np.arange(MAX_GOALS + 1)
        ph = np.exp(-lam_h) * lam_h**g / _FACT
        pa = np.exp(-lam_a) * lam_a**g / _FACT
        m = np.outer(ph, pa)
        m[0, 0] *= 1.0 - lam_h * lam_a * self.rho
        m[0, 1] *= 1.0 + lam_h * self.rho
        m[1, 0] *= 1.0 + lam_a * self.rho
        m[1, 1] *= 1.0 - self.rho
        np.clip(m, 0.0, None, out=m)
        return m / m.sum()

    def predict_batch(self, elo_diffs: np.ndarray) -> np.ndarray:
        """(n, 3) array of [p_home, p_draw, p_away] for many Elo diffs."""
        d = np.asarray(elo_diffs, dtype=float) / 400.0
        lam_h = np.exp(self.a + self.b * d)[:, None]
        lam_a = np.exp(self.a - self.b * d)[:, None]
        g = np.arange(MAX_GOALS + 1)[None, :]
        ph = np.exp(-lam_h) * lam_h**g / _FACT
        pa = np.exp(-lam_a) * lam_a**g / _FACT
        m = ph[:, :, None] * pa[:, None, :]  # (n, h_goals, a_goals)
        m[:, 0, 0] *= 1.0 - lam_h[:, 0] * lam_a[:, 0] * self.rho
        m[:, 0, 1] *= 1.0 + lam_h[:, 0] * self.rho
        m[:, 1, 0] *= 1.0 + lam_a[:, 0] * self.rho
        m[:, 1, 1] *= 1.0 - self.rho
        np.clip(m, 0.0, None, out=m)
        m /= m.sum(axis=(1, 2), keepdims=True)
        gh, ga = np.indices((MAX_GOALS + 1, MAX_GOALS + 1))
        return np.stack([
            m[:, gh > ga].sum(axis=1),
            m[:, gh == ga].sum(axis=1),
            m[:, gh < ga].sum(axis=1),
        ], axis=1)

    def predict(self, elo_diff: float, top_n: int = 5) -> dict:
        m = self.scoreline_matrix(elo_diff)
        home = float(np.tril(m, -1).sum())  # home_goals > away_goals
        away = float(np.triu(m, 1).sum())
        draw = float(np.trace(m))
        gh, ga = np.indices(m.shape)
        total = gh + ga
        goals = {
            f"over{line}5": float(m[total >= line + 1].sum())
            for line in (0, 1, 2, 3)
        }
        goals["under25"] = 1.0 - goals["over25"]
        goals["btts"] = float(m[(gh > 0) & (ga > 0)].sum())
        flat = [
            (f"{h}-{a}", float(m[h, a]))
            for h in range(MAX_GOALS + 1)
            for a in range(MAX_GOALS + 1)
        ]
        flat.sort(key=lambda x: -x[1])
        diff = gh - ga
        return {
            "matrix": m,
            "probs": {"home": home, "draw": draw, "away": away},
            "goals": goals,
            "double_chance": {
                "home_draw": home + draw,   # 1X
                "home_away": home + away,   # 12
                "draw_away": draw + away,   # X2
            },
            "team_goals": {
                "home_over05": float(m[gh >= 1].sum()),
                "home_over15": float(m[gh >= 2].sum()),
                "away_over05": float(m[ga >= 1].sum()),
                "away_over15": float(m[ga >= 2].sum()),
            },
            "clean_sheet": {
                "home": float(m[ga == 0].sum()),
                "away": float(m[gh == 0].sum()),
            },
            "win_to_nil": {
                "home": float(m[(gh > ga) & (ga == 0)].sum()),
                "away": float(m[(ga > gh) & (gh == 0)].sum()),
            },
            "draw_no_bet": {
                "home": home / (home + away),
                "away": away / (home + away),
            },
            "handicap": {
                "home_minus15": float(m[diff >= 2].sum()),  # home by 2+
                "away_minus15": float(m[diff <= -2].sum()),  # away by 2+
            },
            "total_goals_dist": [
                float(m[total == k].sum()) for k in range(5)
            ] + [float(m[total >= 5].sum())],  # 0,1,2,3,4,5+
            # 6x6 corner of the matrix for the scoreline heatmap (0-5 goals
            # each side covers >99% of matches)
            "score_grid": [
                [float(m[h, a]) for a in range(6)] for h in range(6)
            ],
            "scorelines": [{"score": s, "p": p} for s, p in flat[:top_n]],
        }


_FACT = np.array([math.factorial(i) for i in range(MAX_GOALS + 1)], dtype=float)


def _adjusted_diff(train: pd.DataFrame) -> np.ndarray:
    return (train["elo_home"] + train["home_adv"] - train["elo_away"]).to_numpy() / 400.0


def fit(train: pd.DataFrame) -> MatchModel:
    """Fit (a, b) by Poisson MLE, then ρ by scoreline MLE.

    train: per-match frame from elo.replay(collect_from=...) — pre-match
    ratings, home_adv, and final score.
    """
    d = _adjusted_diff(train)
    hg = train["home_goals"].to_numpy(dtype=float)
    ag = train["away_goals"].to_numpy(dtype=float)

    def nll_poisson(params):
        a, b = params
        lam_h = np.exp(a + b * d)
        lam_a = np.exp(a - b * d)
        return float(np.sum(lam_h - hg * (a + b * d) + lam_a - ag * (a - b * d)))

    res = minimize(nll_poisson, x0=[0.3, 0.6], method="Nelder-Mead")
    a, b = res.x

    lam_h = np.exp(a + b * d)
    lam_a = np.exp(a - b * d)

    def nll_rho(rho):
        tau = np.ones_like(lam_h)
        m00 = (hg == 0) & (ag == 0)
        m01 = (hg == 0) & (ag == 1)
        m10 = (hg == 1) & (ag == 0)
        m11 = (hg == 1) & (ag == 1)
        tau[m00] = 1.0 - lam_h[m00] * lam_a[m00] * rho
        tau[m01] = 1.0 + lam_h[m01] * rho
        tau[m10] = 1.0 + lam_a[m10] * rho
        tau[m11] = 1.0 - rho
        if np.any(tau <= 0):
            return np.inf
        return -float(np.sum(np.log(tau)))

    res_rho = minimize_scalar(nll_rho, bounds=(-0.3, 0.3), method="bounded")
    return MatchModel(a=float(a), b=float(b), rho=float(res_rho.x))


if __name__ == "__main__":
    import elo

    df = elo.load_results()
    _, train = elo.replay(df, collect_from=TRAIN_FROM)
    model = fit(train)
    print(f"fitted on {len(train)} matches: a={model.a:.4f} b={model.b:.4f} "
          f"rho={model.rho:.4f}")
    lam = model.expected_goals(0)
    print(f"even match: λ={lam[0]:.2f} each")
    for diff in (100, 200, 300, 400):
        p = model.predict(diff)["probs"]
        print(f"Elo diff +{diff}: home {p['home']:.1%}  draw {p['draw']:.1%}  "
              f"away {p['away']:.1%}")
