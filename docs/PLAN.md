# Project Management MVP Plan

## Status and decisions

The user approved implementation and the proposed database schema on 2026-12-04. Proceed through Part 10. Check off implementation tasks as they are completed; record any changed decisions here first.

Implementation status: Parts 1-10 and the final release checks are complete.

- Columns are not fixed: users can add, rename, reorder, and delete columns. Proposed deletion behavior: a column must be empty before it can be deleted, so cards are never silently discarded.
- Persist the AI conversation in SQLite and restore it when the user returns to the board.
- MVP sign-in uses the required `user` / `password` credentials. Proposed local session behavior: backend-managed, HTTP-only cookie; provide explicit logout and expire the session when the browser session ends. Keep the credential check server-side.
- Use port `8000` on the host and in the container (`localhost:8000`). Start scripts build and start the Docker Compose service; stop scripts stop it without deleting the database volume.

## Part 1: Complete and approve the plan

- [x] Expand this plan with implementation checklists, validation, and acceptance criteria for every phase.
- [x] Add `frontend/AGENTS.md` describing the existing frontend structure, behavior, conventions, and test commands.
- [x] Review this plan with the user and capture any requested changes.
- [x] Obtain explicit user approval before beginning Part 2.

**Validation:** Check the plan against `AGENTS.md`, the existing frontend, and the business requirements. Confirm all planned phases have tests and measurable acceptance criteria.

**Acceptance:** The user approves this plan, including the proposed empty-column deletion and local session behavior.

## Part 2: Docker and backend scaffold

- [x] Add a Docker Compose setup and a multi-stage image that builds the Next.js frontend and runs FastAPI, using `uv` for Python dependency installation.
- [x] Implement the initial FastAPI app with a health endpoint and a temporary "Hello, world" static page at `/`.
- [x] Add start/stop scripts for Windows PowerShell and macOS/Linux shell. Use port `8000`; persist SQLite data in a named volume; ensure stopping does not remove the volume.
- [x] Read `OPENROUTER_API_KEY` from the root `.env` at runtime; never bake it into the image or frontend bundle. Keep `.env` out of version control.
- [x] Document the local Docker start, stop, and health-check commands in the existing README, keeping it minimal.

**Validation:** Build the image; start the service; verify `/` returns the temporary page and the health endpoint returns success; stop and restart it; check scripts for syntax/platform-appropriate errors.

**Acceptance:** A clean checkout can build and run the container on port 8000, serve the temporary page and API health response, and preserve its data volume across stop/start.

## Part 3: Build and serve the existing frontend

- [x] Inspect and preserve the current Kanban demo, its styling, and accessible interactions.
- [x] Configure Next.js for static export and have FastAPI serve the generated site at `/`, with API routes taking precedence over the static fallback.
- [x] Replace the temporary page with the existing Kanban board, adapting only what is needed for static hosting.
- [x] Retain and extend the existing Vitest unit tests and Playwright end-to-end tests.

**Validation:** Run frontend lint, unit tests, production build, and Playwright tests against the Docker-served site. Check the root route, static assets, and unknown-route behavior.

**Acceptance:** The container serves the existing board at `http://localhost:8000/`; the production build and all frontend checks pass.

## Part 4: Add the local sign-in experience

- [x] Add backend login, session-check, and logout endpoints using the fixed MVP credentials; associate the signed-in identity with a stable user ID for future multi-user data ownership.
- [x] Use an HTTP-only, same-site session cookie; do not expose credentials or session secrets to client-side code. Use HTTPS-only cookies only when HTTPS is configured.
- [x] Show the login screen before the board, gate the current board UI on session state, and provide a visible logout action. Board/data API routes will use the authenticated-user dependency when introduced in Part 6.
- [x] Keep authentication local and intentionally limited to the single MVP user; do not add registration or password management.

**Validation:** Backend tests cover valid/invalid credentials, unauthenticated access, session restoration, and logout. Playwright covers login, rejected login, page reload while signed in, and logout.

**Acceptance:** Only a successful login reveals the board UI; logout removes access; the required credentials work without exposing them to the browser. Future board/data API routes are gated in Part 6.

## Part 5: Approve the database model

- [x] Propose and save a JSON schema at `docs/database-schema.json` for users, one board per user, ordered columns, ordered cards, conversations, and ordered messages.
- [x] Document SQLite initialization, ownership relationships, constraints, persistence, and the single-board-per-user rule in `docs/`.
- [x] Include stable IDs, explicit order fields, and foreign-key relationships. Enforce one board per user and preserve card integrity when columns are deleted.
- [x] Review the JSON schema and database approach with the user; obtain approval before implementing the persistent API.

**Validation:** Parse the JSON schema and verify the documented relationships and constraints cover every board and chat behavior in this plan.

**Acceptance:** The user approves the schema and approach; no database/API implementation proceeds before approval.

## Part 6: Implement the SQLite backend

