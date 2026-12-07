import type { ReactNode } from "react";
import { QuestionCircleOutlined } from "@ant-design/icons";
import { Tooltip, Typography } from "antd";

const { Text } = Typography;

/** 人话词典（文案层，非统计）：键 = 术语，值 = 一句普通话解释。 */
export const GLOSSARY: Record<string, string> = {
  DSR: "Deflated Sharpe——把“试了很多次总能撞上一个高夏普”的运气扣掉之后，夏普还剩多少可信度。p 值越小，“运气解释不了这个成绩”的证据越强（行业惯例 0.05 以下算显著）。",
  PBO: "回测过拟合概率——如果好成绩是靠反复调参“撞”出来的，这个数字会偏高。越低越好。",
  SPA: "Hansen SPA——检验一篮子策略里是否真的有比基准强的，防止“全体平庸却硬挑出一个冠军”。",
  eval_lag:
    "信号日与执行日之间的交易日滞后（T+1 就是 1）。滞后太小可能偷看未来——这是数据完整性红线。",
  strict: "严格模式（--strict）：数据完整性违规直接阻断（rc=4），不给“带病通过”的机会。",
  hash: "SHA-256 指纹清单：每个输入文件一条。改过一个字节都会对不上——对不上就不可引用。",
  gates:
    "三扇门：F（公式对一手原文）、D（真实行情+来源核实）、D1（环境提交+六项回传）。绿灯只裁内部一致性，不代表策略真的有效。",
};

/** 术语 + 问号气泡（悬停看人话）。 */
export function Glossary({
  term,
  children,
}: {
  term: keyof typeof GLOSSARY | string;
  children?: ReactNode;
}) {
  const tip = GLOSSARY[term] ?? "";
  return (
    <span>
      {children ?? term}
      {tip && (
        <Tooltip title={tip} overlayInnerStyle={{ maxWidth: 320 }}>
          <QuestionCircleOutlined
            style={{ marginLeft: 4, fontSize: 11, color: "#8c8c8c", cursor: "help" }}
          />
        </Tooltip>
      )}
    </span>
  );
}

export function GlossaryHint() {
  return (
    <Text type="secondary" style={{ fontSize: 11 }}>
      灰色 ? 图标 = 名词的普通话解释；悬停即可查看。
    </Text>
  );
}
