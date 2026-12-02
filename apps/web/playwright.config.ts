import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

const API_PORT = 8100;
const WEB_PORT = 3100;

const apiDir = path.resolve(__dirname, "../api");
const python = process.env.E2E_PYTHON ??
  path.join(apiDir, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    locale: "vi-VN",
    trace: "retain-on-failure",
    permissions: ["camera"],
    // Có thể dùng trình duyệt cài sẵn: PW_CHANNEL=msedge | chrome
    channel: process.env.PW_CHANNEL,
    launchOptions: {
      args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"],
    },
  },
  projects: [
    { name: "mobile-chrome", use: { ...devices["Pixel 7"], channel: process.env.PW_CHANNEL } },
  ],
  webServer: [
    {
      command: `"${python}" -m uvicorn app.main:app --port ${API_PORT}`,
      cwd: apiDir,
      url: `http://127.0.0.1:${API_PORT}/v1/health`,
      reuseExistingServer: false,
      timeout: 60_000,
      env: {
        HEALTHLENS_VISION_PROVIDER: "mock",
        HEALTHLENS_GEMINI_API_KEY: "",
        HEALTHLENS_CORS_ORIGINS: `["http://localhost:${WEB_PORT}"]`,
      },
    },
    {
      // Bản build production riêng (.next-e2e): rewrites được cố định lúc build nên phải build với API e2e.
      command: `npm run build && npx next start -p ${WEB_PORT}`,
      url: `http://localhost:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 300_000,
      env: {
        HEALTHLENS_API_URL: `http://127.0.0.1:${API_PORT}`,
        NEXT_DIST_DIR: ".next-e2e",
        NEXT_TELEMETRY_DISABLED: "1",
      },
    },
  ],
});
