"""The sample data. Run `npm run seed` to replace everything in the database with it.

The records are the same each time, with dates set relative to today.
"""

import random
from datetime import date, datetime, time, timedelta

from sqlalchemy import delete, insert, inspect

from backend.db import connect, metadata, now, organizations
from backend.deals import OPEN_STAGES, PROBABILITY
from backend.schemas import Stage

# name, website, industry, notes, [(contact, job title)]
ORGANIZATIONS = [
    ("Harbor & Pine Furniture", "harborandpine.example", "Retail", "Three showrooms, with a fourth opening next year.",
     [("Maya Lindqvist", "Operations Director"), ("Tom Okafor", "Store Manager"), ("Elise Warren", "Buyer")]),
    ("Northwind Logistics", "northwindlogistics.example", "Transport", "Prefers quarterly billing.",
     [("Daniel Reyes", "Head of Fleet"), ("Priya Nair", "Finance Manager"), ("Owen Clarke", "Depot Manager")]),
    ("Bright Valley Dental", "brightvalleydental.example", "Healthcare", "Five clinics that share one front-desk team.",
     [("Dr. Hannah Cole", "Practice Owner"), ("Luis Ortega", "Practice Manager")]),
    ("Copper Kettle Cafes", "copperkettle.example", "Hospitality", "Busy from November to January, so avoid calls then.",
     [("Sofia Marino", "Founder"), ("Ben Adeyemi", "Area Manager")]),
    ("Summit Ridge Builders", "summitridge.example", "Construction", "Needs a purchase order for anything over $10,000.",
     [("Grace Holloway", "Managing Director"), ("Marcus Bell", "Project Manager"), ("Irene Castillo", "Accounts Payable")]),
    ("Larkspur Legal", "larkspurlegal.example", "Legal", "Security review required before signing.",
     [("Nathan Frost", "Managing Partner"), ("Amara Diallo", "Office Manager")]),
    ("Greenfield Organics", "greenfieldorganics.example", "Agriculture", "Family business, now run by the second generation.",
     [("Ruth Nakamura", "General Manager"), ("Caleb Stone", "Distribution Lead")]),
    ("Pixel & Thread", "pixelandthread.example", "Design", "Referred by Copper Kettle Cafes.",
     [("Zoe Hartman", "Creative Director"), ("Felix Moreau", "Studio Manager")]),
    ("Ironclad Fitness", "ironcladfitness.example", "Leisure", "Twelve gyms across two states.",
     [("Jordan Blake", "Chief Operating Officer"), ("Tessa Nguyen", "Membership Manager")]),
    ("Meridian Schools Trust", "meridianschools.example", "Education", "Budget is set every July.",
     [("Patricia Lowe", "Business Manager"), ("Samuel Osei", "IT Lead")]),
    ("Bluewater Marine", "bluewatermarine.example", "Manufacturing", "Makes fittings for small boats.",
     [("Erik Johansen", "Plant Manager"), ("Lucy Tran", "Procurement Lead")]),
    ("Cedar Street Pharmacy", "cedarstreet.example", "Healthcare", "Independent pharmacy with a delivery service.",
     [("Omar Haddad", "Owner"), ("Kate Brennan", "Dispensary Manager")]),
    ("Atlas Property Group", "atlasproperty.example", "Real estate", "Manages 40 buildings downtown.",
     [("Victoria Chan", "Portfolio Director"), ("Henry Walsh", "Facilities Manager"), ("Nina Petrova", "Leasing Manager")]),
    ("Fernway Travel", "fernwaytravel.example", "Travel", "Specializes in small group tours.",
     [("Isabel Duarte", "Founder"), ("Liam Foster", "Sales Manager")]),
]  # fmt: skip

PROJECTS = [
    ("Annual support plan", 18000),
    ("Inventory system", 46000),
    ("Website rebuild", 32000),
    ("Staff training program", 12500),
    ("Booking system", 38000),
    ("Reporting package", 21000),
    ("Equipment upgrade", 64000),
    ("Customer portal", 54000),
    ("Security review", 15000),
    ("Phone system", 27000),
]

# How many deals closed in each month, starting 11 months ago: (won, lost)
CLOSED = [
    (1, 1),
    (2, 0),
    (1, 1),
    (2, 1),
    (3, 0),
    (2, 1),
    (3, 1),
    (2, 0),
    (3, 1),
    (4, 1),
    (3, 1),
    (2, 0),
]
OPEN = {Stage.NEW: 7, Stage.QUALIFIED: 6, Stage.PROPOSAL: 5, Stage.NEGOTIATION: 4}

