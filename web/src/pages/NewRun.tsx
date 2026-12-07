import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Col,
  Input,
  InputNumber,
  Radio,
  Row,
  Space,
  Statistic,
  Typography,
  Upload,
} from "antd";
import { CloudDownloadOutlined, DownloadOutlined, InboxOutlined } from "@ant-design/icons";
import { api } from "../api/client";
import type { IngestPreview, FetchPreview } from "../api/client";
import { EquityChart } from "../components/charts";
import { Glossary } from "../components/glossary";

const { Text, Title } = Typography;
const { Dragger } = Upload;

type Mode = "csv" | "fetch" | "contract";

function PreviewCard({ p }: { p: IngestPreview | FetchPreview }) {
  const fp = p as FetchPreview;
  return (
    <Card
      size="small"
      style={{ marginTop: 12 }}
      title="数据预览（执行前可见；曲线为展示口径，非审计结论）"
    >
      <Row gutter={[8, 8]}>
        <Col span={6}>
          <Statistic title="资产" value={p.assets} />
        </Col>
        <Col span={6}>
          <Statistic title="观测" value={p.rows} />
        </Col>
        <Col span={6}>
          <Statistic title="日历日" value={p.calendar_days} />
        </Col>
        <Col span={6}>
          <Statistic title="尾部丢弃" value={p.dropped_tail_bars} />
        </Col>
      </Row>
      {p.preview_series && p.preview_series.assets.length > 0 && (
        <div style={{ marginTop: 12 }}>
          <EquityChart assets={p.preview_series.assets} />
          {p.preview_series.truncated && (
            <Text type="secondary" style={{ fontSize: 11 }}>
              预览曲线按每资产最近 600 个观测截尾、最多展示 12 个资产——完整序列以执行记录为准。
            </Text>
          )}
        </div>
      )}
      <div style={{ marginTop: 10, fontSize: 12 }}>
        {fp.source && (
          <div style={{ color: "#d9d9d9" }}>
            数据源：{fp.source} · 口径={fp.adjust_method} · 窗口 {fp.window[0]} ~ {fp.window[1]} ·{" "}
            抓取 {String(fp.fetch_at_utc).replace("T", " ")}Z
          </div>
        )}
        <div style={{ color: p.calendar_source === "provided" ? "#d9d9d9" : "#8c8c8c" }}>
          交易日历来源：{p.calendar_source}
          {p.calendar_source !== "provided" && " —— 建议提供真实交易日历，否则非交易日对齐=error"}
        </div>
        <div style={{ color: p.meta_source === "provided" ? "#d9d9d9" : "#8c8c8c" }}>
          生命周期元数据：{p.meta_source}
          {p.meta_source !== "provided" && " —— 幸存者偏差声明资格降级 HAND_PICKED_POOL_ONLY"}
        </div>
        {fp.per_code && (
          <div style={{ marginTop: 6 }}>
            {fp.per_code.map((e) => (
              <div
                key={e.symbol}
                style={{ display: "flex", gap: 8, fontSize: 11, color: "#8c8c8c" }}
              >
                <Text code style={{ fontSize: 11 }}>
                  {e.symbol}
                </Text>
                <span>
                  {e.rows} 行 · {e.date_range[0]}~{e.date_range[1]} · sha256{" "}
                  {e.response_bytes_sha256.slice(0, 12)}…
                </span>
              </div>
            ))}
          </div>
        )}
        {/* round-31：双源对拍结果（raw 口径跨源对撞收盘价） */}
        {fp.crosscheck && (
          <div style={{ marginTop: 8, fontSize: 12 }}>
            <div style={{ color: fp.crosscheck.verdict.includes("全部一致") ? "#d9d9d9" : "#ffffff" }}>
              双源对拍：{fp.crosscheck.primary} ↔ {fp.crosscheck.secondary}（raw）——
              {fp.crosscheck.verdict}
            </div>
            {fp.crosscheck.per_code.map((c) => (
              <div key={c.symbol} style={{ fontSize: 11, color: "#8c8c8c" }}>
                {c.symbol}: 对比 {c.days_compared} 天 · 最大相对差 {c.max_rel_diff} · {c.verdict}
              </div>
            ))}
            <div style={{ fontSize: 11, color: "#595959" }}>{fp.crosscheck.note}</div>
          </div>
        )}
      </div>
    </Card>
  );
}

