import anyio
import secrets

from app.core.config import get_settings
from app.core.errors import AppError
from app.providers.akshare_provider import (
    fetch_a_share_ohlcv,
    fetch_hk_stock_ohlcv,
    fetch_metals_ohlcv,
    fetch_us_stock_ohlcv,
)
from app.providers.binance_provider import BinanceConfig, fetch_binance_ohlcv
from app.providers.mock_provider import generate_ohlcv
from app.schemas.market import Kline, KlineRequest, KlineResponse, PredictRequest, PredictResponse
from app.utils.intervals import normalize_interval


async def get_kline(payload: KlineRequest) -> KlineResponse:
    settings = get_settings()
    try:
        spec = normalize_interval(payload.interval)
    except ValueError:
        raise AppError(message="unsupported interval", code="unsupported_interval", status_code=400)

    limit = 1500
    if settings.market_data_provider.lower() == "mock":
        bars = generate_ohlcv(spec=spec, limit=limit)
    else:
        try:
            if payload.type.value == "crypto":
                if not spec.ccxt_timeframe:
                    raise AppError(message="unsupported interval", code="unsupported_interval", status_code=400)
                cfg = BinanceConfig(default_quote=settings.ccxt_default_quote, base_urls=settings.binance_base_url_list)
                bars = await anyio.to_thread.run_sync(
                    lambda: fetch_binance_ohlcv(symbol=payload.name, timeframe=spec.ccxt_timeframe, limit=limit, cfg=cfg)
                )
            elif payload.type.value == "a_share":
                bars = await anyio.to_thread.run_sync(
                    lambda: fetch_a_share_ohlcv(symbol=payload.name, spec=spec, limit=limit)
                )
            elif payload.type.value == "hk_stock":
                bars = await anyio.to_thread.run_sync(
                    lambda: fetch_hk_stock_ohlcv(symbol=payload.name, spec=spec, limit=limit)
                )
            elif payload.type.value == "us_stock":
                bars = await anyio.to_thread.run_sync(
                    lambda: fetch_us_stock_ohlcv(symbol=payload.name, spec=spec, limit=limit)
                )
            elif payload.type.value == "metals":
                bars = await anyio.to_thread.run_sync(
                    lambda: fetch_metals_ohlcv(symbol=payload.name, spec=spec, limit=limit)
                )
            else:
                raise AppError(message="unsupported asset type", code="unsupported_asset_type", status_code=400)
        except AppError:
            raise
        except ValueError:
            raise AppError(message="unsupported interval", code="unsupported_interval", status_code=400)
        except RuntimeError as e:
            code = str(e)
            if code in {"akshare_not_installed", "ccxt_not_installed", "binance_sdk_not_installed"}:
                raise AppError(message=code, code="missing_dependency", status_code=500)
            if code == "binance_unreachable":
                raise AppError(message=code, code="data_fetch_failed", status_code=502)
            if code == "ccxt_exchange_not_found":
                raise AppError(message=code, code="bad_config", status_code=500)
            raise AppError(message="data fetch failed", code="data_fetch_failed", status_code=502)
        except Exception:
            raise AppError(message="data fetch failed", code="data_fetch_failed", status_code=502)

    klines = [
        Kline(ts=b.ts, open=b.open, high=b.high, low=b.low, close=b.close, volume=b.volume)
        for b in bars[-limit:]
    ]
    return KlineResponse(
        type=payload.type,
        name=payload.name,
        interval=spec.tv,
        count=len(klines),
        klines=klines,
    )


async def predict(payload: PredictRequest) -> PredictResponse:
    up_probability_percent = secrets.randbelow(100) + 1
    return PredictResponse(
        type=payload.type,
        name=payload.name,
        interval=payload.interval,
        up_probability_percent=up_probability_percent,
        score=None,
        direction=None,
        horizon=None,
        model_name=None,
        details={},
    )
