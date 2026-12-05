import React from "react";
import { Badge } from "./Badge";

export function StatusBadge({ status, className = "" }: { status: string, className?: string }) {
  const normalizedStatus = status?.toLowerCase() || "unknown";
  
  if (normalizedStatus === "completed" || normalizedStatus === "analyzed" || normalizedStatus === "success") {
    return <Badge variant="success" className={`capitalize ${className}`}>{status}</Badge>;
  }
  if (normalizedStatus === "failed" || normalizedStatus === "error") {
    return <Badge variant="error" className={`capitalize ${className}`}>{status}</Badge>;
  }
  if (normalizedStatus === "pending" || normalizedStatus === "training" || normalizedStatus === "profiling" || normalizedStatus === "running") {
    return <Badge variant="primary" className={`capitalize ${className}`}>{status}</Badge>;
  }
  
  return <Badge variant="default" className={`capitalize ${className}`}>{status}</Badge>;
}

export function TaskBadge({ task, className = "" }: { task: string, className?: string }) {
  const normalizedTask = task?.toLowerCase() || "";
  
  if (normalizedTask === "regression") {
    return <Badge variant="primary" className={`capitalize ${className}`}>{task}</Badge>;
  }
  if (normalizedTask === "classification") {
    return <Badge variant="accent" className={`capitalize ${className}`}>{task}</Badge>;
  }
  
  return <Badge variant="default" className={`capitalize ${className}`}>{task}</Badge>;
}
