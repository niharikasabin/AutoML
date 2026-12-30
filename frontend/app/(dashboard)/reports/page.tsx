"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useExperiments } from "@/hooks/use-experiments";
import api from "@/lib/api";
import {
  FileText,
  Download,
  Loader2,
  FileJson,
  FileCode,
  FileType,
  ArrowRight,
} from "lucide-react";
import { formatDate } from "@/lib/utils";
import { toast } from "sonner";

export default function ReportsPage() {
  const { experiments, isLoading } = useExperiments();
  const [selectedExperiment, setSelectedExperiment] = useState<string>("");
  const [selectedFormat, setSelectedFormat] = useState<string>("pdf");
  const [isGenerating, setIsGenerating] = useState(false);

  const handleGenerate = async () => {
    if (!selectedExperiment) { toast.error("Select an experiment"); return; }
    setIsGenerating(true);
    try {
      const response = await api.post("/reports/generate", {
        experiment_id: parseInt(selectedExperiment),
        format: selectedFormat,
      }, { responseType: "blob" });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `report_${selectedExperiment}.${selectedFormat}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.success("Report downloaded");
    } catch {
      toast.error("Failed to generate report");
    } finally {
      setIsGenerating(false);
    }
  };

  const completedExperiments = experiments?.filter((e) => e.status === "completed") || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Reports</h1>
        <p className="text-muted-foreground">Generate and download experiment reports.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              Generate Report
            </CardTitle>
            <CardDescription>Select an experiment and format to generate a comprehensive report.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">Experiment</label>
              <Select value={selectedExperiment} onValueChange={setSelectedExperiment}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a completed experiment" />
                </SelectTrigger>
                <SelectContent>
                  {isLoading ? (
                    <SelectItem value="loading" disabled>Loading...</SelectItem>
                  ) : completedExperiments.length === 0 ? (
                    <SelectItem value="none" disabled>No completed experiments</SelectItem>
                  ) : (
                    completedExperiments.map((e) => (
                      <SelectItem key={e.id} value={e.id.toString()}>{e.name}</SelectItem>
                    ))
                  )}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Format</label>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { value: "pdf", label: "PDF", icon: FileType },
                  { value: "html", label: "HTML", icon: FileCode },
                  { value: "json", label: "JSON", icon: FileJson },
                ].map((fmt) => (
                  <Button
                    key={fmt.value}
                    type="button"
                    variant={selectedFormat === fmt.value ? "default" : "outline"}
                    className="flex-col h-auto py-3 gap-1"
                    onClick={() => setSelectedFormat(fmt.value)}
                  >
                    <fmt.icon className="h-5 w-5" />
                    <span className="text-xs">{fmt.label}</span>
                  </Button>
                ))}
              </div>
            </div>
            <Button
              className="w-full"
              onClick={handleGenerate}
              disabled={isGenerating || !selectedExperiment}
            >
              {isGenerating ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Download className="h-4 w-4 mr-2" />}
              Generate & Download
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              Available Experiments
            </CardTitle>
            <CardDescription>Completed experiments ready for reporting.</CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-2">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-12 w-full" />
                ))}
              </div>
            ) : completedExperiments.length > 0 ? (
              <div className="space-y-2">
                {completedExperiments.map((exp) => (
                  <div
                    key={exp.id}
                    className="flex items-center justify-between rounded-lg border p-3 cursor-pointer hover:bg-accent transition-colors"
                    onClick={() => setSelectedExperiment(exp.id.toString())}
                  >
                    <div>
                      <p className="font-medium text-sm">{exp.name}</p>
                      <p className="text-xs text-muted-foreground">{formatDate(exp.completed_at || exp.created_at)}</p>
                    </div>
                    {selectedExperiment === exp.id.toString() && (
                      <Badge variant="default">Selected</Badge>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center py-8 text-center">
                <FileText className="h-10 w-10 text-muted-foreground/50 mb-3" />
                <p className="text-muted-foreground">No completed experiments yet</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
