import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { get, post, del } from "@/lib/api";
import type { Watchlist } from "@/types";

export function useWatchlists() {
  return useQuery({
    queryKey: ["watchlists"],
    queryFn: () => get<Watchlist[]>("/watchlist"),
  });
}

export function useGetWatchlist(id: string) {
  return useQuery({
    queryKey: ["watchlist", id],
    queryFn: () => get<Watchlist>(`/watchlist/${id}`),
    enabled: !!id,
  });
}

export function useCreateWatchlist() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { name: string }) => post<Watchlist>("/watchlist", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["watchlists"] }),
  });
}

export function useDeleteWatchlist() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => del(`/watchlist/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["watchlists"] }),
  });
}

export function useAddWatchlistItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      watchlistId,
      symbol,
    }: {
      watchlistId: string;
      symbol: string;
    }) => post<Watchlist>(`/watchlist/${watchlistId}/items`, { symbol }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["watchlists"] }),
  });
}

export function useRemoveWatchlistItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      watchlistId,
      itemId,
    }: {
      watchlistId: string;
      itemId: string;
    }) => del(`/watchlist/${watchlistId}/items/${itemId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["watchlists"] }),
  });
}
