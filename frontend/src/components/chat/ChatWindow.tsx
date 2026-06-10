"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { ChatMessage } from "./ChatMessage";
import { ChatInput } from "./ChatInput";
import { cn } from "@/lib/utils";
import { MessageSquare, TrendingUp, BarChart3, Search, Sparkles } from "lucide-react";
import type { Message } from "@/types";

const suggestedPrompts = [
  { icon: TrendingUp, label: "Market analysis for today", text: "Give me a market analysis for today" },
  { icon: Search, label: "Analyze RELIANCE stock", text: "Analyze RELIANCE stock performance and outlook" },
  { icon: BarChart3, label: "Top gainers today", text: "What are the top gainers today?" },
  { icon: Sparkles, label: "Trading idea", text: "Give me a trading idea for this week" },
];

interface ChatWindowProps {
  messages: Message[];
  onSend: (message: string) => void;
  isStreaming?: boolean;
  className?: string;
}

export function ChatWindow({
  messages,
  onSend,
  isStreaming = false,
  className,
}: ChatWindowProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [autoScroll, setAutoScroll] = useState(true);

  const handleScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    const threshold = 100;
    const atBottom =
      el.scrollHeight - el.scrollTop - el.clientHeight < threshold;
    setAutoScroll(atBottom);
  }, []);

  useEffect(() => {
    if (autoScroll && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, autoScroll]);

  const isEmpty = messages.length === 0;

  return (
    <div className={cn("flex flex-col h-full bg-background", className)}>
      {isEmpty ? (
        <div className="flex-1 flex items-center justify-center p-6 overflow-y-auto">
          <div className="max-w-lg text-center space-y-6">
            <div className="h-16 w-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto">
              <MessageSquare className="h-8 w-8 text-primary" />
            </div>
            <div className="space-y-2">
              <h2 className="text-xl font-semibold text-foreground">
                How can I help you trade better?
              </h2>
              <p className="text-sm text-muted-foreground">
                Ask me anything about markets, stocks, portfolio analysis, or
                trading strategies. I&apos;m here to assist.
              </p>
            </div>
            <div className="grid grid-cols-2 gap-3 max-w-md mx-auto">
              {suggestedPrompts.map((prompt) => (
                <button
                  key={prompt.label}
                  onClick={() => onSend(prompt.text)}
                  className="flex flex-col items-center gap-2 p-3 rounded-xl border border-border/50 bg-muted/30 hover:bg-accent/50 transition-colors text-center"
                >
                  <prompt.icon className="h-5 w-5 text-primary" />
                  <span className="text-xs text-muted-foreground leading-tight">
                    {prompt.label}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div
          ref={scrollRef}
          onScroll={handleScroll}
          className="flex-1 overflow-y-auto px-4 py-4"
        >
          <div className="space-y-4 max-w-4xl mx-auto">
            {messages.map((message) => (
              <ChatMessage key={message.id} message={message} />
            ))}
            {isStreaming && messages[messages.length - 1]?.role === "user" && (
              <div className="flex gap-3">
                <div className="h-8 w-8 rounded-full bg-primary/20 flex items-center justify-center shrink-0 mt-0.5">
                  <div className="h-4 w-4 rounded-full bg-primary/40 animate-pulse" />
                </div>
                <div className="bg-muted/80 rounded-2xl rounded-bl-md px-4 py-3 border border-border/30">
                  <div className="flex gap-1">
                    <span className="h-2 w-2 rounded-full bg-muted-foreground/40 animate-bounce [animation-delay:0ms]" />
                    <span className="h-2 w-2 rounded-full bg-muted-foreground/40 animate-bounce [animation-delay:150ms]" />
                    <span className="h-2 w-2 rounded-full bg-muted-foreground/40 animate-bounce [animation-delay:300ms]" />
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      <div className="max-w-4xl mx-auto w-full">
        <ChatInput onSend={onSend} isLoading={isStreaming} />
      </div>
    </div>
  );
}
