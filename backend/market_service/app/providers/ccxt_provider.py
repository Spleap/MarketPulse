from __future__ import annotations

from dataclasses import dataclass

from app.providers.ohlcv import OhlcvBar


@dataclass(frozen=True)
class CcxtConfig:
    exchange: str
    enable_rate_limit: bool
    default_quote: str


def normalize_symbol(raw: str, *, default_quote: str) -> str:
    value = raw.strip().upper()
    if "/" in value:
        return value
    if "-" in value:
        base, quote = value.split("-", 1)
        if base and quote:
            return f"{base}/{quote}"
    if value.endswith(default_quote) and len(value) > len(default_quote):
        base = value[: -len(default_quote)]
        return f"{base}/{default_quote}"
    return f"{value}/{default_quote}"


def fetch_ohlcv(*, symbol: str, timeframe: str, limit: int, cfg: CcxtConfig) -> list[OhlcvBar]:
    try:
        import ccxt  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("ccxt_not_installed") from e

    exchange_cls = getattr(ccxt, cfg.exchange, None)
    if exchange_cls is None:
        raise RuntimeError("ccxt_exchange_not_found")

    exchange = exchange_cls({"enableRateLimit": cfg.enable_rate_limit})
    market_symbol = normalize_symbol(symbol, default_quote=cfg.default_quote)
    ohlcv = exchange.fetch_ohlcv(market_symbol, timeframe=timeframe, limit=limit)

    bars: list[OhlcvBar] = []
    for item in ohlcv:
        ts, op, hi, lo, cl, vol = item
        bars.append(
            OhlcvBar(
                ts=int(ts),
                open=float(op),
                high=float(hi),
                low=float(lo),
                close=float(cl),
                volume=float(vol) if vol is not None else 0.0,
            )
        )
    return bars

