# BiteLine — Week 4 schema design

## 2a. Nouns in the requirements

| Req ID | Requirement | Nouns | Table or column? |
| --- | --- | --- | --- |
| FR-01 | A **student** can browse **campus food events** and see their **remaining available portions**. | student, campus food events, remaining available portions | services; tickets.status; computed availability |
| FR-02 | A **student** can join an available **event** **queue** by entering their **name** and **email**. | student, event, queue, name, email | users.name, users.email; services; tickets; queue computed |
| FR-03 | A **student** can view their **ticket number**, **status** and number of **people ahead**. | student, ticket number, status, people ahead | tickets.ticket_number, tickets.status; position computed |
| FR-04 | A **staff member** can mark a called **ticket** as served or mark it as no-show only after the **claiming grace period** expires, releasing the **reserved portion** in the latter case. | staff member, ticket, claiming grace period, reserved portion | users.role (future); tickets.status, called_at, claim_deadline_at; availability computed |
| FR-05 | A **student** can leave an active **queue** and release their **reserved food portion**. | student, queue, reserved food portion | tickets.user_id, status; availability computed |
| FR-06 | A **staff member** can call the earliest waiting **ticket** for an **event**. | staff member, ticket, event | tickets.status, created_at, called_at, claim_deadline_at, service_id |
| FR-07 | A **staff member** can view the **queue** in **joining order** for a selected **event**. | staff member, queue, joining order, event | tickets.service_id, created_at, id; queue computed |
| FR-08 | A **staff member** can create a **food event** with its **organizer**, **location**, **food description**, **total portions** and **registration schedule**. | staff member, food event, organizer, location, food description, total portions, registration schedule | services.name, organizer, location, food_description, total_portions, opens_at, closes_at |
| FR-09 | A **staff member** can edit a **food event** without reducing its **capacity** below the number of **allocated portions**. | staff member, food event, capacity, allocated portions | services.total_portions; tickets.status; allocation computed |
| FR-10 | A **student** can reserve one **food portion** by joining an **event** only while **registration** is open and portions are available. | student, food portion, event, registration | tickets.user_id, service_id, status; services.opens_at, closes_at, total_portions, is_active |
| FR-13 | A **staff member** can disable an **event** to prevent new **registrations** while preserving existing **tickets**. | staff member, event, registrations, tickets | services.is_active; tickets.service_id |
| FR-14 | A **staff member** can permanently delete a mistakenly created **ticket** after confirming the **action**. | staff member, ticket, action | tickets.id; confirmation in UI |
| FR-15 | A **staff member** can delete an **event** only when it has no associated **tickets**. | staff member, event, tickets | services.id; tickets.service_id RESTRICT |
| FR-16 | A **staff member** can distinguish voluntary **queue departures** from **no-show tickets**. | staff member, queue departures, no-show tickets | tickets.status |
| FR-17 | A **student** can view the **time** they joined the **queue** in Philippine Standard **Time**. | student, time, queue | tickets.created_at; convert to Asia/Manila |
| FR-18 | A **staff member** can view the **time** a **student** joined the **queue**. | staff member, time, student, queue | tickets.created_at, user_id |
| FR-19 | A **staff member** can access **event** and **ticket** management functions only after **authentication**. | staff member, event, ticket, authentication | users.role and email; authentication credentials deferred |
| FR-21 | A **student** can view the **remaining time** of a defined **claiming grace period** during which their **reserved food portion** is held after their **ticket** is called. | student, remaining time, claiming grace period, reserved food portion, ticket | tickets.called_at, claim_deadline_at, status; countdown computed |
| FR-22 | A **staff member** can configure the **claiming grace period duration** in minutes for each **food event**. | staff member, claiming grace period duration, food event | services.grace_period_minutes |

FR-11, FR-12 and FR-20 do not require additional persistent data. FR-19 is deferred; role alone does not implement authentication.

## 2b. Tables

- `users`: identity shared across visits.
- `services`: one campus food event per row.
- `tickets`: one reservation per row, linking a user to an event.

## 2c. Types and constraints

