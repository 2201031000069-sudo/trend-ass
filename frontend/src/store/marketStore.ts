import { create } from "zustand";
import type { Quote, Watchlist } from "@/types";

interface MarketState {
  quotes: Record<string, Quote>;
  selectedSymbol: string | null;
  watchlists: Watchlist[];
  updateQuote: (quote: Quote) => void;
  updateQuotes: (quotes: Quote[]) => void;
  setSelectedSymbol: (symbol: string | null) => void;
  setWatchlists: (watchlists: Watchlist[]) => void;
}

export const useMarketStore = create<MarketState>((set) => ({
  quotes: {},
  selectedSymbol: null,
  watchlists: [],
  updateQuote: (quote: Quote) =>
    set((state) => ({
      quotes: { ...state.quotes, [quote.symbol]: quote },
    })),
  updateQuotes: (quotes: Quote[]) =>
    set((state) => {
      const updated = { ...state.quotes };
      quotes.forEach((q) => {
        updated[q.symbol] = q;
      });
      return { quotes: updated };
    }),
  setSelectedSymbol: (symbol: string | null) => set({ selectedSymbol: symbol }),
  setWatchlists: (watchlists: Watchlist[]) => set({ watchlists }),
}));
