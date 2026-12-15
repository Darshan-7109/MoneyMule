
"""Tests for the MoneyMule HTTP API."""

from fastapi.testclient import TestClient

from moneymule.api.app import app

client = TestClient(app)


def sample_transactions():
    return [
        {
            "transaction_id": "TX001",
            "sender_account": "ACC_A",
            "receiver_account": "ACC_B",
            "amount": "1500.00",
            "currency": "inr",
            "timestamp": "2026-12-10T10:00:00+05:30",
            "channel": "UPI",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "TX002",
            "sender_account": "ACC_B",
            "receiver_account": "ACC_C",
            "amount": "1450.00",
            "currency": "INR",
            "timestamp": "2026-12-10T10:05:00+05:30",
            "channel": "UPI",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "TX003",
            "sender_account": "ACC_C",
            "receiver_account": "ACC_A",
            "amount": "1400.00",
            "currency": "INR",
            "timestamp": "2026-12-10T10:10:00+05:30",
            "channel": "BANK_TRANSFER",
            "transaction_type": "TRANSFER",
        },
    ]


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_investigate_returns_structured_run(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "MONEYMULE_DB_PATH",
        str(tmp_path / "test.sqlite3"),
    )

    response = client.post(
        "/investigate",
        json={"transactions": sample_transactions()},
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["investigation_id"]
    assert payload["created_at"]

    result = payload["result"]

    assert result["schema_version"] == "1.0"
    assert result["summary"]["total_accounts"] == 3
    assert len(result["accounts"]) == 3


def test_investigate_rejects_duplicate_transaction_ids():
    transactions = sample_transactions()
    transactions[1]["transaction_id"] = "TX001"

    response = client.post(
        "/investigate",
        json={"transactions": transactions},
    )

    assert response.status_code == 422
    assert "rejected_records" in response.json()["detail"]


def test_investigate_rejects_invalid_transaction():
    transactions = sample_transactions()
    transactions[0]["amount"] = "-100"

    response = client.post(
        "/investigate",
        json={"transactions": transactions},
    )

    assert response.status_code == 422


def test_investigate_rejects_empty_transaction_list():
    response = client.post(
        "/investigate",
        json={"transactions": []},
    )

    assert response.status_code == 422

def test_list_investigations(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "MONEYMULE_DB_PATH",
        str(tmp_path / "test.sqlite3"),
    )

    first = client.post(
        "/investigate",
        json={"transactions": sample_transactions()},
    )
    second = client.post(
        "/investigate",
        json={"transactions": sample_transactions()},
    )

    response = client.get("/investigations")

    assert response.status_code == 200

    payload = response.json()

    assert payload["count"] == 2
    assert len(payload["investigations"]) == 2

    investigation_ids = [
        item["investigation_id"]
        for item in payload["investigations"]
    ]

    assert second.json()["investigation_id"] in investigation_ids
    assert first.json()["investigation_id"] in investigation_ids


def test_list_investigations_limit(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "MONEYMULE_DB_PATH",
        str(tmp_path / "test.sqlite3"),
    )

    client.post(
        "/investigate",
        json={"transactions": sample_transactions()},
    )
    client.post(
        "/investigate",
        json={"transactions": sample_transactions()},
    )

    response = client.get("/investigations?limit=1")

    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_list_investigations_rejects_invalid_limit():
    response = client.get("/investigations?limit=0")

    assert response.status_code == 422
