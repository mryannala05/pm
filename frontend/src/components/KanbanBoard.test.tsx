import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, vi } from "vitest";
import { KanbanBoard } from "@/components/KanbanBoard";

type ApiCard = { id: string; title: string; details: string; position: number };
type ApiColumn = { id: string; title: string; position: number; cards: ApiCard[] };
type ApiBoardState = { id: string; columns: ApiColumn[] };

let state: ApiBoardState;
let nextId = 0;
const newId = () => `test-id-${nextId++}`;

const resetState = () => {
  nextId = 0;
  state = {
    id: "board-1",
    columns: [
      { id: "col-a", title: "Backlog", position: 0, cards: [] },
      { id: "col-b", title: "Doing", position: 1, cards: [] },
    ],
  };
};

const cloneState = (): ApiBoardState => JSON.parse(JSON.stringify(state));

const handleRequest = (url: string, init?: RequestInit): unknown => {
  const method = init?.method ?? "GET";
  const body = init?.body ? JSON.parse(init.body as string) : {};

  if (url === "/api/board" && method === "GET") {
    return cloneState();
  }

  if (url === "/api/chat" && method === "GET") {
    return [];
  }

  if (url === "/api/board/columns" && method === "POST") {
    state.columns.push({ id: newId(), title: body.title, position: state.columns.length, cards: [] });
    return cloneState();
  }

  const columnMatch = url.match(/^\/api\/board\/columns\/([^/]+)$/);
  if (columnMatch && method === "PATCH") {
    const column = state.columns.find((c) => c.id === columnMatch[1]);
    if (column && body.title !== undefined) {
      column.title = body.title;
    }
    return cloneState();
  }

  const cardsMatch = url.match(/^\/api\/board\/columns\/([^/]+)\/cards$/);
  if (cardsMatch && method === "POST") {
    const column = state.columns.find((c) => c.id === cardsMatch[1]);
    if (column) {
      column.cards.push({
        id: newId(),
        title: body.title,
        details: body.details,
        position: column.cards.length,
      });
    }
    return cloneState();
  }

  const cardMatch = url.match(/^\/api\/board\/cards\/([^/]+)$/);
  if (cardMatch && method === "DELETE") {
    for (const column of state.columns) {
      column.cards = column.cards.filter((card) => card.id !== cardMatch[1]);
    }
    return cloneState();
  }

  throw new Error(`Unhandled request: ${method} ${url}`);
};

beforeEach(() => {
  resetState();
  global.fetch = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const result = handleRequest(String(input), init);
    return {
      ok: true,
      json: async () => result,
    } as Response;
  }) as unknown as typeof fetch;
});

const getFirstColumn = async () => (await screen.findAllByTestId(/column-/i))[0];

describe("KanbanBoard", () => {
  it("loads and renders columns from the backend", async () => {
    render(<KanbanBoard />);
    expect(await screen.findAllByTestId(/column-/i)).toHaveLength(2);
  });

  it("renames a column", async () => {
    render(<KanbanBoard />);
    const column = await getFirstColumn();
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    await userEvent.tab();
    await waitFor(() => expect(input).toHaveValue("New Name"));
  });

  it("adds and removes a card", async () => {
    render(<KanbanBoard />);
    const column = await getFirstColumn();
    const addButton = within(column).getByRole("button", {
      name: /add a card/i,
    });
    await userEvent.click(addButton);

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    await userEvent.type(titleInput, "New card");
    const detailsInput = within(column).getByPlaceholderText(/details/i);
    await userEvent.type(detailsInput, "Notes");

    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    await waitFor(() => expect(within(column).getByText("New card")).toBeInTheDocument());

    const deleteButton = within(column).getByRole("button", {
      name: /delete new card/i,
    });
    await userEvent.click(deleteButton);

    await waitFor(() =>
      expect(within(column).queryByText("New card")).not.toBeInTheDocument()
    );
  });
});
