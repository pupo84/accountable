# Spec: Accountable

What Accountable is and how it works, as it stands today. This is the authority on the product: when a change is finished, this file is updated to match. The stack is in `docs/TECH_STACK.md` and the look in `docs/BRAND.md`.

## Problem

A small business keeps track of its customers and sales in spreadsheets, inboxes and people's heads. Nobody can see at a glance which companies we deal with, who our contacts are, what's in the sales pipeline, what happened last with a customer or what needs doing next.

## The product

Accountable is a business management system: a sales CRM that will grow into a full Business OS, including ERP. Today it is a complete sales CRM for one person, running on their own computer: a private Salesforce that does the everyday CRM essentials really well, and feels sharp, modern and professional.

- **Users**: one salesperson, using it on their own computer every day.
- **Other systems**: none.
- It runs locally, works on Mac, Linux and Windows, and needs no internet connection once installed.
- Light mode only, designed for a laptop or desktop screen.

**Not in the product**: sign-in, user accounts or several users; a dark mode or a layout for phones; AI features; email, calendar or phone integrations; currencies other than US dollars; reports beyond the dashboard; tags or custom fields; changing the pipeline stages; importing or exporting data.

## Records

- **Organization**: a company we do business with. Name, website, industry and notes. It has many contacts and many deals.
- **Contact**: a person we deal with. Name, email, phone, job title, organization, and a status: lead, qualified or customer. A lead is a contact with the lead status; there is no separate list of leads.
- **Deal**: a potential sale. Name, organization, main contact, stage (New, Qualified, Proposal, Negotiation, Won or Lost), value in US dollars, probability of close, and expected or actual close date.
- **Activity**: something that happened, or needs to happen, with a contact or deal. Type (note, call or email), the contact or deal it relates to, a description, when it happened, and optionally a follow-up date and whether it's done.
- **Stage change**: recorded by itself whenever a deal moves stage.

## Requirements

### All tables (Organizations, Contacts, Deals)

- A search box that matches any text in the table, headings that sort, an add button, and edit and delete on each row. Stage and status sort in their natural order.
- Clicking a record's name opens its page. Linked records are links too.
- Only the name is required.
- Deleting asks first and gives the number of linked records affected:

| Deleting | Keeps | Also deletes |
|---|---|---|
| Organization | Its contacts and deals, with no organization | Nothing |
| Contact | Their deals, with no main contact | Activities logged on the contact |
| Deal | Its organization and contact | Its activities and stage changes |

### Organizations

- Table: name, industry, website, number of contacts, value of open deals.
- Page: details, notes, contacts and deals.

### Contacts

- Table: name, job title, organization, email, phone, status. A filter shows all, leads, qualified or customers.
- A new contact is a lead.
- Page: details, organization, deals and timeline. The timeline includes the activities and stage changes of deals they're the main contact for, each labelled with its deal.

### Deals

- Table: name, organization, main contact, stage, value, probability, close date.
- Page: details, linked records and timeline.
- A deal is **late** when it's open and its close date is before today. Late deals have a "Late" label in the table, on their page and on their pipeline card.
- A new deal starts at New, unless it's added in another pipeline column.

**When a deal's stage changes**, by dragging or editing:

1. Its probability becomes the new stage's: New 10%, Qualified 25%, Proposal 50%, Negotiation 75%, Won 100%, Lost 0%. A probability set by hand is kept until the stage changes again.
2. "Moved from Proposal to Negotiation" is added to its timeline and to the dashboard's recent activity.
3. Moving to Won or Lost sets the close date to today. Moving from either back to an open stage clears it, so the deal doesn't show as late.
4. Moving to Won makes the main contact a customer. Moving back out of Won leaves the contact's status as it is.

In the edit form, choosing a stage fills in the probability and close date straight away, and both can be changed before saving. Adding a deal directly at Won or Lost follows rules 1, 3 and 4. A Won or Lost deal must have a close date no later than today, so that it counts in the right month.

### Pipeline

- One column per stage, with a card for each deal: name, organization, value and close date.
- A card can be dropped anywhere in any column and stays there after a refresh. Moving it within its column changes only its place.
- Each column has an add button. New deals, and deals whose stage is changed in a form, go to the top of their column.
- The top of the board shows the total value and expected revenue of open deals. Each column shows its own. They change as soon as a card is dropped.
- If a move can't be saved, the card goes back and a message says so.
- The board shows every deal, so the Won and Lost columns keep growing; each column scrolls.

### Activities

- Added from a contact or deal: type (note, call or email), description, when it happened (now, unless changed) and an optional follow-up date.
- Timelines are newest first. Activities can be edited, deleted and marked done there. Stage changes can't be edited.
- A follow-up shows on the dashboard as a task until it's marked done.

### Dashboard

The landing page: how sales are going at a glance.

