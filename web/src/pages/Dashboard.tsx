import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api/client";

const gateStyle = (s: string) =>
  s === "NOT_OPEN" || s === "BLOCKED"
    ? "border-red-800 bg-red-950/40 text-red-300"
    : s === "PENDING"
    ? "border-amber-800 bg-amber-950/30 text-amber-300"
    : "border-gray-700 bg-gray-800 text-gray-300";

export default function Dashboard() {
  const { data: runs, isLoading } = useQuery({ queryKey: ["runs"], queryFn: () => api.runs() });
  const last = runs?.[0];
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>
      <div className="grid grid-cols-3 gap-4">
        {(["F", "D", "D1"] as const).map((g) => (
          <div key={g} className="rounded border border-gray-800 bg-[#111827] p-4">
            <div className="text-xs text-gray-500">{g} 门</div>
            <div className="font-mono text-lg text-red-300">
              {g === "F" ? "NOT_OPEN" : g === "D" ? "BLOCKED" : "PENDING"}
            </div>
            <div className="mt-1 text-[11px] text-gray-600">
              {g === "F"
                ? "公式逐符号对一手原文未销案"
                : g === "D"
                ? "真实行情验收未开（来源/D1/复跑）"
                : "环境提交哈希待回传"}
            </div>
          </div>
        ))}
      </div>
      {isLoading && <div className="text-gray-500">Loading…</div>}
      {last && (
        <div className="rounded border border-gray-800 bg-[#111827] p-4">
          <div className="text-xs text-gray-500">最近一次审计</div>
          <Link to={`/runs/${last.run_id}`} className="font-mono text-blue-400">
            {last.run_id}
          </Link>
          <div className="mt-1 text-sm text-gray-400">{last.verdict}</div>
          <div className="mt-2 flex gap-3 text-xs text-gray-500">
            <span className={`rounded border px-2 py-1 ${gateStyle(last.gates.F)}`}>F={last.gates.F}</span>
            <span className={`rounded border px-2 py-1 ${gateStyle(last.gates.D)}`}>D={last.gates.D}</span>
            <span className={`rounded border px-2 py-1 ${gateStyle(last.gates.D1)}`}>D1={last.gates.D1}</span>
            <span>
              站 {last.stages_pass}/{last.stages_total} · hash checked={last.hash_checked} ·
              rc={last.rc}
            </span>
          </div>
        </div>
      )}
      <div className="rounded border border-amber-900/40 bg-amber-950/20 p-4 text-sm text-amber-200">
        绿灯只裁内部一致性，不代表公式验真或真实金融有效性。
      </div>
    </div>
  );
}
