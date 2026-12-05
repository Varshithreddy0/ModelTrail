"use client";

import { useState, useEffect, useRef } from "react";
import Link from "next/link";
import {
  Activity,
  Beaker,
  ChevronRight,
  Clock,
  Target,
  BarChart2,
  Trash2,
} from "lucide-react";

import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import {
  StatusBadge,
  TaskBadge,
} from "@/components/ui/StatusBadge";
import { API_BASE_URL } from "@/lib/config";

interface Experiment {
  id: string;
  dataset_id: string;
  name: string;
  target_column: string;
  task_type: string;
  status: string;
  model_path: string | null;
  metrics: Record<string, number> | null;
  hyperparameters: Record<string, any> | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

interface CompatibilityInfo {
  compatible: boolean;
  reason: string | null;
}

interface ComparisonResponse {
  experiments: Experiment[];
  task_type: string | null;
  metric_directions: Record<string, string>;
  best_experiment_id: string | null;
  compatibility: CompatibilityInfo;
}

export default function ExperimentsPage() {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [comparing, setComparing] = useState(false);
  const [compareError, setCompareError] = useState<string | null>(null);

  const [deleteExpId, setDeleteExpId] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const comparisonRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchExperiments();
  }, []);

  const fetchExperiments = async () => {
    try {
      setLoading(true);
      setError(null);

      const res = await fetch(
        `${API_BASE_URL}/api/experiments`
      );

      if (!res.ok) {
        throw new Error("Failed to load experiments.");
      }

      const data = await res.json();
      setExperiments(data);
    } catch (err) {
      console.error("Failed to fetch experiments", err);
      setError("Network error while fetching experiments.");
    } finally {
      setLoading(false);
    }
  };

  const toggleSelection = (id: string) => {
    const newSet = new Set(selectedIds);
    if (newSet.has(id)) {
      newSet.delete(id);
    } else {
      newSet.add(id);
    }
    setSelectedIds(newSet);
  };

  const handleCompare = async () => {
    if (selectedIds.size < 2) return;
    try {
      setComparing(true);
      setCompareError(null);
      setComparison(null);

      const res = await fetch(`${API_BASE_URL}/api/experiments/compare`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ experiment_ids: Array.from(selectedIds) })
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => null);
        throw new Error(errorData?.detail || "Failed to compare experiments");
      }

      const data = await res.json();
      setComparison(data);

      setTimeout(() => {
        comparisonRef.current?.scrollIntoView({ behavior: 'smooth' });
      }, 100);

    } catch (err: any) {
      setCompareError(err.message);
    } finally {
      setComparing(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteExpId) return;
    try {
      setIsDeleting(true);
      setDeleteError(null);

      const res = await fetch(`${API_BASE_URL}/api/experiments/${deleteExpId}`, {
        method: "DELETE",
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => null);
        throw new Error(errorData?.detail || "Failed to delete experiment");
      }

      setExperiments(prev => prev.filter(e => e.id !== deleteExpId));

      const newSelected = new Set(selectedIds);
      if (newSelected.has(deleteExpId)) {
        newSelected.delete(deleteExpId);
        setSelectedIds(newSelected);
      }

      setDeleteExpId(null);
    } catch (err: any) {
      setDeleteError(err.message);
    } finally {
      setIsDeleting(false);
    }
  };

  const formatPerformance = (experiment: Experiment) => {
    if (!experiment.metrics) {
      return "N/A";
    }

    if (experiment.task_type === "regression") {
      const r2 = experiment.metrics.R2;
      const rmse = experiment.metrics.RMSE;

      return (
        <div className="space-y-1">
          {r2 !== undefined && (
            <div>
              <span className="text-text-muted">R²:</span>{" "}
              <span className="font-mono font-semibold text-text-primary">
                {r2.toFixed(4)}
              </span>
            </div>
          )}

          {rmse !== undefined && (
            <div>
              <span className="text-text-muted">RMSE:</span>{" "}
              <span className="font-mono text-text-secondary">
                {rmse.toFixed(2)}
              </span>
            </div>
          )}
        </div>
      );
    }

    if (experiment.task_type === "classification") {
      const accuracy = experiment.metrics.Accuracy;

      if (accuracy !== undefined) {
        return (
          <div>
            <span className="text-text-muted">Accuracy:</span>{" "}
            <span className="font-mono font-semibold text-text-primary">
              {(accuracy * 100).toFixed(2)}%
            </span>
          </div>
        );
      }
    }

    return "N/A";
  };

  if (loading) {
    return (
      <div className="space-y-8 animate-pulse">
        <div className="h-16 bg-surface-elevated rounded w-1/3" />
        <div className="h-96 bg-surface-elevated rounded-xl" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Card className="p-8 max-w-md text-center">
          <h2 className="text-xl font-bold text-text-primary mb-4">
            Unable to load experiments
          </h2>

          <p className="text-text-secondary mb-6">
            {error}
          </p>

          <Button
            variant="primary"
            onClick={fetchExperiments}
          >
            Retry
          </Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-8 relative pb-24">
      <PageHeader
        title="Experiments"
        description="View and compare your trained machine learning models."
      >
        <Link href="/datasets">
          <Button variant="primary">
            New Experiment
          </Button>
        </Link>
      </PageHeader>

      {experiments.length === 0 ? (
        <Card className="p-16 text-center flex flex-col items-center justify-center">
          <div className="w-16 h-16 bg-surface-elevated rounded-full flex items-center justify-center mb-4 text-text-muted">
            <Beaker size={32} />
          </div>

          <h3 className="text-xl font-medium text-text-primary mb-2">
            No experiments found
          </h3>

          <p className="text-text-muted mb-6 max-w-sm mx-auto">
            Train a model from the Datasets page to create your
            first experiment.
          </p>

          <Link href="/datasets">
            <Button variant="primary">
              Go to Datasets
            </Button>
          </Link>
        </Card>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-surface-elevated text-text-muted uppercase text-xs">
                <tr>
                  <th className="px-6 py-4 font-semibold whitespace-nowrap w-12">
                    {/* Checkbox placeholder */}
                  </th>
                  <th className="px-6 py-4 font-semibold whitespace-nowrap">
                    Name
                  </th>

                  <th className="px-6 py-4 font-semibold whitespace-nowrap">
                    Target
                  </th>

                  <th className="px-6 py-4 font-semibold whitespace-nowrap">
                    Task
                  </th>

                  <th className="px-6 py-4 font-semibold whitespace-nowrap">
                    Status
                  </th>

                  <th className="px-6 py-4 font-semibold whitespace-nowrap">
                    Performance
                  </th>

                  <th className="px-6 py-4 font-semibold whitespace-nowrap">
                    Created
                  </th>

                  <th className="px-6 py-4 font-semibold text-right whitespace-nowrap">
                    Actions
                  </th>
                </tr>
              </thead>

              <tbody className="divide-y divide-border">
                {experiments.map((exp) => {
                  const isSelectable = exp.status === 'completed';
                  const isSelected = selectedIds.has(exp.id);

                  return (
                    <tr
                      key={exp.id}
                      className={`hover:bg-surface-elevated/50 transition-colors group ${isSelected ? 'bg-primary/5 hover:bg-primary/10' : ''}`}
                    >
                      <td className="px-6 py-4">
                        <input
                          type="checkbox"
                          disabled={!isSelectable}
                          checked={isSelected}
                          onChange={() => toggleSelection(exp.id)}
                          className="w-4 h-4 rounded border-border text-primary focus:ring-primary focus:ring-offset-surface cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 bg-surface"
                        />
                      </td>
                      {/* Name */}
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <Activity
                            size={16}
                            className="text-primary shrink-0"
                          />

                          <span
                            className="font-medium text-text-primary truncate max-w-[200px]"
                            title={exp.name}
                          >
                            {exp.name}
                          </span>
                        </div>
                      </td>

                      {/* Target */}
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-2 text-text-secondary">
                          <Target
                            size={14}
                            className="text-text-muted"
                          />

                          <span
                            className="font-mono text-xs"
                            title={exp.target_column}
                          >
                            {exp.target_column}
                          </span>
                        </div>
                      </td>

                      {/* Task */}
                      <td className="px-6 py-4">
                        <TaskBadge task={exp.task_type} />
                      </td>

                      {/* Status */}
                      <td className="px-6 py-4">
                        <StatusBadge status={exp.status} />
                      </td>

                      {/* Performance */}
                      <td className="px-6 py-4">
                        <div className="text-xs">
                          {formatPerformance(exp)}
                        </div>
                      </td>

                      {/* Created */}
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-1.5 text-text-muted text-xs">
                          <Clock size={12} />

                          {new Date(
                            exp.created_at
                          ).toLocaleDateString()}
                        </div>
                      </td>

                      {/* Actions */}
                      <td className="px-6 py-4 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Link
                            href={`/experiments/${exp.id}`}
                          >
                            <Button
                              variant="ghost"
                              size="sm"
                              className="group-hover:bg-primary/10 group-hover:text-primary"
                            >
                              Details
                              <ChevronRight
                                size={16}
                                className="ml-1"
                              />
                            </Button>
                          </Link>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-text-muted hover:text-red-500 hover:bg-red-500/10"
                            onClick={() => {
                              setDeleteExpId(exp.id);
                              setDeleteError(null);
                            }}
                          >
                            <Trash2 size={16} />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Compare Floating Action */}
      {selectedIds.size > 0 && (
        <div className="fixed bottom-8 left-1/2 -translate-x-1/2 z-50 bg-surface-elevated border border-border shadow-2xl rounded-full px-6 py-4 flex items-center gap-6 animate-in slide-in-from-bottom-10 fade-in duration-300">
          <div className="text-text-primary font-medium">
            <span className="text-primary font-bold">{selectedIds.size}</span> selected
          </div>
          <Button
            variant="primary"
            onClick={handleCompare}
            disabled={selectedIds.size < 2 || comparing}
          >
            {comparing ? "Comparing..." : "Compare Experiments"}
          </Button>
        </div>
      )}

      {/* Comparison Results */}
      <div ref={comparisonRef}>
        {(comparison || compareError) && (
          <Card className="p-6 scroll-mt-24 border-primary/20 shadow-[0_0_15px_rgba(var(--primary),0.1)]">
            <div className="flex items-center gap-3 mb-6">
              <BarChart2 className="text-primary" />
              <h2 className="text-xl font-bold text-text-primary">Comparison Results</h2>
            </div>

            {compareError && (
              <div className="bg-red-500/10 border border-red-500/20 text-red-500 p-4 rounded-lg">
                {compareError}
              </div>
            )}

            {comparison && !comparison.compatibility.compatible && (
              <div className="bg-yellow-500/10 border border-yellow-500/20 text-yellow-500 p-6 rounded-lg text-center">
                <h3 className="text-lg font-bold mb-2">Incompatible Experiments</h3>
                <p>{comparison.compatibility.reason}</p>
              </div>
            )}

            {comparison && comparison.compatibility.compatible && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead className="bg-surface text-text-muted uppercase text-xs">
                    <tr>
                      <th className="px-6 py-4 font-semibold border-b border-border rounded-tl-lg">Metric</th>
                      {comparison.experiments.map((exp, idx) => (
                        <th key={exp.id} className={`px-6 py-4 font-semibold border-b border-border ${exp.id === comparison.best_experiment_id ? 'text-primary bg-primary/5' : ''} ${idx === comparison.experiments.length - 1 ? 'rounded-tr-lg' : ''}`}>
                          <div className="flex items-center gap-2">
                            {exp.name}
                            {exp.id === comparison.best_experiment_id && (
                              <span className="inline-flex items-center rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
                                Winner
                              </span>
                            )}
                          </div>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {Object.keys(comparison.metric_directions).map(metric => (
                      <tr key={metric} className="hover:bg-surface-elevated/30">
                        <td className="px-6 py-4 font-medium text-text-primary bg-surface/50">
                          {metric} <span className="text-text-muted text-xs font-normal ml-1">({comparison.metric_directions[metric]} is better)</span>
                        </td>
                        {comparison.experiments.map(exp => {
                          const val = exp.metrics?.[metric];
                          let isBest = false;

                          if (val !== undefined && val !== null) {
                            const direction = comparison.metric_directions[metric];
                            const allVals = comparison.experiments
                              .map(e => e.metrics?.[metric])
                              .filter(v => v !== undefined && v !== null) as number[];

                            if (allVals.length > 0) {
                              const bestVal = direction === 'lower' ? Math.min(...allVals) : Math.max(...allVals);
                              isBest = val === bestVal;
                            }
                          }

                          return (
                            <td key={exp.id} className={`px-6 py-4 font-mono ${exp.id === comparison.best_experiment_id ? 'bg-primary/5' : ''} ${isBest ? 'text-primary font-bold' : 'text-text-secondary'}`}>
                              {val !== undefined && val !== null ? val.toFixed(4) : '-'}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        )}
      </div>

      {/* Delete Confirmation Modal */}
      {deleteExpId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="bg-surface-elevated border border-border p-6 rounded-xl shadow-2xl max-w-md w-full animate-in zoom-in-95 duration-200">
            <h3 className="text-xl font-bold text-text-primary mb-2 flex items-center gap-2">
              <Trash2 className="text-red-500" />
              Delete Experiment
            </h3>
            <p className="text-text-secondary mb-4">
              Are you sure you want to delete this experiment? This will remove its stored model artifact and cannot be undone.
            </p>

            {deleteError && (
              <div className="bg-red-500/10 border border-red-500/20 text-red-500 p-3 rounded mb-4 text-sm">
                {deleteError}
              </div>
            )}

            <div className="flex justify-end gap-3 mt-6">
              <Button
                variant="ghost"
                onClick={() => {
                  if (!isDeleting) {
                    setDeleteExpId(null);
                    setDeleteError(null);
                  }
                }}
                disabled={isDeleting}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                className="bg-red-500 hover:bg-red-600 text-white border-none"
                onClick={confirmDelete}
                disabled={isDeleting}
              >
                {isDeleting ? "Deleting..." : "Delete"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
