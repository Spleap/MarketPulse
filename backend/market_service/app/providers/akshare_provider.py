from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd

from app.providers.normalize import df_to_ohlcv, infer_ohlcv_columns
from app.providers.ohlcv import OhlcvBar
from app.providers.resample import resample_ohlcv
from app.utils.intervals import IntervalSpec, akshare_base_minute_period, pandas_resample_rule


@dataclass(frozen=True)
class AkshareConfig:
    pass


def fetch_a_share_ohlcv(*, symbol: str, spec: IntervalSpec, limit: int) -> list[OhlcvBar]:
    try:
        import akshare as ak  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("akshare_not_installed") from e

    code = normalize_a_share_symbol(symbol)

    if spec.kind == "minute":
        assert spec.minutes is not None
        base = akshare_base_minute_period(spec.minutes)
        lookback_days = _estimate_days(limit=limit, minutes=spec.minutes, buffer=1.6)
        end = datetime.now()
        start = end - timedelta(days=lookback_days)
        df = ak.stock_zh_a_hist_min_em(
            symbol=code,
            start_date=start.strftime("%Y-%m-%d %H:%M:%S"),
            end_date=end.strftime("%Y-%m-%d %H:%M:%S"),
            period=str(base),
            adjust="",
        )
        std = _standardize_akshare_df(df)
        if base != spec.minutes:
            std = resample_ohlcv(std, ts_col="ts", rule=f"{spec.minutes}T")
        bars = df_to_ohlcv(std, ts_col="ts", open_col="open", high_col="high", low_col="low", close_col="close", volume_col="volume")
        return bars[-limit:]

    if spec.kind in {"day", "week", "month"}:
        end_date = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=3650)).strftime("%Y%m%d")
        df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_date, end_date=end_date, adjust="")
        std = _standardize_akshare_df(df)
        if spec.kind != "day":
            rule = pandas_resample_rule(spec)
            std = resample_ohlcv(std, ts_col="ts", rule=rule)
        bars = df_to_ohlcv(std, ts_col="ts", open_col="open", high_col="high", low_col="low", close_col="close", volume_col="volume")
        return bars[-limit:]

    raise ValueError("unsupported interval")


def fetch_hk_stock_ohlcv(*, symbol: str, spec: IntervalSpec, limit: int) -> list[OhlcvBar]:
    if spec.kind not in {"day", "week", "month"}:
        raise ValueError("hk_stock_only_supports_daily_and_above")

    try:
        import akshare as ak  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("akshare_not_installed") from e

    code = normalize_hk_symbol(symbol)
    df = ak.stock_hk_daily(symbol=code, adjust="")
    std = _standardize_akshare_df(df)
    if spec.kind != "day":
        std = resample_ohlcv(std, ts_col="ts", rule=pandas_resample_rule(spec))
    bars = df_to_ohlcv(std, ts_col="ts", open_col="open", high_col="high", low_col="low", close_col="close", volume_col="volume")
    return bars[-limit:]


def fetch_us_stock_ohlcv(*, symbol: str, spec: IntervalSpec, limit: int) -> list[OhlcvBar]:
    if spec.kind not in {"day", "week", "month"}:
        raise ValueError("us_stock_only_supports_daily_and_above")

    try:
        import akshare as ak  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("akshare_not_installed") from e

    ticker = symbol.strip().upper()
    df = ak.stock_us_daily(symbol=ticker, adjust="")
    std = _standardize_akshare_df(df)
    if spec.kind != "day":
        std = resample_ohlcv(std, ts_col="ts", rule=pandas_resample_rule(spec))
    bars = df_to_ohlcv(std, ts_col="ts", open_col="open", high_col="high", low_col="low", close_col="close", volume_col="volume")
    return bars[-limit:]


def fetch_metals_ohlcv(*, symbol: str, spec: IntervalSpec, limit: int) -> list[OhlcvBar]:
    try:
        import akshare as ak  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("akshare_not_installed") from e

    s = symbol.strip().upper()
    if spec.kind == "minute":
        assert spec.minutes is not None
        base = akshare_base_minute_period(spec.minutes)
        df = ak.futures_zh_minute_sina(symbol=s, period=str(base))
        std = _standardize_akshare_df(df)
        if base != spec.minutes:
            std = resample_ohlcv(std, ts_col="ts", rule=f"{spec.minutes}T")
        bars = df_to_ohlcv(std, ts_col="ts", open_col="open", high_col="high", low_col="low", close_col="close", volume_col="volume")
        return bars[-limit:]

    if spec.kind in {"day", "week", "month"}:
        df = ak.futures_zh_daily_sina(symbol=s)
        std = _standardize_akshare_df(df)
        if spec.kind != "day":
            std = resample_ohlcv(std, ts_col="ts", rule=pandas_resample_rule(spec))
        bars = df_to_ohlcv(std, ts_col="ts", open_col="open", high_col="high", low_col="low", close_col="close", volume_col="volume")
        return bars[-limit:]

    raise ValueError("unsupported interval")


def normalize_a_share_symbol(value: str) -> str:
    v = value.strip().lower()
    if v.startswith("sh") or v.startswith("sz") or v.startswith("bj"):
        v = v[2:]
    return v.upper()


def normalize_hk_symbol(value: str) -> str:
    v = value.strip().upper()
    if v.endswith(".HK"):
        v = v[:-3]
    return v.zfill(5)


def _estimate_days(*, limit: int, minutes: int, buffer: float) -> int:
    total_minutes = int(limit * minutes * buffer)
    days = total_minutes / (60 * 24)
    return max(5, int(days) + 2)


def _standardize_akshare_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])

    cols = infer_ohlcv_columns(df)
    std = df.rename(
        columns={
            cols["ts"]: "ts",
            cols["open"]: "open",
            cols["high"]: "high",
            cols["low"]: "low",
            cols["close"]: "close",
            cols["volume"]: "volume",
        }
    )
    keep = ["ts", "open", "high", "low", "close", "volume"]
    return std[keep]

