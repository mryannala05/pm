import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, vi } from "vitest";
import { ChatSidebar } from "@/components/ChatSidebar";

const sampleBoard = { id: "board-1", columns: [] };

const mockFetch = (
  handler: (url: string, init?: RequestInit) => { status: number; body: unknown }
) => {
  global.fetch = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const { status, body } = handler(String(input), init);
    return {
      ok: status >= 200 && status < 300,
      json: async () => body,
    } as Response;
  }) as unknown as typeof fetch;
};

describe("ChatSidebar", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("loads and displays persisted history", async () => {
    mockFetch((url) => {
      if (url === "/api/chat") {
        return {
          status: 200,
          body: [
            { id: "m1", role: "user", content: "Hello", position: 0, created_at: "now" },
            { id: "m2", role: "assistant", content: "Hi there", position: 1, created_at: "now" },
          ],
        };
      }
      throw new Error(`Unhandled: ${url}`);
    });

    render(<ChatSidebar onBoardUpdate={vi.fn()} />);

    expect(await screen.findByText("Hello")).toBeInTheDocument();
    expect(screen.getByText("Hi there")).toBeInTheDocument();
  });

  it("sends a message and applies the returned board", async () => {
    const onBoardUpdate = vi.fn();
    mockFetch((url, init) => {
      if (url === "/api/chat" && (init?.method ?? "GET") === "GET") {
        return { status: 200, body: [] };
      }
      if (url === "/api/chat" && init?.method === "POST") {
        return {
          status: 200,
          body: {
            reply: "Added the card.",
            board: sampleBoard,
            messages: [
              { id: "m1", role: "user", content: "Add a card", position: 0, created_at: "now" },
              { id: "m2", role: "assistant", content: "Added the card.", position: 1, created_at: "now" },
            ],
          },
        };
      }
      throw new Error(`Unhandled: ${url}`);
    });

    render(<ChatSidebar onBoardUpdate={onBoardUpdate} />);
    await screen.findByPlaceholderText(/ask the assistant/i);

    await userEvent.type(screen.getByPlaceholderText(/ask the assistant/i), "Add a card");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(await screen.findByText("Added the card.")).toBeInTheDocument();
    expect(onBoardUpdate).toHaveBeenCalledWith(sampleBoard);
  });

  it("shows an error when sending fails and does not clear the input", async () => {
    mockFetch((url, init) => {
      if (url === "/api/chat" && (init?.method ?? "GET") === "GET") {
        return { status: 200, body: [] };
      }
      if (url === "/api/chat" && init?.method === "POST") {
        return { status: 502, body: { detail: "OPENROUTER_API_KEY is not configured" } };
      }
      throw new Error(`Unhandled: ${url}`);
    });

    render(<ChatSidebar onBoardUpdate={vi.fn()} />);
    await screen.findByPlaceholderText(/ask the assistant/i);

    const input = screen.getByPlaceholderText(/ask the assistant/i);
    await userEvent.type(input, "Add a card");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent("OPENROUTER_API_KEY is not configured")
    );
    expect(input).toHaveValue("Add a card");
  });
});
