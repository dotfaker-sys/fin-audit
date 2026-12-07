import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { GateBadge, StatusPill } from "../components/ui";
import { Glossary, GLOSSARY } from "../components/glossary";
import { equalWeightDaily } from "../components/echarts";
import type { AssetReturns } from "../api/client";

describe("GateBadge（门徽章黑白语义）", () => {
  it("阻断态渲染为白框（NOT_OPEN/BLOCKED）", () => {
    const { container } = render(<GateBadge gate="F" state="NOT_OPEN" />);
    const div = container.firstElementChild as HTMLElement;
    expect(div.textContent).toContain("NOT_OPEN");
    expect(div.style.border).toContain("solid");
  });
  it("PENDING 渲染为灰虚线框", () => {
    const { container } = render(<GateBadge gate="D1" state="PENDING" />);
    const div = container.firstElementChild as HTMLElement;
    expect(div.textContent).toContain("PENDING");
    expect(div.style.border).toContain("dashed");
  });
});

describe("StatusPill", () => {
  it("PASS 与 EXCEPTION 有不同亮度层级", () => {
    const { container: c1 } = render(<StatusPill status="PASS" />);
    const { container: c2 } = render(<StatusPill status="EXCEPTION" />);
    const s1 = (c1.firstElementChild as HTMLElement).style.color;
    const s2 = (c2.firstElementChild as HTMLElement).style.color;
    expect(s1).not.toEqual(s2);
  });
});

describe("Glossary（人话词典，纯文案层）", () => {
  it("六个核心术语都有解释且不含统计计算", () => {
    for (const t of ["DSR", "PBO", "SPA", "eval_lag", "strict", "hash"] as const) {
      expect(GLOSSARY[t].length).toBeGreaterThan(10);
    }
  });
  it("渲染问号图标", () => {
    render(<Glossary term="DSR">DSR p 值</Glossary>);
    expect(document.querySelector(".anticon-question-circle")).toBeTruthy();
  });
});

describe("equalWeightDaily（展示层等权序列）", () => {
  it("缺失日按各自序列对齐后取均值", () => {
    const out = equalWeightDaily([
      { asset_id: "A", dates: ["2020-01-02", "2020-01-03"], rets: [0.1, -0.1] },
      { asset_id: "B", dates: ["2020-01-03"], rets: [0.2] },
    ] as AssetReturns[]);
    expect(out).toHaveLength(2);
    expect(out[0]).toEqual({ date: "2020-01-02", ret: 0.1 });   // 只有 A
    expect(out[1]).toEqual({ date: "2020-01-03", ret: 0.05 });  // (−0.1+0.2)/2
  });
});
