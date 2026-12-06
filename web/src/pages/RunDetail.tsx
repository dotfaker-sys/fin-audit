import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { GateBadge, KV, Panel, StatCard } from "../components/ui";
import { DrawdownChart, EquityChart, SRBars } from "../components/charts";

type Stage = { name: string; status: string; summary: string; [k: string]: unknown };

function statsOf(stages: Stage[] | undefined) {
  const st = stages?.find((s) => s.name === "statistics") as
    | { channels?: { descriptive?: Record<string, number>; decision?: Record<string, unknown> }; matrix_info?: { n_active?: number; common_bars?: number; asset_ids?: string[] } }
    | undefined;
  return { desc: st?.channels?.descriptive ?? {}, matrix: st?.matrix_info ?? {} };
}

export default function RunDetail() {
  const { runId = "" } = useParams();
  const [tab, setTab] = useState<"md" | "json">("md");
  const { data: rep, isLoading } = useQuery({
    queryKey: ["run", runId],
    queryFn: () => api.run(runId),
    enabled: !!runId,
  });
  const { data: md } = useQuery({
    queryKey: ["md", runId],
    queryFn: () => api.reportMd(runId),
    enabled: !!runId,
  });
  const { data: rets } = useQuery({
    queryKey: ["returns", runId],
    queryFn: () => api.returns(runId),
    enabled: !!runId,
  });
  if (isLoading) return <div className="text-sm text-gray-500">Loading…</div>;
  if (!rep) return <div className="text-red-400">Run not found.</div>;

  const { desc, matrix } = statsOf(rep.stages);
  const hashBad = !rep.hash_check.ok || rep.hash_check.mismatches.length > 0;

  return (
    <div className="space-y-5">
      {hashBad && (
        <div className="rounded border border-red-800 bg-red-950/50 p-3 text-sm text-red-300">
          <b>哈希账目异常</b> — checked={rep.hash_check.checked}，mismatches=
          {rep.hash_check.mismatches.length}：本报告的输入或工件与记录哈希不一致，读数不可作为证据引用。
        </div>
      )}

      {/* 头部：run_id + 门三徽章 */}
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <div className="text-[10px] uppercase tracking-wider text-gray-500">run_id</div>
          <div className="font-mono text-xl text-gray-100">{rep.run_id}</div>
          <div className="mt-1 max-w-3xl text-xs text-gray-400">{rep.verdict}</div>
        </div>
        <div className="flex gap-2">
          <GateBadge gate="F" state={rep.gates.F} />
          <GateBadge gate="D" state={rep.gates.D} />
          <GateBadge gate="D1" state={rep.gates.D1} />
        </div>
      </div>

      {/* KPI 行（从五站读数提取，非 Web 层计算统计） */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
        <StatCard label="五站" value={`${rep.stages.filter((s) => s.status === "PASS").length}/${rep.stages.length}`}
                  sub="PASS / 全部（SKIP 不计）" accent="green" />
        <StatCard label="哈希账目" value={`${rep.hash_check.checked}`}
                  sub={rep.hash_check.ok ? "mismatches 0 · ok" : "MISMATCH"}
                  accent={rep.hash_check.ok ? "green" : "red"} />
        <StatCard label="资产数" value={matrix.n_active ?? "—"} sub={`共同 bars ${matrix.common_bars ?? "—"}`} />
        <StatCard label="DSR p 值" value={typeof desc.dsr_p_value === "number" ? desc.dsr_p_value.toFixed(4) : "—"}
                  sub="Deflated Sharpe（口径读数）" />
        <StatCard label="PBO" value={typeof desc.pbo === "number" ? desc.pbo.toFixed(4) : "—"}
                  sub="回测过拟合概率（口径读数）" />
        <StatCard label="SPA (consistent)" value={typeof desc.spa_consistent === "number" ? desc.spa_consistent.toFixed(4) : "—"}
                  sub="Hansen SPA（口径读数）" />
      </div>

      {/* 图表行：权益曲线（全宽） */}
      <Panel title="累计净值（展示口径 ∏(1+ret)）"
             right={<span className="text-[10px] text-gray-600">可视化，非审计结论</span>}>
        {rets ? <EquityChart assets={rets.assets} /> : <div className="text-sm text-gray-500">Loading…</div>}
      </Panel>

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="等权组合回撤（展示口径）"
               right={<span className="text-[10px] text-gray-600">1 − 净值/峰值</span>}>
          {rets ? <DrawdownChart assets={rets.assets} /> : <div className="text-sm text-gray-500">Loading…</div>}
        </Panel>
        <Panel title="资产年化夏普排名（展示口径 √252）">
          {rets ? <SRBars assets={rets.assets} /> : <div className="text-sm text-gray-500">Loading…</div>}
        </Panel>
      </div>

      {/* 五站表 */}
      <Panel title="五站流水线">
        <table className="w-full text-xs">
          <thead className="text-gray-500">
            <tr><th className="pb-2 text-left">站</th><th className="pb-2 text-left">状态</th><th className="pb-2 text-left">摘要</th></tr>
          </thead>
          <tbody>
            {rep.stages.map((s) => (
              <tr key={s.name} className="border-t border-gray-800/70">
                <td className="py-2 font-mono text-gray-300">{s.name}</td>
                <td className={`py-2 font-mono ${s.status === "PASS" ? "text-emerald-400" : s.status === "EXCEPTION" ? "text-red-400" : "text-gray-500"}`}>
                  {s.status}
                </td>
                <td className="py-2 text-gray-400">{s.summary}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="SHA-256 账目">
          <div className="mb-3 grid grid-cols-3 gap-2 text-center text-xs">
            <div className="rounded bg-gray-900 p-2">输入文件 <div className="font-mono text-lg text-gray-200">{Object.keys(rep.hashes.inputs).length}</div></div>
            <div className="rounded bg-gray-900 p-2">封板工件 <div className="font-mono text-lg text-gray-200">{Object.keys(rep.hashes.artifacts).length}</div></div>
            <div className="rounded bg-gray-900 p-2">自检 <div className={`font-mono text-lg ${rep.hash_check.ok ? "text-emerald-400" : "text-red-400"}`}>{rep.hash_check.ok ? "OK" : "FAIL"}</div></div>
          </div>
          <div className="max-h-56 overflow-auto">
            {Object.entries(rep.hashes.inputs).map(([k, v]) => (
              <div key={k} className="flex items-baseline justify-between gap-2 border-b border-gray-800/50 py-1 text-[11px]">
                <span className="truncate text-gray-400">{k}</span>
                <span className="shrink-0 font-mono text-gray-500">{String(v).slice(0, 16)}…</span>
              </div>
            ))}
          </div>
          {rep.hash_check.mismatches.length > 0 && (
            <ul className="mt-2 list-disc pl-4 text-xs text-red-400">
              {rep.hash_check.mismatches.map((m) => <li key={m}>{m}</li>)}
            </ul>
          )}
        </Panel>

        <Panel title="环境与来源">
          <div className="max-h-64 overflow-auto">
            {Object.entries(rep.environment).map(([k, v]) => <KV key={k} k={k} v={String(v)} />)}
          </div>
          <div className="mt-3 border-t border-gray-800 pt-2">
            {Object.entries(rep.provenance).map(([k, v]) => (
              <KV key={k} k={k} v={typeof v === "boolean" ? String(v) : String(v).slice(0, 120)} />
            ))}
          </div>
        </Panel>
      </div>

      {/* 报告原文 */}
      <Panel title="报告原文" right={
        <div className="flex gap-2">
          {(["md", "json"] as const).map((t) => (
            <button key={t} onClick={() => setTab(t)}
                    className={`rounded px-3 py-1 text-xs ${tab === t ? "bg-blue-600" : "bg-gray-800"}`}>
              {t === "md" ? "Markdown" : "JSON"}
            </button>
          ))}
          <a className="rounded bg-gray-800 px-3 py-1 text-xs text-blue-400" href={`/api/v1/runs/${runId}/report.json`} download>下载 JSON</a>
          <a className="rounded bg-gray-800 px-3 py-1 text-xs text-blue-400" href={`/api/v1/runs/${runId}/report.md`} download>下载 MD</a>
        </div>
      }>
        {tab === "md"
          ? <pre className="max-h-96 whitespace-pre-wrap overflow-auto text-xs text-gray-300">{md}</pre>
          : <pre className="max-h-96 overflow-auto text-[11px] text-gray-400">{JSON.stringify(rep, null, 2)}</pre>}
      </Panel>

      {/* 边界声明 */}
      <footer className="rounded border border-amber-900/40 bg-amber-950/20 p-3 text-xs text-amber-200">
        {rep.boundaries.map((b) => <div key={b}>• {b}</div>)}
      </footer>
    </div>
  );
}
