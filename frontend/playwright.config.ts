import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  use: { baseURL: "http://localhost:5173", trace: "retain-on-failure" },
  timeout: 30000,
  webServer: [
    {
      command: 'powershell -NoProfile -Command "$env:LLM_PROVIDER=\'fake\'; $env:LLM_API_KEY=\'x\'; cd ../backend; .venv/Scripts/python.exe -m uvicorn app.main:create_app --factory --port 8000"',
      port: 8000,
      reuseExistingServer: true,
      timeout: 60000,
    },
    {
      command: "npm run dev",
      port: 5173,
      reuseExistingServer: true,
      timeout: 30000,
    },
  ],
});
