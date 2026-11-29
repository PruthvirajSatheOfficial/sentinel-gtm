from tests.contract import CREATE_ACCOUNT_URL


def test_create_account_normalizes_domain(client):
    response = client.post(CREATE_ACCOUNT_URL, json={"name": "Acme", "domain": "https://www.Acme.com/"})
    assert response.json()["domain"] == "acme.com"


def test_write_requires_valid_api_key(client):
    response = client.post(
        CREATE_ACCOUNT_URL,
        json={"name": "Acme", "domain": "acme.com"},
        headers={"X-API-Key": "wrong"},
    )
    assert response.status_code == 401


def test_batch_ingestion_skips_duplicates(client):
    event = {"domain": "acme.com", "signal_type": "demo_request", "external_id": "evt-1"}
    response = client.post("/ingest/batch", json={"events": [event, event]})
    assert response.json()["accepted"] == 1
    assert response.json()["duplicates"] == 1


def test_csv_ingestion_reports_bad_rows(client):
    content = "domain,signal_type\nacme.com,demo_request\nacme.com,unknown\n"
    response = client.post("/ingest/csv", files={"file": ("events.csv", content)})
    assert response.json()["accepted"] == 1
    assert len(response.json()["errors"]) == 1


def test_hot_leads_ranks_active_accounts(client):
    events = [{"domain": "acme.com", "signal_type": "demo_request"}] * 2
    client.post("/ingest/batch", json={"events": events})
    assert client.get("/insights/hot-leads").json()[0]["domain"] == "acme.com"


def test_unsigned_webhook_is_rejected(client):
    assert client.post("/ingest/webhook/crm", json={}).status_code == 401