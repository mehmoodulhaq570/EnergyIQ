import { defineConfig, devices } from "@playwright/test";

// Starts the FastAPI backend and the built frontend, then runs the browser test.
// PYTHON points at a Python with backend/requirements.txt installed.
const python = process.env.PYTHON ?? "python";
const reuse = !process.env.CI;

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 60_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: { baseURL: "http://localhost:3000", trace: "off" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    {
      command: `${python} -m uvicorn app.main:app --port 8000`,
      cwd: "../backend",
      url: "http://localhost:8000/api/v1/health",
      reuseExistingServer: reuse,
      env: { ENVIRONMENT: "development", FRONTEND_URL: "http://localhost:3000", GEMINI_API_KEY: "", QWEN_API_KEY: "" },
    },
    {
      command: "npm run build && npm start",
      url: "http://localhost:3000",
      reuseExistingServer: reuse,
      timeout: 240_000,
      env: { NEXT_PUBLIC_API_URL: "http://localhost:8000" },
    },
  ],
});
