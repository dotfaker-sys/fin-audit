import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Card, Table, Tag, Typography } from "antd";
import { api } from "../api/client";

const { Text } = Typography;

export default function Jobs() {
  const { data: jobs, isLoading } = useQuery({
    queryKey: ["jobs"],
    queryFn: () => api.jobs(),
    refetchInterval: 3000,
  });
  const cols = [
    {
      title: "job_id",
      dataIndex: "job_id",
      key: "job_id",
      render: (v: string) => (
        <Link to={`/jobs/${v}`} style={{ fontFamily: "JetBrains Mono, monospace" }}>
          {v}
        </Link>
      ),
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      key: "created_at",
      render: (v: string) => <Text type="secondary">{String(v).replace("T", " ")}</Text>,
    },
    {
      title: "说明",
      dataIndex: "label",
      key: "label",
      render: (v: string | undefined) => <Text type="secondary">{v}</Text>,
    },
    { title: "状态", dataIndex: "state", key: "state", render: (v: string) => <Tag>{v}</Tag> },
    {
      title: "当前站",
      dataIndex: "current_stage",
      key: "current_stage",
      render: (v: string | undefined) => <Text code>{v ?? "—"}</Text>,
    },
    {
      title: "执行记录 / rc",
      key: "exec",
      align: "right" as const,
      render: (_: unknown, j: { exec_id?: string; rc?: number }) =>
        j.exec_id ? (
          <span>
            <Link to={`/runs/${j.exec_id}`} style={{ fontFamily: "JetBrains Mono, monospace" }}>
              {j.exec_id}
            </Link>
            {typeof j.rc === "number" && <Text type="secondary"> · rc={j.rc}</Text>}
          </span>
        ) : (
          <Text type="secondary">—</Text>
        ),
    },
  ];
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        Job Center
      </Typography.Title>
      <Card
        size="small"
        title={
          <span>
            审计任务（异步 · 刷新浏览器可恢复）{" "}
            <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>
              每站进度由 run_verify progress 回调记录
            </span>
          </span>
        }
      >
        <Table
          rowKey="job_id"
          size="small"
          loading={isLoading}
          columns={cols}
          dataSource={jobs ?? []}
          pagination={{ pageSize: 10, showSizeChanger: false }}
        />
      </Card>
    </div>
  );
}
