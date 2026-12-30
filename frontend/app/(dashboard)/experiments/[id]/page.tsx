"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import { useExperiments } from "@/hooks/use-experiments";
import { useModels } from "@/hooks/use-models";
import { Experiment, TrainingProgress, LeaderboardEntry } from "@/types";
import { BarChartComponent } from "@/components/charts/bar-chart";
import {
  FlaskConical,
  ArrowLeft,
  Clock,
  CheckCircle2,
  XCircle,
  Loader2,
  Trophy,
  BarChart3,
  Settings,
  Zap,
  Timer,
  HardDrive,
} from "lucide-react";
import { formatDate } from "@/lib/utils";

export default function ExperimentDetailPage() {
  const params = useParams();
  const id = parseInt(params.id as string);
  const { getExperiment, getProgress } = useExperiments();
  const { models } = useModels(id);
  const [experiment, setExperiment] = useState<Experiment | null>(null);
  const [progress, setProgress] = useState<TrainingProgress | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await getExperiment(id);
        setExperiment(data);
      } catch {
        // handled by query error
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [id, getExperiment]);

  useEffect(() => {
    if (!experiment || experiment.status !== "training") return;
    const interval = setInterval(async () => {
      try {
        const p = await getProgress(id);
        setProgress(p);
      } catch {
        // ignore
      }
    }, 3000);
    return () => clearInterval(interval);
  }, [experiment, id, getProgress]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-4 w-96" />
        <div className="grid gap-4 md:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Card key={i}><CardContent className="pt-6"><Skeleton className="h-20" /></CardContent></Card>
          ))}
        </div>
      </div>
    );
  }

  if (!experiment) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <XCircle className="h-12 w-12 text-destructive mb-4" />
        <h2 className="text-xl font-bold">Experiment not found</h2>
        <Button asChild className="mt-4">
          <Link href="/experiments"><ArrowLeft className="h-4 w-4 mr-2" /> Back to Experiments</Link>
        </Button>
      </div>
    );
  }

  const statusConfig = {
    pending: { icon: Clock, color: "text-muted-foreground", bg: "bg-muted" },
    training: { icon: Loader2, color: "text-amber-500", bg: "bg-amber-500/10" },
    completed: { icon: CheckCircle2, color: "text-emerald-500", bg: "bg-emerald-500/10" },
    failed: { icon: XCircle, color: "text-destructive", bg: "bg-destructive/10" },
  };
  const config = statusConfig[experiment.status as keyof typeof statusConfig] || statusConfig.pending;
  const StatusIcon = config.icon;

  const leaderboard = experiment.leaderboard || [];
  const chartData = leaderboard.map((entry) => ({
    name: entry.name,
    score: entry.primary_score,
    time: entry.training_time,
  }));

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" asChild>
          <Link href="/experiments"><ArrowLeft className="h-4 w-4" /></Link>
        </Button>
        <div>
          <h1 className="text-3xl font-bold tracking-tight">{experiment.name}</h1>
          <p className="text-muted-foreground">Experiment details and results</p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="pt-6 flex items-center gap-3">
            <div className={`flex h-10 w-10 items-center justify-center rounded-full ${config.bg}`}>
              <StatusIcon className={`h-5 w-5 ${config.color} ${experiment.status === "training" ? "animate-spin" : ""}`} />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Status</p>
              <p className="font-semibold capitalize">{experiment.status}</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10">
              <BarChart3 className="h-5 w-5 text-primary" />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Problem Type</p>
              <p className="font-semibold capitalize">{experiment.problem_type?.replace(/_/g, " ") || "Auto-detect"}</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10">
              <Zap className="h-5 w-5 text-primary" />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Target</p>
              <p className="font-semibold">{experiment.target_column}</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10">
              <Trophy className="h-5 w-5 text-primary" />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Models Trained</p>
              <p className="font-semibold">{leaderboard.length}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {experiment.status === "training" && progress && (
        <Card className="border-amber-500/30 bg-amber-500/5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Loader2 className="h-4 w-4 animate-spin" />
              Training in Progress — {progress.current_step}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <Progress value={progress.progress_percentage} className="h-2" />
            <div className="flex justify-between text-xs text-muted-foreground">
              <span>{progress.current_model || "Initializing"}</span>
              <span>{progress.progress_percentage.toFixed(0)}%</span>
            </div>
            {progress.best_score && (
              <p className="text-xs text-muted-foreground">Best score so far: {progress.best_score.toFixed(4)}</p>
            )}
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="leaderboard" className="w-full">
        <TabsList className="grid w-full grid-cols-3 max-w-md">
          <TabsTrigger value="leaderboard">Leaderboard</TabsTrigger>
          <TabsTrigger value="metrics">Metrics</TabsTrigger>
          <TabsTrigger value="models">Models</TabsTrigger>
        </TabsList>

        <TabsContent value="leaderboard" className="space-y-4">
          {leaderboard.length > 0 ? (
            <>
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">Model Performance Comparison</CardTitle>
                </CardHeader>
                <CardContent>
                  <BarChartComponent
                    data={chartData}
                    bars={[{ key: "score", color: "#3b82f6", name: "Primary Score" }]}
                    xKey="name"
                    height={300}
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
                    bars={[{ key: "time", color: "#8b5cf6", name: "Training Time (s)" }]}
                    xKey="name"
                    height={300}
                  />
                </CardContent>
              </Card>
              <div className="rounded-md border">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b bg-muted/50">
                      <th className="px-4 py-3 text-left font-medium">Rank</th>
                      <th className="px-4 py-3 text-left font-medium">Model</th>
                      <th className="px-4 py-3 text-left font-medium">Algorithm</th>
                      <th className="px-4 py-3 text-left font-medium">Score</th>
                      <th className="px-4 py-3 text-left font-medium">Time (s)</th>
                      <th className="px-4 py-3 text-left font-medium">Size (MB)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {leaderboard.map((entry: LeaderboardEntry) => (
                      <tr key={entry.model_id} className="border-b last:border-0">
                        <td className="px-4 py-3">
                          {entry.rank === 1 ? (
                            <Badge variant="success" className="gap-1"><Trophy className="h-3 w-3" /> #{entry.rank}</Badge>
                          ) : (
                            <span className="text-muted-foreground">#{entry.rank}</span>
                          )}
                        </td>
                        <td className="px-4 py-3 font-medium">{entry.name}</td>
                        <td className="px-4 py-3"><Badge variant="secondary">{entry.algorithm}</Badge></td>
                        <td className="px-4 py-3 font-mono">{entry.primary_score.toFixed(4)}</td>
                        <td className="px-4 py-3">{entry.training_time.toFixed(2)}</td>
                        <td className="px-4 py-3">{entry.model_size_mb?.toFixed(2) || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <FlaskConical className="h-10 w-10 text-muted-foreground/50 mb-3" />
                <p className="text-muted-foreground">No results yet. Training may still be in progress.</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="metrics" className="space-y-4">
          {leaderboard.length > 0 && leaderboard[0].metrics ? (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              {Object.entries(leaderboard[0].metrics).map(([key, value]) => (
                <Card key={key}>
                  <CardContent className="pt-6">
                    <p className="text-xs text-muted-foreground uppercase">{key}</p>
                    <p className="text-2xl font-bold">{typeof value === "number" ? value.toFixed(4) : value}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <BarChart3 className="h-10 w-10 text-muted-foreground/50 mb-3" />
                <p className="text-muted-foreground">Metrics will appear once training is complete.</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="models" className="space-y-4">
          {models && models.length > 0 ? (
            <div className="grid gap-4 md:grid-cols-2">
              {models.map((model) => (
                <Card key={model.id} className={model.is_best ? "border-emerald-500/50 bg-emerald-500/5" : ""}>
                  <CardHeader className="pb-2">
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-base">{model.name}</CardTitle>
                      {model.is_best && <Badge variant="success">Best</Badge>}
                    </div>
                    <CardDescription>{model.algorithm}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    <div className="grid grid-cols-2 gap-2 text-sm">
                      <div className="flex items-center gap-2">
                        <Timer className="h-4 w-4 text-muted-foreground" />
                        <span className="text-muted-foreground">Training:</span>
                        <span className="font-medium">{model.training_time_seconds?.toFixed(2)}s</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <HardDrive className="h-4 w-4 text-muted-foreground" />
                        <span className="text-muted-foreground">Size:</span>
                        <span className="font-medium">{model.model_size_mb?.toFixed(2)} MB</span>
                      </div>
                    </div>
                    <div className="flex gap-2 pt-2">
                      <Button variant="outline" size="sm" className="flex-1" asChild>
                        <Link href={`/models`}>View Details</Link>
                      </Button>
                      <Button variant="outline" size="sm" className="flex-1" asChild>
                        <Link href={`/deployments`}>Deploy</Link>
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <Settings className="h-10 w-10 text-muted-foreground/50 mb-3" />
                <p className="text-muted-foreground">Models will appear here after training completes.</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
