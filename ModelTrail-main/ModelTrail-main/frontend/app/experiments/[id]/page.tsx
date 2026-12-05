"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import {
  Target,
  Activity,
  Clock,
  Play,
  Database,
  AlertCircle,
  Settings2,
  BarChart3,
  Info,
  ListFilter,
  Layers3,
  Layers,
} from "lucide-react";
import EvaluationSection from "@/components/experiments/EvaluationSection";
import { RegisterModelModal } from "@/components/models/RegisterModelModal";
import { API_BASE_URL } from "@/lib/config";


interface ExperimentFeatures {
  experiment_id: string;
  target_column: string;
  task_type: string;
  numerical_features: string[];
  categorical_features: string[];
}

export default function ExperimentDetailsPage() {
  const params = useParams();
  const experimentId = params.id as string;

  const [experiment, setExperiment] = useState<any>(null);
  const [features, setFeatures] = useState<ExperimentFeatures | null>(null);

  const [loading, setLoading] = useState(true);
  const [featuresLoading, setFeaturesLoading] = useState(true);

  const [error, setError] = useState<string | null>(null);
  const [featuresError, setFeaturesError] = useState<string | null>(null);

  const [evaluation, setEvaluation] = useState<any>(null);
  const [evaluationLoading, setEvaluationLoading] = useState(false);
  const [evaluationError, setEvaluationError] = useState<string | null>(null);

  const [isRegisterModalOpen, setIsRegisterModalOpen] = useState(false);


  useEffect(() => {
    const fetchExperiment = async () => {
      try {
        const res = await fetch(
          `${API_BASE_URL}/api/experiments/${experimentId}`
        );

        if (res.ok) {
          const data = await res.json();
          setExperiment(data);
        } else if (res.status === 404) {
          setError("Experiment not found");
        } else {
          setError("Failed to load experiment details.");
        }
      } catch (err) {
        console.error(err);
        setError("Network error while fetching experiment.");
      } finally {
        setLoading(false);
      }
    };

    const fetchFeatures = async () => {
      try {
        const res = await fetch(
          `${API_BASE_URL}/api/experiments/${experimentId}/features`
        );

        if (res.ok) {
          const data = await res.json();
          setFeatures(data);
        } else {
          const errData = await res.json().catch(() => null);
          setFeaturesError(
            errData?.detail || "Failed to load feature metadata."
          );
        }
      } catch (err) {
        console.error(err);
        setFeaturesError(
          "Network error while fetching feature metadata."
        );
      } finally {
        setFeaturesLoading(false);
      }
    };

    fetchExperiment();
    fetchFeatures();
  }, [experimentId]);

  // Fetch evaluation separately once experiment is loaded and completed
  useEffect(() => {
    if (!experiment || experiment.status !== "completed") return;

    const fetchEvaluation = async () => {
      setEvaluationLoading(true);
      try {
        const res = await fetch(`${API_BASE_URL}/api/experiments/${experimentId}/evaluate`);
        if (res.ok) {
          const data = await res.json();
          setEvaluation(data);
        } else {
          const errData = await res.json().catch(() => null);
          setEvaluationError(errData?.detail || "Failed to load evaluation.");
        }
      } catch (err) {
        console.error(err);
        setEvaluationError("Network error while fetching evaluation.");
      } finally {
        setEvaluationLoading(false);
      }
    };

    fetchEvaluation();
  }, [experimentId, experiment]);

  if (loading) {
    return (
      <div className="space-y-8 animate-pulse">
        <div className="h-16 bg-surface-elevated rounded w-1/3"></div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-24 bg-surface-elevated rounded-xl"
            ></div>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="h-64 bg-surface-elevated rounded-xl"></div>
          <div className="h-64 bg-surface-elevated rounded-xl"></div>
        </div>
      </div>
    );
  }

  if (error || !experiment) {
    return (
      <div className="flex items-center justify-center h-full min-h-[60vh]">
        <Card className="p-8 max-w-md text-center">
          <h2 className="text-xl font-bold text-text-primary mb-4">
            {error || "Experiment not found"}
          </h2>

          <p className="text-text-secondary mb-6">
            The experiment you are looking for does not exist or could not
            be loaded.
          </p>

          <Link href="/experiments">
            <Button variant="primary">
              Back to Experiments
            </Button>
          </Link>
        </Card>
      </div>
    );
  }

  const renderValue = (value: any) => {
    if (value === null || value === undefined) {
      return (
        <span className="text-text-muted italic">
          null
        </span>
      );
    }

    if (typeof value === "number") {
      return (
        <span className="font-mono">
          {Number.isInteger(value) ? value : value.toFixed(4)}
        </span>
      );
    }

    if (
      typeof value === "string" ||
      typeof value === "boolean"
    ) {
      return String(value);
    }

    return (
      <span className="font-mono text-xs">
        {JSON.stringify(value, null, 2)}
      </span>
    );
  };

  return (
    <div className="space-y-8">

      {/* Page Header */}
      <PageHeader
        title={experiment.name}
        description={`ID: ${experiment.id}`}
        backHref="/experiments"
        backLabel="Back to Experiments"
      >
        <Link href={`/datasets/${experiment.dataset_id}`}>
          <Button variant="secondary">
            <Database size={16} className="mr-2" />
            View Dataset
          </Button>
        </Link>

        {experiment.status === "completed" && (
          <>
            <Button variant="secondary" onClick={() => setIsRegisterModalOpen(true)}>
              <Layers size={16} className="mr-2" />
              Register Model
            </Button>
            <Link href={`/experiments/${experiment.id}/predict`}>
              <Button variant="primary">
                <Play
                  size={16}
                  className="mr-2"
                  fill="currentColor"
                />
                Run Prediction
              </Button>
            </Link>
          </>
        )}
      </PageHeader>

      <RegisterModelModal
        isOpen={isRegisterModalOpen}
        onClose={() => setIsRegisterModalOpen(false)}
        experimentId={experiment.id}
        experimentName={experiment.name}
        taskType={experiment.task_type}
      />


      {/* Training Error */}
      {experiment.status === "failed" &&
        experiment.error_message && (
          <Card className="bg-error/10 border-error/20 p-6 flex items-start gap-4">
            <AlertCircle className="text-error shrink-0 mt-0.5" />

            <div>
              <h3 className="text-error font-semibold mb-1">
                Training Failed
              </h3>

              <p className="text-sm text-error/80 font-mono break-words">
                {experiment.error_message}
              </p>
            </div>
          </Card>
        )}

      {/* Overview Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-6">

        {/* Target */}
        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-primary/10 text-primary mr-4 shrink-0">
            <Target size={20} />
          </div>

          <div className="min-w-0">
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Target
            </p>

            <p
              className="text-lg font-bold text-text-primary truncate"
              title={experiment.target_column}
            >
              {experiment.target_column}
            </p>
          </div>
        </Card>

        {/* Task */}
        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-secondary/10 text-secondary mr-4 shrink-0">
            <Activity size={20} />
          </div>

          <div className="min-w-0">
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Task
            </p>

            <p className="text-lg font-bold text-text-primary capitalize truncate">
              {experiment.task_type}
            </p>
          </div>
        </Card>

        {/* Status */}
        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-surface/50 text-text-secondary mr-4 shrink-0 border border-border">
            <div className="w-5 h-5 flex items-center justify-center">
              <StatusBadge status={experiment.status} />
            </div>
          </div>

          <div className="min-w-0">
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Status
            </p>

            <p className="text-lg font-bold text-text-primary capitalize truncate">
              {experiment.status}
            </p>
          </div>
        </Card>

        {/* Created */}
        <Card className="flex items-center p-4 bg-surface-elevated/50">
          <div className="p-3 rounded-lg bg-accent/10 text-accent mr-4 shrink-0">
            <Clock size={20} />
          </div>

          <div className="min-w-0">
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-1">
              Created
            </p>

            <p className="text-base font-medium text-text-primary truncate">
              {new Date(
                experiment.created_at + "Z"
              ).toLocaleDateString()}
            </p>
          </div>
        </Card>
      </div>

      {/* Metrics + Configuration */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">

        {/* Training Metrics */}
        <Card className="overflow-hidden">
          <CardHeader className="bg-surface-elevated/50 border-b border-border">
            <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
              <BarChart3 size={18} className="text-primary" />
              Training Metrics
            </h2>
          </CardHeader>

          <div className="p-0">
            {!experiment.metrics ||
              Object.keys(experiment.metrics).length === 0 ? (
              <div className="p-6 text-center text-text-muted text-sm">
                No metrics available.
              </div>
            ) : (
              <div className="divide-y divide-border">
                {Object.entries(experiment.metrics).map(
                  ([key, value]) => (
                    <div
                      key={key}
                      className="px-6 py-4 flex justify-between items-center text-sm hover:bg-surface-elevated/30 transition-colors"
                    >
                      <span className="text-text-secondary font-medium">
                        {key}
                      </span>

                      <span className="text-text-primary">
                        {renderValue(value)}
                      </span>
                    </div>
                  )
                )}
              </div>
            )}
          </div>
        </Card>

        {/* Model Configuration */}
        <Card className="overflow-hidden">
          <CardHeader className="bg-surface-elevated/50 border-b border-border">
            <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
              <Settings2 size={18} className="text-secondary" />
              Model Configuration
            </h2>
          </CardHeader>

          <div className="p-0">
            {!experiment.hyperparameters ||
              Object.keys(experiment.hyperparameters).length === 0 ? (
              <div className="p-6 text-center text-text-muted text-sm">
                No configuration available.
              </div>
            ) : (
              <div className="divide-y divide-border">
                {Object.entries(
                  experiment.hyperparameters
                ).map(([key, value]) => (
                  <div
                    key={key}
                    className="px-6 py-4 flex justify-between items-start sm:items-center text-sm hover:bg-surface-elevated/30 transition-colors flex-col sm:flex-row gap-2"
                  >
                    <span className="text-text-secondary font-medium shrink-0">
                      {key}
                    </span>

                    <span className="text-text-primary text-left sm:text-right break-words max-w-full sm:max-w-[60%]">
                      {renderValue(value)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* Feature Summary */}
      <Card className="overflow-hidden">
        <CardHeader className="bg-surface-elevated/50 border-b border-border">
          <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
            <Layers3 size={18} className="text-accent" />
            Feature Summary
          </h2>
        </CardHeader>

        <CardContent className="p-6">

          {featuresLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="h-32 bg-surface-elevated rounded-xl animate-pulse" />
              <div className="h-32 bg-surface-elevated rounded-xl animate-pulse" />
            </div>
          ) : featuresError ? (
            <div className="flex items-center gap-3 text-error text-sm">
              <AlertCircle size={18} />
              <span>{featuresError}</span>
            </div>
          ) : features ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

              {/* Numerical Features */}
              <div className="rounded-xl border border-border bg-surface-elevated/30 p-5">
                <div className="flex items-center justify-between mb-4">

                  <div className="flex items-center gap-2">
                    <ListFilter
                      size={17}
                      className="text-secondary"
                    />

                    <h3 className="font-semibold text-text-primary">
                      Numerical Features
                    </h3>
                  </div>

                  <span className="text-xs font-mono px-2 py-1 rounded bg-secondary/10 text-secondary">
                    {features.numerical_features.length}
                  </span>
                </div>

                {features.numerical_features.length === 0 ? (
                  <p className="text-sm text-text-muted">
                    No numerical features.
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {features.numerical_features.map((feature) => (
                      <span
                        key={feature}
                        className="px-3 py-1.5 rounded-lg border border-border bg-surface text-text-secondary text-sm font-mono"
                      >
                        {feature}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Categorical Features */}
              <div className="rounded-xl border border-border bg-surface-elevated/30 p-5">
                <div className="flex items-center justify-between mb-4">

                  <div className="flex items-center gap-2">
                    <ListFilter
                      size={17}
                      className="text-accent"
                    />

                    <h3 className="font-semibold text-text-primary">
                      Categorical Features
                    </h3>
                  </div>

                  <span className="text-xs font-mono px-2 py-1 rounded bg-accent/10 text-accent">
                    {features.categorical_features.length}
                  </span>
                </div>

                {features.categorical_features.length === 0 ? (
                  <p className="text-sm text-text-muted">
                    No categorical features.
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {features.categorical_features.map((feature) => (
                      <span
                        key={feature}
                        className="px-3 py-1.5 rounded-lg border border-border bg-surface text-text-secondary text-sm font-mono"
                      >
                        {feature}
                      </span>
                    ))}
                  </div>
                )}
              </div>

            </div>
          ) : null}

        </CardContent>
      </Card>

      {/* Model Evaluation */}
      {experiment.status === "completed" && (
        <EvaluationSection
          evaluation={evaluation}
          loading={evaluationLoading}
          error={evaluationError}
        />
      )}

      {/* Experiment Information */}
      <Card className="overflow-hidden">
        <CardHeader className="bg-surface-elevated/50 border-b border-border">
          <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
            <Info size={18} className="text-accent" />
            Experiment Details
          </h2>
        </CardHeader>

        <CardContent className="p-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-x-12 gap-y-6 text-sm">

            <div className="flex justify-between items-center border-b border-border/50 pb-3">
              <span className="text-text-muted">
                Experiment ID
              </span>

              <span className="font-mono text-text-secondary truncate pl-4 text-xs">
                {experiment.id}
              </span>
            </div>

            <div className="flex justify-between items-center border-b border-border/50 pb-3">
              <span className="text-text-muted">
                Dataset ID
              </span>

              <Link
                href={`/datasets/${experiment.dataset_id}`}
                className="font-mono text-primary hover:text-blue-400 transition-colors truncate pl-4 text-xs"
              >
                {experiment.dataset_id}
              </Link>
            </div>

            <div className="flex justify-between items-center border-b border-border/50 pb-3">
              <span className="text-text-muted">
                Target Column
              </span>

              <span className="text-text-primary font-medium pl-4 text-right truncate">
                {experiment.target_column}
              </span>
            </div>

            <div className="flex justify-between items-center border-b border-border/50 pb-3">
              <span className="text-text-muted">
                Task Type
              </span>

              <span className="text-text-primary font-medium capitalize">
                {experiment.task_type}
              </span>
            </div>

            <div className="flex justify-between items-center border-b border-border/50 pb-3">
              <span className="text-text-muted">
                Status
              </span>

              <StatusBadge status={experiment.status} />
            </div>

            <div className="flex justify-between items-center border-b border-border/50 pb-3">
              <span className="text-text-muted">
                Created At
              </span>

              <span className="text-text-primary">
                {new Date(
                  experiment.created_at + "Z"
                ).toLocaleString()}
              </span>
            </div>

            <div className="flex justify-between items-start border-b border-border/50 pb-3 lg:col-span-2">
              <span className="text-text-muted shrink-0 mr-4">
                Model Path
              </span>

              <span className="text-text-secondary font-mono text-xs break-all text-right">
                {experiment.model_path ? (
                  experiment.model_path
                ) : (
                  <span className="italic text-text-muted">
                    Artifact not stored
                  </span>
                )}
              </span>
            </div>

          </div>
        </CardContent>
      </Card>

    </div>
  );
}