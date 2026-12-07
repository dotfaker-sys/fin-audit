import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Panel } from "../components/ui";

const selCls =
  "rounded border border-gray-700 bg-gray-900 px-2 py-1 text-gray-300";

export default function Runs() {
  const [hashOk, setHashOk] = useState("");
  const [rc, setRc] = useState("");
  // round-33b 复查补齐：source/strict/search 筛选（后端参数早已存在，此前前端没接）
  const [source, setSource] = useState("");
  const [strict, setStrict] = useState("");
  const [search, setSearch] = useState("");
  const { data: runs, isLoading } = useQuery({
    queryKey: ["runs", hashOk, rc, source, strict, search],
    queryFn: () =>
      api.runs({ hash_ok: hashOk, rc, source, strict, search }),
  });
  const gateCls = (s: string) =>
    s === "PASS"
      ? "text-gray-300"
      : s === "BLOCKED" || s === "NOT_OPEN"
        ? "text-red-300"
        : "text-gray-500";
  return (
    <div className="space-y-5">
      <h1 className="text-xl font-bold">Runs</h1>
      <Panel
        title="审计历史（密集网格 · 筛选）"
        right={
          <div className="flex flex-wrap gap-2 text-xs">
            <select value={source} onChange={(e) => setSource(e.target.value)} className={selCls}>
              <option value="">数据：全部</option>
              <option value="synthetic_fixture">synthetic_fixture</option>
              <option value="unverified_upload">unverified_upload</option>
              <option value="vendor_snapshot">vendor_snapshot</option>
            </select>
            <select value={strict} onChange={(e) => setStrict(e.target.value)} className={selCls}>
              <option value="">strict：全部</option>
              <option value="true">ON</option>
              <option value="false">off</option>
            </select>
            <select value={hashOk} onChange={(e) => setHashOk(e.target.value)} className={selCls}>
              <option value="">hash 全部</option>
              <option value="true">ok</option>
              <option value="false">mismatch</option>
            </select>
            <select value={rc} onChange={(e) => setRc(e.target.value)} className={selCls}>
              <option value="">rc 全部</option>
              <option value="0">0</option>
              <option value="3">3</option>
              <option value="4">4</option>
            </select>
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="搜索 run_id / 数据…"
              className={`${selCls} w-36`}
            />
          </div>
        }
      >
        {isLoading && <div className="text-sm text-gray-500">Loading…</div>}
        {runs && runs.length === 0 && <div className="text-sm text-gray-500">无匹配记录。</div>}
        {runs && runs.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-xs">
              <thead className="text-gray-500">
                <tr>
                  <th className="pb-2 text-left">run_id</th>
                  <th className="pb-2 text-left">时间</th>
                  <th className="pb-2 text-left">数据</th>
                  <th className="pb-2 text-left">F / D / D1</th>
                  <th className="pb-2 text-left">verdict</th>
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
                      <Link to={`/runs/${r.run_id}`} className="text-gray-200 hover:underline">
                        {r.run_id}
                      </Link>
                    </td>
                    <td className="py-1.5 text-gray-400">{r.created_at.replace("T", " ")}</td>
                    <td className="py-1.5 text-gray-400">{r.data_kind}</td>
                    <td className="py-1.5">
                      <span className={gateCls(r.gates.F)}>{r.gates.F}</span>
                      <span className="mx-1 text-gray-600">/</span>
                      <span className={gateCls(r.gates.D)}>{r.gates.D}</span>
                      <span className="mx-1 text-gray-600">/</span>
                      <span className={gateCls(r.gates.D1)}>{r.gates.D1}</span>
                    </td>
                    <td className="py-1.5" title={r.verdict}>
                      {/* round-30 用户复核：verdict 每行同一句长句零信息量 → 状态 chip，原文进 hover */}
                      <span
                        className={
                          "inline-block rounded border px-2 py-0.5 text-[11px] " +
                          (r.stages_pass === r.stages_total && r.hash_ok && r.rc === 0
                            ? "border-gray-500 text-gray-200"
                            : "border-gray-700 text-gray-500")
                        }
                      >
                        {r.stages_pass === r.stages_total && r.hash_ok && r.rc === 0
                          ? "内部一致 ✓"
                          : "有待办"}
                      </span>
                    </td>
                    <td
                      className={`py-1.5 text-right ${r.stages_pass === r.stages_total ? "text-gray-200" : "text-gray-500"}`}
                    >
                      {r.stages_pass}/{r.stages_total}
                    </td>
                    <td
                      className={`py-1.5 text-right ${r.hash_ok ? "text-gray-200" : "text-white"}`}
                    >
                      {r.hash_ok ? "ok" : "MISMATCH"}·{r.hash_checked}
                    </td>
                    <td
                      className={`py-1.5 text-right ${r.rc === 0 ? "text-gray-200" : "text-white"}`}
                    >
                      {r.rc}
                    </td>
                    <td className="py-1.5 text-right text-gray-500">{r.strict ? "ON" : "off"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
