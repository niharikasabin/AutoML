"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { Model } from "@/types";
import { toast } from "sonner";

const MODELS_KEY = "models";

export function useModels(experimentId?: number) {
  const queryClient = useQueryClient();

  const { data: models, isLoading, error } = useQuery<Model[]>({
    queryKey: [MODELS_KEY, experimentId],
    queryFn: async () => {
      const params = experimentId ? { experiment_id: experimentId } : {};
      const response = await api.get("/models/", { params });
      return response.data;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/models/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [MODELS_KEY] });
      toast.success("Model deleted");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to delete model");
    },
  });

  const downloadModel = async (id: number, format: string = "joblib") => {
    const response = await api.get(`/models/${id}/download`, {
      params: { format },
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `model_${id}.${format}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  return {
    models,
    isLoading,
    error,
    deleteModel: deleteMutation.mutateAsync,
    downloadModel,
    isDeleting: deleteMutation.isPending,
  };
}
