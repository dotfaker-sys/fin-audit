import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Alert, Card, Spin, Steps, Tag, Typography } from "antd";
import { Link } from "react-router-dom";
import { api } from "../api/client";

const { Text, Title } = Typography;

const stageOrder = ["d_gate", "d4_sealed", "panel_split", "statistics", "aggregation"];
const stageLabel: Record<string, string> = {
  d_gate: "1. 数据契约检查", d4_sealed: "2. 封板件检查", panel_split: "3. 面板与切分",
  statistics: "4. 统计读数", aggregation: "5. 多种子聚合",
};

export default function JobDetail() {
  const { jobId = "" } = useParams();
  const { data: job } = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => api.job(jobId),
    enabled: !!jobId,
    refetchInterval: (q) => (q.state.data?.state === "running" ? 2000 : false),
  });
  if (!job) return <Spin />;
  const stages = job.stages ?? {};
  const stageState = (name: string) =>
    stages[name] === "PASS" ? "finish"
    : stages[name] === "EXCEPTION" ? "error"
    : job.current_stage === name && job.state === "running" ? "process"
    : job.state === "done" ? "finish" : "wait";

  return (
    <div style={{ maxWidth: 860, margin: "0 auto", display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <Title level={4} style={{ fontFamily: "JetBrains Mono, monospace", margin: 0 }}>{job.job_id}</Title>
        <Tag
             style={{ fontSize: 13, padding: "2px 12px" }}>{job.state}</Tag>
      </div>
      <Text type="secondary">{job.label} · {String(job.created_at).replace("T", " ")}</Text>

      <Card size="small" title="五站进度（每站进度回调实时记录）">
        <Steps
          direction="vertical"
          current={stageOrder.findIndex((n) => stageState(n) === "process")}
          items={stageOrder.map((name) => {
            const st = stageState(name);
            const rec = stages[name];
            return {
              key: name,
              title: stageLabel[name],
              status: st as "finish" | "process" | "wait" | "error",
              description: st === "finish" && rec
                ? <Text code style={{ color: rec === "PASS" ? "#d9d9d9" : "#ffffff" }}>{rec}</Text>
                : st === "process" ? <Text type="secondary">执行中…</Text> : undefined,
            };
          })}
        />
      </Card>

      {job.state === "error" && (
        <Alert type="error" showIcon message="任务失败"
               description={<pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{job.error}</pre>} />
      )}

      {job.state === "done" && job.exec_id && (
        <Alert type="success" showIcon message="审计完成 → 执行记录已归档"
               description={<span>
                 <Link to={`/runs/${job.exec_id}`} style={{ fontFamily: "JetBrains Mono, monospace" }}>{job.exec_id}</Link>
                 {typeof job.rc === "number" && <Text type="secondary"> · rc={job.rc}</Text>}
               </span>} />
      )}

      <Text type="secondary" style={{ fontSize: 12 }}>
        任务状态持久化于 web_jobs/；服务器重启会中断进行中的任务（诚实记档，不伪装恢复）。
        完成的任务刷新浏览器后仍可进入。
      </Text>
    </div>
  );
}
