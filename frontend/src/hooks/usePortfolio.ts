import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { get, post } from "@/lib/api";
import type { Portfolio } from "@/types";

export interface PortfolioAnalytics {
  sharpe_ratio: number;
  max_drawdown: number;
  volatility: number;
  beta: number;
  total_invested: number;
  current_value: number;
  total_pnl: number;
  total_pnl_percent: number;
  day_pnl: number;
  day_pnl_percent: number;
  equity_curve?: { date: string; value: number }[];
}

export function usePortfolios() {
  return useQuery({
    queryKey: ["portfolios"],
    queryFn: () => get<Portfolio[]>("/portfolio"),
  });
}

export function useGetPortfolio(id: string) {
  return useQuery({
    queryKey: ["portfolio", id],
    queryFn: () => get<Portfolio>(`/portfolio/${id}`),
    enabled: !!id,
  });
}

export function usePortfolioAnalytics(id: string | undefined) {
  return useQuery({
    queryKey: ["portfolio-analytics", id],
    queryFn: () => get<PortfolioAnalytics>(`/portfolio/${id}/analytics`),
    enabled: !!id,
  });
}