| Table | Column | PostgreSQL type | Constraint | Why |
| --- | --- | --- | --- | --- |
| users | id | integer GENERATED ALWAYS AS IDENTITY | PRIMARY KEY | Stable user identity |
| users | name | varchar(120) | NOT NULL; CHECK (length(trim(name)) > 0) | Student or staff name |
| users | email | varchar(120) | NOT NULL; UNIQUE; CHECK (email = lower(trim(email)) AND length(email) > 0) | Normalized identity; reuse existing user |
| users | role | varchar(20) | NOT NULL DEFAULT 'student'; CHECK (role IN ('student','staff')) | Role for future authentication |
| services | id | integer GENERATED ALWAYS AS IDENTITY | PRIMARY KEY | Stable event identity |
| services | name | varchar(120) | NOT NULL; nonblank CHECK | Event name |
| services | organizer | varchar(120) | NOT NULL; nonblank CHECK | Organizing group |
| services | location | varchar(200) | NOT NULL; nonblank CHECK | Collection venue |
| services | food_description | text | NOT NULL; nonblank CHECK | Food offered |
| services | total_portions | integer | NOT NULL; CHECK (total_portions > 0) | Configured supply |
| services | opens_at | timestamptz | NOT NULL | Registration opening |
| services | closes_at | timestamptz | NOT NULL; CHECK (closes_at > opens_at) | Registration closing |
| services | is_active | boolean | NOT NULL DEFAULT true | Disable new joins; add in second migration |
| services | grace_period_minutes | integer | NOT NULL DEFAULT 5; CHECK (grace_period_minutes BETWEEN 1 AND 60) | Per-event claiming policy |
| services | next_ticket_number | integer | NOT NULL DEFAULT 1; CHECK (next_ticket_number > 0) | Allocation sequence; prevents reuse after deletion |
| tickets | id | integer GENERATED ALWAYS AS IDENTITY | PRIMARY KEY | Internal ticket identity |
| tickets | user_id | integer | NOT NULL; FOREIGN KEY REFERENCES users(id) ON DELETE RESTRICT | Ticket owner |
| tickets | service_id | integer | NOT NULL; FOREIGN KEY REFERENCES services(id) ON DELETE RESTRICT | Food event |
| tickets | ticket_number | integer | NOT NULL; CHECK (ticket_number > 0); UNIQUE (service_id, ticket_number) | Event-specific display number |
| tickets | status | varchar(20) | NOT NULL DEFAULT 'waiting'; CHECK (status IN ('waiting','called','served','no-show','left')) | Lifecycle state |
| tickets | created_at | timestamptz | NOT NULL DEFAULT now() | Joining time and FIFO order |
| tickets | called_at | timestamptz | Nullable; CHECK (called_at >= created_at) | Actual call time |
| tickets | claim_deadline_at | timestamptz | Nullable; CHECK (claim_deadline_at > called_at) | Deadline promised at call time; unaffected by later event edits |

Nonblank CHECK means `CHECK (length(trim(column_name)) > 0)` for the named column.

Additional table-level ticket constraints:

- `UNIQUE (service_id, ticket_number)` enforces event-specific numbering.
- `CHECK ((called_at IS NULL) = (claim_deadline_at IS NULL))` keeps call timestamps paired.
- `CHECK (status NOT IN ('called','served','no-show') OR called_at IS NOT NULL)` requires a call before those states.
- `CHECK (status <> 'waiting' OR called_at IS NULL)` prevents a waiting ticket from carrying a call timestamp.
- Partial unique index on tickets (user_id, service_id)
  WHERE status IN ('waiting', 'called') to prevent
  duplicate active reservations for the same event.
- CHECK on users.email requiring a basic valid
  email address structure.

Transaction rules (not enforceable by a simple row CHECK): lock the service row before joining, editing capacity or changing allocation; validate active state, registration window and availability; allocate and increment next_ticket_number in the same transaction. All writers follow the same locking order (service then ticket). Call the earliest waiting ticket ordered by created_at, id. Set called_at and claim_deadline_at together using the current event policy. Serve a called ticket without waiting for expiry; permit no-show only when the deadline has passed. A called ticket remains allocated until staff marks no-show or the student leaves. Do not automatically expire tickets. Leave is a soft status change; confirmed staff deletion is a hard delete. No additional duplicate-user-per-event policy is assumed.
- Reject duplicate active reservations.
- Validate email formatting before inserting users.
- Permit confirmed hard deletion only for non-served
  tickets. Preserve served tickets as distribution
  history.

Availability = total_portions minus count of tickets in waiting, called or served status. Queue position, counts and countdown are computed. The allocation sequence is not a queue count: it preserves monotonic numbering after deletion. The claim deadline is a historical commitment, not a live countdown; changing an event policy does not change existing calls. Display timestamps in Asia/Manila.

## 2d. ERD

![ERD](erd.png)

One user can have zero or many tickets. Each ticket belongs to exactly one user. One service can have zero or many tickets. Each ticket belongs to exactly one service. Users and services have a many-to-many association through tickets, which represent individual visits.

| Foreign key | Delete rule | Reason |
| --- | --- | --- |
| tickets.user_id → users.id | RESTRICT | Preserve ticket history and ownership. |
| tickets.service_id → services.id | RESTRICT | Prevent deletion of an event with any tickets, including historical tickets (FR-15). |

## 2e. Normalization

1. **1NF:** No column contains a list. Each field contains one value; each ticket is a separate row.
2. **2NF:** Yes, all non-key attributes depend on the whole key. Tickets use a single-column primary key and an alternate composite unique key. There is no separate composite-primary-key join table; visit attributes describe the individual ticket.
3. **3NF:** No personal name/email or event details are copied into tickets. The event policy and a particular ticket's promised deadline are distinct facts. Organizer is a text label, not a managed organization entity. No computed counts or positions are stored.

## Provisional decisions for review

- Grace period default: 5 minutes; allowed range: 1–60 minutes. Confirm during Part 3.
- Existing calls retain their original deadline when staff changes event policy.
- FR-04 is interpreted as restricting only no-show until expiry, not serving.
- Browser notifications require permission and a running page; no persistent subscription table is needed.
- Staff authentication is deferred; no password column is introduced in Week 4.
- is_active is shown in the target schema but introduced in the second migration as required by Part 9.
