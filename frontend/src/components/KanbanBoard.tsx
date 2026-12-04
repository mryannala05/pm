"use client";

import { useEffect, useState } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { ChatSidebar } from "@/components/ChatSidebar";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { NewColumnForm } from "@/components/NewColumnForm";
import { moveCard, type BoardData } from "@/lib/kanban";
import {
  createCard,
  createColumn,
  deleteCard,
  deleteColumn,
  fetchBoard,
  moveCardTo,
  reorderColumn,
  renameColumn,
  toBoardData,
  type ApiBoard,
} from "@/lib/board-api";

type Status = "loading" | "ready" | "error";

const emptyBoard: BoardData = { columns: [], cards: {} };

export const KanbanBoard = ({ onLogout }: { onLogout?: () => void }) => {
  const [board, setBoard] = useState<BoardData>(emptyBoard);
  const [status, setStatus] = useState<Status>("loading");
  const [error, setError] = useState("");
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  useEffect(() => {
    let active = true;
    fetchBoard()
      .then((apiBoard) => {
        if (active) {
          setBoard(toBoardData(apiBoard));
          setStatus("ready");
        }
      })
      .catch(() => {
        if (active) {
          setError("Unable to load the board.");
          setStatus("error");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const applyApiBoard = (apiBoard: ApiBoard) => {
    setBoard(toBoardData(apiBoard));
  };

  const runAction = async (action: () => Promise<ApiBoard>, previousBoard?: BoardData) => {
    setError("");
    try {
      const apiBoard = await action();
      applyApiBoard(apiBoard);
    } catch (reason) {
      if (previousBoard) {
        setBoard(previousBoard);
      }
      setError(reason instanceof Error ? reason.message : "Unable to save changes.");
    }
  };

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);

    if (!over || active.id === over.id) {
      return;
    }

    const activeId = active.id as string;
    const overId = over.id as string;
    const previousBoard = board;
    const nextColumns = moveCard(board.columns, activeId, overId);
    const targetColumn = nextColumns.find((column) => column.cardIds.includes(activeId));
    if (!targetColumn) {
      return;
    }

    setBoard({ ...board, columns: nextColumns });
    const position = targetColumn.cardIds.indexOf(activeId);
    void runAction(() => moveCardTo(activeId, targetColumn.id, position), previousBoard);
  };

  const handleRenameColumn = (columnId: string, title: string) => {
    void runAction(() => renameColumn(columnId, title), board);
  };

  const handleMoveColumn = (columnId: string, direction: "left" | "right") => {
    const index = board.columns.findIndex((column) => column.id === columnId);
    const targetIndex = direction === "left" ? index - 1 : index + 1;
    if (index === -1 || targetIndex < 0 || targetIndex >= board.columns.length) {
      return;
    }
    void runAction(() => reorderColumn(columnId, targetIndex), board);
  };

  const handleDeleteColumn = (columnId: string) => {
    void runAction(() => deleteColumn(columnId), board);
  };

  const handleAddColumn = (title: string) => {
    void runAction(() => createColumn(title), board);
  };

  const handleAddCard = (columnId: string, title: string, details: string) => {
    void runAction(() => createCard(columnId, title, details || "No details yet."), board);
  };

  const handleDeleteCard = (_columnId: string, cardId: string) => {
    void runAction(() => deleteCard(cardId), board);
  };

  const activeCard = activeCardId ? board.cards[activeCardId] : null;

  if (status === "loading") {
    return (
      <main className="p-8 text-sm text-[var(--gray-text)]">Loading your board...</main>
    );
  }

  if (status === "error") {
    return (
      <main className="p-8 text-sm">
        <p role="alert" className="text-red-700">
          {error || "Unable to load the board."}
        </p>
      </main>
    );
  }

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <main className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12">
        <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
                Single Board Kanban
              </p>
              <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
                Kanban Studio
              </h1>
              <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--gray-text)]">
                Keep momentum visible. Rename columns, drag cards between stages,
                and capture quick notes without getting buried in settings.
              </p>
            </div>
            <div className="rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-5 py-4">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">
                Focus
              </p>
              <p className="mt-2 text-lg font-semibold text-[var(--primary-blue)]">
                One board. Your columns. Zero clutter.
              </p>
            </div>
            {onLogout && (
              <button
                type="button"
                onClick={onLogout}
                className="rounded-full border border-[var(--stroke)] px-4 py-2 text-sm font-semibold text-[var(--primary-blue)]"
              >
                Sign out
              </button>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-4">
            {board.columns.map((column) => (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]"
              >
                <span className="h-2 w-2 rounded-full bg-[var(--accent-yellow)]" />
                {column.title}
              </div>
            ))}
          </div>
          {error && (
            <p role="alert" className="text-sm text-red-700">
              {error}
            </p>
          )}
        </header>

        <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
          <DndContext
            sensors={sensors}
            collisionDetection={closestCorners}
            onDragStart={handleDragStart}
            onDragEnd={handleDragEnd}
          >
            <section className="grid flex-1 grid-cols-[repeat(auto-fit,minmax(260px,1fr))] gap-6">
              {board.columns.map((column, index) => (
                <KanbanColumn
                  key={column.id}
                  column={column}
                  cards={column.cardIds.map((cardId) => board.cards[cardId])}
                  canMoveLeft={index > 0}
                  canMoveRight={index < board.columns.length - 1}
                  onRename={handleRenameColumn}
                  onMove={handleMoveColumn}
                  onDelete={handleDeleteColumn}
                  onAddCard={handleAddCard}
                  onDeleteCard={handleDeleteCard}
                />
              ))}
              <NewColumnForm onAdd={handleAddColumn} />
            </section>
            <DragOverlay>
              {activeCard ? (
                <div className="w-[260px]">
                  <KanbanCardPreview card={activeCard} />
                </div>
              ) : null}
            </DragOverlay>
          </DndContext>
          <ChatSidebar onBoardUpdate={applyApiBoard} />
        </div>
      </main>
    </div>
  );
};
