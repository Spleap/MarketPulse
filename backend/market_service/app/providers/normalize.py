from __future__ import annotations

from datetime import datetime

import pandas as pd

from app.providers.ohlcv import OhlcvBar


def normalize_datetime_column(series: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    converted = pd.to_datetime(series, errors="coerce")
    return converted


def df_to_ohlcv(
    df: pd.DataFrame,
    *,
    ts_col: str,
    open_col: str,
    high_col: str,
    low_col: str,
    close_col: str,
    volume_col: str,
) -> list[OhlcvBar]:
    if df.empty:
        return []

    data = df.copy()
    data[ts_col] = normalize_datetime_column(data[ts_col])
    data = data.dropna(subset=[ts_col])
    data = data.sort_values(ts_col)

    bars: list[OhlcvBar] = []
    for row in data.itertuples(index=False):
        ts_val = getattr(row, ts_col)
        if isinstance(ts_val, datetime):
            ts_ms = int(ts_val.timestamp() * 1000)
        else:
            ts_ms = int(pd.Timestamp(ts_val).timestamp() * 1000)

        bars.append(
            OhlcvBar(
                ts=ts_ms,
                open=float(getattr(row, open_col)),
                high=float(getattr(row, high_col)),
                low=float(getattr(row, low_col)),
                close=float(getattr(row, close_col)),
                volume=float(getattr(row, volume_col)) if getattr(row, volume_col) is not None else 0.0,
            )
        )
    return bars


def infer_ohlcv_columns(df: pd.DataFrame) -> dict[str, str]:
    cols = {c: str(c).strip() for c in df.columns}
    lower = {c: cols[c].lower() for c in cols}

    def pick(candidates: set[str]) -> str | None:
        for c, lc in lower.items():
            if lc in candidates:
                return c
        return None

    ts = pick({"时间", "日期", "date", "datetime", "timestamp", "time"})
    op = pick({"开盘", "open"})
    hi = pick({"最高", "high"})
    lo = pick({"最低", "low"})
    cl = pick({"收盘", "close"})
    vol = pick({"成交量", "volume", "vol"})

    if not ts:
        for c, lc in lower.items():
            if "time" in lc or "date" in lc:
                ts = c
                break
    if not vol:
        vol = next(iter(df.columns), None)

    if not all([ts, op, hi, lo, cl, vol]):
        missing = [
            name
            for name, val in {
                "ts": ts,
                "open": op,
                "high": hi,
                "low": lo,
                "close": cl,
                "volume": vol,
            }.items()
            if not val
        ]
        raise ValueError(f"cannot infer ohlcv columns: {missing}")

    return {
        "ts": ts,
        "open": op,
        "high": hi,
        "low": lo,
        "close": cl,
        "volume": vol,
    }

