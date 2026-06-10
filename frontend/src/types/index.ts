export interface User {
  id: string;
  email: string;
  username: string;
  full_name?: string;
  avatar_url?: string;
  created_at: string;
  is_active: boolean;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface SignupData {
  email: string;
  username: string;
  password: string;
  full_name?: string;
}

export interface Message {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  metadata?: Record<string, unknown>;
  created_at: string;
}

export interface ChatSession {
  id: string;
  title: string;
  user_id: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface ChatHistory {
  session: ChatSession;
  messages: Message[];
}

export interface Quote {
  symbol: string;
  name?: string;
  price: number;
  change: number;
  change_percent: number;
  volume: number;
  avg_volume?: number;
  market_cap?: number;
  high_52w?: number;
  low_52w?: number;
  high_day?: number;
  low_day?: number;
  open?: number;
  previous_close?: number;
  bid?: number;
  ask?: number;
  timestamp: string;
}

export interface Candle {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface OptionContract {
  symbol: string;
  type: "call" | "put";
  strike: number;
  expiration: string;
  last_price: number;
  bid: number;
  ask: number;
  volume: number;
  open_interest: number;
  implied_volatility: number;
  delta: number;
  gamma: number;
  theta: number;
  vega: number;
  rho: number;
}

export interface OptionChain {
  symbol: string;
  expiration: string;
  calls: OptionContract[];
  puts: OptionContract[];
  underlying_price: number;
}

export interface WatchlistItem {
  symbol: string;
  added_at: string;
  notes?: string;
}

export interface Watchlist {
  id: string;
  name: string;
  user_id: string;
  items: WatchlistItem[];
  created_at: string;
  updated_at: string;
}

export interface AlertCondition {
  field: "price" | "change" | "volume" | "rsi" | "custom";
  operator: "above" | "below" | "crosses_above" | "crosses_below";
  value: number;
}

export interface Alert {
  id: string;
  user_id: string;
  symbol: string;
  name?: string;
  condition: AlertCondition;
  is_active: boolean;
  triggered_at?: string;
  created_at: string;
}

export interface Position {
  id: string;
  symbol: string;
  quantity: number;
  avg_entry_price: number;
  current_price: number;
  market_value: number;
  unrealized_pl: number;
  unrealized_pl_percent: number;
  cost_basis: number;
  day_pl?: number;
  day_pl_percent?: number;
  asset_type: "stock" | "option" | "future" | "crypto";
  option_details?: {
    type: "call" | "put";
    strike: number;
    expiration: string;
  };
  updated_at: string;
}

export interface Trade {
  id: string;
  symbol: string;
  trade_type: "BUY" | "SELL";
  quantity: number;
  price: number;
  total: number;
  fees?: number;
  portfolio_id?: string;
  user_id?: string;
  trade_date: string;
  notes?: string;
  tags?: string[];
}

export interface Portfolio {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  total_invested: number;
  current_value: number;
  pnl: number;
  positions?: Position[];
  created_at?: string;
  updated_at?: string;
}

export interface PortfolioCardData {
  total_value: number;
  cash: number;
  buying_power: number;
  day_pl: number;
  day_pl_percent: number;
  total_pl: number;
  total_pl_percent: number;
  updated_at: string;
}

export interface AgentResponse {
  id: string;
  type: "analysis" | "trade" | "alert" | "chat";
  content: string;
  confidence?: number;
  reasoning?: string;
  actions?: AgentAction[];
  created_at: string;
}

export interface AgentAction {
  type: "buy" | "sell" | "alert" | "watch" | "analyze";
  symbol?: string;
  quantity?: number;
  reason: string;
}

export type AgentStatus = "idle" | "analyzing" | "executing" | "error";

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
}

export interface TradeAnalytics {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  avg_return: number;
  profit_factor: number;
  sharpe_ratio: number;
  max_drawdown: number;
  total_pnl: number;
  total_fees: number;
  avg_trade_size: number;
}

export interface PortfolioAnalytics {
  total_invested: number;
  current_value: number;
  total_pnl: number;
  total_pnl_percent: number;
  day_pnl: number;
  day_pnl_percent: number;
  sharpe_ratio: number;
  max_drawdown: number;
  volatility: number;
  beta: number;
  equity_curve?: { date: string; value: number }[];
  [key: string]: unknown;
}

export type PortfolioAnalyticsResult = PortfolioAnalytics & Record<string, unknown>;

export interface IndicatorValues {
  rsi?: number;
  macd?: {
    macd_line: number;
    signal_line: number;
    histogram: number;
  };
  bb?: {
    upper: number;
    middle: number;
    lower: number;
  };
  sma?: number[];
  ema?: number[];
  volume?: number;
  vwap?: number;
}
