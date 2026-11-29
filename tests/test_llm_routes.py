from app.models.gtm_models import BuyingIntent, OutreachBrief
from tests.contract import BRIEFS_URL, EMPTY_LIST_STATUS, INTENTS_URL


def test_generate_and_list_intents(client, llm, account_id):
    llm.respond_intents(("Sales automation", 70), ("Security tooling", 40))

    r = client.post(f"{INTENTS_URL}/{account_id}")
    assert r.status_code == 200, r.text
    created = r.json()
    assert len(created) == 2
    assert {(i["intent_category"], i["intent_score"]) for i in created} == {
        ("Sales automation", 70), ("Security tooling", 40),
    }
    assert all(i["id"] and i["account_id"] == account_id for i in created)

    listed = client.get(f"{INTENTS_URL}/{account_id}")
    assert listed.status_code == 200
    assert len(listed.json()) == 2


def test_generating_twice_does_not_duplicate(client, llm, account_id):
    llm.respond_intents(("Sales automation", 70))
    assert len(client.post(f"{INTENTS_URL}/{account_id}").json()) == 1
    second = client.post(f"{INTENTS_URL}/{account_id}")
    assert second.status_code == 200
    assert second.json() == []
    assert len(client.get(f"{INTENTS_URL}/{account_id}").json()) == 1


def test_generate_intents_for_unknown_account_is_404_and_skips_llm(client, llm):
    llm.respond_intents(("X", 1))
    assert client.post(f"{INTENTS_URL}/9999").status_code == 404
    assert llm.calls == []  


def test_account_without_intents(client, account_id):
    r = client.get(f"{INTENTS_URL}/{account_id}")
    assert r.status_code == EMPTY_LIST_STATUS
    if EMPTY_LIST_STATUS == 200:
        assert r.json() == []


def test_llm_is_called_exactly_once_per_generation(client, llm, account_id):
    llm.respond_intents(("A", 10))
    client.post(f"{INTENTS_URL}/{account_id}")
    assert len(llm.calls) == 1



def test_generate_and_list_briefs(client, llm, account_id):
    llm.respond_text("## Brief for Acme")
    r = client.post(f"{BRIEFS_URL}/{account_id}")
    assert r.status_code == 200, r.text
    assert r.json()["brief_content"] == "## Brief for Acme"
    assert r.json()["account_id"] == account_id

    listed = client.get(f"{BRIEFS_URL}/{account_id}")
    assert listed.status_code == 200
    assert [b["brief_content"] for b in listed.json()] == ["## Brief for Acme"]


def test_each_generation_adds_a_new_brief(client, llm, account_id):
    llm.respond_text("first")
    client.post(f"{BRIEFS_URL}/{account_id}")
    llm.respond_text("second")
    client.post(f"{BRIEFS_URL}/{account_id}")
    contents = [b["brief_content"] for b in client.get(f"{BRIEFS_URL}/{account_id}").json()]
    assert sorted(contents) == ["first", "second"]


def test_brief_uses_existing_intents(client, llm, account_id):
    llm.respond_intents(("Cloud migration", 65))
    client.post(f"{INTENTS_URL}/{account_id}")
    llm.respond_text("brief")
    client.post(f"{BRIEFS_URL}/{account_id}")
    assert "Cloud migration" in llm.calls[-1]["contents"]


def test_brief_for_unknown_account_is_404_and_skips_llm(client, llm):
    llm.respond_text("x")
    assert client.post(f"{BRIEFS_URL}/9999").status_code == 404
    assert llm.calls == []


def test_unknown_account_briefs_list_is_404(client):
    assert client.get(f"{BRIEFS_URL}/9999").status_code == 404


def test_deleting_data_is_isolated_per_account(client, llm, db):
    """Intents/briefs generated for one account never leak into another."""
    from tests.contract import CREATE_ACCOUNT_URL

    a = client.post(CREATE_ACCOUNT_URL, json={"name": "A", "domain": "a.com"}).json()["id"]
    b = client.post(CREATE_ACCOUNT_URL, json={"name": "B", "domain": "b.com"}).json()["id"]
    llm.respond_intents(("Only for A", 50))
    client.post(f"{INTENTS_URL}/{a}")
    assert db.query(BuyingIntent).filter(BuyingIntent.account_id == b).count() == 0
    assert db.query(OutreachBrief).count() == 0
