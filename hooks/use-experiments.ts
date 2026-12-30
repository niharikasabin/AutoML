"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { Experiment, TrainingProgress } from "@/types";
import { toast } from "sonner";

const EXPERIMENTS_KEY = "experiments";

export function useExperiments() {
  const queryClient = useQueryClient();

  const { data: experiments, isLoading, error } = useQuery<Experiment[]>({
    queryKey: [EXPERIMENTS_KEY],
    queryFn: async () => {
      const response = await api.get("/experiments/");
      return response.data;
    },
  });

  const createMutation = useMutation({
    mutationFn: async (data: {
      name: string;
      dataset_id: number;
      target_column: string;
      problem_type?: string;
      test_size?: number;
      max_trials?: number;
      timeout_minutes?: number;
      feature_engineering?: boolean;
      hyperparameter_tuning?: boolean;
      explainability?: boolean;
    }) => {
      const response = await api.post("/experiments/", data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [EXPERIMENTS_KEY] });
      toast.success("Experiment created and training started");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to create experiment");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/experiments/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [EXPERIMENTS_KEY] });
      toast.success("Experiment deleted");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to delete experiment");
    },
  });

  const getExperiment = async (id: number): Promise<Experiment> => {
    const response = await api.get(`/experiments/${id}`);
    return response.data;
  };

  const getProgress = async (id: number): Promise<TrainingProgress> => {
    const response = await api.get(`/experiments/${id}/progress`);
    return response.data;
  };

  return {
    experiments,
    isLoading,
    error,
    createExperiment: createMutation.mutateAsync,
    deleteExperiment: deleteMutation.mutateAsync,
    getExperiment,
    getProgress,
    isCreating: createMutation.isPending,
    isDeleting: deleteMutation.isPending,
  };
}
