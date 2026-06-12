export interface Rating {
  team: string;
  group: string;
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
  stage: string;
  group: string;
  date: string;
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
    | "close_match"
    | "slight_favourite"
    | "clear_favourite"
    | "strong_favourite";
  rationale: string;
  result?: { home_score: number; away_score: number };
}

export interface TeamForecast {
  team: string;
  win_group: number;
  advance: number;
  reach_r32: number;
  reach_r16: number;
  reach_qf: number;
  reach_sf: number;
  reach_final: number;
  win_cup: number;
}

export interface GroupForecast {
  group: string;
  expected_table: { team: string; exp_points: number }[];
}

export interface CalibrationPoint {
  bucket: string;
  n?: number;
  predicted: number;
  actual: number;
}

export interface Backtest {
  tournament_tested: string;
  n_matches: number;
  brier: number;
  log_loss: number;
  brier_uniform_baseline: number;
  brier_base_rate_baseline: number;
  calibration: CalibrationPoint[];
  holdout: {
    scope: string;
    n_matches: number;
    brier: number;
    log_loss: number;
    calibration: CalibrationPoint[];
  };
}

export interface Predictions {
  generated_at: string;
  model_version: string;
  ratings: Rating[];
  fixtures: Fixture[];
  tournament: {
    simulations: number;
    teams: TeamForecast[];
    groups: GroupForecast[];
  };
  backtest: Backtest;
}
