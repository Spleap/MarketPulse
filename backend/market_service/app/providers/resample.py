from __future__ import annotations

import pandas as pd


def resample_ohlcv(df: pd.DataFrame, *, ts_col: str, rule: str) -> pd.DataFrame:
    if df.empty:
        return df

    data = df.copy()
    data[ts_col] = pd.to_datetime(data[ts_col], errors="coerce")
    data = data.dropna(subset=[ts_col])
    data = data.sort_values(ts_col)
    data = data.set_index(ts_col)

    ohlc = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }
    if set(ohlc.keys()).issubset(set(data.columns)):
        out = data.resample(rule, label="left", closed="left").agg(ohlc)
        out = out.dropna(subset=["open", "high", "low", "close"], how="any")
        out = out.reset_index()
        return out

    raise ValueError("dataframe must contain open/high/low/close/volume columns")

