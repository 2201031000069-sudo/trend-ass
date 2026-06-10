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
import { Switch } from "@/components/ui/switch";
import { Skeleton } from "@/components/ui/skeleton";
import { Bell, Plus, Trash2, BellOff } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAlerts, useCreateAlert, useToggleAlert, useDeleteAlert } from "@/hooks/useAlerts";
import type { Alert } from "@/types";

export function AlertManager() {
  const { data: alerts, isLoading } = useAlerts();
  const createAlert = useCreateAlert();
  const toggleAlert = useToggleAlert();
  const deleteAlert = useDeleteAlert();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [newAlert, setNewAlert] = useState<{
    symbol: string;
    field: "price" | "change" | "volume";
    operator: "above" | "below";
    value: string;
  }>({
    symbol: "",
    field: "price",
    operator: "above",
    value: "",
  });

  const handleToggle = (id: string) => {
    toggleAlert.mutate(id);
  };

  const handleDelete = (id: string) => {
    deleteAlert.mutate(id);
  };

  const handleCreate = () => {
    if (!newAlert.symbol || !newAlert.value) return;
    createAlert.mutate({
      symbol: newAlert.symbol.toUpperCase(),
      name: `${newAlert.symbol.toUpperCase()} ${newAlert.operator} ${newAlert.value}`,
      condition: {
        field: newAlert.field,
        operator: newAlert.operator,
        value: Number(newAlert.value),
      },
    });
    setDialogOpen(false);
    setNewAlert({ symbol: "", field: "price", operator: "above", value: "" });
  };

  return (
    <Card className="border-border/50">
      <CardHeader className="pb-3 pt-4 px-4 flex flex-row items-center justify-between">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Bell className="h-4 w-4 text-muted-foreground" />
          Active Alerts
        </CardTitle>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button variant="ghost" size="sm" className="h-8 gap-1">
              <Plus className="h-3.5 w-3.5" />
              <span className="text-xs">Create</span>
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[425px]">
            <DialogHeader>
              <DialogTitle>Create Alert</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 py-2">
              <div className="space-y-2">
                <label className="text-sm font-medium">Symbol</label>
                <Input
                  placeholder="e.g. RELIANCE"
                  value={newAlert.symbol}
                  onChange={(e) =>
                    setNewAlert({ ...newAlert, symbol: e.target.value })
                  }
                  className="bg-muted/50"
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Condition Field</label>
                <Select
                  value={newAlert.field}
                  onValueChange={(v: "price" | "change" | "volume") =>
                    setNewAlert({ ...newAlert, field: v })
                  }
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="price">Price</SelectItem>
                    <SelectItem value="change">Change %</SelectItem>
                    <SelectItem value="volume">Volume</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Operator</label>
                <Select
                  value={newAlert.operator}
                  onValueChange={(v: "above" | "below") =>
                    setNewAlert({ ...newAlert, operator: v })
                  }
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="above">Above</SelectItem>
                    <SelectItem value="below">Below</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Value</label>
                <Input
                  type="number"
                  placeholder="e.g. 3000"
                  value={newAlert.value}
                  onChange={(e) =>
                    setNewAlert({ ...newAlert, value: e.target.value })
                  }
                  className="bg-muted/50"
                />
              </div>
              <Button className="w-full" onClick={handleCreate}>
                Create Alert
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </CardHeader>
      <CardContent className="px-4 pb-3">
        {isLoading ? (
          <div className="space-y-2">
            {Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full rounded-lg" />
            ))}
          </div>
        ) : !alerts || alerts.length === 0 ? (
          <div className="flex flex-col items-center py-6 text-muted-foreground">
            <BellOff className="h-8 w-8 mb-2" />
            <p className="text-sm">No alerts created</p>
          </div>
        ) : (
          <div className="space-y-2">
            {(Array.isArray(alerts) ? alerts : []).map((alert: Alert) => (
              <div
                key={alert.id}
                className={cn(
                  "flex items-center justify-between p-2.5 rounded-lg border border-border/50 transition-colors",
                  alert.is_active
                    ? "bg-muted/30"
                    : "bg-muted/10 opacity-60"
                )}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <div
                    className={cn(
                      "h-2 w-2 rounded-full shrink-0",
                      alert.is_active ? "bg-buy" : "bg-muted-foreground"
                    )}
                  />
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-foreground">
                        {alert.symbol}
                      </span>
                      <Badge
                        variant={
                          alert.condition.operator === "above"
                            ? "buy"
                            : "sell"
                        }
                        className="text-[10px] px-1.5 py-0"
                      >
                        {alert.condition.operator === "above" ? ">" : "<"}{" "}
                        {alert.condition.value}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground truncate mt-0.5">
                      {alert.condition.field} alert
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <Switch
                    checked={alert.is_active}
                    onCheckedChange={() => handleToggle(alert.id)}
                    className="scale-75"
                  />
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7 text-muted-foreground hover:text-sell"
                    onClick={() => handleDelete(alert.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
