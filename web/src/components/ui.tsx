import type { ReactNode } from "react";
import type { GateState } from "../api/client";

/** 门状态徽章（语义色：NOT_OPEN/BLOCKED=红，PENDING=琥珀，OPEN 不允许出现） */
export function GateBadge({ gate, state, size = "md" }: { gate: string; state: GateState | string; size?: "sm" | "md" | "lg" }) {
  const color =
    state === "NOT_OPEN" || state === "BLOCKED"
      ? "border-red-800/80 bg-red-950/50 text-red-300"
      : state === "PENDING"
      ? "border-amber-800/80 bg-amber-950/40 text-amber-300"
      : "border-gray-700 bg-gray-800 text-gray-300";
  const sz = size === "lg" ? "px-4 py-2 text-base" : size === "sm" ? "px-2 py-0.5 text-[10px]" : "px-3 py-1.5 text-sm";
  return (
    <div className={`rounded border font-mono font-semibold ${color} ${sz}`}>
      <span className="mr-1 opacity-70">{gate}</span>
      {state}
    </div>
  );
}

/** 站/任务状态徽章：PASS 绿、EXCEPTION 红、SKIP 灰（SKIP 不计通过数） */
export function StatusPill({ status }: { status: string }) {
  const cls =
    status === "PASS"
      ? "bg-emerald-950/60 text-emerald-400 border-emerald-900/60"
      : status === "EXCEPTION"
      ? "bg-red-950/60 text-red-400 border-red-900/60"
      : "bg-gray-800/60 text-gray-500 border-gray-700/60";
  return <span className={`inline-block rounded border px-2 py-0.5 font-mono text-xs ${cls}`}>{status}</span>;
}

/** 金融终端风 KPI 卡：大数字 + 标签 + 注脚 */
export function StatCard({ label, value, sub, mono = true, accent }: {
  label: string; value: ReactNode; sub?: string; mono?: boolean; accent?: "green" | "red" | "amber" | "blue";
}) {
  const ac = accent === "green" ? "text-emerald-400" : accent === "red" ? "text-red-400"
    : accent === "amber" ? "text-amber-300" : accent === "blue" ? "text-blue-400" : "text-gray-100";
  return (
    <div className="rounded border border-gray-800 bg-[#111827] p-3">
      <div className="text-[10px] uppercase tracking-wider text-gray-500">{label}</div>
      <div className={`mt-1 text-2xl font-semibold tabular-nums ${mono ? "font-mono" : ""} ${ac}`}>{value}</div>
      {sub && <div className="mt-0.5 text-[11px] leading-4 text-gray-500">{sub}</div>}
    </div>
  );
}

/** 面板容器：标题 + 右侧动作位 */
export function Panel({ title, right, children, className = "" }: {
  title: string; right?: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <section className={`rounded border border-gray-800 bg-[#111827] ${className}`}>
      <div className="flex items-center justify-between border-b border-gray-800 px-4 py-2.5">
        <h2 className="text-sm font-semibold text-gray-300">{title}</h2>
        {right}
      </div>
      <div className="p-4">{children}</div>
    </section>
  );
}

/** 值对（mono 键值网格行） */
export function KV({ k, v }: { k: string; v: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-gray-800/60 py-1 last:border-0">
      <span className="shrink-0 text-xs text-gray-500">{k}</span>
      <span className="break-all text-right font-mono text-xs text-gray-300">{v}</span>
    </div>
  );
}