export default function NewRun() {
  const nav = useNavigate();
  const [mode, setMode] = useState<Mode>("csv");

  // 预注册卡（round-33）
  const [strategyName, setStrategyName] = useState("");
  const [preregNaive, setPreregNaive] = useState<number | null>(null);
  const [benchmark, setBenchmark] = useState("");

  // CSV 模式
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [evalLag, setEvalLag] = useState(1);
  const [preview, setPreview] = useState<IngestPreview | null>(null);
  const [ingErr, setIngErr] = useState("");

  // 在线抓取模式（默认窗口=最近两年：抓取的起点永远是"最新可得数据"，不是演示用的老窗口）
  // round-33 修复：toISOString() 返回 UTC——中国时区 UTC+8 差一天。改用本地日期格式。
  const _fmt = (d: Date) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const [codes, setCodes] = useState("600519, 000002");
  const [beg, setBeg] = useState(() => {
    const d = new Date();
    d.setFullYear(d.getFullYear() - 2);
    return _fmt(d);
  });
  const [end, setEnd] = useState(() => _fmt(new Date()));
  const [adj, setAdj] = useState("qfq");
  const [srcSel, setSrcSel] = useState("auto");
  const [crossSel, setCrossSel] = useState("none");
  const [fetched, setFetched] = useState<FetchPreview | null>(null);

  // 契约目录模式
  const [config, setConfig] = useState<File | null>(null);
  const [data, setData] = useState<File | null>(null);

  const [strict, setStrict] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ingestCsv() {
    if (!csvFile) return;
    setBusy(true);
    setIngErr("");
    setPreview(null);
    try {
      setPreview(await api.ingest(csvFile, evalLag, { strategy_name: strategyName, n_naive: preregNaive ?? undefined, benchmark }));
    } catch (e) {
      setIngErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function fetchOnline() {
    setBusy(true);
    setIngErr("");
    setFetched(null);
    try {
      setFetched(await api.fetchOnline(codes, beg, end, adj, evalLag, srcSel, crossSel));
    } catch (e) {
      setIngErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function runAudit() {
    setBusy(true);
    setError("");
    try {
      let jid: string;
      if (mode === "csv") {
        if (!preview) {
          setBusy(false);
          return;
        }
        jid = (await api.startJobStaging(preview.staging_id, strict)).job_id;
      } else if (mode === "fetch") {
        if (!fetched) {
          setBusy(false);
          return;
        }
        jid = (await api.startJobStaging(fetched.staging_id, strict)).job_id;
      } else {
        if (!config || !data) {
          setBusy(false);
          return;
        }
        jid = (await api.startJobUpload(config, data, strict)).job_id;
      }
      nav(`/jobs/${jid}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setBusy(false);
    }
  }

  const canRun =
    (mode === "csv" && preview) ||
    (mode === "fetch" && fetched) ||
    (mode === "contract" && config && data);

  return (
    <div
      style={{ maxWidth: 860, margin: "0 auto", display: "flex", flexDirection: "column", gap: 20 }}
    >
      <Title level={4} style={{ margin: 0 }}>
        新建审计
      </Title>

      {/* 业余友好：这是什么（纯文案层） */}
      <Card size="small">
        <div style={{ fontSize: 13, lineHeight: "22px", color: "#d9d9d9" }}>
          <Text strong>这是什么？</Text> 把你的回测收益交给一台“验钞机”——
          <Text type="secondary">
            ①选下面任一方式给数据 → ②点“开始审计”等它跑完五个检查站 →
            ③看三张“人话”数字：过拟合概率（PBO）、运气扣除后的夏普可信度（DSR）、策略是否真比基准强（SPA）。
          </Text>
          <div style={{ marginTop: 6 }}>
            <Text type="secondary">
              只验钞，不印钞：本工具不生成策略、不预测涨跌、不推荐买卖。 灰色{" "}
              <Text code style={{ fontSize: 10 }}>
                ?
              </Text>{" "}
              图标处悬停可看名词的普通话解释。
            </Text>
          </div>
        </div>
      </Card>

      <Radio.Group
        value={mode}
        onChange={(e) => {
          setMode(e.target.value);
          setIngErr("");
        }}
        buttonStyle="solid"
      >
        <Radio.Button value="csv">① 我的收益 CSV（推荐）</Radio.Button>
        <Radio.Button value="fetch">② 在线抓取（A股 · 腾讯源）</Radio.Button>
        <Radio.Button value="contract">③ 已有契约目录</Radio.Button>
      </Radio.Group>

      {mode === "csv" && (
        <Card
          size="small"
          title="第 1 步：上传回测收益数据（CSV 或 Excel，业余友好）"
          extra={
            <Button size="small" icon={<DownloadOutlined />} href="/api/v1/sample-csv" download>
              没有数据？下载示例 CSV 试试
            </Button>
          }
        >
          <Dragger
            accept=".csv,.xlsx,.xls"
            maxCount={1}
            style={{ background: "#0d1421" }}
            beforeUpload={async (f) => {
              const name = f.name.toLowerCase();
              if (name.endsWith(".xlsx") || name.endsWith(".xls")) {
                try {
                  const XLSX = await import("xlsx");
                  const buf = await f.arrayBuffer();
                  const wb = XLSX.read(buf, { type: "array" });
                  const csv = XLSX.utils.sheet_to_csv(wb.Sheets[wb.SheetNames[0]]);
                  const csvFile = new File([csv], f.name.replace(/\.(xlsx|xls)$/i, ".csv"), {
                    type: "text/csv",
                  });
                  setCsvFile(csvFile);
                  setPreview(null);
                  setIngErr("");
                } catch (e) {
                  setIngErr(`Excel 解析失败: ${e instanceof Error ? e.message : String(e)}`);
                }
              } else {
                setCsvFile(f);
                setPreview(null);
                setIngErr("");
              }
              return false;
            }}
          >
            <p style={{ fontSize: 32, color: "#595959", margin: 0 }}>
              <InboxOutlined />
            </p>
            {csvFile ? (
              <Text code>{csvFile.name}（Excel 已自动转为 CSV）</Text>
            ) : (
              <Text type="secondary">
                点击或拖入 CSV / Excel — wide（date,资产列…）或
                long（asset,date,ret），列名自动识别；Excel 首个工作表自动转 CSV
              </Text>
            )}
          </Dragger>
          <Space style={{ marginTop: 12 }} align="center" wrap>
            <Text type="secondary">
              <Glossary term="eval_lag">eval_lag（执行日滞后交易日数）</Glossary>
            </Text>
            <InputNumber min={1} max={10} value={evalLag} onChange={(v) => setEvalLag(v ?? 1)} />
            <Button onClick={ingestCsv} disabled={!csvFile || busy}>
              {busy && !preview ? "解析中…" : "识别数据并预览"}
            </Button>
          </Space>
          {/* round-33 预注册卡 */}
          <Card size="small" style={{ marginTop: 12, background: "#141414" }}
                title={<Text type="secondary" style={{ fontSize: 11 }}>预注册卡（选填——统计学上最重要的一步：n_naive 是 DSR 公式的试验数）</Text>}>
            <Space wrap>
              <Input placeholder="策略名称" value={strategyName} onChange={(e) => setStrategyName(e.target.value)}
                     style={{ width: 180 }} size="small" />
              <InputNumber placeholder="试验数（默认 4）" min={2} max={1000}
                           value={preregNaive} onChange={(v) => setPreregNaive(v)}
                           style={{ width: 150 }} size="small" />
              <Input placeholder="基准描述" value={benchmark} onChange={(e) => setBenchmark(e.target.value)}
                     style={{ width: 180 }} size="small" />
            </Space>
          </Card>
          {ingErr && (
            <Alert
              type="error"
              style={{ marginTop: 12 }}
              showIcon
              message="输入不合法"
              description={ingErr}
            />
          )}
          {preview && <PreviewCard p={preview} />}
        </Card>
      )}

      {mode === "fetch" && (
        <Card size="small" title="第 1 步：在线抓取 A 股日线（腾讯 ifzq fqkline；无需 API key）">
          <Space direction="vertical" style={{ width: "100%" }} size={10}>
            <div>
              <Text type="secondary">
                股票代码（6 位数字，逗号分隔，最多 8 只，如 600519, 000002）
              </Text>
              <Input
                value={codes}
                onChange={(e) => setCodes(e.target.value)}
                placeholder="600519, 000002"
              />
            </div>
            <Space wrap>
              <div>
                <Text type="secondary">起始日 </Text>
                <Input
                  type="date"
                  value={beg}
                  onChange={(e) => setBeg(e.target.value)}
                  style={{ width: 150 }}
                />
              </div>
              <div>
                <Text type="secondary">结束日 </Text>
                <Input
                  type="date"
                  value={end}
                  onChange={(e) => setEnd(e.target.value)}
                  style={{ width: 150 }}
                />
              </div>
              <div>
                <Text type="secondary">复权口径</Text>
                <br />
                {/* 原生 select：antd v6 弹层在本页存在"打开即自闭"的僵尸实例问题（见 STATUS），原生控件零弹层零风险 */}
                <select
                  value={adj}
                  onChange={(e) => {
                    const v = e.target.value;
                    setAdj(v);
                    if (v !== "raw" && srcSel === "sina") setSrcSel("auto");
                  }}
                  style={{ width: 190, padding: "5px 10px", borderRadius: 6,
                           border: "1px solid #262626", background: "#141414",
                           color: "#e8e8e8", fontSize: 14 }}
                >
                  <option value="qfq">qfq 前复权（默认）</option>
                  <option value="hfq">hfq 后复权</option>
                  <option value="raw">raw 不复权</option>
                </select>
              </div>
              <div>
                <Text type="secondary">数据源（拥堵时整单切换，不混源）</Text>
                <br />
                <select
                  value={srcSel}
                  onChange={(e) => setSrcSel(e.target.value)}
                  style={{ width: 220, padding: "5px 10px", borderRadius: 6,
                           border: "1px solid #262626", background: "#141414",
                           color: "#e8e8e8", fontSize: 14 }}
                >
                  <option value="auto">自动（优先腾讯，失败切新浪）</option>
                  <option value="tencent">腾讯 ifzq（三口径）</option>
                  <option value="sina">新浪（仅未复权 raw）</option>
                </select>
              </div>
              <div>
                <Text type="secondary">双源对拍（仅 raw；第二源对撞收盘价）</Text>
                <br />
                <select
                  value={crossSel}
                  onChange={(e) => setCrossSel(e.target.value)}
                  style={{ width: 200, padding: "5px 10px", borderRadius: 6,
                           border: "1px solid #262626", background: "#141414",
                           color: "#e8e8e8", fontSize: 14 }}
                >
                  <option value="none">不对拍</option>
                  <option value="raw">对拍（raw 口径）</option>
                </select>
              </div>
            </Space>
            <Space align="center" wrap>
              <Text type="secondary">eval_lag（默认 1 = T+1 执行纪律）</Text>
              <InputNumber min={1} max={10} value={evalLag} onChange={(v) => setEvalLag(v ?? 1)} />
              <Button icon={<CloudDownloadOutlined />} onClick={fetchOnline} disabled={busy}>
                {busy ? "抓取中…" : "抓取并预览（出生证随契约归档）"}
              </Button>
            </Space>
            <Text type="secondary" style={{ fontSize: 11 }}>
              抓取即出生证：来源 / 接口 URL / 抓取时间 / 原始字节 SHA-256 随契约归档并进 report
              哈希账目。 注意：前/后复权是数据商绑定的（腾讯 qfq ≠ 其他源
              qfq）；换源/换口径属预注册级变更。
            </Text>
          </Space>
          {ingErr && (
            <Alert
              type="error"
              style={{ marginTop: 12 }}
              showIcon
              message="抓取/建契约失败"
              description={ingErr}
            />
          )}
          {fetched && <PreviewCard p={fetched} />}
        </Card>
      )}

      {mode === "contract" && (
        <Card size="small" title="契约目录上传">
          <Dragger
            accept=".json"
            maxCount={1}
            style={{ background: "#0d1421", marginBottom: 12 }}
            beforeUpload={(f) => {
              setConfig(f);
              return false;
            }}
          >
            <p style={{ fontSize: 28, color: "#595959", margin: 0 }}>
              <InboxOutlined />
            </p>
            {config ? (
              <Text code>{config.name}</Text>
            ) : (
              <Text type="secondary">config.json（预注册配置）</Text>
            )}
          </Dragger>
          <Dragger
            accept=".zip"
            maxCount={1}
            style={{ background: "#0d1421" }}
            beforeUpload={(f) => {
              setData(f);
              return false;
            }}
          >
            <p style={{ fontSize: 28, color: "#595959", margin: 0 }}>
              <InboxOutlined />
            </p>
            {data ? (
              <Text code>{data.name}</Text>
            ) : (
              <Text type="secondary">data.zip（契约目录打包；最大 50MB）</Text>
            )}
          </Dragger>
        </Card>
      )}

      <Card size="small">
        <Checkbox checked={strict} onChange={(e) => setStrict(e.target.checked)}>
          <Glossary term="strict">
            正式审计模式（--strict；默认开启——数据完整性违规将阻断并返回 rc=4）
          </Glossary>
        </Checkbox>
      </Card>

      {error && <Alert type="error" showIcon message="执行错误" description={error} />}

      <Button
        type="primary"
        size="large"
        onClick={runAudit}
        disabled={!canRun || busy}
        style={{ alignSelf: "flex-start" }}
      >
        {busy ? "提交中…" : "开始审计（异步任务 → 五站实时进度）"}
      </Button>

      <Text type="secondary" style={{ fontSize: 12 }}>
        执行为异步任务：提交后进入 Job 页，实时查看五站进度；完成后自动进入执行记录页。 Web 层只触发
        CLI；统计内核仍在 fin_audit/ 中。门状态不会被 Web 层改写。
        {mode === "fetch" && " 在线抓取的契约目录会原样存档于执行记录目录下——第三方可离线复算。"}
      </Text>
    </div>
  );
}
