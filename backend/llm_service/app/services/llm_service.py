from __future__ import annotations

import json
from datetime import datetime
from typing import AsyncIterator

from app.clients.dmx_client import stream_text
from app.core.config import get_settings
from app.schemas.llm import LLMAnalyzeRequest, LLMAnalyzeResponse
from app.services.prompt_templates import build_prompt
from app.services.search_service import search_asset


async def analyze_asset(payload: LLMAnalyzeRequest) -> LLMAnalyzeResponse:
    settings = get_settings()
    now = datetime.now()
    results = await search_asset(name=payload.name, settings=settings)
    prompt = build_prompt(asset_name=payload.name, now=now, search_results=results)

    chunks: list[str] = []
    async for delta in stream_text(prompt=prompt, settings=settings):
        chunks.append(delta)

    return LLMAnalyzeResponse(
        name=payload.name,
        analysis_markdown="".join(chunks).strip(),
        sources=[r.url for r in results],
        as_of=now.isoformat(),
    )


async def analyze_asset_stream_with_status(payload: LLMAnalyzeRequest) -> AsyncIterator[str]:
    settings = get_settings()
    now = datetime.now()
    results = await search_asset(name=payload.name, settings=settings)
    yield "event: status\ndata: analyzing\n\n"
    prompt = build_prompt(asset_name=payload.name, now=now, search_results=results)
    meta = {"name": payload.name, "sources": [r.url for r in results]}
    yield f"event: meta\ndata: {json.dumps(meta, ensure_ascii=False)}\n\n"
    
    async for delta in stream_text(prompt=prompt, settings=settings):
        safe = delta.replace("\r", "")
        for line in safe.split("\n"):
            yield f"data: {line}\n"
        yield "\n"
        
    yield "event: done\ndata: {}\n\n"
