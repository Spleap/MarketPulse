import pytest

from app.utils.intervals import normalize_interval


@pytest.mark.parametrize(
    "raw, expected_tv",
    [
        ("1", "1"),
        ("5", "5"),
        ("60", "60"),
        ("1h", "60"),
        ("5min", "5"),
        ("1D", "1D"),
        ("1W", "1W"),
        ("1M", "1M"),
    ],
)
def test_normalize_interval(raw: str, expected_tv: str) -> None:
    spec = normalize_interval(raw)
    assert spec.tv == expected_tv


def test_normalize_interval_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        normalize_interval("7")
