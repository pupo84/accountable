"""What the API accepts. The Edit versions only change the fields that are sent.

A field that is `MISSING` wasn't sent, and is left out of `model_dump()`.
"""

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import (
    MISSING,
    AwareDatetime,
    BaseModel,
    Field,
    StringConstraints,
    model_validator,
)

from backend.db import now

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Dollars = Annotated[int, Field(ge=0, le=1_000_000_000_000)]
Percent = Annotated[int, Field(ge=0, le=100)]
Status = Literal["lead", "qualified", "customer"]
ActivityType = Literal["note", "call", "email"]


class Stage(StrEnum):
    NEW = "New"
    QUALIFIED = "Qualified"
    PROPOSAL = "Proposal"
    NEGOTIATION = "Negotiation"
    WON = "Won"
    LOST = "Lost"


class OrganizationFields(BaseModel):
    website: str | None = None
    industry: str | None = None
    notes: str | None = None


class NewOrganization(OrganizationFields):
    name: Text


class EditOrganization(OrganizationFields):
    name: Text | MISSING = MISSING


class ContactFields(BaseModel):
    email: str | None = None
    phone: str | None = None
    job_title: str | None = None
    organization_id: int | None = None
    status: Status = "lead"


class NewContact(ContactFields):
    name: Text


class EditContact(ContactFields):
    name: Text | MISSING = MISSING


class DealFields(BaseModel):
    organization_id: int | None = None
    contact_id: int | None = None
    stage: Stage = Stage.NEW
    value: Dollars | None = None
    probability: Percent | MISSING = MISSING
    close_date: date | None = None


class NewDeal(DealFields):
    name: Text


class EditDeal(DealFields):
    name: Text | MISSING = MISSING


class MoveDeal(BaseModel):
    stage: Stage
    index: int = Field(ge=0)


class NewActivity(BaseModel):
    type: ActivityType
    contact_id: int | None = None
    deal_id: int | None = None
    description: Text
    happened_at: AwareDatetime = Field(default_factory=now)
    follow_up_date: date | None = None
    done: bool = False

    @model_validator(mode="after")
    def one_parent(self):
        if (self.contact_id is None) == (self.deal_id is None):
            raise ValueError("An activity belongs to one contact or one deal")
        return self


class EditActivity(BaseModel):
    type: ActivityType | MISSING = MISSING
    description: Text | MISSING = MISSING
    happened_at: AwareDatetime | MISSING = MISSING
    follow_up_date: date | None = None
    done: bool | MISSING = MISSING
