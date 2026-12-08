const BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

export type GateState = "PASS" | "BLOCKED" | "PENDING";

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

export interface PreviewSeries {
  truncated: boolean;
  assets: AssetReturns[];
}

export interface IngestPreview {
  staging_id: string;
  assets: number;
  rows: number;
  calendar_days: number;
  eval_lag: number;
  dropped_tail_bars: number;
  calendar_source: string;
  meta_source: string;
  warnings: string[];
  preview_series?: PreviewSeries;
}

export interface FetchPreview extends IngestPreview {
  source: string;
  adjust_method: string;
  window: [string, string];
  source_id: string;
  failover_errors: Record<string, string>;
  codes: string[];
  fetch_at_utc: string;
  per_code: Array<{
    symbol: string;
    rows: number;
    date_range: [string, string];
    response_bytes_sha256: string;
  }>;
  crosscheck?: {
    schema: string;
    primary: string;
    secondary: string;
    caliber: string;
    tolerance: number;
    codes: string[];
    per_code: Array<{
      symbol: string;
      days_compared: number;
      max_rel_diff: number;
      verdict: string;
    }>;
    verdict: string;
    note: string;
  } | null;
}

export const api = {
  health: () =>
    req<{ service: string; version: string; gates: Record<string, string>; disclaimer: string }>(
      "/health",
    ),
  runs: (params?: {
    hash_ok?: string; rc?: string; source?: string; strict?: string; search?: string;
  }) => {
    const q = new URLSearchParams();
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== "") q.set(k, String(v));
      }
    }
    const s = q.toString();
    return req<RunSummary[]>(`/runs${s ? `?${s}` : ""}`);
  },
  runCount: () => req<{ total: number }>("/runs/count"),
  siblings: (id: string) =>
    req<{
      content_run_id: string;
      siblings: Array<{
        exec_id: string; rc: number | null; dsr_p_value: number | null;
        pbo: number | null; spa_consistent: number | null; hash_ok: boolean;
        created_at: string;
      }>;
    }>(`/runs/${id}/siblings`),
  dataHealth: (id: string) =>
    req<{
      schema: string;
      per_asset: Record<string, {
        n_obs: number; zero_return_ratio: number; extreme_gt_10pct: number;
        extreme_dates: string[]; calendar_gaps_gt_5d: number;
        identical_consecutive: number; min_ret: number; max_ret: number;
      }>;
      overall: { total_obs: number; zero_return_pct: number; extreme_gt_10pct_count: number; verdict: string };
      contract_check?: { ok: boolean; schema: string; failures: Array<{ column: string | null; check: string; failure_count: number; examples: string[] }> };
    }>(`/runs/${id}/data-health`),
  deleteRun: (id: string) =>
    req<{ deleted: string }>(`/runs/${id}`, { method: "DELETE" }),
  run: (id: string) => req<Report>(`/runs/${id}`),
  returns: (id: string) => req<{ assets: AssetReturns[]; rows: number }>(`/runs/${id}/returns`),
  ingest: async (file: File, evalLag: number, prereg?: { strategy_name?: string; n_naive?: number; benchmark?: string }) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("eval_lag", String(evalLag));
    if (prereg?.strategy_name) fd.append("strategy_name", prereg.strategy_name);
    if (prereg?.n_naive) fd.append("n_naive", String(prereg.n_naive));
    if (prereg?.benchmark) fd.append("benchmark", prereg.benchmark);
    const res = await fetch(`${BASE}/ingest`, { method: "POST", headers: headers(), body: fd });
    if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
    return res.json() as Promise<IngestPreview>;
  },
  fetchOnline: async (
    symbols: string,
    beg: string,
    end: string,
    adj: string,
    evalLag: number,
    source: string = "auto",
    crosscheck: string = "none",
  ) => {
    const fd = new FormData();
    fd.append("symbols", symbols);
    fd.append("beg", beg);
    fd.append("end", end);
    fd.append("adj", adj);
    fd.append("eval_lag", String(evalLag));
    fd.append("source", source);
    fd.append("crosscheck", crosscheck);
    const res = await fetch(`${BASE}/fetch`, { method: "POST", headers: headers(), body: fd });
    if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
    return res.json() as Promise<FetchPreview>;
  },
  startJobFixture: (strict: boolean) =>
    req<{ job_id: string }>("/jobs", {
      method: "POST",
      body: (() => {
        const fd = new FormData();
        fd.append("source", "fixture");
        fd.append("strict", String(strict));
        return fd;
      })(),
    }),
  startJobStaging: (stagingId: string, strict: boolean) =>
    req<{ job_id: string }>("/jobs", {
      method: "POST",
      body: (() => {
        const fd = new FormData();
        fd.append("source", "staging");
        fd.append("sid", stagingId);
        fd.append("strict", String(strict));
        return fd;
      })(),
    }),
  startJobUpload: (config: File, data: File, strict: boolean) =>
    req<{ job_id: string }>("/jobs", {
      method: "POST",
      body: (() => {
        const fd = new FormData();
        fd.append("source", "upload");
        fd.append("config", config);
        fd.append("data", data);
        fd.append("strict", String(strict));
        return fd;
      })(),
    }),
  jobs: () =>
    req<
      Array<{
        job_id: string;
        state: string;
        created_at: string;
        label?: string;
        exec_id?: string;
        rc?: number;
        error?: string;
        current_stage?: string;
      }>
    >("/jobs"),
  job: (id: string) =>
    req<{
      job_id: string;
      state: "running" | "done" | "error";
      created_at: string;
      label?: string;
      stages?: Record<string, string>;
      current_stage?: string;
      error?: string;
      exec_id?: string;
      rc?: number;
      gates?: Report["gates"];
      hash_check?: Report["hash_check"];
    }>(`/jobs/${id}`),
  reportMd: async (id: string) => {
    const res = await fetch(`${BASE}/runs/${id}/report.md`, { headers: headers() });
    if (!res.ok) throw new Error(await res.text());
    return res.text();
  },
  hashes: (id: string) =>
    req<{ hashes: Report["hashes"]; hash_check: Report["hash_check"] }>(`/runs/${id}/hashes`),
  recompute: (id: string) =>
    req<{ hash_check: Report["hash_check"]; note: string }>(`/runs/${id}/recompute-hashes`, {
      method: "POST",
      headers: headers(),
    }),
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
