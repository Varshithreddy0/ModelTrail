"use client";

import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { PerformancePoint } from "../../types/dashboard";
import { Card, CardHeader, CardContent } from "../ui/Card";

interface Props {
  data: PerformancePoint[];
}

export default function PerformanceChart({ data }: Props) {
  /*
   * Show an empty state when there is no
   * performance data available.
   */
  if (data.length === 0) {
    return (
      <Card className="h-full flex items-center justify-center min-h-[300px]">
        <p className="text-text-muted">
          No performance data available yet.
        </p>
      </Card>
    );
  }

  /*
   * Determine which task types exist in the
   * performance timeline.
   */
  const hasRegression = data.some(
    (point) => point.task_type === "regression"
  );

  const hasClassification = data.some(
    (point) => point.task_type === "classification"
  );

  /*
   * Create separate chart values for:
   *
   * Regression       → R²
   * Classification   → Accuracy
   *
   * This prevents the two metrics from being
   * plotted as one single series.
   */
  const formattedData = data.map((point) => ({
    ...point,

    formattedDate: new Date(point.date).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
    }),

    regressionMetric:
      point.task_type === "regression"
        ? point.metric_value
        : null,

    classificationMetric:
      point.task_type === "classification"
        ? point.metric_value
        : null,
  }));

  /*
   * Custom tooltip displayed when the user
   * hovers over a chart point.
   */
  const CustomTooltip = ({ active, payload }: any) => {
    if (!active || !payload || payload.length === 0) {
      return null;
    }

    const point = payload[0].payload as PerformancePoint & {
      formattedDate: string;
      regressionMetric: number | null;
      classificationMetric: number | null;
    };

    const metricValue =
      point.task_type === "regression"
        ? point.regressionMetric
        : point.classificationMetric;

    return (
      <div className="bg-surface-elevated border border-border p-3 rounded-lg text-sm shadow-xl">
        <p className="font-medium text-text-primary mb-1">
          {point.experiment_name}
        </p>

        <p className="text-text-muted text-xs">
          Date: {new Date(point.date).toLocaleString()}
        </p>

        <p className="text-text-muted text-xs mt-1 capitalize">
          Task: {point.task_type}
        </p>

        <p className="text-primary mt-2 font-medium">
          {point.primary_metric}:{" "}
          <span className="font-bold">
            {typeof metricValue === "number"
              ? metricValue.toFixed(4)
              : "N/A"}
          </span>
        </p>
      </div>
    );
  };

  return (
    <Card className="h-full flex flex-col">
      {/* Chart Header */}
      <CardHeader className="py-4 border-b border-border/50">
        <div className="flex items-center justify-between gap-4">
          <div>
            <h3 className="text-text-primary font-medium">
              Model Performance Timeline
            </h3>

            <p className="text-xs text-text-muted mt-1">
              {hasRegression && hasClassification
                ? "Regression R² and Classification Accuracy"
                : hasRegression
                  ? "Regression R² performance"
                  : "Classification Accuracy performance"}
            </p>
          </div>
        </div>
      </CardHeader>

      {/* Chart */}
      <CardContent className="flex-1 p-4 min-h-[300px]">
        <div className="h-full w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={formattedData}
              margin={{
                top: 5,
                right: 20,
                bottom: 5,
                left: 0,
              }}
            >
              {/* Grid */}
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="var(--border)"
                vertical={false}
              />

              {/* X Axis */}
              <XAxis
                dataKey="formattedDate"
                stroke="var(--text-muted)"
                fontSize={12}
                tickLine={false}
                axisLine={false}
                dy={10}
              />

              {/* Y Axis */}
              <YAxis
                stroke="var(--text-muted)"
                fontSize={12}
                tickLine={false}
                axisLine={false}
                tickFormatter={(value) => value.toFixed(2)}
                dx={-10}
              />

              {/* Tooltip */}
              <Tooltip
                content={<CustomTooltip />}
                cursor={{
                  stroke: "var(--border)",
                }}
              />

              {/* Legend */}
              {hasRegression && hasClassification && (
                <Legend
                  wrapperStyle={{
                    fontSize: "12px",
                    paddingTop: "8px",
                  }}
                />
              )}

              {/* =====================================================
                  REGRESSION
                  ===================================================== */}

              {hasRegression && (
                <Line
                  type="monotone"
                  dataKey="regressionMetric"
                  name="Regression R²"
                  stroke="var(--primary)"
                  strokeWidth={3}
                  connectNulls={false}
                  dot={{
                    r: 4,
                    fill: "var(--surface)",
                    stroke: "var(--primary)",
                    strokeWidth: 2,
                  }}
                  activeDot={{
                    r: 6,
                    fill: "var(--primary)",
                    stroke: "var(--surface)",
                    strokeWidth: 2,
                  }}
                />
              )}

              {/* =====================================================
                  CLASSIFICATION
                  ===================================================== */}

              {hasClassification && (
                <Line
                  type="monotone"
                  dataKey="classificationMetric"
                  name="Classification Accuracy"
                  stroke="var(--secondary)"
                  strokeWidth={3}
                  connectNulls={false}
                  dot={{
                    r: 4,
                    fill: "var(--surface)",
                    stroke: "var(--secondary)",
                    strokeWidth: 2,
                  }}
                  activeDot={{
                    r: 6,
                    fill: "var(--secondary)",
                    stroke: "var(--surface)",
                    strokeWidth: 2,
                  }}
                />
              )}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}