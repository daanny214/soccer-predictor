"""Build predictions.json — the single artifact the website reads.

Runs the full pipeline: Elo replay → model fit → per-fixture predictions →
Monte Carlo tournament forecast → backtest block. Schema per
PROJECT_SPEC.md §9.

Knockouts: live_results.py keeps engine/data/knockouts.json fresh from
ESPN; real knockout pairings get prediction pages here, and decided ties
condition the Monte Carlo bracket (simulate.py) instead of being re-rolled.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import backtest
import elo
import evaluate
import live_results
import match_model
import simulate
from fixtures_2026 import (
    TEAM_TO_GROUP,
    ALL_TEAMS,
    VENUE_COUNTRY,
    load_group_fixtures,
)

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


def _prediction_fields(model, elo_diff) -> dict:
    """Every market the site renders, computed from an adjusted Elo diff."""
    pred = model.predict(elo_diff)
    lam_h, lam_a = model.expected_goals(elo_diff)
    p = pred["probs"]
    return {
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
        "total_goals_dist": [round(x, 4) for x in pred["total_goals_dist"]],
        "score_grid": [
            [round(x, 5) for x in row] for row in pred["score_grid"]
        ],
        "scorelines": [
            {"score": s["score"], "p": round(s["p"], 4)}
            for s in pred["scorelines"]
        ],
        "confidence": confidence(p["home"], p["away"]),
    }


def fixture_block(fx, ratings, model, kickoffs=None) -> list[dict]:
    kickoffs = kickoffs or {}
    out = []
    for m in fx.itertuples(index=False):
        r_h = ratings.get(m.home, elo.START_RATING)
        r_a = ratings.get(m.away, elo.START_RATING)
        h = 0.0 if m.neutral else elo.HOME_ADV
        # martj42 dates are date-only; prefer ESPN's real kickoff time
        date = kickoffs.get(live_results._pair_key(m.home, m.away)) or (
            m.date.strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        entry = {
            "id": m.id,
            "stage": "group",
            "group": m.group,
            "date": date,
            "venue": m.city,
            "neutral": bool(m.neutral),
            "home": m.home,
            "away": m.away,
            **_prediction_fields(model, r_h + h - r_a),
            "rationale": rationale(m.home, m.away, r_h + h, r_a, m.neutral),
        }
        if m.played:
            entry["result"] = {
                "home_score": int(m.home_score),
                "away_score": int(m.away_score),
            }
        out.append(entry)
    return out


def stage_for_date(iso_date: str) -> str:
    """Knockout stage from the UTC kickoff (padded for post-midnight games)."""
    if iso_date < "2026-07-04T06":
        return "r32"
    if iso_date < "2026-07-08T06":
        return "r16"
    if iso_date < "2026-07-12T06":
        return "qf"
    if iso_date < "2026-07-16T06":
        return "sf"
    if iso_date < "2026-07-19":
        return "third"
    return "final"


def knockout_block(knockouts, ratings, model) -> list[dict]:
    """Prediction entries for real knockout pairings from the live feed.
    Probabilities are for 90 minutes, same as every other page."""
    out = []
    for ev in sorted(knockouts, key=lambda e: e["date"]):
        city = ev.get("city") or ""
        host = next(
            (c for k, c in VENUE_COUNTRY.items() if k.lower() in city.lower()),
            None,
        )
        r_h = ratings.get(ev["home"], elo.START_RATING) + (
            elo.HOME_ADV if ev["home"] == host else 0.0
        )
        r_a = ratings.get(ev["away"], elo.START_RATING) + (
            elo.HOME_ADV if ev["away"] == host else 0.0
        )
        neutral = host not in (ev["home"], ev["away"])
        entry = {
            "id": f"K{ev['espn_id']}",
            "stage": stage_for_date(ev["date"]),
            "group": "",
            "date": ev["date"],
            "venue": city,
            "neutral": neutral,
            "home": ev["home"],
            "away": ev["away"],
            **_prediction_fields(model, r_h - r_a),
            "rationale": rationale(ev["home"], ev["away"], r_h, r_a, neutral),
        }
        if ev.get("state") == "post":
            entry["result"] = {
                "home_score": int(ev["home_score"]),
                "away_score": int(ev["away_score"]),
            }
            if ev.get("winner"):
                entry["result"]["advanced"] = ev["winner"]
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
    knockouts = live_results.load_knockouts()
    kickoffs = live_results.load_kickoffs()
    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": MODEL_VERSION,
        "ratings": ratings_block,
        "fixtures": fixture_block(fx, ratings, model, kickoffs)
        + knockout_block(knockouts, ratings, model),
        "tournament": simulate.run(ratings, model, n=n_sims, knockouts=knockouts),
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
