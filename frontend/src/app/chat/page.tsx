"use client";

import { useState, useEffect, useCallback } from "react";
import { ChatWindow } from "@/components/chat/ChatWindow";
import { SessionList } from "@/components/chat/SessionList";
import { Button } from "@/components/ui/button";
import { useChatStore } from "@/store/chatStore";
import { PanelLeftOpen, PanelLeftClose } from "lucide-react";
import { cn } from "@/lib/utils";
import { useChatSessions, useChatHistory, useSendMessage, useStreamChat } from "@/hooks/useChat";
import type { ChatSession, Message } from "@/types";

export default function ChatPage() {
  const {
    messages,
    sessions,
    activeSession,
    isStreaming,
    setMessages,
    setSessions,
    setActiveSession,
    addMessage,
    setIsStreaming,
  } = useChatStore();

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const { data: apiSessions, isLoading: sessionsLoading } = useChatSessions();
  const { data: chatHistory } = useChatHistory(activeSession?.id);
  const sendMessage = useSendMessage();
  const streamChat = useStreamChat();

  useEffect(() => {
    if (apiSessions && Array.isArray(apiSessions) && sessions.length === 0) {
      setSessions(apiSessions);
      if (apiSessions.length > 0 && !activeSession) {
        setActiveSession(apiSessions[0]);
      }
    }
  }, [apiSessions, sessions.length, activeSession, setSessions, setActiveSession]);

  useEffect(() => {
    if (chatHistory && typeof chatHistory === "object") {
      const h = chatHistory as unknown as Record<string, unknown>;
      const msgs = Array.isArray(h.messages) ? (h.messages as Message[]) : [];
      if (msgs.length > 0) {
        setMessages(msgs);
      }
    }
  }, [chatHistory, setMessages]);

  const handleSend = useCallback(
    (content: string) => {
      const sessionId = activeSession?.id;
      if (!sessionId) return;

      const userMsg: Message = {
        id: `m-${Date.now()}`,
        session_id: sessionId,
        role: "user",
        content,
        created_at: new Date().toISOString(),
      };
      addMessage(userMsg);
      setIsStreaming(true);

      sendMessage.mutate(
        { sessionId, content },
        {
          onSuccess: (assistantMsg) => {
            if (assistantMsg) {
              addMessage(assistantMsg);
            }
            setIsStreaming(false);
          },
          onError: () => {
            setIsStreaming(false);
          },
        }
      );
    },
    [activeSession, addMessage, setIsStreaming, sendMessage]
  );

  const handleSelectSession = (session: ChatSession) => {
    setActiveSession(session);
  };

  const handleNewSession = () => {
    const newSession: ChatSession = {
      id: `s-${Date.now()}`,
      title: "New Chat",
      user_id: "",
      is_active: true,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    setSessions([newSession, ...sessions]);
    setActiveSession(newSession);
    setMessages([]);
  };

  const handleDeleteSession = (id: string) => {
    const updated = sessions.filter((s) => s.id !== id);
    setSessions(updated);
    if (activeSession?.id === id) {
      if (updated.length > 0) {
        setActiveSession(updated[0]);
      } else {
        setActiveSession(null);
        setMessages([]);
      }
    }
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] -m-4 lg:-m-6">
      <div
        className={cn(
          "w-72 shrink-0 transition-all duration-200 hidden lg:block",
          sidebarOpen ? "lg:w-72" : "lg:w-0 overflow-hidden"
        )}
      >
        <SessionList
          sessions={sessions}
          activeSessionId={activeSession?.id}
          onSelect={handleSelectSession}
          onNew={handleNewSession}
          onDelete={handleDeleteSession}
        />
      </div>

      <div className="flex-1 flex flex-col min-w-0 relative">
        <Button
          variant="ghost"
          size="icon"
          className="absolute top-2 left-2 z-10 h-8 w-8 hidden lg:flex"
          onClick={() => setSidebarOpen(!sidebarOpen)}
        >
          {sidebarOpen ? (
            <PanelLeftClose className="h-4 w-4 text-muted-foreground" />
          ) : (
            <PanelLeftOpen className="h-4 w-4 text-muted-foreground" />
          )}
        </Button>

        <ChatWindow
          messages={messages}
          onSend={handleSend}
          isStreaming={isStreaming}
        />
      </div>
    </div>
  );
}
