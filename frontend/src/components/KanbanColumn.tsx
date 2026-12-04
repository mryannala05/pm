"use client";

import clsx from "clsx";
import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { Card, Column } from "@/lib/kanban";
import { KanbanCard } from "@/components/KanbanCard";
import { NewCardForm } from "@/components/NewCardForm";

type KanbanColumnProps = {
  column: Column;
  cards: Card[];
  canMoveLeft: boolean;
  canMoveRight: boolean;
  onRename: (columnId: string, title: string) => void;
  onMove: (columnId: string, direction: "left" | "right") => void;
  onDelete: (columnId: string) => void;
  onAddCard: (columnId: string, title: string, details: string) => void;
  onDeleteCard: (columnId: string, cardId: string) => void;
};

export const KanbanColumn = ({
  column,
  cards,
  canMoveLeft,
  canMoveRight,
  onRename,
  onMove,
  onDelete,
  onAddCard,
  onDeleteCard,
}: KanbanColumnProps) => {
  const { setNodeRef, isOver } = useDroppable({ id: column.id });
  const isEmpty = cards.length === 0;

  return (
    <section
      ref={setNodeRef}
      className={clsx(
        "flex min-h-[520px] flex-col rounded-3xl border border-[var(--stroke)] bg-[var(--surface-strong)] p-4 shadow-[var(--shadow)] transition",
        isOver && "ring-2 ring-[var(--accent-yellow)]"
      )}
      data-testid={`column-${column.id}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="w-full">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="h-2 w-10 rounded-full bg-[var(--accent-yellow)]" />
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
                {cards.length} cards
              </span>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => onMove(column.id, "left")}
                disabled={!canMoveLeft}
                aria-label={`Move ${column.title} left`}
                className="rounded-full px-2 py-1 text-xs font-semibold text-[var(--gray-text)] transition hover:text-[var(--navy-dark)] disabled:opacity-30"
              >
                &larr;
              </button>
              <button
                type="button"
                onClick={() => onMove(column.id, "right")}
                disabled={!canMoveRight}
                aria-label={`Move ${column.title} right`}
                className="rounded-full px-2 py-1 text-xs font-semibold text-[var(--gray-text)] transition hover:text-[var(--navy-dark)] disabled:opacity-30"
              >
                &rarr;
              </button>
              <button
                type="button"
                onClick={() => onDelete(column.id)}
                disabled={!isEmpty}
                aria-label={`Delete ${column.title}`}
                title={isEmpty ? undefined : "A column must be empty before it can be deleted."}
                className="rounded-full px-2 py-1 text-xs font-semibold text-[var(--gray-text)] transition hover:text-[var(--navy-dark)] disabled:opacity-30"
              >
                Delete
              </button>
            </div>
          </div>
          <input
            key={column.title}
            defaultValue={column.title}
            onBlur={(event) => {
              const trimmed = event.target.value.trim();
              if (trimmed && trimmed !== column.title) {
                onRename(column.id, trimmed);
              } else {
                event.target.value = column.title;
              }
            }}
            className="mt-3 w-full bg-transparent font-display text-lg font-semibold text-[var(--navy-dark)] outline-none"
            aria-label="Column title"
          />
        </div>
      </div>
      <div className="mt-4 flex flex-1 flex-col gap-3">
        <SortableContext items={column.cardIds} strategy={verticalListSortingStrategy}>
          {cards.map((card) => (
            <KanbanCard
              key={card.id}
              card={card}
              onDelete={(cardId) => onDeleteCard(column.id, cardId)}
            />
          ))}
        </SortableContext>
        {isEmpty && (
          <div className="flex flex-1 items-center justify-center rounded-2xl border border-dashed border-[var(--stroke)] px-3 py-6 text-center text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
            Drop a card here
          </div>
        )}
      </div>
      <NewCardForm
        onAdd={(cardTitle, cardDetails) => onAddCard(column.id, cardTitle, cardDetails)}
      />
    </section>
  );
};
