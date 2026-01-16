from __future__ import annotations

from dataclasses import dataclass

from app.providers.ohlcv import OhlcvBar


@dataclass(frozen=True)
class BinanceConfig:
    default_quote: str
    base_urls: list[str]


def normalize_binance_symbol(raw: str, *, default_quote: str) -> str:
    value = raw.strip().upper()
    if "/" in value:
        base, quote = value.split("/", 1)
        if base and quote:
            return f"{base}{quote}"
    if "-" in value:
        base, quote = value.split("-", 1)
        if base and quote:
            return f"{base}{quote}"
    if value.endswith(default_quote) and len(value) > len(default_quote):
        return value
    return f"{value}{default_quote}"


def fetch_binance_ohlcv(*, symbol: str, timeframe: str, limit: int, cfg: BinanceConfig) -> list[OhlcvBar]:
    try:
        from binance.spot import Spot  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("binance_sdk_not_installed") from e

    market_symbol = normalize_binance_symbol(symbol, default_quote=cfg.default_quote)
    base_urls = cfg.base_urls or ["https://api.binance.com"]

    def fetch_rows(*, end_time: int | None, batch_limit: int) -> list[list]:
        last_error: Exception | None = None
        for base_url in base_urls:
            try:
                client = Spot(base_url=base_url)
                params: dict[str, object] = {
                    "symbol": market_symbol,
                    "interval": timeframe,
                    "limit": batch_limit,
                }
                if end_time is not None:
                    params["endTime"] = end_time
                return client.klines(**params)
            except Exception as e:
                last_error = e
                continue
        raise RuntimeError("binance_unreachable") from last_error

    target = max(0, int(limit))
    remaining = target
    end_time: int | None = None
    all_rows: list[list] = []
    pages = 0
    while remaining > 0 and pages < 5:
        pages += 1
        batch_limit = min(1000, remaining)
        rows = fetch_rows(end_time=end_time, batch_limit=batch_limit)
        if not rows:
            break
        all_rows = rows + all_rows
        remaining = target - len(all_rows)
        try:
            first_open_time = int(rows[0][0])
        except Exception:
            break
        end_time = first_open_time - 1
        if len(rows) < batch_limit:
            break

    rows = all_rows

    bars: list[OhlcvBar] = []
    seen: set[int] = set()
    for item in rows:
        ts = int(item[0])
        if ts in seen:
            continue
        seen.add(ts)
        op = float(item[1])
        hi = float(item[2])
        lo = float(item[3])
        cl = float(item[4])
        vol = float(item[5])
        bars.append(OhlcvBar(ts=ts, open=op, high=hi, low=lo, close=cl, volume=vol))
    bars.sort(key=lambda b: b.ts)
    return bars[-target:]

