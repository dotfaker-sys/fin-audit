import { useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import CopyToClipboard from "react-copy-to-clipboard";
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Popconfirm,
  Row,
  Statistic,
  Table,
  Typography,
  Tag,
  message,
} from "antd";
import {
  CopyOutlined,
  ReloadOutlined,
  FilePdfOutlined,
  GlobalOutlined,
  DeleteOutlined,
} from "@ant-design/icons";
import { api } from "../api/client";
import type { EChartsCoreOption } from "echarts/core";
import { GateBadge } from "../components/ui";
import { DrawdownChart, EquityChart, SRBars } from "../components/charts";
import { EChart, equalWeightDaily } from "../components/echarts";
import { Glossary } from "../components/glossary";

const { Text, Title } = Typography;

type Stage = { name: string; status: string; summary: string; [k: string]: unknown };

function statsOf(stages: Stage[] | undefined) {
  const st = stages?.find((s) => s.name === "statistics") as
    | {
        channels?: { descriptive?: Record<string, number>; decision?: Record<string, unknown> };
        matrix_info?: { n_active?: number; common_bars?: number; asset_ids?: string[] };
      }
    | undefined;
  return {
    desc: st?.channels?.descriptive ?? {},
    decision: st?.channels?.decision ?? {},
    matrix: st?.matrix_info ?? {},
  };
}

/** 人话版结论（纯文案层：只复述已出读数与边界，不新增判断）。 */
function plainVerdict(rep: {
  stages: Stage[];
  hash_check: { ok: boolean; mismatches: string[]; checked: number };
  desc: Record<string, number>;
}): string[] {
  const pass = rep.stages.filter((s) => s.status === "PASS").length;
  const lines: string[] = [];
  const failed = rep.stages.filter((s) => s.status !== "PASS");
  if (failed.length > 0) {
    lines.push(
      `流水线没有全部跑通：${failed.map((s) => s.name).join("、")} 站未通过（${failed[0].summary}）。这份读数不可引用。`,
    );
  } else if (!rep.hash_check.ok || rep.hash_check.mismatches.length > 0) {
    lines.push("输入或工件与记录哈希对不上——读数不可作为证据引用。");
  } else {
    lines.push(
      `流水线 ${pass}/5 全部跑通，报告自带 ${rep.hash_check.checked} 条 SHA-256 账目全部对得上——这份读数可以原样交给别人复核。`,
    );
  }
  lines.push(
    "三个数字怎么读：DSR p 值越小，“运气解释不了这个夏普”的证据越强；PBO 越低，靠反复调参撞出好成绩的嫌疑越小；SPA 检查是否真有策略比基准强。",
  );
  lines.push(
    "边界（不变）：以上只裁内部一致性——不代表公式验真，更不代表策略未来有效。F/D 两扇门只有外部世界能回答。",
  );
  return lines;
}

