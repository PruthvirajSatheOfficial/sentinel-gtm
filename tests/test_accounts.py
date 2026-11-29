from tests.contract import (
    ACCOUNTS_URL, CREATE_ACCOUNT_URL, CREATE_OK_STATUS, DUPLICATE_STATUS,
)


def test_root_is_online(client):
    r = client.get("/")
    assert r.status_code == 200


def test_create_account(client):
    r = client.post(
        CREATE_ACCOUNT_URL,
        json={"name": "Acme", "domain": "acme.com", "industry": "SaaS", "employee_count": 120},
    )
    assert r.status_code == CREATE_OK_STATUS, r.text
    body = r.json()
    assert body["id"] >= 1
    assert (body["name"], body["domain"], body["industry"], body["employee_count"]) == ("Acme", "acme.com", "SaaS", 120)
    assert body["created_at"]


def test_create_account_with_only_required_fields(client):
    r = client.post(CREATE_ACCOUNT_URL, json={"name": "Min", "domain": "min.io"})
    assert r.status_code == CREATE_OK_STATUS
    assert r.json()["industry"] is None and r.json()["employee_count"] is None


def test_duplicate_domain_is_rejected(client, account_id):
    r = client.post(CREATE_ACCOUNT_URL, json={"name": "Other", "domain": "acme.com"})
    assert r.status_code == DUPLICATE_STATUS


def test_missing_required_fields_returns_422(client):
    assert client.post(CREATE_ACCOUNT_URL, json={"name": "No domain"}).status_code == 422
    assert client.post(CREATE_ACCOUNT_URL, json={"domain": "nodomain.com"}).status_code == 422
    assert client.post(CREATE_ACCOUNT_URL, json={}).status_code == 422


def test_get_account(client, account_id):
    r = client.get(f"{ACCOUNTS_URL}/{account_id}")
    assert r.status_code == 200
    assert r.json()["domain"] == "acme.com"


def test_get_unknown_account_is_404(client):
    assert client.get(f"{ACCOUNTS_URL}/9999").status_code == 404


def test_list_accounts_pagination(client):
    for i in range(3):
        client.post(CREATE_ACCOUNT_URL, json={"name": f"Co{i}", "domain": f"co{i}.com"})
    assert len(client.get(ACCOUNTS_URL).json()) == 3
    assert len(client.get(f"{ACCOUNTS_URL}?limit=2").json()) == 2
    assert len(client.get(f"{ACCOUNTS_URL}?skip=2&limit=10").json()) == 1
    assert client.get(f"{ACCOUNTS_URL}?skip=10").json() == []


def test_partial_update_changes_only_sent_fields(client, account_id):
    r = client.put(f"{ACCOUNTS_URL}/{account_id}", json={"industry": "Fintech"})
    assert r.status_code == 200
    body = r.json()
    assert body["industry"] == "Fintech"
    assert body["name"] == "Acme" and body["domain"] == "acme.com"


def test_update_unknown_account_is_404(client):
    assert client.put(f"{ACCOUNTS_URL}/9999", json={"name": "X"}).status_code == 404
