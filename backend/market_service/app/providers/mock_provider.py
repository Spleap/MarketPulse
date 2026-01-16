from __future__ import annotations

from datetime import datetime, timedelta

from app.providers.ohlcv import OhlcvBar
from app.utils.intervals import IntervalSpec


def generate_ohlcv(*, spec: IntervalSpec, limit: int) -> list[OhlcvBar]:
    now = datetime.utcnow().replace(second=0, microsecond=0)
    if spec.kind == "minute":
        assert spec.minutes is not None
        step = timedelta(minutes=spec.minutes)
    elif spec.kind == "day":
        step = timedelta(days=1)
    elif spec.kind == "week":
        step = timedelta(weeks=1)
    else:
        step = timedelta(days=30)

    start = now - step * limit
    bars: list[OhlcvBar] = []
    price = 100.0
    for i in range(limit):
        ts = int((start + step * i).timestamp() * 1000)
        op = price
        cl = price + ((i % 10) - 5) * 0.1
        hi = max(op, cl) + 0.2
        lo = min(op, cl) - 0.2
        vol = 1000.0 + i
        bars.append(OhlcvBar(ts=ts, open=op, high=hi, low=lo, close=cl, volume=vol))
        price = cl
    return bars

