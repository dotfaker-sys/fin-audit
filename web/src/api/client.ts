const BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

export type GateState = "NOT_OPEN" | "BLOCKED" | "PENDING";

export interface Report {
  schema: string;
  run_id: string;
  verdict: string;
  gates: { F: GateState; D: GateState; D1: GateState; note: string };
  stages: Array<{
    name: string;
    status: "PASS" | "EXCEPTION" | "SKIP";
    summary: string;
    [k: string]: unknown;
  }>;
  environment: Record<string, string>;
  provenance: Record<string, unknown>;
  hashes: {
    inputs: Record<string, string>;
    artifacts: Record<string, string>;
    scope_note: string;
  };
  hash_check: {
    ok: boolean;
    checked: number;
    mismatches: string[];
    note: string;
  };
  boundaries: string[];
  [k: string]: unknown;
}

export interface RunSummary {
  run_id: string;
  created_at: string;
  data_kind: string;
  gates: { F: GateState; D: GateState; D1: GateState };
  stages_pass: number;
  stages_total: number;
  hash_ok: boolean;
  hash_checked: number;
  rc: number;
  verdict: string;
  strict: boolean;
}

function headers(): HeadersInit {
  return { "X-API-Key": localStorage.getItem("fin_audit_api_key") ?? "" };
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { ...headers(), ...(init?.headers ?? {}) },
  });
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json() as Promise<T>;
}

export interface AssetReturns {
  asset_id: string;
  dates: string[];
  rets: number[];
}

export const api = {
  health: () => req<{ service: string; version: string; gates: Record<string, string>; disclaimer: string }>("/health"),
  runs: () => req<RunSummary[]>("/runs"),
  run: (id: string) => req<Report>(`/runs/${id}`),
  returns: (id: string) =>
    req<{ assets: AssetReturns[]; rows: number }>(`/runs/${id}/returns`),
  reportMd: async (id: string) => {
    const res = await fetch(`${BASE}/runs/${id}/report.md`, { headers: headers() });
    if (!res.ok) throw new Error(await res.text());
    return res.text();
  },
  hashes: (id: string) =>
    req<{ hashes: Report["hashes"]; hash_check: Report["hash_check"] }>(
      `/runs/${id}/hashes`
    ),
  recompute: (id: string) =>
    req<{ hash_check: Report["hash_check"]; note: string }>(
      `/runs/${id}/recompute-hashes`,
      { method: "POST", headers: headers() }
    ),
  verify: async (config: File, data: File, strict: boolean) => {
    const fd = new FormData();
    fd.append("config", config);
    fd.append("data", data);
    if (strict) fd.append("strict", "true");
    const res = await fetch(`${BASE}/verify`, {
      method: "POST",
      headers: headers(),
      body: fd,
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{
      run_id: string;
      rc: number;
      gates: Report["gates"];
      stages: Report["stages"];
      hash_check: Report["hash_check"];
    }>;
  },
};
