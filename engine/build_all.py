"""Build predictions for every league — the refresh entry point.

Loads and rates all matches once and fits the market + backtest models once,
then writes predictions/<slug>.json for each league plus a predictions/index.json
the site uses to list them. This is what a daily CI job runs.
    engine/.venv/bin/python engine/build_all.py
"""

import json
import time
from datetime import datetime, timezone

from baseline import fit_baselines
from build_league import OUT_DIR, build_league
from league_data import current_season_start, load_matches
from leagues import LEAGUES
from ratings import add_ratings

FRAC = 0.66        # only used when replaying a FINISHED season (demo/backtest)


def build_all(target=None, frac=FRAC):
    """Build every league for `target` (default: the season being played now).

    Passing an older, finished season replays it from `frac` of the way through
    — that is the demo/backtest mode. Left to default this forecasts the live
    season from the matches actually played, and cannot go stale.
    """
    target = current_season_start() if target is None else target
    live = target >= current_season_start()
    t0 = time.time()
    matches, finals = add_ratings(load_matches())
    market = fit_baselines(matches[matches.season_start < target])          # fit once
    backtest = fit_baselines(matches[matches.season_start < target - 2])    # fit once
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    index = []
    mode = "live" if live else f"{int(frac * 100)}% played"
    print(f"building {len(LEAGUES)} leagues (target {target}/{(target+1)%100}, {mode}):\n")
    for code, cfg in LEAGUES.items():
        payload, out = build_league(code, target, frac, matches=matches,
                                    market_model=market[code], backtest_model=backtest[code],
                                    live_ratings=finals.get(code))
        champ = payload["season"]["teams"][0]
        releg = min(payload["season"]["teams"], key=lambda t: t["exp_points"])
        index.append({"code": code, "slug": cfg.slug, "name": cfg.name, "country": cfg.country})
        done = sum("result" in f for f in payload["fixtures"])
        print(f"  {cfg.name:<15} {out.name:<20} favourite {champ['team']:<16} "
              f"{champ['win_title']:>4.0%}   {done:>3}/{len(payload['fixtures'])} played   "
              f"Brier {payload['backtest']['brier']}")

    (OUT_DIR / "index.json").write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": payload["model_version"],
        "leagues": index,
    }, indent=2, ensure_ascii=False))
    print(f"\nbuilt {len(index)} leagues + index.json in {time.time()-t0:.1f}s -> {OUT_DIR}/")
    return index


if __name__ == "__main__":
    build_all()
