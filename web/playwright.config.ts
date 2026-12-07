import { defineConfig } from "@playwright/test";

/** e2e 配置（round-27）：对 http://127.0.0.1:8300 上的真实 fin-audit 服务冒烟。
 *  webServer 由 Playwright 托管（修复：bash 后台 & 在 Actions 上生命周期不可靠——
 *  三次 CONNECTION_REFUSED 后改由框架起服务/等健康/测毕清理）。
 *  reuseExistingServer：本机已有 serve 在跑时直接复用。 */
export default defineConfig({
  testDir: "./e2e",
  timeout: 30000,
  use: {
    baseURL: "http://127.0.0.1:8300",
    trace: "off",
  },
  webServer: {
    // fin-audit 入口脚本与 pytest 同环境（pip -e 生成）——解释器天然一致
    command: "fin-audit serve --port 8300",
    url: "http://127.0.0.1:8300/api/v1/health",
    reuseExistingServer: true,
    timeout: 90_000,
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
  retries: process.env.CI ? 1 : 0,
});
