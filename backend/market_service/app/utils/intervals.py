import re
from dataclasses import dataclass


@dataclass(frozen=True)
class IntervalSpec:
    tv: str
    kind: str
    minutes: int | None
    ccxt_timeframe: str | None


_TV_MINUTES: set[int] = {1, 3, 5, 15, 30, 45, 60, 120, 180, 240}
_TV_SPECIAL: set[str] = {"1D", "1W", "1M"}


def normalize_interval(value: str) -> IntervalSpec:
    raw = value.strip()
    if not raw:
        raise ValueError("empty interval")

    if raw.isdigit():
        minutes = int(raw)
        if minutes not in _TV_MINUTES:
            raise ValueError("unsupported interval")
        return IntervalSpec(tv=str(minutes), kind="minute", minutes=minutes, ccxt_timeframe=_minutes_to_ccxt(minutes))

    upper = raw.upper()
    if upper in _TV_SPECIAL:
        if upper == "1D":
            return IntervalSpec(tv="1D", kind="day", minutes=None, ccxt_timeframe="1d")
        if upper == "1W":
            return IntervalSpec(tv="1W", kind="week", minutes=None, ccxt_timeframe="1w")
        return IntervalSpec(tv="1M", kind="month", minutes=None, ccxt_timeframe="1M")

    m = re.fullmatch(r"(\d+)(MIN|M|H|D|W|MO|MON|MONTH)", upper)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit in {"MIN", "M"}:
            if n not in _TV_MINUTES:
                raise ValueError("unsupported interval")
            return IntervalSpec(tv=str(n), kind="minute", minutes=n, ccxt_timeframe=_minutes_to_ccxt(n))
        if unit == "H":
            minutes = n * 60
            if minutes not in _TV_MINUTES:
                raise ValueError("unsupported interval")
            return IntervalSpec(tv=str(minutes), kind="minute", minutes=minutes, ccxt_timeframe=_minutes_to_ccxt(minutes))
        if unit == "D":
            if n != 1:
                raise ValueError("unsupported interval")
            return IntervalSpec(tv="1D", kind="day", minutes=None, ccxt_timeframe="1d")
        if unit == "W":
            if n != 1:
                raise ValueError("unsupported interval")
            return IntervalSpec(tv="1W", kind="week", minutes=None, ccxt_timeframe="1w")
        if unit in {"MO", "MON", "MONTH"}:
            if n != 1:
                raise ValueError("unsupported interval")
            return IntervalSpec(tv="1M", kind="month", minutes=None, ccxt_timeframe="1M")

    legacy = re.fullmatch(r"(\d+)\s*(MIN|MINUTE|H|HOUR)", upper)
    if legacy:
        n = int(legacy.group(1))
        unit = legacy.group(2)
        if unit.startswith("MIN"):
            if n not in _TV_MINUTES:
                raise ValueError("unsupported interval")
            return IntervalSpec(tv=str(n), kind="minute", minutes=n, ccxt_timeframe=_minutes_to_ccxt(n))
        minutes = n * 60
        if minutes not in _TV_MINUTES:
            raise ValueError("unsupported interval")
        return IntervalSpec(tv=str(minutes), kind="minute", minutes=minutes, ccxt_timeframe=_minutes_to_ccxt(minutes))

    raise ValueError("unsupported interval")


def akshare_base_minute_period(target_minutes: int) -> int:
    supported = [60, 30, 15, 5, 1]
    for base in supported:
        if target_minutes % base == 0:
            return base
    return 1


def pandas_resample_rule(spec: IntervalSpec) -> str:
    if spec.kind == "minute":
        assert spec.minutes is not None
        return f"{spec.minutes}T"
    if spec.kind == "day":
        return "1D"
    if spec.kind == "week":
        return "1W"
    if spec.kind == "month":
        return "1M"
    raise ValueError("unsupported interval")


def _minutes_to_ccxt(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes}m"
    if minutes % 60 == 0:
        h = minutes // 60
        return f"{h}h" if h != 1 else "1h"
    raise ValueError("unsupported interval")

