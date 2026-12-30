"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { motion } from "framer-motion";
import { useDatasets } from "@/hooks/use-datasets";
import { useExperiments } from "@/hooks/use-experiments";
import { useModels } from "@/hooks/use-models";
import { useDeployments } from "@/hooks/use-deployments";
import {
  Database,
  Brain,
  Rocket,
  Activity,
  FlaskConical,
  ArrowRight,
  TrendingUp,
  Clock,
} from "lucide-react";
import Link from "next/link";
import { Skeleton } from "@/components/ui/skeleton";

function StatCard({ title, value, icon: Icon, subtitle, href, delay }: {
  title: string;
  value: string | number;
  icon: React.ElementType;
  subtitle: string;
  href: string;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.4 }}
    >
      <Link href={href}>
        <Card className="group cursor-pointer border-border/50 bg-card/50 backdrop-blur-sm transition-all hover:border-primary/50 hover:shadow-md">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
            <div className="rounded-md bg-primary/10 p-2 group-hover:bg-primary/20 transition-colors">
              <Icon className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{value}</div>
            <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
              <TrendingUp className="h-3 w-3" />
              {subtitle}
            </p>
          </CardContent>
        </Card>
      </Link>
    </motion.div>
  );
}

export default function DashboardPage() {
  const { datasets, isLoading: datasetsLoading } = useDatasets();
  const { experiments, isLoading: experimentsLoading } = useExperiments();
  const { models, isLoading: modelsLoading } = useModels();
  const { deployments, isLoading: deploymentsLoading } = useDeployments();

  const isLoading = datasetsLoading || experimentsLoading || modelsLoading || deploymentsLoading;

  const runningExperiments = experiments?.filter((e) => e.status === "training").length || 0;
  const completedExperiments = experiments?.filter((e) => e.status === "completed").length || 0;
  const bestModels = models?.filter((m) => m.is_best).length || 0;
  const activeDeployments = deployments?.filter((d) => d.status === "active").length || 0;

  const stats = [
    { name: "Datasets", value: datasets?.length || 0, icon: Database, subtitle: `${datasets?.length || 0} uploaded`, href: "/datasets" },
    { name: "Experiments", value: experiments?.length || 0, icon: FlaskConical, subtitle: `${runningExperiments} running, ${completedExperiments} completed`, href: "/experiments" },
    { name: "Models", value: models?.length || 0, icon: Brain, subtitle: `${bestModels} best models`, href: "/models" },
    { name: "Deployments", value: activeDeployments, icon: Rocket, subtitle: `${activeDeployments} active`, href: "/deployments" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">Overview of your AutoML projects and activities.</p>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Card key={i}>
              <CardHeader className="pb-2"><Skeleton className="h-4 w-24" /></CardHeader>
              <CardContent><Skeleton className="h-8 w-16" /></CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {stats.map((stat, index) => (
            <StatCard key={stat.name} {...stat} delay={index * 0.1} />
          ))}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="lg:col-span-2"
        >
          <Card className="border-border/50 bg-card/50 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-primary" />
                Recent Experiments
              </CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 3 }).map((_, i) => (
                    <Skeleton key={i} className="h-14 w-full" />
                  ))}
                </div>
              ) : experiments && experiments.length > 0 ? (
                <div className="space-y-3">
                  {experiments.slice(0, 5).map((exp) => (
                    <Link
                      key={exp.id}
                      href={`/experiments/${exp.id}`}
                      className="flex items-center justify-between rounded-lg border p-3 transition-colors hover:bg-accent"
                    >
                      <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
                          <FlaskConical className="h-4 w-4 text-primary" />
                        </div>
                        <div>
                          <p className="font-medium">{exp.name}</p>
                          <p className="text-xs text-muted-foreground">{exp.problem_type || "Auto-detect"}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <Badge variant={exp.status === "completed" ? "success" : exp.status === "training" ? "warning" : "default"}>
                          {exp.status}
                        </Badge>
                        <ArrowRight className="h-4 w-4 text-muted-foreground" />
                      </div>
                    </Link>
                  ))}
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <FlaskConical className="h-10 w-10 text-muted-foreground/50 mb-3" />
                  <p className="text-muted-foreground">No experiments yet</p>
                  <Link href="/experiments" className="text-sm text-primary hover:underline mt-1">
                    Create your first experiment
                  </Link>
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <Card className="border-border/50 bg-card/50 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5 text-primary" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {[
                { title: "Upload Dataset", desc: "Import a CSV file", href: "/datasets", icon: Database },
                { title: "New Experiment", desc: "Run AutoML pipeline", href: "/experiments", icon: FlaskConical },
                { title: "Deploy Model", desc: "Create a prediction API", href: "/deployments", icon: Rocket },
              ].map((action) => (
                <Link
                  key={action.title}
                  href={action.href}
                  className="flex items-start gap-3 rounded-lg border p-3 transition-colors hover:bg-accent"
                >
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-primary/10">
                    <action.icon className="h-4 w-4 text-primary" />
                  </div>
                  <div>
                    <p className="font-medium">{action.title}</p>
                    <p className="text-xs text-muted-foreground">{action.desc}</p>
                  </div>
                </Link>
              ))}
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  );
}
