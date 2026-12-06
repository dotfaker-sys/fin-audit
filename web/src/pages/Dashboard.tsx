import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { GateBadge, Panel, StatCard } from "../components/ui";

export default function Dashboard() {
  const { data: runs, isLoading } = useQuery({ queryKey: ["runs"], queryFn: () => api.runs() });
  const { data: health } = useQuery({ queryKey: ["health"], queryFn: () => api.health() });
  const last = runs?.[0];

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-bold">Dashboard</h1>

      {/* 门三态（硬钉常量，任何运行/页面不可改写） */}
      <div className="grid grid-cols-3 gap-3">
        {(["F", "D", "D1"] as const).map((g) => (
          <div key={g} className="rounded border border-gray-800 bg-[#111827] p-4">
            <div className="flex items-center justify-between">
              <div className="text-xs text-gray-500">{g} 门</div>
              {health && <GateBadge gate={g} state={health.gates[g]} size="sm" />}
            </div>
            <div className="mt-2 text-[11px] leading-4 text-gray-500">
              {g === "F" ? "公式逐符号对一手原文销案后方可评估" :
               g === "D" ? "真实行情 + 来源核实 + D1 六项 + 独立复跑" :
               "环境提交哈希与六项回传"}
            </div>
          </div>
        ))}
      </div>

      {/* KPI 行 */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="审计总数" value={runs?.length ?? "—"} sub="web_runs 内可复算报告" accent="blue" />
        <StatCard label="最近 run 五站" value={last ? `${last.stages_pass}/${last.stages_total}` : "—"}
                  sub={last?.hash_ok ? "哈希账目 ok" : "哈希账目异常"} mono={false}
                  accent={last?.hash_ok ? "green" : "red"} />
        <StatCard label="最近 rc" value={last?.rc ?? "—"}
                  sub="0=跑通 3=哈希偏差 4=strict 阻断"
                  accent={last ? (last.rc === 0 ? "green" : "red") : undefined} />
        <StatCard label="引擎版本" value={health?.version ?? "—"} sub="与 CLI 同一统计内核" />
      </div>

      {/* 最近 runs（密集网格） */}
      <Panel title="审计历史" right={
        <span className="text-[10px] text-gray-600">run_id 由报告内容确定性派生；同输入覆盖</span>
      }>
        {isLoading && <div className="text-sm text-gray-500">Loading…</div>}
        {runs && runs.length === 0 && (
          <div className="text-sm text-gray-500">暂无审计——去 New Run 上传 config + data.zip。</div>
        )}
        {runs && runs.length > 0 && (
          <table className="w-full text-xs">
            <thead className="text-gray-500">
              <tr>
                <th className="pb-2 text-left">run_id</th>
                <th className="pb-2 text-left">时间</th>
                <th className="pb-2 text-left">数据</th>
                <th className="pb-2 text-left">F / D / D1</th>
                <th className="pb-2 text-right">站</th>
                <th className="pb-2 text-right">hash</th>
                <th className="pb-2 text-right">rc</th>
                <th className="pb-2 text-right">strict</th>
              </tr>
            </thead>
            <tbody className="font-mono tabular-nums">
              {runs.map((r) => (
                <tr key={r.run_id} className="border-t border-gray-800/70 hover:bg-gray-900/40">
                  <td className="py-1.5">
                    <Link to={`/runs/${r.run_id}`} className="text-blue-400 hover:underline">{r.run_id}</Link>
                  </td>
                  <td className="py-1.5 text-gray-400">{r.created_at.replace("T", " ")}</td>
                  <td className="py-1.5 text-gray-400">{r.data_kind}</td>
                  <td className="py-1.5">
                    <span className="text-red-300">{r.gates.F}</span>
                    <span className="mx-1 text-gray-600">/</span>
                    <span className="text-red-300">{r.gates.D}</span>
                    <span className="mx-1 text-gray-600">/</span>
                    <span className="text-amber-300">{r.gates.D1}</span>
                  </td>
                  <td className="py-1.5 text-right">
                    <span className={r.stages_pass === r.stages_total ? "text-emerald-400" : "text-amber-400"}>
                      {r.stages_pass}/{r.stages_total}
                    </span>
                  </td>
                  <td className={`py-1.5 text-right ${r.hash_ok ? "text-emerald-400" : "text-red-400"}`}>
                    {r.hash_ok ? "ok" : "MISMATCH"}·{r.hash_checked}
                  </td>
                  <td className={`py-1.5 text-right ${r.rc === 0 ? "text-emerald-400" : "text-red-400"}`}>{r.rc}</td>
                  <td className="py-1.5 text-right text-gray-500">{r.strict ? "ON" : "off"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      <div className="rounded border border-amber-900/40 bg-amber-950/20 p-3 text-xs text-amber-200">
        绿灯只裁内部一致性，不代表公式验真或真实金融有效性。统计内核与 CLI 完全同一——Web 层零统计代码。
      </div>
    </div>
  );
}
