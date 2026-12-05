"""What the screens show: lists, timelines and the dashboard's figures."""

from datetime import date

from sqlalchemy import func, literal, null, or_, select

from backend.db import activities, contacts, deals, now, organizations, stage_changes
from backend.deals import CLOSED_STAGES, OPEN_STAGES
from backend.schemas import Stage


def count(column, parent):
    """How many rows have `column` pointing at each row of `parent`."""
    return select(func.count()).where(column == parent.c.id).correlate(parent).scalar_subquery()


def rows(conn, query) -> list[dict]:
    return [dict(row) for row in conn.execute(query).mappings()]


def list_organizations(conn):
    open_value = (
        select(func.coalesce(func.sum(deals.c.value), 0))
        .where(deals.c.organization_id == organizations.c.id, deals.c.stage.in_(OPEN_STAGES))
        .correlate(organizations)
        .scalar_subquery()
    )
    return rows(
        conn,
        select(
            organizations,
            count(contacts.c.organization_id, organizations).label("contact_count"),
            count(deals.c.organization_id, organizations).label("deal_count"),
            open_value.label("open_value"),
        ).order_by(organizations.c.id.desc()),
    )


def list_contacts(conn):
    return rows(
        conn,
        select(
            contacts,
            organizations.c.name.label("organization_name"),
            count(deals.c.contact_id, contacts).label("deal_count"),
            count(activities.c.contact_id, contacts).label("activity_count"),
        )
        .outerjoin_from(contacts, organizations)
        .order_by(contacts.c.id.desc()),
    )


def list_deals(conn):
    late = deals.c.stage.in_(OPEN_STAGES) & (deals.c.close_date < date.today())
    return rows(
        conn,
        select(
            deals,
            organizations.c.name.label("organization_name"),
            contacts.c.name.label("contact_name"),
            count(activities.c.deal_id, deals).label("activity_count"),
            func.coalesce(late, False).label("late"),
        )
        .select_from(
            deals.outerjoin(organizations, deals.c.organization_id == organizations.c.id).outerjoin(
                contacts, deals.c.contact_id == contacts.c.id
            )
        )
        .order_by(deals.c.id.desc()),
    )


def activity_entries():
    return select(
        literal("activity").label("kind"),
        activities,
        activities.c.happened_at.label("at"),
        (activities.c.follow_up_date < date.today()).label("overdue"),
        deals.c.name.label("deal_name"),
        contacts.c.name.label("contact_name"),
    ).select_from(
        activities.outerjoin(deals, activities.c.deal_id == deals.c.id).outerjoin(
            contacts, activities.c.contact_id == contacts.c.id
        )
    )


def timeline(conn, contact_id=None, deal_id=None):
    """Activities and stage changes, newest first: for a contact, for a deal, or the latest 10."""
    logged = activity_entries().order_by(activities.c.happened_at.desc())
    moved = (
        select(
            literal("stage_change").label("kind"),
            stage_changes,
            stage_changes.c.moved_at.label("at"),
            deals.c.name.label("deal_name"),
            null().label("contact_id"),
        )
        .join_from(stage_changes, deals)
        .order_by(stage_changes.c.moved_at.desc())
    )
    if deal_id:
        logged = logged.where(activities.c.deal_id == deal_id)
        moved = moved.where(deals.c.id == deal_id)
    elif contact_id:
        logged = logged.where(
            or_(activities.c.contact_id == contact_id, deals.c.contact_id == contact_id)
        )
        moved = moved.where(deals.c.contact_id == contact_id)
    else:
        logged = logged.where(activities.c.happened_at <= now()).limit(10)
        moved = moved.limit(10)

    entries = sorted(rows(conn, logged) + rows(conn, moved), key=lambda e: e["at"], reverse=True)
    return entries if contact_id or deal_id else entries[:10]


def last_months(today: date, how_many: int = 12) -> list[str]:
    """Months such as "2026-12", oldest first, ending with this one."""
    months = [today.year * 12 + today.month - 1 - back for back in range(how_many)]
    return [f"{m // 12}-{m % 12 + 1:02}" for m in reversed(months)]


def stage_reached(deal, history) -> Stage:
    """The furthest stage a deal counts towards in the funnel.

    A lost deal counts up to the last open stage it was in.
    """
    if deal.stage != Stage.LOST:
        return Stage(deal.stage)
    was_in = [change.from_stage for change in history if change.from_stage in OPEN_STAGES]
    return Stage(was_in[-1]) if was_in else Stage.NEW


def dashboard(conn):
    all_deals = conn.execute(select(deals)).all()
    history = {}
    for change in conn.execute(select(stage_changes).order_by(stage_changes.c.id)):
        history.setdefault(change.deal_id, []).append(change)

    months = {month: {"revenue": 0, "deals": 0} for month in last_months(date.today())}
    pipeline = {stage: {"value": 0, "deals": 0} for stage in OPEN_STAGES}
    steps = [*OPEN_STAGES, Stage.WON]
    funnel = {stage: {"value": 0, "deals": 0} for stage in steps}
    expected = 0

    for deal in all_deals:
        value = deal.value or 0
        if deal.stage not in CLOSED_STAGES:
            pipeline[deal.stage]["value"] += value
            pipeline[deal.stage]["deals"] += 1
            expected += value * deal.probability / 100
        if deal.stage == Stage.WON and (month := months.get(f"{deal.close_date:%Y-%m}")):
            month["revenue"] += value
            month["deals"] += 1
        for stage in steps[: steps.index(stage_reached(deal, history.get(deal.id, []))) + 1]:
            funnel[stage]["value"] += value
            funnel[stage]["deals"] += 1

    follow_ups = (
        activity_entries()
        .where(activities.c.follow_up_date.is_not(None), activities.c.done.is_(False))
        .order_by(activities.c.follow_up_date, activities.c.id)
    )
    return {
        "open_value": sum(stage["value"] for stage in pipeline.values()),
        "expected_revenue": round(expected),
        "months": [{"month": month, **figures} for month, figures in months.items()],
        "pipeline": [{"stage": stage, **figures} for stage, figures in pipeline.items()],
        "funnel": [{"stage": stage, **figures} for stage, figures in funnel.items()],
        "follow_ups": rows(conn, follow_ups),
        "recent": timeline(conn),
    }
