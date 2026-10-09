import index from "../data/index.json";
import type { LeagueInfo } from "./types";

/**
 * The leagues the engine builds, in display order.
 *
 * Deliberately kept apart from `data.ts`: this file holds no match data, so
 * client components (the nav, the league switcher) can import it without
 * pulling a megabyte of predictions into the browser bundle.
 */
export const LEAGUES: LeagueInfo[] = index.leagues;

export const LEAGUE_SLUGS: string[] = LEAGUES.map((l) => l.slug);

/** When the engine last rebuilt every league. */
export const GENERATED_AT: string = index.generated_at;

/** The newest RESULT behind the forecasts. Deliberately separate from
 * GENERATED_AT: the engine can run daily while the data source publishes
 * nothing, and showing only the build time makes that look like freshness. */
export const DATA_THROUGH: string | undefined = index.data_through;
export const MODEL_VERSION: string = index.model_version;

const bySlug = new Map(LEAGUES.map((l) => [l.slug, l]));

export function getLeague(slug: string): LeagueInfo | undefined {
  return bySlug.get(slug);
}

/** Flag per league country — England needs the subdivision sequence. */
const FLAGS: Record<string, string> = {
  England: "🏴󠁧󠁢󠁥󠁮󠁧󠁿",
  Spain: "🇪🇸",
  Italy: "🇮🇹",
  Germany: "🇩🇪",
  France: "🇫🇷",
  Netherlands: "🇳🇱",
  Portugal: "🇵🇹",
  Turkey: "🇹🇷",
};

export function leagueFlag(country: string): string {
  return FLAGS[country] ?? "⚽";
}
