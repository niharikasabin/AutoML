"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import { useRouter } from "next/navigation";
import { useCallback } from "react";
import api from "@/lib/api";
import { User } from "@/types";
import { toast } from "sonner";

interface AuthStore {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setAuth: (user: User, token: string) => void;
  clearAuth: () => void;
  finishLoading: () => void;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: true,
      setAuth: (user, token) =>
        set({ user, token, isAuthenticated: true, isLoading: false }),
      clearAuth: () =>
        set({ user: null, token: null, isAuthenticated: false, isLoading: false }),
      finishLoading: () => set({ isLoading: false }),
    }),
    {
      name: "automl-auth",
      partialize: (state) => ({
        user: state.user,
        token: state.token,
        isAuthenticated: state.isAuthenticated,
      }),
      onRehydrateStorage: () => (state) => {
        state?.finishLoading();
      },
    }
  )
);

export function useAuth() {
  const router = useRouter();
  const { user, token, isAuthenticated, isLoading, setAuth, clearAuth } =
    useAuthStore();

  const login = useCallback(
    async (username: string, password: string) => {
      try {
        const formData = new URLSearchParams();
        formData.append("username", username);
        formData.append("password", password);

        const response = await api.post("/auth/login", formData.toString(), {
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
        });

        const { access_token, user } = response.data;
        setAuth(user, access_token);
        toast.success("Welcome back!");
        router.push("/");
        return true;
      } catch (error: any) {
        toast.error(error.response?.data?.detail || "Login failed");
        return false;
      }
    },
    [router, setAuth]
  );

  const register = useCallback(
    async (data: {
      email: string;
      username: string;
      password: string;
      full_name?: string;
    }) => {
      try {
        const response = await api.post("/auth/signup", data);
        const { access_token, user } = response.data;
        setAuth(user, access_token);
        toast.success("Account created successfully!");
        router.push("/");
        return true;
      } catch (error: any) {
        toast.error(error.response?.data?.detail || "Registration failed");
        return false;
      }
    },
    [router, setAuth]
  );

  const logout = useCallback(() => {
    clearAuth();
    toast.info("Logged out");
    router.push("/login");
  }, [router, clearAuth]);

  return {
    user,
    token,
    isAuthenticated,
    isLoading,
    login,
    register,
    logout,
  };
}