# World Cup Predictor

Data-driven probability forecasts for the 2026 FIFA World Cup — match
probabilities (1X2, goals markets, scorelines) and a 50,000-run Monte Carlo
tournament forecast, published as honest, calibrated estimates. **Estimates,
not guarantees.** See [docs/PROJECT_SPEC.md](docs/PROJECT_SPEC.md) for the
full specification.

## How it works

Elo ratings (replayed over every international since 1872) → Poisson +
Dixon-Coles scoreline model → Monte Carlo simulation of the full 48-team
bracket. Pure numpy/pandas, no ML frameworks. Validated walk-forward on
5,836 competitive internationals (2018+) and backtested on World Cup 2022 —
both published in the output.

## Engine

```bash
cd engine
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
curl -sSL -o data/results.csv \
  https://raw.githubusercontent.com/martj42/international_results/master/results.csv
.venv/bin/python build.py        # writes ../predictions.json (~10s)
.venv/bin/python -m pytest tests/ -q
```

`predictions.json` is the single artifact the website reads. A GitHub
Action ([.github/workflows/refresh.yml](.github/workflows/refresh.yml))
re-runs the engine daily at 07:00 UTC and commits the result.

| File | Role |
|---|---|
| `engine/elo.py` | Elo replay (importance-scaled K, goal-diff multiplier) |
| `engine/match_model.py` | Elo diff → expected goals → Dixon-Coles scoreline matrix |
| `engine/simulate.py` | 50k-sim Monte Carlo of the 2026 bracket, FIFA tiebreakers |
| `engine/backtest.py` | World Cup 2022 backtest (Brier, log-loss, calibration) |
| `engine/evaluate.py` | Walk-forward validation + parameter grid search |
| `engine/fixtures_2026.py` | Groups, schedule, knockout bracket encoding |
| `engine/build.py` | Pipeline orchestrator → `predictions.json` |

## Data

Match history: [martj42/international_results](https://github.com/martj42/international_results)
(CC0). Downloaded fresh on each engine run, not committed.
