import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Alert,
  Card,
  Col,
  Descriptions,
  Row,
  Statistic,
  Table,
  Typography,
  Button,
} from "antd";
import { CopyOutlined, ReloadOutlined } from "@ant-design/icons";
import CopyToClipboard from "react-copy-to-clipboard";
import { api } from "../api/client";
import { GateBadge } from "../components/ui";
import { Glossary } from "../components/glossary";

const { Text, Title } = Typography;

/** Evidence Center（round-26）：Hash / Provenance / Gates 三区——复核者的一站式证据页。 */
export default function Evidence() {
  const [runId, setRunId] = useState("");
  const { data: runs } = useQuery({ queryKey: ["runs"], queryFn: () => api.runs() });
  const {
    data: rep,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["run", runId],
    queryFn: () => api.run(runId),
    enabled: !!runId,
  });
  const hashRows = rep
    ? [
        ...Object.entries(rep.hashes.inputs).map(([k, v]) => ({
          key: k,
          kind: "输入",
          path: k,
          hash: v,
        })),
        ...Object.entries(rep.hashes.artifacts).map(([k, v]) => ({
          key: k,
          kind: "封板件",
          path: k,
          hash: v,
        })),
      ]
    : [];
  const cols = [
    { title: "类别", dataIndex: "kind", key: "kind", width: 80 },
    {
      title: "路径",
      dataIndex: "path",
      key: "path",
      render: (v: string) => (
        <Text code style={{ fontSize: 11 }}>
          {v}
        </Text>
      ),
    },
    {
      title: "SHA-256",
      dataIndex: "hash",
      key: "hash",
      render: (v: string) => (
        <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
          <Text code style={{ fontSize: 11 }}>
            {String(v).slice(0, 24)}…
          </Text>
          <CopyToClipboard text={String(v)}>
            <Button size="small" type="text" icon={<CopyOutlined />} style={{ padding: 0 }} />
          </CopyToClipboard>
        </span>
      ),
    },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <Title level={4} style={{ margin: 0 }}>
        证据中心（复核者入口）
      </Title>
      <Card size="small" title="选择执行记录">
        {/* 原生 select（同 NewRun：避开 antd v6 弹层僵尸实例问题；run 多时可用 Ctrl+F 或浏览器原生检索） */}
        <select
          value={runId}
          onChange={(e) => setRunId(e.target.value)}
          style={{ width: 420, padding: "5px 10px", borderRadius: 6,
                   border: "1px solid #262626", background: "#141414",
                   color: "#e8e8e8", fontSize: 14 }}
        >
          <option value="">选择 run（执行句柄）</option>
          {(runs ?? []).map((r) => (
            <option key={r.run_id} value={r.run_id}>{r.run_id}</option>
          ))}
        </select>
        {runId && (
          <Button
            size="small"
            icon={<ReloadOutlined />}
            style={{ marginLeft: 8 }}
            onClick={() => refetch()}
          >
            刷新
          </Button>
        )}
        <div style={{ marginTop: 8 }}>
          <Glossary term="hash">哈希账目</Glossary> · <Glossary term="gates">三扇门</Glossary> ·
          数据来源（Provenance）—— 第三方复核三件事：账目对得上、门如实钉、来源可复验。
        </div>
      </Card>

      {isError && (
        <Alert
          type="error"
          showIcon
          message="加载失败"
          action={<Button onClick={() => refetch()}>重试</Button>}
        />
      )}
      {isLoading && <Typography.Text type="secondary">Loading…</Typography.Text>}

      {rep && (
        <>
          <Card size="small" title="门状态（report.py 常量硬钉）">
            <Row gutter={[12, 12]}>
              <Col span={8}>
                <Card size="small">
                  <Statistic title="F 门" value={rep.gates.F} valueStyle={{ color: "#fff" }} />
                </Card>
              </Col>
              <Col span={8}>
                <Card size="small">
                  <Statistic title="D 门" value={rep.gates.D} valueStyle={{ color: "#fff" }} />
                </Card>
              </Col>
              <Col span={8}>
                <Card size="small">
                  <Statistic title="D1 门" value={rep.gates.D1} valueStyle={{ color: "#8c8c8c" }} />
                </Card>
              </Col>
            </Row>
            <div style={{ marginTop: 8 }}>
              <GateBadge gate="F" state={rep.gates.F} /> <GateBadge gate="D" state={rep.gates.D} />{" "}
              <GateBadge gate="D1" state={rep.gates.D1} />
            </div>
          </Card>

          <Card
            size="small"
            title={`SHA-256 账目（checked=${rep.hash_check.checked}，${rep.hash_check.ok ? "全部一致" : "存在不一致！"}`}
            extra={
              <CopyToClipboard text={JSON.stringify(rep.hashes.inputs, null, 1)}>
                <Button size="small" icon={<CopyOutlined />}>
                  复制全部输入哈希
                </Button>
              </CopyToClipboard>
            }
          >
            <Table
              rowKey="key"
              size="small"
              columns={cols}
              dataSource={hashRows}
              pagination={{ pageSize: 8, showSizeChanger: false }}
            />
            {rep.hash_check.mismatches.length > 0 && (
              <Alert
                type="error"
                showIcon
                style={{ marginTop: 8 }}
                message={`不一致 ${rep.hash_check.mismatches.length} 条——读数不可作为证据引用`}
                description={
                  <ul style={{ margin: 0, paddingLeft: 16 }}>
                    {rep.hash_check.mismatches.map((m) => (
                      <li key={m}>{m}</li>
                    ))}
                  </ul>
                }
              />
            )}
          </Card>

          <Card size="small" title="数据来源（Provenance）">
            <Descriptions size="small" column={1} bordered>
              {Object.entries(rep.provenance).map(([k, v]) => (
                <Descriptions.Item
                  key={k}
                  label={
                    <Text code style={{ fontSize: 10 }}>
                      {k}
                    </Text>
                  }
                >
                  <Text code style={{ fontSize: 11, wordBreak: "break-all" }}>
                    {typeof v === "object"
                      ? JSON.stringify(v).slice(0, 160)
                      : String(v).slice(0, 160)}
                  </Text>
                </Descriptions.Item>
              ))}
            </Descriptions>
          </Card>
        </>
      )}
    </div>
  );
}
