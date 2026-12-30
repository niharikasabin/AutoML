"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { Deployment } from "@/types";
import { toast } from "sonner";

const DEPLOYMENTS_KEY = "deployments";

export function useDeployments() {
  const queryClient = useQueryClient();

  const { data: deployments, isLoading, error } = useQuery<Deployment[]>({
    queryKey: [DEPLOYMENTS_KEY],
    queryFn: async () => {
      const response = await api.get("/deployments/");
      return response.data;
    },
  });

  const createMutation = useMutation({
    mutationFn: async (data: { model_id: number; name: string }) => {
      const response = await api.post("/deployments/", data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [DEPLOYMENTS_KEY] });
      toast.success("Model deployed successfully");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to deploy model");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/deployments/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [DEPLOYMENTS_KEY] });
      toast.success("Deployment removed");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to remove deployment");
    },
  });

  return {
    deployments,
    isLoading,
    error,
    createDeployment: createMutation.mutateAsync,
    deleteDeployment: deleteMutation.mutateAsync,
    isCreating: createMutation.isPending,
    isDeleting: deleteMutation.isPending,
  };
}
