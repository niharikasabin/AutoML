import { z } from "zod";

export const loginSchema = z.object({
  username: z.string().min(3, "Username must be at least 3 characters"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

export const registerSchema = z.object({
  email: z.string().email("Invalid email address"),
  username: z.string().min(3, "Username must be at least 3 characters"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  full_name: z.string().optional(),
});

export const experimentSchema = z.object({
  name: z.string().min(1, "Name is required"),
  dataset_id: z.number().min(1, "Dataset is required"),
  target_column: z.string().min(1, "Target column is required"),
  problem_type: z.string().optional(),
  test_size: z.number().min(0.1).max(0.5).default(0.2),
  max_trials: z.number().min(10).max(500).default(50),
  timeout_minutes: z.number().min(5).max(300).default(60),
  feature_engineering: z.boolean().default(true),
  hyperparameter_tuning: z.boolean().default(true),
  explainability: z.boolean().default(true),
});

export const predictionSchema = z.object({
  data: z.record(z.union([z.string(), z.number()])),
});

export const deploymentSchema = z.object({
  model_id: z.number().min(1, "Model is required"),
  name: z.string().min(1, "Name is required"),
});

export type LoginInput = z.infer<typeof loginSchema>;
export type RegisterInput = z.infer<typeof registerSchema>;
export type ExperimentInput = z.infer<typeof experimentSchema>;
export type PredictionInput = z.infer<typeof predictionSchema>;
export type DeploymentInput = z.infer<typeof deploymentSchema>;
