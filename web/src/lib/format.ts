/** "0.4623" -> "46%" (probabilities are displayed at whole-percent precision) */
export function pct(p: number): string {
  return `${Math.round(p * 100)}%`;
}

/** One decimal, for small probabilities where rounding to 0% misleads. */
export function pct1(p: number): string {
  if (p > 0 && p < 0.001) return "<0.1%";
  return `${(p * 100).toFixed(1)}%`;
}

/** Fair decimal odds implied by a probability: 1/p, no margin. */
export function fairOdds(p: number): string {
  if (p <= 0.0001) return "—";
  return (1 / p).toFixed(2);
}

export function slugify(team: string): string {
  return team
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

// All match times shown in Nigeria time (WAT, UTC+1, no daylight saving).
const TZ = "Africa/Lagos";

export function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "long",
    timeZone: TZ,
  });
}

export function fmtDateShort(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: TZ,
  });
}

/** Kickoff time of day in Nigeria time, e.g. "8:00 PM". Returns "" for the
 * date-only midnight fallback so callers can hide it. */
export function fmtTime(iso: string): string {
  if (iso.includes("T00:00:00")) return ""; // date-only fallback, no real time
  return new Date(iso).toLocaleTimeString("en-NG", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: TZ,
  });
}

/** "Sat 14 June · 8:00 PM WAT" — full kickoff line for a match header. */
export function fmtKickoff(iso: string): string {
  const time = fmtTime(iso);
  return time ? `${fmtDate(iso)} · ${time} WAT` : fmtDate(iso);
}

export function matchdayLabel(matchday: number): string {
  return `Matchday ${matchday}`;
}

/** How an estimated date reads. Fixtures still to be played are derived from
 * the round-robin — who plays whom is certain, the day is not, because no
 * source we read publishes the calendar. Say "week of" rather than print a
 * guess that looks like a confirmed kickoff. */
export function fmtDateApprox(iso: string): string {
  return `week of ${fmtDateShort(iso)}`;
}

export const ESTIMATED_DATE_NOTE =
  "Fixture dates are estimated — the pairings are exact, the calendar is not yet published.";

const CONFIDENCE_LABELS: Record<string, string> = {
  close_match: "Close match",
  slight_favourite: "Slight favourite",
  clear_favourite: "Clear favourite",
  strong_favourite: "Strong favourite",
};

export function confidenceLabel(c: string): string {
  return CONFIDENCE_LABELS[c] ?? c;
}

/** FIFA three-letter codes for the 48 qualified teams. */
export const FIFA_CODES: Record<string, string> = {
  Mexico: "MEX",
  "South Africa": "RSA",
  "South Korea": "KOR",
  "Czech Republic": "CZE",
  Canada: "CAN",
  "Bosnia and Herzegovina": "BIH",
  Qatar: "QAT",
  Switzerland: "SUI",
  Brazil: "BRA",
  Morocco: "MAR",
  Haiti: "HAI",
  Scotland: "SCO",
  "United States": "USA",
  Paraguay: "PAR",
  Australia: "AUS",
  Turkey: "TUR",
  Germany: "GER",
  Curaçao: "CUW",
  "Ivory Coast": "CIV",
  Ecuador: "ECU",
  Netherlands: "NED",
  Japan: "JPN",
  Sweden: "SWE",
  Tunisia: "TUN",
  Belgium: "BEL",
  Egypt: "EGY",
  Iran: "IRN",
  "New Zealand": "NZL",
  Spain: "ESP",
  "Cape Verde": "CPV",
  "Saudi Arabia": "KSA",
  Uruguay: "URU",
  France: "FRA",
  Senegal: "SEN",
  Iraq: "IRQ",
  Norway: "NOR",
  Argentina: "ARG",
  Algeria: "ALG",
  Austria: "AUT",
  Jordan: "JOR",
  Portugal: "POR",
  "DR Congo": "COD",
  Uzbekistan: "UZB",
  Colombia: "COL",
  England: "ENG",
  Croatia: "CRO",
  Ghana: "GHA",
  Panama: "PAN",
};

/** Clubs whose first three letters collide with a league rival — both
 * Manchester clubs would otherwise read "MAN". Uses the codes fans know. */
const CLUB_CODES: Record<string, string> = {
  "Man City": "MCI",
  "Man United": "MUN",
  "Ath Madrid": "ATM",
  "Ath Bilbao": "ATH",
  Vallecano: "RAY",
  Valencia: "VAL",
  "Paris SG": "PSG",
  "Paris FC": "PFC",
  Estrela: "EAM",
  Estoril: "EST",
};

/** Badge text for a team: its FIFA code for national sides, a fixed code for
 * clubs that would clash, otherwise the first three letters of the club name
 * ("Sp Lisbon" -> "SPL", not "SP "). */
export function fifaCode(team: string): string {
  if (FIFA_CODES[team]) return FIFA_CODES[team];
  if (CLUB_CODES[team]) return CLUB_CODES[team];
  const letters = team.normalize("NFD").replace(/[^a-zA-Z]/g, "");
  return (letters || team).slice(0, 3).toUpperCase();
}
