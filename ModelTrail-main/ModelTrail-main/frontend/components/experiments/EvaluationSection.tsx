import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
} from "recharts";
import { AlertCircle, LineChart, Target, Zap } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";

export default function EvaluationSection({
  evaluation,
  loading,
  error,
}: {
  evaluation: any;
  loading: boolean;
  error: string | null;
}) {
  if (loading) {
    return (
      <Card className="overflow-hidden">
        <CardHeader className="bg-surface-elevated/50 border-b border-border">
          <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
            <LineChart size={18} className="text-primary" />
            Model Evaluation
          </h2>
        </CardHeader>
        <CardContent className="p-6">
          <div className="h-64 bg-surface-elevated rounded-xl animate-pulse" />
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="overflow-hidden">
        <CardHeader className="bg-surface-elevated/50 border-b border-border">
          <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
            <LineChart size={18} className="text-primary" />
            Model Evaluation
          </h2>
        </CardHeader>
        <CardContent className="p-6">
          <div className="flex items-center gap-3 text-error text-sm">
            <AlertCircle size={18} />
            <span>{error}</span>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!evaluation) {
    return null;
  }

  const { task_type, feature_importances, regression_metrics, classification_metrics } = evaluation;

  return (
    <div className="space-y-8">
      {/* Metrics & Plots */}
      {task_type === "regression" && regression_metrics && (
        <Card className="overflow-hidden">
          <CardHeader className="bg-surface-elevated/50 border-b border-border">
            <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
              <Target size={18} className="text-primary" />
              Regression Performance
            </h2>
          </CardHeader>
          <CardContent className="p-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              <MetricCard title="R² Score" value={regression_metrics.r2.toFixed(4)} />
              <MetricCard title="RMSE" value={regression_metrics.rmse.toFixed(4)} />
              <MetricCard title="MSE" value={regression_metrics.mse.toFixed(4)} />
              <MetricCard title="MAE" value={regression_metrics.mae.toFixed(4)} />
            </div>

            <div className="h-[400px] w-full">
              <h3 className="text-sm font-semibold text-text-primary mb-4 text-center">
                Actual vs Predicted (Sampled)
              </h3>
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis
                    type="number"
                    dataKey="actual"
                    name="Actual"
                    stroke="#a1a1aa"
                    tick={{ fill: "#a1a1aa" }}
                  />
                  <YAxis
                    type="number"
                    dataKey="predicted"
                    name="Predicted"
                    stroke="#a1a1aa"
                    tick={{ fill: "#a1a1aa" }}
                  />
                  <Tooltip
                    cursor={{ strokeDasharray: '3 3' }}
                    contentStyle={{ backgroundColor: '#18181b', border: '1px solid #3f3f46' }}
                  />
                  <Scatter
                    name="Predictions"
                    data={regression_metrics.plot_actual.map((act: number, i: number) => ({
                      actual: act,
                      predicted: regression_metrics.plot_predicted[i]
                    }))}
                    fill="#3b82f6"
                    opacity={0.6}
                  />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}

      {task_type === "classification" && classification_metrics && (
        <Card className="overflow-hidden">
          <CardHeader className="bg-surface-elevated/50 border-b border-border">
            <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
              <Target size={18} className="text-primary" />
              Classification Performance
            </h2>
          </CardHeader>
          <CardContent className="p-6">
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
              <MetricCard title="Accuracy" value={(classification_metrics.accuracy * 100).toFixed(2) + "%"} />
              <MetricCard title="F1 Score (Macro)" value={classification_metrics.f1.toFixed(4)} />
              <MetricCard title="Precision (Macro)" value={classification_metrics.precision.toFixed(4)} />
              <MetricCard title="Recall (Macro)" value={classification_metrics.recall.toFixed(4)} />
              <MetricCard
                title="ROC-AUC"
                value={classification_metrics.roc_auc !== null ? classification_metrics.roc_auc.toFixed(4) : "N/A"}
              />
            </div>

            <div className="mt-8">
              <h3 className="text-sm font-semibold text-text-primary mb-4">Confusion Matrix</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-center border-collapse">
                  <thead>
                    <tr>
                      <th className="p-2 border border-border bg-surface-elevated">True \ Pred</th>
                      {classification_metrics.classes.map((cls: string) => (
                        <th key={cls} className="p-2 border border-border bg-surface-elevated">{cls}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {classification_metrics.confusion_matrix.map((row: number[], i: number) => (
                      <tr key={i}>
                        <th className="p-2 border border-border bg-surface-elevated">{classification_metrics.classes[i]}</th>
                        {row.map((val: number, j: number) => (
                          <td key={j} className={`p-2 border border-border ${val > 0 ? 'bg-primary/20 text-primary font-bold' : 'text-text-muted'}`}>
                            {val}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Feature Importances */}
      {feature_importances && feature_importances.length > 0 && (
        <Card className="overflow-hidden">
          <CardHeader className="bg-surface-elevated/50 border-b border-border">
            <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
              <Zap size={18} className="text-accent" />
              Top Features Importance
            </h2>
          </CardHeader>
          <CardContent className="p-6">
            <div className="h-[400px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={feature_importances}
                  layout="vertical"
                  margin={{ top: 5, right: 30, left: 100, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" horizontal={true} vertical={false} />
                  <XAxis type="number" stroke="#a1a1aa" tick={{ fill: "#a1a1aa" }} />
                  <YAxis
                    dataKey="feature"
                    type="category"
                    stroke="#a1a1aa"
                    tick={{ fill: "#a1a1aa", fontSize: 12 }}
                    width={100}
                  />
                  <Tooltip
                    cursor={{ fill: "rgba(255,255,255,0.05)" }}
                    contentStyle={{ backgroundColor: '#18181b', border: '1px solid #3f3f46' }}
                    formatter={(value: number) => value.toFixed(4)}
                  />
                  <Bar dataKey="importance" fill="#10b981" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function MetricCard({ title, value }: { title: string; value: string | number }) {
  return (
    <div className="p-4 rounded-xl border border-border bg-surface-elevated/30 flex flex-col justify-center items-center text-center">
      <span className="text-xs text-text-muted uppercase tracking-wider mb-1 font-medium">{title}</span>
      <span className="text-lg font-bold text-text-primary font-mono">{value}</span>
    </div>
  );
}
