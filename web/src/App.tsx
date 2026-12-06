import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import NewRun from "./pages/NewRun";
import RunDetail from "./pages/RunDetail";

const nav = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/new", label: "New Run", end: false },
];

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0b1220] text-gray-200">
        {/* 顶部固定免责声明（设计规范：所有页面可见） */}
        <div className="fixed inset-x-0 top-0 z-40 flex h-10 items-center justify-center border-b border-amber-900/40 bg-amber-950/30 px-4 text-center text-xs text-amber-200">
          绿灯只裁内部一致性，不代表公式验真或真实金融有效性。
        </div>

        {/* 桌面侧栏 240px；移动端隐藏 */}
        <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-gray-800 bg-[#0f172a] p-4 pt-14 md:flex">
          <div className="mb-6">
            <div className="text-lg font-bold">fin-audit</div>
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
          <div className="mt-auto text-[11px] leading-5 text-gray-600">
            门状态硬钉：F=NOT_OPEN · D=BLOCKED · D1=PENDING。Web 层与 CLI 同引擎同断言，
            不存在"网页版绿灯更多"。
          </div>
        </aside>

        {/* 移动端底部 Tab（设计规范：导航折叠） */}
        <nav className="fixed inset-x-0 bottom-0 z-40 flex h-14 items-center justify-around border-t border-gray-800 bg-[#0f172a] md:hidden">
          {nav.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className={({ isActive }) =>
                `rounded px-4 py-2 text-sm ${
                  isActive ? "bg-blue-600 text-white" : "text-gray-400"
                }`
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>

        <main className="px-4 pb-20 pt-16 md:ml-60 md:p-6 md:pt-20">
          <div className="mx-auto max-w-[1400px]">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/new" element={<NewRun />} />
              <Route path="/runs/:runId" element={<RunDetail />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  );
}
