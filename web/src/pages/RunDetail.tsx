import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, GateState } from "../api/client";

const gateStyle = (s: GateState) =>
  s === "NOT_OPEN" || s === "BLOCKED"
    ? "border-red-800 bg-red-950/40 text-red-300"
    : s === "PENDING"
    ? "border-amber-800 bg-amber-950/30 text-amber-300"
    : "border-gray-700 bg-gray-800 text-gray-300";

const stageStyle = (s: string) =>
  s === "PASS" ? "text-emerald-400" : s === "EXCEPTION" ? "text-red-400" : "text-gray-500";

export default function RunDetail() {
  const { runId = "" } = useParams();
  const [tab, setTab] = useState<"md" | "json" | "files">("md");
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
  if (isLoading) return <div className="text-gray-500">Loading…</div>;
  if (!rep) return <div className="text-red-400">Run not found.</div>;
  return (
    <div className="space-y-6">
      {(!rep.hash_check.ok || rep.hash_check.mismatches.length > 0) && (
        <div className="rounded border border-red-800 bg-red-950/40 p-4 text-sm text-red-300">
          <b>哈希账目异常：</b> checked={rep.hash_check.checked}，mismatches=
          {rep.hash_check.mismatches.length}——本报告的输入或工件与记录哈希不一致，
          读数不可作为证据引用。
        </div>
      )}
      <header className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div>
          <div className="text-xs text-gray-500">run_id</div>
          <div className="font-mono text-xl">{rep.run_id}</div>
          <div className="mt-2 max-w-2xl text-sm text-gray-400">{rep.verdict}</div>
        </div>
        <div className="flex gap-2">
          {(["F", "D", "D1"] as const).map((g) => (
            <div key={g} className={`rounded border px-3 py-2 text-sm ${gateStyle(rep.gates[g])}`}>
              <div className="text-[11px] opacity-70">{g} 门</div>
              <div className="font-mono">{rep.gates[g]}</div>
            </div>
          ))}
        </div>
      </header>
      <section className="rounded border border-gray-800 bg-[#111827] p-4">
        <h2 className="mb-3 font-semibold">五站状态</h2>
        <table className="w-full text-sm">
          <thead className="text-gray-500">
            <tr>
              <th className="text-left">站</th>
              <th className="text-left">状态</th>
              <th className="text-left">摘要</th>
            </tr>
          </thead>
          <tbody>
            {rep.stages.map((s) => (
              <tr key={s.name} className="border-t border-gray-800">
                <td className="py-2 font-mono">{s.name}</td>
                <td className={`py-2 ${stageStyle(s.status)}`}>{s.status}</td>
                <td className="py-2 text-gray-400">{s.summary}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="rounded border border-gray-800 bg-[#111827] p-4">
        <h2 className="mb-3 font-semibold">SHA-256 账目</h2>
        <div className="grid grid-cols-3 gap-4 text-sm">
          <div>输入文件：{Object.keys(rep.hashes.inputs).length}</div>
          <div>封板工件：{Object.keys(rep.hashes.artifacts).length}</div>
          <div>
            checked={rep.hash_check.checked}，mismatches={rep.hash_check.mismatches.length}，
            ok={String(rep.hash_check.ok)}
          </div>
        </div>
        {rep.hash_check.mismatches.length > 0 && (
          <ul className="mt-3 list-disc pl-5 text-sm text-red-400">
            {rep.hash_check.mismatches.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        )}
      </section>
      <section className="rounded border border-gray-800 bg-[#111827] p-4">
        <h2 className="mb-3 font-semibold">环境与来源</h2>
        <pre className="overflow-x-auto text-xs text-gray-400">
          {JSON.stringify(
            { environment: rep.environment, provenance: rep.provenance },
            null,
            2
          )}
        </pre>
      </section>
      <section className="rounded border border-gray-800 bg-[#111827] p-4">
        <div className="mb-3 flex gap-2">
          {(["md", "json", "files"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded px-3 py-1 text-sm ${
                tab === t ? "bg-blue-600" : "bg-gray-800"
              }`}
            >
              {t === "md" ? "Markdown" : t === "json" ? "JSON" : "Files"}
            </button>
          ))}
        </div>
        {tab === "md" && <pre className="whitespace-pre-wrap text-sm">{md}</pre>}
        {tab === "json" && (
          <pre className="max-h-96 overflow-auto text-xs">{JSON.stringify(rep, null, 2)}</pre>
        )}
        {tab === "files" && (
          <div className="space-y-2 text-sm">
            <a className="block text-blue-400" href={`/api/v1/runs/${runId}/report.json`} download>
              report.json
            </a>
            <a className="block text-blue-400" href={`/api/v1/runs/${runId}/report.md`} download>
              report.md
            </a>
          </div>
        )}
      </section>
      <footer className="rounded border border-amber-900/40 bg-amber-950/20 p-4 text-sm text-amber-200">
        {rep.boundaries.map((b) => (
          <div key={b}>• {b}</div>
        ))}
      </footer>
    </div>
  );
}
