from fastapi.testclient import TestClient

from app.main import app


def test_llm_analyze_contract() -> None:
    client = TestClient(app)
    res = client.post("/api/v1/llm/analyze", json={"name": "BTC"})
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) >= {"name", "analysis_markdown", "sources", "as_of"}


def test_llm_analyze_stream_contract() -> None:
    client = TestClient(app)
    with client.stream("POST", "/api/v1/llm/analyze/stream", json={"name": "BTC"}) as res:
        assert res.status_code == 200
        text = "".join(chunk.decode("utf-8") for chunk in res.iter_raw())
        assert "event: meta" in text
        assert "event: done" in text

