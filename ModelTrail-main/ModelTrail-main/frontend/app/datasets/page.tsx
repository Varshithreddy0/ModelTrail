"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { UploadCloud, FileSpreadsheet, HardDrive, Hash, ChevronRight, Database } from "lucide-react";
import { API_BASE_URL } from "@/lib/config";

interface Dataset {
  id: string;
  original_filename: string;
  file_format: string;
  file_size: number;
  row_count: number | null;
  column_count: number | null;
  status: string;
  created_at: string;
}

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  useEffect(() => {
    fetchDatasets();
  }, []);

  const fetchDatasets = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/datasets`);
      if (res.ok) {
        const data = await res.json();
        setDatasets(data);
      }
    } catch (err) {
      console.error("Failed to fetch datasets", err);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    
    const file = e.target.files[0];
    
    // Validate size on frontend (50MB)
    if (file.size > 50 * 1024 * 1024) {
      setUploadError("File exceeds maximum upload size of 50 MB.");
      return;
    }
    
    setUploadError(null);
    setIsUploading(true);
    
    const formData = new FormData();
    formData.append("file", file);
    
    try {
      const res = await fetch(`${API_BASE_URL}/api/datasets/`, {
        method: "POST",
        body: formData,
      });
      
      if (!res.ok) {
        const errData = await res.json();
        setUploadError(errData.detail || "Upload failed");
      } else {
        await fetchDatasets();
      }
    } catch (err) {
      setUploadError("Network error during upload.");
    } finally {
      setIsUploading(false);
      e.target.value = ""; // reset input
    }
  };

  return (
    <div className="space-y-8">
      <PageHeader 
        title="Datasets" 
        description="Upload, profile, and prepare datasets for model training."
      />
      
      {/* Upload Section */}
      <Card className="p-8 border-dashed border-2 border-border/60 hover:border-primary/50 transition-colors bg-surface/50 text-center relative overflow-hidden group">
        <div className="absolute inset-0 bg-primary/5 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none" />
        
        <div className="max-w-md mx-auto flex flex-col items-center">
          <div className="w-16 h-16 bg-primary/10 rounded-full flex items-center justify-center mb-4 text-primary">
            <UploadCloud size={32} />
          </div>
          
          <h2 className="text-xl font-bold text-text-primary mb-2">Upload New Dataset</h2>
          <p className="text-text-muted mb-6 text-sm">
            Drag and drop or click to upload. Supported formats: CSV, Parquet. Maximum file size: 50 MB.
          </p>
          
          <label className={`cursor-pointer ${isUploading ? 'opacity-50 pointer-events-none' : ''}`}>
            <div className="bg-primary hover:bg-blue-600 text-white font-medium py-2.5 px-6 rounded-lg transition-colors shadow-lg shadow-primary/20 flex items-center gap-2">
              {isUploading ? "Uploading..." : "Select File"}
            </div>
            <input type="file" className="hidden" accept=".csv,.parquet" onChange={handleFileUpload} disabled={isUploading} />
          </label>
          
          {uploadError && (
            <div className="mt-4 p-3 bg-error/10 border border-error/20 rounded-lg text-error text-sm w-full">
              {uploadError}
            </div>
          )}
        </div>
      </Card>
      
      {/* Dataset List */}
      <div>
        <h2 className="text-xl font-bold text-text-primary mb-4">Uploaded Datasets</h2>
        {datasets.length === 0 ? (
          <Card className="p-12 text-center flex flex-col items-center justify-center">
            <div className="w-16 h-16 bg-surface-elevated rounded-full flex items-center justify-center mb-4 text-text-muted">
              <Database size={32} />
            </div>
            <h3 className="text-lg font-medium text-text-primary mb-1">No datasets found</h3>
            <p className="text-text-muted text-sm max-w-sm mx-auto">Upload a CSV or Parquet file above to get started with data profiling and model training.</p>
          </Card>
        ) : (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-surface-elevated text-text-muted uppercase text-xs">
                  <tr>
                    <th className="px-6 py-4 font-semibold whitespace-nowrap">Filename</th>
                    <th className="px-6 py-4 font-semibold whitespace-nowrap">Format</th>
                    <th className="px-6 py-4 font-semibold whitespace-nowrap">Size</th>
                    <th className="px-6 py-4 font-semibold whitespace-nowrap">Dimensions</th>
                    <th className="px-6 py-4 font-semibold whitespace-nowrap">Status</th>
                    <th className="px-6 py-4 font-semibold text-right whitespace-nowrap">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {datasets.map((ds) => (
                    <tr key={ds.id} className="hover:bg-surface-elevated/50 transition-colors group">
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <FileSpreadsheet size={16} className="text-text-muted group-hover:text-primary transition-colors" />
                          <span className="font-medium text-text-primary">{ds.original_filename}</span>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className="uppercase text-xs font-semibold tracking-wider text-text-secondary bg-surface-elevated px-2.5 py-1 rounded-md border border-border">
                          {ds.file_format}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-1.5 text-text-secondary">
                          <HardDrive size={14} />
                          {(ds.file_size / (1024 * 1024)).toFixed(2)} MB
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-1.5 text-text-secondary">
                          <Hash size={14} />
                          {ds.row_count ? `${ds.row_count} rows` : "N/A"}
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <StatusBadge status={ds.status} />
                      </td>
                      <td className="px-6 py-4 text-right">
                        <Link href={`/datasets/${ds.id}`}>
                          <Button variant="ghost" size="sm" className="group-hover:bg-primary/10 group-hover:text-primary">
                            Analyze <ChevronRight size={16} className="ml-1" />
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
