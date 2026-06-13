import raw from "../../../predictions.json";
import type { Fixture, Predictions, Rating, TeamForecast } from "./types";
import { slugify } from "./format";

export const data = raw as unknown as Predictions;

const ratingByTeam = new Map(data.ratings.map((r) => [r.team, r]));
const forecastByTeam = new Map(data.tournament.teams.map((t) => [t.team, t]));
const teamBySlug = new Map(data.ratings.map((r) => [slugify(r.team), r.team]));
const fixtureById = new Map(data.fixtures.map((f) => [f.id, f]));

export function getRating(team: string): Rating | undefined {
  return ratingByTeam.get(team);
}

export function getForecast(team: string): TeamForecast | undefined {
  return forecastByTeam.get(team);
}

export function teamFromSlug(slug: string): string | undefined {
  return teamBySlug.get(slug);
}

export function getFixture(id: string): Fixture | undefined {
  return fixtureById.get(id);
}

export function fixturesForTeam(team: string): Fixture[] {
  return data.fixtures.filter((f) => f.home === team || f.away === team);
}

export function fixturesByGroup(group: string): Fixture[] {
  return data.fixtures.filter((f) => f.group === group);
}

/** YYYY-MM-DD in Nigeria time (WAT), so a late-night UTC kickoff lands on
 * the same calendar day its displayed time shows. */
function watDate(iso: string): string {
  if (iso.includes("T00:00:00")) return iso.slice(0, 10); // date-only fallback
  return new Date(iso).toLocaleDateString("en-CA", { timeZone: "Africa/Lagos" });
}

/** Fixtures grouped by calendar date (Nigeria time), in schedule order. */
export function fixturesByDate(): { date: string; fixtures: Fixture[] }[] {
  const days = new Map<string, Fixture[]>();
  for (const f of data.fixtures) {
    const key = watDate(f.date);
    if (!days.has(key)) days.set(key, []);
    days.get(key)!.push(f);
  }
  return [...days.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, fixtures]) => ({
      date: `${date}T12:00:00Z`, // noon UTC = safe midday anchor for the header
      fixtures: fixtures.sort((x, y) => x.date.localeCompare(y.date)),
    }));
}

/** The next match day with unplayed fixtures (falls back to the last day). */
export function nextMatchday(): { date: string; fixtures: Fixture[] } {
  const days = fixturesByDate();
  return days.find((d) => d.fixtures.some((f) => !f.result)) ?? days[days.length - 1];
}

export const GROUP_NAMES = [...new Set(data.fixtures.map((f) => f.group))].sort();

export function groupTeams(group: string): Rating[] {
  return data.ratings
    .filter((r) => r.group === group)
    .sort((a, b) => a.rank - b.rank);
}

/** Tournament forecast sorted by title chance (already sorted by engine). */
export const cupRace: TeamForecast[] = data.tournament.teams;
