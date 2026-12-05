"""The sample data that fills a new database."""

from datetime import date

from backend.db import connect
from backend.main import app
from backend.schemas import Stage
from backend.seed import fill, sample_data, seed_if_new


def test_a_new_database_gets_the_sample_data(seeded_client):
    organizations = seeded_client.get("/api/organizations").json()
    contacts = seeded_client.get("/api/contacts").json()
    deals = seeded_client.get("/api/deals").json()

    assert len({org["industry"] for org in organizations}) > 5
    assert {contact["status"] for contact in contacts} == {"lead", "qualified", "customer"}
    assert {deal["stage"] for deal in deals} == set(Stage)
    assert any(deal["late"] for deal in deals)


def test_the_sample_data_has_follow_ups_overdue_and_coming_up(seeded_client):
    follow_ups = seeded_client.get("/api/dashboard").json()["follow_ups"]

    assert any(row["overdue"] for row in follow_ups)
    assert not all(row["overdue"] for row in follow_ups)


def test_an_existing_database_keeps_its_records(seeded_client):
    for org in seeded_client.get("/api/organizations").json():
        seeded_client.delete(f"/api/organizations/{org['id']}")

    seed_if_new(app.state.engine)

    assert seeded_client.get("/api/organizations").json() == []


def test_seeding_replaces_everything_with_the_sample_data(seeded_client):
    seeded_client.post("/api/organizations", json={"name": "Extra"})

    with connect().begin() as conn:
        fill(conn)

    names = [org["name"] for org in seeded_client.get("/api/organizations").json()]
    assert "Extra" not in names
    assert len(names) == len(sample_data(date.today())["organizations"])


def test_the_sample_data_is_the_same_each_time():
    today = date(2026, 6, 15)

    assert sample_data(today)["deals"] == sample_data(today)["deals"]


def test_closed_deals_never_close_after_today():
    today = date(2026, 6, 15)

    deals = sample_data(today)["deals"]

    closed = [deal for deal in deals if deal["stage"] in (Stage.WON, Stage.LOST)]
    assert closed and all(deal["close_date"] <= today for deal in closed)
