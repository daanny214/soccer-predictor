import { FIFA_CODES } from "./format";

/** Client-side livescore feed: ESPN's public World Cup scoreboard.
 * Display-only — model probabilities stay pre-match (see /how-it-works). */

export interface LiveMatch {
  state: "pre" | "in" | "post";
  homeScore: number;
  awayScore: number;
  /** e.g. "45'+2", "HT", "FT" — whatever ESPN provides for the moment */
  clock: string;
}

const CODE_TO_TEAM: Record<string, string> = Object.fromEntries(
  Object.entries(FIFA_CODES).map(([team, code]) => [code, team])
);

/** ESPN display names that differ from our canonical (martj42) spellings. */
const NAME_ALIASES: Record<string, string> = {
  Czechia: "Czech Republic",
  "Bosnia-Herzegovina": "Bosnia and Herzegovina",
  "Türkiye": "Turkey",
  "Côte d'Ivoire": "Ivory Coast",
  "Cabo Verde": "Cape Verde",
  "Congo DR": "DR Congo",
  USA: "United States",
};

interface EspnTeam {
  displayName?: string;
  abbreviation?: string;
}

function canonical(team: EspnTeam): string | null {
  const byCode = team.abbreviation && CODE_TO_TEAM[team.abbreviation];
  if (byCode) return byCode;
  const name = team.displayName ?? "";
  if (NAME_ALIASES[name]) return NAME_ALIASES[name];
  return name in FIFA_CODES ? name : null;
}

export function liveKey(home: string, away: string): string {
  return `${home}|${away}`;
}

const TOURNAMENT_END = Date.UTC(2026, 6, 21); // stop polling after Jul 21

function yyyymmdd(d: Date): string {
  return d.toISOString().slice(0, 10).replace(/-/g, "");
}

export async function fetchLive(): Promise<Map<string, LiveMatch>> {
  const out = new Map<string, LiveMatch>();
  const now = Date.now();
  if (now > TOURNAMENT_END) return out;

  // yesterday..tomorrow UTC: covers timezone spans and late finishes
  const from = yyyymmdd(new Date(now - 86_400_000));
  const to = yyyymmdd(new Date(now + 86_400_000));
  const url =
    "https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/" +
    `scoreboard?dates=${from}-${to}&limit=100`;

  const resp = await fetch(url, { cache: "no-store" });
  if (!resp.ok) return out;
  const payload = await resp.json();

  for (const event of payload.events ?? []) {
    const comp = event.competitions?.[0];
    if (!comp) continue;
    const sides: Record<string, { team: EspnTeam; score?: string }> = {};
    for (const c of comp.competitors ?? []) sides[c.homeAway] = c;
    if (!sides.home || !sides.away) continue;

    const home = canonical(sides.home.team);
    const away = canonical(sides.away.team);
    if (!home || !away) continue;

    const status = comp.status ?? {};
    const state = (status.type?.state ?? "pre") as LiveMatch["state"];
    out.set(liveKey(home, away), {
      state,
      homeScore: Number(sides.home.score ?? 0),
      awayScore: Number(sides.away.score ?? 0),
      clock:
        state === "in"
          ? (status.displayClock ?? status.type?.shortDetail ?? "")
          : (status.type?.shortDetail ?? ""),
    });
  }
  return out;
}
