"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Layers, Rocket, ShieldCheck, Box, ChevronRight, Activity, Clock } from "lucide-react";
import { API_BASE_URL } from "@/lib/config";

interface ModelVersion {
  id: string;
  version: number;
  stage: string;
  created_at: string;
}

interface RegisteredModel {
  id: string;
  name: string;
  description: string | null;
  task_type: string;
  created_at: string;
  updated_at: string;
  versions: ModelVersion[];
  latest_version: number | null;
  production_version: number | null;
}

export default function ModelRegistryPage() {
  const [models, setModels] = useState<RegisteredModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchModels();
  }, []);

  const fetchModels = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/models/`);
      if (res.ok) {
        const data = await res.json();
        setModels(data);
      } else {
        setError("Failed to load registered models.");
      }
    } catch (err) {
      console.error(err);
      setError("Network error while fetching registered models.");
    } finally {
      setLoading(false);
    }
  };

  const totalModels = models.length;
  const prodCount = models.filter((m) => m.production_version !== null).length;
  const totalVersions = models.reduce((acc, m) => acc + (m.versions?.length || 0), 0);
  const stagingCount = models.reduce(
    (acc, m) => acc + (m.versions?.filter((v) => v.stage === "Staging").length || 0),
    0
  );

  return (
    <div className="space-y-8">
      <PageHeader
        title="Model Registry"
        description="Centralized model artifact registry, version control, and production lifecycle management"
      />

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
        <Card className="p-5 flex items-center bg-surface-elevated/50">
          <div className="p-3 rounded-xl bg-primary/10 text-primary mr-4 shrink-0">
            <Layers size={22} />
          </div>
          <div>
            <p className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Registered Models
            </p>
            <p className="text-2xl font-bold text-text-primary">{totalModels}</p>
          </div>
        </Card>

        <Card className="p-5 flex items-center bg-surface-elevated/50">
          <div className="p-3 rounded-xl bg-success/10 text-success mr-4 shrink-0">
            <Rocket size={22} />
          </div>
          <div>
            <p className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Production Models
            </p>
            <p className="text-2xl font-bold text-text-primary">{prodCount}</p>
          </div>
        </Card>

        <Card className="p-5 flex items-center bg-surface-elevated/50">
          <div className="p-3 rounded-xl bg-warning/10 text-warning mr-4 shrink-0">
            <ShieldCheck size={22} />
          </div>
          <div>
            <p className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Staging Versions
            </p>
            <p className="text-2xl font-bold text-text-primary">{stagingCount}</p>
          </div>
        </Card>

        <Card className="p-5 flex items-center bg-surface-elevated/50">
          <div className="p-3 rounded-xl bg-secondary/10 text-secondary mr-4 shrink-0">
            <Box size={22} />
          </div>
          <div>
            <p className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Total Versions
            </p>
            <p className="text-2xl font-bold text-text-primary">{totalVersions}</p>
          </div>
        </Card>
      </div>

      {/* Model List */}
      <Card className="overflow-hidden border border-border">
        <div className="p-6 border-b border-border bg-surface-elevated/40 flex items-center justify-between">
          <h2 className="text-lg font-bold text-text-primary flex items-center gap-2">
            <Layers size={18} className="text-primary" />
            Registered Model Assets
          </h2>
          <span className="text-xs text-text-muted">Showing {models.length} registered models</span>
        </div>

        {loading ? (
          <div className="p-8 space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 bg-surface-elevated rounded-xl animate-pulse" />
            ))}
          </div>
        ) : error ? (
          <div className="p-8 text-center text-error text-sm">{error}</div>
        ) : models.length === 0 ? (
          <div className="p-12 text-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-surface-elevated flex items-center justify-center mx-auto text-text-muted">
              <Layers size={32} />
            </div>
            <h3 className="text-lg font-semibold text-text-primary">No Registered Models</h3>
            <p className="text-sm text-text-muted max-w-md mx-auto">
              Register completed experiments from their experiment detail page to track version history and deploy to production.
            </p>
            <Link href="/experiments">
              <Button variant="primary" className="mt-2">
                Go to Experiments
              </Button>
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-surface-elevated/70 text-text-muted uppercase text-[11px] tracking-wider font-semibold border-b border-border">
                <tr>
                  <th className="px-6 py-4">Model Name</th>
                  <th className="px-6 py-4">Task Type</th>
                  <th className="px-6 py-4">Latest Version</th>
                  <th className="px-6 py-4">Production Version</th>
                  <th className="px-6 py-4">Created Date</th>
                  <th className="px-6 py-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {models.map((model) => (
                  <tr
                    key={model.id}
                    className="hover:bg-surface-elevated/30 transition-colors group"
                  >
                    <td className="px-6 py-4">
                      <Link
                        href={`/models/${encodeURIComponent(model.name)}`}
                        className="font-bold text-text-primary group-hover:text-primary transition-colors flex items-center gap-2"
                      >
                        {model.name}
                      </Link>
                      {model.description && (
                        <p className="text-xs text-text-muted truncate max-w-xs mt-0.5">
                          {model.description}
                        </p>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-secondary/10 text-secondary border border-secondary/20 capitalize">
                        <Activity size={12} />
                        {model.task_type}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-mono font-medium text-text-primary">
                      v{model.latest_version}
                    </td>
                    <td className="px-6 py-4">
                      {model.production_version !== null ? (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-success/10 text-success border border-success/30 font-mono">
                          <span className="relative flex h-2 w-2">
                            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75"></span>
                            <span className="relative inline-flex rounded-full h-2 w-2 bg-success"></span>
                          </span>
                          v{model.production_version} (Production)
                        </span>
                      ) : (
                        <span className="text-xs text-text-muted italic">None</span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-text-secondary text-xs">
                      <div className="flex items-center gap-1.5">
                        <Clock size={14} className="text-text-muted" />
                        {new Date(model.created_at).toLocaleDateString()}
                      </div>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <Link href={`/models/${encodeURIComponent(model.name)}`}>
                        <Button variant="secondary" size="sm" className="gap-1">
                          Manage <ChevronRight size={14} />
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
