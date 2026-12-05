"""What the API accepts. The Edit versions only change the fields that are sent."""

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, model_validator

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
    name: Text = None


class ContactFields(BaseModel):
    email: str | None = None
    phone: str | None = None
    job_title: str | None = None
    organization_id: int | None = None
    status: Status = "lead"


class NewContact(ContactFields):
    name: Text


class EditContact(ContactFields):
    name: Text = None


class DealFields(BaseModel):
    organization_id: int | None = None
    contact_id: int | None = None
    stage: Stage = Stage.NEW
    value: Dollars | None = None
    probability: Percent = None
    close_date: date | None = None


class NewDeal(DealFields):
    name: Text


class EditDeal(DealFields):
    name: Text = None


class MoveDeal(BaseModel):
    stage: Stage
    index: int = Field(ge=0)


class NewActivity(BaseModel):
    type: ActivityType
    contact_id: int | None = None
    deal_id: int | None = None
    description: Text
    happened_at: AwareDatetime = None
    follow_up_date: date | None = None
    done: bool = False

    @model_validator(mode="after")
    def one_parent(self):
        if (self.contact_id is None) == (self.deal_id is None):
            raise ValueError("An activity belongs to one contact or one deal")
        return self


class EditActivity(BaseModel):
    type: ActivityType = None
    description: Text = None
    happened_at: AwareDatetime = None
    follow_up_date: date | None = None
    done: bool = None
