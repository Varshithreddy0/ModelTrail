export interface RecentExperiment {
  id: string;
  name: string;
  target_column: string;
  task_type: string;
  status: string;
  metrics: Record<string, number>;
  created_at: string;
}

export interface RecentDataset {
  id: string;
  original_filename: string;
  file_format: string;
  row_count: number;
  column_count: number;
  status: string;
  created_at: string;
}

export interface PerformancePoint {
  date: string;
  experiment_name: string;
  task_type: string;
  primary_metric: string;
  metric_value: number;
}

export interface DashboardStats {
  total_datasets: number;
  total_experiments: number;
  completed_experiments: number;
  failed_experiments: number;
  pending_experiments: number;
  regression_experiments: number;
  classification_experiments: number;
  success_rate: number;
  average_r2: number | null;
  average_rmse: number | null;
  average_mae: number | null;
  average_accuracy: number | null;
  recent_experiments: RecentExperiment[];
  recent_datasets: RecentDataset[];
  performance_timeline: PerformancePoint[];
}
