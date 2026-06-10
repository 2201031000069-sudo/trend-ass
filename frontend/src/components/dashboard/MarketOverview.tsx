"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { TrendingUp, TrendingDown } from "lucide-react";
import { cn } from "@/lib/utils";
import { useQuote } from "@/hooks/useMarket";
import { useEffect, useState } from "react";

interface IndexData {
  symbol: string;
  name: string;
  price: number;
  change: number;
  changePercent: number;
}

function IndexCard({ symbol, name }: { symbol: string; name: string }) {
  const { data: quote, isLoading } = useQuote(symbol);

  if (isLoading || !quote) {
    return (
      <Card className="border-border/50">
        <CardHeader className="pb-2 pt-4 px-4">
          <Skeleton className="h-4 w-24" />
        </CardHeader>
        <CardContent className="px-4 pb-3">
          <Skeleton className="h-8 w-32 mb-2" />
          <Skeleton className="h-4 w-28" />
        </CardContent>
      </Card>
    );
  }

  const isUp = quote.change >= 0;
  return (
    <Card className="border-border/50 overflow-hidden">
      <CardHeader className="pb-2 pt-4 px-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium text-muted-foreground">
            {name}
          </CardTitle>
          <span className="text-xs text-muted-foreground">NSE</span>
        </div>
      </CardHeader>
      <CardContent className="px-4 pb-3">
        <div className="flex items-center justify-between mb-2">
          <div>
            <div className="text-2xl font-bold text-foreground">
              {quote.price.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}
            </div>
            <div
              className={cn(
                "flex items-center gap-1 text-sm font-medium mt-0.5",
                isUp ? "text-buy" : "text-sell"
              )}
            >
              {isUp ? (
                <TrendingUp className="h-3.5 w-3.5" />
              ) : (
                <TrendingDown className="h-3.5 w-3.5" />
              )}
              <span>
                {isUp ? "+" : ""}
                {quote.change.toFixed(2)}
              </span>
              <span className="text-muted-foreground">
                ({isUp ? "+" : ""}
                {quote.change_percent.toFixed(2)}%)
              </span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

export function MarketOverview() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  if (!mounted) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {Array.from({ length: 3 }).map((_, i) => (
          <Card key={i} className="border-border/50">
            <CardHeader className="pb-2 pt-4 px-4">
              <Skeleton className="h-4 w-24" />
            </CardHeader>
            <CardContent className="px-4 pb-3">
              <Skeleton className="h-8 w-32 mb-2" />
              <Skeleton className="h-4 w-28" />
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      <IndexCard symbol="NIFTY" name="NIFTY 50" />
      <IndexCard symbol="BANKNIFTY" name="BANK NIFTY" />
      <IndexCard symbol="SENSEX" name="SENSEX" />
    </div>
  );
}

export function MarketOverviewSkeleton() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {Array.from({ length: 3 }).map((_, i) => (
        <Card key={i} className="border-border/50">
          <CardHeader className="pb-2 pt-4 px-4">
            <Skeleton className="h-4 w-24" />
          </CardHeader>
          <CardContent className="px-4 pb-3">
            <Skeleton className="h-8 w-32 mb-2" />
            <Skeleton className="h-4 w-28" />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
