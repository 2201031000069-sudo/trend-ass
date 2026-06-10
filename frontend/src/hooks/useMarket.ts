import { useQuery } from "@tanstack/react-query";
import { get } from "@/lib/api";
import { useMarketStore } from "@/store/marketStore";
import type {
  Quote,
  Candle,
  OptionChain,
  IndicatorValues,
} from "@/types";
import { useEffect, useRef, useCallback } from "react";

export function useQuote(symbol: string) {
  const { updateQuote } = useMarketStore();

  return useQuery<Quote>({
    queryKey: ["quote", symbol],
    queryFn: () => get<Quote>(`/market/quote/${symbol}`),
    enabled: !!symbol,
    refetchInterval: 5000,
    staleTime: 4000,
  });
}

export function useCandles(
  symbol: string,
  interval: string = "1d",
  range: string = "1mo"
) {
  return useQuery({
    queryKey: ["candles", symbol, interval, range],
    queryFn: () =>
      get<Candle[]>(`/market/candles/${symbol}`, {
        params: { interval, range },
      }),
    enabled: !!symbol,
    staleTime: 60000,
  });
}

export function useOptionChain(symbol: string, expiration?: string) {
  return useQuery({
    queryKey: ["optionChain", symbol, expiration],
    queryFn: () =>
      get<OptionChain>(`/market/option-chain/${symbol}`, {
        params: expiration ? { expiration } : {},
      }),
    enabled: !!symbol,
    staleTime: 30000,
  });
}

export function useIndicators(symbol: string) {
  return useQuery({
    queryKey: ["indicators", symbol],
    queryFn: () =>       get<IndicatorValues>(`/market/indicator/${symbol}`),
    enabled: !!symbol,
    staleTime: 15000,
  });
}

export function useMarketSearch() {
  const searchTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);

  const search = useCallback(
    (query: string): Promise<Quote[]> => {
      return new Promise((resolve, reject) => {
        if (searchTimeout.current) {
          clearTimeout(searchTimeout.current);
        }
        searchTimeout.current = setTimeout(async () => {
          try {
            const results = await get<Quote[]>("/market/search", {
              params: { q: query },
            });
            resolve(results);
          } catch (error) {
            reject(error);
          }
        }, 300);
      });
    },
    []
  );

  useEffect(() => {
    return () => {
      if (searchTimeout.current) {
        clearTimeout(searchTimeout.current);
      }
    };
  }, []);

  return { search };
}
