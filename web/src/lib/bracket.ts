import { data } from "./data";

/** Knockout bracket structure (mirrors engine/fixtures_2026.py).
 * Slot grammar: "1A" group winner, "2A" runner-up, "3:ABCDF" best-third
 * from one of those groups, "W73" winner of match 73. */
export interface BracketMatch {
  no: number;
  slots: [string, string];
}

// Left half feeds semi-final 101, right half feeds semi-final 102.
export const R32_LEFT: BracketMatch[] = [
  { no: 74, slots: ["1E", "3:ABCDF"] },
  { no: 77, slots: ["1I", "3:CDFGH"] },
  { no: 73, slots: ["2A", "2B"] },
  { no: 75, slots: ["1F", "2C"] },
  { no: 83, slots: ["2K", "2L"] },
  { no: 84, slots: ["1H", "2J"] },
  { no: 81, slots: ["1D", "3:BEFIJ"] },
  { no: 82, slots: ["1G", "3:AEHIJ"] },
];

export const R32_RIGHT: BracketMatch[] = [
  { no: 76, slots: ["1C", "2F"] },
  { no: 78, slots: ["2E", "2I"] },
  { no: 79, slots: ["1A", "3:CEFHI"] },
  { no: 80, slots: ["1L", "3:EHIJK"] },
  { no: 86, slots: ["1J", "2H"] },
  { no: 88, slots: ["2D", "2G"] },
  { no: 85, slots: ["1B", "3:EFGIJ"] },
  { no: 87, slots: ["1K", "3:DEIJL"] },
];

export const R16_LEFT: BracketMatch[] = [
  { no: 89, slots: ["W74", "W77"] },
  { no: 90, slots: ["W73", "W75"] },
  { no: 93, slots: ["W83", "W84"] },
  { no: 94, slots: ["W81", "W82"] },
];
export const R16_RIGHT: BracketMatch[] = [
  { no: 91, slots: ["W76", "W78"] },
  { no: 92, slots: ["W79", "W80"] },
  { no: 95, slots: ["W86", "W88"] },
  { no: 96, slots: ["W85", "W87"] },
];

export const QF_LEFT: BracketMatch[] = [
  { no: 97, slots: ["W89", "W90"] },
  { no: 98, slots: ["W93", "W94"] },
];
export const QF_RIGHT: BracketMatch[] = [
  { no: 99, slots: ["W91", "W92"] },
  { no: 100, slots: ["W95", "W96"] },
];

export const SF_LEFT: BracketMatch = { no: 101, slots: ["W97", "W98"] };
export const SF_RIGHT: BracketMatch = { no: 102, slots: ["W99", "W100"] };
export const FINAL: BracketMatch = { no: 104, slots: ["W101", "W102"] };

/** Most likely occupant of a group-position slot, from the simulation
 * marginals. Returns null for third-place and winner-of-match slots. */
export function likelyOccupant(
  slot: string
): { team: string; p: number } | null {
  if (slot.startsWith("3:") || slot.startsWith("W")) return null;
  const pos = slot[0]; // "1" | "2"
  const group = slot[1];
  const teams = data.ratings.filter((r) => r.group === group).map((r) => r.team);
  const ranked = data.tournament.teams
    .filter((t) => teams.includes(t.team))
    .sort((a, b) => b.win_group - a.win_group);
  const pick = ranked[pos === "1" ? 0 : 1];
  return pick ? { team: pick.team, p: pick.win_group } : null;
}

export function slotLabel(slot: string): string {
  if (slot.startsWith("3:"))
    return `3rd · ${slot.slice(2).split("").join("/")}`;
  if (slot.startsWith("W")) return `Winner M${slot.slice(1)}`;
  return slot[0] === "1" ? `Winner Gr ${slot[1]}` : `Runner-up Gr ${slot[1]}`;
}
