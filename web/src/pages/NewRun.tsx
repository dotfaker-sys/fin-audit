import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";

export default function NewRun() {
  const [config, setConfig] = useState<File | null>(null);
  const [data, setData] = useState<File | null>(null);
  const [strict, setStrict] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const nav = useNavigate();

  async function submit() {
    if (!config || !data) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.verify(config, data, strict);
      nav(`/runs/${res.run_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">新建审计</h1>
      <label className="block cursor-pointer rounded border border-dashed border-gray-700 p-6 text-center hover:border-gray-500">
        <input
          type="file"
          accept=".json"
          className="hidden"
          onChange={(e) => setConfig(e.target.files?.[0] ?? null)}
        />
        {config ? config.name : "选择 config.json（预注册配置）"}
      </label>
      <label className="block cursor-pointer rounded border border-dashed border-gray-700 p-6 text-center hover:border-gray-500">
        <input
          type="file"
          accept=".zip"
          className="hidden"
          onChange={(e) => setData(e.target.files?.[0] ?? null)}
        />
        {data ? data.name : "选择 data.zip（契约目录打包；最大 50MB）"}
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={strict}
          onChange={(e) => setStrict(e.target.checked)}
        />
        正式审计模式（--strict；默认开启——数据完整性违规将阻断并返回 rc=4）
      </label>
      {error && (
        <pre className="overflow-x-auto whitespace-pre-wrap rounded border border-red-900 bg-red-950/30 p-3 text-xs text-red-300">
          {error}
        </pre>
      )}
      <button
        onClick={submit}
        disabled={!config || !data || busy}
        className="rounded bg-blue-600 px-4 py-2 text-sm font-medium disabled:opacity-40"
      >
        {busy ? "运行中…（五站流水线，约 1 分钟）" : "开始审计"}
      </button>
      <p className="text-xs text-gray-500">
        Web 层只触发 CLI；统计内核仍在 fin_audit/ 中。门状态不会被 Web 层改写。
        data.zip 中的契约目录会原样存档于该 run 目录下——第三方可离线复算。
      </p>
    </div>
  );
}
