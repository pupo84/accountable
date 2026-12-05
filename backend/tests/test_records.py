"""Adding, editing and deleting organizations, contacts and activities."""

from backend.tests.helpers import add, days_from_today, find


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_an_organization_lists_its_contacts_deals_and_open_value(client):
    org = add(client, "organizations", name="Acme", industry="Retail")
    add(client, "contacts", name="Ann", organization_id=org)
    add(client, "deals", name="Open", organization_id=org, value=1000)
    add(client, "deals", name="Lost", organization_id=org, value=500, stage="Lost")

    listed = find(client, "organizations", org)

    assert listed["name"] == "Acme"
    assert listed["contact_count"] == 1
    assert listed["deal_count"] == 2
    assert listed["open_value"] == 1000


def test_editing_changes_only_the_fields_sent(client):
    org = add(client, "organizations", name="Acme", website="acme.example")

    client.patch(f"/api/organizations/{org}", json={"name": "Acme Ltd"})

    listed = find(client, "organizations", org)
    assert (listed["name"], listed["website"]) == ("Acme Ltd", "acme.example")


def test_a_name_is_required_and_cannot_be_blank(client):
    assert client.post("/api/organizations", json={}).status_code == 422
    assert client.post("/api/contacts", json={"name": "   "}).status_code == 422


def test_a_name_cannot_be_cleared_by_editing(client):
    contact = add(client, "contacts", name="Ann")

    response = client.patch(f"/api/contacts/{contact}", json={"name": None})

    assert response.status_code == 422
    assert find(client, "contacts", contact)["name"] == "Ann"


def test_a_new_contact_is_a_lead_and_shows_their_organization(client):
    org = add(client, "organizations", name="Acme")
    contact = add(client, "contacts", name="Ann", organization_id=org)

    listed = find(client, "contacts", contact)

    assert listed["status"] == "lead"
    assert listed["organization_name"] == "Acme"


def test_links_must_point_at_records_that_exist(client):
    response = client.post("/api/contacts", json={"name": "Ann", "organization_id": 99})

    assert response.status_code == 404
    assert response.json()["detail"] == "This organization no longer exists"


def test_changing_a_record_that_no_longer_exists_says_so(client):
    assert client.patch("/api/contacts/99", json={"name": "Ann"}).status_code == 404
    assert client.delete("/api/deals/99").status_code == 404
    assert client.post("/api/deals/99/move", json={"stage": "Won", "index": 0}).status_code == 404


def test_deleting_an_organization_keeps_its_contacts_and_deals(client):
    org = add(client, "organizations", name="Acme")
    contact = add(client, "contacts", name="Ann", organization_id=org)
    deal = add(client, "deals", name="Big sale", organization_id=org)

    assert client.delete(f"/api/organizations/{org}").status_code == 204

    assert client.get("/api/organizations").json() == []
    assert find(client, "contacts", contact)["organization_id"] is None
    assert find(client, "deals", deal)["organization_id"] is None


def test_deleting_a_contact_keeps_their_deals_and_deletes_their_activities(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale", contact_id=contact)
    add(client, "activities", type="call", description="Said hello", contact_id=contact)

    assert client.delete(f"/api/contacts/{contact}").status_code == 204

    assert find(client, "deals", deal)["contact_id"] is None
    assert client.get("/api/dashboard").json()["recent"] == []


def test_deleting_a_deal_deletes_its_activities_and_stage_changes(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale", contact_id=contact)
    add(client, "activities", type="note", description="Sent prices", deal_id=deal)
    client.patch(f"/api/deals/{deal}", json={"stage": "Qualified"})

    assert client.delete(f"/api/deals/{deal}").status_code == 204

    assert client.get("/api/deals").json() == []
    assert client.get(f"/api/contacts/{contact}/timeline").json() == []


def test_an_activity_belongs_to_one_contact_or_one_deal(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale")
    note = {"type": "note", "description": "Hello"}

    both = client.post("/api/activities", json=note | {"contact_id": contact, "deal_id": deal})
    neither = client.post("/api/activities", json=note)

    assert both.status_code == 422
    assert neither.status_code == 422


def test_an_activity_happens_now_unless_given_a_time(client):
    contact = add(client, "contacts", name="Ann")
    add(client, "activities", type="call", description="Now", contact_id=contact)
    add(
        client,
        "activities",
        type="email",
        description="Earlier",
        contact_id=contact,
        happened_at="2020-01-02T10:00:00Z",
    )

    timeline = client.get(f"/api/contacts/{contact}/timeline").json()

    assert [entry["description"] for entry in timeline] == ["Now", "Earlier"]
    assert timeline[1]["at"].startswith("2020-01-02T10:00:00")


def test_a_time_must_say_its_time_zone(client):
    contact = add(client, "contacts", name="Ann")

    response = client.post(
        "/api/activities",
        json={
            "type": "call",
            "description": "When?",
            "contact_id": contact,
            "happened_at": "2020-01-02T10:00:00",
        },
    )

    assert response.status_code == 422


def test_an_activity_can_be_edited_and_deleted(client):
    contact = add(client, "contacts", name="Ann")
    activity = add(client, "activities", type="call", description="Call", contact_id=contact)

    client.patch(f"/api/activities/{activity}", json={"description": "Long call", "done": True})
    timeline = client.get(f"/api/contacts/{contact}/timeline").json()
    assert (timeline[0]["description"], timeline[0]["done"]) == ("Long call", True)

    assert client.delete(f"/api/activities/{activity}").status_code == 204
    assert client.get(f"/api/contacts/{contact}/timeline").json() == []


def test_an_overdue_follow_up_is_marked_overdue(client):
    contact = add(client, "contacts", name="Ann")
    add(
        client,
        "activities",
        type="call",
        description="Call back",
        contact_id=contact,
        follow_up_date=days_from_today(-1),
    )

    entry = client.get(f"/api/contacts/{contact}/timeline").json()[0]

    assert entry["overdue"] is True
    assert entry["contact_name"] == "Ann"
