import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { post, get } from "@/lib/api";
import { setToken, setRefreshToken, removeToken, removeRefreshToken } from "@/lib/auth";
import type { User, LoginCredentials, SignupData, AuthTokens } from "@/types";
import { useAuthStore } from "@/store/authStore";

export function useLogin() {
  const queryClient = useQueryClient();
  const { setUser } = useAuthStore();

  return useMutation({
    mutationFn: (credentials: LoginCredentials) =>
      post<{ user: User; tokens: AuthTokens }>("/auth/login", credentials),
    onSuccess: (data) => {
      setToken(data.tokens.access_token);
      setRefreshToken(data.tokens.refresh_token);
      setUser(data.user);
      queryClient.invalidateQueries({ queryKey: ["profile"] });
    },
  });
}

export function useSignup() {
  const { setUser } = useAuthStore();

  return useMutation({
    mutationFn: (data: SignupData) =>
      post<{ user: User; tokens: AuthTokens }>("/auth/signup", data),
    onSuccess: (data) => {
      setToken(data.tokens.access_token);
      setRefreshToken(data.tokens.refresh_token);
      setUser(data.user);
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  const router = useRouter();
  const { logout } = useAuthStore();

  return useMutation({
    mutationFn: () => post("/auth/logout"),
    onSettled: () => {
      removeToken();
      removeRefreshToken();
      logout();
      queryClient.clear();
      router.push("/login");
    },
  });
}

export function useProfile() {
  const { setUser, user } = useAuthStore();
  const query = useQuery({
    queryKey: ["profile"],
    queryFn: () => get<User>("/auth/me"),
    enabled: !!localStorage.getItem("trading_copilot_token"),
    staleTime: 5 * 60 * 1000,
    retry: false,
    initialData: user || undefined,
  });

  useEffect(() => {
    if (query.data) {
      setUser(query.data);
    }
  }, [query.data, setUser]);

  return query;
}
