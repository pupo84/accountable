"""The dashboard's figures."""

from datetime import date

from backend.queries import last_months
from backend.tests.helpers import TODAY, add, days_from_today


def by(rows: list[dict], key: str) -> dict:
    return {row[key]: row for row in rows}


def test_an_empty_database_has_a_quiet_dashboard(client):
    dashboard = client.get("/api/dashboard").json()

    assert dashboard["open_value"] == 0
    assert dashboard["expected_revenue"] == 0
    assert len(dashboard["months"]) == 12
    assert dashboard["follow_ups"] == dashboard["recent"] == []


def test_open_pipeline_and_expected_revenue_count_only_open_deals(client):
    add(client, "deals", name="New", value=1000)
    add(client, "deals", name="Proposal", value=2000, stage="Proposal")
    add(client, "deals", name="No value", stage="Proposal")
    add(client, "deals", name="Won", value=9000, stage="Won")

    dashboard = client.get("/api/dashboard").json()

    assert dashboard["open_value"] == 3000
    assert dashboard["expected_revenue"] == 1000 * 0.1 + 2000 * 0.5
    pipeline = by(dashboard["pipeline"], "stage")
    assert (pipeline["Proposal"]["value"], pipeline["Proposal"]["deals"]) == (2000, 2)
    assert "Won" not in pipeline


def test_won_deals_count_in_the_month_they_closed(client):
    add(client, "deals", name="Won", value=9000, stage="Won")
    add(client, "deals", name="Lost", value=4000, stage="Lost")

    months = by(client.get("/api/dashboard").json()["months"], "month")

    assert months[f"{TODAY:%Y-%m}"] == {"month": f"{TODAY:%Y-%m}", "revenue": 9000, "deals": 1}


def test_the_funnel_counts_each_deal_at_every_stage_it_reached(client):
    add(client, "deals", name="Qualified", value=100, stage="Qualified")
    add(client, "deals", name="Won", value=1000, stage="Won")
    lost = add(client, "deals", name="Lost at proposal", value=10, stage="Proposal")
    client.post(f"/api/deals/{lost}/move", json={"stage": "Lost", "index": 0})
    add(client, "deals", name="Lost straight away", value=1, stage="Lost")

    funnel = by(client.get("/api/dashboard").json()["funnel"], "stage")

    assert {stage: row["value"] for stage, row in funnel.items()} == {
        "New": 1111,
        "Qualified": 1110,
        "Proposal": 1010,
        "Negotiation": 1000,
        "Won": 1000,
    }


def test_follow_ups_not_done_show_overdue_first(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale")
    for days, description, parent in [
        (3, "Later", {"contact_id": contact}),
        (-2, "Overdue", {"deal_id": deal}),
        (1, "Done", {"contact_id": contact}),
    ]:
        add(
            client,
            "activities",
            type="call",
            description=description,
            follow_up_date=days_from_today(days),
            done=description == "Done",
            **parent,
        )
    add(client, "activities", type="note", description="No follow-up", contact_id=contact)

    follow_ups = client.get("/api/dashboard").json()["follow_ups"]

    assert [(row["description"], row["overdue"]) for row in follow_ups] == [
        ("Overdue", True),
        ("Later", False),
    ]
    assert follow_ups[0]["deal_name"] == "Big sale"


def test_recent_activity_is_the_latest_ten_entries(client):
    contact = add(client, "contacts", name="Ann")
    for hour in range(12):
        add(
            client,
            "activities",
            type="note",
            description=f"Note {hour}",
            contact_id=contact,
            happened_at=f"2020-01-01T{hour:02}:00:00Z",
        )
    deal = add(client, "deals", name="Big sale")
    client.post(f"/api/deals/{deal}/move", json={"stage": "Qualified", "index": 0})

    recent = client.get("/api/dashboard").json()["recent"]

    assert len(recent) == 10
    assert recent[0]["kind"] == "stage_change"
    assert recent[1]["description"] == "Note 11"


def test_last_months_ends_with_this_month_and_crosses_the_year():
    months = last_months(date(2026, 2, 15), 4)

    assert months == ["2025-11", "2025-12", "2026-01", "2026-02"]
