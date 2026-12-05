"""The rules for deals: stages, probabilities, close dates and places on the pipeline."""

from backend.tests.helpers import TODAY, add, days_from_today, deal_names_in, find


def move(client, deal: int, stage: str, index: int = 0):
    response = client.post(f"/api/deals/{deal}/move", json={"stage": stage, "index": index})
    assert response.status_code == 204, response.text


def test_a_new_deal_starts_at_new_with_its_usual_probability(client):
    deal = add(client, "deals", name="Big sale")

    listed = find(client, "deals", deal)

    assert (listed["stage"], listed["probability"]) == ("New", 10)


def test_moving_stage_sets_the_new_stages_probability(client):
    deal = add(client, "deals", name="Big sale", probability=40)
    assert find(client, "deals", deal)["probability"] == 40

    move(client, deal, "Proposal")

    assert find(client, "deals", deal)["probability"] == 50


def test_a_probability_set_by_hand_with_the_stage_is_kept(client):
    deal = add(client, "deals", name="Big sale")

    client.patch(f"/api/deals/{deal}", json={"stage": "Negotiation", "probability": 60})

    assert find(client, "deals", deal)["probability"] == 60


def test_winning_closes_the_deal_today_and_makes_the_contact_a_customer(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale", contact_id=contact)

    move(client, deal, "Won")

    listed = find(client, "deals", deal)
    assert (listed["probability"], listed["close_date"]) == (100, TODAY.isoformat())
    assert find(client, "contacts", contact)["status"] == "customer"


def test_reopening_a_closed_deal_clears_its_close_date(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale", contact_id=contact, stage="Lost")
    assert find(client, "deals", deal)["close_date"] == TODAY.isoformat()

    move(client, deal, "Qualified")

    listed = find(client, "deals", deal)
    assert (listed["close_date"], listed["late"]) == (None, False)
    assert find(client, "contacts", contact)["status"] == "lead"


def test_a_deal_added_at_won_makes_its_contact_a_customer(client):
    contact = add(client, "contacts", name="Ann")

    add(client, "deals", name="Big sale", contact_id=contact, stage="Won")

    assert find(client, "contacts", contact)["status"] == "customer"


def test_a_closed_deal_cannot_close_in_the_future(client):
    response = client.post(
        "/api/deals",
        json={"name": "Big sale", "stage": "Won", "close_date": days_from_today(1)},
    )

    assert response.status_code == 422
    assert "close date" in response.json()["detail"]


def test_an_open_deal_past_its_close_date_is_late(client):
    late = add(client, "deals", name="Late", close_date=days_from_today(-1))
    on_time = add(client, "deals", name="On time", close_date=days_from_today(1))
    closed = add(client, "deals", name="Closed", stage="Won", close_date=days_from_today(-1))

    assert find(client, "deals", late)["late"] is True
    assert find(client, "deals", on_time)["late"] is False
    assert find(client, "deals", closed)["late"] is False


def test_moving_stage_is_recorded_in_the_timeline(client):
    contact = add(client, "contacts", name="Ann")
    deal = add(client, "deals", name="Big sale", contact_id=contact)

    move(client, deal, "Qualified")
    client.patch(f"/api/deals/{deal}", json={"stage": "Proposal"})

    timeline = client.get(f"/api/deals/{deal}/timeline").json()
    moves = [(entry["from_stage"], entry["to_stage"]) for entry in timeline]
    assert moves == [("Qualified", "Proposal"), ("New", "Qualified")]
    assert client.get(f"/api/contacts/{contact}/timeline").json() == timeline


def test_editing_without_changing_stage_records_no_move(client):
    deal = add(client, "deals", name="Big sale")

    client.patch(f"/api/deals/{deal}", json={"value": 5000})

    assert find(client, "deals", deal)["value"] == 5000
    assert client.get(f"/api/deals/{deal}/timeline").json() == []


def test_new_deals_go_to_the_top_of_their_column(client):
    for name in ["First", "Second", "Third"]:
        add(client, "deals", name=name)

    assert deal_names_in(client, "New") == ["Third", "Second", "First"]


def test_a_card_can_be_moved_within_its_column(client):
    _, _, third = (add(client, "deals", name=name) for name in ["A", "B", "C"])
    assert deal_names_in(client, "New") == ["C", "B", "A"]

    move(client, third, "New", index=2)

    assert deal_names_in(client, "New") == ["B", "A", "C"]
    assert client.get(f"/api/deals/{third}/timeline").json() == []


def test_a_card_dropped_in_another_column_stays_where_it_was_dropped(client):
    for name in ["X", "Y"]:
        add(client, "deals", name=name, stage="Proposal")
    moving = add(client, "deals", name="Moving")

    move(client, moving, "Proposal", index=1)

    assert deal_names_in(client, "Proposal") == ["Y", "Moving", "X"]
    assert deal_names_in(client, "New") == []
