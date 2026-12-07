import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import { BarChart, HeatmapChart } from "echarts/charts";
import {
  CalendarComponent,
  GridComponent,
  TooltipComponent,
  VisualMapComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";

echarts.use([
  BarChart,
  HeatmapChart,
  CalendarComponent,
  GridComponent,
  TooltipComponent,
  VisualMapComponent,
  CanvasRenderer,
]);

/** ECharts 按需注册薄包装（round-20）：黑白主题、自动销毁、跟随窗口 resize。 */
export function EChart({
  option,
  height = 220,
}: {
  option: echarts.EChartsCoreOption;
  height?: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = echarts.init(ref.current);
    chart.setOption(option);
    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("resize", onResize);
      chart.dispose();
    };
  }, [option]);
  return <div ref={ref} style={{ height, width: "100%" }} />;
}

/** 等权日收益序列（与 DrawdownChart 同一口径：缺失日按各自序列对齐后取均值）。 */
export function equalWeightDaily(assets: { dates: string[]; rets: number[] }[]) {
  const byDate = new Map<string, { sum: number; n: number }>();
  assets.forEach((a) =>
    a.dates.forEach((d, k) => {
      const cur = byDate.get(d) ?? { sum: 0, n: 0 };
      cur.sum += a.rets[k];
      cur.n += 1;
      byDate.set(d, cur);
    }),
  );
  return [...byDate.entries()]
    .sort((x, y) => (x[0] < y[0] ? -1 : 1))
    .map(([date, { sum, n }]) => ({ date, ret: sum / n }));
}
