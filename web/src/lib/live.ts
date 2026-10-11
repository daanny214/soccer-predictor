/** Client-side livescore feed: ESPN's public league scoreboards.
 * Display-only — model probabilities stay pre-match (see /how-it-works). */

export interface LiveMatch {
  state: "pre" | "in" | "post";
  homeScore: number;
  awayScore: number;
  /** e.g. "45'+2", "HT", "FT" — whatever ESPN provides for the moment */
  clock: string;
}

/** Our league slug -> ESPN's competition code. */
const ESPN_LEAGUE: Record<string, string> = {
  "premier-league": "eng.1",
  "la-liga": "esp.1",
  "serie-a": "ita.1",
  bundesliga: "ger.1",
  "ligue-1": "fra.1",
  eredivisie: "ned.1",
  "primeira-liga": "por.1",
  "super-lig": "tur.1",
};

/** ESPN display name -> our canonical (football-data) spelling.
 *
 * football-data abbreviates heavily and ESPN spells clubs out, so almost no
 * league matches on name alone. Only the names that actually differ are
 * listed; anything absent is already identical on both sides. Verified to
 * cover all 150 teams across the eight leagues, with no two mapping to the
 * same club. */
const ESPN_TO_TEAM: Record<string, string> = {
  // Premier League
  "AFC Bournemouth": "Bournemouth",
  "Brighton & Hove Albion": "Brighton",
  "Coventry City": "Coventry",
  "Hull City": "Hull",
  "Ipswich Town": "Ipswich",
  "Leeds United": "Leeds",
  "Manchester City": "Man City",
  "Manchester United": "Man United",
  "Newcastle United": "Newcastle",
  "Nottingham Forest": "Nott'm Forest",
  "Tottenham Hotspur": "Tottenham",
  // La Liga
  Alavés: "Alaves",
  "Athletic Club": "Ath Bilbao",
  "Atlético Madrid": "Ath Madrid",
  "Real Betis": "Betis",
  "Celta Vigo": "Celta",
  Espanyol: "Espanol",
  Deportivo: "La Coruna",
  Málaga: "Malaga",
  "Racing Santander": "Santander",
  "Real Sociedad": "Sociedad",
  "Rayo Vallecano": "Vallecano",
  // Serie A
  Internazionale: "Inter",
  "AC Milan": "Milan",
  "AS Roma": "Roma",
  // Bundesliga
  "FC Augsburg": "Augsburg",
  "Borussia Dortmund": "Dortmund",
  "Eintracht Frankfurt": "Ein Frankfurt",
  "SV Elversberg": "Elversberg",
  "FC Cologne": "FC Koln",
  "SC Freiburg": "Freiburg",
  "Hamburg SV": "Hamburg",
  "TSG Hoffenheim": "Hoffenheim",
  "Bayer Leverkusen": "Leverkusen",
  "Borussia Mönchengladbach": "M'gladbach",
  "SC Paderborn 07": "Paderborn",
  "VfB Stuttgart": "Stuttgart",
  "1. FC Union Berlin": "Union Berlin",
  // Ligue 1
  "AJ Auxerre": "Auxerre",
  "Le Havre AC": "Le Havre",
  "AS Monaco": "Monaco",
  "Paris Saint-Germain": "Paris SG",
  "Stade Rennais": "Rennes",
  // Eredivisie
  "Ajax Amsterdam": "Ajax",
  "SC Cambuur": "Cambuur",
  "ADO Den Haag": "Den Haag",
  "Feyenoord Rotterdam": "Feyenoord",
  "Fortuna Sittard": "For Sittard",
  "FC Groningen": "Groningen",
  "NEC Nijmegen": "Nijmegen",
  "FC Twente": "Twente",
  "FC Utrecht": "Utrecht",
  "PEC Zwolle": "Zwolle",
  // Primeira Liga
  "Académico de Viseu": "Academico Viseu",
  "FC Famalicao": "Famalicao",
  "Vitória de Guimaraes": "Guimaraes",
  "C.D. Nacional": "Nacional",
  "FC Porto": "Porto",
  Braga: "Sp Braga",
  "Sporting CP": "Sp Lisbon",
  // Süper Lig
  "Amed SFK": "Amedspor",
  "Istanbul Basaksehir": "Buyuksehyr",
  "Çorum FK": "Corum",
  "Erzurum BB": "Erzurumspor",
  "Gaziantep FK": "Gaziantep",
  Goztepe: "Goztep",
  "Caykur Rizespor": "Rizespor",
};

interface EspnTeam {
  displayName?: string;
  abbreviation?: string;
}

function canonical(team: EspnTeam): string | null {
  const name = team.displayName;
  if (!name) return null;
  // Unlisted names already match ours; an unknown club simply finds no
  // fixture to attach to, which is the same as having no live score.
  return ESPN_TO_TEAM[name] ?? name;
}

export function liveKey(home: string, away: string): string {
  return `${home}|${away}`;
}

function yyyymmdd(d: Date): string {
  return d.toISOString().slice(0, 10).replace(/-/g, "");
}

/** Live scores for one league. Unknown slugs return an empty map, so pages
 * outside a league (the picker, /how-it-works) simply poll nothing. */
export async function fetchLive(
  leagueSlug: string,
): Promise<Map<string, LiveMatch>> {
  const out = new Map<string, LiveMatch>();
  const code = ESPN_LEAGUE[leagueSlug];
  if (!code) return out;

  // yesterday, today, tomorrow UTC: covers timezone spans and late finishes.
  // One request per day — since Oct 2026 ESPN answers a date RANGE with
  // HTTP 400, which silently blanked every live score. A day that fails is
  // skipped rather than taking the other two down with it.
  const now = Date.now();
  const days = [-1, 0, 1].map((d) => yyyymmdd(new Date(now + d * 86_400_000)));
  const payloads = await Promise.all(
    days.map(async (day) => {
      try {
        const resp = await fetch(
          `https://site.api.espn.com/apis/site/v2/sports/soccer/${code}/` +
            `scoreboard?dates=${day}&limit=100`,
          { cache: "no-store" },
        );
        return resp.ok ? await resp.json() : null;
      } catch {
        return null;
      }
    }),
  );
  const events = payloads.flatMap((p) => p?.events ?? []);

  for (const event of events) {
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
