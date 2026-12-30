"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useModels } from "@/hooks/use-models";
import { usePredictions } from "@/hooks/use-predictions";
import { Prediction } from "@/types";
import {
  BarChart3,
  Send,
  Upload,
  Loader2,
  Brain,
  ArrowRight,
  CheckCircle2,
} from "lucide-react";
import { toast } from "sonner";

export default function PredictionsPage() {
  const { models, isLoading } = useModels();
  const { predict, batchPredict, isPredicting, isBatchPredicting, predictionResult, batchResult } = usePredictions();
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [inputData, setInputData] = useState<string>("{}");
  const [batchFile, setBatchFile] = useState<File | null>(null);

  const handleSinglePredict = async () => {
    if (!selectedModel) { toast.error("Select a model"); return; }
    try {
      const data = JSON.parse(inputData);
      await predict({ modelId: parseInt(selectedModel), data });
    } catch {
      toast.error("Invalid JSON input");
    }
  };

  const handleBatchPredict = async () => {
    if (!selectedModel || !batchFile) { toast.error("Select a model and file"); return; }
    await batchPredict({ modelId: parseInt(selectedModel), file: batchFile });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Predictions</h1>
        <p className="text-muted-foreground">Make predictions using deployed models.</p>
      </div>

      <Tabs defaultValue="single" className="w-full">
        <TabsList className="grid w-full grid-cols-2 max-w-md">
          <TabsTrigger value="single">Single Prediction</TabsTrigger>
          <TabsTrigger value="batch">Batch Prediction</TabsTrigger>
        </TabsList>

        <TabsContent value="single" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-primary" />
                Single Record Prediction
              </CardTitle>
              <CardDescription>Select a model and provide input data as JSON.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Model</Label>
                <Select value={selectedModel} onValueChange={setSelectedModel}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select a trained model" />
                  </SelectTrigger>
                  <SelectContent>
                    {isLoading ? (
                      <SelectItem value="loading" disabled>Loading...</SelectItem>
                    ) : models?.map((m) => (
                      <SelectItem key={m.id} value={m.id.toString()}>
                        {m.name} {m.is_best && "(Best)"}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Input Data (JSON)</Label>
                <textarea
                  className="flex min-h-[120px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 font-mono"
                  value={inputData}
                  onChange={(e) => setInputData(e.target.value)}
                  placeholder='{"feature1": 1.0, "feature2": 2.0}'
                />
              </div>
              <Button onClick={handleSinglePredict} disabled={isPredicting || !selectedModel}>
                {isPredicting ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Send className="h-4 w-4 mr-2" />}
                Predict
              </Button>
            </CardContent>
          </Card>

          {predictionResult && (
            <Card className="border-emerald-500/30 bg-emerald-500/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-sm">
                  <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                  Prediction Result
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="rounded-md bg-background p-4">
                  <p className="text-xs text-muted-foreground mb-1">Prediction</p>
                  <p className="text-2xl font-bold">{String(predictionResult.prediction)}</p>
                </div>
                {predictionResult.probability && (
                  <div className="rounded-md bg-background p-4">
                    <p className="text-xs text-muted-foreground mb-2">Probabilities</p>
                    <div className="space-y-2">
                      {Object.entries(predictionResult.probability).map(([cls, prob]) => (
                        <div key={cls} className="flex items-center gap-2">
                          <span className="text-sm font-medium w-20">{cls}</span>
                          <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                            <div className="h-full bg-primary rounded-full transition-all" style={{ width: `${(prob * 100).toFixed(1)}%` }} />
                          </div>
                          <span className="text-sm text-muted-foreground">{(prob * 100).toFixed(1)}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="batch" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Upload className="h-5 w-5 text-primary" />
                Batch Prediction
              </CardTitle>
              <CardDescription>Upload a CSV file to get predictions for multiple records.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Model</Label>
                <Select value={selectedModel} onValueChange={setSelectedModel}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select a trained model" />
                  </SelectTrigger>
                  <SelectContent>
                    {isLoading ? (
                      <SelectItem value="loading" disabled>Loading...</SelectItem>
                    ) : models?.map((m) => (
                      <SelectItem key={m.id} value={m.id.toString()}>
                        {m.name} {m.is_best && "(Best)"}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>CSV File</Label>
                <Input
                  type="file"
                  accept=".csv"
                  onChange={(e) => setBatchFile(e.target.files?.[0] || null)}
                />
              </div>
              <Button onClick={handleBatchPredict} disabled={isBatchPredicting || !selectedModel || !batchFile}>
                {isBatchPredicting ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Upload className="h-4 w-4 mr-2" />}
                Run Batch Prediction
              </Button>
            </CardContent>
          </Card>

          {batchResult && (
            <Card className="border-emerald-500/30 bg-emerald-500/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-sm">
                  <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                  Batch Prediction Complete
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm">Processed <strong>{batchResult.predictions_count}</strong> records.</p>
                {batchResult.preview && (
                  <div className="mt-4 rounded-md border overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b bg-muted/50">
                          {Object.keys(batchResult.preview[0]).map((col) => (
                            <th key={col} className="px-3 py-2 text-left font-medium">{col}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {batchResult.preview.map((row: Record<string, unknown>, i: number) => (
                          <tr key={i} className="border-b last:border-0">
                            {Object.values(row).map((val, j) => (
                              <td key={j} className="px-3 py-2">{String(val)}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
