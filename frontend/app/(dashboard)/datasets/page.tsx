"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { motion, AnimatePresence } from "framer-motion";
import { useDatasets } from "@/hooks/use-datasets";
import { Dataset, DatasetInspect } from "@/types";
import {
  Upload,
  FileSpreadsheet,
  Trash2,
  Eye,
  Database,
  Rows3,
  Columns3,
  AlertTriangle,
  X,
  CheckCircle2,
  BarChart3,
} from "lucide-react";
import { formatBytes, formatDate } from "@/lib/utils";
import { toast } from "sonner";

function DatasetCard({ dataset, onDelete, onInspect }: {
  dataset: Dataset;
  onDelete: (id: number) => void;
  onInspect: (dataset: Dataset) => void;
}) {
  const totalMissing = Object.values(dataset.missing_values || {}).reduce((a: number, b: number) => a + b, 0);

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.95 }}
      transition={{ duration: 0.2 }}
    >
      <Card className="border-border/50 bg-card/50 backdrop-blur-sm transition-all hover:border-primary/50 hover:shadow-md">
        <CardHeader className="pb-3">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/10">
                <FileSpreadsheet className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle className="text-base">{dataset.name}</CardTitle>
                <CardDescription className="text-xs">{formatDate(dataset.created_at)}</CardDescription>
              </div>
            </div>
            <Badge variant="outline" className="text-xs">{dataset.columns} cols</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div className="flex items-center gap-2">
              <Rows3 className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Rows:</span>
              <span className="font-medium">{dataset.rows.toLocaleString()}</span>
            </div>
            <div className="flex items-center gap-2">
              <Database className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Size:</span>
              <span className="font-medium">{dataset.file_size_mb?.toFixed(2)} MB</span>
            </div>
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Missing:</span>
              <span className="font-medium">{totalMissing}</span>
            </div>
            <div className="flex items-center gap-2">
              <Columns3 className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Dupes:</span>
              <span className="font-medium">{dataset.duplicate_rows}</span>
            </div>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" className="flex-1" onClick={() => onInspect(dataset)}>
              <Eye className="h-4 w-4 mr-1.5" /> Inspect
            </Button>
            <Button variant="outline" size="sm" className="flex-1 text-destructive hover:bg-destructive/10" onClick={() => onDelete(dataset.id)}>
              <Trash2 className="h-4 w-4 mr-1.5" /> Delete
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

