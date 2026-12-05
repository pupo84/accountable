"""The rules for deals: what happens when one is added, edited or moved."""

from datetime import date

from fastapi import HTTPException
from sqlalchemy import insert, select, update

from backend.db import contacts, deals, now, stage_changes
from backend.schemas import Stage

PROBABILITY = {
    Stage.NEW: 10,
    Stage.QUALIFIED: 25,
    Stage.PROPOSAL: 50,
    Stage.NEGOTIATION: 75,
    Stage.WON: 100,
    Stage.LOST: 0,
}
OPEN_STAGES = [Stage.NEW, Stage.QUALIFIED, Stage.PROPOSAL, Stage.NEGOTIATION]
CLOSED_STAGES = [Stage.WON, Stage.LOST]


def add_deal(conn, fields: dict) -> int:
    stage = fields["stage"]
    fields.setdefault("probability", PROBABILITY[stage])
    if stage in CLOSED_STAGES and not fields.get("close_date"):
        fields["close_date"] = date.today()
    check_close_date(fields)
    deal_id = conn.execute(insert(deals).values(**fields, position=0)).inserted_primary_key.id
    place(conn, deal_id, stage, 0)
    if stage == Stage.WON:
        make_customer(conn, fields.get("contact_id"))
    return deal_id


def edit_deal(conn, deal, changes: dict, index: int = 0):
    """Save changes to a deal. If its stage changes, it goes to `index` in its new column.

    Moving stage sets the probability and close date, unless they were changed by hand as well.
    """
    old, new = deal.stage, changes.get("stage", deal.stage)
    moved = new != old
    if moved:
        changes.setdefault("probability", PROBABILITY[new])
        if new in CLOSED_STAGES:
            changes.setdefault("close_date", date.today())
        elif old in CLOSED_STAGES:
            changes.setdefault("close_date", None)

    result = {**deal._mapping, **changes}
    check_close_date(result)
    if changes:
        conn.execute(update(deals).where(deals.c.id == deal.id).values(**changes))

    if moved:
        place(conn, deal.id, new, index)
        conn.execute(
            insert(stage_changes).values(
                deal_id=deal.id, from_stage=old, to_stage=new, moved_at=now()
            )
        )
        if new == Stage.WON:
            make_customer(conn, result["contact_id"])


def check_close_date(deal: dict):
    if deal["stage"] in CLOSED_STAGES:
        close_date = deal.get("close_date")
        if close_date is None or close_date > date.today():
            raise HTTPException(
                422, f"A {deal['stage'].lower()} deal needs a close date that isn't in the future"
            )


def place(conn, deal_id: int, stage: str, index: int):
    """Put a deal at a place in its column, and renumber the column."""
    column = conn.scalars(
        select(deals.c.id)
        .where(deals.c.stage == stage, deals.c.id != deal_id)
        .order_by(deals.c.position, deals.c.id)
    ).all()
    for position, id in enumerate([*column[:index], deal_id, *column[index:]]):
        conn.execute(update(deals).where(deals.c.id == id).values(position=position))


def make_customer(conn, contact_id: int | None):
    conn.execute(update(contacts).where(contacts.c.id == contact_id).values(status="customer"))
