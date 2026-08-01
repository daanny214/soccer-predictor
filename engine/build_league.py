"""Assemble predictions/<slug>.json — the single artifact the website reads.

Wires the whole engine together for one league: current Elo ratings + form, a
Dixon-Coles market model for every fixture (all the betting markets the site
renders), and a Monte Carlo season forecast (title / top-4 / relegation). The
output schema matches sample-predictions.json / docs/WEB_BUILD_PLAN.md.

Demo build uses the latest season we have, forecast from a mid-season cutoff, so
the artifact has played fixtures (with results), upcoming fixtures (with
predictions) and a live season race — exactly like a real in-season deployment.
    engine/.venv/bin/python engine/build_league.py
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from baseline import fit_baselines, log_loss, multiclass_brier
from league_data import load_matches
from leagues import LEAGUES
from ratings import add_ratings
from simulate_season import _actual_standings, simulate_table

OUT_DIR = Path(__file__).parent.parent / "predictions"
MODEL_VERSION = "elo-dc-league-1.0"
N_SIMS = 20000

CONF_BANDS = [(0.70, "strong_favourite"), (0.55, "clear_favourite"),
              (0.40, "slight_favourite"), (0.00, "close_match")]


def _r4(x):
    return round(float(x), 4)


def _confidence(ph, pa):
    fav = max(ph, pa)
    return next(label for cut, label in CONF_BANDS if fav >= cut)


def _rationale(home, away, diff):
    stronger, weaker = (home, away) if diff >= 0 else (away, home)
    if abs(diff) < 25:
        return f"{home} and {away} rated nearly even on Elo; home advantage."
    return f"{stronger} rated {abs(diff):.0f} Elo points above {weaker}; home advantage."


def _iso(date, time):
    if isinstance(time, str) and ":" in time:
        return f"{date:%Y-%m-%d}T{time.strip()}:00Z"
    return f"{date:%Y-%m-%d}T00:00:00Z"


def _fixture(row, ratings, model, home_adv):
    diff = ratings.get(row.home, 1500.0) + home_adv - ratings.get(row.away, 1500.0)
    pred = model.predict(diff)
    lam_h, lam_a = model.expected_goals(diff)
    p = pred["probs"]
    entry = {
        "id": row.id, "matchday": int(row.matchday), "date": _iso(row.date, row.time),
        "venue": "", "neutral": False, "home": row.home, "away": row.away,
        "probs": {k: _r4(v) for k, v in p.items()},
        "lambdas": {"home": _r4(lam_h), "away": _r4(lam_a)},
        "goals": {k: _r4(v) for k, v in pred["goals"].items()},
        "double_chance": {k: _r4(v) for k, v in pred["double_chance"].items()},
        "team_goals": {k: _r4(v) for k, v in pred["team_goals"].items()},
        "clean_sheet": {k: _r4(v) for k, v in pred["clean_sheet"].items()},
        "win_to_nil": {k: _r4(v) for k, v in pred["win_to_nil"].items()},
        "draw_no_bet": {k: _r4(v) for k, v in pred["draw_no_bet"].items()},
        "handicap": {k: _r4(v) for k, v in pred["handicap"].items()},
        "total_goals_dist": [_r4(x) for x in pred["total_goals_dist"]],
        "score_grid": [[round(float(x), 5) for x in rr] for rr in pred["score_grid"]],
        "scorelines": [{"score": s["score"], "p": _r4(s["p"])} for s in pred["scorelines"]],
        "confidence": _confidence(p["home"], p["away"]),
        "rationale": _rationale(row.home, row.away, diff),
    }
    if row.played:
        entry["result"] = {"home_score": int(row.home_goals), "away_score": int(row.away_goals)}
    return entry


def _form(played, teams):
    """Last 5 results per team (most recent last), from matches played so far."""
    hist = {t: [] for t in teams}
    for g in played.sort_values("date").itertuples():
        hg, ag = int(g.home_goals), int(g.away_goals)
        hist[g.home].append("W" if hg > ag else "L" if hg < ag else "D")
        hist[g.away].append("W" if ag > hg else "L" if ag < hg else "D")
    return {t: hist[t][-5:] for t in teams}


def _backtest(matches, code, target, model=None):
    """Real out-of-sample track record: fit before target-2, test the 2 seasons
    just before target (never the displayed season)."""
    test = matches[(matches.league == code)
                   & (matches.season_start >= target - 2) & (matches.season_start < target)]
    if model is None:
        model = fit_baselines(matches[matches.season_start < target - 2])[code]
    P = model.predict_batch(test["elo_diff"].to_numpy())
    y = np.where(test.home_goals > test.away_goals, 0,
                 np.where(test.home_goals < test.away_goals, 2, 1))
    base = np.tile(np.bincount(y, minlength=3) / len(y), (len(y), 1))
    d = pd.DataFrame({"ph": P[:, 0], "hw": (y == 0).astype(int)})
    cal = d.groupby(pd.cut(d.ph, [0, .2, .4, .6, .8, 1]), observed=True).agg(
        n=("hw", "size"), predicted=("ph", "mean"), actual=("hw", "mean"))
    return {
        "tournament_tested": f"{target-2}/{(target-1)%100:02d}–{target-1}/{target%100:02d} {LEAGUES[code].name}",
        "n_matches": int(len(test)),
        "model": {"a": model.a, "b": model.b, "rho": model.rho},
        "brier": round(multiclass_brier(P, y), 4),
        "log_loss": round(log_loss(P, y), 4),
        "brier_uniform_baseline": 0.6667,
        "brier_base_rate_baseline": round(multiclass_brier(base, y), 4),
        "calibration": [{"bucket": str(b), "n": int(r.n),
                         "predicted": round(r.predicted, 4), "actual": round(r.actual, 4)}
                        for b, r in cal.iterrows()],
    }


def build_league(code, target, frac_played=0.66, out_dir=OUT_DIR,
                 matches=None, market_model=None, backtest_model=None):
    cfg = LEAGUES[code]
    if matches is None:
        matches, _ = add_ratings(load_matches())

    season = (matches[(matches.league == code) & (matches.season_start == target)]
              .sort_values("date").reset_index(drop=True))
    half = max(1, cfg.n_teams // 2)
    season["matchday"] = season.index // half + 1
    season["id"] = [f"M{i+1:03d}" for i in range(len(season))]
    season["played"] = np.arange(len(season)) < int(len(season) * frac_played)

    ratings = {}                                   # preseason snapshot per team
    for g in season.itertuples():
        ratings.setdefault(g.home, g.home_elo)
        ratings.setdefault(g.away, g.away_elo)
    teams = sorted(ratings)

    model = market_model or fit_baselines(matches[matches.season_start < target])[code]
    form = _form(season[season.played], teams)

    ratings_block = [{"team": t, "elo": round(ratings[t]), "rank": i + 1, "form": form.get(t, [])}
                     for i, t in enumerate(sorted(teams, key=lambda t: -ratings[t]))]

    fixtures = [_fixture(r, ratings, model, cfg.home_adv) for r in season.itertuples()]

    fc = simulate_table(season, ratings, model, cfg.home_adv, cfg.relegation, n=N_SIMS)
    season_teams = sorted(
        [{"team": r.team, "win_title": r.win_title, "top4": r.top4, "top6": r.top6,
          "relegation": r.relegation, "exp_points": r.exp_points, "exp_rank": r.exp_rank}
         for r in fc.itertuples()], key=lambda x: -x["win_title"])
    table = [{"team": r.team, "exp_points": r.exp_points, "exp_rank": r.exp_rank}
             for r in fc.itertuples()]   # fc already sorted by exp_points

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": MODEL_VERSION,
        "league": {"code": code, "slug": cfg.slug, "name": cfg.name, "country": cfg.country},
        "ratings": ratings_block,
        "fixtures": fixtures,
        "season": {"simulations": N_SIMS, "teams": season_teams, "table": table},
        "backtest": _backtest(matches, code, target, model=backtest_model),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{cfg.slug}.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return payload, out


if __name__ == "__main__":
    import time
    t0 = time.time()
    payload, out = build_league("E0", 2024, frac_played=0.66)
    champ = payload["season"]["teams"][0]
    kb = out.stat().st_size / 1024
    played = sum("result" in f for f in payload["fixtures"])
    print(f"wrote {out} ({kb:.0f} KB) in {time.time()-t0:.1f}s")
    print(f"fixtures {len(payload['fixtures'])} ({played} played), teams {len(payload['ratings'])}")
    print(f"title favourite: {champ['team']} ({champ['win_title']:.1%})  |  "
          f"backtest Brier {payload['backtest']['brier']}")
