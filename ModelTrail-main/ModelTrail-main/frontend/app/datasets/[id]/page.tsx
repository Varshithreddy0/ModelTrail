"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";

import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Input";

import {
  FileSpreadsheet,
  HardDrive,
  Hash,
  Columns,
  Play,
  Activity,
  AlertTriangle,
  ShieldAlert,
  ExternalLink,
  CheckCircle2,
} from "lucide-react";
import { API_BASE_URL } from "@/lib/config";

interface TrainingResult {
  dataset_id: string;
  experiment_id: string;
  target_column: string;
  task_type: string;
  train_rows: number;
  test_rows: number;
  feature_count: number;
  metrics: Record<string, number>;
}

interface Dataset {
  id: string;
  original_filename: string;
  file_format: string;
  file_size: number;
  row_count: number;
  column_count: number;
  target_column?: string | null;
  detected_columns?: Record<string, any>;
  profile_data?: Record<string, any>;
  quality_data?: {
    duplicate_rows?: number;
    constant_columns?: string[];
    high_cardinality_columns?: string[];
    class_imbalance?: {
      detected?: boolean;
      message?: string;
    };
  } | null;
  leakage_warnings?: {
    warnings?: Array<{
      type: string;
      message: string;
    }>;
  } | null;
}

export default function DatasetDetailsPage() {
  const params = useParams();
  const datasetId = params.id as string;

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [loading, setLoading] = useState(true);

  const [targetColumn, setTargetColumn] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);

  const [training, setTraining] = useState(false);
  const [trainError, setTrainError] = useState<string | null>(null);
  const [trainResult, setTrainResult] =
    useState<TrainingResult | null>(null);

  const [trainTargetColumn, setTrainTargetColumn] = useState("");

  /*
   * Keep training target synchronized with analysis target.
   */
  useEffect(() => {
    if (targetColumn && !trainTargetColumn) {
      setTrainTargetColumn(targetColumn);
    }
  }, [targetColumn, trainTargetColumn]);

  /*
   * Load dataset details.
   */
  const fetchDatasetDetails = useCallback(async () => {
    try {
      setLoading(true);

      const res = await fetch(
        `${API_BASE_URL}/api/datasets/${datasetId}`,
        {
          cache: "no-store",
        }
      );

      if (!res.ok) {
        setDataset(null);
        return;
      }

      const data = await res.json();

      setDataset(data);

      if (data.target_column) {
        setTargetColumn(data.target_column);
        setTrainTargetColumn(data.target_column);
      }
    } catch (err) {
      console.error("Failed to fetch dataset:", err);
      setDataset(null);
    } finally {
      setLoading(false);
    }
  }, [datasetId]);

  useEffect(() => {
    fetchDatasetDetails();
  }, [fetchDatasetDetails]);

  /*
   * Run target analysis.
   */
  const handleAnalyze = async () => {
    if (!targetColumn) {
      return;
    }

    setAnalyzing(true);
    setAnalyzeError(null);

    try {
      const res = await fetch(
        `${API_BASE_URL}/api/datasets/${datasetId}/analyze`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            target_column: targetColumn,
          }),
        }
      );

      if (res.ok) {
        await fetchDatasetDetails();
      } else {
        let message = "Analysis failed.";

        try {
          const errorData = await res.json();
          message = errorData.detail || message;
        } catch {
          // Ignore invalid error response
        }

        setAnalyzeError(message);
      }
    } catch (err) {
      console.error("Analysis error:", err);
      setAnalyzeError("Network error during analysis.");
    } finally {
      setAnalyzing(false);
    }
  };

  /*
   * Train Random Forest model.
   */
  const handleTrain = async () => {
    if (!trainTargetColumn) {
      return;
    }

    setTraining(true);
    setTrainError(null);
    setTrainResult(null);

    try {
      const res = await fetch(
        `${API_BASE_URL}/api/datasets/${datasetId}/train`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            target_column: trainTargetColumn,
          }),
        }
      );

      if (res.ok) {
        const data: TrainingResult = await res.json();

        console.log("Training result:", data);

        setTrainResult(data);

        /*
         * Refresh dataset information after training.
         */
        await fetchDatasetDetails();
      } else {
        let message = "Training failed.";

        try {
          const errorData = await res.json();
          message = errorData.detail || message;
        } catch {
          // Ignore invalid error response
        }

        setTrainError(message);
      }
    } catch (err) {
      console.error("Training error:", err);
      setTrainError("Network error during training.");
    } finally {
      setTraining(false);
    }
  };

  /*
   * Format metric values safely.
   */
  const formatMetric = (value: unknown) => {
    if (typeof value !== "number") {
      return "N/A";
    }

    return value.toFixed(4);
  };

  /*
   * Loading state.
   */
  if (loading) {
    return (
      <div className="space-y-8 animate-pulse">
        <div className="h-16 bg-surface-elevated rounded w-1/3" />

        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-24 bg-surface-elevated rounded-xl"
            />
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 h-96 bg-surface-elevated rounded-xl" />

          <div className="space-y-8">
            <div className="h-48 bg-surface-elevated rounded-xl" />
            <div className="h-48 bg-surface-elevated rounded-xl" />
          </div>
        </div>
      </div>
    );
  }

  /*
   * Dataset not found.
   */
  if (!dataset) {
    return (
      <div className="flex items-center justify-center h-full min-h-[60vh]">
        <Card className="p-8 max-w-md text-center">
          <h2 className="text-xl font-bold text-text-primary mb-4">
            Dataset not found
          </h2>

          <p className="text-text-secondary mb-6">
            The dataset you are looking for does not exist or was
            deleted.
          </p>

          <Link href="/datasets">
            <Button variant="primary">
              Back to Datasets
            </Button>
          </Link>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <PageHeader
        title={dataset.original_filename}
        description={`ID: ${dataset.id}`}
        backHref="/datasets"
        backLabel="Back to Datasets"
      />

      {/* Overview Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-primary/10 text-primary mr-4">
            <FileSpreadsheet size={20} />
          </div>

          <div>
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Format
            </p>

            <p className="text-lg font-bold text-text-primary uppercase">
              {dataset.file_format}
            </p>
          </div>
        </Card>

        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-secondary/10 text-secondary mr-4">
            <HardDrive size={20} />
          </div>

          <div>
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Size
            </p>

            <p className="text-lg font-bold text-text-primary">
              {(dataset.file_size / (1024 * 1024)).toFixed(2)} MB
            </p>
          </div>
        </Card>

        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-accent/10 text-accent mr-4">
            <Hash size={20} />
          </div>

          <div>
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Rows
            </p>

            <p className="text-lg font-bold text-text-primary">
              {dataset.row_count}
            </p>
          </div>
        </Card>

        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-warning/10 text-warning mr-4">
            <Columns size={20} />
          </div>

          <div>
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Columns
            </p>

            <p className="text-lg font-bold text-text-primary">
              {dataset.column_count}
            </p>
          </div>
        </Card>
      </div>

      {/* Main Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main Column */}
        <div className="lg:col-span-2 space-y-8">
          {/* Column Profiling */}
          <Card className="overflow-hidden">
            <CardHeader>
              <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
                <Activity
                  size={18}
                  className="text-primary"
                />
                Column Profiling
              </h2>
            </CardHeader>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-surface-elevated text-text-muted">
                  <tr>
                    <th className="px-6 py-3 font-medium">
                      Column
                    </th>

                    <th className="px-6 py-3 font-medium">
                      Type
                    </th>

                    <th className="px-6 py-3 font-medium">
                      Null %
                    </th>

                    <th className="px-6 py-3 font-medium">
                      Unique
                    </th>

                    <th className="px-6 py-3 font-medium">
                      Mean/Freq
                    </th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-border">
                  {dataset.profile_data &&
                    Object.keys(dataset.profile_data).map(
                      (col) => {
                        const stats =
                          dataset.profile_data?.[col];

                        return (
                          <tr
                            key={col}
                            className="hover:bg-surface-elevated/30 transition-colors"
                          >
                            <td className="px-6 py-4 font-medium text-text-primary">
                              {col}
                            </td>

                            <td className="px-6 py-4 text-text-secondary">
                              <span className="bg-surface-elevated px-2 py-1 rounded text-xs border border-border">
                                {stats?.type ?? "-"}
                              </span>
                            </td>

                            <td className="px-6 py-4 text-text-secondary">
                              {stats?.null_percent ?? 0}%
                            </td>

                            <td className="px-6 py-4 text-text-secondary">
                              {stats?.unique_count ?? "-"}
                            </td>

                            <td className="px-6 py-4 text-text-secondary truncate max-w-[150px]">
                              {typeof stats?.mean ===
                                "number"
                                ? stats.mean.toFixed(2)
                                : stats?.top_values
                                  ? stats.top_values
                                    .slice(0, 2)
                                    .join(", ")
                                  : "-"}
                            </td>
                          </tr>
                        );
                      }
                    )}
                </tbody>
              </table>
            </div>
          </Card>

          {/* Training Result */}
          {trainResult && (
            <Card className="overflow-hidden border-primary/30 border-2">
              <CardHeader className="bg-primary/5 border-b border-border">
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
                      <CheckCircle2
                        size={19}
                        className="text-success"
                      />
                      Training Completed
                    </h2>

                    <p className="text-sm text-text-muted mt-1">
                      Your Random Forest model was trained
                      successfully.
                    </p>
                  </div>

                  <Link
                    href={`/experiments/${trainResult.experiment_id}`}
                  >
                    <Button variant="primary">
                      <ExternalLink
                        size={16}
                        className="mr-2"
                      />
                      View Experiment
                    </Button>
                  </Link>
                </div>
              </CardHeader>

              <CardContent className="p-6 space-y-6">
                {/* Training Information */}
                <div>
                  <h3 className="font-semibold text-text-primary mb-3">
                    Training Information
                  </h3>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="p-4 bg-surface-elevated rounded-lg">
                      <p className="text-xs text-text-muted mb-1">
                        Task Type
                      </p>

                      <p className="font-semibold text-text-primary capitalize">
                        {trainResult.task_type}
                      </p>
                    </div>

                    <div className="p-4 bg-surface-elevated rounded-lg">
                      <p className="text-xs text-text-muted mb-1">
                        Training Rows
                      </p>

                      <p className="font-semibold text-text-primary">
                        {trainResult.train_rows}
                      </p>
                    </div>

                    <div className="p-4 bg-surface-elevated rounded-lg">
                      <p className="text-xs text-text-muted mb-1">
                        Testing Rows
                      </p>

                      <p className="font-semibold text-text-primary">
                        {trainResult.test_rows}
                      </p>
                    </div>

                    <div className="p-4 bg-surface-elevated rounded-lg">
                      <p className="text-xs text-text-muted mb-1">
                        Features
                      </p>

                      <p className="font-semibold text-text-primary">
                        {trainResult.feature_count}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Metrics */}
                <div>
                  <h3 className="font-semibold text-text-primary mb-3">
                    Model Metrics
                  </h3>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    {trainResult.task_type ===
                      "regression" ? (
                      <>
                        <div className="p-4 bg-surface-elevated rounded-lg">
                          <p className="text-xs text-text-muted mb-1">
                            R² Score
                          </p>

                          <p className="text-lg font-bold text-primary">
                            {formatMetric(
                              trainResult.metrics?.R2
                            )}
                          </p>
                        </div>

                        <div className="p-4 bg-surface-elevated rounded-lg">
                          <p className="text-xs text-text-muted mb-1">
                            RMSE
                          </p>

                          <p className="text-lg font-bold text-text-primary">
                            {formatMetric(
                              trainResult.metrics?.RMSE
                            )}
                          </p>
                        </div>

                        <div className="p-4 bg-surface-elevated rounded-lg">
                          <p className="text-xs text-text-muted mb-1">
                            MAE
                          </p>

                          <p className="text-lg font-bold text-text-primary">
                            {formatMetric(
                              trainResult.metrics?.MAE
                            )}
                          </p>
                        </div>

                        <div className="p-4 bg-surface-elevated rounded-lg">
                          <p className="text-xs text-text-muted mb-1">
                            MSE
                          </p>

                          <p className="text-lg font-bold text-text-primary">
                            {formatMetric(
                              trainResult.metrics?.MSE
                            )}
                          </p>
                        </div>
                      </>
                    ) : (
                      <div className="p-4 bg-surface-elevated rounded-lg">
                        <p className="text-xs text-text-muted mb-1">
                          Accuracy
                        </p>

                        <p className="text-lg font-bold text-primary">
                          {formatMetric(
                            trainResult.metrics?.Accuracy
                          )}
                        </p>
                      </div>
                    )}
                  </div>
                </div>

                {/* Experiment ID */}
                <div className="p-4 bg-surface-elevated rounded-lg border border-border">
                  <p className="text-xs text-text-muted mb-1">
                    Experiment ID
                  </p>

                  <p className="font-mono text-xs text-text-secondary break-all">
                    {trainResult.experiment_id}
                  </p>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-8">
          {/* Target Analysis */}
          <Card>
            <CardHeader>
              <h2 className="text-lg font-bold text-text-primary mb-1">
                Target Analysis
              </h2>

              <p className="text-sm text-text-muted">
                Select a target column to run class imbalance
                checks and basic leakage detection.
              </p>
            </CardHeader>

            <CardContent className="space-y-4">
              <Select
                value={targetColumn}
                onChange={(e) => {
                  setTargetColumn(e.target.value);

                  if (!trainTargetColumn) {
                    setTrainTargetColumn(
                      e.target.value
                    );
                  }
                }}
              >
                <option value="">
                  -- Select Target --
                </option>

                {dataset.detected_columns &&
                  Object.keys(dataset.detected_columns).map(
                    (column) => (
                      <option
                        key={column}
                        value={column}
                      >
                        {column}
                      </option>
                    )
                  )}
              </Select>

              <Button
                onClick={handleAnalyze}
                disabled={!targetColumn || analyzing}
                className="w-full"
              >
                {analyzing
                  ? "Running..."
                  : "Run Analysis"}
              </Button>

              {analyzeError && (
                <p className="text-error text-sm">
                  {analyzeError}
                </p>
              )}
            </CardContent>
          </Card>

          {/* Quality Summary */}
          <Card>
            <CardHeader>
              <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
                <AlertTriangle
                  size={18}
                  className="text-warning"
                />
                Quality Warnings
              </h2>
            </CardHeader>

            <CardContent>
              {dataset.quality_data ? (
                <ul className="space-y-3 text-sm">
                  {(dataset.quality_data
                    .duplicate_rows ?? 0) > 0 && (
                      <li className="flex gap-2 text-warning">
                        <AlertTriangle
                          size={16}
                          className="shrink-0 mt-0.5"
                        />

                        <span>
                          {
                            dataset.quality_data
                              .duplicate_rows
                          }{" "}
                          duplicate rows found.
                        </span>
                      </li>
                    )}

                  {(
                    dataset.quality_data
                      .constant_columns ?? []
                  ).length > 0 && (
                      <li className="flex gap-2 text-warning">
                        <AlertTriangle
                          size={16}
                          className="shrink-0 mt-0.5"
                        />

                        <span>
                          Constant columns:{" "}
                          {dataset.quality_data.constant_columns?.join(
                            ", "
                          )}
                        </span>
                      </li>
                    )}

                  {(
                    dataset.quality_data
                      .high_cardinality_columns ?? []
                  ).length > 0 && (
                      <li className="flex gap-2 text-warning">
                        <AlertTriangle
                          size={16}
                          className="shrink-0 mt-0.5"
                        />

                        <span>
                          High cardinality:{" "}
                          {dataset.quality_data.high_cardinality_columns?.join(
                            ", "
                          )}
                        </span>
                      </li>
                    )}

                  {dataset.quality_data.class_imbalance
                    ?.detected && (
                      <li className="flex gap-2 text-warning font-medium">
                        <AlertTriangle
                          size={16}
                          className="shrink-0 mt-0.5"
                        />

                        <span>
                          {
                            dataset.quality_data
                              .class_imbalance.message
                          }
                        </span>
                      </li>
                    )}

                  {!(
                    (dataset.quality_data
                      .duplicate_rows ?? 0) > 0 ||
                    (
                      dataset.quality_data
                        .constant_columns ?? []
                    ).length > 0 ||
                    (
                      dataset.quality_data
                        .high_cardinality_columns ?? []
                    ).length > 0 ||
                    dataset.quality_data.class_imbalance
                      ?.detected
                  ) && (
                      <li className="text-success flex gap-2 items-start">
                        <ShieldAlert
                          size={16}
                          className="shrink-0 mt-0.5"
                        />

                        <span>
                          No major quality issues
                          detected.
                        </span>
                      </li>
                    )}
                </ul>
              ) : (
                <p className="text-text-muted text-sm">
                  Quality data not available.
                </p>
              )}
            </CardContent>
          </Card>

          {/* Leakage Signals */}
          <Card>
            <CardHeader>
              <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
                <ShieldAlert
                  size={18}
                  className="text-error"
                />
                Leakage Signals

                <span className="text-[10px] uppercase tracking-widest bg-surface-elevated px-2 py-0.5 rounded border border-border text-text-muted ml-auto">
                  V1
                </span>
              </h2>

              <p className="text-xs text-text-muted mt-1">
                These heuristic signals do not strictly prove
                data leakage.
              </p>
            </CardHeader>

            <CardContent>
              {dataset.leakage_warnings &&
                dataset.leakage_warnings.warnings &&
                dataset.leakage_warnings.warnings.length >
                0 ? (
                <ul className="space-y-3">
                  {dataset.leakage_warnings.warnings.map(
                    (warning, index) => {
                      const isCritical =
                        warning.type ===
                        "direct_target_duplicate" ||
                        warning.type ===
                        "target_leakage";

                      const isNameSimilarity =
                        warning.type ===
                        "name_similarity";

                      const isHighCorrelation =
                        warning.type ===
                        "high_correlation";

                      const tone = isCritical
                        ? {
                          text: "text-error",
                          bg: "bg-error/10",
                          border:
                            "border-error/20",
                          icon: AlertTriangle,
                        }
                        : isNameSimilarity
                          ? {
                            text: "text-warning",
                            bg: "bg-warning/10",
                            border:
                              "border-warning/20",
                            icon: AlertTriangle,
                          }
                          : isHighCorrelation
                            ? {
                              text: "text-primary",
                              bg: "bg-primary/10",
                              border:
                                "border-primary/20",
                              icon: Activity,
                            }
                            : {
                              text:
                                "text-text-secondary",
                              bg:
                                "bg-surface-elevated",
                              border:
                                "border-border",
                              icon: ShieldAlert,
                            };

                      const Icon = tone.icon;

                      return (
                        <li
                          key={index}
                          className={`flex gap-3 rounded-lg border p-3 ${tone.bg} ${tone.border}`}
                        >
                          <Icon
                            size={17}
                            className={`shrink-0 mt-0.5 ${tone.text}`}
                          />

                          <div className="space-y-1">
                            <p
                              className={`font-medium ${tone.text}`}
                            >
                              {isCritical
                                ? "Potential Data Leakage"
                                : isNameSimilarity
                                  ? "Potential Leakage"
                                  : isHighCorrelation
                                    ? "Strong Predictive Relationship"
                                    : "Leakage Signal"}
                            </p>

                            <p className="text-text-secondary leading-relaxed">
                              {warning.message}
                            </p>
                          </div>
                        </li>
                      );
                    }
                  )}
                </ul>
              ) : (
                <p className="text-success text-sm flex gap-2">
                  <ShieldAlert
                    size={16}
                    className="shrink-0 mt-0.5"
                  />

                  <span>
                    No obvious leakage signals found.
                  </span>
                </p>
              )}
            </CardContent>
          </Card>

          {/* Model Training */}
          <Card className="border-primary/50 border-2 shadow-lg shadow-primary/5">
            <CardHeader className="pb-4">
              <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
                <Play
                  size={18}
                  className="text-primary"
                  fill="currentColor"
                />
                Model Training
              </h2>

              <p className="text-sm text-text-muted mt-1">
                Train a CPU-optimized Random Forest model
                using the selected target.
              </p>
            </CardHeader>

            <CardContent>
              <div className="space-y-4">
                <Select
                  value={trainTargetColumn}
                  onChange={(e) =>
                    setTrainTargetColumn(
                      e.target.value
                    )
                  }
                >
                  <option value="">
                    -- Select Target --
                  </option>

                  {dataset.detected_columns &&
                    Object.keys(
                      dataset.detected_columns
                    ).map((column) => (
                      <option
                        key={column}
                        value={column}
                      >
                        {column}
                      </option>
                    ))}
                </Select>

                <Button
                  onClick={handleTrain}
                  disabled={
                    !trainTargetColumn || training
                  }
                  className="w-full"
                >
                  {training
                    ? "Training..."
                    : "Train Model"}
                </Button>

                {trainError && (
                  <div className="p-3 rounded-lg bg-error/10 border border-error/20">
                    <p className="text-error text-sm">
                      {trainError}
                    </p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}