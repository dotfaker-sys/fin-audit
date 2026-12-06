import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Runs from "./pages/Runs";
import NewRun from "./pages/NewRun";
import RunDetail from "./pages/RunDetail";

const nav = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/runs", label: "Runs", end: false },
  { to: "/new", label: "New Run", end: false },
];

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0b1220] text-gray-200">
        {/* 顶部固定免责声明（设计规范：所有页面可见） */}
        <div className="fixed inset-x-0 top-0 z-40 flex h-8 items-center justify-center border-b border-amber-900/40 bg-amber-950/40 px-4 text-center text-[11px] text-amber-200">
          绿灯只裁内部一致性，不代表公式验真或真实金融有效性。门状态硬钉：F=NOT_OPEN · D=BLOCKED · D1=PENDING（Web 与 CLI 同引擎同断言）。
        </div>

        {/* 桌面侧栏 240px；移动端隐藏 */}
        <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-gray-800 bg-[#0f172a] p-4 pt-12 md:flex">
          <div className="mb-6">
            <div className="flex items-baseline gap-2">
              <span className="text-lg font-bold tracking-wide">FIN-AUDIT</span>
              <span className="rounded bg-gray-800 px-1.5 py-0.5 font-mono text-[10px] text-gray-400">v1.4.0</span>
            </div>
            <div className="text-xs text-gray-500">验钞机，不是印钞机</div>
          </div>
          <nav className="space-y-1">
            {nav.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.end}
                className={({ isActive }) =>
                  `block rounded px-3 py-2 text-sm ${
                    isActive ? "bg-blue-600 text-white" : "text-gray-400 hover:bg-gray-800"
                  }`
                }
              >
                {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-auto space-y-2 text-[11px] leading-4 text-gray-600">
            <div>统计内核与 CLI 同一：Web 层零统计代码，报告权威形态为可复算的 report.json/md。</div>
            <div>不输出买卖信号 · 不预测价格 · 不训练模型 · 不接实盘。</div>
          </div>
        </aside>

        {/* 移动端底部 Tab */}
        <nav className="fixed inset-x-0 bottom-0 z-40 flex h-14 items-center justify-around border-t border-gray-800 bg-[#0f172a] md:hidden">
          {nav.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className={({ isActive }) =>
                `rounded px-4 py-2 text-sm ${isActive ? "bg-blue-600 text-white" : "text-gray-400"}`
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>

        <main className="px-4 pb-20 pt-12 md:ml-60 md:p-6">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/runs" element={<Runs />} />
            <Route path="/new" element={<NewRun />} />
            <Route path="/runs/:runId" element={<RunDetail />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
