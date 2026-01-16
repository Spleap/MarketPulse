import os

from fastapi.testclient import TestClient

os.environ.setdefault("MARKET_DATA_PROVIDER", "mock")

from app.main import app


def test_kline_contract() -> None:
    client = TestClient(app)
    res = client.post(
        "/api/v1/market/kline",
        json={"type": "crypto", "name": "BTC", "interval": "1h"},
    )
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) >= {"type", "name", "interval", "count", "klines"}
    assert body["count"] == 1500
    assert len(body["klines"]) == 1500


def test_predict_contract() -> None:
    client = TestClient(app)
    res = client.post(
        "/api/v1/market/predict",
        json={"type": "crypto", "name": "BTC", "interval": "1h"},
    )
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) >= {"type", "name", "interval", "details", "up_probability_percent"}
    assert 1 <= int(body["up_probability_percent"]) <= 100

