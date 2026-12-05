"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { DashboardStats } from "@/types/dashboard";
import { MetricCard } from "@/components/dashboard/MetricCard";
import TaskBreakdownChart from "@/components/dashboard/TaskBreakdownChart";
import PerformanceChart from "@/components/dashboard/PerformanceChart";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge, TaskBadge } from "@/components/ui/StatusBadge";
import { Database, Activity, Target, TrendingUp, Plus } from "lucide-react";
import { API_BASE_URL } from "@/lib/config";

export default function Dashboard() {
  const [data, setData] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const fetchDashboard = async () => {
    try {
      setLoading(true);
      setError(false);
      const res = await fetch(`${API_BASE_URL}/api/dashboard/stats`);
      if (!res.ok) throw new Error("Failed to fetch");
      const json = await res.json();
      setData(json);
    } catch (err) {
      console.error(err);
      setError(true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  if (loading) {
    return (
      <div className="space-y-8 animate-pulse">
        <div className="h-12 bg-surface-elevated rounded w-1/3"></div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map(i => <div key={i} className="h-32 bg-surface-elevated rounded-xl"></div>)}
        </div>
        <div className="h-16 bg-surface-elevated rounded-xl"></div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 h-80 bg-surface-elevated rounded-xl"></div>
          <div className="h-80 bg-surface-elevated rounded-xl"></div>
        </div>
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="h-64 bg-surface-elevated rounded-xl"></div>
          <div className="h-64 bg-surface-elevated rounded-xl"></div>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex items-center justify-center h-full min-h-[60vh]">
        <Card className="p-8 max-w-md text-center">
          <h2 className="text-xl font-bold text-text-primary mb-4">Unable to load dashboard data</h2>
          <p className="text-text-secondary mb-6">There was a problem connecting to the ModelTrail backend.</p>
          <Button onClick={fetchDashboard} variant="primary">
            Retry Connection
          </Button>
        </Card>
      </div>
    );
  }

  const formatNumber = (val: number | null, decimals = 4) => {
    return val !== null ? val.toFixed(decimals) : "N/A";
  };

  return (
    <div className="space-y-8">
      <PageHeader
        title="Platform Overview"
        description="Monitor your machine learning models, datasets, and training performance."
      >
        <Link href="/experiments">
          <Button variant="secondary">View Experiments</Button>
        </Link>
        <Link href="/datasets">
          <Button variant="primary">
            <Plus size={16} className="mr-1.5" />
            Upload Dataset
          </Button>
        </Link>
      </PageHeader>

      {/* KPI Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total Datasets"
          value={data.total_datasets}
          icon={Database}
          accentColor="secondary"
        />

        <MetricCard
          title="Total Experiments"
          value={data.total_experiments}
          icon={Activity}
          accentColor="primary"
        />

        <MetricCard
          title="Success Rate"
          value={`${data.success_rate.toFixed(1)}%`}
          icon={Target}
          accentColor="success"
        />

        {data.regression_experiments > 0 ? (
          <MetricCard
            title="Average R²"
            value={formatNumber(data.average_r2)}
            icon={TrendingUp}
            accentColor="accent"
          />
        ) : (
          <MetricCard
            title="Average Accuracy"
            value={formatNumber(data.average_accuracy)}
            icon={TrendingUp}
            accentColor="accent"
          />
        )}
      </section>

      {/* Secondary Metrics */}
      <Card className="flex flex-wrap gap-6 items-center text-sm p-4 border-l-4 border-l-primary bg-surface-elevated">
        {data.regression_experiments > 0 && (
          <>
            <div className="flex items-center gap-2">
              <span className="text-text-muted">Average RMSE:</span>
              <span className="text-text-primary font-medium font-mono">
                {formatNumber(data.average_rmse)}
              </span>
            </div>

            <div className="w-px h-4 bg-border hidden sm:block"></div>

            <div className="flex items-center gap-2">
              <span className="text-text-muted">Average MAE:</span>
              <span className="text-text-primary font-medium font-mono">
                {formatNumber(data.average_mae)}
              </span>
            </div>
          </>
        )}

        {data.classification_experiments > 0 && (
          <>
            {data.regression_experiments > 0 && (
              <div className="w-px h-4 bg-border hidden sm:block"></div>
            )}

            <div className="flex items-center gap-2">
              <span className="text-text-muted">Average Accuracy:</span>
              <span className="text-text-primary font-medium font-mono">
                {formatNumber(data.average_accuracy)}
              </span>
            </div>
          </>
        )}
      </Card>

      {/* Charts Grid */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <PerformanceChart data={data.performance_timeline} />
        </div>
        <div>
          <TaskBreakdownChart
            regressionCount={data.regression_experiments}
            classificationCount={data.classification_experiments}
          />
        </div>
      </section>

      {/* Tables Grid */}
      <section className="grid grid-cols-1 xl:grid-cols-2 gap-6">

        {/* Recent Experiments */}
        <Card className="flex flex-col overflow-hidden">
          <div className="px-6 py-4 border-b border-border bg-surface-elevated/50">
            <h3 className="text-text-primary font-medium">Recent Experiments</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-text-muted uppercase bg-surface-elevated">
                <tr>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Name</th>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Task</th>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Status</th>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Metric</th>
                  <th className="px-6 py-3 font-medium text-right whitespace-nowrap">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.recent_experiments.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-6 py-8 text-center text-text-muted">No experiments found.</td>
                  </tr>
                ) : (
                  data.recent_experiments.map(exp => {
                    let metricVal = "N/A";
                    if (exp.metrics) {
                      if (exp.task_type === 'regression' && exp.metrics.R2 !== undefined) {
                        metricVal = `R²: ${exp.metrics.R2.toFixed(4)}`;
                      } else if (exp.task_type === 'classification' && exp.metrics.Accuracy !== undefined) {
                        metricVal = `Acc: ${exp.metrics.Accuracy.toFixed(4)}`;
                      } else if (exp.metrics.RMSE !== undefined) {
                        metricVal = `RMSE: ${exp.metrics.RMSE.toFixed(4)}`;
                      } else if (exp.metrics.MAE !== undefined) {
                        metricVal = `MAE: ${exp.metrics.MAE.toFixed(4)}`;
                      }
                    }

                    return (
                      <tr key={exp.id} className="hover:bg-surface-elevated/50 transition-colors">
                        <td className="px-6 py-4 font-medium text-text-primary truncate max-w-[120px]" title={exp.name}>{exp.name}</td>
                        <td className="px-6 py-4 whitespace-nowrap"><TaskBadge task={exp.task_type} /></td>
                        <td className="px-6 py-4 whitespace-nowrap"><StatusBadge status={exp.status} /></td>
                        <td className="px-6 py-4 text-text-secondary whitespace-nowrap font-mono text-xs">{metricVal}</td>
                        <td className="px-6 py-4 text-right whitespace-nowrap">
                          <Link href={`/experiments/${exp.id}`} className="text-primary hover:text-blue-400 font-medium transition-colors">
                            View →
                          </Link>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Recent Datasets */}
        <Card className="flex flex-col overflow-hidden">
          <div className="px-6 py-4 border-b border-border bg-surface-elevated/50">
            <h3 className="text-text-primary font-medium">Recent Datasets</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-text-muted uppercase bg-surface-elevated">
                <tr>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Filename</th>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Format</th>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Size</th>
                  <th className="px-6 py-3 font-medium whitespace-nowrap">Status</th>
                  <th className="px-6 py-3 font-medium text-right whitespace-nowrap">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.recent_datasets.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-6 py-8 text-center text-text-muted">No datasets found.</td>
                  </tr>
                ) : (
                  data.recent_datasets.map(ds => (
                    <tr key={ds.id} className="hover:bg-surface-elevated/50 transition-colors">
                      <td className="px-6 py-4 font-medium text-text-primary truncate max-w-[150px]" title={ds.original_filename}>
                        {ds.original_filename}
                      </td>
                      <td className="px-6 py-4 text-text-secondary uppercase whitespace-nowrap text-xs font-semibold tracking-wider">{ds.file_format}</td>
                      <td className="px-6 py-4 text-text-secondary whitespace-nowrap">{ds.row_count ? `${ds.row_count} rows` : "N/A"}</td>
                      <td className="px-6 py-4 whitespace-nowrap"><StatusBadge status={ds.status} /></td>
                      <td className="px-6 py-4 text-right whitespace-nowrap">
                        <Link href={`/datasets/${ds.id}`} className="text-primary hover:text-blue-400 font-medium transition-colors">
                          View →
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>

      </section>
    </div>
  );
}
