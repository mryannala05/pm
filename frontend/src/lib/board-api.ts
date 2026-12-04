import type { BoardData, Card, Column } from "@/lib/kanban";

export type ApiCard = { id: string; title: string; details: string; position: number };
export type ApiColumn = { id: string; title: string; position: number; cards: ApiCard[] };
export type ApiBoard = { id: string; columns: ApiColumn[] };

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

export const fetchBoard = () => request<ApiBoard>("/api/board");

export const createColumn = (title: string) =>
  request<ApiBoard>("/api/board/columns", {
    method: "POST",
    body: JSON.stringify({ title }),
  });

export const renameColumn = (columnId: string, title: string) =>
  request<ApiBoard>(`/api/board/columns/${columnId}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });

export const reorderColumn = (columnId: string, position: number) =>
  request<ApiBoard>(`/api/board/columns/${columnId}`, {
    method: "PATCH",
    body: JSON.stringify({ position }),
  });

export const deleteColumn = (columnId: string) =>
  request<ApiBoard>(`/api/board/columns/${columnId}`, { method: "DELETE" });

export const createCard = (columnId: string, title: string, details: string) =>
  request<ApiBoard>(`/api/board/columns/${columnId}/cards`, {
    method: "POST",
    body: JSON.stringify({ title, details }),
  });

export const moveCardTo = (cardId: string, columnId: string, position: number) =>
  request<ApiBoard>(`/api/board/cards/${cardId}`, {
    method: "PATCH",
    body: JSON.stringify({ column_id: columnId, position }),
  });

export const deleteCard = (cardId: string) =>
  request<ApiBoard>(`/api/board/cards/${cardId}`, { method: "DELETE" });

export const toBoardData = (board: ApiBoard): BoardData => {
  const cards: Record<string, Card> = {};
  const columns: Column[] = board.columns.map((column) => {
    for (const card of column.cards) {
      cards[card.id] = { id: card.id, title: card.title, details: card.details };
    }
    return { id: column.id, title: column.title, cardIds: column.cards.map((card) => card.id) };
  });
  return { columns, cards };
};
