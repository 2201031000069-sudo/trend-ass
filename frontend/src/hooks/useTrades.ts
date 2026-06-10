import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { get, post } from "@/lib/api";
import type { Trade } from "@/types";

export interface TradeAnalytics {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  avg_return: number;
  profit_factor: number;
  sharpe_ratio: number;
  max_drawdown: number;
  total_pnl: number;
  total_fees: number;
  avg_trade_size: number;
}

export function useTrades(params?: {
  symbol?: string;
  trade_type?: string;
  from?: string;
  to?: string;
  skip?: number;
  limit?: number;
}) {
  return useQuery({
    queryKey: ["trades", params],
    queryFn: () =>
      get<{ trades: Trade[]; total: number }>("/trades", {
        params: params as Record<string, string | number>,
      }),
  });
}

export function useTradeAnalytics() {
  return useQuery({
    queryKey: ["trade-analytics"],
    queryFn: () => get<TradeAnalytics>("/trades/analytics"),
  });
}

export function useCreateTrade() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      portfolio_id: string;
      symbol: string;
      trade_type: string;
      quantity: number;
      price: number;
      fees?: number;
      notes?: string;
    }) => post<Trade>("/trades", data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["trades"] });
      qc.invalidateQueries({ queryKey: ["portfolio"] });
      qc.invalidateQueries({ queryKey: ["trade-analytics"] });
    },
  });
}
