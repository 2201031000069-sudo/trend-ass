import { create } from "zustand";
import type { Message, ChatSession } from "@/types";

interface ChatState {
  messages: Message[];
  sessions: ChatSession[];
  activeSession: ChatSession | null;
  isStreaming: boolean;
  addMessage: (message: Message) => void;
  setMessages: (messages: Message[]) => void;
  setSessions: (sessions: ChatSession[]) => void;
  setActiveSession: (session: ChatSession | null) => void;
  setIsStreaming: (isStreaming: boolean) => void;
  clearMessages: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  sessions: [],
  activeSession: null,
  isStreaming: false,
  addMessage: (message: Message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  setMessages: (messages: Message[]) => set({ messages }),
  setSessions: (sessions: ChatSession[]) => set({ sessions }),
  setActiveSession: (session: ChatSession | null) => set({ activeSession: session }),
  setIsStreaming: (isStreaming: boolean) => set({ isStreaming }),
  clearMessages: () => set({ messages: [] }),
}));
