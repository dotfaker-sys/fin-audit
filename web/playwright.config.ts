import { defineConfig } from "@playwright/test";

/** e2e 配置（round-27）：对 http://127.0.0.1:8300 上的真实 fin-audit 服务冒烟。
 *  webServer 由外部启动（fin-audit serve --port 8300）；CI 里同款。 */
export default defineConfig({
  testDir: "./e2e",
  timeout: 30000,
  use: {
    baseURL: "http://127.0.0.1:8300",
    trace: "off",
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
  retries: process.env.CI ? 1 : 0,
});
