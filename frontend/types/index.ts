export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface Dataset {
  id: number;
  uuid: string;
  name: string;
  filename: string;
  rows: number;
  columns: number;
  file_size_mb: number;
  preview: Record<string, unknown>[];
  column_types: Record<string, string>;
  missing_values: Record<string, number>;
  duplicate_rows: number;
  memory_usage_mb: number;
  target_column: string | null;
  problem_type: string | null;
  is_processed: boolean;
  created_at: string;
}

export interface Experiment {
  id: number;
  uuid: string;
  name: string;
  status: string;
  problem_type: string | null;
  target_column: string;
  metrics: Record<string, unknown> | null;
  leaderboard: LeaderboardEntry[] | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  dataset_id: number;
}

export interface LeaderboardEntry {
  rank: number;
  model_id: number;
  name: string;
  algorithm: string;
  training_time: number;
  inference_time: number;
  model_size_mb: number;
  primary_score: number;
  metrics: Record<string, number>;
}

export interface Model {
  id: number;
  uuid: string;
  name: string;
  algorithm: string;
  library: string;
  status: string;
  metrics: Record<string, number> | null;
  hyperparameters: Record<string, unknown> | null;
  feature_importance: Record<string, number> | null;
  training_time_seconds: number | null;
  inference_time_ms: number | null;
  model_size_mb: number | null;
  is_best: boolean;
  created_at: string;
  experiment_id: number;
}

export interface Deployment {
  id: number;
  uuid: string;
  name: string;
  endpoint_url: string;
  status: string;
  api_key: string;
  request_count: number;
  last_used_at: string | null;
  created_at: string;
  model_id: number;
}

export interface Prediction {
  prediction: unknown;
  probability?: Record<string, number>;
  explanation?: Record<string, unknown>;
  model_id: number;
}

export interface TrainingProgress {
  experiment_id: number;
  status: string;
  current_step: string;
  progress_percentage: number;
  current_model: string | null;
  best_score: number | null;
  message: string | null;
}

export interface DatasetInspect {
  rows: number;
  columns: number;
  column_types: Record<string, string>;
  memory_usage_mb: number;
  missing_values: Record<string, number>;
  missing_percentage: Record<string, number>;
  duplicate_rows: number;
  numeric_summary: Record<string, Record<string, number>>;
  categorical_summary: Record<string, unknown>;
  correlation_matrix: Record<string, Record<string, number>> | null;
  class_distribution: Record<string, number> | null;
  suggested_problem_type: string | null;
  suggested_target: string | null;
}
