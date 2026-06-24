import io

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_banks_lists_caixabank():
    response = client.get("/banks")
    assert response.status_code == 200
    keys = {bank["key"] for bank in response.json()["banks"]}
    assert "caixabank" in keys


def test_analyze_returns_full_payload(sample_bytes):
    response = client.post(
        "/analyze",
        files={"file": ("expenses_sample.csv", io.BytesIO(sample_bytes), "text/csv")},
        data={"lang": "es", "bank": "caixabank"},
    )
    assert response.status_code == 200

    body = response.json()
    assert body["rows"] > 0
    assert body["totals"]["total_spend"] > 0
    assert body["category_breakdown"]
    assert body["monthly_balance"]
    # Recommendations and anomalies are now surfaced through the API.
    assert "recommendations" in body
    assert "anomalies" in body


def test_analyze_rejects_unparseable_file():
    response = client.post(
        "/analyze",
        files={"file": ("notes.txt", io.BytesIO(b"not a statement"), "text/plain")},
        data={"lang": "es", "bank": "generic"},
    )
    assert response.status_code == 422
