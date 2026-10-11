"""Assemble predictions/<slug>.json — the single artifact the website reads.

Wires the whole engine together for one league: current Elo ratings + form, a
Dixon-Coles market model for every fixture (all the betting markets the site
renders), and a Monte Carlo season forecast (title / top-4 / relegation). The
output schema matches docs/WEB_BUILD_PLAN.md and the files in web/src/data/.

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
from league_data import current_season_start, load_matches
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
    if getattr(row, "date_estimated", False):
        entry["date_estimated"] = True      # real schedule is not published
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


def _remaining_fixtures(played: pd.DataFrame, cfg, start_matchday: int) -> pd.DataFrame:
    """The fixtures a season in progress still has to play.

    football-data publishes results, not schedules — its file for the current
    season holds only matches already played, so the rest of the season is
    simply absent. These leagues are full double round-robins though, which
    pins the remainder exactly: every ordered (home, away) pair, minus the
    pairs already played. No external schedule needed.

    Dates are ESTIMATED — one round per week from the next Saturday — because
    nothing we read publishes the real schedule. The simulation ignores them
    (it only needs who plays whom); they exist so upcoming fixtures render in
    a sensible order. Rows carry date_estimated=True so the site can say so.
    """
    # Division size comes from the data, not the config: leagues resize (the
    # Super Lig went 20 -> 18 in 2025) and a stale constant would either drop a
    # team from the table or invent fixtures for a team that is not in it.
    teams = sorted(set(played.home) | set(played.away))
    if len(teams) % 2 or len(teams) < 10:
        raise ValueError(f"{cfg.code}: {len(teams)} teams is not a plausible division")
    if len(teams) != cfg.n_teams:
        print(f"    note: {cfg.name} fielded {len(teams)} teams this season, "
              f"config says {cfg.n_teams} — trusting the data")

    seen = {(r.home, r.away) for r in played.itertuples()}
    todo = [(h, a) for h in teams for a in teams if h != a and (h, a) not in seen]
    if not todo:
        return pd.DataFrame(columns=played.columns)

    # Greedily pack into rounds where no team appears twice — a real matchday.
    rounds, pool = [], todo
    while pool:
        used, this_round, rest = set(), [], []
        for h, a in pool:
            if h in used or a in used:
                rest.append((h, a))
            else:
                this_round.append((h, a))
                used.update((h, a))
        rounds.append(this_round)
        pool = rest

    # Spread the rounds evenly over what is left of the season rather than one
    # a week — real calendars use midweek rounds, and weekly spacing would push
    # fixtures past the final matchday into a month with no football in it.
    last = played.date.max()
    first = last + pd.Timedelta(days=((5 - last.weekday()) % 7) or 7)
    ends = pd.Timestamp(year=int(played.season_start.iat[0]) + 1, month=5, day=24)
    if ends <= first:
        ends = first + pd.Timedelta(weeks=len(rounds))
    step = (ends - first) / (len(rounds) - 1) if len(rounds) > 1 else pd.Timedelta(0)

    rows = []
    for i, rnd in enumerate(rounds):
        when = first + step * i
        for home, away in rnd:
            rows.append({
                "date": when, "time": "15:00",
                "league": cfg.code, "league_name": cfg.name,
                "season": played.season.iat[0], "season_start": played.season_start.iat[0],
                "home": home, "away": away,
                "played": False, "matchday": start_matchday + i + 1,
                "date_estimated": True,
            })
    return pd.DataFrame(rows)


def build_league(code, target, frac_played=0.66, out_dir=OUT_DIR,
                 matches=None, market_model=None, backtest_model=None,
                 live_ratings=None):
    cfg = LEAGUES[code]
    if matches is None:
        matches, finals = add_ratings(load_matches())
        live_ratings = live_ratings or finals.get(code)

    season = (matches[(matches.league == code) & (matches.season_start == target)]
              .sort_values("date").reset_index(drop=True))
    half = max(1, len(set(season.home) | set(season.away)) // 2)
    season["matchday"] = season.index // half + 1
    season["date_estimated"] = False
    live = target >= current_season_start()

    if live:
        # Every row football-data has for a season in progress is a result; the
        # fixtures still to come are absent and must be derived.
        season["played"] = True
        season = pd.concat(
            [season, _remaining_fixtures(season, cfg, int(season.matchday.max()))],
            ignore_index=True)
    else:
        # Demo/backtest build: replay a finished season from a mid-season cutoff.
        season["played"] = np.arange(len(season)) < int(len(season) * frac_played)

    season["id"] = [f"M{i+1:03d}" for i in range(len(season))]

    ratings = {}                                   # preseason snapshot per team
    for g in season[season.played].itertuples():
        ratings.setdefault(g.home, g.home_elo)
        ratings.setdefault(g.away, g.away_elo)
    teams = sorted(set(season.home) | set(season.away))
    for t in teams:
        ratings.setdefault(t, 1500.0)

    if live and live_ratings is not None:
        # A live forecast has to rate teams as they are NOW. The preseason
        # snapshot above ignores every match already played this season, which
        # is the whole point of forecasting mid-season.
        ratings = {t: float(live_ratings.get(t, 1500.0)) for t in teams}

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

    # When the newest RESULT is from, as opposed to when the build ran. The
    # two drifted three weeks apart in October 2026 while football-data
    # published nothing, and the site went on advertising the build time —
    # technically true, and silent about forecasting from stale results.
    done = season[season.played]
    data_through = f"{done.date.max():%Y-%m-%d}" if len(done) else None

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data_through": data_through,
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
