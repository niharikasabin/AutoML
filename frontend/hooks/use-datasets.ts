"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { Dataset, DatasetInspect } from "@/types";
import { toast } from "sonner";

const DATASETS_KEY = "datasets";

export function useDatasets() {
  const queryClient = useQueryClient();

  const { data: datasets, isLoading, error } = useQuery<Dataset[]>({
    queryKey: [DATASETS_KEY],
    queryFn: async () => {
      const response = await api.get("/datasets/");
      return response.data;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const response = await api.post("/datasets/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [DATASETS_KEY] });
      toast.success("Dataset uploaded successfully");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to upload dataset");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/datasets/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [DATASETS_KEY] });
      toast.success("Dataset deleted");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to delete dataset");
    },
  });

  const inspectDataset = async (id: number): Promise<DatasetInspect> => {
    const response = await api.get(`/datasets/${id}/inspect`);
    return response.data;
  };

  return {
    datasets,
    isLoading,
    error,
    uploadDataset: uploadMutation.mutateAsync,
    deleteDataset: deleteMutation.mutateAsync,
    inspectDataset,
    isUploading: uploadMutation.isPending,
    isDeleting: deleteMutation.isPending,
  };
}
