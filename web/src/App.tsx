import { Suspense, lazy } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ConfigProvider, theme, Layout, Menu, Result, Button, Spin } from "antd";
import zhCN from "antd/locale/zh_CN";
import { ErrorBoundary } from "react-error-boundary";
import {
  DashboardOutlined,
  HistoryOutlined,
  FileSearchOutlined,
  RocketOutlined,
  PlayCircleOutlined,
} from "@ant-design/icons";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const Runs = lazy(() => import("./pages/Runs"));
const NewRun = lazy(() => import("./pages/NewRun"));
const RunDetail = lazy(() => import("./pages/RunDetail"));
const Jobs = lazy(() => import("./pages/Jobs"));
const JobDetail = lazy(() => import("./pages/JobDetail"));
const Evidence = lazy(() => import("./pages/Evidence"));

const { Sider, Content } = Layout;

const nav = [
  { key: "/", icon: <DashboardOutlined />, label: "总览" },
  { key: "/runs", icon: <HistoryOutlined />, label: "运行记录" },
  { key: "/jobs", icon: <RocketOutlined />, label: "任务中心" },
  { key: "/evidence", icon: <FileSearchOutlined />, label: "证据中心" },
  { key: "/new", icon: <PlayCircleOutlined />, label: "新建审计" },
];

export default function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        algorithm: theme.darkAlgorithm,
        token: {
          colorPrimary: "#ffffff",
          colorSuccess: "#bfbfbf",
          colorWarning: "#8c8c8c",
          colorError: "#e0e0e0",
          colorBgBase: "#0a0a0a",
          colorBgContainer: "#141414",
          colorBgElevated: "#1a1a1a",
          colorBorder: "#262626",
          colorBorderSecondary: "#1a1a1a",
          colorText: "#e8e8e8",
          colorTextSecondary: "#8c8c8c",
          colorTextTertiary: "#595959",
          borderRadius: 6,
          fontFamily: "-apple-system, 'PingFang SC', 'Noto Sans SC', 'Microsoft YaHei', sans-serif",
        },
        components: {
          Menu: {
            itemBg: "transparent",
            itemSelectedBg: "#1f1f1f",
            itemColor: "#8c8c8c",
            itemSelectedColor: "#ffffff",
            itemHoverBg: "#1a1a1a",
          },
          Table: { headerBg: "transparent", rowHoverBg: "#1a1a1a" },
          Card: { colorBgContainer: "#141414" },
        },
      }}
    >
      <BrowserRouter>
        <Layout style={{ minHeight: "100vh", background: "#0a0a0a" }}>
          <Sider
            width={220}
            style={{
              position: "fixed",
              top: 0,
              bottom: 0,
              left: 0,
              zIndex: 30,
              background: "#0a0a0a",
              borderRight: "1px solid #1a1a1a",
            }}
          >
            <div style={{ padding: "24px 20px 16px" }}>
              <div style={{ display: "flex", alignItems: "baseline", gap: 8 }}>
                <span style={{ fontSize: 15, fontWeight: 600, color: "#fff", letterSpacing: 0.5 }}>
                  fin-audit
                </span>
                <span
                  style={{
                    border: "1px solid #333",
                    borderRadius: 4,
                    padding: "0 6px",
                    fontSize: 10,
                    color: "#8c8c8c",
                    fontFamily: "JetBrains Mono, monospace",
                  }}
                >
                  v1.13.0
                </span>
              </div>
            </div>
            <Menu
              theme="dark"
              mode="inline"
              style={{ background: "transparent", borderInlineEnd: 0 }}
              items={nav}
            />
            <div
              style={{
                position: "absolute",
                bottom: 16,
                left: 20,
                right: 20,
                fontSize: 11,
                lineHeight: "15px",
                color: "#3a3a3a",
              }}
            >
              绿灯只裁内部一致性，不代表公式验真或真实金融有效性。
            </div>
          </Sider>

          <Layout style={{ marginLeft: 220, background: "#0a0a0a" }}>
            <Content style={{ padding: 28, maxWidth: 1200, width: "100%", margin: "0 auto" }}>
              <ErrorBoundary
                fallbackRender={({ error, resetErrorBoundary }) => (
                  <Result
                    status="error"
                    title="页面出错了"
                    subTitle={
                      error instanceof Error
                        ? error.message.slice(0, 200)
                        : String(error).slice(0, 200)
                    }
                    extra={
                      <Button type="primary" onClick={resetErrorBoundary}>
                        重试
                      </Button>
                    }
                  />
                )}
              >
                <Suspense
                  fallback={
                    <div style={{ display: "flex", justifyContent: "center", padding: 80 }}>
                      <Spin />
                    </div>
                  }
                >
                  <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/runs" element={<Runs />} />
                    <Route path="/new" element={<NewRun />} />
                    <Route path="/runs/:runId" element={<RunDetail />} />
                    <Route path="/jobs" element={<Jobs />} />
                    <Route path="/jobs/:jobId" element={<JobDetail />} />
                    <Route path="/evidence" element={<Evidence />} />
                  </Routes>
                </Suspense>
              </ErrorBoundary>
            </Content>
          </Layout>
        </Layout>
      </BrowserRouter>
    </ConfigProvider>
  );
}
