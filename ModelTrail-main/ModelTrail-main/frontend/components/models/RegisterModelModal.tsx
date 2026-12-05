"use client";

import React, { useState } from "react";
import { X, Layers, AlertCircle, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { API_BASE_URL } from "@/lib/config";

interface RegisterModelModalProps {
  isOpen: boolean;
  onClose: () => void;
  experimentId: string;
  experimentName: string;
  taskType: string;
  onSuccess?: (modelName: string) => void;
}

export function RegisterModelModal({
  isOpen,
  onClose,
  experimentId,
  experimentName,
  taskType,
  onSuccess,
}: RegisterModelModalProps) {
  const [modelName, setModelName] = useState("");
  const [description, setDescription] = useState("");
  const [versionDescription, setVersionDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);

    const trimmedName = modelName.trim();
    if (trimmedName.length < 3 || trimmedName.length > 64) {
      setError("Model name must be between 3 and 64 characters long.");
      return;
    }

    if (!/^[a-zA-Z0-9][a-zA-Z0-9_\-]*$/.test(trimmedName)) {
      setError("Model name must start with alphanumeric and contain only letters, numbers, underscores, or hyphens.");
      return;
    }

    setLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/models/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: trimmedName,
          experiment_id: experimentId,
          description: description.trim() || undefined,
          version_description: versionDescription.trim() || undefined,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to register model.");
      }

      setSuccessMsg(`Successfully registered as version ${data.latest_version} of '${data.name}'!`);
      setTimeout(() => {
        if (onSuccess) onSuccess(data.name);
        onClose();
      }, 1200);
    } catch (err: any) {
      setError(err.message || "An unexpected error occurred.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-surface border border-border rounded-xl shadow-2xl max-w-lg w-full overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        <div className="flex items-center justify-between p-6 border-b border-border bg-surface-elevated/50">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-primary/10 text-primary">
              <Layers size={20} />
            </div>
            <div>
              <h3 className="font-bold text-text-primary text-lg">Register in Model Registry</h3>
              <p className="text-xs text-text-muted">Register experiment: {experimentName}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary transition-colors p-1 rounded-lg hover:bg-surface-elevated"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="flex items-center gap-2 p-3 rounded-lg bg-error/10 border border-error/20 text-error text-sm">
              <AlertCircle size={16} className="shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {successMsg && (
            <div className="flex items-center gap-2 p-3 rounded-lg bg-success/10 border border-success/20 text-success text-sm">
              <CheckCircle2 size={16} className="shrink-0" />
              <span>{successMsg}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Registered Model Name *
            </label>
            <input
              type="text"
              required
              placeholder="e.g. churn-predictor-v1"
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              className="w-full px-3 py-2 bg-surface-elevated border border-border rounded-lg text-text-primary placeholder:text-text-muted/50 focus:outline-none focus:border-primary text-sm"
            />
            <p className="text-[11px] text-text-muted mt-1">
              Task type: <span className="font-mono text-primary font-medium">{taskType}</span>. Use alphanumeric, dashes, or underscores.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Model Description (Optional)
            </label>
            <textarea
              rows={2}
              placeholder="High-level description of this registered model line..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3 py-2 bg-surface-elevated border border-border rounded-lg text-text-primary placeholder:text-text-muted/50 focus:outline-none focus:border-primary text-sm resize-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-text-muted uppercase tracking-wider mb-1">
              Version Description (Optional)
            </label>
            <input
              type="text"
              placeholder="Notes for this specific model version..."
              value={versionDescription}
              onChange={(e) => setVersionDescription(e.target.value)}
              className="w-full px-3 py-2 bg-surface-elevated border border-border rounded-lg text-text-primary placeholder:text-text-muted/50 focus:outline-none focus:border-primary text-sm"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-border">
            <Button type="button" variant="secondary" onClick={onClose} disabled={loading}>
              Cancel
            </Button>
            <Button type="submit" disabled={loading}>
              {loading ? "Registering..." : "Register Model"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
