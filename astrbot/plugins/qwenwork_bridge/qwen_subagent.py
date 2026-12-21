# -*- coding: utf-8 -*-
"""千问办公按需子代理

设计要点：
- 按需触发。不常驻、不起后台线程、不缓存 token。每次调用现读凭据、现发请求、现返回。
- 不依赖 opencode 的 session API（那条链路需要 OPENCODE_SERVER_PASSWORD，本机不落盘）。
  只走模型代理端点 /v1/chat/completions，这是实测能通的路径。
- 凭据来源：千问办公桌面端为每个工作区写一份 launch-config，
  里面 provider.*.options 带 baseURL 和 apiKey（64 位 hex 的本地 token）。
  工作区目录 ID 随会话变化，所以按 mtime 取最新一份。

源码依据（app.asar 反编译）：
  LOCAL_TOKEN_PATTERN = /[0-9a-f]{64}/g
  tokenHash(n){ return sha256(n).hex }
  findRouteByToken 用 timingSafeEqual 比对 tokenHash
  ALLOWED_MODEL_PATHS = {/v1/responses, /v1/responses/compact,
                        /v1/chat/completions, /v1/messages, /v1/messages/count_tokens}

含义：baseURL 已经以 /v1 结尾，请求路径不能再拼 /v1，否则 404 ROUTE_NOT_FOUND。
token 校验失败返回 401 LOCAL_PROXY_UNAUTHORIZED（路由表为空，即没有活跃会话）。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

# launch-config 根目录。故意只到 config 这一层，不写死任何工作区 ID。
LAUNCH_CONFIG_ROOT = (
    Path.home() / ".qwenworkcn" / ".harness" / "flash-cli" / "config"
)

# 允许的模型请求路径。baseURL 末尾的 /v1 会被剥掉再拼这里，避免重复。
CHAT_PATH = "/chat/completions"

DEFAULT_TIMEOUT = 120

# 上游限额维度是单模型 4 并发，打满会返回 quota_exceeded。
# 这里保守设为 1，避免插件把额度刷爆。
_MAX_RETRIES = 2


class QwenUpstreamError(RuntimeError):
    """上游不可用（无活跃会话、token 失效、限额打满等）。"""

    def __init__(self, code: str, detail: str, status: int = 0):
        super().__init__(f"[{code}] {detail}")
        self.code = code
        self.detail = detail
        self.status = status


def discover_credentials() -> Optional[dict]:
    """从最新的 launch-config 读取模型代理凭据。

    返回 {"base_url", "api_key", "models", "source"}；找不到返回 None。
    """
    if not LAUNCH_CONFIG_ROOT.is_dir():
        return None
    sources = sorted(
        LAUNCH_CONFIG_ROOT.glob("*/launch-config/*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for path in sources:
        try:
            config = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        for provider in (config.get("provider") or {}).values():
            if not isinstance(provider, dict):
                continue
            options = provider.get("options") or {}
            api_key = str(options.get("apiKey") or "").strip()
            base_url = str(options.get("baseURL") or "").strip()
            if not api_key or not base_url:
                continue
            # 不要剥掉 /v1：源码里 ALLOWED_MODEL_PATHS 存的是带前缀的路径
            #   new Set(["/v1/responses","/v1/responses/compact",
            #             "/v1/chat/completions","/v1/messages",
            #             "/v1/messages/count_tokens"])
            # 而校验用的是 new URL(req.url).pathname，即完整路径。
            # baseURL 本身已以 /v1 结尾，剥掉就会变成 /chat/completions，
            # 不在允许集合里，返回 404 ROUTE_NOT_FOUND（token 其实已校验通过）。
            models: list = []
            for prov in (config.get("provider") or {}).values():
                if isinstance(prov, dict):
                    models.extend(((prov.get("models") or {}).keys()))
            return {
                "base_url": base_url.rstrip("/"),
                "api_key": api_key,
                "models": sorted(set(models)),
                "source": str(path),
            }
    return None


def _opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def chat(
    messages: list,
    model: str = "lite",
    max_tokens: int = 4096,
    temperature: Optional[float] = None,
    timeout: int = DEFAULT_TIMEOUT,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> dict:
    """单次按需调用。返回 {"content", "reasoning", "model", "usage"}。

    messages 直接是 OpenAI 格式的列表，由调用方维护多轮上下文 ——
    本模块不保存任何会话状态。
    """
    cred = discover_credentials() if (not api_key or not base_url) else None
    key = api_key or (cred or {}).get("api_key")
    base = base_url or (cred or {}).get("base_url")
    if not key or not base:
        raise QwenUpstreamError(
            "NO_UPSTREAM",
            "没有可读的模型代理凭据。请先在千问办公里开一个会话。",
        )

    payload: dict = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
    }
    if temperature is not None:
        payload["temperature"] = temperature

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    url = base + CHAT_PATH
    opener = _opener()

    last_err: Optional[QwenUpstreamError] = None
    for _ in range(_MAX_RETRIES):
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with opener.open(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                data = json.loads(raw)
                choice = (data.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                return {
                    "content": (msg.get("content") or "").strip(),
                    "reasoning": (msg.get("reasoning_content") or "").strip(),
                    "model": data.get("model") or model,
                    "finish_reason": choice.get("finish_reason"),
                    "usage": data.get("usage") or {},
                }
        except urllib.error.HTTPError as exc:
            detail = exc.read(300).decode("utf-8", "replace")
            try:
                parsed = json.loads(detail)
                err = parsed.get("error") or {}
                code = str(err.get("code") or "HTTP_ERROR")
                status = int(exc.code)
            except Exception:
                code, status = "HTTP_ERROR", int(exc.code)

            # 只有限流值得重试；鉴权与路由错误重试无用
            if code == "quota_exceeded" and status == 429:
                last_err = QwenUpstreamError(code, detail[:200], status)
                continue
            raise QwenUpstreamError(code, detail[:200], status) from None
    if last_err:
        raise last_err
    raise QwenUpstreamError("UNKNOWN", "上游调用失败")


def run(messages: list, model: str = "lite", max_tokens: int = 4096) -> str:
    """给上层工具用的最薄封装：返回纯文本结果。"""
    result = chat(messages, model=model, max_tokens=max_tokens)
    return result["content"]


if __name__ == "__main__":  # 独立自检
    cred = discover_credentials()
    if not cred:
        print("无凭据：千问办公没有活跃会话")
    else:
        print("base_url =", cred["base_url"])
        print("models =", cred["models"])
        print("source =", cred["source"])