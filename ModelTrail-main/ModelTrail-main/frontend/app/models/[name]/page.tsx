"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import {
  Layers,
  Rocket,
  ShieldCheck,
  Archive,
  Play,
  AlertCircle,
  CheckCircle2,
  Clock,
  ArrowRight,
  Sparkles,
} from "lucide-react";
import { API_BASE_URL } from "@/lib/config";

interface ModelVersion {
  id: string;
  experiment_id: string;
  version: number;
  stage: string;
  description: string | null;
  mlflow_run_id: string | null;
  metrics_summary: Record<string, any> | null;
  created_at: string;
}

interface RegisteredModel {
  id: string;
  name: string;
  description: string | null;
  task_type: string;
  created_at: string;
  versions: ModelVersion[];
  latest_version: number | null;
  production_version: number | null;
}

export default function ModelDetailPage() {
  const params = useParams();
  const rawName = params.name as string;
  const modelName = decodeURIComponent(rawName);

  const [model, setModel] = useState<RegisteredModel | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [actionMessage, setActionMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Playground state
  const [activeTab, setActiveTab] = useState<"versions" | "predict">("versions");
  const [predictFeaturesJson, setPredictFeaturesJson] = useState<string>("{\n  \"feat1\": 3.5,\n  \"feat2\": \"A\"\n}");
  const [predictLoading, setPredictLoading] = useState(false);
  const [predictResult, setPredictResult] = useState<any>(null);
  const [predictError, setPredictError] = useState<string | null>(null);

  const fetchModelDetails = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/models/${encodeURIComponent(modelName)}`);
      if (res.ok) {
        const data = await res.json();
        setModel(data);
      } else if (res.status === 404) {
        setError(`Registered model '${modelName}' not found.`);
      } else {
        setError("Failed to load model details.");
      }
    } catch (err) {
      console.error(err);
      setError("Network error while fetching model details.");
    } finally {
      setLoading(false);
    }
  }, [modelName]);

  useEffect(() => {
    fetchModelDetails();
  }, [fetchModelDetails]);

  const handleStageTransition = async (version: number, targetStage: string) => {
    setActionLoading(version);
    setActionMessage(null);
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/models/${encodeURIComponent(modelName)}/versions/${version}/stage`,
        {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ stage: targetStage }),
        }
      );
      const data = await res.json();
      if (res.ok) {
        setActionMessage({
          type: "success",
          text: `Version ${version} updated to '${targetStage}' stage.`,
        });
        await fetchModelDetails();
      } else {
        setActionMessage({
          type: "error",
          text: data.detail || `Failed to update version ${version} stage.`,
        });
      }
    } catch (err: any) {
      setActionMessage({
        type: "error",
        text: err.message || "Network error updating stage.",
      });
    } finally {
      setActionLoading(null);
    }
  };

  const handleRunPredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setPredictLoading(true);
    setPredictResult(null);
    setPredictError(null);

    let parsedFeatures: any;
    try {
      parsedFeatures = JSON.parse(predictFeaturesJson);
    } catch (err) {
      setPredictError("Invalid JSON input format for features.");
      setPredictLoading(false);
      return;
    }

    try {
      const res = await fetch(`${API_BASE_URL}/api/models/${encodeURIComponent(modelName)}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ features: parsedFeatures }),
      });
      const data = await res.json();
      if (res.ok) {
        setPredictResult(data);
      } else {
        setPredictError(data.detail || "Prediction request failed.");
      }
    } catch (err: any) {
      setPredictError(err.message || "Network error during prediction.");
    } finally {
      setPredictLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-8 animate-pulse">
        <div className="h-16 bg-surface-elevated rounded w-1/3"></div>
        <div className="h-64 bg-surface-elevated rounded-xl"></div>
      </div>
    );
  }

  if (error || !model) {
    return (
      <div className="flex items-center justify-center min-h-[50vh]">
        <Card className="p-8 max-w-md text-center">
          <h2 className="text-xl font-bold text-text-primary mb-4">{error || "Model Not Found"}</h2>
          <p className="text-text-secondary mb-6 text-sm">
            The requested model registry asset could not be loaded.
          </p>
          <Link href="/models">
            <Button variant="primary">Back to Model Registry</Button>
          </Link>
        </Card>
      </div>
    );
  }

  const getStageBadge = (stage: string) => {
    switch (stage) {
      case "Production":
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-success/15 text-success border border-success/30 font-mono">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-success"></span>
            </span>
            Production
          </span>
        );
      case "Staging":
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-warning/15 text-warning border border-warning/30 font-mono">
            <ShieldCheck size={13} />
            Staging
          </span>
        );
      case "Archived":
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-surface-elevated text-text-muted border border-border font-mono">
            <Archive size={13} />
            Archived
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-primary/10 text-primary border border-primary/20 font-mono">
            Draft
          </span>
        );
    }
  };

  return (
    <div className="space-y-8">
      <PageHeader
        title={model.name}
        description={model.description || `Task Type: ${model.task_type}`}
        backHref="/models"
        backLabel="Back to Registry"
      >
        {model.production_version !== null && (
          <div className="flex items-center gap-2 bg-success/10 border border-success/20 text-success px-4 py-2 rounded-xl text-sm font-semibold">
            <Rocket size={16} />
            Production: v{model.production_version}
          </div>
        )}
      </PageHeader>

      {/* Tabs */}
      <div className="flex items-center gap-4 border-b border-border">
        <button
          onClick={() => setActiveTab("versions")}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === "versions"
              ? "border-primary text-primary"
              : "border-transparent text-text-muted hover:text-text-primary"
          }`}
        >
          <Layers size={16} />
          Version History ({model.versions.length})
        </button>

        <button
          onClick={() => setActiveTab("predict")}
          className={`flex items-center gap-2 pb-3 px-1 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === "predict"
              ? "border-primary text-primary"
              : "border-transparent text-text-muted hover:text-text-primary"
          }`}
        >
          <Sparkles size={16} />
          Production Inference Playground
        </button>
      </div>

      {actionMessage && (
        <div
          className={`p-4 rounded-xl flex items-center gap-3 text-sm ${
            actionMessage.type === "success"
              ? "bg-success/10 border border-success/20 text-success"
              : "bg-error/10 border border-error/20 text-error"
          }`}
        >
          {actionMessage.type === "success" ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
          <span>{actionMessage.text}</span>
        </div>
      )}

      {/* TAB 1: VERSION HISTORY */}
      {activeTab === "versions" && (
        <Card className="overflow-hidden">
          <CardHeader className="bg-surface-elevated/50 border-b border-border">
            <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
              <Layers size={18} className="text-primary" />
              Model Versions & Lifecycle Stage Management
            </h2>
          </CardHeader>

          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-surface-elevated/70 text-text-muted uppercase text-[11px] tracking-wider font-semibold border-b border-border">
                <tr>
                  <th className="px-6 py-4">Version</th>
                  <th className="px-6 py-4">Stage</th>
                  <th className="px-6 py-4">Linked Experiment</th>
                  <th className="px-6 py-4">Metrics Summary</th>
                  <th className="px-6 py-4">Created Date</th>
                  <th className="px-6 py-4 text-right">Stage Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {model.versions.map((ver) => (
                  <tr key={ver.id} className="hover:bg-surface-elevated/30 transition-colors">
                    <td className="px-6 py-4 font-mono font-bold text-text-primary text-base">
                      v{ver.version}
                    </td>

                    <td className="px-6 py-4">{getStageBadge(ver.stage)}</td>

                    <td className="px-6 py-4">
                      <Link
                        href={`/experiments/${ver.experiment_id}`}
                        className="text-xs font-mono text-primary hover:text-blue-400 transition-colors underline"
                      >
                        {ver.experiment_id.slice(0, 8)}...
                      </Link>
                    </td>

                    <td className="px-6 py-4">
                      {ver.metrics_summary ? (
                        <div className="flex flex-wrap gap-2 text-xs font-mono">
                          {Object.entries(ver.metrics_summary).map(([k, v]) => (
                            <span key={k} className="px-2 py-1 rounded bg-surface border border-border">
                              <span className="text-text-muted">{k}:</span>{" "}
                              <span className="text-text-primary font-bold">
                                {typeof v === "number" ? v.toFixed(4) : String(v)}
                              </span>
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-xs text-text-muted italic">No metrics</span>
                      )}
                    </td>

                    <td className="px-6 py-4 text-xs text-text-muted">
                      <div className="flex items-center gap-1">
                        <Clock size={12} />
                        {new Date(ver.created_at).toLocaleDateString()}
                      </div>
                    </td>

                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        {/* Stage Controls adhering strictly to transition rules */}

                        {ver.stage === "Draft" && (
                          <>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={actionLoading === ver.version}
                              onClick={() => handleStageTransition(ver.version, "Staging")}
                            >
                              Move to Staging
                            </Button>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={actionLoading === ver.version}
                              onClick={() => handleStageTransition(ver.version, "Archived")}
                            >
                              Archive
                            </Button>
                          </>
                        )}

                        {ver.stage === "Staging" && (
                          <>
                            <Button
                              size="sm"
                              variant="primary"
                              className="bg-success hover:bg-success/90 text-white"
                              disabled={actionLoading === ver.version}
                              onClick={() => handleStageTransition(ver.version, "Production")}
                            >
                              <Rocket size={14} className="mr-1" />
                              Promote to Production
                            </Button>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={actionLoading === ver.version}
                              onClick={() => handleStageTransition(ver.version, "Archived")}
                            >
                              Archive
                            </Button>
                          </>
                        )}

                        {ver.stage === "Production" && (
                          <>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={actionLoading === ver.version}
                              onClick={() => handleStageTransition(ver.version, "Staging")}
                            >
                              Demote to Staging
                            </Button>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={actionLoading === ver.version}
                              onClick={() => handleStageTransition(ver.version, "Archived")}
                            >
                              Archive
                            </Button>
                          </>
                        )}

                        {ver.stage === "Archived" && (
                          <Button
                            size="sm"
                            variant="secondary"
                            disabled={actionLoading === ver.version}
                            onClick={() => handleStageTransition(ver.version, "Staging")}
                          >
                            Re-activate to Staging
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* TAB 2: PRODUCTION INFERENCE PLAYGROUND */}
      {activeTab === "predict" && (
        <div className="space-y-6">
          {model.production_version === null ? (
            <Card className="p-8 bg-warning/10 border-warning/20 text-center space-y-4">
              <div className="w-12 h-12 rounded-full bg-warning/20 text-warning flex items-center justify-center mx-auto">
                <AlertCircle size={28} />
              </div>
              <h3 className="text-lg font-bold text-text-primary">No Active Production Version</h3>
              <p className="text-sm text-text-muted max-w-md mx-auto">
                Model &apos;{model.name}&apos; currently has no version in the <span className="font-semibold text-warning">Production</span> stage. Transition a version from <span className="font-semibold text-text-primary">Staging</span> to <span className="font-semibold text-success">Production</span> to enable production inference endpoints.
              </p>
              <Button variant="secondary" onClick={() => setActiveTab("versions")}>
                Go to Version History
              </Button>
            </Card>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Input Form */}
              <Card className="p-6 space-y-4">
                <div className="flex items-center justify-between border-b border-border pb-4">
                  <h3 className="font-bold text-text-primary text-base flex items-center gap-2">
                    <Sparkles size={18} className="text-primary" />
                    Live Production Prediction Input
                  </h3>
                  <span className="text-xs font-mono bg-success/15 text-success px-2.5 py-1 rounded-full font-semibold border border-success/20">
                    Serving v{model.production_version}
                  </span>
                </div>

                <form onSubmit={handleRunPredict} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-text-muted uppercase tracking-wider mb-2">
                      Feature Payload (JSON)
                    </label>
                    <textarea
                      rows={8}
                      value={predictFeaturesJson}
                      onChange={(e) => setPredictFeaturesJson(e.target.value)}
                      className="w-full font-mono text-sm p-3 bg-surface-elevated border border-border rounded-xl text-text-primary focus:outline-none focus:border-primary resize-none"
                    />
                  </div>

                  <div className="text-xs text-text-muted">
                    Endpoint URL: <code className="bg-surface p-1 rounded border border-border text-primary">POST /api/models/{model.name}/predict</code>
                  </div>

                  <Button type="submit" variant="primary" className="w-full" disabled={predictLoading}>
                    {predictLoading ? "Generating Prediction..." : "Run Production Prediction"}
                  </Button>
                </form>
              </Card>

              {/* Output Result */}
              <Card className="p-6 space-y-4">
                <h3 className="font-bold text-text-primary text-base border-b border-border pb-4 flex items-center gap-2">
                  <CheckCircle2 size={18} className="text-success" />
                  Inference Output Response
                </h3>

                {predictError && (
                  <div className="p-4 rounded-xl bg-error/10 border border-error/20 text-error text-sm flex items-start gap-2">
                    <AlertCircle size={18} className="shrink-0 mt-0.5" />
                    <span>{predictError}</span>
                  </div>
                )}

                {predictResult ? (
                  <div className="space-y-4">
                    <div className="p-4 rounded-xl bg-surface-elevated/70 border border-border space-y-2">
                      <div className="flex justify-between text-xs text-text-muted">
                        <span>Model: <span className="text-text-primary font-bold">{predictResult.model_name}</span></span>
                        <span>Version: <span className="text-success font-bold font-mono">v{predictResult.version}</span></span>
                      </div>
                      <div className="text-xs text-text-muted">
                        Task Type: <span className="capitalize text-text-primary font-semibold">{predictResult.task_type}</span>
                      </div>
                    </div>

                    <div className="p-6 rounded-xl bg-primary/10 border border-primary/20 text-center space-y-1">
                      <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">
                        Predicted Value
                      </span>
                      <p className="text-3xl font-extrabold text-primary font-mono">
                        {typeof predictResult.prediction === "number"
                          ? predictResult.prediction.toFixed(4)
                          : String(predictResult.prediction)}
                      </p>
                    </div>

                    {predictResult.probabilities && (
                      <div className="p-4 rounded-xl bg-surface-elevated/50 border border-border space-y-2">
                        <span className="text-xs font-semibold text-text-muted uppercase tracking-wider block">
                          Class Probabilities
                        </span>
                        <div className="divide-y divide-border/50 text-xs font-mono">
                          {Object.entries(predictResult.probabilities).map(([cls, prob]) => (
                            <div key={cls} className="py-1.5 flex justify-between">
                              <span className="text-text-secondary">Class {cls}:</span>
                              <span className="text-text-primary font-bold">
                                {((prob as number) * 100).toFixed(2)}%
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="p-12 text-center text-text-muted text-sm italic">
                    Submit features payload to test live prediction against the Production model version.
                  </div>
                )}
              </Card>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
