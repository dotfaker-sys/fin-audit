import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Alert, Button, Card, Col, Row, Statistic, Table, Typography } from "antd";
import { PlayCircleOutlined, ReloadOutlined } from "@ant-design/icons";
import { api } from "../api/client";
import { GateBadge } from "../components/ui";

const { Text } = Typography;

export default function Dashboard() {
  const nav = useNavigate();
  const [demoBusy, setDemoBusy] = useState(false);
  const {
    data: runs,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["runs"],
    queryFn: () => api.runs(),
    retry: 2,
  });
  const { data: count } = useQuery({ queryKey: ["runsCount"], queryFn: () => api.runCount() });
  const { data: health } = useQuery({ queryKey: ["health"], queryFn: () => api.health() });
  const last = runs?.[0];

  async function startDemo() {
    setDemoBusy(true);
    try {
      nav(`/jobs/${(await api.startJobFixture(true)).job_id}`);
    } finally {
      setDemoBusy(false);
    }
  }

  const columns = [
    {
      title: "run_id",
      dataIndex: "run_id",
      key: "run_id",
      render: (v: string) => (
        <Link to={`/runs/${v}`} style={{ fontFamily: "JetBrains Mono, monospace" }}>
          {v}
        </Link>
      ),
    },
    {
      title: "时间",
      dataIndex: "created_at",
      key: "created_at",
      render: (v: string) => <Text type="secondary">{String(v).replace("T", " ")}</Text>,
    },
    {
      title: "数据",
      dataIndex: "data_kind",
      key: "data_kind",
      render: (v: string) => <Text type="secondary">{v}</Text>,
    },
    {
      title: "F / D / D1",
      key: "gates",
      render: (_: unknown, r: { gates: { F: string; D: string; D1: string } }) => (
        <span style={{ fontFamily: "JetBrains Mono, monospace" }}>
          <Text>{r.gates.F}</Text> / <Text>{r.gates.D}</Text> /{" "}
          <span style={{ color: "#8c8c8c" }}>{r.gates.D1}</span>
        </span>
      ),
    },
    {
      title: "站",
      dataIndex: "stages_pass",
      key: "stages",
      align: "right" as const,
      render: (v: number, r: { stages_total: number }) => (
        <span
          style={{
            color: v === r.stages_total ? "#d9d9d9" : "#8c8c8c",
            fontFamily: "JetBrains Mono, monospace",
          }}
        >
          {v}/{r.stages_total}
        </span>
      ),
    },
    {
      title: "hash",
      key: "hash",
      align: "right" as const,
      render: (_: unknown, r: { hash_ok: boolean; hash_checked: number }) => (
        <span
          style={{
            fontFamily: "JetBrains Mono, monospace",
            color: r.hash_ok ? "#d9d9d9" : "#ffffff",
          }}
        >
          {r.hash_ok ? "ok" : "MISMATCH"}·{r.hash_checked}
        </span>
      ),
    },
    {
      title: "rc",
      dataIndex: "rc",
      key: "rc",
      align: "right" as const,
      render: (v: number) => (
        <span
          style={{
            fontFamily: "JetBrains Mono, monospace",
            color: v === 0 ? "#d9d9d9" : "#ffffff",
          }}
        >
          {v}
        </span>
      ),
    },
    {
      title: "strict",
      dataIndex: "strict",
      key: "strict",
      align: "right" as const,
      render: (v: boolean) => <Text type="secondary">{v ? "ON" : "off"}</Text>,
    },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <Row justify="space-between" align="middle">
        <Typography.Title level={4} style={{ margin: 0 }}>
          Dashboard
        </Typography.Title>
        <Button
          icon={<PlayCircleOutlined />}
          onClick={startDemo}
          loading={demoBusy}
          title="跑一个内置合成样例，60 秒看完全流程；样例为合成面板，非真实数据"
        >
          60 秒演示（内置样例，非真实数据）
        </Button>
      </Row>

      {/* 使用流程（round-29：把断开的三层工具串成一条用户路径） */}
      <Card size="small">
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            flexWrap: "wrap",
            fontSize: 13,
            color: "#d9d9d9",
          }}
        >
          <span style={{ color: "#8c8c8c" }}>用它的路径：</span>
          <Button size="small" onClick={() => nav("/new")}>
            ① 新建审计（给数据）
          </Button>
          <span style={{ color: "#595959" }}>→</span>
          <Button size="small" onClick={() => nav("/jobs")}>
            ② 任务中心（看五站进度）
          </Button>
          <span style={{ color: "#595959" }}>→</span>
          <Button size="small" onClick={() => nav("/evidence")}>
            ③ 证据中心（验哈希/来源/门）
          </Button>
          <span style={{ color: "#595959" }}>→</span>
          <span style={{ color: "#8c8c8c" }}>④ 结论：可信 = 内部一致 + 可复核；≠ 会赚钱</span>
        </div>
      </Card>

      {/* 门三态（从 health API 读，round-32：不再硬编码——F=PASS 时 UI 跟着变） */}
      <Row gutter={[12, 12]}>
        {(["F", "D", "D1"] as const).map((g) => {
          const gateState = health?.gates?.[g as keyof typeof health.gates] ?? (g === "F" ? "PASS" : g === "D" ? "BLOCKED" : "PENDING");
          return (
            <Col xs={24} md={8} key={g}>
              <Card size="small">
                <div
                  style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}
                >
                  <div>
                    <div style={{ fontSize: 11, color: "#9aa4b2" }}>{g} 门</div>
                    <GateBadge
                      gate={g}
                      state={gateState}
                    />
                  </div>
                  <div style={{ fontSize: 11, color: "#6b7280", textAlign: "right", maxWidth: 150 }}>
                    {g === "F"
                      ? "公式逐符号对一手原文销案完成（round-32 签字）"
                      : g === "D"
                        ? "真实行情 + 来源核实 + D1 六项 + 独立复跑"
                        : "环境提交哈希与六项回传"}
                  </div>
                </div>
              </Card>
            </Col>
          );
        })}
      </Row>

      {/* KPI 行 */}
      <Row gutter={[12, 12]}>
        <Col xs={12} md={6}>
          <Card size="small">
            <Statistic title="审计总数（计数端点）" value={count?.total ?? "—"} precision={0} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card size="small">
            <Statistic
              title="最近 run 五站"
              value={last ? `${last.stages_pass}/${last.stages_total}` : "—"}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card size="small">
            <Statistic
              title="最近 rc"
              value={last?.rc ?? "—"}
              valueStyle={{ color: last && last.rc === 0 ? "#d9d9d9" : "#ffffff" }}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card size="small">
            <Statistic title="引擎版本" value={health?.version ?? "—"} />
          </Card>
        </Col>
      </Row>

      <Card
        size="small"
        title={
          <span>
            审计历史{" "}
            <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>
              run_id 由报告内容确定性派生；同输入追加新记录，不覆盖历史
            </span>
          </span>
        }
      >
        {isError && (
          <Alert
            type="error"
            showIcon
            style={{ marginBottom: 12 }}
            message="执行史加载失败（服务器可能刚重启）"
            action={
              <Button size="small" icon={<ReloadOutlined />} onClick={() => refetch()}>
                重试
              </Button>
            }
          />
        )}
        <Table
          rowKey="run_id"
          size="small"
          loading={isLoading}
          columns={columns}
          dataSource={runs ?? []}
          scroll={{ x: 640 }}
          pagination={{ pageSize: 10, showSizeChanger: false }}
        />
      </Card>

      <div
        style={{
          border: "1px solid #262626",
          background: "#141414",
          borderRadius: 6,
          padding: 12,
          fontSize: 12,
          color: "#8c8c8c",
        }}
      >
        绿灯只裁内部一致性，不代表公式验真或真实金融有效性。统计内核与 CLI 完全同一——Web
        层零统计代码。
      </div>
    </div>
  );
}
