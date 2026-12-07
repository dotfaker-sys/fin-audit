import type { CSSProperties, ReactNode } from "react";
import type { GateState } from "../api/client";

/** 门状态徽章（黑白语义：通过态=白细框=已验；阻断态=白框白字最醒目；等待态=灰虚线框） */
export function GateBadge({
  gate,
  state,
  size = "md",
}: {
  gate: string;
  state: GateState | string;
  size?: "sm" | "md" | "lg";
}) {
  const blocked = state === "NOT_OPEN" || state === "BLOCKED";
  const passed = state === "PASS";
  const style: CSSProperties = passed
    ? { color: "#d9d9d9", border: "1px solid #333333" }
    : blocked
      ? { color: "#ffffff", border: "1px solid #d9d9d9" }
      : state === "PENDING"
        ? { color: "#8c8c8c", border: "1px dashed #595959" }
        : { color: "#8c8c8c", border: "1px solid #333333" };
  const sz =
    size === "lg"
      ? "px-4 py-2 text-base"
      : size === "sm"
        ? "px-2 py-0.5 text-[10px]"
        : "px-3 py-1.5 text-sm";
  return (
    <div className={`rounded font-mono font-semibold ${sz}`} style={style}>
      <span style={{ opacity: 0.6, marginRight: 6 }}>{gate}</span>
      {state}
    </div>
  );
}

/** 站/任务状态徽章（黑白：PASS=灰白、EXCEPTION=纯白加亮框、SKIP=暗灰） */
export function StatusPill({ status }: { status: string }) {
  const style: CSSProperties =
    status === "EXCEPTION"
      ? { color: "#ffffff", border: "1px solid #e0e0e0" }
      : status === "PASS"
        ? { color: "#d9d9d9", border: "1px solid #333333" }
        : { color: "#595959", border: "1px solid #262626" };
  return (
    <span className="inline-block rounded px-2 py-0.5 font-mono text-xs" style={style}>
      {status}
    </span>
  );
}

/** KPI 卡：大数字 + 标签 + 注脚（黑白层级：白=需注意，灰=常态） */
export function StatCard({
  label,
  value,
  sub,
  mono = true,
  tone,
}: {
  label: string;
  value: ReactNode;
  sub?: string;
  mono?: boolean;
  tone?: "strong" | "warn";
}) {
  const color = tone === "strong" ? "#ffffff" : tone === "warn" ? "#8c8c8c" : "#d9d9d9";
  return (
    <div className="rounded border p-3" style={{ borderColor: "#262626", background: "#141414" }}>
      <div className="text-[10px] uppercase tracking-wider" style={{ color: "#595959" }}>
        {label}
      </div>
      <div
        className={`mt-1 text-2xl font-semibold tabular-nums ${mono ? "font-mono" : ""}`}
        style={{ color }}
      >
        {value}
      </div>
      {sub && (
        <div className="mt-0.5 text-[11px] leading-4" style={{ color: "#595959" }}>
          {sub}
        </div>
      )}
    </div>
  );
}

/** 面板容器：标题 + 右侧动作位 */
export function Panel({
  title,
  right,
  children,
  className = "",
}: {
  title: string;
  right?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded border ${className}`}
      style={{ borderColor: "#262626", background: "#141414" }}
    >
      <div
        className="flex items-center justify-between px-4 py-2.5"
        style={{ borderBottom: "1px solid #262626" }}
      >
        <h2 className="text-sm font-semibold" style={{ color: "#d9d9d9" }}>
          {title}
        </h2>
        {right}
      </div>
      <div className="p-4">{children}</div>
    </section>
  );
}

/** 值对（mono 键值网格行） */
export function KV({ k, v }: { k: string; v: ReactNode }) {
  return (
    <div
      className="flex items-baseline justify-between gap-4 py-1"
      style={{ borderBottom: "1px solid #1f1f1f" }}
    >
      <span className="shrink-0 text-xs" style={{ color: "#595959" }}>
        {k}
      </span>
      <span className="break-all text-right font-mono text-xs" style={{ color: "#d9d9d9" }}>
        {v}
      </span>
    </div>
  );
}
