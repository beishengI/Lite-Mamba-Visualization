"""AI 模型服务网关（后端代理模式）

前端不直接访问模型服务，统一经本模块代理调用：
- LLM：Qwen3-VL-32B（OpenAI 兼容，/v1/chat/completions），默认 localhost:8000
- Embedding：BGE-M3（OpenAI 兼容，/v1/embeddings），默认 localhost:8001

两个服务部署在 HPC GPU 节点，通过 SSH 反向隧道映射到本机 localhost。
认证、超时、错误归一化在此统一处理。
"""

import json
import logging
from typing import Any, AsyncIterator, Optional, Union

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class AiUpstreamError(Exception):
    """模型服务上游错误（连接失败 / 非 200 响应等）"""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class AiService:
    """模型服务代理客户端"""

    @property
    def _headers(self) -> dict:
        if settings.AI_API_KEY:
            return {"Authorization": f"Bearer {settings.AI_API_KEY}"}
        return {}

    # ===== 健康检查 =====

    async def health(self) -> dict:
        """并行探测两个模型服务的 /health，返回聚合状态"""
        result: dict = {}
        for key, base_url in (
            ("llm", settings.LLM_BASE_URL),
            ("embedding", settings.EMBEDDING_BASE_URL),
        ):
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(f"{base_url}/health", headers=self._headers)
                    resp.raise_for_status()
                    data = resp.json()
                result[key] = {
                    "available": bool(data.get("ready")),
                    "model": data.get("model"),
                    "base_url": base_url,
                }
            except Exception as e:
                logger.warning("模型服务健康检查失败 [%s] %s: %s", key, base_url, e)
                result[key] = {
                    "available": False,
                    "model": None,
                    "base_url": base_url,
                    "error": "服务不可达，请确认 HPC 隧道已建立且服务已启动",
                }
        return result

    # ===== Chat（Qwen3-VL-32B）=====

    async def chat(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: str = "qwen3-vl-32b",
    ) -> dict:
        """调用 OpenAI 兼容 chat/completions，返回 {content, usage}

        messages 支持纯文本与多模态（content 为 list，image_url 仅支持 base64）。
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT) as client:
                resp = await client.post(
                    f"{settings.LLM_BASE_URL}/v1/chat/completions",
                    json=payload,
                    headers=self._headers,
                )
        except httpx.TimeoutException:
            raise AiUpstreamError("模型推理超时，请稍后重试或减小 max_tokens", 504)
        except httpx.HTTPError as e:
            raise AiUpstreamError(
                f"无法连接 LLM 服务（{settings.LLM_BASE_URL}）: {e}", 502
            )

        if resp.status_code != 200:
            raise AiUpstreamError(
                f"LLM 服务返回错误: {resp.status_code} {resp.text[:300]}",
                resp.status_code if 400 <= resp.status_code < 500 else 502,
            )

        data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            raise AiUpstreamError(f"LLM 响应格式异常: {str(data)[:300]}")

        return {"content": content, "usage": data.get("usage")}

    # ===== Chat 流式（逐 token SSE）=====

    async def chat_stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: str = "qwen3-vl-32b",
    ) -> AsyncIterator[str]:
        """调用 OpenAI 兼容 chat/completions（stream=True），逐 token  yield SSE 文本

        每个 yield 的字符串是纯文本 delta（不含 SSE 协议包装），
        由调用方（路由层）负责包装成 SSE 事件发给前端。
        生成结束后 raise StopAsyncIteration。
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        try:
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT) as client:
                async with client.stream(
                    "POST",
                    f"{settings.LLM_BASE_URL}/v1/chat/completions",
                    json=payload,
                    headers=self._headers,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        raise AiUpstreamError(
                            f"LLM 服务返回错误: {resp.status_code} {body.decode(errors='replace')[:300]}",
                            resp.status_code if 400 <= resp.status_code < 500 else 502,
                        )
                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            return
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            text = delta.get("content", "")
                            if text:
                                yield text
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
        except httpx.TimeoutException:
            raise AiUpstreamError("模型推理超时，请稍后重试或减小 max_tokens", 504)
        except httpx.HTTPError as e:
            raise AiUpstreamError(
                f"无法连接 LLM 服务（{settings.LLM_BASE_URL}）: {e}", 502
            )

    # ===== Embeddings（BGE-M3）=====

    async def embed(self, texts: Union[str, list[str]], model: str = "bge-m3") -> dict:
        """调用 OpenAI 兼容 embeddings，返回 {data, model, usage}"""
        payload: dict[str, Any] = {"model": model, "input": texts}
        try:
            async with httpx.AsyncClient(timeout=min(settings.AI_TIMEOUT, 60.0)) as client:
                resp = await client.post(
                    f"{settings.EMBEDDING_BASE_URL}/v1/embeddings",
                    json=payload,
                    headers=self._headers,
                )
        except httpx.TimeoutException:
            raise AiUpstreamError("Embedding 服务响应超时", 504)
        except httpx.HTTPError as e:
            raise AiUpstreamError(
                f"无法连接 Embedding 服务（{settings.EMBEDDING_BASE_URL}）: {e}", 502
            )

        if resp.status_code != 200:
            raise AiUpstreamError(
                f"Embedding 服务返回错误: {resp.status_code} {resp.text[:300]}",
                resp.status_code if 400 <= resp.status_code < 500 else 502,
            )

        return resp.json()


ai_service = AiService()
