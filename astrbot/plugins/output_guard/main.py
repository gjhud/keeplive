"""模型输出复读守卫。

在 ProviderOpenAIResponses._parse_response 外层检测模型输出：
1. 思考内容（reasoning_content）出现高重复时，只截短思考内容，正文照常保留；
2. 正文（completion_text）出现高重复且没有工具调用时，抛出 RepetitiveModelOutputError，
   由 AstrBot 的 provider fallback 机制切换到回退模型重新生成；
3. 正文高重复但仍带工具调用时，清空重复正文并保留工具调用，避免中间消息刷屏；
4. 响应 status=incomplete 且原因为 max_output_tokens 时，记录告警；若是普通正文被截断，
   在末尾补一条截断提示，避免静默截断。

不修改 display_reasoning_text、buffer_intermediate_messages 或任何模型配置。
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from astrbot.api import logger
from astrbot.api.star import Star, register
from astrbot.core.provider.sources.openai_responses_source import (
    ProviderOpenAIResponses,
)

PLUGIN_NAME = "output_guard"
MIN_CHARS = 2000
MIN_NONEMPTY_LINES = 20
TOP_N = 12
TOP_RATIO_THRESHOLD = 0.5
DISTINCT_RATIO_THRESHOLD = 0.3
TRUNCATION_NOTICE = "\n\n（系统提示：本次回复达到输出长度上限，后文已被截断。）"


class RepetitiveModelOutputError(RuntimeError):
    """模型输出陷入重复循环，需要切换回退模型重新生成。"""


def _line_stats(raw: str) -> tuple[list[str], Counter, list[tuple[str, int]]]:
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    counts = Counter(lines)
    return lines, counts, counts.most_common(TOP_N)


def analyze_repetition(text: str) -> dict[str, Any] | None:
    """返回重复统计；未命中返回 None。"""
    raw = (text or "").strip()
    if len(raw) < MIN_CHARS:
        return None

    lines, counts, top_items = _line_stats(raw)
    total_lines = len(lines)
    if total_lines >= MIN_NONEMPTY_LINES and top_items:
        distinct = len(counts)
        top_sum = sum(count for _, count in top_items)
        top_ratio = top_sum / total_lines
        distinct_ratio = distinct / total_lines
        top_line, top_count = top_items[0]

        if (
            top_ratio >= TOP_RATIO_THRESHOLD
            and distinct_ratio <= DISTINCT_RATIO_THRESHOLD
        ):
            return {
                "kind": "lines",
                "chars": len(raw),
                "lines": total_lines,
                "distinct_lines": distinct,
                "top_ratio": round(top_ratio, 3),
                "distinct_ratio": round(distinct_ratio, 3),
                "top_line": top_line[:60],
                "top_line_count": top_count,
            }

        if top_count >= 20 and distinct <= 20:
            return {
                "kind": "single-line-repeat",
                "chars": len(raw),
                "lines": total_lines,
                "distinct_lines": distinct,
                "top_ratio": round(top_ratio, 3),
                "distinct_ratio": round(distinct_ratio, 3),
                "top_line": top_line[:60],
                "top_line_count": top_count,
            }

    # 单行或极少换行的周期性复读，例如“发送图片发送图片发送图片……”
    sample = raw[:4000]
    for period in range(2, 65):
        comparable = len(sample) - period
        if comparable < 100:
            break
        same = sum(1 for a, b in zip(sample, sample[period:]) if a == b)
        periodicity = same / comparable
        if periodicity >= 0.85:
            return {
                "kind": "periodic",
                "chars": len(raw),
                "lines": total_lines,
                "period": period,
                "periodicity": round(periodicity, 3),
            }
    return None


def _reasoning_summary(original_len: int, stats: dict[str, Any]) -> str:
    if stats.get("kind") == "periodic":
        detail = f"周期约 {stats.get('period')} 字符、重复匹配度 {stats.get('periodicity')}"
    else:
        detail = (
            f"高频片段「{stats.get('top_line', '')}」出现 "
            f"{stats.get('top_line_count', '?')} 次"
        )
    return (
        f"（思考内容重复已拦截：原长 {original_len} 字符，{detail}；"
        "思考内容已截短，正文不受影响。）"
    )


def sanitize_llm_response(llm_response: Any) -> Any:
    """检测并处理单次模型响应。可能原地修改，也可能抛异常触发回退。"""
    text = llm_response.completion_text or ""
    think = llm_response.reasoning_content or ""
    text_stats = analyze_repetition(text)
    think_stats = analyze_repetition(think)

    if think_stats is not None:
        logger.warning(
            "[output_guard] 检测到思考内容重复：%s；已截短思考内容",
            think_stats,
        )
        llm_response.reasoning_content = _reasoning_summary(len(think), think_stats)

    raw = getattr(llm_response, "raw_completion", None)
    status = getattr(raw, "status", None) if raw is not None else None
    incomplete_details = (
        getattr(raw, "incomplete_details", None) if raw is not None else None
    )
    incomplete_reason = (
        getattr(incomplete_details, "reason", None)
        if incomplete_details is not None
        else None
    )
    tool_calls = bool(getattr(llm_response, "tools_call_name", None))

    if text_stats is not None:
        logger.warning("[output_guard] 检测到正文重复：%s", text_stats)
        if tool_calls:
            llm_response.completion_text = ""
            logger.warning(
                "[output_guard] 正文重复但存在工具调用，已清空重复正文并保留工具调用"
            )
        else:
            detail = (
                f"原长 {len(text)} 字符，高频片段「{str(text_stats.get('top_line', ''))[:20]}」"
                f"出现 {text_stats.get('top_line_count', '?')} 次"
                if text_stats.get("kind") != "periodic"
                else f"原长 {len(text)} 字符，周期约 {text_stats.get('period')} 字符"
            )
            raise RepetitiveModelOutputError(
                f"检测到模型输出重复循环（{detail}），已中止本次生成并切换回退模型。"
            )

    if status == "incomplete":
        logger.warning(
            "[output_guard] 模型响应未完成：status=incomplete reason=%s",
            incomplete_reason,
        )
        if (
            incomplete_reason == "max_output_tokens"
            and not tool_calls
            and text
            and "（系统提示：本次回复达到输出长度上限" not in text
        ):
            llm_response.completion_text = text.rstrip() + TRUNCATION_NOTICE
    return llm_response


def install_guard() -> None:
    """把守卫挂到 ProviderOpenAIResponses._parse_response；可重复调用。"""
    cls = ProviderOpenAIResponses
    original = getattr(cls, "_output_guard_original_parse_response", None)
    if original is None:
        original = cls._parse_response
        setattr(cls, "_output_guard_original_parse_response", original)

    async def guarded_parse_response(self, response, tools=None):
        llm_response = await original(self, response, tools)
        return sanitize_llm_response(llm_response)

    guarded_parse_response._output_guard_wrapped = True  # type: ignore[attr-defined]
    setattr(cls, "_parse_response", guarded_parse_response)
    logger.info(
        "[output_guard] 已挂载到 ProviderOpenAIResponses._parse_response（original=%s）",
        getattr(original, "__qualname__", repr(original)),
    )


# 模块导入时立即挂载，保证上传安装、插件重载后马上生效。
install_guard()


@register(
    "output_guard",
    "OpenCode",
    "模型输出复读守卫：正文复读时中止并回退，思考复读时截短",
    "1.0.0",
)
class OutputGuardPlugin(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        install_guard()
        logger.info(
            "[output_guard] 插件已加载：不修改 display_reasoning_text 与 buffer_intermediate_messages"
        )
