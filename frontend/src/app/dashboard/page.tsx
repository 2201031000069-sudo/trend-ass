"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { MarketOverview } from "@/components/dashboard/MarketOverview";
import { QuickActions } from "@/components/dashboard/QuickActions";
import { AlertManager } from "@/components/dashboard/AlertManager";
import { cn, formatCurrency, formatNumber, formatDate } from "@/lib/utils";
import { TrendingUp, TrendingDown, Wallet, BarChart3, Activity, DollarSign } from "lucide-react";
import { usePortfolios } from "@/hooks/usePortfolio";
import { useTrades } from "@/hooks/useTrades";
import type { Trade } from "@/types";

export default function DashboardPage() {
  const { data: portfolios, isLoading: portfolioLoading } = usePortfolios();
  const { data: tradesData, isLoading: tradesLoading } = useTrades({ limit: 5 });

  const portfolio = Array.isArray(portfolios) && portfolios.length > 0 ? portfolios[0] : null;
  const trades = tradesData?.trades ?? [];
  const loading = portfolioLoading || tradesLoading;

  const investedReturn = portfolio && portfolio.current_value > 0
    ? ((portfolio.current_value - portfolio.total_invested) / portfolio.total_invested * 100).toFixed(1)
    : "0";

  const summaryCards = portfolio ? [
    {
      title: "Total Value",
      value: formatCurrency(portfolio.current_value),
      change: "+" + formatCurrency(portfolio.pnl),
      isUp: portfolio.pnl >= 0,
      icon: Wallet,
      color: "text-accent_blue",
      bg: "bg-accent_blue/10",
    },
    {
      title: "Total Invested",
      value: formatCurrency(portfolio.total_invested),
      change: investedReturn + "% return",
      isUp: portfolio.pnl >= 0,
      icon: DollarSign,
      color: "text-buy",
      bg: "bg-buy/10",
    },
    {
      title: "Day P&L",
      value: formatCurrency(0),
      change: "0.00%",
      isUp: true,
      icon: Activity,
      color: "text-buy",
      bg: "bg-buy/10",
    },
    {
      title: "Positions",
      value: String(portfolio.positions?.length ?? 0),
      change: investedReturn + "% invested",
      isUp: true,
      icon: BarChart3,
      color: "text-purple-500",
      bg: "bg-purple-500/10",
    },
  ] : [];

  if (loading) {
    return (
      <div className="space-y-6">
        <MarketOverview />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Card key={i} className="border-border/50">
              <CardHeader className="pb-2 pt-4 px-4">
                <Skeleton className="h-4 w-20" />
              </CardHeader>
              <CardContent className="px-4 pb-4">
                <Skeleton className="h-7 w-24 mb-1" />
                <Skeleton className="h-3 w-16" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <MarketOverview />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {summaryCards.map((card) => (
          <Card key={card.title} className="border-border/50">
            <CardHeader className="pb-2 pt-4 px-4 flex flex-row items-center justify-between">
              <CardTitle className="text-xs font-medium text-muted-foreground">
                {card.title}
              </CardTitle>
              <div className={`h-8 w-8 rounded-full ${card.bg} flex items-center justify-center`}>
                <card.icon className={`h-4 w-4 ${card.color}`} />
              </div>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              <div className="text-xl font-bold text-foreground">{card.value}</div>
              <div
                className={cn(
                  "flex items-center gap-1 text-xs font-medium mt-1",
                  card.isUp ? "text-buy" : "text-sell"
                )}
              >
                {card.isUp ? (
                  <TrendingUp className="h-3 w-3" />
                ) : (
                  <TrendingDown className="h-3 w-3" />
                )}
                {card.change}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card className="border-border/50">
            <CardHeader className="pb-3 pt-4 px-4">
              <CardTitle className="text-sm font-medium">Recent Trades</CardTitle>
            </CardHeader>
            <CardContent className="px-0 pb-3">
              {trades.length === 0 ? (
                <div className="flex flex-col items-center py-8 text-muted-foreground">
                  <BarChart3 className="h-8 w-8 mb-2" />
                  <p className="text-sm">No trades yet</p>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Symbol</TableHead>
                      <TableHead>Type</TableHead>
                      <TableHead>Qty</TableHead>
                      <TableHead>Price</TableHead>
                      <TableHead>Total</TableHead>
                      <TableHead>Time</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {trades.slice(0, 5).map((trade: Trade) => (
                      <TableRow key={trade.id}>
                        <TableCell className="font-medium text-foreground">
                          {trade.symbol}
                        </TableCell>
                        <TableCell>
                          <Badge
                            variant={trade.trade_type === "BUY" ? "buy" : "sell"}
                            className="uppercase text-[10px]"
                          >
                            {trade.trade_type === "BUY" ? "buy" : "sell"}
                          </Badge>
                        </TableCell>
                        <TableCell>{formatNumber(trade.quantity, 0)}</TableCell>
                        <TableCell>{formatCurrency(trade.price)}</TableCell>
                        <TableCell>{formatCurrency(trade.total)}</TableCell>
                        <TableCell className="text-muted-foreground text-xs">
                          {formatDate(trade.trade_date, "relative")}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-4">
          <QuickActions />
          <AlertManager />
        </div>
      </div>
    </div>
  );
}
