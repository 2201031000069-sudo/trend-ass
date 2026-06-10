"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import type { LucideIcon } from "lucide-react";

interface PortfolioCardProps {
  title: string;
  value: string;
  change?: string;
  isUp?: boolean;
  icon?: LucideIcon;
  color?: string;
  bg?: string;
  loading?: boolean;
}

export function PortfolioCard({
  title,
  value,
  change,
  isUp,
  icon: Icon,
  color = "text-muted-foreground",
  bg = "bg-muted",
  loading = false,
}: PortfolioCardProps) {
  if (loading) {
    return (
      <Card className="border-border/50">
        <CardHeader className="pb-2 pt-4 px-4">
          <Skeleton className="h-4 w-24" />
        </CardHeader>
        <CardContent className="px-4 pb-4">
          <Skeleton className="h-7 w-32 mb-2" />
          <Skeleton className="h-4 w-20" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-border/50 group hover:border-border/80 transition-colors">
      <CardHeader className="pb-2 pt-4 px-4 flex flex-row items-center justify-between">
        <CardTitle className="text-xs font-medium text-muted-foreground">
          {title}
        </CardTitle>
        {Icon && (
          <div
            className={`h-8 w-8 rounded-full ${bg} flex items-center justify-center`}
          >
            <Icon className={`h-4 w-4 ${color}`} />
          </div>
        )}
      </CardHeader>
      <CardContent className="px-4 pb-4">
        <div className="text-xl font-bold text-foreground transition-all">
          {value}
        </div>
        {change !== undefined && (
          <div
            className={cn(
              "flex items-center gap-1 text-xs font-medium mt-1",
              isUp === true && "text-buy",
              isUp === false && "text-sell",
              isUp === undefined && "text-muted-foreground"
            )}
          >
            {isUp === true && <TrendingUp className="h-3 w-3" />}
            {isUp === false && <TrendingDown className="h-3 w-3" />}
            {isUp === undefined && <Minus className="h-3 w-3" />}
            {change}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