function InspectDialog({ dataset, inspectData, onClose }: {
  dataset: Dataset | null;
  inspectData: DatasetInspect | null;
  onClose: () => void;
}) {
  if (!dataset || !inspectData) return null;

  return (
    <Dialog open={!!dataset} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-primary" />
            Dataset Inspection: {dataset.name}
          </DialogTitle>
        </DialogHeader>
        <Tabs defaultValue="overview" className="w-full">
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="columns">Columns</TabsTrigger>
            <TabsTrigger value="stats">Statistics</TabsTrigger>
            <TabsTrigger value="preview">Preview</TabsTrigger>
          </TabsList>
          <TabsContent value="overview" className="space-y-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[
                { label: "Rows", value: inspectData.rows },
                { label: "Columns", value: inspectData.columns },
                { label: "Memory", value: `${inspectData.memory_usage_mb.toFixed(2)} MB` },
                { label: "Duplicates", value: inspectData.duplicate_rows },
              ].map((item) => (
                <Card key={item.label}>
                  <CardContent className="pt-6">
                    <p className="text-sm text-muted-foreground">{item.label}</p>
                    <p className="text-2xl font-bold">{item.value}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
            {inspectData.suggested_problem_type && (
              <Card className="bg-primary/5 border-primary/20">
                <CardContent className="pt-6 flex items-center gap-3">
                  <CheckCircle2 className="h-5 w-5 text-primary" />
                  <div>
                    <p className="font-medium">Detected Problem Type</p>
                    <p className="text-sm text-muted-foreground capitalize">
                      {inspectData.suggested_problem_type.replace(/_/g, " ")}
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>
          <TabsContent value="columns">
            <div className="rounded-md border">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b bg-muted/50">
                    <th className="px-4 py-2 text-left font-medium">Column</th>
                    <th className="px-4 py-2 text-left font-medium">Type</th>
                    <th className="px-4 py-2 text-left font-medium">Missing</th>
                    <th className="px-4 py-2 text-left font-medium">Missing %</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(inspectData.column_types).map(([col, type]) => (
                    <tr key={col} className="border-b last:border-0">
                      <td className="px-4 py-2 font-medium">{col}</td>
                      <td className="px-4 py-2"><Badge variant="secondary" className="text-xs">{type}</Badge></td>
                      <td className="px-4 py-2">{inspectData.missing_values[col] || 0}</td>
                      <td className="px-4 py-2">{inspectData.missing_percentage[col]?.toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </TabsContent>
          <TabsContent value="stats">
            <div className="space-y-4">
              {Object.entries(inspectData.numeric_summary).map(([col, stats]) => (
                <Card key={col}>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">{col}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-4 gap-2 text-sm">
                      {Object.entries(stats).map(([key, value]) => (
                        <div key={key}>
                          <p className="text-xs text-muted-foreground capitalize">{key}</p>
                          <p className="font-medium">{typeof value === "number" ? value.toFixed(4) : value}</p>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>
          <TabsContent value="preview">
            <div className="rounded-md border overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b bg-muted/50">
                    {dataset.preview && dataset.preview.length > 0 &&
                      Object.keys(dataset.preview[0]).map((col) => (
                        <th key={col} className="px-3 py-2 text-left font-medium whitespace-nowrap">{col}</th>
                      ))}
                  </tr>
                </thead>
                <tbody>
                  {dataset.preview?.map((row, i) => (
                    <tr key={i} className="border-b last:border-0">
                      {Object.values(row).map((val, j) => (
                        <td key={j} className="px-3 py-2 whitespace-nowrap">{String(val)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
}

export default function DatasetsPage() {
  const { datasets, isLoading, uploadDataset, deleteDataset, inspectDataset } = useDatasets();
  const [inspectingDataset, setInspectingDataset] = useState<Dataset | null>(null);
  const [inspectData, setInspectData] = useState<DatasetInspect | null>(null);
  const [isInspecting, setIsInspecting] = useState(false);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;
    if (file.size > 500 * 1024 * 1024) {
      toast.error("File exceeds 500MB limit");
      return;
    }
    await uploadDataset(file);
  }, [uploadDataset]);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"] },
    maxSize: 500 * 1024 * 1024,
    multiple: false,
  });

  const handleInspect = async (dataset: Dataset) => {
    setInspectingDataset(dataset);
    setIsInspecting(true);
    try {
      const data = await inspectDataset(dataset.id);
      setInspectData(data);
    } catch {
      toast.error("Failed to inspect dataset");
      setInspectingDataset(null);
    } finally {
      setIsInspecting(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (confirm("Are you sure you want to delete this dataset?")) {
      await deleteDataset(id);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Datasets</h1>
        <p className="text-muted-foreground">Upload and manage your datasets for AutoML experiments.</p>
      </div>

      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <Card className="border-dashed border-2 border-border/50 bg-card/30">
          <CardContent className="pt-6">
            <div
              {...getRootProps()}
              className={`flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-12 transition-all duration-200 cursor-pointer ${
                isDragActive ? "border-primary bg-primary/5" : isDragReject ? "border-destructive bg-destructive/5" : "border-muted-foreground/25 hover:border-muted-foreground/50"
              }`}
            >
              <input {...getInputProps()} />
              <div className={`flex h-16 w-16 items-center justify-center rounded-full mb-4 ${isDragActive ? "bg-primary/20" : "bg-muted"}`}>
                <Upload className={`h-8 w-8 ${isDragActive ? "text-primary" : "text-muted-foreground"}`} />
              </div>
              <p className="text-lg font-medium">
                {isDragActive ? "Drop the CSV here" : "Drag & drop a CSV file"}
              </p>
              <p className="text-sm text-muted-foreground mt-1">
                or click to browse files (max 500MB)
              </p>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i}>
              <CardHeader className="pb-2"><Skeleton className="h-5 w-32" /></CardHeader>
              <CardContent className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-9 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : datasets && datasets.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <AnimatePresence mode="popLayout">
            {datasets.map((dataset) => (
              <DatasetCard
                key={dataset.id}
                dataset={dataset}
                onDelete={handleDelete}
                onInspect={handleInspect}
              />
            ))}
          </AnimatePresence>
        </div>
      ) : (
        <Card className="border-border/50">
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Database className="h-12 w-12 text-muted-foreground/50 mb-4" />
            <p className="text-lg font-medium text-muted-foreground">No datasets yet</p>
            <p className="text-sm text-muted-foreground">Upload a CSV file to get started</p>
          </CardContent>
        </Card>
      )}

      <InspectDialog
        dataset={inspectingDataset}
        inspectData={inspectData}
        onClose={() => { setInspectingDataset(null); setInspectData(null); }}
      />
    </div>
  );
}