# What gets logged while a deal is at each stage
LOGGED = {
    Stage.NEW: [
        ("email", "Sent an introduction and a short overview of what we do."),
        ("call", "First call. They want to replace their current setup this year."),
        ("note", "Came to us through a referral."),
    ],
    Stage.QUALIFIED: [
        ("call", "Confirmed the budget and who needs to sign off."),
        ("note", "They're also talking to one other supplier."),
        ("email", "Sent two case studies from similar customers."),
    ],
    Stage.PROPOSAL: [
        ("email", "Sent the proposal with two pricing options."),
        ("call", "Walked through the proposal. They asked for a phased start."),
        ("note", "The finance team wants to see the costs split by quarter."),
    ],
    Stage.NEGOTIATION: [
        ("call", "Discussed payment terms. They'd like 60 days."),
        ("email", "Sent the revised contract."),
        ("note", "Their legal team is reviewing the contract."),
    ],
}
FOLLOW_UPS = [
    (-6, "call", "Asked for a call back about the delivery dates."),
    (-3, "email", "Promised to send an updated quote."),
    (-1, "call", "Left a voicemail about the contract."),
    (0, "call", "Agreed to speak again today about next steps."),
    (1, "email", "Asked for references from two customers."),
    (3, "call", "Wants to check the start date with their team first."),
    (5, "note", "Budget meeting is next week. Check how it went."),
    (9, "email", "Asked for a training schedule."),
    (14, "call", "On vacation. Call when they're back."),
]
CONTACT_NOTES = [
    ("call", "Caught up about their plans for the year."),
    ("email", "Sent the latest price list."),
    ("note", "Prefers email to phone calls."),
    ("note", "Met at the regional trade show."),
]


# Every organization is paired with a different project each time round, so names don't repeat.
DEAL_PAIRS = [
    (org, (org * 3 + lap) % len(PROJECTS)) for lap in range(5) for org in range(len(ORGANIZATIONS))
]


def month_bounds(today: date, back: int) -> tuple[date, date]:
    """The first day of the month `back` months ago, and its last day, or today if sooner."""
    first = date(today.year, today.month, 1)
    for _ in range(back):
        first = (first - timedelta(days=1)).replace(day=1)
    last_day = (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)
    return first, min(last_day, today)


