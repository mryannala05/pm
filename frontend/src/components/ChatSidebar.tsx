"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import type { ApiBoard } from "@/lib/board-api";
import { fetchChatHistory, sendChatMessage, type ChatMessage } from "@/lib/chat-api";

type ChatSidebarProps = {
  onBoardUpdate: (board: ApiBoard) => void;
};

type Status = "loading" | "ready" | "error";

export const ChatSidebar = ({ onBoardUpdate }: ChatSidebarProps) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [status, setStatus] = useState<Status>("loading");
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const transcriptRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    fetchChatHistory()
      .then((history) => {
        if (active) {
          setMessages(history);
          setStatus("ready");
        }
      })
      .catch(() => {
        if (active) {
          setError("Unable to load the conversation.");
          setStatus("error");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const node = transcriptRef.current;
    if (node) {
      node.scrollTop = node.scrollHeight;
    }
  }, [messages]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const content = input.trim();
    if (!content || sending) {
      return;
    }

    setSending(true);
    setError("");
    try {
      const result = await sendChatMessage(content);
      setMessages((prev) => [...prev, ...result.messages]);
      onBoardUpdate(result.board);
      setInput("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to send that message.");
    } finally {
      setSending(false);
    }
  };

  return (
    <aside className="flex h-full min-h-[520px] w-full flex-col gap-4 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-6 shadow-[var(--shadow)] lg:w-[360px]">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
          Board Assistant
        </p>
        <h2 className="mt-2 font-display text-xl font-semibold text-[var(--navy-dark)]">
          Chat
        </h2>
      </div>

      <div
        ref={transcriptRef}
        role="log"
        aria-live="polite"
        aria-label="Conversation"
        className="flex-1 space-y-3 overflow-y-auto rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] p-4"
      >
        {status === "loading" && (
          <p className="text-sm text-[var(--gray-text)]">Loading conversation...</p>
        )}
        {status === "ready" && messages.length === 0 && (
          <p className="text-sm text-[var(--gray-text)]">
            Ask me to create, edit, or move cards on your board.
          </p>
        )}
        {messages.map((message) => (
          <p
            key={message.id}
            data-testid={`chat-message-${message.role}`}
            className={
              message.role === "user"
                ? "ml-auto max-w-[85%] rounded-2xl bg-[var(--secondary-purple)] px-4 py-2 text-sm text-white"
                : "max-w-[85%] rounded-2xl bg-white px-4 py-2 text-sm text-[var(--navy-dark)] shadow-sm"
            }
          >
            {message.content}
          </p>
        ))}
      </div>

      {error && (
        <p role="alert" className="text-sm text-red-700">
          {error}
        </p>
      )}

      <form onSubmit={handleSubmit} className="flex items-end gap-2">
        <label className="flex-1">
          <span className="sr-only">Message</span>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            rows={2}
            placeholder="Ask the assistant to update your board..."
            className="w-full resize-none rounded-xl border border-[var(--stroke)] bg-white px-3 py-2 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
          />
        </label>
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="rounded-full bg-[var(--secondary-purple)] px-4 py-2 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-60"
        >
          {sending ? "Sending..." : "Send"}
        </button>
      </form>
    </aside>
  );
};
