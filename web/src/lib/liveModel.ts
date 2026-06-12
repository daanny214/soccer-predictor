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

/** Every market on the match page, re-priced from the live state. Same
 * remaining-goals machinery as liveProbs, summed into the full book. */
export interface LiveMarkets {
  goals: {
    over05: number;
    over15: number;
    over25: number;
    over35: number;
    under25: number;
    btts: number;
  };
  team_goals: {
    home_over05: number;
    home_over15: number;
    away_over05: number;
    away_over15: number;
  };
  clean_sheet: { home: number; away: number };
  win_to_nil: { home: number; away: number };
  draw_no_bet: { home: number; away: number };
  handicap: { home_minus15: number; away_minus15: number };
  total_goals_dist: number[];
  scorelines: { score: string; p: number }[];
  score_grid: number[][];
}

export function liveMarkets(
  lambdas: { home: number; away: number },
  homeScore: number,
  awayScore: number,
  minute: number
): LiveMarkets {
  const remaining = Math.max(0, (90 - minute) / 90);
  const ph = poissonPmf(lambdas.home * remaining, MAX_REMAINING_GOALS);
  const pa = poissonPmf(lambdas.away * remaining, MAX_REMAINING_GOALS);

  const goals = { over05: 0, over15: 0, over25: 0, over35: 0, under25: 0, btts: 0 };
  const team_goals = { home_over05: 0, home_over15: 0, away_over05: 0, away_over15: 0 };
  const clean_sheet = { home: 0, away: 0 };
  const win_to_nil = { home: 0, away: 0 };
  const handicap = { home_minus15: 0, away_minus15: 0 };
  const total_goals_dist = [0, 0, 0, 0, 0, 0];
  const score_grid: number[][] = Array.from({ length: 6 }, () =>
    new Array(6).fill(0)
  );
  const scores: { score: string; p: number }[] = [];
  let pHome = 0;
  let pAway = 0;

  for (let h = 0; h <= MAX_REMAINING_GOALS; h++) {
    for (let a = 0; a <= MAX_REMAINING_GOALS; a++) {
      const p = ph[h] * pa[a];
      const fh = homeScore + h; // final score
      const fa = awayScore + a;
      const total = fh + fa;

      if (total >= 1) goals.over05 += p;
      if (total >= 2) goals.over15 += p;
      if (total >= 3) goals.over25 += p;
      if (total >= 4) goals.over35 += p;
      if (fh > 0 && fa > 0) goals.btts += p;
      if (fh >= 1) team_goals.home_over05 += p;
      if (fh >= 2) team_goals.home_over15 += p;
      if (fa >= 1) team_goals.away_over05 += p;
      if (fa >= 2) team_goals.away_over15 += p;
      if (fa === 0) clean_sheet.home += p;
      if (fh === 0) clean_sheet.away += p;
      if (fh > fa && fa === 0) win_to_nil.home += p;
      if (fa > fh && fh === 0) win_to_nil.away += p;
      if (fh - fa >= 2) handicap.home_minus15 += p;
      if (fa - fh >= 2) handicap.away_minus15 += p;
      total_goals_dist[Math.min(total, 5)] += p;
      if (fh <= 5 && fa <= 5) score_grid[fh][fa] = p;
      if (fh > fa) pHome += p;
      else if (fa > fh) pAway += p;
      scores.push({ score: `${fh}-${fa}`, p });
    }
  }

  goals.under25 = 1 - goals.over25;
  scores.sort((x, y) => y.p - x.p);

  return {
    goals,
    team_goals,
    clean_sheet,
    win_to_nil,
    draw_no_bet: {
      home: pHome / (pHome + pAway || 1),
      away: pAway / (pHome + pAway || 1),
    },
    handicap,
    total_goals_dist,
    scorelines: scores.slice(0, 5),
    score_grid,
  };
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
