# World Cup Predictor — Project Specification

> **Working title.** Rename/brand later (candidates: *BracketIQ*, *KickOdds*, *GroupStage*, *ElevenPredict*).

**Status:** 📦 historical — this is the *World Cup* specification, delivered
in full and then superseded. The project now forecasts eight European club
leagues; see [LEAGUE_PIVOT_PLAN.md](LEAGUE_PIVOT_PLAN.md) for what changed
and the [README](../README.md) for what the project is today. Kept because
the modelling decisions here (Elo, Dixon-Coles, calibration, the honesty
rules) all carried over.
**Owner:** Daniel
**Last updated:** 2026-06-11 — superseded 2026-09

> **October 2026:** the World Cup code this describes (`build.py`,
> `simulate.py`, `fixtures_2026.py`, `live_results.py`, `backtest.py`,
> `evaluate.py` and the international-results loader in `elo.py`) has been
> removed from the repo. It survives in git history before that change.

---

## 1. What this is (and what it is NOT)

A web app that publishes **data-driven probability estimates** for FIFA World Cup matches and the tournament as a whole. Users visit to see, for each fixture, the modelled chance of each outcome — and for the tournament, each team's chance of advancing or winning the cup.

**This is an analytics / insights product, not a "guaranteed wins" betting system.**

| It IS | It is NOT |
|---|---|
| A statistical model that estimates probabilities | A system that "beats the bookmakers" |
| Transparent about uncertainty and method | A source of "sure odds" or guaranteed tips |
| Comparable to FiveThirtyEight / Opta forecasts | A licensed betting or gambling operator |
| Free insight people can factor into their own decisions | Financial advice |

**Why this framing matters:** bookmaker odds are one of the most efficient prediction markets in existence. No public model reliably profits against the closing line after the ~5–8% margin. Marketing this as guaranteed wins would be dishonest, would burn users, and would attract regulators. We position it as **honest probabilities**, which is a real, defensible, and interesting product.

---

## 2. Goals & non-goals

### Goals
- Produce **well-calibrated** probabilities for every World Cup match (win / draw / loss, over-under 2.5 goals, both-teams-to-score).
- Produce **tournament-level** forecasts via simulation (group standings, advancement %, "win the cup" %).
- Serve them on a fast, SEO-friendly public website that updates after each match day.
- Be **honest and measurable** — every forecast is backed by a published backtest showing the model's historical accuracy.

### Non-goals (v1)
- User accounts, saved bets, or bet tracking.
- Real-money transactions or bookmaker integration.
- Live in-play / minute-by-minute updating during a match.
- Sports other than the World Cup (could extend later to Euros, AFCON, club leagues).
- A mobile app (responsive web only for v1).

---

## 3. Target users

- Football fans who want a smarter view of the tournament than gut feeling.
- People who bet recreationally and want probability context (with clear responsible-gambling framing).
- Content/SEO traffic — people googling "[Team] vs [Team] prediction" during the tournament.

---

## 4. Core features

### 4.1 Match predictions
For every fixture:
- **1X2**: P(home win), P(draw), P(away win) — shown as a probability bar.
- **Goals markets**: P(over 2.5), P(under 2.5), P(both teams to score).
- **Most likely scorelines**: top 3–5 exact scores with probabilities.
- **Model confidence**: a plain-language band (e.g. "close match" vs "strong favourite").
- **Why**: short auto-generated rationale ("France rated 120 Elo points above Senegal; home-neutral venue").

