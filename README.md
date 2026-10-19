# Soccer Predictor

Probability forecasts for eight of Europe's top football leagues — match odds
(1X2, goals markets, scorelines) and a 20,000-run Monte Carlo season
simulation giving each club its title, top-four and relegation chances.
Published as honest, calibrated estimates with the track record attached.
**Estimates, not guarantees.**

Live at **[dannystats.vercel.app](https://dannystats.vercel.app)**.

| League | Country | League | Country |
|---|---|---|---|
| Premier League | England | Eredivisie | Netherlands |
| La Liga | Spain | Primeira Liga | Portugal |
| Serie A | Italy | Süper Lig | Turkey |
| Bundesliga | Germany | Ligue 1 | France |

## How it works

Every league gets its own Elo pool, replayed over 20+ seasons, with ratings
regressed toward the mean between seasons and promoted sides starting below
average. A per-league Poisson + Dixon-Coles model turns an Elo difference
into a full scoreline matrix, which is where every market on the site comes
from. The season forecast samples each unplayed match from that matrix 20,000
times and builds the final table each run.

Forecasts are rebuilt from the matches actually played, so they move as the
season does. A team's rating going into a fixture never sees that fixture's
result.

```
football-data.co.uk CSVs
  -> league_data.py    clean, unified match table (8 leagues, 2005-present)
  -> ratings.py        per-league Elo replay, pre-match ratings only
  -> baseline.py       Dixon-Coles market model per league
  -> build_league.py   fixtures + every market, and the remaining schedule
  -> simulate_season.py  20,000-run Monte Carlo of the final table
  -> predictions/<slug>.json
```

### The machine learning part

`ml_model.py` trains a `HistGradientBoostingClassifier` on pre-match features
(`features.py` — every rolling window shifted a match so nothing sees its own
result). `benchmark.py` then scores it strictly out-of-sample against three
reference points on the same test matches: the base rate as a floor, the
Dixon-Coles baseline as the model to beat, and bookmaker odds as the
practical ceiling.

The published forecasts currently come from the Dixon-Coles baseline
(`model_version: elo-dc-league-1.0`); the ML model is benchmarked beside it
rather than shipped over it.

### Fixtures still to be played

football-data publishes results, not schedules, so its current-season file
holds only matches already played. These are full double round-robins, which
pins the rest exactly: every ordered (home, away) pair minus the pairs already
played. **The pairings are exact; the dates are estimated** — spread evenly to
the end of the season and tagged `date_estimated`, which the site surfaces as
"week of ...". The simulation never reads a date, only who plays whom.

## Running it

```bash
cd engine
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python build_all.py        # all 8 leagues -> ../predictions/ (~1 min)
.venv/bin/python -m pytest tests/ -q
cp ../predictions/*.json ../web/src/data/
```

Match CSVs download on demand and are cached under `engine/data/` (gitignored).
The season in progress is re-fetched every run; finished seasons never change,
so they are cached permanently.

```bash
cd web && npm install && npm run dev   # http://localhost:3000
```

A GitHub Action ([.github/workflows/refresh.yml](.github/workflows/refresh.yml))
runs the whole pipeline daily at 06:00 UTC and commits only when a forecast
has actually moved.

## Layout

| Path | Role |
|---|---|
| `engine/leagues.py` | the eight leagues — size, relegation places, home advantage |
| `engine/league_data.py` | download + clean football-data CSVs into one table |
| `engine/elo.py` | the Elo formulas: win expectancy and goal-margin multiplier |
| `engine/ratings.py` | per-league Elo replay (pre-match ratings, no leakage) |
| `engine/match_model.py` | Elo diff -> expected goals -> Dixon-Coles scoreline matrix |
| `engine/baseline.py` | fit the per-league Dixon-Coles market model |
| `engine/features.py` | pre-match features for the ML model |
| `engine/ml_model.py` | gradient-boosting match model |
| `engine/benchmark.py` | ML vs Dixon-Coles vs bookmaker, out-of-sample |
| `engine/simulate_season.py` | Monte Carlo of the final league table |
| `engine/build_league.py` | assemble one league's `predictions/<slug>.json` |
| `engine/build_all.py` | build every league — the refresh entry point |
| `web/` | Next.js site; reads `web/src/data/<slug>.json` |

Two files carried over from the 2026 World Cup engine this grew out of:
`engine/elo.py` (the Elo formulas `ratings.py` uses) and
`engine/match_model.py` (the Dixon-Coles goals model). The rest of the World
Cup engine was removed in October 2026; it is in the git history if ever
needed.

## Data

Match history: [football-data.co.uk](https://www.football-data.co.uk/) —
results, closing odds and match stats per division per season. Downloaded on
demand, not committed. Live scores on the site come from ESPN's public league
scoreboards and are display-only: they never feed the model.
