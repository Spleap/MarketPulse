from enum import Enum

from pydantic import BaseModel, Field


class AssetType(str, Enum):
    a_share = "a_share"
    crypto = "crypto"
    us_stock = "us_stock"
    hk_stock = "hk_stock"
    metals = "metals"


class Interval(str, Enum):
    m1 = "1min"
    m5 = "5min"
    h1 = "1h"
    h10 = "10h"


class KlineRequest(BaseModel):
    type: AssetType
    name: str = Field(min_length=1)
    interval: str = Field(min_length=1)


class Kline(BaseModel):
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


class KlineResponse(BaseModel):
    type: AssetType
    name: str
    interval: str
    count: int
    klines: list[Kline]


class PredictRequest(BaseModel):
    type: AssetType
    name: str = Field(min_length=1)
    interval: str = Field(min_length=1)


class PredictResponse(BaseModel):
    type: AssetType
    name: str
    interval: str
    up_probability_percent: int
    score: float | None = None
    direction: str | None = None
    horizon: str | None = None
    model_name: str | None = None
    details: dict

