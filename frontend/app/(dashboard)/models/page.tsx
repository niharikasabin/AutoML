"use client";

import { useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useModels } from "@/hooks/use-models";
import { useExperiments } from "@/hooks/use-experiments";
import { Model } from "@/types";
import { BarChartComponent } from "@/components/charts/bar-chart";
import {
  Brain,
  Trophy,
  Download,
  Trash2,
  Rocket,
  Timer,
  HardDrive,
  Zap,
  BarChart3,
  ArrowRight,
} from "lucide-react";
import { formatDate } from "@/lib/utils";
import { toast } from "sonner";

function ModelCard({ model, onDelete, onDownload }: {
  model: Model;
  onDelete: (id: number) => void;
  onDownload: (id: number) => void;
}) {
  return (
    <Card className={`border-border/50 bg-card/50 backdrop-blur-sm transition-all hover:border-primary/50 hover:shadow-md ${model.is_best ? "border-emerald-500/50 bg-emerald-500/5" : ""}`}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2">
            <div className={`flex h-9 w-9 items-center justify-center rounded-lg ${model.is_best ? "bg-emerald-500/10" : "bg-primary/10"}`}>
              <Brain className={`h-5 w-5 ${model.is_best ? "text-emerald-500" : "text-primary"}`} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <CardTitle className="text-base">{model.name}</CardTitle>
                {model.is_best && <Badge variant="success" className="text-xs">Best</Badge>}
              </div>
              <CardDescription className="text-xs">{model.algorithm} • {model.library}</CardDescription>
            </div>
          </div>
          <Badge variant={model.status === "completed" ? "success" : "default"}>{model.status}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="flex items-center gap-2">
            <Timer className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">Training:</span>
            <span className="font-medium">{model.training_time_seconds?.toFixed(2)}s</span>
          </div>
          <div className="flex items-center gap-2">
            <Zap className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">Inference:</span>
            <span className="font-medium">{model.inference_time_ms?.toFixed(2)}ms</span>
          </div>
          <div className="flex items-center gap-2">
            <HardDrive className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">Size:</span>
            <span className="font-medium">{model.model_size_mb?.toFixed(2)} MB</span>
          </div>
          <div className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">Created:</span>
            <span className="font-medium">{formatDate(model.created_at)}</span>
          </div>
        </div>
        {model.metrics && (
          <div className="rounded-md bg-muted/50 p-3">
            <p className="text-xs text-muted-foreground mb-2">Metrics</p>
            <div className="grid grid-cols-3 gap-2">
              {Object.entries(model.metrics).slice(0, 3).map(([key, value]) => (
                <div key={key}>
                  <p className="text-xs text-muted-foreground uppercase">{key}</p>
                  <p className="font-mono text-sm font-medium">{typeof value === "number" ? value.toFixed(4) : value}</p>
                </div>
              ))}
            </div>
          </div>
        )}
        <div className="flex gap-2">
          <Button variant="outline" size="sm" className="flex-1" onClick={() => onDownload(model.id)}>
            <Download className="h-4 w-4 mr-1.5" /> Download
          </Button>
          <Button variant="outline" size="sm" className="flex-1" asChild>
            <Link href="/deployments">
              <Rocket className="h-4 w-4 mr-1.5" /> Deploy
            </Link>
          </Button>
          <Button variant="outline" size="sm" className="text-destructive hover:bg-destructive/10" onClick={() => onDelete(model.id)}>
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

export default function ModelsPage() {
  const { models, isLoading, deleteModel, downloadModel } = useModels();
  const { experiments } = useExperiments();
  const [selectedExperiment, setSelectedExperiment] = useState<string>("all");

  const filteredModels = selectedExperiment === "all"
    ? models
    : models?.filter((m) => m.experiment_id.toString() === selectedExperiment);

  const bestModel = filteredModels?.find((m) => m.is_best);
  const chartData = filteredModels?.map((m) => ({
    name: m.name,
    score: m.metrics ? Object.values(m.metrics)[0] as number : 0,
    time: m.training_time_seconds || 0,
  })) || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Models</h1>
          <p className="text-muted-foreground">View, compare, and manage trained models.</p>
        </div>
      </div>

      <Tabs defaultValue="grid" className="w-full">
        <div className="flex items-center justify-between">
          <TabsList>
            <TabsTrigger value="grid">Grid</TabsTrigger>
            <TabsTrigger value="comparison">Comparison</TabsTrigger>
          </TabsList>
        </div>

        <TabsContent value="grid" className="space-y-4">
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
          ) : filteredModels && filteredModels.length > 0 ? (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filteredModels.map((model) => (
                <ModelCard
                  key={model.id}
                  model={model}
                  onDelete={(id) => confirm("Delete this model?") && deleteModel(id)}
                  onDownload={(id) => { downloadModel(id); toast.success("Download started"); }}
                />
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <Brain className="h-12 w-12 text-muted-foreground/50 mb-4" />
                <p className="text-lg font-medium text-muted-foreground">No models yet</p>
                <p className="text-sm text-muted-foreground">Train models by creating an experiment</p>
                <Button asChild className="mt-4">
                  <Link href="/experiments"><ArrowRight className="h-4 w-4 mr-2" /> Go to Experiments</Link>
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="comparison" className="space-y-4">
          {chartData.length > 0 ? (
            <>
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">Primary Metric Comparison</CardTitle>
                </CardHeader>
                <CardContent>
                  <BarChartComponent
                    data={chartData}
                    bars={[{ key: "score", color: "#3b82f6", name: "Score" }]}
                    xKey="name"
                    height={350}
                  />
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">Training Time Comparison</CardTitle>
                </CardHeader>
                <CardContent>
                  <BarChartComponent
                    data={chartData}
                    bars={[{ key: "time", color: "#8b5cf6", name: "Time (s)" }]}
                    xKey="name"
                    height={350}
                  />
                </CardContent>
              </Card>
            </>
          ) : (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <BarChart3 className="h-10 w-10 text-muted-foreground/50 mb-3" />
                <p className="text-muted-foreground">No models to compare yet.</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
