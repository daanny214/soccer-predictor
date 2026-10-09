export interface Rating {
  team: string;
  elo: number;
  rank: number;
  form: string[]; // most recent last, "W" | "D" | "L"
}

export interface Probs {
  home: number;
  draw: number;
  away: number;
}

export interface Fixture {
  id: string;
  matchday: number;
  date: string;
  /** True when the engine derived this fixture rather than reading it from a
   * calendar. The pairing is exact (it is what the round-robin still owes);
   * the date is an even spread across the rest of the season. */
  date_estimated?: boolean;
  venue: string;
  neutral: boolean;
  home: string;
  away: string;
  probs: Probs;
  /** pre-match expected goals per side — drives in-play repricing */
  lambdas: { home: number; away: number };
  goals: {
    over05: number;
    over15: number;
    over25: number;
    over35: number;
    under25: number;
    btts: number;
  };
  double_chance: {
    home_draw: number; // 1X
    home_away: number; // 12
    draw_away: number; // X2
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
  /** P(total goals = 0,1,2,3,4) then P(5+) */
  total_goals_dist: number[];
  /** P[home_goals][away_goals] for 0-5 each side */
  score_grid: number[][];
  scorelines: { score: string; p: number }[];
  confidence:
    "close_match" | "slight_favourite" | "clear_favourite" | "strong_favourite";
  rationale: string;
  result?: { home_score: number; away_score: number };
}

/** Per-team season forecast from the Monte Carlo simulation. */
export interface SeasonForecast {
  team: string;
  win_title: number;
  top4: number;
  top6: number;
  relegation: number;
  exp_points: number;
  exp_rank: number;
}

export interface TableRow {
  team: string;
  exp_points: number;
  exp_rank: number;
}

export interface CalibrationPoint {
  bucket: string;
  n?: number;
  predicted: number;
  actual: number;
}

/** How well a set of predictions scored against what actually happened. */
export interface BacktestScores {
  scope?: string;
  n_matches: number;
  brier: number;
  log_loss: number;
  calibration: CalibrationPoint[];
}

export interface Backtest extends BacktestScores {
  tournament_tested: string;
  brier_uniform_baseline: number;
  brier_base_rate_baseline: number;
  /** Fitted Dixon-Coles parameters, when the engine publishes them. */
  model?: Record<string, number>;
  /** Optional walk-forward block. The engine's files score the whole
   * backtest out of sample, so most omit it — read it through
   * `getLeagueData().holdout`, which falls back to the backtest itself. */
  holdout?: BacktestScores;
}

export interface LeagueInfo {
  code: string;
  slug: string;
  name: string;
  country: string;
}

export interface Predictions {
  generated_at: string;
  /** Date of the newest RESULT behind these forecasts (YYYY-MM-DD).
   * Distinct from generated_at, which is only when the engine last ran —
   * the two drift apart whenever the data source stops publishing. */
  data_through?: string;
  model_version: string;
  league?: LeagueInfo;
  ratings: Rating[];
  fixtures: Fixture[];
  season: {
    simulations: number;
    teams: SeasonForecast[]; // sorted by win_title
    table: TableRow[]; // projected final standings, sorted by exp_points
  };
  backtest: Backtest;
}
