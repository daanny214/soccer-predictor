# Pivot Plan: World Cup → Club Leagues

**Status:** ✅ done — shipped September 2026. Kept as the record of what
changed and why; it is history now, not a to-do list.

> **October 2026:** the World Cup code this describes (`build.py`,
> `simulate.py`, `fixtures_2026.py`, `live_results.py`, `backtest.py`,
> `evaluate.py` and the international-results loader in `elo.py`) has been
> removed from the repo. It survives in git history before that change.
**Goal:** point the existing engine at a club league (Premier League, La Liga, etc.)
and forecast the **final league table** instead of a knockout trophy.

**How it landed:** eight leagues rather than one — Premier League, La Liga,
Serie A, Bundesliga, Ligue 1, Eredivisie, Primeira Liga, Süper Lig. The
engine forecasts the season being played, rebuilt daily by CI. Two things
this plan did not anticipate: football-data publishes results but not
schedules, so the remaining fixtures are derived from the round-robin, and
`live_results.py` was not adapted — live scores are fetched client-side from
ESPN's league scoreboards instead, and are display-only.

The World Cup 2026 is over and the engine called it correctly (predicted Spain,
Spain won). Rather than let the project go dormant, we repurpose the same
proven engine for club football — which runs year-round.

---

## TL;DR

- **~70% of the code carries over unchanged.** The hard, clever part (the
  scoreline model + every betting market) is football-agnostic.
- **Three things are World-Cup-specific and must change:** the data source,
  the competition structure (knockout bracket → round-robin season table),
  and the Monte Carlo simulation.
- **Two people, two tracks.** Daniel owns the **engine** (Python), teammate
  owns the **web** (Next.js/TypeScript). They meet at one file:
  `predictions.json`.
- **The single most important step is Step 1: freeze the `predictions.json`
  schema.** Once it's frozen, both people work in parallel and never block
  each other — the web builds against a sample file while the engine produces
  the real one.

---

## What stays vs. what changes

| Piece | File | Verdict |
|---|---|---|
| Elo rating engine | `engine/elo.py` | **Reuse** (re-tune constants for clubs) |
| Scoreline + all markets (Dixon-Coles, 1X2, goals, BTTS, handicaps…) | `engine/match_model.py` | **Reuse as-is** ✅ |
| Data source | martj42 internationals CSV | **Replace** → club results source |
| Competition structure | `engine/fixtures_2026.py` (groups + bracket) | **Replace** → league config (teams + schedule) |
| Simulation | `engine/simulate.py` (bracket Monte Carlo) | **Rewrite** → season-table Monte Carlo |
| Backtest / validation | `engine/backtest.py`, `evaluate.py` | **Adapt** → test on a past finished season |
| Live results feed | `engine/live_results.py` | **Adapt** → league live scores |
| Pipeline orchestrator | `engine/build.py` | **Adjust** → new fixtures + new sim output |
| Match pages, markets UI, score grid, prob bars | most of `web/src/components/*` | **Reuse as-is** ✅ |
| Bracket view | `web/src/components/Bracket.tsx` | **Replace** → league table |
| Group pages, forecast (cup race) | `web/src/app/group/`, `forecast/` | **Rework** → matchdays + title/top-4/relegation |

---

## The hand-off contract: `predictions.json`

This one file is the entire interface between engine and web. The engine
**writes** it; the web **reads** it (`web/src/lib/data.ts`, typed in
`web/src/lib/types.ts`). Getting its shape agreed up front is what lets the
two tracks run in parallel.

### Today (World Cup)
```
ratings[]     → { team, group, elo, rank, form }
fixtures[]    → { id, stage, group, ...home/away, probs, markets…, result? }
tournament    → { teams[{ win_group, advance, reach_r16…win_cup }], groups[] }
backtest      → { brier, log_loss, calibration, holdout }
```

### Proposed (League) — only the **bold** parts change
```
ratings[]     → { team, elo, rank, form }            // drop "group"
fixtures[]    → { id, MATCHDAY, ...home/away, probs, markets…, result? }
                // "stage"/"group" → "matchday"; markets block UNCHANGED ✅
SEASON        → { teams[{ WIN_TITLE, TOP4, TOP6, RELEGATION, exp_points,
                          exp_rank }],
                  EXPECTED_TABLE[{ team, exp_points, exp_rank }] }
backtest      → same shape, tested on a completed past season
```

