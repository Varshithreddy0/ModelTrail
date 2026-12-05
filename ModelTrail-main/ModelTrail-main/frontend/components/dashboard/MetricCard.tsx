import React from "react";
import { Card } from "@/components/ui/Card";
import { LucideIcon } from "lucide-react";

interface MetricCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon?: LucideIcon;
  trend?: {
    value: string;
    positive: boolean;
  };
  accentColor?: "primary" | "secondary" | "success" | "accent";
}

export function MetricCard({ title, value, description, icon: Icon, trend, accentColor = "primary" }: MetricCardProps) {
  const accentColors = {
    primary: "text-primary bg-primary/10",
    secondary: "text-secondary bg-secondary/10",
    success: "text-success bg-success/10",
    accent: "text-accent bg-accent/10",
  };

  const borderColors = {
    primary: "border-t-primary",
    secondary: "border-t-secondary",
    success: "border-t-success",
    accent: "border-t-accent",
  };

  return (
    <Card className={`flex flex-col justify-between p-6 border-t-2 ${borderColors[accentColor]} hover:-translate-y-0.5 transition-transform duration-200`}>
      <div className="flex justify-between items-start mb-4">
        <h3 className="text-text-secondary text-sm font-medium">{title}</h3>
        {Icon && (
          <div className={`p-2 rounded-lg ${accentColors[accentColor]}`}>
            <Icon size={16} />
          </div>
        )}
      </div>
      
      <div>
        <div className="text-3xl font-bold text-text-primary tracking-tight">{value}</div>
        
        {(description || trend) && (
          <div className="flex items-center mt-2 space-x-2">
            {trend && (
              <span className={`text-xs font-medium ${trend.positive ? 'text-success' : 'text-error'}`}>
                {trend.value}
              </span>
            )}
            {description && (
              <span className="text-text-muted text-xs">{description}</span>
            )}
          </div>
        )}
      </div>
    </Card>
  );
}