export default function RunDetail() {
  const { runId = "" } = useParams();
  const navigate = useNavigate();
  const [tab, setTab] = useState<"md" | "json">("md");
  const qc = useQueryClient();
  const pageRef = useRef<HTMLDivElement>(null);
  const [recomputing, setRecomputing] = useState(false);
  const [recomputeRes, setRecomputeRes] = useState<
    { ok: boolean; checked: number; mismatches: string[] } | null
  >(null);

  async function exportPdf() {
    if (!pageRef.current) return;
    message.loading({ content: "正在生成 PDF…", key: "pdf", duration: 0 });
    try {
      const [{ default: html2canvas }, { default: jsPDF }] = await Promise.all([
        import("html2canvas"),
        import("jspdf"),
      ]);
      const canvas = await html2canvas(pageRef.current, { backgroundColor: "#0a0a0a", scale: 2 });
      const pdf = new jsPDF({ orientation: "portrait", unit: "pt", format: "a4" });
      const w = pdf.internal.pageSize.getWidth();
      const h = (canvas.height * w) / canvas.width;
      pdf.addImage(canvas.toDataURL("image/png"), "PNG", 0, 0, w, h);
      pdf.save(`fin-audit-${runId}.pdf`);
      message.success({ content: "PDF 已生成", key: "pdf" });
    } catch (e) {
      message.error({
        content: `PDF 生成失败: ${e instanceof Error ? e.message : String(e)}`,
        key: "pdf",
      });
    }
  }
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
  const { data: rets } = useQuery({
    queryKey: ["returns", runId],
    queryFn: () => api.returns(runId),
    enabled: !!runId,
  });
  // round-33b 复查补齐：同族 diff + 数据健康（后端端点 round-33 已有，此前前端没接）
  const { data: sibs } = useQuery({
    queryKey: ["siblings", runId],
    queryFn: () => api.siblings(runId),
    enabled: !!runId,
  });
  const { data: health, error: healthErr } = useQuery({
    queryKey: ["dataHealth", runId],
    queryFn: () => api.dataHealth(runId),
    enabled: !!runId,
    retry: false,
  });
  if (isLoading) return <Typography.Text type="secondary">Loading…</Typography.Text>;
  if (!rep) return <Alert type="error" message="Run not found." />;

  const { desc, decision, matrix } = statsOf(rep.stages);
  const hashBad = !rep.hash_check.ok || rep.hash_check.mismatches.length > 0;

  const stageCols = [
    { title: "站", dataIndex: "name", key: "name", render: (v: string) => <Text code>{v}</Text> },
    { title: "状态", dataIndex: "status", key: "status", render: (v: string) => <Tag>{v}</Tag> },
    {
      title: "摘要",
      dataIndex: "summary",
      key: "summary",
      render: (v: string) => <Text type="secondary">{v}</Text>,
    },
  ];

  return (
    <div ref={pageRef} style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {hashBad && (
        <Alert
          type="error"
          showIcon
          message="哈希账目异常"
          description={`checked=${rep.hash_check.checked}，mismatches=${rep.hash_check.mismatches.length} —— 输入或工件与记录哈希不一致，读数不可作为证据引用。`}
        />
      )}

      {/* 头部 */}
      <Row justify="space-between" align="top" gutter={[12, 12]}>
        <Col>
          <div style={{ fontSize: 11, color: "#9aa4b2" }}>run_id</div>
          <Title level={4} style={{ fontFamily: "JetBrains Mono, monospace", margin: 0 }}>
            {rep.run_id}
          </Title>
          <CopyToClipboard text={rep.run_id}>
            <Button
              size="small"
              type="text"
              icon={<CopyOutlined />}
              onClick={() => message.success("run_id 已复制——发给复核人即可定位这份报告")}
            >
              复制
            </Button>
          </CopyToClipboard>
          <Typography.Paragraph type="secondary" style={{ marginTop: 6, maxWidth: 720 }}>
            {rep.verdict}
          </Typography.Paragraph>
        </Col>
        <Col style={{ display: "flex", gap: 8 }}>
          <Button size="small" icon={<FilePdfOutlined />} onClick={exportPdf}>
            导出 PDF
          </Button>
          {/* round-33b：单文件自包含 HTML（后端 round-33 已有，此前无入口） */}
          <a href={`/api/v1/runs/${runId}/html-report`} download>
            <Button size="small" icon={<GlobalOutlined />}>单文件 HTML</Button>
          </a>
          {/* round-33b：删除入口（fail-closed：需 FIN_AUDIT_API_KEY，未配置时后端拒绝） */}
          <Popconfirm
            title="删除这个执行目录？"
            description="本地 runs 目录连同报告/账目一起删除，不可恢复。审计结论不受影响（门状态在常量里，不在 run 里）。"
            okText="删除"
            okButtonProps={{ danger: true }}
            cancelText="取消"
            onConfirm={async () => {
              try {
                await api.deleteRun(runId);
                message.success("已删除");
                navigate("/runs");
              } catch (e) {
                message.error(`删除被拒：${e instanceof Error ? e.message : String(e)}`);
              }
            }}
          >
            <Button size="small" danger icon={<DeleteOutlined />}>删除</Button>
          </Popconfirm>
          <GateBadge gate="F" state={rep.gates.F} />
          <GateBadge gate="D" state={rep.gates.D} />
          <GateBadge gate="D1" state={rep.gates.D1} />
        </Col>
      </Row>

      {/* KPI 行（round-30 用户复核：DSR p 是第一眼读数——PBO/SPA 可能是好消息相，
          DSR 才是"扣运气后还剩多少"；PBO 在 n_effective 不足时显示"样本不足，不可读"） */}
      <Row gutter={[12, 12]}>
        <Col xs={12} md={4}>
          <Card size="small">
            <Statistic
              title={<Glossary term="DSR">DSR p 值（先看这个）</Glossary>}
              value={typeof desc.dsr_p_value === "number" ? desc.dsr_p_value.toFixed(4) : "—"}
              valueStyle={{
                color:
                  typeof desc.dsr_p_value === "number" && desc.dsr_p_value < 0.05
                    ? "#ffffff"
                    : "#d9d9d9",
              }}
            />
            <div style={{ fontSize: 11, color: "#6b7280" }}>
              扣运气后的夏普可信度（&lt;0.05 算显著）
            </div>
          </Card>
        </Col>
        <Col xs={12} md={4}>
          <Card size="small">
            <Statistic
              title={<Glossary term="PBO">PBO</Glossary>}
              value={
                typeof desc.n_effective === "number" && desc.n_effective < 30
                  ? "样本不足"
                  : typeof desc.pbo === "number"
                  ? desc.pbo.toFixed(4)
                  : "—"
              }
            />
            <div style={{ fontSize: 11, color: "#6b7280" }}>
              过拟合概率（n_effective&lt;30 时不可读，给 0 是误导）
            </div>
          </Card>
        </Col>
        <Col xs={12} md={4}>
          <Card size="small">
            <Statistic
              title={<Glossary term="SPA">SPA consistent</Glossary>}
              value={typeof desc.spa_consistent === "number" ? desc.spa_consistent.toFixed(4) : "—"}
            />
            <div style={{ fontSize: 11, color: "#6b7280" }}>Hansen SPA（口径读数）</div>
          </Card>
        </Col>
        <Col xs={12} md={4}>
          <Card size="small">
            <Statistic
              title="五站"
              value={rep.stages.filter((s) => s.status === "PASS").length}
              suffix={`/ ${rep.stages.length}`}
              valueStyle={{ color: "#d9d9d9" }}
            />
          </Card>
        </Col>
        <Col xs={12} md={4}>
          <Card size="small">
            <Statistic
              title={<Glossary term="hash">哈希账目</Glossary>}
              value={rep.hash_check.checked}
              suffix={rep.hash_check.ok ? "ok" : "FAIL"}
              valueStyle={{ color: rep.hash_check.ok ? "#d9d9d9" : "#ffffff" }}
            />
          </Card>
        </Col>
        <Col xs={12} md={4}>
          <Card size="small">
            <Statistic
              title="资产数"
              value={matrix.n_active ?? "—"}
              suffix={`bars ${matrix.common_bars ?? "—"}`}
            />
          </Card>
        </Col>
      </Row>

      {/* 人话版结论（文案层翻译，边界照抄） */}
      <Card size="small" title="人话版结论（这段话只是把上面读数翻译成普通话，不新增任何判断）">
        <ul
          style={{ margin: 0, paddingLeft: 18, lineHeight: "22px", fontSize: 13, color: "#d9d9d9" }}
        >
          {plainVerdict({ stages: rep.stages, hash_check: rep.hash_check, desc }).map((l, i) => (
            <li key={i}>{l}</li>
          ))}
        </ul>
      </Card>

      {/* 图表 */}
      <Card
        size="small"
        title={
          <span>
            累计净值（展示口径 ∏(1+ret)）{" "}
            <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>
              可视化，非审计结论
            </span>
          </span>
        }
      >
        {rets ? (
          <EquityChart assets={rets.assets} />
        ) : (
          <Typography.Text type="secondary">Loading…</Typography.Text>
        )}
      </Card>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card
            size="small"
            title={
              <span>
                等权组合回撤{" "}
                <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>
                  1 − 净值/峰值（展示口径）
                </span>
              </span>
            }
          >
            {rets ? (
              <DrawdownChart assets={rets.assets} />
            ) : (
              <Typography.Text type="secondary">Loading…</Typography.Text>
            )}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card size="small" title="资产年化夏普排名（展示口径 √252）">
            {rets ? (
              <SRBars assets={rets.assets} />
            ) : (
              <Typography.Text type="secondary">Loading…</Typography.Text>
            )}
          </Card>
        </Col>
      </Row>

      {/* ECharts（round-20）：日历热力图 + 收益分布（等权口径，展示层） */}
      {rets &&
        rets.assets.length > 0 &&
        (() => {
          const daily = equalWeightDaily(rets.assets);
          const dates = daily.map((d) => d.date);
          const beg = dates[0],
            end = dates[dates.length - 1];
          const calRange: [string, string] = [`${beg.slice(0, 4)}-01-01`, end];
          const maxAbs = Math.max(...daily.map((d) => Math.abs(d.ret)), 1e-6);
          const heatOption: EChartsCoreOption = {
            tooltip: {
              formatter: (p: unknown) => {
                const v = (p as { data?: unknown })?.data as [string, number] | undefined;
                return Array.isArray(v)
                  ? `${v[0]} 日收益 ${(Number(v[1]) * 100).toFixed(2)}%`
                  : "";
              },
            },
            visualMap: {
              min: -maxAbs,
              max: maxAbs,
              calculable: false,
              show: false,
              inRange: { color: ["#3a3a3a", "#141414", "#e8e8e8"] }, // 亏=暗灰，赚=白
            },
            calendar: {
              top: 30,
              left: 50,
              right: 20,
              cellSize: ["auto", 13],
              range: calRange,
              itemStyle: { color: "#1a1a1a", borderColor: "#0a0a0a" },
              yearLabel: { show: false },
              monthLabel: { color: "#8c8c8c", fontSize: 10 },
              dayLabel: { color: "#595959", fontSize: 9, firstDay: 1 },
              splitLine: { show: false },
            },
            series: [
              {
                type: "heatmap",
                coordinateSystem: "calendar",
                data: daily.map((d) => [d.date, d.ret]),
              },
            ],
          };
          const bins = 30;
          const lo = Math.min(...daily.map((d) => d.ret)),
            hi = Math.max(...daily.map((d) => d.ret));
          const w = (hi - lo) / bins || 1e-6;
          const counts = new Array<number>(bins).fill(0);
          daily.forEach((d) => {
            counts[Math.min(bins - 1, Math.floor((d.ret - lo) / w))] += 1;
          });
          const histOption: EChartsCoreOption = {
            tooltip: { trigger: "axis" },
            grid: { left: 40, right: 12, top: 12, bottom: 24 },
            xAxis: {
              type: "category",
              data: counts.map((_, i) => `${((lo + i * w) * 100).toFixed(1)}%`),
              axisLabel: { color: "#595959", fontSize: 9, interval: 5 },
              axisLine: { lineStyle: { color: "#333" } },
            },
            yAxis: {
              type: "value",
              axisLabel: { color: "#595959", fontSize: 9 },
              splitLine: { lineStyle: { color: "#1e1e1e" } },
            },
            series: [
              { type: "bar", data: counts, itemStyle: { color: "#b8b8b8" }, barCategoryGap: "10%" },
            ],
          };
          return (
            <Row gutter={[12, 12]}>
              <Col xs={24} lg={12}>
                <Card
                  size="small"
                  title="每日收益日历（等权口径 · 白=赚 / 灰=亏 · 展示层，非审计结论）"
                >
                  <EChart option={heatOption} height={200} />
                </Card>
              </Col>
              <Col xs={24} lg={12}>
                <Card size="small" title="每日收益分布（等权口径 · 展示层，非审计结论）">
                  <EChart option={histOption} height={200} />
                </Card>
              </Col>
            </Row>
          );
        })()}

      {/* 五站 + 决策通道 */}
      <Card size="small" title="五站流水线">
        <Table
          rowKey="name"
          size="small"
          columns={stageCols}
          dataSource={rep.stages}
          pagination={false}
        />
      </Card>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card
            size="small"
            title="SHA-256 账目"
            extra={
              <Button
                size="small"
                icon={<ReloadOutlined />}
                loading={recomputing}
                onClick={async () => {
                  setRecomputing(true);
                  try {
                    const res = await api.recompute(runId);
                    setRecomputeRes(res.hash_check);
                    qc.invalidateQueries();
                  } finally {
                    setRecomputing(false);
                  }
                }}
              >
                现场重算
              </Button>
            }
          >
            {/* round-30 用户复核：重算要直接显示 diff 结果，不能只刷新 */}
            {recomputeRes && (
              <Alert
                style={{ marginBottom: 8 }}
                type={recomputeRes.ok ? "success" : "error"}
                showIcon
                message={
                  recomputeRes.ok
                    ? `现场重算 ${recomputeRes.checked} 条哈希全部一致`
                    : `现场重算发现不一致 ${recomputeRes.mismatches.length} 条——读数不可作为证据引用`
                }
                description={
                  recomputeRes.mismatches.length > 0 ? (
                    <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12 }}>
                      {recomputeRes.mismatches.map((m) => (
                        <li key={m}>{m}</li>
                      ))}
                    </ul>
                  ) : undefined
                }
              />
            )}
            <Row gutter={[8, 8]} style={{ marginBottom: 8 }}>
              <Col span={8}>
                <Statistic title="输入文件" value={Object.keys(rep.hashes.inputs).length} />
              </Col>
              <Col span={8}>
                <Statistic title="封板工件" value={Object.keys(rep.hashes.artifacts).length} />
              </Col>
              <Col span={8}>
                <Statistic
                  title="自检"
                  value={rep.hash_check.ok ? "OK" : "FAIL"}
                  valueStyle={{ color: rep.hash_check.ok ? "#d9d9d9" : "#ffffff" }}
                />
              </Col>
            </Row>
            <div style={{ maxHeight: 180, overflow: "auto" }}>
              {Object.entries(rep.hashes.inputs).map(([k, v]) => (
                <div
                  key={k}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    gap: 8,
                    borderBottom: "1px solid #1f2937",
                    padding: "3px 0",
                    fontSize: 11,
                  }}
                >
                  <Text type="secondary" style={{ overflow: "hidden", textOverflow: "ellipsis" }}>
                    {k}
                  </Text>
                  <span style={{ display: "flex", alignItems: "center", gap: 2, flexShrink: 0 }}>
                    <Text code>{String(v).slice(0, 16)}…</Text>
                    <CopyToClipboard text={String(v)}>
                      <Button
                        size="small"
                        type="text"
                        icon={<CopyOutlined />}
                        onClick={() => message.success("完整哈希已复制")}
                        style={{ padding: 0 }}
                      />
                    </CopyToClipboard>
                  </span>
                </div>
              ))}
            </div>
            {rep.hash_check.mismatches.length > 0 && (
              <ul style={{ marginTop: 8, paddingLeft: 16, fontSize: 12, color: "#ffffff" }}>
                {rep.hash_check.mismatches.map((m) => (
                  <li key={m}>{m}</li>
                ))}
              </ul>
            )}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card size="small" title="决策通道（e-BH）">
            <Descriptions size="small" column={1} bordered>
              <Descriptions.Item label="通道">
                <Tag>{String(decision.channel ?? "decision")}</Tag>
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
            {/* round-30 用户复核：k*=1 对用户毫无信息量——给一句人话并划清口径 */}
            <Alert
              style={{ marginTop: 8 }}
              type="warning"
              showIcon={false}
              message={
                <span style={{ fontSize: 12 }}>
                  人话：这是 e-BH 多重检验通道——
                  {typeof desc.n_naive === "number"
                    ? `全部 ${desc.n_naive} 个候选假设里，只有 ${String(decision.k_star ?? 0)} 个过关。`
                    : "只有少数候选假设过关。"}{" "}
                  <b>它与上面的 DSR p 值是两套口径，不可混读</b>；"过关"是统计校正后的结论，
                  不是"策略被证明有效"。
                </span>
              }
            />
            <Typography.Paragraph
              type="secondary"
              style={{ fontSize: 11, marginTop: 8, marginBottom: 0 }}
            >
              纯决策通道：不处理 filtration、不宣称 anytime-valid；与 DSR/PBO 描述性读数物理隔离。
            </Typography.Paragraph>
          </Card>
        </Col>
      </Row>

      {/* round-33b：同族重跑 diff + 数据健康（同 Row 布局与上排一致） */}
      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card
            size="small"
            title={
              <span>
                同族重跑 diff{" "}
                <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>
                  同 content_run_id 的所有 exec · 展示层
                </span>
              </span>
            }
          >
            {sibs ? (
              sibs.siblings.length > 1 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead className="text-gray-500">
                      <tr>
                        <th className="pb-2 text-left">exec</th>
                        <th className="pb-2 text-right">DSR p</th>
                        <th className="pb-2 text-right">ΔDSR vs 本页</th>
                        <th className="pb-2 text-right">PBO</th>
                        <th className="pb-2 text-right">SPA</th>
                        <th className="pb-2 text-right">hash</th>
                        <th className="pb-2 text-right">rc</th>
                      </tr>
                    </thead>
                    <tbody className="font-mono tabular-nums">
                      {sibs.siblings.map((s) => {
                        const cur = sibs.siblings.find((x) => x.exec_id === rep.run_id);
                        const dd =
                          cur && typeof s.dsr_p_value === "number" && typeof cur.dsr_p_value === "number"
                            ? (s.dsr_p_value - cur.dsr_p_value).toFixed(4)
                            : "—";
                        const isSelf = s.exec_id === rep.run_id;
                        return (
                          <tr key={s.exec_id} className={isSelf ? "text-gray-200" : "text-gray-400"}>
                            <td className="py-1" style={{ color: isSelf ? "#e8e8e8" : undefined }}>
                              {isSelf ? "本页 · " : ""}
                              {s.exec_id.slice(-4)}
                            </td>
                            <td className="py-1 text-right">
                              {typeof s.dsr_p_value === "number" ? s.dsr_p_value.toFixed(4) : "—"}
                            </td>
                            <td className="py-1 text-right text-gray-500">{isSelf ? "—" : dd}</td>
                            <td className="py-1 text-right">
                              {typeof s.pbo === "number" ? s.pbo.toFixed(4) : "—"}
                            </td>
                            <td className="py-1 text-right">
                              {typeof s.spa_consistent === "number" ? s.spa_consistent.toFixed(3) : "—"}
                            </td>
                            <td className="py-1 text-right">{s.hash_ok ? "ok" : "FAIL"}</td>
                            <td className="py-1 text-right">{s.rc ?? "—"}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                  <Typography.Paragraph type="secondary" style={{ fontSize: 11, marginBottom: 0, marginTop: 6 }}>
                    同一配置重跑形成"族"——读数同号说明结论稳定，散乱大间距说明结果脆弱。族内对比是描述性的，不是新的检验。
                  </Typography.Paragraph>
                </div>
              ) : (
                <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                  同族只有本 exec（{sibs.content_run_id}-001）。同一配置再跑一次会出现 -002，形成可对比的族。
                </Typography.Text>
              )
            ) : (
              <Typography.Text type="secondary">Loading…</Typography.Text>
            )}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card
            size="small"
            title={
              <span>
                数据健康体检{" "}
                <span style={{ fontSize: 10, color: "#6b7280", fontWeight: 400 }}>
                  探针读数，非审计结论
                </span>
              </span>
            }
          >
            {health ? (
              <div>
                <Alert
                  style={{ marginBottom: 8 }}
                  type={health.overall.verdict.includes("压低") ? "warning" : "info"}
                  showIcon
                  message={health.overall.verdict}
                  description={
                    <span style={{ fontSize: 11 }}>
                      总观测 {health.overall.total_obs} · 零收益 {health.overall.zero_return_pct}% ·
                      极值日(|ret|&gt;10%) {health.overall.extreme_gt_10pct_count} 个
                    </span>
                  }
                />
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead className="text-gray-500">
                      <tr>
                        <th className="pb-2 text-left">资产</th>
                        <th className="pb-2 text-right">n</th>
                        <th className="pb-2 text-right">零收益%</th>
                        <th className="pb-2 text-right">极值</th>
                        <th className="pb-2 text-right">缺口&gt;5d</th>
                        <th className="pb-2 text-right">连相同</th>
                      </tr>
                    </thead>
                    <tbody className="font-mono tabular-nums">
                      {Object.entries(health.per_asset).map(([aid, v]) => (
                        <tr key={aid} className="text-gray-400">
                          <td className="py-1 text-gray-200">{aid}</td>
                          <td className="py-1 text-right">{v.n_obs}</td>
                          <td className="py-1 text-right">{(v.zero_return_ratio * 100).toFixed(1)}</td>
                          <td className={`py-1 text-right ${v.extreme_gt_10pct > 0 ? "text-white" : ""}`}>
                            {v.extreme_gt_10pct}
                          </td>
                          <td className="py-1 text-right">{v.calendar_gaps_gt_5d}</td>
                          <td className="py-1 text-right">{v.identical_consecutive}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {/* round-34：pandera 契约 schema 校验（形态级，非审计结论） */}
                {health.contract_check && (
                  <Typography.Paragraph type="secondary" style={{ fontSize: 11, marginTop: 8, marginBottom: 0 }}>
                    契约 schema（{health.contract_check.schema}）：{" "}
                    <Text code style={{ fontSize: 11 }}>
                      {health.contract_check.ok ? "通过" : `未通过 ${health.contract_check.failures.length} 项`}
                    </Text>
                    ——只裁数据形态，非审计结论。
                  </Typography.Paragraph>
                )}
              </div>
            ) : healthErr ? (
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                该 run 未存档 returns 数据，无法体检。
              </Typography.Text>
            ) : (
              <Typography.Text type="secondary">Loading…</Typography.Text>
            )}
          </Card>
        </Col>
      </Row>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={12}>
          <Card size="small" title="环境">
            <Descriptions size="small" column={1}>
              {Object.entries(rep.environment).map(([k, v]) => (
                <Descriptions.Item
                  key={k}
                  label={
                    <Text code style={{ fontSize: 10 }}>
                      {k}
                    </Text>
                  }
                >
                  <Text code style={{ fontSize: 11 }}>
                    {String(v)}
                  </Text>
                </Descriptions.Item>
              ))}
            </Descriptions>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card size="small" title="数据来源（Provenance）">
            <Descriptions size="small" column={1}>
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
                    {typeof v === "boolean" ? String(v) : String(v).slice(0, 120)}
                  </Text>
                </Descriptions.Item>
              ))}
            </Descriptions>
          </Card>
        </Col>
      </Row>

      {/* 报告原文 */}
      <Card
        size="small"
        title="报告原文"
        extra={
          <span>
            {(["md", "json"] as const).map((t) => (
              <Button
                key={t}
                size="small"
                type={tab === t ? "primary" : "default"}
                style={{ marginRight: 8 }}
                onClick={() => setTab(t)}
              >
                {t === "md" ? "Markdown" : "JSON"}
              </Button>
            ))}
            <a href={`/api/v1/runs/${runId}/review-bundle`} download>
              <Button size="small" type="primary" ghost>
                下载复核包 (zip)
              </Button>
            </a>
            <a href={`/api/v1/runs/${runId}/report.json`} download>
              <Button size="small">下载 JSON</Button>
            </a>
            <a href={`/api/v1/runs/${runId}/report.md`} download>
              <Button size="small" style={{ marginLeft: 8 }}>
                下载 MD
              </Button>
            </a>
          </span>
        }
      >
        {tab === "md" ? (
          <div style={{ maxHeight: 400, overflow: "auto", fontSize: 13 }} className="report-md">
            <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
              {md ?? ""}
            </ReactMarkdown>
          </div>
        ) : (
          <pre style={{ maxHeight: 400, overflow: "auto", fontSize: 11 }}>
            {JSON.stringify(rep, null, 2)}
          </pre>
        )}
      </Card>

      {/* 边界声明 */}
      <Alert
        type="warning"
        message="边界声明（逐条）"
        description={
          <ul style={{ margin: 0, paddingLeft: 16 }}>
            {rep.boundaries.map((b) => (
              <li key={b}>{b}</li>
            ))}
          </ul>
        }
      />
    </div>
  );
}