**Action:** agree these field names in Step 1 and write one small
`sample-predictions.json` by hand. The web team builds against that sample
immediately, before the real engine output exists.

---

## The flow (ordered steps)

### Step 1 — Decide + freeze the contract  ·  *both, together*  ·  ~half a day
- Pick the first league (start with **one**, e.g. Premier League).
- Agree the `predictions.json` field names above.
- Commit a hand-written `sample-predictions.json`.
- 🔑 After this step the two tracks are independent.

### ENGINE track — *Daniel*

**Step 2 — Data ingestion** · ~1 day
- New source for club results. Recommended: **football-data.co.uk** — free
  CSV per league per season, results + odds, history back to the 1990s, no
  API key. It's the direct analog of today's `results.csv`.
- Write a loader (mirrors `elo.load_results()`), normalise team names.

**Step 3 — Elo for clubs** · ~half a day
- Reuse `elo.py`. Re-tune for club football:
  - Home advantage is **larger and steadier** than internationals (fixed home
    stadiums) → re-fit `HOME_ADV`, don't reuse the international value.
  - **Promotion/relegation:** each season the teams change. Newly promoted
    sides have no top-flight Elo → need an init rule (start at a "promoted"
    baseline or carry their lower-division rating).

**Step 4 — Rewrite the simulation** · ~2 days · *the main task*
- Replace bracket logic with a **round-robin season**: sample every remaining
  fixture (home & away vs. everyone), tally points, sort the table by
  points → goal difference → goals (league tiebreakers).
- Output per team: P(win title), P(top 4 / Champions League), P(top 6 /
  Europe), P(relegation), expected points, expected finish — plus the full
  projected final table.
- `match_model.py` is reused untouched to price each simulated match.

**Step 5 — Backtest** · ~1 day
- Point `backtest.py` at a **completed past season** (e.g. last season's PL),
  replay it match-by-match, report Brier / log-loss / calibration — same trust
  metrics that made the World Cup version credible.

**Step 6 — Wire up `build.py`** · ~half a day
- Swap the fixtures loader and the sim output; keep `fixture_block()` and all
  the market computation. Emit the frozen schema.
- Adapt `live_results.py` to a league live-score feed.

### WEB track — *teammate* (runs in parallel from Step 1)

**Step A — Types + data layer** · ~half a day
- Update `types.ts` (`Fixture.matchday`; new `Season`/table types) and
  `data.ts` (group helpers → matchday + table helpers). Build against the
  sample file.

**Step B — Table + forecast views** · ~2 days
- `Bracket.tsx` → new `LeagueTable.tsx` (projected standings with title / top-4
  / relegation probability bars).
- Forecast page: cup race → **title race + top-4 + relegation battle**.
- Group pages → matchday / gameweek view.
- Match pages, score grid, markets panels, prob bars — **reused as-is**.

**Step C — Copy + branding** · ~half a day
- Update `how-it-works`, `track-record`, `responsible`, homepage copy from
  "World Cup" to the league. Keep the honest-estimates framing.

### Step 7 — Integrate + ship  ·  *both*  ·  ~1 day
- Engine's real output replaces the sample file; web should "just work" if the
  contract held.
- Sanity-check calibration on the backtest before publishing.
- Update the daily **GitHub Action** to refresh the league (schedule + odds
  change often, so a daily rebuild still makes sense).

---

## Rough size

| Track | Effort |
|---|---|
| Engine (Daniel) | ~5–6 days |
| Web (teammate)  | ~3 days |
| Together (Steps 1 & 7) | ~1.5 days |

Tracks overlap, so **calendar time ≈ the engine track (~1 to 1.5 weeks)**,
not the sum.

---

## Designing for "a lot of leagues" (do this cheaply)

We'll add more leagues later, so build Step 2–6 with **league as a parameter**
(a small config: name, data URL, promotion rule, home-advantage), and emit one
file per league (e.g. `web/public/data/premier-league.json`). Then adding
La Liga, Serie A, etc. is just **a new config entry + a fresh backtest** — no
new code. But we still prove **one league end-to-end first** before expanding.

---

## Open questions for the team

1. **First league?** (Recommend Premier League — biggest audience, best data.)
2. **Where does the JSON live** once there are several leagues — keep importing
   one file, or move to `web/public/data/<league>.json` fetched per page?
3. **Keep the DannyStats brand** and just widen it to club football? (Recommended.)