- [x] Initialize the database and create the schema automatically when the persistent database file is absent; enable SQLite foreign keys.
- [x] Implement authenticated board read/update endpoints for columns and cards, including create, edit, move, reorder, and delete operations.
- [x] Enforce one board per user and reject deleting non-empty columns. Validate references and ordering in the backend, not only in the UI.
- [x] Use transactions for related updates and return clear HTTP errors for invalid requests.
- [x] Add focused backend tests for initialization, ownership, CRUD, ordering, moves, constraints, and persistence after reopening the database.

**Validation:** Run backend unit/API tests against a temporary SQLite database; verify a fresh database initializes and a second connection sees committed updates.

**Acceptance:** Authenticated API calls can read and update only the current user's board; data and relationships remain correct after restart; backend tests pass.

## Part 7: Connect the frontend to the backend

- [x] Replace in-memory-only board state with data loaded from the authenticated API.
- [x] Persist column and card edits, additions, deletions, movement, and ordering through the API; refresh or update the UI from the saved response.
- [x] Add clear loading and error states without showing success when a save fails.
- [x] Add columns controls for add, rename, reorder, and delete; prevent deleting a non-empty column and explain the constraint.
- [x] Retain useful demo board content as initial data for a newly created user's board.

**Validation:** Unit/integration tests cover API loading, successful mutations, and failed requests. Playwright verifies changes survive reload and the column lifecycle works.

**Acceptance:** Board state is server-backed, remains after container restart, and all supported user actions work through the UI.

## Part 8: Add OpenRouter connectivity

- [x] Add a backend-only OpenRouter client configured with `openai/gpt-oss-120b` and the runtime `OPENROUTER_API_KEY`.
- [x] Keep provider calls out of ordinary tests by mocking the HTTP boundary; surface missing configuration and provider errors clearly.
- [x] Add a manual smoke-test procedure that asks `2+2` and checks for a successful provider response without logging the key.

**Validation:** Mocked tests cover request configuration, successful responses, missing keys, and provider failures. Run the live `2+2` smoke test only when a key is available.

**Acceptance:** A configured local run can make the documented smoke-test call; automated tests do not require network access or a real key.

## Part 9: Add structured AI board updates and persistent chat

- [x] Add authenticated API endpoints to load and send messages in the user's persistent conversation.
- [x] Store user messages and assistant responses in SQLite and restore the history after refresh/restart.
- [x] Send the current board, relevant persisted conversation history, and latest user request to the configured model.
- [x] Require and validate structured output containing a user-facing response and an optional set of board changes. Validate every requested change against the current board before applying it.
- [x] Commit accepted board changes and the corresponding conversation messages consistently; return the updated board and assistant response.
- [x] Define and test behavior for malformed output, invalid changes, and provider failures so failed requests do not appear successful or corrupt the board/history.

**Validation:** Unit/API tests use mocked model responses for replies without changes, multiple valid changes, malformed output, invalid IDs, provider errors, persistence, and board/history consistency.

**Acceptance:** A user's saved chat history is restored; valid AI changes persist to the correct board; invalid or failed responses do not silently mutate data.

## Part 10: Add the AI chat sidebar

- [x] Add a responsive sidebar chat UI with transcript, message input, submit/loading states, and visible errors.
- [x] Load persisted chat history when opening the board and append submitted user and assistant messages from the backend response.
- [x] Apply the returned board after AI changes so the board refreshes without a page reload.
- [x] Preserve keyboard accessibility and the established color scheme; verify the layout on narrow and wide viewports.
- [x] Add focused component tests and end-to-end tests for sending a message, restoring history, applying AI changes, and handling failures.

**Validation:** Run the full frontend lint, unit, production-build, and Playwright suites, plus backend tests, against the final Docker image.

**Acceptance:** The user can chat from the sidebar, revisit persisted messages, and see validated AI board changes reflected immediately; all required checks pass.

## Final release checks

- [x] Build and start from a clean checkout using the documented scripts on the available host platform.
- [x] Verify the app, authenticated APIs, static frontend, and SQLite volume work together on port 8000.
- [x] Confirm secrets and local database files are not included in the image or source control.
- [x] Report test results and any platform-specific checks that could not be run.

**Results (Windows host, 2026-12-04):** `scripts/start.ps1` built and started the container; `/api/health` returned `{"status":"ok"}`; `/` served the static Next.js export; `/api/board` returned 401 unauthenticated and the seeded demo board once signed in. A column created before a full `scripts/stop.ps1` / `scripts/start.ps1` cycle was still present afterward, confirming the named volume persists. `.env` and the SQLite file are excluded from the image (not copied by the Dockerfile) and from version control (`.gitignore`). Backend: 27/27 pytest passed. Frontend: lint clean, 9/9 Vitest passed, production build succeeded, 7/7 Playwright e2e passed against the Docker-served app. macOS/Linux shell scripts (`scripts/*.sh`) were not exercised — only the Windows host was available this session.
