from __future__ import annotations

from datetime import datetime

from app.services.search_service import SearchResult


def build_prompt(*, asset_name: str, now: datetime, search_results: list[SearchResult]) -> str:
    search_block = _format_search(asset_name=asset_name, now=now, results=search_results)
    template = _analysis_template()
    return f"""你是一个面向投资研究的分析助手。你必须使用用户提供的联网信息与当下时间来做分析，并在文末给出明确的结论与风险提示。

当前时间（本地）：{now.strftime('%Y-%m-%d %H:%M:%S')}
分析标的：{asset_name}

{search_block}

{template}
"""


def _format_search(*, asset_name: str, now: datetime, results: list[SearchResult]) -> str:
    if not results:
        return "## 联网检索信息\n\n（本次未获取到可用的联网信息，请基于常识给出保守分析，并明确说明信息不足。）\n"

    lines: list[str] = []
    lines.append("## 联网检索信息")
    lines.append("")
    lines.append(f"以下信息用于提供‘时效性上下文’，抓取时间：{now.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    for idx, r in enumerate(results, start=1):
        lines.append(f"### 来源 {idx}: {r.title}")
        lines.append(f"URL: {r.url}")
        if r.snippet:
            lines.append(f"摘要: {r.snippet}")
        if r.fetched_text:
            excerpt = r.fetched_text[:1200].replace("```", "'''")
            lines.append("摘录:")
            lines.append("```text")
            lines.append(excerpt)
            lines.append("```")
        lines.append("")

    lines.append("### 你必须遵守")
    lines.append("- 只能根据以上来源进行‘最新事件/数据/政策/公告’层面的判断；不确定就写不确定。")
    lines.append("- 对每个关键结论在句末用 [来源编号] 标注，例如：‘……[2]’。")
    lines.append("")
    return "\n".join(lines)


def _analysis_template() -> str:
    return """## 分析输出（Markdown）

请严格按以下模板输出，不要省略标题。

### 1) 一句话结论
- （给出方向性判断：偏多/偏空/震荡/无法判断，并解释最关键的1-2个理由，带来源编号）

### 2) 最新信息与催化（时效性优先）
- 过去 24h / 7d 内最重要的 3-6 条事件（按重要性排序，每条写清：事件 → 影响路径 → 不确定性）

### 3) 价格行为与技术面（不使用未来函数）
- 结合你已知的常识解释：当前处于趋势/盘整/反转的哪种‘可能’状态
- 给出关键位：支撑/阻力/风险位（可以用区间表达；不确定可写‘需要看K线确认’）

### 4) 基本面/宏观/行业要点（按资产类别）
- 股票：财报、估值、行业景气、政策
- 加密：宏观流动性、链上/交易所资金、监管
- 贵金属：美元/利率/通胀预期/避险

### 5) 风险清单（务必具体）
- 列 5 条：哪些因素会让你的判断失效

### 6) 情景推演（3 档）
- 乐观/基准/悲观：触发条件、可能路径、观察指标

### 7) 可执行建议（仅供研究）
- 给出‘观察清单’与‘等待确认信号’，避免直接喊单

### 8) 信息可信度评分
- 0-100 分：说明打分理由（时效性、来源一致性、信息完整度）
"""

