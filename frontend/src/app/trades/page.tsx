"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";
import { PortfolioCard } from "@/components/portfolio/PortfolioCard";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  PieChart,
  Pie,
  Legend,
} from "recharts";
import {
  Plus,
  TrendingUp,
  Search,
} from "lucide-react";
import { cn, formatCurrency, formatDate } from "@/lib/utils";
import { useTrades, useTradeAnalytics } from "@/hooks/useTrades";
import { usePortfolios } from "@/hooks/usePortfolio";
import type { Trade } from "@/types";

export default function TradesPage() {
  const { data: tradesData, isLoading } = useTrades();
  const { data: analytics } = useTradeAnalytics();
  const { data: portfolios } = usePortfolios();
  const trades = tradesData?.trades ?? [];
  const [dialogOpen, setDialogOpen] = useState(false);
  const [filterSide, setFilterSide] = useState("all");
  const [searchSymbol, setSearchSymbol] = useState("");
  const [newTrade, setNewTrade] = useState({
    symbol: "",
    side: "BUY" as "BUY" | "SELL",
    quantity: "",
    price: "",
    notes: "",
  });

  const firstPortfolioId = Array.isArray(portfolios) && portfolios.length > 0 ? portfolios[0].id : null;

  const filtered = trades.filter((t: Trade) => {
    if (filterSide !== "all") {
      const side = filterSide.toUpperCase();
      if (t.trade_type !== side) return false;
    }
    if (searchSymbol && !t.symbol.toLowerCase().includes(searchSymbol.toLowerCase())) return false;
    return true;
  });

  const stats = {
    totalTrades: analytics?.total_trades ?? trades.length,
    winRate: analytics?.win_rate ?? 0,
    avgReturn: analytics?.avg_return ?? 0,
    profitFactor: analytics?.profit_factor ?? 0,
  };

  const pnlByMonth: { month: string; pnl: number }[] = (() => {
    const grouped: Record<string, number> = {};
    for (const t of trades) {
      const d = new Date(t.trade_date);
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
      const signedQty = t.trade_type === "BUY" ? -1 : 1;
      grouped[key] = (grouped[key] || 0) + signedQty * t.quantity * t.price;
    }
    return Object.entries(grouped)
      .map(([month, pnl]) => ({ month, pnl }))
      .sort((a, b) => a.month.localeCompare(b.month));
  })();
  const winLossData = [
    { name: "Wins", value: analytics?.winning_trades ?? 0, color: "#22c55e" },
    { name: "Losses", value: analytics?.losing_trades ?? 0, color: "#ef4444" },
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
          title="Total Trades"
          value={String(stats.totalTrades)}
          icon={TrendingUp}
          color="text-accent_blue"
          bg="bg-accent_blue/10"
        />
        <PortfolioCard
          title="Win Rate"
          value={`${stats.winRate.toFixed(1)}%`}
          change={analytics ? `${(stats.winRate - 50).toFixed(1)}% vs benchmark` : ""}
          isUp={stats.winRate >= 50}
          color="text-buy"
          bg="bg-buy/10"
        />
        <PortfolioCard
          title="Avg Return"
          value={`${(stats.avgReturn * 100).toFixed(2)}%`}
          change={stats.avgReturn > 0 ? "Above benchmark" : "Below benchmark"}
          isUp={stats.avgReturn > 0}
          color="text-buy"
          bg="bg-buy/10"
        />
        <PortfolioCard
          title="Profit Factor"
          value={String(stats.profitFactor.toFixed(2))}
          change={stats.profitFactor > 1 ? "Healthy ratio" : "Unhealthy ratio"}
          isUp={stats.profitFactor > 1}
          color="text-buy"
          bg="bg-buy/10"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="border-border/50">
          <CardHeader className="pb-3 pt-4 px-4">
            <CardTitle className="text-sm font-medium">Monthly P&L</CardTitle>
          </CardHeader>
          <CardContent className="px-2 pb-3">
            <div className="h-[250px] flex items-center justify-center text-muted-foreground text-sm">
              {pnlByMonth.length === 0 ? "No monthly data available" : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={pnlByMonth}>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                    <XAxis dataKey="month" tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }} tickLine={false} axisLine={false} />
                    <YAxis tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }} tickLine={false} axisLine={false} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                    <Tooltip
                      content={({ active, payload }) =>
                        active && payload?.length ? (
                          <div className="rounded-lg border border-border bg-popover px-3 py-2">
                            <p className="text-xs text-muted-foreground">{payload[0].payload.month}</p>
                            <p className={cn("text-sm font-semibold", (payload[0].value as number) >= 0 ? "text-buy" : "text-sell")}>
                              {formatCurrency(payload[0].value as number)}
                            </p>
                          </div>
                        ) : null
                      }
                    />
                    <Bar dataKey="pnl" radius={[4, 4, 0, 0]}>
                      {pnlByMonth.map((entry, idx) => (
                        <Cell key={idx} fill={entry.pnl >= 0 ? "#22c55e" : "#ef4444"} fillOpacity={0.8} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </CardContent>
        </Card>

        <Card className="border-border/50">
          <CardHeader className="pb-3 pt-4 px-4">
            <CardTitle className="text-sm font-medium">Win / Loss Distribution</CardTitle>
          </CardHeader>
          <CardContent className="px-2 pb-3 flex items-center justify-center">
            <div className="h-[250px]">
              {winLossData[0].value === 0 && winLossData[1].value === 0 ? (
                <div className="flex items-center justify-center h-full text-muted-foreground text-sm">
                  No trade data
                </div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={winLossData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={90}
                      paddingAngle={4}
                      dataKey="value"
                    >
                      {winLossData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      content={({ active, payload }) =>
                        active && payload?.length ? (
                          <div className="rounded-lg border border-border bg-popover px-3 py-2">
                            <p className="text-xs text-muted-foreground">{payload[0].name}</p>
                            <p className="text-sm font-semibold text-foreground">{payload[0].value} trades</p>
                          </div>
                        ) : null
                      }
                    />
                    <Legend
                      formatter={(value) => (
                        <span className="text-xs text-muted-foreground">{value}</span>
                      )}
                    />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <CardTitle className="text-sm font-medium">Trade History</CardTitle>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
                <Input
                  placeholder="Search symbol..."
                  value={searchSymbol}
                  onChange={(e) => setSearchSymbol(e.target.value)}
                  className="pl-8 h-8 w-36 text-xs bg-muted/50"
                />
              </div>
              <Select value={filterSide} onValueChange={setFilterSide}>
                <SelectTrigger className="h-8 w-24 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  <SelectItem value="BUY">Buy</SelectItem>
                  <SelectItem value="SELL">Sell</SelectItem>
                </SelectContent>
              </Select>
              <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
                <DialogTrigger asChild>
                  <Button variant="ghost" size="sm" className="h-8 gap-1">
                    <Plus className="h-3.5 w-3.5" />
                    <span className="text-xs">Log Trade</span>
                  </Button>
                </DialogTrigger>
                <DialogContent className="sm:max-w-[425px]">
                  <DialogHeader>
                    <DialogTitle>Log New Trade</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 py-2">
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Symbol</label>
                      <Input
                        placeholder="e.g. RELIANCE"
                        value={newTrade.symbol}
                        onChange={(e) => setNewTrade({ ...newTrade, symbol: e.target.value })}
                        className="bg-muted/50"
                      />
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Side</label>
                      <Select
                        value={newTrade.side}
                        onValueChange={(v: "BUY" | "SELL") => setNewTrade({ ...newTrade, side: v })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="BUY">Buy</SelectItem>
                          <SelectItem value="SELL">Sell</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div className="space-y-2">
                        <label className="text-sm font-medium">Quantity</label>
                        <Input
                          type="number"
                          placeholder="100"
                          value={newTrade.quantity}
                          onChange={(e) => setNewTrade({ ...newTrade, quantity: e.target.value })}
                          className="bg-muted/50"
                        />
                      </div>
                      <div className="space-y-2">
                        <label className="text-sm font-medium">Price</label>
                        <Input
                          type="number"
                          step="0.01"
                          placeholder="2850.00"
                          value={newTrade.price}
                          onChange={(e) => setNewTrade({ ...newTrade, price: e.target.value })}
                          className="bg-muted/50"
                        />
                      </div>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Notes</label>
                      <Input
                        placeholder="Optional notes..."
                        value={newTrade.notes}
                        onChange={(e) => setNewTrade({ ...newTrade, notes: e.target.value })}
                        className="bg-muted/50"
                      />
                    </div>
                    <Button className="w-full">
                      Log Trade
                    </Button>
                  </div>
                </DialogContent>
              </Dialog>
            </div>
          </div>
        </CardHeader>
        <CardContent className="px-0 pb-3">
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Symbol</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Qty</TableHead>
                  <TableHead>Price</TableHead>
                  <TableHead>Fees</TableHead>
                  <TableHead>Total</TableHead>
                  <TableHead>Notes</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filtered.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={8} className="text-center text-muted-foreground py-8">
                      No trades found
                    </TableCell>
                  </TableRow>
                ) : (
                  filtered.map((trade: Trade) => (
                    <TableRow key={trade.id}>
                      <TableCell className="text-muted-foreground text-xs whitespace-nowrap">
                        {formatDate(trade.trade_date, "short")}
                      </TableCell>
                      <TableCell className="font-medium text-foreground">
                        {trade.symbol}
                      </TableCell>
                      <TableCell>
                        <Badge variant={trade.trade_type === "BUY" ? "buy" : "sell"} className="uppercase text-[10px]">
                          {trade.trade_type === "BUY" ? "buy" : "sell"}
                        </Badge>
                      </TableCell>
                      <TableCell>{trade.quantity}</TableCell>
                      <TableCell>{formatCurrency(trade.price)}</TableCell>
                      <TableCell className="text-muted-foreground text-xs">
                        {trade.fees ? formatCurrency(trade.fees) : "-"}
                      </TableCell>
                      <TableCell className="font-medium">{formatCurrency(trade.total)}</TableCell>
                      <TableCell className="text-muted-foreground text-xs max-w-[120px] truncate">
                        {trade.notes || "-"}
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
