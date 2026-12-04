import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

const frontendOutput = path.resolve(__dirname, "out");
const externalBaseUrl = process.env.E2E_BASE_URL;
const e2eDatabasePath = path.resolve(__dirname, "../backend/.e2e-data/kanban.sqlite3");

export default defineConfig({
  testDir: "./tests",
  globalSetup: "./tests/global-setup.ts",
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: {
    timeout: 10_000,
  },
  use: {
    baseURL: externalBaseUrl ?? "http://127.0.0.1:3000",
    trace: "retain-on-failure",
  },
  webServer: externalBaseUrl
    ? undefined
    : {
        command:
          "uv run --project ../backend --directory ../backend --locked --group dev uvicorn app.main:app --host 127.0.0.1 --port 3000",
        url: "http://127.0.0.1:3000",
        reuseExistingServer: true,
        timeout: 120_000,
        env: { STATIC_DIR: frontendOutput, DATABASE_PATH: e2eDatabasePath },
      },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1600, height: 1400 } },
    },
  ],
});
