import { useEffect, useRef } from "react";
import { createChart, ColorType, LineStyle } from "lightweight-charts";
import type { AssetReturns } from "../api/client";

/** 黑白灰阶调色板（多资产靠明度区分；保持纯黑白 UI） */
const PALETTE = ["#ffffff", "#b8b8b8", "#8a8a8a", "#5f5f5f", "#d4d4d4", "#3f3f3f", "#9c9c9c"];

const DARK = {
  layout: {
    background: { type: ColorType.Solid, color: "transparent" },
    textColor: "#8c8c8c",
    fontFamily: "JetBrains Mono, ui-monospace, monospace",
  },
  grid: {
    vertLines: { color: "#1e1e1e" },
    horzLines: { color: "#1e1e1e" },
  },
  rightPriceScale: { borderColor: "#2e2e2e" },
  timeScale: { borderColor: "#2e2e2e" },
  crosshair: {
    vertLine: { color: "#5a5a5a", labelBackgroundColor: "#2e2e2e" },
    horzLine: { color: "#5a5a5a", labelBackgroundColor: "#2e2e2e" },
  },
};

/** 内部占位 id 的展示名（round-30 用户复核：面板别把内部键名当资产名亮出来） */
export function prettyAssetId(aid: string): string {
  return aid === "contract_assets" ? "等权组合" : aid;
}

/** 累计净值（展示口径：∏(1+ret)；非审计结论） */
export function EquityChart({ assets }: { assets: AssetReturns[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current || assets.length === 0) return;
    const chart = createChart(ref.current, {
      ...DARK,
      height: 320,
      autoSize: true,
      localization: { locale: "zh-CN" },
    });
    assets.slice(0, 7).forEach((a, i) => {
      let eq = 1;
      const pts = a.dates.map((d, k) => {
        eq *= 1 + a.rets[k];
        return { time: d, value: Number(eq.toFixed(6)) };
      });
      chart
        .addLineSeries({
          color: PALETTE[i % PALETTE.length],
          lineWidth: 2,
          priceLineVisible: false,
          lastValueVisible: assets.length <= 3,
        })
        .setData(pts);
    });
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [assets]);
  return (
    <div>
      <div ref={ref} className="h-[320px] w-full" />
      <div className="flex flex-wrap gap-4 pt-2 text-xs">
        {assets.slice(0, 7).map((a, i) => (
          <span key={a.asset_id} className="flex items-center gap-1.5">
            <span
              className="inline-block h-1 w-4 rounded"
              style={{ background: PALETTE[i % PALETTE.length] }}
            />
            <span className="font-mono text-gray-400">{prettyAssetId(a.asset_id)}</span>
          </span>
        ))}
        {assets.length > 7 && <span className="text-gray-600">+{assets.length - 7} 条未显示</span>}
      </div>
    </div>
  );
}

/** 等权组合回撤（展示口径：1 - eq/peak；非审计结论） */
export function DrawdownChart({ assets }: { assets: AssetReturns[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current || assets.length === 0) return;
    // 等权日收益 = 各资产同日收益均值（缺失日按各自序列对齐）
    const byDate = new Map<string, { sum: number; n: number }>();
    assets.forEach((a) =>
      a.dates.forEach((d, k) => {
        const cur = byDate.get(d) ?? { sum: 0, n: 0 };
        cur.sum += a.rets[k];
        cur.n += 1;
        byDate.set(d, cur);
      }),
    );
    const dates = [...byDate.keys()].sort();
    let eq = 1,
      peak = 1;
    const dd = dates.map((d) => {
      const { sum, n } = byDate.get(d)!;
      eq *= 1 + sum / n;
      peak = Math.max(peak, eq);
      return { time: d, value: Number((eq / peak - 1).toFixed(6)) };
    });
    const chart = createChart(ref.current, { ...DARK, height: 160, autoSize: true });
    const s = chart.addAreaSeries({
      lineColor: "#c8c8c8",
      lineWidth: 1,
      topColor: "rgba(200,200,200,0.16)",
      bottomColor: "rgba(200,200,200,0.02)",
      priceLineVisible: false,
      lastValueVisible: false,
    });
    s.setData(dd);
    s.createPriceLine({
      price: 0,
      color: "#595959",
      lineWidth: 1,
      lineStyle: LineStyle.Dashed,
      axisLabelVisible: false,
    });
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [assets]);
  return <div ref={ref} className="h-[160px] w-full" />;
}

/** 各资产年化夏普（展示口径 √252；横条排名，非审计结论） */
export function SRBars({ assets }: { assets: AssetReturns[] }) {
  const rows = assets
    .map((a) => {
      const m = a.rets.reduce((x, y) => x + y, 0) / a.rets.length;
      const sd = Math.sqrt(a.rets.reduce((x, y) => x + (y - m) ** 2, 0) / (a.rets.length - 1));
      return { id: a.asset_id, sr: sd > 0 ? (m / sd) * Math.sqrt(252) : 0 };
    })
    .sort((x, y) => y.sr - x.sr);
  const maxAbs = Math.max(0.02, ...rows.map((r) => Math.abs(r.sr)));
  return (
    <div className="space-y-1.5">
      {rows.map((r) => {
        const pct = (Math.abs(r.sr) / maxAbs) * 100;
        const pos = r.sr >= 0;
        return (
          <div key={r.id} className="flex items-center gap-2 text-xs">
            <span className="w-24 shrink-0 truncate font-mono text-gray-400">{prettyAssetId(r.id)}</span>
            <div className="relative h-3.5 flex-1 rounded-sm bg-gray-900">
              <div
                className="absolute inset-y-0 rounded-sm"
                style={{ width: `${pct}%`, background: pos ? "#d4d4d4" : "#4a4a4a" }}
              />
            </div>
            <span
              className="w-16 shrink-0 text-right font-mono tabular-nums"
              style={{ color: pos ? "#d9d9d9" : "#595959" }}
            >
              {r.sr >= 0 ? "+" : ""}
              {r.sr.toFixed(3)}
            </span>
          </div>
        );
      })}
      <div className="pt-1 text-[10px] text-gray-600">
        展示口径：年化夏普 =
        mean/std(ddof=1)·√252，仅可视化排序；统计裁决（DSR/PBO/SPA）见五站流水线。
      </div>
    </div>
  );
}
