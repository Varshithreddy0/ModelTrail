"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardHeader, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { TaskBadge } from "@/components/ui/StatusBadge";
import { Play, Sparkles, CheckCircle, AlertCircle, Variable, Activity } from "lucide-react";
import { API_BASE_URL } from "@/lib/config";

interface ExperimentFeatures {
  experiment_id: string;
  target_column: string;
  task_type: "regression" | "classification";
  numerical_features: string[];
  categorical_features: string[];
}

interface PredictionResponse {
  experiment_id: string;
  task_type: "regression" | "classification";
  prediction: string | number;
  probabilities: Record<string, number> | null;
}

export default function PredictionPage() {
  const params = useParams();
  const experimentId = params.id as string;

  const [featuresMeta, setFeaturesMeta] = useState<ExperimentFeatures | null>(null);
  const [loadingMeta, setLoadingMeta] = useState(true);
  const [metaError, setMetaError] = useState<string | null>(null);

  const [formValues, setFormValues] = useState<Record<string, string>>({});

  const [predicting, setPredicting] = useState(false);
  const [predictionResult, setPredictionResult] = useState<PredictionResponse | null>(null);
  const [predictError, setPredictError] = useState<string | null>(null);

  useEffect(() => {
    const fetchMetadata = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/experiments/${experimentId}/features`);
        if (res.ok) {
          const data = await res.json();
          setFeaturesMeta(data);
        } else {
          const errData = await res.json().catch(() => null);
          setMetaError(errData?.detail || `Failed to load features: ${res.statusText}`);
        }
      } catch (err) {
        setMetaError("Network error while loading feature metadata.");
      } finally {
        setLoadingMeta(false);
      }
    };
    fetchMetadata();
  }, [experimentId]);

  const handleInputChange = (feature: string, value: string) => {
    setFormValues((prev) => ({
      ...prev,
      [feature]: value,
    }));
  };

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!featuresMeta) return;

    setPredicting(true);
    setPredictError(null);
    setPredictionResult(null);

    // Filter out empty values and convert numericals
    const processedFeatures: Record<string, any> = {};
    for (const [key, val] of Object.entries(formValues)) {
      if (val.trim() === "") continue;

      if (featuresMeta.numerical_features.includes(key)) {
        processedFeatures[key] = Number(val);
      } else {
        processedFeatures[key] = val;
      }
    }

    try {
      const res = await fetch(`${API_BASE_URL}/api/experiments/${experimentId}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ features: processedFeatures }),
      });

      if (res.ok) {
        const data = await res.json();
        setPredictionResult(data);
      } else {
        const errData = await res.json().catch(() => null);
        setPredictError(errData?.detail || "Prediction failed.");
      }
    } catch (err) {
      setPredictError("Network error while running prediction.");
    } finally {
      setPredicting(false);
    }
  };

  const formatLabelName = (name: string) => {
    return name
      .split("_")
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(" ");
  };

  if (loadingMeta) {
    return (
      <div className="space-y-8 animate-pulse">
        <div className="h-16 bg-surface-elevated rounded w-1/3"></div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="h-96 bg-surface-elevated rounded-xl"></div>
          <div className="h-96 bg-surface-elevated rounded-xl"></div>
        </div>
      </div>
    );
  }

  if (metaError || !featuresMeta) {
    return (
      <div className="flex items-center justify-center h-full min-h-[60vh]">
        <Card className="p-8 max-w-md text-center">
          <h2 className="text-xl font-bold text-error mb-4">{metaError || "Experiment not found"}</h2>
          <p className="text-text-secondary mb-6">There was a problem loading the feature metadata for this experiment.</p>
          <Link href={`/experiments/${experimentId}`}>
            <Button variant="secondary">Back to Experiment</Button>
          </Link>
        </Card>
      </div>
    );
  }

  const hasFeatures = featuresMeta.numerical_features.length > 0 || featuresMeta.categorical_features.length > 0;

  return (
    <div className="space-y-8">
      <PageHeader 
        title="Run Prediction"
        description={`Input features to generate predictions from experiment ${experimentId}`}
        backHref={`/experiments/${experimentId}`}
        backLabel="Back to Experiment"
      >
        <TaskBadge task={featuresMeta.task_type} />
      </PageHeader>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        
        {/* Form Column */}
        <Card className="flex flex-col border-primary/20">
          <CardHeader className="bg-surface-elevated/50 border-b border-border flex flex-row items-center gap-2">
            <Variable size={18} className="text-primary" />
            <h2 className="text-lg font-bold text-text-primary">Input Features</h2>
          </CardHeader>
          <CardContent className="flex-grow p-6">
            {!hasFeatures ? (
              <div className="text-center text-text-muted py-8">
                <p>No features available for this experiment.</p>
              </div>
            ) : (
              <form id="prediction-form" onSubmit={handlePredict} className="space-y-8">
                
                {featuresMeta.numerical_features.length > 0 && (
                  <div className="space-y-4">
                    <h3 className="text-xs font-bold text-text-muted uppercase tracking-wider border-b border-border/50 pb-2 flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-secondary"></span>
                      Numerical Features
                    </h3>
                    <div className="grid gap-4">
                      {featuresMeta.numerical_features.map((feat) => (
                        <div key={feat}>
                          <label htmlFor={feat} className="block text-sm font-medium text-text-secondary mb-1.5">
                            {formatLabelName(feat)}
                          </label>
                          <Input
                            id={feat}
                            type="number"
                            step="any"
                            value={formValues[feat] || ""}
                            onChange={(e) => handleInputChange(feat, e.target.value)}
                            placeholder={`Enter ${formatLabelName(feat)}...`}
                            className="font-mono text-sm"
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {featuresMeta.categorical_features.length > 0 && (
                  <div className="space-y-4 pt-4">
                    <h3 className="text-xs font-bold text-text-muted uppercase tracking-wider border-b border-border/50 pb-2 flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-accent"></span>
                      Categorical Features
                    </h3>
                    <div className="grid gap-4">
                      {featuresMeta.categorical_features.map((feat) => (
                        <div key={feat}>
                          <label htmlFor={feat} className="block text-sm font-medium text-text-secondary mb-1.5">
                            {formatLabelName(feat)}
                          </label>
                          <Input
                            id={feat}
                            type="text"
                            value={formValues[feat] || ""}
                            onChange={(e) => handleInputChange(feat, e.target.value)}
                            placeholder={`Enter ${formatLabelName(feat)}...`}
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </form>
            )}
          </CardContent>
          
          {hasFeatures && (
            <div className="p-6 border-t border-border bg-surface-elevated/30">
              <Button
                type="submit"
                form="prediction-form"
                disabled={predicting}
                variant="primary"
                className="w-full h-12 text-base"
              >
                {predicting ? (
                  <>Running Prediction...</>
                ) : (
                  <>
                    <Play size={18} className="mr-2" fill="currentColor" />
                    Run Prediction
                  </>
                )}
              </Button>
            </div>
          )}
        </Card>

        {/* Result Column */}
        <div className="space-y-8">
          
          {predictError && (
            <Card className="bg-error/10 border-error/20 p-6 flex items-start gap-4 shadow-lg shadow-error/5">
              <AlertCircle className="text-error shrink-0 mt-0.5" />
              <div>
                <h3 className="text-error font-semibold mb-1">Prediction Failed</h3>
                <p className="text-sm text-error/80 break-words">{predictError}</p>
              </div>
            </Card>
          )}

          {predictionResult ? (
            <Card className="overflow-hidden shadow-xl shadow-primary/10 border-t-4 border-t-primary">
              <CardHeader className="bg-surface-elevated/50 border-b border-border flex flex-row items-center gap-2">
                <Sparkles size={18} className="text-primary" />
                <h2 className="text-lg font-bold text-text-primary">Prediction Result</h2>
              </CardHeader>
              <CardContent className="p-6">
                
                <div className="grid grid-cols-2 gap-6 mb-8 bg-surface p-4 rounded-xl border border-border">
                  <div>
                    <p className="text-xs text-text-muted uppercase tracking-wider mb-1">Task Type</p>
                    <p className="font-semibold text-text-primary capitalize flex items-center gap-2">
                      <Activity size={14} className="text-text-secondary" />
                      {predictionResult.task_type}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-text-muted uppercase tracking-wider mb-1">Target</p>
                    <p className="font-semibold text-text-primary flex items-center gap-2">
                      <CheckCircle size={14} className="text-success" />
                      {featuresMeta.target_column}
                    </p>
                  </div>
                </div>

                <div className="mb-8">
                  <p className="text-sm font-medium text-text-secondary mb-3 flex items-center gap-2">
                    {predictionResult.task_type === "regression" ? "Predicted Value" : "Predicted Class"}
                  </p>
                  <div className="text-5xl font-bold text-primary bg-primary/5 p-8 rounded-2xl border border-primary/20 text-center break-all shadow-inner font-mono tracking-tight">
                    {predictionResult.task_type === "regression" && typeof predictionResult.prediction === "number"
                      ? predictionResult.prediction.toFixed(4)
                      : String(predictionResult.prediction)}
                  </div>
                </div>

                {predictionResult.task_type === "classification" && predictionResult.probabilities && (
                  <div className="space-y-4">
                    <h3 className="text-sm font-bold text-text-muted uppercase tracking-wider border-b border-border/50 pb-2">Class Probabilities</h3>
                    <div className="space-y-4 bg-surface p-5 rounded-xl border border-border">
                      {Object.entries(predictionResult.probabilities).map(([className, prob]) => {
                        const percentage = (prob * 100).toFixed(2);
                        return (
                          <div key={className}>
                            <div className="flex justify-between text-sm mb-1.5">
                              <span className="font-semibold text-text-primary">{className}</span>
                              <span className="text-text-secondary font-mono">{percentage}%</span>
                            </div>
                            <div className="w-full bg-surface-elevated rounded-full h-2.5 overflow-hidden border border-border/50">
                              <div
                                className="bg-gradient-to-r from-primary to-secondary h-full rounded-full transition-all duration-1000 ease-out relative"
                                style={{ width: `${percentage}%` }}
                              >
                                <div className="absolute inset-0 bg-white/20 w-full animate-pulse"></div>
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
                
              </CardContent>
            </Card>
          ) : (
            <Card className="h-full min-h-[400px] flex flex-col items-center justify-center p-8 text-center border-dashed border-2 bg-surface/30">
              <div className="w-16 h-16 bg-surface-elevated rounded-full flex items-center justify-center mb-4 text-text-muted shadow-sm">
                <Sparkles size={32} className="opacity-50" />
              </div>
              <h3 className="text-lg font-medium text-text-primary mb-2">Awaiting Input</h3>
              <p className="text-text-secondary text-sm max-w-sm mx-auto">
                Fill in the features on the left and run the prediction to see the model&apos;s output here.
              </p>
            </Card>
          )}

        </div>
      </div>
    </div>
  );
}
