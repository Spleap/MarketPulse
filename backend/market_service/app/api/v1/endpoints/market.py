from fastapi import APIRouter

from app.schemas.market import KlineRequest, KlineResponse, PredictRequest, PredictResponse
from app.services.market_service import get_kline, predict

router = APIRouter()


@router.post("/kline", response_model=KlineResponse)
async def kline(payload: KlineRequest) -> KlineResponse:
    return await get_kline(payload)


@router.post("/predict", response_model=PredictResponse)
async def predict_endpoint(payload: PredictRequest) -> PredictResponse:
    return await predict(payload)

