"use client";

import { useMemo, useCallback } from "react";
import {
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ComposedChart,
  Line,
  Cell,
} from "recharts";
import { cn, formatCurrency, formatNumber } from "@/lib/utils";

interface CandleData {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface CandlestickChartProps {
  data: CandleData[];
  height?: number;
  showVolume?: boolean;
  emaPeriods?: number[];
  smaPeriods?: number[];
}

function CandleShape(props: any) {
  const { x, width, payload } = props;
  if (!payload || !width || width < 1) return null;
  const { open, close, high, low } = payload;
  const isUp = close >= open;
  const color = isUp ? "#22c55e" : "#ef4444";
  const range = high - low;
  if (range <= 0) return null;
  const barHeight = props.height;
  const barTop = props.y;
  const scale = barHeight / range;
  const candleTop = barTop + (high - Math.max(open, close)) * scale;
  const candleBottom = barTop + (high - Math.min(open, close)) * scale;
  const candleH = Math.max(candleBottom - candleTop, 1);
  const wickTop = barTop;
  const wickBottom = barTop + barHeight;
  return (
    <g>
      <line
        x1={x + width / 2}
        y1={wickTop}
        x2={x + width / 2}
        y2={wickBottom}
        stroke={color}
        strokeWidth={1}
      />
      <rect
        x={x + width * 0.15}
        y={candleTop}
        width={width * 0.7}
        height={candleH}
        fill={color}
        rx={1}
      />
    </g>
  );
}

function CustomTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: { payload: CandleData }[];
}) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  const isUp = d.close >= d.open;
  return (
    <div className="rounded-lg border border-border bg-popover px-3 py-2 shadow-sm space-y-1">
      <p className="text-xs text-muted-foreground">{d.timestamp}</p>
      <div className="grid grid-cols-2 gap-x-4 gap-y-0.5 text-xs">
        <span className="text-muted-foreground">Open:</span>
        <span className="text-foreground font-medium text-right">{formatCurrency(d.open)}</span>
        <span className="text-muted-foreground">High:</span>
        <span className="text-foreground font-medium text-right">{formatCurrency(d.high)}</span>
        <span className="text-muted-foreground">Low:</span>
        <span className="text-foreground font-medium text-right">{formatCurrency(d.low)}</span>
        <span className="text-muted-foreground">Close:</span>
        <span className={cn("font-medium text-right", isUp ? "text-buy" : "text-sell")}>
          {formatCurrency(d.close)}
        </span>
        <span className="text-muted-foreground">Volume:</span>
        <span className="text-foreground font-medium text-right">{formatNumber(d.volume, 0)}</span>
      </div>
    </div>
  );
}

function calculateSMA(data: CandleData[], period: number): (number | null)[] {
  return data.map((_, idx) => {
    if (idx < period - 1) return null;
    const slice = data.slice(idx - period + 1, idx + 1);
    return slice.reduce((sum, d) => sum + d.close, 0) / period;
  });
}

function calculateEMA(data: CandleData[], period: number): number[] {
  const multiplier = 2 / (period + 1);
  const result: number[] = [];
  let ema = data[0]?.close || 0;
  data.forEach((d, idx) => {
    if (idx === 0) {
      result.push(ema);
    } else {
      ema = (d.close - ema) * multiplier + ema;
      result.push(ema);
    }
  });
  return result;
}

export function CandlestickChart({
  data,
  height = 400,
  showVolume = true,
  emaPeriods = [9, 21],
  smaPeriods = [50],
}: CandlestickChartProps) {
  const chartData = useMemo(() => {
    const sma50 = calculateSMA(data, 50);
    const ema9 = calculateEMA(data, 9);
    const ema21 = calculateEMA(data, 21);
    return data.map((d, idx) => ({
      ...d,
      sma50: sma50[idx],
      ema9: ema9[idx],
      ema21: ema21[idx],
    }));
  }, [data]);

  const renderCandleShape = useCallback((props: any) => <CandleShape {...props} />, []);

  return (
    <div style={{ height }} className="w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart
          data={chartData}
          margin={{ top: 5, right: 5, left: 5, bottom: 0 }}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="hsl(var(--border))"
            vertical={false}
          />
          <XAxis
            dataKey="timestamp"
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => {
              const d = new Date(v);
              return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
            }}
          />
          <YAxis
            yAxisId="price"
            domain={["dataMin - 100", "dataMax + 100"]}
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => formatCurrency(v)}
            orientation="right"
          />
          {showVolume && (
            <YAxis
              yAxisId="volume"
              domain={[0, "auto"]}
              tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v) => `${(v / 1000000).toFixed(0)}M`}
              orientation="left"
            />
          )}
          <Tooltip content={<CustomTooltip />} />

          <Bar
            yAxisId="volume"
            dataKey="volume"
            fillOpacity={0.3}
            radius={[2, 2, 0, 0]}
          >
            {chartData.map((entry, idx) => (
              <Cell
                key={idx}
                fill={entry.close >= entry.open ? "#22c55e" : "#ef4444"}
                fillOpacity={0.3}
              />
            ))}
          </Bar>

          <Bar
            yAxisId="price"
            dataKey="high"
            shape={renderCandleShape}
            isAnimationActive={false}
          >
            {chartData.map((entry, idx) => (
              <Cell key={idx} fill="transparent" />
            ))}
          </Bar>

          {smaPeriods.includes(50) && (
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="sma50"
              stroke="#f59e0b"
              strokeWidth={1.5}
              dot={false}
              connectNulls
            />
          )}
          {emaPeriods.includes(9) && (
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ema9"
              stroke="#3b82f6"
              strokeWidth={1.5}
              dot={false}
            />
          )}
          {emaPeriods.includes(21) && (
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ema21"
              stroke="#8b5cf6"
              strokeWidth={1.5}
              dot={false}
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

export function generateMockCandles(count: number = 60): CandleData[] {
  let price = 23500;
  const data: CandleData[] = [];
  for (let i = 0; i < count; i++) {
    const change = (Math.random() - 0.48) * 200;
    const open = price;
    const close = price + change;
    const high = Math.max(open, close) + Math.random() * 100;
    const low = Math.min(open, close) - Math.random() * 100;
    const volume = Math.floor(5000000 + Math.random() * 15000000);
    const d = new Date();
    d.setDate(d.getDate() - (count - i));
    data.push({
      timestamp: d.toISOString().split("T")[0],
      open,
      high,
      low,
      close,
      volume,
    });
    price = close;
  }
  return data;
}
