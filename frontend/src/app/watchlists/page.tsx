"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { Star, Plus, Trash2, BarChart3 } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { formatCurrency, formatNumber } from "@/lib/utils";
import { useWatchlists, useCreateWatchlist, useDeleteWatchlist, useAddWatchlistItem, useRemoveWatchlistItem } from "@/hooks/useWatchlist";
import { useQuote } from "@/hooks/useMarket";
import type { Watchlist, Quote } from "@/types";

function WatchlistQuote({ symbol }: { symbol: string }) {
  const { data: quote, isLoading } = useQuote(symbol);

  if (isLoading) {
    return (
      <TableRow>
        <TableCell><Skeleton className="h-4 w-20" /></TableCell>
        <TableCell><Skeleton className="h-4 w-32" /></TableCell>
        <TableCell><Skeleton className="h-4 w-16" /></TableCell>
        <TableCell><Skeleton className="h-4 w-12" /></TableCell>
        <TableCell><Skeleton className="h-4 w-12" /></TableCell>
        <TableCell><Skeleton className="h-4 w-16" /></TableCell>
        <TableCell></TableCell>
      </TableRow>
    );
  }

  if (!quote) {
    return (
      <TableRow>
        <TableCell className="font-medium text-foreground">{symbol}</TableCell>
        <TableCell className="text-muted-foreground text-xs">{symbol}</TableCell>
        <TableCell className="font-medium">-</TableCell>
        <TableCell>-</TableCell>
        <TableCell>-</TableCell>
        <TableCell className="text-muted-foreground text-xs">-</TableCell>
        <TableCell></TableCell>
      </TableRow>
    );
  }

  return <WatchlistQuoteRow quote={quote as Quote} symbol={symbol} />;
}

function WatchlistQuoteRow({ quote, symbol }: { quote: Quote; symbol: string }) {
  const isUp = quote.change >= 0;
  return (
    <TableRow>
      <TableCell className="font-medium text-foreground">{symbol}</TableCell>
      <TableCell className="text-muted-foreground text-xs max-w-[200px] truncate">
        {quote.name || symbol}
      </TableCell>
      <TableCell className="font-medium">{formatCurrency(quote.price)}</TableCell>
      <TableCell>
        <span className={cn("font-medium", isUp ? "text-buy" : "text-sell")}>
          {isUp ? "+" : ""}{quote.change.toFixed(2)}
        </span>
      </TableCell>
      <TableCell>
        <Badge variant={isUp ? "buy" : "sell"} className="text-[10px]">
          {isUp ? "+" : ""}{quote.change_percent.toFixed(2)}%
        </Badge>
      </TableCell>
      <TableCell className="text-muted-foreground text-xs">
        {formatNumber(quote.volume, 0)}
      </TableCell>
    </TableRow>
  );
}

