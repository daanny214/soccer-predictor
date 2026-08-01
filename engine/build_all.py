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
from league_data import load_matches
from leagues import LEAGUES
from ratings import add_ratings

TARGET = 2024      # latest season we have (2024/25)
FRAC = 0.66        # forecast from ~2/3 through, like an in-season deployment


def build_all(target=TARGET, frac=FRAC):
    t0 = time.time()
    matches, _ = add_ratings(load_matches())
    market = fit_baselines(matches[matches.season_start < target])          # fit once
    backtest = fit_baselines(matches[matches.season_start < target - 2])    # fit once
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    index = []
    print(f"building {len(LEAGUES)} leagues (target {target}/{(target+1)%100}, {int(frac*100)}% played):\n")
    for code, cfg in LEAGUES.items():
        payload, out = build_league(code, target, frac, matches=matches,
                                    market_model=market[code], backtest_model=backtest[code])
        champ = payload["season"]["teams"][0]
        releg = min(payload["season"]["teams"], key=lambda t: t["exp_points"])
        index.append({"code": code, "slug": cfg.slug, "name": cfg.name, "country": cfg.country})
        print(f"  {cfg.name:<15} {out.name:<20} favourite {champ['team']:<16} "
              f"{champ['win_title']:>4.0%}   Brier {payload['backtest']['brier']}")

    (OUT_DIR / "index.json").write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": payload["model_version"],
        "leagues": index,
    }, indent=2, ensure_ascii=False))
    print(f"\nbuilt {len(index)} leagues + index.json in {time.time()-t0:.1f}s -> {OUT_DIR}/")
    return index


if __name__ == "__main__":
    build_all()
