# Web Build Plan — World Cup → Club League

**Status:** ✅ built — the league site is live at dannystats.vercel.app.
Kept as the record of the engine/web contract, not as work outstanding.

**One correction to what follows:** the site does not read a single
`predictions.json`. It reads one file per league —
`web/src/data/<slug>.json` — plus an `index.json` listing them, so the
league picker and nav can load without pulling every league's data into the
browser. The shape of each file is otherwise as described here.

**For:** the web developer. **Scope:** everything under `web/`. You never
touch the Python engine.

You build against **one file**: `predictions.json`. Same file, new shape.
The engine team writes it; you read it (`web/src/lib/data.ts`, typed in
`web/src/lib/types.ts`). The site currently renders a World Cup **knockout**
forecast; we're switching it to a club **league** forecast — so the trophy
bracket becomes a projected **final league table** (title / top-4 /
relegation odds).

---

## The golden rule: build against the sample file first

Don't wait for the engine. The engine team will commit a
`predictions.json` in the **new league shape** (or you hand-write a small
one from the contract below). Build the whole site against that sample. When
the real engine output lands at the same path, the site "just works" — that's
the entire point of the contract.

> Today the web imports it directly: `import raw from "../../../predictions.json"`
> (`web/src/lib/data.ts:1`). For the first league, **keep that same path** —
> the engine writes the same file. (Multi-league / `public/data/<league>.json`
> is a later concern; ignore it for now.)

---

## The contract — new `predictions.json` shape

Only three things change. Everything else (all the market fields) stays
**byte-for-byte identical**, which is why the match page needs almost no work.

### 1. `ratings[]` — drop `group`
```ts
interface Rating { team: string; elo: number; rank: number; form: string[]; }
```

### 2. `fixtures[]` — `stage`/`group` → `matchday`
Everything from `probs` down (lambdas, goals, double_chance, team_goals,
clean_sheet, win_to_nil, draw_no_bet, handicap, total_goals_dist, score_grid,
scorelines, confidence, rationale, result) is **unchanged**.
```ts
interface Fixture {
  id: string;
  matchday: number;      // ← replaces stage + group
  date: string;
  venue: string;
  neutral: boolean;      // essentially always false for league play
  home: string;
  away: string;
  probs: Probs;
  // …ALL market fields unchanged…
  result?: { home_score: number; away_score: number };
}
```

### 3. `tournament` → `season`
The bracket forecast becomes a season forecast.
```ts
interface SeasonForecast {
  team: string;
  win_title: number;     // P(finish 1st)
  top4: number;          // P(Champions League places)
  top6: number;          // P(European places)   — optional per league
  relegation: number;    // P(bottom 3)
  exp_points: number;    // expected final points
  exp_rank: number;      // expected final position (1 = top)
}
interface Predictions {
  generated_at: string;
  model_version: string;
  ratings: Rating[];
  fixtures: Fixture[];
  season: {                                  // ← was "tournament"
    simulations: number;
    teams: SeasonForecast[];                 // sorted by win_title
    table: { team: string; exp_points: number; exp_rank: number }[]; // projected standings
  };
  backtest: Backtest;                        // SAME shape, tested on a past season
}
```

> **Confirm the field names with the engine team before you start** — this list
> IS the contract. If they rename `season`→`league` or add fields, agree it in
> Step 0 and don't diverge afterwards.

---

## File-by-file work list

### ✅ Reuse as-is — do not touch (this is the big win)
These are driven by probabilities/markets, which don't change:

- `components/MarketsPanel.tsx`, `ScorelinesPanel.tsx`, `ScoreGrid.tsx`
- `components/ProbsCard.tsx`, `ProbBar.tsx`, `ConfidenceChip.tsx`, `FormDots.tsx`
- `components/CalibrationChart.tsx`
- `components/LiveScore.tsx`, `LiveProvider.tsx` + `lib/live.ts`, `lib/liveModel.ts`
  *(the live-score feed endpoint is engine-side config — UI reuses)*
- `components/Footer.tsx`, `Logo.tsx`, `Nav.tsx` *(nav links Fixtures/Forecast/Track record all stay)*

