import type {
  Backtest,
  BacktestScores,
  Fixture,
  LeagueInfo,
  Predictions,
  Rating,
  SeasonForecast,
  TableRow,
} from "./types";
import { getLeague } from "./leagues";
import { slugify } from "./format";

// One predictions file per league, as emitted by `engine/build_all.py`.
// Server-side only — no client component imports this module, so none of
// this weight reaches the browser.
import bundesliga from "../data/bundesliga.json";
import eredivisie from "../data/eredivisie.json";
import laLiga from "../data/la-liga.json";
import ligue1 from "../data/ligue-1.json";
import premierLeague from "../data/premier-league.json";
import primeiraLiga from "../data/primeira-liga.json";
import serieA from "../data/serie-a.json";
import superLig from "../data/super-lig.json";

const FILES: Record<string, unknown> = {
  "premier-league": premierLeague,
  "la-liga": laLiga,
  "serie-a": serieA,
  bundesliga: bundesliga,
  "ligue-1": ligue1,
  eredivisie: eredivisie,
  "primeira-liga": primeiraLiga,
  "super-lig": superLig,
};

/** One league's predictions, plus the lookups every page needs. */
export interface LeagueData {
  slug: string;
  league: LeagueInfo;
  /** Display name, e.g. "Premier League". */
  name: string;
  generatedAt: string;
  /** Newest result behind the forecasts, not when the build ran. */
  dataThrough?: string;
  modelVersion: string;
  ratings: Rating[];
  fixtures: Fixture[];
  matchdays: number[];
  /** Projected final standings, sorted by expected points. */
  table: TableRow[];
  /** Every team's season forecast, sorted by title chance. */
  titleRace: SeasonForecast[];
  simulations: number;
  backtest: Backtest;
  /** Out-of-sample scores — the backtest's own numbers unless the file
   * publishes a separate walk-forward `holdout` block. */
  holdout: BacktestScores;
  getRating(team: string): Rating | undefined;
  getForecast(team: string): SeasonForecast | undefined;
  teamFromSlug(slug: string): string | undefined;
  getFixture(id: string): Fixture | undefined;
  fixturesForTeam(team: string): Fixture[];
  /** Fixtures grouped by calendar date (Nigeria time), in schedule order. */
  fixturesByDate(): { date: string; fixtures: Fixture[] }[];
  /** The next match day with unplayed fixtures (falls back to the last). */
  nextMatchday(): { date: string; fixtures: Fixture[] };
}

/** YYYY-MM-DD in Nigeria time (WAT), so a late-night UTC kickoff lands on
 * the same calendar day its displayed time shows. */
function watDate(iso: string): string {
  if (iso.includes("T00:00:00")) return iso.slice(0, 10); // date-only fallback
  return new Date(iso).toLocaleDateString("en-CA", {
    timeZone: "Africa/Lagos",
  });
}

function build(slug: string, league: LeagueInfo): LeagueData {
  const p = FILES[slug] as Predictions;

  const ratingByTeam = new Map(p.ratings.map((r) => [r.team, r]));
  const forecastByTeam = new Map(p.season.teams.map((t) => [t.team, t]));
  const teamBySlug = new Map(p.ratings.map((r) => [slugify(r.team), r.team]));
  const fixtureById = new Map(p.fixtures.map((f) => [f.id, f]));

  const days = new Map<string, Fixture[]>();
  for (const f of p.fixtures) {
    const key = watDate(f.date);
    if (!days.has(key)) days.set(key, []);
    days.get(key)!.push(f);
  }
  const byDate = [...days.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, fixtures]) => ({
      date: `${date}T12:00:00Z`, // noon UTC = safe midday anchor for the header
      fixtures: fixtures.sort((x, y) => x.date.localeCompare(y.date)),
    }));

  return {
    slug,
    league,
    name: p.league?.name ?? league.name,
    generatedAt: p.generated_at,
    dataThrough: p.data_through,
    modelVersion: p.model_version,
    ratings: p.ratings,
    fixtures: p.fixtures,
    matchdays: [...new Set(p.fixtures.map((f) => f.matchday))].sort(
      (a, b) => a - b,
    ),
    table: p.season.table,
    titleRace: p.season.teams,
    simulations: p.season.simulations,
    backtest: p.backtest,
    holdout: p.backtest.holdout ?? p.backtest,
    getRating: (team) => ratingByTeam.get(team),
    getForecast: (team) => forecastByTeam.get(team),
    teamFromSlug: (s) => teamBySlug.get(s),
    getFixture: (id) => fixtureById.get(id),
    fixturesForTeam: (team) =>
      p.fixtures.filter((f) => f.home === team || f.away === team),
    fixturesByDate: () => byDate,
    nextMatchday: () =>
      byDate.find((d) => d.fixtures.some((f) => !f.result)) ??
      byDate[byDate.length - 1],
  };
}

// Built once per league, then reused across every page of that league.
const cache = new Map<string, LeagueData>();

/** A league's data by slug, or undefined if the slug isn't one we publish. */
export function getLeagueData(slug: string): LeagueData | undefined {
  const league = getLeague(slug);
  if (!league || !FILES[slug]) return undefined;

  let d = cache.get(slug);
  if (!d) {
    d = build(slug, league);
    cache.set(slug, d);
  }
  return d;
}

/** Same, for callers that already know the slug is valid. */
export function requireLeagueData(slug: string): LeagueData {
  const d = getLeagueData(slug);
  if (!d) throw new Error(`Unknown league: ${slug}`);
  return d;
}
