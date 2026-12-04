import type { ApiBoard } from "@/lib/board-api";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  position: number;
  created_at: string;
};

export type ChatReply = {
  reply: string;
  board: ApiBoard;
  messages: ChatMessage[];
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    credentials: "same-origin",
    cache: "no-store",
    headers: init?.body ? { "Content-Type": "application/json" } : undefined,
    ...init,
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.detail ?? "Request failed.");
  }
  return result as T;
}

export const fetchChatHistory = () => request<ChatMessage[]>("/api/chat");

export const sendChatMessage = (content: string) =>
  request<ChatReply>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ content }),
  });
