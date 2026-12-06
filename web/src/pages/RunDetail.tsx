import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Card, Col, Descriptions, Row, Statistic, Table, Typography, Button, Tag } from "antd";
import { ReloadOutlined } from "@ant-design/icons";
import { api } from "../api/client";
import { GateBadge } from "../components/ui";
import { DrawdownChart, EquityChart, SRBars } from "../components/charts";

const { Text, Title } = Typography;

type Stage = { name: string; status: string; summary: string; [k: string]: unknown };

function statsOf(stages: Stage[] | undefined) {
  const st = stages?.find((s) => s.name === "statistics") as
    | { channels?: { descriptive?: Record<string, number>; decision?: Record<string, unknown> }; matrix_info?: { n_active?: number; common_bars?: number; asset_ids?: string[] } }
    | undefined;
  return { desc: st?.channels?.descriptive ?? {}, decision: st?.channels?.decision ?? {}, matrix: st?.matrix_info ?? {} };
}

export default function RunDetail() {
  const { runId = "" } = useParams();
  const [tab, setTab] = useState<"md" | "json">("md");
  const qc = useQueryClient();
  const { data: rep, isLoading } = useQuery({
    queryKey: ["run", runId], queryFn: () => api.run(runId), enabled: !!runId,
  });
  const { data: md } = useQuery({
    queryKey: ["md", runId], queryFn: () => api.reportMd(runId), enabled: !!runId,
  });
  const { data: rets } = useQuery({
    queryKey: ["returns", runId], queryFn: () => api.returns(runId), enabled: !!runId,
  });
  if (isLoading) return <Typography.Text type="secondary">Loading…</Typography.Text>;
  if (!rep) return <Alert type="error" message="Run not found." />;

  const { desc, decision, matrix } = statsOf(rep.stages);
  const hashBad = !rep.hash_check.ok || rep.hash_check.mismatches.length > 0;

  const stageCols = [
    { title: "站", dataIndex: "name", key: "name",
      render: (v: string) => <Text code>{v}</Text> },
    { title: "状态", dataIndex: "status", key: "status",
      render: (v: string) => (
        <Tag>{v}</Tag>
      ) },
    { title: "摘要", dataIndex: "summary", key: "summary",
      render: (v: string) => <Text type="secondary">{v}</Text> },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {hashBad && (
        <Alert type="error" showIcon
               message="哈希账目异常"
               description={`checked=${rep.hash_check.checked}，mismatches=${rep.hash_check.mismatches.length} —— 输入或工件与记录哈希不一致，读数不可作为证据引用。`} />
      )}

      {/* 头部 */}
      <Row justify="space-between" align="top" gutter={[12, 12]}>
        <Col>
          <div style={{ fontSize: 11, color: "#9aa4b2" }}>run_id</div>
          <Title level={4} style={{ fontFamily: "JetBrains Mono, monospace", margin: 0 }}>{rep.run_id}</Title>
          <Typography.Paragraph type="secondary" style={{ marginTop: 6, maxWidth: 720 }}>{rep.verdict}</Typography.Paragraph>
        </Col>
        <Col style={{ display: "flex", gap: 8 }}>
          <GateBadge gate="F" state={rep.gates.F} />
          <GateBadge gate="D" state={rep.gates.D} />
          <GateBadge gate="D1" state={rep.gates.D1} />
        </Col>
      </Row>

      {/* KPI 行 */}
      <Row gutter={[12, 12]}>
        <Col xs={12} md={4}><Card size="small"><Statistic title="五站" value={rep.stages.filter((s) => s.status === "PASS").length}
          suffix={`/ ${rep.stages.length}`} valueStyle={{ color: "#d9d9d9" }} /></Card></Col>
        <Col xs={12} md={4}><Card size="small"><Statistic title="哈希账目" value={rep.hash_check.checked}
          suffix={rep.hash_check.ok ? "ok" : "FAIL"} valueStyle={{ color: rep.hash_check.ok ? "#d9d9d9" : "#ffffff" }} /></Card></Col>
        <Col xs={12} md={4}><Card size="small"><Statistic title="资产数" value={matrix.n_active ?? "—"}
          suffix={`bars ${matrix.common_bars ?? "—"}`} /></Card></Col>
        <Col xs={12} md={4}><Card size="small"><Statistic title="DSR p 值" value={typeof desc.dsr_p_value === "number" ? desc.dsr_p_value.toFixed(4) : "—"} />
          <div style={{ fontSize: 11, color: "#6b7280" }}>Deflated Sharpe（口径读数）</div></Card></Col>
        <Col xs={12} md={4}><Card size="small"><Statistic title="PBO" value={typeof desc.pbo === "number" ? desc.pbo.toFixed(4) : "—"} />
          <div style={{ fontSize: 11, color: "#6b7280" }}>回测过拟合概率（口径读数）</div></Card></Col>
        <Col xs={12} md={4}><Card size="small"><Statistic title="SPA consistent" value={typeof desc.spa_consistent === "number" ? desc.spa_consistent.toFixed(4) : "—"} />
          <div style={{ fontSize: 11, color: "#6b7280" }}>Hansen SPA（口径读数）</div></Card></Col>
      </Row>

      {/* 图表 */}
      <Card size="small" title={
        <span>累计净值（展示口径 ∏(1+ret)） <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>可视化，非审计结论</span></span>
      }>
        {rets ? <EquityChart assets={rets.assets} /> : <Typography.Text type="secondary">Loading…</Typography.Text>}
      </Card>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card size="small" title={
            <span>等权组合回撤 <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>1 − 净值/峰值（展示口径）</span></span>
          }>
            {rets ? <DrawdownChart assets={rets.assets} /> : <Typography.Text type="secondary">Loading…</Typography.Text>}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card size="small" title="资产年化夏普排名（展示口径 √252）">
            {rets ? <SRBars assets={rets.assets} /> : <Typography.Text type="secondary">Loading…</Typography.Text>}
          </Card>
        </Col>
      </Row>

      {/* 五站 + 决策通道 */}
      <Card size="small" title="五站流水线">
        <Table rowKey="name" size="small" columns={stageCols} dataSource={rep.stages} pagination={false} />
      </Card>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card size="small" title="SHA-256 账目"
                extra={<Button size="small" icon={<ReloadOutlined />}
                               onClick={async () => { await api.recompute(runId); qc.invalidateQueries(); }}>
                         现场重算</Button>}>
            <Row gutter={[8, 8]} style={{ marginBottom: 8 }}>
              <Col span={8}><Statistic title="输入文件" value={Object.keys(rep.hashes.inputs).length} /></Col>
              <Col span={8}><Statistic title="封板工件" value={Object.keys(rep.hashes.artifacts).length} /></Col>
              <Col span={8}><Statistic title="自检" value={rep.hash_check.ok ? "OK" : "FAIL"}
                valueStyle={{ color: rep.hash_check.ok ? "#d9d9d9" : "#ffffff" }} /></Col>
            </Row>
            <div style={{ maxHeight: 180, overflow: "auto" }}>
              {Object.entries(rep.hashes.inputs).map(([k, v]) => (
                <div key={k} style={{ display: "flex", justifyContent: "space-between", gap: 8, borderBottom: "1px solid #1f2937", padding: "3px 0", fontSize: 11 }}>
                  <Text type="secondary" style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{k}</Text>
                  <Text code style={{ flexShrink: 0 }}>{String(v).slice(0, 16)}…</Text>
                </div>
              ))}
            </div>
            {rep.hash_check.mismatches.length > 0 && (
              <ul style={{ marginTop: 8, paddingLeft: 16, fontSize: 12, color: "#ffffff" }}>
                {rep.hash_check.mismatches.map((m) => <li key={m}>{m}</li>)}
              </ul>
            )}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card size="small" title="决策通道（e-BH）">
            <Descriptions size="small" column={1} bordered>
              <Descriptions.Item label="通道">
                <Tag color="blue">{String(decision.channel ?? "decision")}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="k*（拒绝数）">
                <Text code>{String(decision.k_star ?? "—")}</Text>
              </Descriptions.Item>
              <Descriptions.Item label="阈值">
                <Text code>{String(decision.threshold ?? "—")}</Text>
              </Descriptions.Item>
              <Descriptions.Item label="拒绝集">
                <Text code>{JSON.stringify(decision.rejected ?? [])}</Text>
              </Descriptions.Item>
            </Descriptions>
            <Typography.Paragraph type="secondary" style={{ fontSize: 11, marginTop: 8, marginBottom: 0 }}>
              纯决策通道：不处理 filtration、不宣称 anytime-valid；与 DSR/PBO 描述性读数物理隔离。
            </Typography.Paragraph>
          </Card>
        </Col>
      </Row>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card size="small" title="环境">
            <Descriptions size="small" column={1}>
              {Object.entries(rep.environment).map(([k, v]) => (
                <Descriptions.Item key={k} label={<Text code style={{ fontSize: 10 }}>{k}</Text>}>
                  <Text code style={{ fontSize: 11 }}>{String(v)}</Text>
                </Descriptions.Item>
              ))}
            </Descriptions>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card size="small" title="数据来源（Provenance）">
            <Descriptions size="small" column={1}>
              {Object.entries(rep.provenance).map(([k, v]) => (
                <Descriptions.Item key={k} label={<Text code style={{ fontSize: 10 }}>{k}</Text>}>
                  <Text code style={{ fontSize: 11, wordBreak: "break-all" }}>{typeof v === "boolean" ? String(v) : String(v).slice(0, 120)}</Text>
                </Descriptions.Item>
              ))}
            </Descriptions>
          </Card>
        </Col>
      </Row>

      {/* 报告原文 */}
      <Card size="small" title="报告原文" extra={
        <span>
          {(["md", "json"] as const).map((t) => (
            <Button key={t} size="small" type={tab === t ? "primary" : "default"}
                    style={{ marginRight: 8 }} onClick={() => setTab(t)}>
              {t === "md" ? "Markdown" : "JSON"}
            </Button>
          ))}
          <a href={`/api/v1/runs/${runId}/report.json`} download>
            <Button size="small">下载 JSON</Button>
          </a>
          <a href={`/api/v1/runs/${runId}/report.md`} download>
            <Button size="small" style={{ marginLeft: 8 }}>下载 MD</Button>
          </a>
        </span>
      }>
        {tab === "md"
          ? <pre style={{ maxHeight: 400, overflow: "auto", whiteSpace: "pre-wrap", fontSize: 12 }}>{md}</pre>
          : <pre style={{ maxHeight: 400, overflow: "auto", fontSize: 11 }}>{JSON.stringify(rep, null, 2)}</pre>}
      </Card>

      {/* 边界声明 */}
      <Alert type="warning" message="边界声明（逐条）"
             description={<ul style={{ margin: 0, paddingLeft: 16 }}>
               {rep.boundaries.map((b) => <li key={b}>{b}</li>)}
             </ul>} />
    </div>
  );
}
