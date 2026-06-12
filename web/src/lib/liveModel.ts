import type { Probs } from "./types";

/** In-play repricing: the rest of the match is Poisson with the pre-match
 * expected-goals rates scaled by time remaining, shifted by the live score.
 * Simple, honest, and consistent with the pre-match model — it knowingly
 * ignores red cards and momentum (we say so in the UI). */

const MAX_REMAINING_GOALS = 8;

function poissonPmf(lambda: number, max: number): number[] {
  const out = new Array(max + 1);
  let p = Math.exp(-lambda);
  out[0] = p;
  for (let k = 1; k <= max; k++) {
    p = (p * lambda) / k;
    out[k] = p;
  }
  return out;
}

/** Minute from ESPN clock strings like "63'", "45:00+2", "Halftime". */
export function parseMinute(clock: string): number {
  const n = parseInt(clock, 10);
  if (Number.isFinite(n)) return Math.min(n, 90);
  return 45; // halftime or unparseable mid-match string
}

export function liveProbs(
  lambdas: { home: number; away: number },
  homeScore: number,
  awayScore: number,
  minute: number
): Probs {
  const remaining = Math.max(0, (90 - minute) / 90);
  const ph = poissonPmf(lambdas.home * remaining, MAX_REMAINING_GOALS);
  const pa = poissonPmf(lambdas.away * remaining, MAX_REMAINING_GOALS);

  let home = 0;
  let draw = 0;
  let away = 0;
  for (let h = 0; h <= MAX_REMAINING_GOALS; h++) {
    for (let a = 0; a <= MAX_REMAINING_GOALS; a++) {
      const p = ph[h] * pa[a];
      const finalH = homeScore + h;
      const finalA = awayScore + a;
      if (finalH > finalA) home += p;
      else if (finalH < finalA) away += p;
      else draw += p;
    }
  }
  const total = home + draw + away;
  return { home: home / total, draw: draw / total, away: away / total };
}