| Panel | Shows |
|---|---|
| Headline figures | Open pipeline, expected revenue, revenue won this month, deals won this month |
| Revenue won (line chart) | Value of won deals by close month, last 12 months |
| Deals won (bar chart) | Number of won deals by close month, last 12 months |
| Open pipeline (segmented bar) | Value of open deals, split by stage |
| Sales funnel (horizontal bars) | Value of all deals that reached each stage, from New to Won |
| Follow-ups | Everything not done, overdue first, then by date. Each can be marked done and links to its record |
| Recent activity | The latest 10 activities and stage changes |

Expected revenue is value times probability, added up over open deals. A deal with no value counts as $0. In the funnel, a deal counts at its current stage and every stage before it; a lost deal counts up to the last open stage it was in.

### Data and running it

- `npm run dev` installs anything missing, then starts the app and shows the address to open. Node.js and uv must be installed first, and the first start needs the internet to download libraries; after that it works offline.
- Every change is kept: it's still there after a refresh and after a restart. Sample data is added only when the database is new, so deleting every record doesn't bring it back.
- `npm run seed` replaces everything with the sample data, even while the app is running.
- The sample data is the same each time, with dates set relative to today, so every screen looks alive from the first start: organizations across several industries, contacts at every status, deals at every stage (including deals won and lost over the past months, deals expected to close in the months ahead and a few running late), and activities with some follow-ups due soon and some overdue.

## Design

### How it fits together

```
Browser: React app  →  /api  →  FastAPI  →  SQLAlchemy Core  →  SQLite (data/accountable.db)
```

- **Rules live in the backend.** One function handles every stage change, so dragging and editing can't behave differently. Each change is saved as a single transaction.
- **Frontend libraries**: React Router, TanStack Query (data), TanStack Table (tables), Recharts (charts), dnd-kit (pipeline), Tailwind CSS with shadcn/ui (forms, dialogs and menus).
- The `ACCOUNTABLE_DB` setting chooses the database file, so tests use their own.

### Data

| Table | Columns, besides `id` and `created_at` |
|---|---|
| `organizations` | name, website, industry, notes |
| `contacts` | name, email, phone, job_title, organization_id, status |
| `deals` | name, organization_id, contact_id, stage, value, probability, close_date, position |
| `activities` | type, contact_id or deal_id (exactly one), description, happened_at, follow_up_date, done |
| `stage_changes` | deal_id, from_stage, to_stage, moved_at |

- `value` is in whole US dollars. `position` is the card's place in its column.
- Close and follow-up dates are plain dates, and "today" is the computer's own date. Times are stored in UTC.
- The backend updates or deletes linked records itself, because SQLite doesn't enforce links by default.

### API

| Route | Does |
|---|---|
| `GET /api/health` | Says the backend is up |
| `/api/organizations`, `/api/contacts`, `/api/deals` | List and add. With `/{id}`: read, edit, delete |
| `POST /api/deals/{id}/move` | Moves a card to a stage and place |
| `GET /api/contacts/{id}/timeline`, `GET /api/deals/{id}/timeline` | Activities and stage changes, newest first |
| `/api/activities` | Add. With `/{id}`: edit, delete |
| `GET /api/dashboard` | Every dashboard figure |

### Look and feel

The look follows `docs/BRAND.md`, which takes priority over any general design guidance.

- **Layout**: a white sidebar with the five sections (Dashboard, Organizations, Contacts, Deals, Pipeline), the current one in Sea Green with Midnight text. White rounded panels sit on `#F0F4F5`, with no outlines, edge borders or gradients. Designed for screens 1280px wide and up.
- **Dashboard order**: headline figures, then the two monthly charts side by side, then open pipeline and funnel, then follow-ups and recent activity.
- **Fonts**: Instrument Sans for text, and JetBrains Mono for money, dates and percentages. Instrument Serif is for one line under the dashboard heading that sums up the day, such as "3 follow-ups are overdue". The fonts come with the app, so they work offline.
- **Buttons**: Sea Green with Midnight text for the main action. Delete is white on `#D91342`.
- **Charts**: the revenue line is Cerulean and the deals won bars are Sea Green. Hovering shows exact figures. Stage names and values are written in Midnight beside every stage color, since Marigold and Coral are hard to tell apart.
- **Forms** open in a dialog over the current page. Empty tables and timelines say what to add, with a button to do it.
- **Words**: short and plain. Money is written like $48,000.

The four open stages use the first four brand colors in order. Raspberry is kept for late deals and overdue follow-ups, so no stage looks like a warning. Small text uses darker shades where the brand color is below 4.5:1 contrast.

| Use | Color | Small text in that color |
|---|---|---|
| New | Sea Green `#06D6A0` | `#037D5D` |
| Qualified | Marigold `#FFC145` | `#946300` |
| Proposal | Coral `#F78C6B` | Midnight |
| Negotiation | Cerulean `#118AB2` | `#0F7698` |
| Won | Midnight `#073B4C` | Midnight |
| Lost | Sea Mist `#CDD8DB` | Midnight |
| Late or overdue | Raspberry `#EF476F` | `#D91342` |

## Later

- Sign-in, several people sharing the same data, and a record of who did what.
- Making Accountable available to people beyond the computer it runs on.
