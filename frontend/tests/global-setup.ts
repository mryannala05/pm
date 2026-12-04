import fs from "node:fs";
import path from "node:path";

export default async function globalSetup() {
  if (process.env.E2E_BASE_URL) {
    return;
  }
  const dbPath = path.resolve(__dirname, "../../backend/.e2e-data/kanban.sqlite3");
  for (const suffix of ["", "-wal", "-shm"]) {
    const file = `${dbPath}${suffix}`;
    if (fs.existsSync(file)) {
      fs.rmSync(file);
    }
  }
}
