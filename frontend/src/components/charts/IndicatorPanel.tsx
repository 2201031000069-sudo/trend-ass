"use client";

import { useState } from "react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Cell,
} from "recharts";
import { cn, formatCurrency } from "@/lib/utils";
import { Activity, TrendingUp, Gauge, Layers } from "lucide-react";
import { useIndicators } from "@/hooks/useMarket";
import type { IndicatorValues } from "@/types";

interface IndicatorPanelProps {
  loading?: boolean;
  symbol?: string;
}

function prepareRSIData(values?: IndicatorValues) {
  if (!values?.rsi) return [];
  const d = new Date();
  return [
    { date: d.toISOString().split("T")[0], value: values.rsi },
  ];
}

function prepareMACDData(values?: IndicatorValues) {
  if (!values?.macd) return [];
  const d = new Date();
  return [
    {
      date: d.toISOString().split("T")[0],
      macd: values.macd.macd_line,
      signal: values.macd.signal_line,
      histogram: values.macd.histogram,
    },
  ];
}

function prepareBBData(values?: IndicatorValues) {
  if (!values?.bb || !values?.sma) return [];
  const d = new Date();
  return [
    {
      date: d.toISOString().split("T")[0],
      price: values.sma[values.sma.length - 1] || values.bb.middle,
      upper: values.bb.upper,
      middle: values.bb.middle,
      lower: values.bb.lower,
    },
  ];
}

function RSIGauge({ value, loading }: { value?: number; loading?: boolean }) {
  if (loading) {
    return (
      <div className="space-y-2 mb-3">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-2 w-full" />
      </div>
    );
  }
  const v = value ?? 50;
  const getColor = () => {
    if (v >= 70) return "#ef4444";
    if (v <= 30) return "#22c55e";
    return "#f59e0b";
  };
  const getLabel = () => {
    if (v >= 70) return "Overbought";
    if (v <= 30) return "Oversold";
    return "Neutral";
  };

  return (
    <div className="flex items-center gap-4 mb-3">
      <div className="flex-1">
        <div className="flex items-center justify-between mb-1">
          <span className="text-xs text-muted-foreground">RSI Value</span>
          <span className="text-sm font-bold" style={{ color: getColor() }}>
            {v.toFixed(1)}
          </span>
        </div>
        <div className="h-2 rounded-full bg-gradient-to-r from-buy via-yellow-500 to-sell relative overflow-hidden">
          <div
            className="absolute top-0 bottom-0 w-1 bg-white rounded-full transition-all duration-500"
            style={{ left: `${((v - 10) / 80) * 100}%` }}
          />
        </div>
        <div className="flex justify-between text-[10px] text-muted-foreground mt-0.5">
          <span>Oversold (30)</span>
          <span>Overbought (70)</span>
        </div>
      </div>
      <span
        className={cn(
          "text-xs font-medium px-2 py-0.5 rounded",
          v >= 70 && "bg-sell/10 text-sell",
          v <= 30 && "bg-buy/10 text-buy",
          v > 30 && v < 70 && "bg-yellow-500/10 text-yellow-500"
        )}
      >
        {getLabel()}
      </span>
    </div>
  );
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: { name: string; value: number; color?: string }[];
  label?: string;
  valuePrefix?: string;
}

function CustomTooltip({
  active,
  payload,
  label,
  valuePrefix = "",
}: CustomTooltipProps) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-border bg-popover px-3 py-2 shadow-sm">
      <p className="text-xs text-muted-foreground mb-1">{label}</p>
      {payload.map((p, i) => (
        <p key={i} className="text-xs" style={{ color: p.color || "var(--foreground)" }}>
          {p.name}: {valuePrefix}{p.value?.toFixed(2)}
        </p>
      ))}
    </div>
  );
}

