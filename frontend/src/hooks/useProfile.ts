import { useMutation, useQueryClient } from "@tanstack/react-query";
import { patch } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";
import type { User } from "@/types";

export function useUpdateProfile() {
  const qc = useQueryClient();
  const { setUser } = useAuthStore();

  return useMutation({
    mutationFn: (data: Partial<{ full_name: string; email: string }>) =>
      patch<User>("/auth/me", data),
    onSuccess: (user) => {
      setUser(user);
      qc.invalidateQueries({ queryKey: ["profile"] });
    },
  });
}