### 4.2 Tournament forecast (the headline feature)
Driven by Monte Carlo simulation of the whole bracket:
- **Per team**: % to win their group, % to advance from group, % to reach R16/QF/SF/Final, **% to win the World Cup**.
- **Predicted group tables**: expected final standings per group.
- **Bracket / "race to the cup" visualisation**: how the knockout tree is likely to flow.
- **Live re-forecast**: after each match day the numbers update (Brazil's title odds move as results come in).

### 4.3 Team pages
- Current Elo rating + rank, recent form, full fixture list with predictions, tournament outlook.

### 4.4 Transparency / trust
- A **"How it works"** page explaining the method in plain English.
- A **"Track record"** page showing the live backtest (calibration curve, Brier score) — proves the model isn't guessing.
- Prominent responsible-gambling + "estimates not guarantees" disclaimers.

---

## 5. The prediction engine (methodology)

The engine is plain numpy/pandas — **no heavy ML framework**. Three components:

### 5.1 Elo rating model
Every national team carries an Elo rating. The international-football standard.

**Update after a match:**
```
R_new = R_old + K · G · (S_actual − S_expected)
```
- `S_actual` = 1 (win), 0.5 (draw), 0 (loss)
- `S_expected` (for team A vs B):
  ```
  E_A = 1 / (1 + 10^((R_B − R_A + H) / 400))
  ```
  `H` = home advantage in Elo points (~100 for a true home game, **0 at neutral World Cup venues**; small boost for host nations).
- `K` = base weight scaled by **match importance**: World Cup finals match ≫ qualifier ≫ friendly. (e.g. WC finals K≈60, qualifier K≈40, friendly K≈20.)
- `G` = **goal-difference multiplier**: `1` for a 1-goal/draw, `1.5` for 2, `(11+GD)/8` for 3+. Rewards decisive wins.

Ratings are computed by replaying the entire history chronologically. Teams start at 1500 (or seeded from a known Elo snapshot for faster convergence).

### 5.2 Match outcome model
Elo gives a win-expectancy, not a W/D/L split or goal markets. To get those:
1. Fit a mapping from **Elo difference → expected goals** for each side (regression on historical results).
2. Feed each side's expected goals into a **Poisson** model, with a **Dixon-Coles low-score correction** (real football has more 0-0/1-0/1-1 than naive Poisson predicts).
3. This yields a full **scoreline probability matrix**, which we sum into:
   - 1X2 (home/draw/away)
   - Over/Under 2.5
   - BTTS
   - Top exact scorelines

### 5.3 Tournament Monte Carlo simulation
Simulate the **2026 format** (48 teams → 12 groups of 4):
- For each of **N = 50,000** simulations:
  1. Play all group matches by sampling outcomes from the match model.
  2. Compute standings with correct **FIFA tiebreakers** (points → goal difference → goals scored → head-to-head → fair-play → draw).
  3. Advance **top 2 from each group (24) + 8 best third-placed teams = 32** into the Round of 32.
  4. Simulate the knockout bracket to a champion (extra time / penalties modelled as a near-coin-flip weighted slightly by rating).
- Tally across all sims → each team's probability of reaching each stage and winning the cup.

### 5.4 Backtest (the honesty layer — non-negotiable)
Before anything ships, train Elo on data up to a past tournament and predict it. Measure:
- **Brier score** (multiclass W/D/L) — lower is better.
- **Log-loss**.
- **Calibration curve** — do matches we call 70% actually happen ~70% of the time?
- **ROI vs historical closing odds** where available — the real-world test.
- **Baselines** to beat/compare: bookmaker closing odds (gold standard, we won't beat it), FIFA-ranking-only, coin-flip.

The backtest output is published on the public "Track record" page.

---

## 6. Data

### 6.1 Source
- **`martj42/international-football-results`** (GitHub) — `results.csv`: every international match since 1872. Fields: `date, home_team, away_team, home_score, away_score, tournament, city, country, neutral`. Free, clean, no API key.
- **2026 fixtures & groups**: the draw is done; group assignments and the match schedule are fixed and can be encoded directly.
- *(Optional later)* a live odds API to power the ROI backtest and an "our model vs the market" comparison.

### 6.2 Pipeline
```
results.csv  ──>  elo.py (replay history → current ratings)
                    │
                    ├─> predict.py (per-fixture probabilities)
                    └─> simulate.py (Monte Carlo bracket → advancement %)
                                  │
                                  ▼
                          predictions.json   (the single artifact the website reads)
```
Re-run after each match day (append new results → recompute). It's a **scheduled job, not an always-on server**.

---

## 7. Architecture

```
[ martj42 results.csv ]  +  [ 2026 fixtures/groups (encoded) ]
            │
            ▼
   Python engine  (Elo + Poisson/Dixon-Coles + Monte Carlo + backtest)
            │   runs on a schedule (after each match day)
            ▼
   predictions.json  /  Postgres
            │
            ▼
   Next.js app  (Server Components read the data directly — no separate API service)
            │
            ▼
   Users (responsive web)
```

Key principle: **predictions are precomputed.** The website serves static-ish data; there's no live ML inference per request. This makes it cheap, fast, and simple.

---

## 8. Tech stack

| Layer | Choice | Notes |
|---|---|---|
| Engine | **Python 3.11+**, **pandas**, **numpy**, **pytest** | No TF/PyTorch — Elo + Monte Carlo is pure numpy/pandas |
| Frontend | **Next.js (App Router) + React + TypeScript** | SEO-friendly SSR/ISR; matches existing skillset |
| Styling | **Tailwind CSS** | |
| Charts/viz | **SVG / Recharts** | probability bars, bracket tree, calibration curve |
| Data store | **`predictions.json`** at launch → **Postgres** when accounts/history are added | dataset is tiny |
| API | **None separate** at launch — Next.js Server Components / route handlers read the data. **FastAPI** only if a public API is needed later | |
| Hosting | **Vercel** (frontend) + **GitHub Actions cron** (engine re-run + redeploy) | near-zero cost to start |

---

## 9. Data model (`predictions.json`)

```jsonc
{
  "generated_at": "2026-06-11T08:00:00Z",
  "model_version": "elo-dc-1.0",
  "ratings": [
    { "team": "Brazil", "elo": 2069, "rank": 1, "form": ["W","W","D","W","L"] }
  ],
  "fixtures": [
    {
      "id": "M01",
      "stage": "group",
      "group": "A",
      "date": "2026-06-11T20:00:00Z",
      "venue": "Estadio Azteca",
      "neutral": false,
      "home": "Mexico",
      "away": "...",
      "probs": { "home": 0.46, "draw": 0.28, "away": 0.26 },
      "goals": { "over25": 0.51, "under25": 0.49, "btts": 0.54 },
      "scorelines": [ { "score": "1-0", "p": 0.11 }, { "score": "2-1", "p": 0.09 } ],
      "confidence": "slight_favourite",
      "rationale": "Mexico +90 Elo, home advantage."
    }
  ],
  "tournament": {
    "simulations": 50000,
    "teams": [
      {
        "team": "Brazil",
        "win_group": 0.61, "advance": 0.93,
        "reach_r16": 0.93, "reach_qf": 0.64, "reach_sf": 0.41,
        "reach_final": 0.26, "win_cup": 0.16
      }
    ],
    "groups": [
      { "group": "A", "expected_table": [ { "team": "...", "exp_points": 6.4 } ] }
    ]
  },
  "backtest": {
    "tournament_tested": "2022",
    "brier": 0.198, "log_loss": 0.61,
    "calibration": [ { "bucket": "60-70%", "predicted": 0.65, "actual": 0.63 } ],
    "vs_bookmaker_brier": 0.190
  }
}
```

---

## 10. Frontend pages

| Route | Page | Content |
|---|---|---|
| `/` | Home | Headline title-odds, today's fixtures with probability bars, link to full forecast |
| `/fixtures` | All fixtures | Filter by group/stage/date; each row shows the 1X2 bar |
| `/match/[id]` | Match detail | Full probabilities, goals markets, top scorelines, rationale, both teams' form |
| `/forecast` | Tournament forecast | Per-team win-cup %, advancement table, bracket viz |
| `/group/[x]` | Group page | Predicted standings, group fixtures |
| `/team/[slug]` | Team page | Elo + rank, form, fixtures, tournament outlook |
| `/how-it-works` | Method | Plain-English explanation of Elo + simulation |
| `/track-record` | Backtest | Live calibration curve, Brier score, "vs the market" |
| `/responsible` | Responsible gambling | Disclaimers, helplines, 18+ |

Every prediction surface carries a persistent **"Estimates, not guarantees · 18+"** disclaimer.

---

## 11. Ops / refresh

- **GitHub Action** (cron, runs nightly + after each match day): pulls latest results, re-runs `elo.py → predict.py → simulate.py`, writes `predictions.json`, commits, triggers Vercel redeploy (or ISR revalidation).
- No always-on infrastructure. Engine run takes seconds.

---

## 12. Legal & responsible gambling (must address before monetizing)

- **Nigeria**: prediction/tipster products sit near gambling regulation — National Lottery Regulatory Commission (NLRC) oversight, advertising restrictions. Get a quick legal read before charging money or running ads.
- **Framing**: never use "sure odds", "guaranteed", "fixed". Always "estimated probability", "modelled forecast".
- **Required on-site**: 18+ notice, responsible-gambling helpline links, clear "not financial advice" + "estimates not guarantees" disclaimer, no targeting of minors.
- **Data licensing**: confirm the results dataset licence permits commercial use (martj42 is openly licensed; verify before launch).

---

## 13. Phased build plan

| Phase | Deliverable | Build estimate |
|---|---|---|
| **1 — Engine + backtest** | Elo ratings, match probabilities, Monte Carlo bracket, calibration backtest → `predictions.json` | ~½ day |
| **2 — Data/refresh pipeline** | JSON schema finalised, GitHub Action cron | ~2 hours |
| **3 — Next.js frontend** | All pages, probability bars, bracket viz, disclaimers | ~1–2 days |
| **4 — Deploy + SEO + analytics** | Vercel, cron wiring, meta tags, analytics | ~½ day |

**Functional MVP people can use: ~2–3 focused days** (faster with quick feedback loops; calendar time depends on review cadence).
**Production-grade** (Postgres, accounts, SEO that ranks, compliance review, load test): **+3–5 days**.

> The engine (the "algorithm") is the *quick* part — about a day. The product around it is the bulk of the work.

---

## 14. Success metrics

- **Model quality**: Brier score within ~5% of the bookmaker closing line (we won't beat it, but close = credible).
- **Calibration**: predicted vs actual within ±5% across confidence buckets.
- **Product**: returning visitors during the tournament; pages-per-session; search ranking for "[team] vs [team] prediction".

---

## 15. Risks & honest unknowns

- **Sparse international data** → genuine model uncertainty (especially newly-qualified / rarely-played teams in the 48-team format). We surface this as honest "low confidence", not hidden.
- **The market is unbeatable** → product value is *insight and presentation*, not edge. Set expectations accordingly.
- **Timeliness** → the 2026 tournament is already underway; the live-forecast value decays as the tournament progresses. Front-load the build.
- **Regulatory** → don't monetize until the legal read is done.

---

## 16. Future / out of scope for v1

- User accounts, prediction leagues, "beat the model" games.
- Other tournaments (Euros, AFCON, Champions League).
- Live in-play forecasting.
- A public API (FastAPI) for third parties.
- Mobile app.
- Paid tier / subscriptions (only after legal clearance).
