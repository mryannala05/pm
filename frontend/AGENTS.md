# Frontend guide

## Structure

- `src/app/` contains the Next.js App Router layout, home page, and global styles. The home page currently renders the client-side `KanbanBoard`.
- `src/components/` contains the board, columns, cards, drag preview, and new-card form.
- `src/lib/kanban.ts` defines the board/card/column types, sample board, ID helper, and card movement logic.
- `src/test/` contains Vitest setup.
- `tests/` contains Playwright end-to-end tests.

## Conventions

- Use TypeScript and React function components. Use the `@/` alias for imports from `src/`.
- Keep interactive UI in client components. Preserve accessible labels, button names, and stable `data-testid` values used by tests.
- Use the existing Tailwind CSS setup and CSS custom properties in `src/app/globals.css` for the app palette.
- The current board is a frontend-only demo with in-memory state and sample data. Keep board state behind typed component/API boundaries as backend integration is added; never expose server credentials in browser code.

## Checks

Run from `frontend/`:

- `npm run lint`
- `npm run test:unit`
- `npm run build`
- `npm run test:e2e`
- `npm run test:all` for unit and end-to-end tests together

Vitest tests live beside source as `*.test.ts` / `*.test.tsx`; Playwright tests live in `tests/` as `*.spec.ts`.
