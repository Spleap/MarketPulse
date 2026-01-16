from __future__ import annotations

from typing import AsyncIterator

from app.core.config import Settings
from app.core.errors import AppError


async def stream_text(*, prompt: str, settings: Settings) -> AsyncIterator[str]:
    if settings.llm_provider.lower() == "mock":
        for chunk in [
            "# 分析结果\n\n",
            "- 这是 mock 流式输出（用于本地联调/测试）\n",
            "- 真实环境请配置 `OPENAI_API_KEY` 并保持 `LLM_PROVIDER=dmx`\n",
        ]:
            yield chunk
        return

    provider = settings.llm_provider.lower().strip()

    if provider == "openrouter":
        if not settings.openrouter_api_key:
            for chunk in [
                "# 分析结果\n\n",
                "- 未配置 `OPENROUTER_API_KEY`，已自动回退到 mock 输出（用于保证前端可用）\n",
                "- 如需真实 LLM，请配置 `OPENROUTER_API_KEY` 并保持 `LLM_PROVIDER=openrouter`\n",
            ]:
                yield chunk
            return
    else:
        if not settings.openai_api_key:
            for chunk in [
                "# 分析结果\n\n",
                "- 未配置 `OPENAI_API_KEY`，已自动回退到 mock 输出（用于保证前端可用）\n",
                "- 如需真实 LLM，请配置 `OPENAI_API_KEY` 并保持 `LLM_PROVIDER=dmx`\n",
            ]:
                yield chunk
            return

    try:
        from openai import AsyncOpenAI  # type: ignore
    except Exception as e:  # pragma: no cover
        raise AppError(message="missing openai sdk", code="missing_dependency", status_code=500) from e

    try:
        if provider == "openrouter":
            client = AsyncOpenAI(api_key=settings.openrouter_api_key, base_url=settings.openrouter_base_url)
            model = settings.llm_model
            if "/" not in model and model.startswith("mimo"):
                model = f"minimax/{model}"
            stream = await client.chat.completions.create(
                model=model,
                stream=True,
                messages=[
                    {"role": "system", "content": "你是Market Pulse的金融市场分析助手。"},
                    {"role": "user", "content": prompt},
                ],
            )
            async for chunk in stream:
                delta = None
                try:
                    delta = chunk.choices[0].delta.content
                except Exception:
                    delta = None
                if delta:
                    yield str(delta)
        else:
            client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.dmx_base_url)
            response = await client.responses.create(
                model=settings.llm_model,
                input=prompt,
                stream=True,
                reasoning={"effort": settings.llm_reasoning_effort},
            )
            async for event in response:
                if getattr(event, "type", None) == "response.output_text.delta":
                    delta = getattr(event, "delta", "")
                    if delta:
                        yield str(delta)

    except Exception as e:
        yield f"\n\n[ERROR] LLM Request Failed: {str(e)}\n"
