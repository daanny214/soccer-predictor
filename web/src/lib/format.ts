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

export function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  });
}

export function fmtDateShort(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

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
  "Curaçao": "CUW",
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

export function fifaCode(team: string): string {
  return FIFA_CODES[team] ?? team.slice(0, 3).toUpperCase();
}