export function IndicatorPanel({ loading = false, symbol = "RELIANCE" }: IndicatorPanelProps) {
  const { data: indicators, isLoading } = useIndicators(symbol);
  const rsiData = prepareRSIData(indicators);
  const macdData = prepareMACDData(indicators);
  const bbData = prepareBBData(indicators);
  const currentRSI = indicators?.rsi ?? 50;

  if (loading || isLoading) {
    return (
      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4">
          <Skeleton className="h-4 w-32" />
        </CardHeader>
        <CardContent className="px-4 pb-3">
          <Skeleton className="h-[300px] w-full" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-border/50">
      <CardHeader className="pb-3 pt-4 px-4">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Activity className="h-4 w-4 text-muted-foreground" />
          Technical Indicators
          {symbol && (
            <span className="text-xs text-muted-foreground font-normal">- {symbol}</span>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="px-2 pb-3">
        <Tabs defaultValue="rsi">
          <TabsList className="w-full bg-muted/50 mb-3">
            <TabsTrigger value="rsi" className="flex-1 text-xs">
              <Gauge className="h-3 w-3 mr-1" />
              RSI
            </TabsTrigger>
            <TabsTrigger value="macd" className="flex-1 text-xs">
              <TrendingUp className="h-3 w-3 mr-1" />
              MACD
            </TabsTrigger>
            <TabsTrigger value="bb" className="flex-1 text-xs">
              <Layers className="h-3 w-3 mr-1" />
              Bollinger Bands
            </TabsTrigger>
          </TabsList>

          <TabsContent value="rsi" className="mt-0">
            <RSIGauge value={currentRSI} />
            <div className="h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={rsiData.length ? rsiData : [{ date: "-", value: 50 }]} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis domain={[0, 100]} tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }} tickLine={false} axisLine={false} />
                  <ReferenceLine y={70} stroke="#ef4444" strokeDasharray="4 4" strokeOpacity={0.5} />
                  <ReferenceLine y={30} stroke="#22c55e" strokeDasharray="4 4" strokeOpacity={0.5} />
                  <Tooltip content={<CustomTooltip />} />
                  <Line
                    type="monotone"
                    dataKey="value"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </TabsContent>

          <TabsContent value="macd" className="mt-0">
            <div className="h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={macdData.length ? macdData : [{ date: "-", macd: 0, signal: 0, histogram: 0 }]} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }} tickLine={false} axisLine={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <ReferenceLine y={0} stroke="hsl(var(--border))" />
                  <Bar dataKey="histogram" radius={[2, 2, 0, 0]}>
                    {[0].map((_, idx) => (
                      <Cell
                        key={idx}
                        fill={(macdData[0]?.histogram ?? 0) >= 0 ? "#22c55e" : "#ef4444"}
                        fillOpacity={0.7}
                      />
                    ))}
                  </Bar>
                  <Line type="monotone" dataKey="macd" stroke="#3b82f6" strokeWidth={1.5} dot={false} />
                  <Line type="monotone" dataKey="signal" stroke="#f59e0b" strokeWidth={1.5} dot={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="flex items-center justify-center gap-4 mt-2 text-[10px] text-muted-foreground">
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-accent_blue" />
                MACD
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-yellow-500" />
                Signal
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-buy" />
                Bullish
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-sell" />
                Bearish
              </span>
            </div>
          </TabsContent>

          <TabsContent value="bb" className="mt-0">
            <div className="h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={bbData.length ? bbData : [{ date: "-", upper: 0, middle: 0, lower: 0, price: 0 }]} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                  <XAxis
                    dataKey="date"
                    tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(v) => formatCurrency(v)}
                    domain={["auto", "auto"]}
                  />
                  <Tooltip content={<CustomTooltip />} />
                  <Line type="monotone" dataKey="upper" stroke="#ef4444" strokeWidth={1} strokeDasharray="4 4" dot={false} opacity={0.7} />
                  <Line type="monotone" dataKey="middle" stroke="#f59e0b" strokeWidth={1.5} dot={false} />
                  <Line type="monotone" dataKey="lower" stroke="#22c55e" strokeWidth={1} strokeDasharray="4 4" dot={false} opacity={0.7} />
                  <Line type="monotone" dataKey="price" stroke="#3b82f6" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <div className="flex items-center justify-center gap-4 mt-2 text-[10px] text-muted-foreground">
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-accent_blue" />
                Price
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-yellow-500" />
                Middle (SMA)
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-sell" />
                Upper Band
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-buy" />
                Lower Band
              </span>
            </div>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}
