"""The JSON API."""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from sqlalchemy import Connection, delete, insert, select, update

from backend import queries, schemas
from backend.db import activities, connect, contacts, deals, now, organizations, stage_changes
from backend.deals import add_deal, edit_deal, place
from backend.seed import seed_if_new


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = connect()
    seed_if_new(app.state.engine)
    yield
    app.state.engine.dispose()


app = FastAPI(title="Accountable", lifespan=lifespan)


def transaction(request: Request):
    with request.app.state.engine.begin() as conn:
        yield conn


# Function scope saves the changes before the response is sent, so the next request sees them.
Conn = Annotated[Connection, Depends(transaction, scope="function")]


def find(conn, table, id: int):
    row = conn.execute(select(table).where(table.c.id == id)).first()
    if row is None:
        raise HTTPException(404, f"This {table.name.removesuffix('s')} no longer exists")
    return row


def check_links(conn, fields: dict):
    """Any linked record has to exist."""
    links = {"organization_id": organizations, "contact_id": contacts, "deal_id": deals}
    for column, table in links.items():
        if fields.get(column) is not None:
            find(conn, table, fields[column])


def add(conn, table, fields: dict) -> dict:
    check_links(conn, fields)
    return {"id": conn.execute(insert(table).values(**fields)).inserted_primary_key.id}


def edit(conn, table, id: int, changes: dict):
    find(conn, table, id)
    check_links(conn, changes)
    if changes:
        conn.execute(update(table).where(table.c.id == id).values(**changes))


def remove(conn, table, id: int):
    find(conn, table, id)
    conn.execute(delete(table).where(table.c.id == id))


def unlink(conn, table, column: str, id: int):
    conn.execute(update(table).where(table.c[column] == id).values({column: None}))


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/dashboard")
def get_dashboard(conn: Conn):
    return queries.dashboard(conn)


# Organizations


@app.get("/api/organizations")
def get_organizations(conn: Conn):
    return queries.list_organizations(conn)


@app.post("/api/organizations", status_code=201)
def add_organization(conn: Conn, body: schemas.NewOrganization):
    return add(conn, organizations, body.model_dump())


@app.patch("/api/organizations/{id}", status_code=204)
def edit_organization(conn: Conn, id: int, body: schemas.EditOrganization):
    edit(conn, organizations, id, body.model_dump(exclude_unset=True))


@app.delete("/api/organizations/{id}", status_code=204)
def delete_organization(conn: Conn, id: int):
    unlink(conn, contacts, "organization_id", id)
    unlink(conn, deals, "organization_id", id)
    remove(conn, organizations, id)


# Contacts


@app.get("/api/contacts")
def get_contacts(conn: Conn):
    return queries.list_contacts(conn)


@app.post("/api/contacts", status_code=201)
def add_contact(conn: Conn, body: schemas.NewContact):
    return add(conn, contacts, body.model_dump())


@app.patch("/api/contacts/{id}", status_code=204)
def edit_contact(conn: Conn, id: int, body: schemas.EditContact):
    edit(conn, contacts, id, body.model_dump(exclude_unset=True))


@app.delete("/api/contacts/{id}", status_code=204)
def delete_contact(conn: Conn, id: int):
    unlink(conn, deals, "contact_id", id)
    conn.execute(delete(activities).where(activities.c.contact_id == id))
    remove(conn, contacts, id)


@app.get("/api/contacts/{id}/timeline")
def get_contact_timeline(conn: Conn, id: int):
    return queries.timeline(conn, contact_id=id)


# Deals


@app.get("/api/deals")
def get_deals(conn: Conn):
    return queries.list_deals(conn)


@app.post("/api/deals", status_code=201)
def post_deal(conn: Conn, body: schemas.NewDeal):
    fields = body.model_dump(exclude_unset=True) | {"stage": body.stage}
    check_links(conn, fields)
    return {"id": add_deal(conn, fields)}


@app.patch("/api/deals/{id}", status_code=204)
def patch_deal(conn: Conn, id: int, body: schemas.EditDeal):
    changes = body.model_dump(exclude_unset=True)
    check_links(conn, changes)
    edit_deal(conn, find(conn, deals, id), changes)


@app.post("/api/deals/{id}/move", status_code=204)
def move_deal(conn: Conn, id: int, body: schemas.MoveDeal):
    deal = find(conn, deals, id)
    if deal.stage == body.stage:
        place(conn, id, body.stage, body.index)
    else:
        edit_deal(conn, deal, {"stage": body.stage}, body.index)


@app.delete("/api/deals/{id}", status_code=204)
def delete_deal(conn: Conn, id: int):
    conn.execute(delete(activities).where(activities.c.deal_id == id))
    conn.execute(delete(stage_changes).where(stage_changes.c.deal_id == id))
    remove(conn, deals, id)


@app.get("/api/deals/{id}/timeline")
def get_deal_timeline(conn: Conn, id: int):
    return queries.timeline(conn, deal_id=id)


# Activities


@app.post("/api/activities", status_code=201)
def add_activity(conn: Conn, body: schemas.NewActivity):
    return add(conn, activities, {**body.model_dump(), "happened_at": body.happened_at or now()})


@app.patch("/api/activities/{id}", status_code=204)
def edit_activity(conn: Conn, id: int, body: schemas.EditActivity):
    edit(conn, activities, id, body.model_dump(exclude_unset=True))


@app.delete("/api/activities/{id}", status_code=204)
def delete_activity(conn: Conn, id: int):
    remove(conn, activities, id)
