import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Alert, Button, Card, Checkbox, Col, InputNumber, Radio, Row, Space, Statistic, Typography, Upload } from "antd";
import { InboxOutlined } from "@ant-design/icons";
import { api } from "../api/client";

const { Text, Title } = Typography;
const { Dragger } = Upload;

type Mode = "csv" | "contract";

interface IngestPreview {
  staging_id: string; assets: number; rows: number; calendar_days: number;
  eval_lag: number; dropped_tail_bars: number; calendar_source: string;
  meta_source: string; warnings: string[];
}

export default function NewRun() {
  const nav = useNavigate();
  const [mode, setMode] = useState<Mode>("csv");
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [evalLag, setEvalLag] = useState(1);
  const [preview, setPreview] = useState<IngestPreview | null>(null);
  const [ingErr, setIngErr] = useState("");
  const [config, setConfig] = useState<File | null>(null);
  const [data, setData] = useState<File | null>(null);
  const [strict, setStrict] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ingestCsv() {
    if (!csvFile) return;
    setBusy(true); setIngErr(""); setPreview(null);
    try {
      setPreview(await api.ingest(csvFile, evalLag));
    } catch (e) {
      setIngErr(e instanceof Error ? e.message : String(e));
    } finally { setBusy(false); }
  }

  async function runAudit() {
    setBusy(true); setError("");
    try {
      let jid: string;
      if (mode === "csv") {
        if (!preview) { setBusy(false); return; }
        jid = (await api.startJobStaging(preview.staging_id, strict)).job_id;
      } else {
        if (!config || !data) { setBusy(false); return; }
        jid = (await api.startJobUpload(config, data, strict)).job_id;
      }
      nav(`/jobs/${jid}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setBusy(false);
    }
  }

  const canRun = (mode === "csv" && preview) || (mode === "contract" && config && data);

  return (
    <div style={{ maxWidth: 860, margin: "0 auto", display: "flex", flexDirection: "column", gap: 20 }}>
      <Title level={4} style={{ margin: 0 }}>新建审计</Title>

      <Radio.Group value={mode} onChange={(e) => setMode(e.target.value)} buttonStyle="solid">
        <Radio.Button value="csv">① 我的收益 CSV（推荐）</Radio.Button>
        <Radio.Button value="contract">② 已有契约目录</Radio.Button>
      </Radio.Group>

      {mode === "csv" && (
        <Card size="small" title="第 1 步：上传回测收益 CSV">
          <Dragger accept=".csv" maxCount={1} style={{ background: "#0d1421" }}
                   beforeUpload={(f) => { setCsvFile(f); setPreview(null); setIngErr(""); return false; }}>
            <p style={{ fontSize: 32, color: "#595959", margin: 0 }}><InboxOutlined /></p>
            {csvFile ? <Text code>{csvFile.name}</Text> :
              <Text type="secondary">点击或拖入 CSV — wide（date,资产列…）或 long（asset,date,ret），列名自动识别</Text>}
          </Dragger>
          <Space style={{ marginTop: 12 }} align="center" wrap>
            <Text type="secondary">eval_lag（执行日滞后交易日数）</Text>
            <InputNumber min={1} max={10} value={evalLag} onChange={(v) => setEvalLag(v ?? 1)} />
            <Button onClick={ingestCsv} disabled={!csvFile || busy}>
              {busy && !preview ? "解析中…" : "识别数据并预览"}
            </Button>
          </Space>
          {ingErr && (
            <Alert type="error" style={{ marginTop: 12 }} showIcon
                   message="输入不合法" description={ingErr} />
          )}
          {preview && (
            <Card size="small" style={{ marginTop: 12 }} title="数据预览（执行前可见）">
              <Row gutter={[8, 8]}>
                <Col span={6}><Statistic title="资产" value={preview.assets} /></Col>
                <Col span={6}><Statistic title="观测" value={preview.rows} /></Col>
                <Col span={6}><Statistic title="日历日" value={preview.calendar_days} /></Col>
                <Col span={6}><Statistic title="尾部丢弃" value={preview.dropped_tail_bars} /></Col>
              </Row>
              <div style={{ marginTop: 10, fontSize: 12 }}>
                <div style={{ color: preview.calendar_source === "provided" ? "#d9d9d9" : "#8c8c8c" }}>
                  交易日历来源：{preview.calendar_source}
                  {preview.calendar_source !== "provided" && " —— 建议提供真实交易日历，否则非交易日对齐=error"}
                </div>
                <div style={{ color: preview.meta_source === "provided" ? "#d9d9d9" : "#8c8c8c" }}>
                  生命周期元数据：{preview.meta_source}
                  {preview.meta_source !== "provided" && " —— 幸存者偏差声明资格降级 HAND_PICKED_POOL_ONLY"}
                </div>
              </div>
            </Card>
          )}
        </Card>
      )}

      {mode === "contract" && (
        <Card size="small" title="契约目录上传">
          <Dragger accept=".json" maxCount={1} style={{ background: "#0d1421", marginBottom: 12 }}
                   beforeUpload={(f) => { setConfig(f); return false; }}>
            <p style={{ fontSize: 28, color: "#595959", margin: 0 }}><InboxOutlined /></p>
            {config ? <Text code>{config.name}</Text> : <Text type="secondary">config.json（预注册配置）</Text>}
          </Dragger>
          <Dragger accept=".zip" maxCount={1} style={{ background: "#0d1421" }}
                   beforeUpload={(f) => { setData(f); return false; }}>
            <p style={{ fontSize: 28, color: "#595959", margin: 0 }}><InboxOutlined /></p>
            {data ? <Text code>{data.name}</Text> : <Text type="secondary">data.zip（契约目录打包；最大 50MB）</Text>}
          </Dragger>
        </Card>
      )}

      <Card size="small">
        <Checkbox checked={strict} onChange={(e) => setStrict(e.target.checked)}>
          正式审计模式（--strict；默认开启——数据完整性违规将阻断并返回 rc=4）
        </Checkbox>
      </Card>

      {error && <Alert type="error" showIcon message="执行错误" description={error} />}

      <Button type="primary" size="large" onClick={runAudit} disabled={!canRun || busy}
              style={{ alignSelf: "flex-start" }}>
        {busy ? "提交中…" : "开始审计（异步任务 → 五站实时进度）"}
      </Button>

      <Text type="secondary" style={{ fontSize: 12 }}>
        执行为异步任务：提交后进入 Job 页，实时查看五站进度；刷新浏览器不丢失。
        Web 层只触发 CLI；统计内核仍在 fin_audit/ 中。门状态不会被 Web 层改写。
        data.zip 中的契约目录会原样存档于执行记录目录下——第三方可离线复算。
      </Text>
    </div>
  );
}
