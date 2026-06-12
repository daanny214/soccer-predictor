"""Build predictions.json — the single artifact the website reads.

Runs the full pipeline: Elo replay → model fit → per-fixture predictions →
Monte Carlo tournament forecast → backtest block. Schema per
PROJECT_SPEC.md §9.

Known limitation (fix before June 28): once knockout fixtures are played,
simulate.py should condition the bracket on actual knockout results instead
of resimulating them. Group-stage results are already conditioned on.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import backtest
import elo
import evaluate
import match_model
import simulate
from fixtures_2026 import TEAM_TO_GROUP, ALL_TEAMS, load_group_fixtures

MODEL_VERSION = "elo-dc-1.0"
OUT_PATH = Path(__file__).parent.parent / "predictions.json"

CONFIDENCE_BANDS = [
    (0.70, "strong_favourite"),
    (0.55, "clear_favourite"),
    (0.40, "slight_favourite"),
    (0.00, "close_match"),
]


def confidence(p_home: float, p_away: float) -> str:
    fav = max(p_home, p_away)
    return next(label for cut, label in CONFIDENCE_BANDS if fav >= cut)


def rationale(home, away, r_h, r_a, neutral) -> str:
    diff = r_h - r_a
    stronger, weaker = (home, away) if diff >= 0 else (away, home)
    venue = "home advantage" if not neutral else "neutral venue"
    if abs(diff) < 25:
        return f"{home} and {away} rated nearly even on Elo; {venue}."
    return f"{stronger} rated {abs(diff):.0f} Elo points above {weaker}; {venue}."


def fixture_block(fx, ratings, model) -> list[dict]:
    out = []
    for m in fx.itertuples(index=False):
        r_h = ratings.get(m.home, elo.START_RATING)
        r_a = ratings.get(m.away, elo.START_RATING)
        h = 0.0 if m.neutral else elo.HOME_ADV
        pred = model.predict(r_h + h - r_a)
        lam_h, lam_a = model.expected_goals(r_h + h - r_a)
        p = pred["probs"]
        entry = {
            "id": m.id,
            "stage": "group",
            "group": m.group,
            "date": m.date.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "venue": m.city,
            "neutral": bool(m.neutral),
            "home": m.home,
            "away": m.away,
            "probs": {k: round(v, 4) for k, v in p.items()},
            # expected goals per side — lets the site re-price the match
            # in-play from the live score and minutes remaining
            "lambdas": {"home": round(lam_h, 4), "away": round(lam_a, 4)},
            "goals": {k: round(v, 4) for k, v in pred["goals"].items()},
            "double_chance": {
                k: round(v, 4) for k, v in pred["double_chance"].items()
            },
            "team_goals": {k: round(v, 4) for k, v in pred["team_goals"].items()},
            "clean_sheet": {k: round(v, 4) for k, v in pred["clean_sheet"].items()},
            "win_to_nil": {k: round(v, 4) for k, v in pred["win_to_nil"].items()},
            "draw_no_bet": {k: round(v, 4) for k, v in pred["draw_no_bet"].items()},
            "handicap": {k: round(v, 4) for k, v in pred["handicap"].items()},
            "total_goals_dist": [round(p, 4) for p in pred["total_goals_dist"]],
            "score_grid": [
                [round(p, 5) for p in row] for row in pred["score_grid"]
            ],
            "scorelines": [
                {"score": s["score"], "p": round(s["p"], 4)}
                for s in pred["scorelines"]
            ],
            "confidence": confidence(p["home"], p["away"]),
            "rationale": rationale(m.home, m.away, r_h + h, r_a, m.neutral),
        }
        if m.played:
            entry["result"] = {
                "home_score": int(m.home_score),
                "away_score": int(m.away_score),
            }
        out.append(entry)
    return out


def build(n_sims: int = simulate.N_SIMS, out_path: Path = OUT_PATH) -> dict:
    df = elo.load_results()
    ratings, train = elo.replay(df, collect_from=match_model.TRAIN_FROM)
    model = match_model.fit(train)

    by_elo = sorted(ALL_TEAMS, key=lambda t: -ratings.get(t, elo.START_RATING))
    form = elo.recent_form(df, ALL_TEAMS)
    ratings_block = [
        {
            "team": t,
            "group": TEAM_TO_GROUP[t],
            "elo": round(ratings.get(t, elo.START_RATING)),
            "rank": i + 1,
            "form": form[t],
        }
        for i, t in enumerate(by_elo)
    ]

    fx = load_group_fixtures()
    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": MODEL_VERSION,
        "ratings": ratings_block,
        "fixtures": fixture_block(fx, ratings, model),
        "tournament": simulate.run(ratings, model, n=n_sims),
        "backtest": backtest.run(verbose=False),
    }

    # large-scale walk-forward validation: every competitive international
    # since 2018, out-of-sample — the headline trust metric
    holdout = evaluate.evaluate(df, elo.HOME_ADV, 1.0)
    payload["backtest"]["holdout"] = {
        "scope": "all competitive internationals 2018+, walk-forward",
        "n_matches": holdout["n_matches"],
        "brier": round(holdout["brier"], 4),
        "log_loss": round(holdout["log_loss"], 4),
        "calibration": [
            {k: round(v, 4) if isinstance(v, float) else v for k, v in c.items()}
            for c in holdout["calibration"]
        ],
    }

    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return payload


if __name__ == "__main__":
    import time

    t0 = time.time()
    payload = build()
    top = payload["tournament"]["teams"][0]
    print(f"wrote {OUT_PATH} in {time.time() - t0:.1f}s")
    print(f"fixtures: {len(payload['fixtures'])}, "
          f"teams: {len(payload['ratings'])}, "
          f"favourite: {top['team']} ({top['win_cup']:.1%}), "
          f"backtest brier: {payload['backtest']['brier']}")
