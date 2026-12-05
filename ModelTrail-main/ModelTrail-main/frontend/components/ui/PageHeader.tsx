import React from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";

interface PageHeaderProps {
  title: string;
  description?: string;
  backHref?: string;
  backLabel?: string;
  children?: React.ReactNode;
}

export function PageHeader({ title, description, backHref, backLabel = "Back", children }: PageHeaderProps) {
  return (
    <div className="flex flex-col md:flex-row md:items-start justify-between gap-4 mb-8">
      <div>
        {backHref && (
          <Link 
            href={backHref} 
            className="inline-flex items-center text-sm font-medium text-text-secondary hover:text-text-primary transition-colors mb-4"
          >
            <ArrowLeft size={16} className="mr-1.5" />
            {backLabel}
          </Link>
        )}
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-text-primary">
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 text-sm md:text-base text-text-secondary max-w-2xl">
            {description}
          </p>
        )}
      </div>
      {children && (
        <div className="flex items-center gap-3">
          {children}
        </div>
      )}
    </div>
  );
}
