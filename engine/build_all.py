"""Build predictions for every league — the refresh entry point.

Loads and rates all matches once and fits the market + backtest models once,
then writes predictions/<slug>.json for each league plus a predictions/index.json
the site uses to list them. This is what a daily CI job runs.
    engine/.venv/bin/python engine/build_all.py
"""

import json
import time
from datetime import date, datetime, timezone

from baseline import fit_baselines
from build_league import OUT_DIR, build_league
from league_data import current_season_start, load_matches
from leagues import LEAGUES
from ratings import add_ratings

FRAC = 0.66        # only used when replaying a FINISHED season (demo/backtest)
STALE_AFTER_DAYS = 14   # longer than any international break, so a gap this
                        # wide means the source has stopped publishing


def days_stale(data_through: str | None, today: date | None = None) -> int | None:
    """Days since a league's newest result. None when nothing has been played.

    Separate from the reporting below so it can be tested: this is the number
    that decides whether a build is forecasting on current football or on
    results that stopped arriving.
    """
    if not data_through:
        return None
    day = datetime.strptime(data_through, "%Y-%m-%d").date()
    return ((today or datetime.now(timezone.utc).date()) - day).days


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

    index, stale = [], []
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
        stale.append((cfg.name, payload["data_through"]))
        print(f"  {cfg.name:<15} {out.name:<20} favourite {champ['team']:<16} "
              f"{champ['win_title']:>4.0%}   {done:>3}/{len(payload['fixtures'])} played   "
              f"through {payload['data_through']}   "
              f"Brier {payload['backtest']['brier']}")

    # The newest result anywhere, so the site can state what the forecasts are
    # actually built on next to when the build ran.
    through = max((t for _, t in stale if t), default=None)

    (OUT_DIR / "index.json").write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data_through": through,
        "model_version": payload["model_version"],
        "leagues": index,
    }, indent=2, ensure_ascii=False))
    print(f"\nbuilt {len(index)} leagues + index.json in {time.time()-t0:.1f}s -> {OUT_DIR}/")

    # A build can succeed perfectly and still be forecasting from results that
    # stopped arriving weeks ago. Say so rather than let a fresh timestamp
    # imply fresh football.
    if live:
        aged = [(name, through, days_stale(through)) for name, through in stale]
        worst = [x for x in aged if x[2] is not None and x[2] > STALE_AFTER_DAYS]
        if worst:
            print(f"\nWARNING: no new results for over {STALE_AFTER_DAYS} days — "
                  "the source has stopped publishing, and these forecasts are "
                  "built on old football:")
            for name, through, days in sorted(worst, key=lambda x: -x[2]):
                print(f"  {name:<15} last result {through}  ({days} days ago)")

    return index


if __name__ == "__main__":
    build_all()
