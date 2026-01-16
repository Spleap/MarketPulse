import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas.llm import LLMAnalyzeRequest, LLMAnalyzeResponse
from app.services.llm_service import analyze_asset, analyze_asset_stream_with_status

router = APIRouter()


@router.post("/analyze", response_model=LLMAnalyzeResponse)
async def analyze(payload: LLMAnalyzeRequest) -> LLMAnalyzeResponse:
    return await analyze_asset(payload)


@router.post("/analyze/stream")
async def analyze_stream(payload: LLMAnalyzeRequest) -> StreamingResponse:
    async def event_gen():
        yield "event: status\ndata: searching\n\n"
        async for event in analyze_asset_stream_with_status(payload):
            yield event

    return StreamingResponse(event_gen(), media_type="text/event-stream")
