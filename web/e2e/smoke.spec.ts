import { expect, test } from "@playwright/test";

/** e2e 冒烟（round-27）：真实服务上的用户路径——总览 / 新建审计 / 证据中心 / 导航。 */

test("总览：侧栏五项 + 免责声明 + 页面渲染", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("fin-audit")).toBeVisible();
  for (const item of ["总览", "运行记录", "任务中心", "证据中心", "新建审计"]) {
    await expect(page.locator("aside").getByText(item)).toBeVisible();
  }
  await expect(page.getByText("绿灯只裁内部一致性").first()).toBeVisible();
});

test("新建审计：三模式 + 名词气泡 + 示例 CSV 入口", async ({ page }) => {
  await page.goto("/new");
  await expect(page.getByText("这是什么？")).toBeVisible();
  await expect(page.getByText("① 我的收益 CSV（推荐）")).toBeVisible();
  await expect(page.getByText("② 在线抓取（A股 · 腾讯源）")).toBeVisible();
  await expect(page.getByText("③ 已有契约目录")).toBeVisible();
  await expect(page.getByText("没有数据？下载示例 CSV 试试")).toBeVisible();
  // 切到在线抓取：数据源选择与口径声明可见
  await page.getByText("② 在线抓取（A股 · 腾讯源）").click();
  await expect(page.getByText("数据源（拥堵时整单切换，不混源）")).toBeVisible();
  await expect(page.getByText("前/后复权是数据商绑定的")).toBeVisible();
  // 原生 select 交互（round-27 修复：antd v6 弹层僵尸实例 → 原生控件）
  const srcSel = page.locator("select").nth(1);
  await srcSel.selectOption("sina");
  await expect(srcSel).toHaveValue("sina");
  const adjSel = page.locator("select").nth(0);
  await adjSel.selectOption("raw");
  await expect(adjSel).toHaveValue("raw");
});

test("证据中心：选择器与复核者三件事文案", async ({ page }) => {
  await page.goto("/evidence");
  await expect(page.getByText("证据中心（复核者入口）")).toBeVisible();
  await expect(page.getByText("账目对得上、门如实钉、来源可复验")).toBeVisible();
});

test("门徽章在总览可见（F PASS / D BLOCKED / D1 PENDING）", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/F PASS/).first()).toBeVisible();
  await expect(page.getByText(/D BLOCKED/).first()).toBeVisible();
  await expect(page.getByText(/D1 PENDING/).first()).toBeVisible();
});

test("侧栏导航：五项点击全部跳转（round-28 回归：Menu 曾未接路由）", async ({ page }) => {
  await page.goto("/");
  const cases: Array<[string, string]> = [
    ["任务中心", "/jobs"],
    ["证据中心", "/evidence"],
    ["新建审计", "/new"],
    ["运行记录", "/runs"],
    ["总览", "/"],
  ];
  for (const [label, path] of cases) {
    await page.locator(".ant-menu-item", { hasText: label }).click();
    await expect(page).toHaveURL(new RegExp(path.replace(/\//g, "\\/") + "$"));
  }
});