### ✏️ Edit — field renames + copy
| File | What to change |
|---|---|
| `lib/types.ts` | Apply the contract above (`Rating`, `Fixture.matchday`, `SeasonForecast`, `season`). |
| `lib/data.ts` | `cupRace` → `titleRace` (`data.season.teams`); add `leagueTable` (`data.season.table`) and `fixturesByMatchday(n)` / `MATCHDAYS`; delete `groupTeams`/`fixturesByGroup`/`GROUP_NAMES`; keep `fixturesByDate`. |
| `lib/format.ts` | `stageLabel()` → `matchdayLabel(n)` ("Matchday 12"). Replace `FIFA_CODES` (48 national teams) + `fifaCode()` with a **club** abbreviation/crest source used by `TeamBadge`. |
| `components/TeamBadge.tsx` | Uses `fifaCode()` — point it at the new club badge/abbrev source. |
| `components/FixtureCard.tsx` | `stageLabel(f.stage, f.group)` → `matchdayLabel(f.matchday)`. |
| `app/page.tsx` (home) | Hero copy ("World Cup 2026 · 48 teams · 104 matches" → league); title-race section uses `titleRace` + `win_title`; trust-strip copy ("internationals"/"bracket" → league/season). |
| `app/fixtures/page.tsx` | Copy ("all 72 fixtures / Group stage" → league); `stageLabel` → matchday. Grouping by date still works. |
| `app/match/[id]/page.tsx` | `f.stage`/`f.group` refs → matchday; "#rank of 48" → "of N"; metadata copy; `win_cup` → `win_title` in `TeamPanel`. |
| `app/team/[slug]/page.tsx` | The outlook funnel `STAGES` (`win_group…win_cup`) → league outcomes (title / top-4 / relegation / exp. finish); group link → matchday or remove; "of 48"; metadata copy. |
| `app/track-record/page.tsx` | Copy only — "World Cup 2022 backtest" → "20xx/xx season backtest". Backtest JSON shape is unchanged, so the charts work as-is. |
| `app/how-it-works/page.tsx` | Copy — "simulated bracket" → "simulated season (38 matchdays)". |
| `app/responsible/page.tsx`, `app/layout.tsx` | Copy/branding tweaks (titles, descriptions). |
| `app/sitemap.ts` | Delete the `GROUP_NAMES` group routes; keep match + team routes (add matchday routes if you build them). |
| `app/opengraph-image.tsx`, `app/match/[id]/opengraph-image.tsx` | Share-card copy/branding. |

### 🔄 Replace
| File | Becomes |
|---|---|
| `components/Bracket.tsx` | **`components/LeagueTable.tsx`** — the projected final standings: rank, team, expected points, and probability bars for title / top-4 / relegation. |
| `app/forecast/page.tsx` | Drop the bracket + advancement (`reach_r16…`) + group-tables sections. New page = **title race** + **top-4 race** + **relegation battle** + the full projected `season.table`. |

### 🗑️ Delete
- `lib/bracket.ts` (World-Cup knockout slot logic — gone entirely)
- `app/group/[g]/page.tsx` (group routes don't exist in a league)

### ➕ New (optional)
- `app/matchday/[n]/page.tsx` — per-matchday fixtures view, the natural
  replacement for the old group pages. Skip for v1 if the fixtures page is enough.

---

## Suggested order

0. **Agree the contract** with the engine team (field names above). Get/write the sample `predictions.json`.
1. **`types.ts` + `data.ts`** against the sample — nothing else compiles until this is right.
2. **Get the reused surface green:** home, fixtures, match pages + `FixtureCard`, `TeamBadge`. Mostly renames; site should build and every match page should render.
3. **`LeagueTable.tsx` + `forecast/page.tsx`** — the real new UI.
4. **`team/[slug]`** outlook funnel → league outcomes.
5. **Copy pass:** how-it-works, track-record, responsible, layout, sitemap, OG images. Grep the repo for `World Cup`, `group`, `cup`, `bracket`, `knockout`, `48 teams` and clear each.
6. Polish + responsive check.

---

## Run it locally

```bash
cd web
npm install
npm run dev        # http://localhost:3000
npm run build      # must pass clean before shipping
npm run lint
```

⚠️ **Read `web/AGENTS.md` first.** This is a non-standard Next.js build with
breaking changes — check `node_modules/next/dist/docs/` before writing any
Next-specific code (routing, metadata, image APIs).

---

## Definition of done

- `npm run build` and `npm run lint` pass with **no type errors** — this is the
  proof the contract is honoured.
- Every page renders against the sample `predictions.json`.
- No World-Cup language left in UI copy (`group`, `cup`, `bracket`, `knockout`,
  "48 teams") — grep confirms.
- Forecast page shows title / top-4 / relegation + full projected table.
- Match pages, score grids and markets look identical to before (they should —
  untouched).
