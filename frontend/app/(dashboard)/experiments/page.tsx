"use client";

import { useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { motion, AnimatePresence } from "framer-motion";
import { useExperiments } from "@/hooks/use-experiments";
import { useDatasets } from "@/hooks/use-datasets";
import { Experiment } from "@/types";
import {
  FlaskConical,
  Plus,
  Trash2,
  ArrowRight,
  Clock,
  CheckCircle2,
  XCircle,
  Loader2,
  BarChart3,
  Target,
} from "lucide-react";
import { formatDate } from "@/lib/utils";

function ExperimentCard({ experiment, onDelete }: { experiment: Experiment; onDelete: (id: number) => void }) {
  const statusConfig = {
    pending: { icon: Clock, variant: "default" as const, label: "Pending" },
    training: { icon: Loader2, variant: "warning" as const, label: "Training" },
    completed: { icon: CheckCircle2, variant: "success" as const, label: "Completed" },
    failed: { icon: XCircle, variant: "destructive" as const, label: "Failed" },
  };

  const config = statusConfig[experiment.status as keyof typeof statusConfig] || statusConfig.pending;
  const StatusIcon = config.icon;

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
                <FlaskConical className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle className="text-base">{experiment.name}</CardTitle>
                <CardDescription className="text-xs">{formatDate(experiment.created_at)}</CardDescription>
              </div>
            </div>
            <Badge variant={config.variant} className="gap-1">
              <StatusIcon className={`h-3 w-3 ${experiment.status === "training" ? "animate-spin" : ""}`} />
              {config.label}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div className="flex items-center gap-2">
              <Target className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Target:</span>
              <span className="font-medium">{experiment.target_column}</span>
            </div>
            <div className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Type:</span>
              <span className="font-medium capitalize">{experiment.problem_type?.replace(/_/g, " ") || "Auto"}</span>
            </div>
          </div>
          {experiment.leaderboard && experiment.leaderboard.length > 0 && (
            <div className="rounded-md bg-muted/50 p-3">
              <p className="text-xs text-muted-foreground mb-1">Best Model</p>
              <p className="font-medium text-sm">{experiment.leaderboard[0].name} — Score: {experiment.leaderboard[0].primary_score.toFixed(4)}</p>
            </div>
          )}
          <div className="flex gap-2">
            <Button variant="outline" size="sm" className="flex-1" asChild>
              <Link href={`/experiments/${experiment.id}`}>
                <ArrowRight className="h-4 w-4 mr-1.5" /> View
              </Link>
            </Button>
            <Button
              variant="outline"
              size="sm"
              className="flex-1 text-destructive hover:bg-destructive/10"
              onClick={() => onDelete(experiment.id)}
            >
              <Trash2 className="h-4 w-4 mr-1.5" /> Delete
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export default function ExperimentsPage() {
  const { experiments, isLoading, createExperiment, deleteExperiment, isCreating } = useExperiments();
  const { datasets } = useDatasets();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    dataset_id: "",
    target_column: "",
    problem_type: "",
    max_trials: "50",
  });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.dataset_id || !formData.target_column) return;

    await createExperiment({
      name: formData.name || `Experiment ${new Date().toLocaleDateString()}`,
      dataset_id: parseInt(formData.dataset_id),
      target_column: formData.target_column,
      problem_type: formData.problem_type || undefined,
      max_trials: parseInt(formData.max_trials),
    });
    setIsDialogOpen(false);
    setFormData({ name: "", dataset_id: "", target_column: "", problem_type: "", max_trials: "50" });
  };

  const selectedDataset = datasets?.find((d) => d.id.toString() === formData.dataset_id);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Experiments</h1>
          <p className="text-muted-foreground">Create and manage AutoML experiments.</p>
        </div>
        <Button onClick={() => setIsDialogOpen(true)}>
          <Plus className="h-4 w-4 mr-2" /> New Experiment
        </Button>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i}>
              <CardHeader className="pb-2"><Skeleton className="h-5 w-40" /></CardHeader>
              <CardContent className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-9 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : experiments && experiments.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <AnimatePresence mode="popLayout">
            {experiments.map((experiment) => (
              <ExperimentCard
                key={experiment.id}
                experiment={experiment}
                onDelete={(id) => confirm("Delete this experiment?") && deleteExperiment(id)}
              />
            ))}
          </AnimatePresence>
        </div>
      ) : (
        <Card className="border-border/50">
          <CardContent className="flex flex-col items-center justify-center py-12">
            <FlaskConical className="h-12 w-12 text-muted-foreground/50 mb-4" />
            <p className="text-lg font-medium text-muted-foreground">No experiments yet</p>
            <p className="text-sm text-muted-foreground mb-4">Create your first AutoML experiment</p>
            <Button onClick={() => setIsDialogOpen(true)}>
              <Plus className="h-4 w-4 mr-2" /> New Experiment
            </Button>
          </CardContent>
        </Card>
      )}

      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Create New Experiment</DialogTitle>
            <DialogDescription>Configure your AutoML pipeline settings.</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleCreate} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="name">Experiment Name</Label>
              <Input
                id="name"
                placeholder="e.g., Diabetes Classification"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="dataset">Dataset</Label>
              <Select value={formData.dataset_id} onValueChange={(v) => setFormData({ ...formData, dataset_id: v, target_column: "" })}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a dataset" />
                </SelectTrigger>
                <SelectContent>
                  {datasets?.map((d) => (
                    <SelectItem key={d.id} value={d.id.toString()}>{d.name} ({d.rows} rows)</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            {selectedDataset && (
              <div className="space-y-2">
                <Label htmlFor="target">Target Column</Label>
                <Select value={formData.target_column} onValueChange={(v) => setFormData({ ...formData, target_column: v })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select target column" />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.keys(selectedDataset.column_types).map((col) => (
                      <SelectItem key={col} value={col}>{col} ({selectedDataset.column_types[col]})</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}
            <div className="space-y-2">
              <Label htmlFor="problem_type">Problem Type (optional)</Label>
              <Select value={formData.problem_type} onValueChange={(v) => setFormData({ ...formData, problem_type: v })}>
                <SelectTrigger>
                  <SelectValue placeholder="Auto-detect" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">Auto-detect</SelectItem>
                  <SelectItem value="binary_classification">Binary Classification</SelectItem>
                  <SelectItem value="multiclass_classification">Multiclass Classification</SelectItem>
                  <SelectItem value="regression">Regression</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="trials">Max Trials per Model</Label>
              <Input
                id="trials"
                type="number"
                min="10"
                max="500"
                value={formData.max_trials}
                onChange={(e) => setFormData({ ...formData, max_trials: e.target.value })}
              />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setIsDialogOpen(false)}>Cancel</Button>
              <Button type="submit" disabled={!formData.dataset_id || !formData.target_column || isCreating}>
                {isCreating ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Plus className="h-4 w-4 mr-2" />}
                Start Training
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