class SampleData:
    """Builds the rows for each table, step by step. The steps share one random sequence,
    so they have to run in the same order each time for the data to come out the same."""

    def __init__(self, today: date):
        self.today = today
        self.rng = random.Random(7)
        self.right_now = now()
        self.data = {
            "organizations": [],
            "contacts": [],
            "deals": [],
            "activities": [],
            "stage_changes": [],
        }

    def moment(self, day: date) -> datetime:
        """A time in working hours on that day, or on the Friday before if it's a weekend."""
        rng = self.rng
        day -= timedelta(days=max(0, day.weekday() - 4))
        at = datetime.combine(day, time(rng.randint(9, 16), rng.randint(0, 59))).astimezone()
        return min(at, self.right_now - timedelta(minutes=rng.randint(5, 50)))

    def add_activity(self, day: date, kind: str, description: str, **fields):
        row = {"contact_id": None, "deal_id": None, "follow_up_date": None, "done": False} | fields
        self.data["activities"].append(
            row | {"type": kind, "description": description, "happened_at": self.moment(day)}
        )

    def add_organizations(self):
        for org_id, (name, website, industry, notes, people) in enumerate(ORGANIZATIONS, 1):
            self.data["organizations"].append(
                {
                    "id": org_id,
                    "name": name,
                    "website": website,
                    "industry": industry,
                    "notes": notes,
                }
            )
            for person, job_title in people:
                self.add_contact(person, job_title, org_id, website)

    def add_contact(self, person: str, job_title: str, org_id: int, website: str):
        first, last = person.removeprefix("Dr. ").lower().split()
        number = len(self.data["contacts"]) + 1
        self.data["contacts"].append(
            {
                "id": number,
                "name": person,
                "email": f"{first}.{last}@{website}",
                "phone": f"(555) 555-01{number:02}",
                "job_title": job_title,
                "organization_id": org_id,
                "status": "lead",
            }
        )

    def add_deal(
        self, stage: Stage, close_date: date, started: date, finished: date, lost_from=None
    ):
        deals = self.data["deals"]
        org, project = DEAL_PAIRS[len(deals)]
        project_name, price = PROJECTS[project]
        person = self.rng.choice(
            [c for c in self.data["contacts"] if c["organization_id"] == org + 1]
        )
        deal_id = len(deals) + 1
        deals.append(
            {
                "id": deal_id,
                "name": f"{ORGANIZATIONS[org][0].split(' ')[0]} {project_name.lower()}",
                "organization_id": org + 1,
                "contact_id": person["id"],
                "stage": stage,
                "value": round(price * self.rng.uniform(0.7, 1.4) / 100) * 100,
                "probability": PROBABILITY[stage],
                "close_date": close_date,
                "position": sum(d["stage"] == stage for d in deals),
            }
        )
        self.walk_stages(deal_id, stage, started, finished, lost_from)
        # The furthest any of their deals has got decides a contact's status.
        if stage == Stage.WON:
            person["status"] = "customer"
        elif stage in OPEN_STAGES[1:] and person["status"] == "lead":
            person["status"] = "qualified"

    def walk_stages(self, deal_id: int, stage: Stage, started: date, finished: date, lost_from):
        """Move the deal through its stages, logging what happened on the way."""
        last_open = lost_from or (stage if stage in OPEN_STAGES else Stage.NEGOTIATION)
        path = OPEN_STAGES[: OPEN_STAGES.index(last_open) + 1]
        if stage not in OPEN_STAGES:
            path = [*path, stage]
        step = (finished - started) / len(path)
        for i, at_stage in enumerate(path):
            day = started + step * (i + 1 if at_stage == stage and stage not in OPEN_STAGES else i)
            if i:
                self.data["stage_changes"].append(
                    {
                        "deal_id": deal_id,
                        "from_stage": path[i - 1],
                        "to_stage": at_stage,
                        "moved_at": self.moment(day),
                    }
                )
            if at_stage in LOGGED:
                self.add_activity(
                    day + step / 2, *self.rng.choice(LOGGED[at_stage]), deal_id=deal_id
                )

    def add_closed_deals(self):
        rng = self.rng
        for back, (won, lost) in zip(range(11, -1, -1), CLOSED, strict=True):
            first, last_day = month_bounds(self.today, back)
            for i in range(won + lost):
                closed = first + timedelta(days=rng.randint(0, (last_day - first).days))
                started = closed - timedelta(days=rng.randint(30, 80))
                if i < won:
                    self.add_deal(Stage.WON, closed, started, closed)
                else:
                    self.add_deal(
                        Stage.LOST, closed, started, closed, lost_from=rng.choice(OPEN_STAGES)
                    )

    def add_open_deals(self):
        rng, today = self.rng, self.today
        for stage, how_many in OPEN.items():
            for i in range(how_many):
                # One deal at each stage after New is running late.
                late = i == 1 and stage != Stage.NEW
                due = -rng.randint(3, 15) if late else rng.randint(7, 100)
                started = today - timedelta(days=rng.randint(20, 60))
                self.add_deal(
                    stage, today + timedelta(days=due), started, today - timedelta(days=1)
                )

    def add_follow_ups(self):
        rng, today, deals = self.rng, self.today, self.data["deals"]
        open_deals = [d["id"] for d in deals if d["stage"] in OPEN_STAGES]
        chosen = rng.sample(open_deals, len(FOLLOW_UPS))
        for (due, kind, description), deal_id in zip(FOLLOW_UPS, chosen, strict=True):
            # Every third follow-up is about the person, not a deal.
            person = deals[deal_id - 1]["contact_id"]
            link = {"contact_id": person} if due % 3 == 0 else {"deal_id": deal_id}
            logged = today - timedelta(days=rng.randint(1, 4) + max(0, -due))
            self.add_activity(
                logged, kind, description, follow_up_date=today + timedelta(days=due), **link
            )

    def add_contact_notes(self):
        for person in self.data["contacts"]:
            day = self.today - timedelta(days=self.rng.randint(5, 120))
            self.add_activity(day, *self.rng.choice(CONTACT_NOTES), contact_id=person["id"])


def sample_data(today: date) -> dict:
    """The rows for each table."""
    sample = SampleData(today)
    sample.add_organizations()
    sample.add_closed_deals()
    sample.add_open_deals()
    sample.add_follow_ups()
    sample.add_contact_notes()
    return sample.data


def fill(conn):
    """Replace everything in the database with the sample data."""
    for table in reversed(metadata.sorted_tables):
        conn.execute(delete(table))
    for name, rows in sample_data(date.today()).items():
        conn.execute(insert(metadata.tables[name]), rows)


def seed_if_new(engine):
    with engine.begin() as conn:
        if not inspect(conn).has_table(organizations.name):
            metadata.create_all(conn)
            fill(conn)


if __name__ == "__main__":
    engine = connect()
    with engine.begin() as conn:
        metadata.create_all(conn)
        fill(conn)
    print("The database now has the sample data.")
