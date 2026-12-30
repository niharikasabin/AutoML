"use client";

import { useMutation } from "@tanstack/react-query";
import api from "@/lib/api";
import { Prediction } from "@/types";
import { toast } from "sonner";

export function usePredictions() {
  const predictMutation = useMutation({
    mutationFn: async ({ modelId, data }: { modelId: number; data: Record<string, unknown> }) => {
      const response = await api.post(`/predictions/${modelId}/predict`, { data });
      return response.data as Prediction;
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Prediction failed");
    },
  });

  const batchPredictMutation = useMutation({
    mutationFn: async ({ modelId, file }: { modelId: number; file: File }) => {
      const formData = new FormData();
      formData.append("file", file);
      const response = await api.post(`/predictions/${modelId}/batch-predict`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return response.data;
    },
    onSuccess: () => {
      toast.success("Batch prediction completed");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Batch prediction failed");
    },
  });

  return {
    predict: predictMutation.mutateAsync,
    batchPredict: batchPredictMutation.mutateAsync,
    isPredicting: predictMutation.isPending,
    isBatchPredicting: batchPredictMutation.isPending,
    predictionResult: predictMutation.data,
    batchResult: batchPredictMutation.data,
  };
}
