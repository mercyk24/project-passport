import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { defineConfig } from "@playwright/test";

const windows = process.platform === "win32";
const local = resolve("../backend/.venv", windows ? "Scripts/python.exe" : "bin/python");
const python = process.env.PASSPORT_PYTHON ?? (existsSync(local) ? local : "python");
// Workers load this file again, so the folder name must be shared through the environment.
process.env.PASSPORT_E2E_DIR ??= join(tmpdir(), `passport-e2e-${process.pid}`);
const port = 8799;

export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 45_000,
  reporter: "list",
  use: {
    baseURL: `http://localhost:${port}`,
    // Uses a browser that is already installed, so nothing is downloaded.
    channel: process.env.PASSPORT_BROWSER ?? (windows ? "msedge" : "chrome"),
    locale: "en-GB",
    actionTimeout: 8_000,
    trace: "retain-on-failure",
  },
  webServer: {
    command: `"${python}" -m project_passport --no-browser --port ${port}`,
    url: `http://localhost:${port}/api/v1/health`,
    env: { ...(process.env as Record<string, string>), PASSPORT_DATA_DIR: join(process.env.PASSPORT_E2E_DIR, "data") },
    reuseExistingServer: false,
  },
});
