import { useEffect, useCallback, useRef } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { get, post } from "@/lib/api";
import { useChatStore } from "@/store/chatStore";
import type { ChatSession, Message, ChatHistory } from "@/types";
import { useWebSocket } from "./useWebSocket";

export function useChatSessions() {
  return useQuery({
    queryKey: ["chat-sessions"],
    queryFn: () => get<ChatSession[]>("/chat/sessions"),
    staleTime: 30000,
  });
}

export function useChatHistory(sessionId?: string) {
  const { setActiveSession } = useChatStore();
  const query = useQuery({
    queryKey: ["chat-history", sessionId],
    queryFn: () => get<ChatHistory>(`/chat/sessions/${sessionId}/messages`),
    enabled: !!sessionId,
    staleTime: 10000,
  });

  useEffect(() => {
    if (query.data?.session) {
      setActiveSession(query.data.session);
    }
  }, [query.data, setActiveSession]);

  return query;
}

export function useSendMessage() {
  const { addMessage } = useChatStore();

  return useMutation({
    mutationFn: (data: { sessionId?: string; content: string }) =>
      post<Message>("/chat/send", data),
    onSuccess: (message: Message) => {
      addMessage(message);
    },
  });
}

export function useStreamChat() {
  const { addMessage, activeSession } = useChatStore();
  const sessionIdRef = useRef<string | undefined>(activeSession?.id);
  const reconnectAttempt = useRef(0);

  useEffect(() => {
    sessionIdRef.current = activeSession?.id;
  }, [activeSession?.id]);

  const handleMessage = useCallback(
    (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "message" || data.type === "stream_chunk") {
          addMessage(data.payload);
        }
      } catch {
        // ignore parse errors
      }
    },
    [addMessage]
  );

  const { sendMessage, isConnected, connect, disconnect } = useWebSocket(
    `/chat/ws/${activeSession?.id || ""}`,
    handleMessage
  );

  const send = useCallback(
    (content: string) => {
      if (!isConnected) {
        reconnectAttempt.current = 0;
        connect();
      }
      sendMessage(
        JSON.stringify({
          type: "chat_message",
          content,
          session_id: sessionIdRef.current,
        })
      );
    },
    [isConnected, connect, sendMessage]
  );

  return {
    send,
    isConnected,
    connect,
    disconnect,
  };
}
