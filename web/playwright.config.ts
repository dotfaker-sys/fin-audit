import { execSync } from "node:child_process";
import { defineConfig } from "@playwright/test";

/** e2e 配置（round-27）：对 http://127.0.0.1:8300 上的真实 fin-audit 服务冒烟。
 *
 *  服务器生命周期由 Playwright 托管（修复历史：bash 后台 & 生命周期不可靠 /
 *  裸 pip 污染 / 解释器不一致 / 入口脚本不在 webServer 的 PATH——四次
 *  CONNECTION_REFUSED 或 not found 后的最终形态）。
 *  解释器解析：读 pytest 入口 shim 的 shebang——pytest 与 fin_audit 装在
 *  同一个环境（pip -e），所以 shebang 的解释器必然有全部依赖。
 *  解析失败回退 "python"；本机已有 serve 时 reuseExistingServer 直接复用。 */
function resolveServePython(): string {
  try {
    const shim = execSync("command -v pytest", { shell: "/bin/bash" }).toString().trim();
    if (shim) {
      const shebang = execSync(`head -1 "${shim}"`).toString().trim();
      if (shebang.startsWith("#!")) return shebang.slice(2).trim();
    }
  } catch {
    // 非 POSIX（如 Windows 本机）→ 回退；本机通常复用已在跑的 server
  }
  return "python";
}

const servePy = resolveServePython();

export default defineConfig({
  testDir: "./e2e",
  timeout: 30000,
  use: {
    baseURL: "http://127.0.0.1:8300",
    trace: "off",
  },
  webServer: {
    command: `"${servePy}" -m fin_audit.cli serve --port 8300`,
    url: "http://127.0.0.1:8300/api/v1/health",
    reuseExistingServer: true,
    timeout: 90_000,
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
  retries: process.env.CI ? 1 : 0,
});
