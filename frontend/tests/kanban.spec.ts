import { expect, test, type Page } from "@playwright/test";

const signIn = async (page: Page) => {
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
};

const columnByTitle = (page: Page, title: string) =>
  page.locator('[data-testid^="column-"]').filter({
    has: page.locator(`input[aria-label="Column title"][value="${title}"]`),
  });

test("requires sign in and logs out", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();

  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("wrong");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Invalid username or password")).toBeVisible();

  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("loads the kanban board from the backend", async ({ page }) => {
  await signIn(page);
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
});

test("adds a card to a column and it survives a reload", async ({ page }) => {
  await signIn(page);
  const column = columnByTitle(page, "Backlog");
  await column.getByRole("button", { name: /add a card/i }).click();
  await column.getByPlaceholder("Card title").fill("Playwright card");
  await column.getByPlaceholder("Details").fill("Added via e2e.");
  await column.getByRole("button", { name: /add card/i }).click();
  await expect(column.getByText("Playwright card")).toBeVisible();

  await page.reload();
  await expect(columnByTitle(page, "Backlog").getByText("Playwright card")).toBeVisible();
});

test("blocks deleting a non-empty column but allows deleting an empty one", async ({ page }) => {
  await signIn(page);
  const backlog = columnByTitle(page, "Backlog");
  await expect(backlog.getByRole("button", { name: /delete backlog/i })).toBeDisabled();

  await page.getByRole("button", { name: /\+ add column/i }).click();
  await page.getByPlaceholder("Column title").fill("Temp");
  await page.getByRole("button", { name: "Add column" }).click();

  const temp = columnByTitle(page, "Temp");
  await expect(temp.getByRole("button", { name: /delete temp/i })).toBeEnabled();
  await temp.getByRole("button", { name: /delete temp/i }).click();
  await expect(columnByTitle(page, "Temp")).toHaveCount(0);
});

test("column lifecycle: add, rename, reorder, and delete", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: /\+ add column/i }).click();
  await page.getByPlaceholder("Column title").fill("Temp Column");
  await page.getByRole("button", { name: "Add column" }).click();

  const tempColumn = columnByTitle(page, "Temp Column");
  await expect(tempColumn).toHaveCount(1);

  const titleInput = tempColumn.getByLabel("Column title");
  await titleInput.fill("Renamed Column");
  await titleInput.blur();

  const renamedColumn = columnByTitle(page, "Renamed Column");
  await expect(renamedColumn).toHaveCount(1);

  const beforeIndex = await renamedColumn.evaluate((el) =>
    Array.from(el.parentElement!.children).indexOf(el)
  );
  await renamedColumn.getByRole("button", { name: /move renamed column left/i }).click();
  const afterIndex = await renamedColumn.evaluate((el) =>
    Array.from(el.parentElement!.children).indexOf(el)
  );
  expect(afterIndex).toBe(beforeIndex - 1);

  await renamedColumn.getByRole("button", { name: /delete renamed column/i }).click();
  await expect(columnByTitle(page, "Renamed Column")).toHaveCount(0);
});

test("moves a card between columns via drag and drop", async ({ page }) => {
  await signIn(page);
  const card = page.getByText("Align roadmap themes");
  const targetCard = page.getByText("QA micro-interactions");
  await card.scrollIntoViewIfNeeded();
  await targetCard.scrollIntoViewIfNeeded();

  const cardBox = await card.boundingBox();
  const targetBox = await targetCard.boundingBox();
  if (!cardBox || !targetBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  const startX = cardBox.x + cardBox.width / 2;
  const startY = cardBox.y + cardBox.height / 2;
  const endX = targetBox.x + targetBox.width / 2;
  const endY = targetBox.y + targetBox.height / 2;

  await page.mouse.move(startX, startY);
  await page.mouse.down();
  const steps = 12;
  for (let i = 1; i <= steps; i += 1) {
    await page.mouse.move(
      startX + ((endX - startX) * i) / steps,
      startY + ((endY - startY) * i) / steps
    );
  }
  await page.mouse.up();

  const reviewColumn = columnByTitle(page, "Review");
  await expect(reviewColumn.getByText("Align roadmap themes")).toBeVisible();
});

test("chat sidebar loads history and surfaces a failed send without losing input", async ({
  page,
}) => {
  await signIn(page);
  const chatInput = page.getByPlaceholder(/ask the assistant/i);
  await expect(chatInput).toBeVisible();

  await chatInput.fill("What's blocking us?");
  await page.getByRole("button", { name: "Send" }).click();

  await expect(page.getByText(/OPENROUTER_API_KEY/)).toBeVisible();
  await expect(chatInput).toHaveValue("What's blocking us?");

  await page.reload();
  await expect(page.getByPlaceholder(/ask the assistant/i)).toBeVisible();
  await expect(page.getByTestId(/chat-message-/)).toHaveCount(0);
});