export default function WatchlistsPage() {
  const { data: apiWatchlists, isLoading } = useWatchlists();
  const createWatchlist = useCreateWatchlist();
  const deleteWatchlist = useDeleteWatchlist();
  const addItem = useAddWatchlistItem();
  const removeItem = useRemoveWatchlistItem();

  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [activeTab, setActiveTab] = useState("");
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [addSymbolDialogOpen, setAddSymbolDialogOpen] = useState(false);
  const [newListName, setNewListName] = useState("");
  const [newSymbol, setNewSymbol] = useState("");

  useEffect(() => {
    if (apiWatchlists && Array.isArray(apiWatchlists)) {
      setWatchlists(apiWatchlists);
      if (!activeTab && apiWatchlists.length > 0) {
        setActiveTab(apiWatchlists[0].id);
      }
    }
  }, [apiWatchlists, activeTab]);

  const activeWatchlist = watchlists.find((w) => w.id === activeTab) || watchlists[0];

  const handleCreateWatchlist = () => {
    if (!newListName.trim()) return;
    createWatchlist.mutate({ name: newListName }, {
      onSuccess: () => {
        setCreateDialogOpen(false);
        setNewListName("");
      },
    });
  };

  const handleDeleteWatchlist = (id: string) => {
    deleteWatchlist.mutate(id);
    if (activeTab === id) {
      const remaining = watchlists.filter((w) => w.id !== id);
      setActiveTab(remaining[0]?.id || "");
    }
  };

  const handleAddSymbol = () => {
    if (!newSymbol.trim() || !activeWatchlist) return;
    const sym = newSymbol.toUpperCase();
    if (activeWatchlist.items?.some((i) => i.symbol === sym)) return;
    addItem.mutate({ watchlistId: activeWatchlist.id, symbol: sym });
    setAddSymbolDialogOpen(false);
    setNewSymbol("");
  };

  const handleRemoveSymbol = (symbol: string) => {
    const item = activeWatchlist?.items?.find((i) => i.symbol === symbol);
    if (item) {
      removeItem.mutate({ watchlistId: activeWatchlist.id, itemId: item.symbol });
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Card className="border-border/50">
          <CardHeader className="pb-3 pt-4 px-4">
            <Skeleton className="h-5 w-32" />
          </CardHeader>
          <CardContent className="px-4 pb-3">
            <Skeleton className="h-8 w-full mb-2" />
            <Skeleton className="h-8 w-full mb-2" />
            <Skeleton className="h-8 w-full" />
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4 flex flex-row items-center justify-between">
          <div className="flex items-center gap-2">
            <Star className="h-5 w-5 text-yellow-500" />
            <CardTitle className="text-sm font-medium">Watchlists</CardTitle>
          </div>
          <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 gap-1">
                <Plus className="h-3.5 w-3.5" />
                <span className="text-xs">New List</span>
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-[400px]">
              <DialogHeader>
                <DialogTitle>Create Watchlist</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">List Name</label>
                  <Input
                    placeholder="e.g. Tech Stocks"
                    value={newListName}
                    onChange={(e) => setNewListName(e.target.value)}
                    className="bg-muted/50"
                  />
                </div>
                <Button className="w-full" onClick={handleCreateWatchlist}>
                  Create Watchlist
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </CardHeader>
        <CardContent className="px-0 pb-3">
          {watchlists.length === 0 ? (
            <div className="flex flex-col items-center py-12 text-muted-foreground">
              <BarChart3 className="h-10 w-10 mb-2" />
              <p className="text-sm mb-1">No watchlists yet</p>
              <p className="text-xs">Click "New List" to create one</p>
            </div>
          ) : (
            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <div className="flex items-center justify-between px-4 mb-2">
                <TabsList className="bg-muted/50">
                  {watchlists.map((wl) => (
                    <TabsTrigger
                      key={wl.id}
                      value={wl.id}
                      className="text-xs"
                    >
                      {wl.name}
                      <span className="ml-1.5 text-muted-foreground">
                        ({wl.items?.length ?? 0})
                      </span>
                    </TabsTrigger>
                  ))}
                </TabsList>
                <div className="flex items-center gap-1">
                  <Dialog open={addSymbolDialogOpen} onOpenChange={setAddSymbolDialogOpen}>
                    <DialogTrigger asChild>
                      <Button variant="ghost" size="sm" className="h-7 gap-1">
                        <Plus className="h-3 w-3" />
                        <span className="text-xs">Add</span>
                      </Button>
                    </DialogTrigger>
                    <DialogContent className="sm:max-w-[400px]">
                      <DialogHeader>
                        <DialogTitle>Add Symbol</DialogTitle>
                      </DialogHeader>
                      <div className="space-y-4 py-2">
                        <div className="space-y-2">
                          <label className="text-sm font-medium">Symbol</label>
                          <Input
                            placeholder="e.g. RELIANCE"
                            value={newSymbol}
                            onChange={(e) => setNewSymbol(e.target.value)}
                            className="bg-muted/50"
                          />
                        </div>
                        <Button className="w-full" onClick={handleAddSymbol}>
                          Add to {activeWatchlist?.name}
                        </Button>
                      </div>
                    </DialogContent>
                  </Dialog>
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7 text-muted-foreground hover:text-sell"
                          onClick={() => handleDeleteWatchlist(activeTab)}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent side="bottom" className="text-[10px]">
                        Delete list
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                </div>
              </div>

              {watchlists.map((wl) => (
                <TabsContent key={wl.id} value={wl.id} className="mt-0">
                  {!wl.items || wl.items.length === 0 ? (
                    <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
                      <BarChart3 className="h-10 w-10 mb-2" />
                      <p className="text-sm mb-1">No symbols in this list</p>
                      <p className="text-xs">Click Add to add symbols</p>
                    </div>
                  ) : (
                    <div className="overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>Symbol</TableHead>
                            <TableHead>Name</TableHead>
                            <TableHead>LTP</TableHead>
                            <TableHead>Change</TableHead>
                            <TableHead>Change %</TableHead>
                            <TableHead>Volume</TableHead>
                            <TableHead></TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {wl.items.map((item) => (
                            <WatchlistQuote key={item.symbol} symbol={item.symbol} />
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  )}
                </TabsContent>
              ))}
            </Tabs>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
