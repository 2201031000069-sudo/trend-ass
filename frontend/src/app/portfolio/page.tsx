"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { PortfolioCard } from "@/components/portfolio/PortfolioCard";
import { PositionsTable } from "@/components/portfolio/PositionsTable";
import { PnLChart } from "@/components/portfolio/PnLChart";
import { Separator } from "@/components/ui/separator";
import {
  Wallet,
  DollarSign,
  TrendingUp,
  TrendingDown,
  Activity,
  Plus,
  Gauge,
  ArrowDownToLine,
  Shield,
} from "lucide-react";
import { cn, formatCurrency, formatPercent } from "@/lib/utils";
import { usePortfolios, usePortfolioAnalytics } from "@/hooks/usePortfolio";
import type { Position } from "@/types";

export default function PortfolioPage() {
  const { data: portfolios, isLoading } = usePortfolios();
  const firstPortfolio = Array.isArray(portfolios) && portfolios.length > 0 ? portfolios[0] : null;
  const { data: analytics } = usePortfolioAnalytics(firstPortfolio?.id);

  const [addDialogOpen, setAddDialogOpen] = useState(false);
  const [newPosition, setNewPosition] = useState({
    symbol: "",
    quantity: "",
    price: "",
  });

  const positions: Position[] = firstPortfolio?.positions?.map((p: any) => ({
    id: p.id || `p-${p.symbol}`,
    symbol: p.symbol,
    quantity: p.quantity,
    avg_entry_price: p.avg_price || p.avg_entry_price || 0,
    current_price: p.current_price || 0,
    market_value: (p.current_price || 0) * p.quantity,
    unrealized_pl: p.pnl || p.unrealized_pl || 0,
    unrealized_pl_percent: p.pnl_percentage || p.unrealized_pl_percent || 0,
    cost_basis: (p.avg_price || p.avg_entry_price || 0) * p.quantity,
    asset_type: "stock",
    updated_at: p.updated_at || new Date().toISOString(),
  })) ?? [];

  const equityData = analytics?.equity_curve?.map((pt) => ({
    date: pt.date,
    value: pt.value,
  })) ?? Array.from({ length: 30 }, (_, i) => ({
    date: new Date(Date.now() - (30 - i) * 86400000).toISOString().split("T")[0],
    value: (firstPortfolio?.current_value ?? 100000) * (1 + (Math.random() - 0.5) * 0.02),
  }));

  const portfolioSummary = {
    totalInvested: firstPortfolio?.total_invested ?? analytics?.total_invested ?? 0,
    currentValue: firstPortfolio?.current_value ?? analytics?.current_value ?? 0,
    totalPnL: firstPortfolio?.pnl ?? analytics?.total_pnl ?? 0,
    totalPnLPercent: analytics?.total_pnl_percent ?? (
      firstPortfolio?.total_invested
        ? ((firstPortfolio.pnl / firstPortfolio.total_invested) * 100)
        : 0
    ),
    dayPnL: analytics?.day_pnl ?? 0,
    dayPnLPercent: analytics?.day_pnl_percent ?? 0,
  };

  const riskMetrics = [
    { label: "Sharpe Ratio", value: analytics?.sharpe_ratio?.toFixed(2) ?? "N/A", icon: Gauge, color: "text-buy", bg: "bg-buy/10" },
    { label: "Max Drawdown", value: analytics?.max_drawdown ? `-${analytics.max_drawdown.toFixed(1)}%` : "N/A", icon: ArrowDownToLine, color: "text-sell", bg: "bg-sell/10" },
    { label: "Volatility (30d)", value: analytics?.volatility ? `${analytics.volatility.toFixed(1)}%` : "N/A", icon: Activity, color: "text-yellow-500", bg: "bg-yellow-500/10" },
    { label: "Beta", value: analytics?.beta?.toFixed(2) ?? "N/A", icon: Shield, color: "text-accent_blue", bg: "bg-accent_blue/10" },
  ];

  if (isLoading) {
    return (
      <div className="space-y-6">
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
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <PortfolioCard
          title="Total Invested"
          value={formatCurrency(portfolioSummary.totalInvested)}
          icon={DollarSign}
          color="text-muted-foreground"
          bg="bg-muted"
        />
        <PortfolioCard
          title="Current Value"
          value={formatCurrency(portfolioSummary.currentValue)}
          change={`${formatPercent(portfolioSummary.totalPnLPercent)} overall`}
          isUp={portfolioSummary.totalPnL >= 0}
          icon={Wallet}
          color="text-accent_blue"
          bg="bg-accent_blue/10"
        />
        <PortfolioCard
          title="Total P&L"
          value={formatCurrency(portfolioSummary.totalPnL)}
          change={formatPercent(portfolioSummary.totalPnLPercent)}
          isUp={portfolioSummary.totalPnL >= 0}
          icon={TrendingUp}
          color="text-buy"
          bg="bg-buy/10"
        />
        <PortfolioCard
          title="Day P&L"
          value={formatCurrency(portfolioSummary.dayPnL)}
          change={formatPercent(portfolioSummary.dayPnLPercent)}
          isUp={portfolioSummary.dayPnL >= 0}
          icon={Activity}
          color="text-buy"
          bg="bg-buy/10"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 border-border/50">
          <CardHeader className="pb-3 pt-4 px-4 flex flex-row items-center justify-between">
            <CardTitle className="text-sm font-medium">Equity Curve</CardTitle>
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground">1Y</span>
              <span className="text-xs text-muted-foreground">6M</span>
              <span className="text-xs font-medium text-foreground bg-muted px-2 py-0.5 rounded">
                1M
              </span>
            </div>
          </CardHeader>
          <CardContent className="px-2 pb-3">
            <PnLChart data={equityData} height={300} />
          </CardContent>
        </Card>

        <Card className="border-border/50">
          <CardHeader className="pb-3 pt-4 px-4">
            <CardTitle className="text-sm font-medium">Risk Metrics</CardTitle>
          </CardHeader>
          <CardContent className="px-4 pb-3">
            <div className="space-y-4">
              {riskMetrics.map((metric) => (
                <div key={metric.label} className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <div
                      className={`h-8 w-8 rounded-full ${metric.bg} flex items-center justify-center`}
                    >
                      <metric.icon className={`h-4 w-4 ${metric.color}`} />
                    </div>
                    <span className="text-sm text-muted-foreground">
                      {metric.label}
                    </span>
                  </div>
                  <span className="text-sm font-semibold text-foreground">
                    {metric.value}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4 flex flex-row items-center justify-between">
          <CardTitle className="text-sm font-medium">Positions</CardTitle>
          <Dialog open={addDialogOpen} onOpenChange={setAddDialogOpen}>
            <DialogTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 gap-1">
                <Plus className="h-3.5 w-3.5" />
                <span className="text-xs">Add Position</span>
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-[425px]">
              <DialogHeader>
                <DialogTitle>Add Position</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Symbol</label>
                  <Input
                    placeholder="e.g. RELIANCE"
                    value={newPosition.symbol}
                    onChange={(e) =>
                      setNewPosition({ ...newPosition, symbol: e.target.value })
                    }
                    className="bg-muted/50"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Quantity</label>
                  <Input
                    type="number"
                    placeholder="e.g. 100"
                    value={newPosition.quantity}
                    onChange={(e) =>
                      setNewPosition({ ...newPosition, quantity: e.target.value })
                    }
                    className="bg-muted/50"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Entry Price</label>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="e.g. 2850.00"
                    value={newPosition.price}
                    onChange={(e) =>
                      setNewPosition({ ...newPosition, price: e.target.value })
                    }
                    className="bg-muted/50"
                  />
                </div>
                <Button className="w-full">
                  Add Position
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </CardHeader>
        <CardContent className="px-0 pb-3">
          <PositionsTable
            positions={positions}
            onClose={() => {}}
          />
        </CardContent>
      </Card>
    </div>
  );
}
