"use client";

import { useState, useMemo } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { cn, formatCurrency, formatNumber, formatPercent } from "@/lib/utils";
import { ArrowUpDown, XCircle } from "lucide-react";
import type { Position } from "@/types";

type SortKey = "symbol" | "quantity" | "avg_entry_price" | "current_price" | "unrealized_pl" | "unrealized_pl_percent";
type SortDir = "asc" | "desc";

interface ColumnDef {
  key?: SortKey;
  label: string;
  sortable?: boolean;
}

interface PositionsTableProps {
  positions: Position[];
  onClose?: (positionId: string) => void;
  loading?: boolean;
}

const columns: ColumnDef[] = [
  { key: "symbol", label: "Symbol", sortable: true },
  { key: "quantity", label: "Qty", sortable: true },
  { key: "avg_entry_price", label: "Avg Price", sortable: true },
  { key: "current_price", label: "LTP", sortable: true },
  { key: "unrealized_pl", label: "P&L", sortable: true },
  { key: "unrealized_pl_percent", label: "P&L %", sortable: true },
  { label: "Actions" },
];

export function PositionsTable({
  positions,
  onClose,
  loading = false,
}: PositionsTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("symbol");
  const [sortDir, setSortDir] = useState<SortDir>("asc");

  const sorted = useMemo(() => {
    return [...positions].sort((a, b) => {
      const aVal = a[sortKey];
      const bVal = b[sortKey];
      if (typeof aVal === "string") {
        return sortDir === "asc"
          ? aVal.localeCompare(bVal as string)
          : (bVal as string).localeCompare(aVal);
      }
      return sortDir === "asc"
        ? (aVal as number) - (bVal as number)
        : (bVal as number) - (aVal as number);
    });
  }, [positions, sortKey, sortDir]);

  const toggleSort = (key: SortKey) => {
    if (key === sortKey) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  if (loading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    );
  }

  if (positions.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
        <XCircle className="h-10 w-10 mb-2" />
        <p className="text-sm">No open positions</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            {columns.map((col) => (
              <TableHead
                key={col.label}
                className={cn(col.sortable && "cursor-pointer select-none")}
                onClick={() => col.sortable && col.key && toggleSort(col.key)}
              >
                <div className="flex items-center gap-1">
                  {col.label}
                  {col.sortable && col.key === sortKey && (
                    <ArrowUpDown className="h-3 w-3" />
                  )}
                </div>
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {sorted.map((position) => {
            const pl = position.unrealized_pl;
            const plPercent = position.unrealized_pl_percent;
            const isPLPositive = pl >= 0;
            return (
              <TableRow key={position.id}>
                <TableCell>
                  <div>
                    <span className="font-medium text-foreground">
                      {position.symbol}
                    </span>
                    <Badge
                      variant="outline"
                      className="ml-2 text-[10px] px-1.5 py-0"
                    >
                      {position.asset_type}
                    </Badge>
                  </div>
                </TableCell>
                <TableCell>{formatNumber(position.quantity, 0)}</TableCell>
                <TableCell>{formatCurrency(position.avg_entry_price)}</TableCell>
                <TableCell className="font-medium">
                  {formatCurrency(position.current_price)}
                </TableCell>
                <TableCell>
                  <span
                    className={cn(
                      "font-medium",
                      isPLPositive ? "text-buy" : "text-sell"
                    )}
                  >
                    {isPLPositive ? "+" : ""}
                    {formatCurrency(pl)}
                  </span>
                </TableCell>
                <TableCell>
                  <Badge
                    variant={isPLPositive ? "buy" : "sell"}
                    className="text-[10px]"
                  >
                    {isPLPositive ? "+" : ""}
                    {plPercent.toFixed(2)}%
                  </Badge>
                </TableCell>
                <TableCell>
                  {onClose && (
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-7 text-xs text-muted-foreground hover:text-sell"
                      onClick={() => onClose(position.id)}
                    >
                      Close
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}
