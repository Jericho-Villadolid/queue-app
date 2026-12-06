# CCC181 — Week 4: Database Persistence

## 1. Title Details

| Detail | Information |
| --- | --- |
| Application | BiteLine |
| Tagline | Virtual queues for free campus food |
| Setting | University campus food distribution events |
| Student name | Jericho Zhadraq S. Villadolid |
| Student ID | 2024-0059 |
| Section | CS3A |
| Date | December 6, 2026 |
| Repository | [BiteLine on GitHub](https://github.com/Jericho-Villadolid/queue-app) |
| Branch | `feature/week4-database` |
| Pull request | https://github.com/Jericho-Villadolid/queue-app/pull/5 |
| Database | PostgreSQL 17.12 |
| Database environment | Docker Compose |
| Backend | Flask, SQLAlchemy and Flask-Migrate |

BiteLine is a virtual queue application designed for campus events offering free food and snacks. It allows students to reserve available food portions and monitor their queue positions remotely, while event volunteers manage registrations, claiming periods and food distribution.

The objective of Week 4 was to replace the temporary in-memory storage developed during Week 3 with a persistent relational database, enforce data integrity and demonstrate database-backed CRUD operations.

---

## 2. Requirements

The application requirements were expanded and refined to support persistent storage, database integrity and the needs of students and campus event organizers.

The complete requirements document is available at [BiteLine Requirements](../requirements.md).

### Requirements Summary

| Requirement category | Count |
| --- | ---: |
| Functional requirements | 22 |
| Setting-specific functional requirements | 7 |
| Non-functional requirements | 8 |
| Functional requirements involving persistent data | 19 |

### Personas

**Juan Fillibuster — Student**

A university student who wants to reserve food during campus events without wasting limited time between classes physically waiting in line.

**Anna de Serva — Staff Member**

A student council member or event volunteer responsible for managing food distribution, maintaining fair queue order and monitoring available portions.

See [Week 3 Personas](../week3/personas.md).

### Minimum Viable Product

The MVP includes the following functional requirements:

| Requirement IDs | Functionality |
| --- | --- |
| FR-01–FR-03 | Browse events, join queues and monitor ticket status |
| FR-04–FR-07 | Serve students, handle no-shows, leave queues and manage queue order |
| FR-08–FR-10 | Create and edit events, manage capacity and reserve portions |
| FR-11–FR-12 | Automatic student and staff updates |
| FR-13–FR-16 | Event activation, restricted deletion and historical ticket statuses |
| FR-18 | Staff access to joining timestamps |
| FR-19 | Staff authentication, scheduled for a later week |
| FR-20–FR-22 | Browser notifications, claiming countdowns and configurable grace periods |

The MVP also includes NFR-01 through NFR-07, covering persistence, data integrity, accessibility, security, responsiveness and mobile usability.

FR-17 is classified as Could but was retained for Week 4 to display joining timestamps.

FR-19 remains deferred until Week 11.

### Stakeholder Validation

The requirements were reviewed with a second-year university student.

| Feedback | Resulting change |
| --- | --- |
| Students should receive a notification when their ticket is called instead of constantly monitoring the application. | FR-20 was changed from Could to Must and scheduled for Week 4. |
| Students need sufficient time to reach the venue after being called. | FR-21 and FR-22 were added, and FR-04 was revised to enforce a claiming grace period. |
| Knowing the exact queue joining time is not particularly important to students. | FR-17 was changed from Must to Could but retained for the assignment. |

The feedback helped establish a configurable claiming period and browser notifications as important features for the campus food distribution setting.

### Out of Scope

- Online payments, because BiteLine manages free food events.
- Food delivery, because students collect their portions at designated campus venues.

---

## 3. Entity Relationship Diagram

BiteLine uses three related PostgreSQL tables: `users`, `services` and `tickets`.

![BiteLine Entity Relationship Diagram](erd.png)

### Relationships

- One user can have zero or many tickets.
- Each ticket belongs to exactly one user.
- One service can have zero or many tickets.
- Each ticket belongs to exactly one service.
- Users and services have a many-to-many association through tickets.

The tickets table represents individual food reservations and connects students to the events they join.

Both foreign keys use `ON DELETE RESTRICT` to prevent the deletion of users or events that still have associated ticket records.

### Normalization

The schema follows the first three normal forms:

- **1NF:** Each column contains an individual value rather than a list of values.
- **2NF:** Non-key attributes depend on the complete key of their respective table.
- **3NF:** User information and event information are stored separately instead of being duplicated in ticket records.

Queue positions, available portions, dashboard counts and remaining claiming times are calculated rather than stored as redundant database fields.

The complete column definitions, constraints, requirement mappings and design rationale are available in [Database Schema](schema.md).

---

## 4. Schema

The final database contains three application tables and one Alembic migration tracking table.

### PostgreSQL Table Verification

The initial migration was inspected using:

```sql
\dt
```

Observed table list:

```text
               List of relations
 Schema |      Name       | Type  |  Owner
--------+-----------------+-------+----------
 public | alembic_version | table | biteline
 public | services        | table | biteline
 public | tickets         | table | biteline
 public | users           | table | biteline
(4 rows)
```

![PostgreSQL table verification](screenshots/migration-initial-tables.png)

### Users Table

Command:

```sql
\d users
```

The following is a condensed transcription of the captured PostgreSQL schema output.

```text
Table "public.users"

Column | Type                   | Nullable | Default
-------+------------------------+----------+-----------------------------
id     | integer                | not null | generated always as identity
name   | character varying(120) | not null |
email  | character varying(120) | not null |
role   | character varying(20)  | not null | 'student'

Indexes:
    users_pkey PRIMARY KEY (id)
    users_email_key UNIQUE (email)

Check constraints:
    ck_users_name
        CHECK (length(trim(name)) > 0)

    ck_users_email_normalized
        CHECK (email = lower(trim(email))
               AND length(email) > 0)

    ck_users_email_format
        CHECK (email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$')

    ck_users_role
        CHECK (role IN ('student', 'staff'))

Referenced by:
    tickets_user_id_fkey
        FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE RESTRICT
```

![Users table schema](screenshots/schema-users.png)

The users table stores shared student identities. A normalized unique email address allows an existing user to be reused when registering for another food event.

The role field supports future authorization requirements but does not currently implement authentication.

### Services Table

Command:

```sql
\d services
```

Condensed transcription of the initial schema output:

```text
Table "public.services"

Column               | Type                     | Nullable | Default
---------------------+--------------------------+----------+-----------------------------
id                   | integer                  | not null | generated always as identity
name                 | character varying(120)   | not null |
organizer            | character varying(120)   | not null |
location             | character varying(200)   | not null |
food_description     | text                     | not null |
total_portions       | integer                  | not null |
opens_at             | timestamp with time zone | not null |
closes_at            | timestamp with time zone | not null |
grace_period_minutes | integer                  | not null | 5
next_ticket_number   | integer                  | not null | 1

Indexes:
    services_pkey PRIMARY KEY (id)

Check constraints:
    ck_services_name
        CHECK (length(trim(name)) > 0)

    ck_services_organizer
        CHECK (length(trim(organizer)) > 0)

    ck_services_location
        CHECK (length(trim(location)) > 0)

    ck_services_food_description
        CHECK (length(trim(food_description)) > 0)

    ck_services_total_portions
        CHECK (total_portions > 0)

    ck_services_schedule
        CHECK (closes_at > opens_at)

    ck_services_grace_period
        CHECK (grace_period_minutes BETWEEN 1 AND 60)

    ck_services_next_ticket_number
        CHECK (next_ticket_number > 0)

Referenced by:
    tickets_service_id_fkey
        FOREIGN KEY (service_id)
        REFERENCES services(id) ON DELETE RESTRICT
```

![Initial services table schema](screenshots/schema-services.png)

The second migration subsequently added the following column:

```text
Column    | Type    | Nullable | Default
----------+---------+----------+--------
is_active | boolean | not null | true
```

![Service activation column verification](screenshots/migration-is-active.png)

The services table stores food event details, registration schedules, total portions, activation states, claiming policies and ticket numbering sequences.

### Tickets Table

Command:

```sql
\d tickets
```

Condensed transcription of the captured PostgreSQL schema output:

```text
Table "public.tickets"

Column            | Type                     | Nullable | Default
------------------+--------------------------+----------+-----------------------------
id                | integer                  | not null | generated always as identity
user_id           | integer                  | not null |
service_id        | integer                  | not null |
ticket_number     | integer                  | not null |
status            | character varying(20)   | not null | 'waiting'
created_at        | timestamp with time zone | not null | now()
called_at         | timestamp with time zone |          |
claim_deadline_at | timestamp with time zone |          |

Indexes:
    tickets_pkey PRIMARY KEY (id)

    uq_tickets_service_number
        UNIQUE (service_id, ticket_number)

    uq_ticket_user_service_active
        UNIQUE (user_id, service_id)
        WHERE status IN ('waiting', 'called')

Check constraints:
    ck_tickets_number
        CHECK (ticket_number > 0)

    ck_tickets_status
        CHECK (status IN
            ('waiting', 'called', 'served', 'no-show', 'left'))

    ck_tickets_called_at
        CHECK (called_at >= created_at)

    ck_tickets_claim_deadline
        CHECK (claim_deadline_at > called_at)

    ck_tickets_call_timestamps
        CHECK ((called_at IS NULL) =
               (claim_deadline_at IS NULL))

    ck_tickets_called_status
        CHECK (status NOT IN ('called', 'served', 'no-show')
               OR called_at IS NOT NULL)

    ck_tickets_waiting_status
        CHECK (status <> 'waiting'
               OR called_at IS NULL)

Foreign-key constraints:
    tickets_user_id_fkey
        FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE RESTRICT

    tickets_service_id_fkey
        FOREIGN KEY (service_id)
        REFERENCES services(id) ON DELETE RESTRICT
```

![Tickets table schema](screenshots/schema-tickets.png)

The tickets table stores each food reservation, its associated user and event, its displayed ticket number, lifecycle status and relevant timestamps.

The composite unique constraint allows different events to have independent ticket numbering while preventing duplicate ticket numbers within the same event.

The partial unique index prevents a student from holding multiple active reservations for the same event.

---

## 5. Design Decisions

### Decision 1 — Independent Event Ticket Numbers

Related requirements: FR-02, FR-03 and NFR-02.

Each food event has its own ticket numbering sequence rather than using the database-generated ticket ID as the displayed ticket number.

The `services.next_ticket_number` field stores the next available event-specific number, while the tickets table enforces a unique combination of `service_id` and `ticket_number`.

This allows different events to issue ticket #001 independently.

Ticket numbers are not reused when tickets are permanently deleted during the lifetime of the database. This avoids confusing students and staff with previously issued numbers.

PostgreSQL transactions and service row locks coordinate ticket number allocation during registration.

### Decision 2 — Calculate Availability and Queue Position

Related requirements: FR-01, FR-03, FR-05, FR-07, FR-09, FR-10 and NFR-03.

Available portions and queue positions are calculated from existing ticket records instead of being stored as independent columns.

Available portions are calculated using:

```text
Available portions =
Total portions - (Waiting + Called + Served)
```

Waiting and called tickets reserve portions, while served tickets account for portions that have already been distributed.

Tickets marked as left or no-show no longer consume an available portion.

Queue position is calculated by counting earlier waiting and called tickets belonging to the same event. Tickets are ordered using their joining timestamps and database IDs.

This avoids inconsistencies that could occur if calculated counts and positions were stored separately.

It also supports Juan's need for accurate queue information and Anna's need for reliable food allocation.

### Decision 3 — Preserve Individual Claiming Deadlines

Related requirements: FR-04, FR-21 and FR-22.

Each event has a configurable claiming grace period stored in `services.grace_period_minutes`.

When a ticket is called, its actual calling time and claiming deadline are stored in `tickets.called_at` and `tickets.claim_deadline_at`.

The default claiming period is five minutes, and staff can configure a duration between one and sixty minutes.

The deadline is stored independently so that changing the event's grace period does not alter a deadline already promised to a student.

The countdown is calculated dynamically from the stored deadline.

After the deadline expires, staff may manually mark the student as no-show. Expiration alone does not automatically cancel the reservation.

This decision responds directly to stakeholder feedback that students need enough time to reach the venue after being called.

---

## 6. Schema Self-Review

The schema was reviewed before implementation to identify missing constraints, potential redundancy and deletion-related problems.

The complete review is available in [Schema Self-Review](schema-review.md).

| Problem identified | Change implemented |
| --- | --- |
| A user could receive multiple active tickets for the same event despite unique ticket numbers. | Added a partial unique index on `user_id` and `service_id` for waiting and called tickets. |
| Email normalization and uniqueness did not reject malformed email addresses. | Added a database email-format CHECK constraint and Flask email validation. |
| Permanently deleting a served ticket would incorrectly make a consumed food portion available again. | Restricted normal staff hard deletion to non-served tickets and retained served history. |
| Calculating deadlines from the current event grace period would change existing student deadlines whenever the event was edited. | Retained a separate `claim_deadline_at` value assigned when the ticket is called. |

The review improved database integrity without introducing unnecessary tables or duplicating calculated results.

The final design retains users, services and tickets as the three principal application tables.

---

## 7. Migrations

Flask-Migrate and Alembic manage changes to the PostgreSQL schema.

Two migrations were created during Week 4.

| Revision | Migration | Purpose |
| --- | --- | --- |
| `735d876cbea2` | Initial tables | Creates the users, services and tickets tables with their primary keys, foreign keys, defaults, unique indexes and CHECK constraints. |
| `6a3dc7b5aa74` | Add `services.is_active` | Adds a non-nullable Boolean activation field with a default value of true, allowing events to be disabled without deleting their history. |

The migration scripts are stored in [migrations/versions](../../migrations/versions/).

### First Migration

The initial database schema was created using the existing Alembic migration workflow.

```bash
flask --app app db init
flask --app app db migrate -m "initial tables"
flask --app app db upgrade
```

The resulting tables were inspected using PostgreSQL's `\dt` and `\d` commands.

![Initial migration tables](screenshots/migration-initial-tables.png)

### Second Migration

The service activation field was introduced through a separate migration.

```bash
flask --app app db migrate -m "add services.is_active"
flask --app app db upgrade
```

The existing seeded services retained their records and received active status.

![Second migration verification](screenshots/migration-is-active.png)

### Migration Reproducibility

Both migrations were subsequently applied to a completely empty database during the Part 11 rebuild test.

![Successful migration rebuild](screenshots/rebuild-migrations.png)

The current database revision was confirmed as:

```text
6a3dc7b5aa74 (head)
```

### Seed Data

The seed command creates two starting food events:

| Event | Total portions | Claiming period |
| --- | ---: | ---: |
| Free Ice Cream: by CCS SC | 50 | 5 minutes |
| Free Pizza Slices: by CEBA SC | 100 | 5 minutes |

The command was executed twice during the rebuild test.

```text
Services are ready. Added 2 event(s).
Services are ready. Added 0 event(s).
```

![Seed command verification](screenshots/rebuild-seed.png)

The second execution created no duplicate services, demonstrating repeatable seed behavior.

---

## 8. CRUD Operations

All queue registrations and management operations now use PostgreSQL through SQLAlchemy.

The former in-memory ticket and service lists were replaced by database-backed models, queries and transactions.

All data-changing operations use POST requests.

### Create — Join a Queue

**Route:** `POST /join`

**Requirements:** FR-02, FR-10

Students register by selecting an event and entering their name and email address.

Flask validates the submitted information and checks whether the event is active, registration is open, portions are available and the student does not already have an active ticket for that event.

An existing user can be reused through their normalized email address.

A new ticket is created using the event's next ticket number, and the transaction is committed before redirecting to the My place page.

![Successful ticket creation](screenshots/rebuild-new-ticket.png)

The database rebuild test successfully created ticket #001 for a new student named Newer Ticket.

Earlier registration testing also demonstrated that a single user could hold separate tickets for two different events.

![User reuse and registration verification](screenshots/registration-db-verification.png)

The database contained one user and two tickets. Each event allocated one portion independently.

### Read — My Place and Staff Dashboard

**Routes:**

- `GET /queue/<service_id>/<ticket_id>`
- `GET /staff`

**Requirements:** FR-01, FR-03, FR-07, FR-17, FR-18

The My place page reads a student's ticket information from PostgreSQL and displays the event, ticket number, current status, joining time and queue position.

![Student ticket information](screenshots/rebuild-new-ticket.png)

The staff dashboard retrieves tickets for the selected event and displays available portions, waiting tickets, called tickets, served tickets and historical records.

![Database-backed staff dashboard](screenshots/persistence-after-dashboard-icecream.png)

Joining timestamps are stored using timezone-aware PostgreSQL timestamps and displayed in Philippine Standard Time.

![Ticket joining timestamps](screenshots/read-ticket-joined-pht.png)

Queue positions are calculated from earlier active tickets rather than stored directly.

![People ahead calculation](screenshots/read-people-ahead.png)

The SQL verification produced the following results:

| Event | Ticket | People ahead |
| --- | --- | ---: |
| Ice Cream | #001 | 0 |
| Ice Cream | #002 | 1 |
| Ice Cream | #003 | 2 |
| Pizza Slices | #001 | 0 |

### Update — Staff Ticket Actions

**Routes:**

- `POST /staff/tickets/<service_id>/<ticket_id>/call`
- `POST /staff/tickets/<service_id>/<ticket_id>/serve`
- `POST /staff/tickets/<service_id>/<ticket_id>/no-show`

**Requirements:** FR-04, FR-06, FR-21, FR-22

Staff can call the earliest waiting ticket for an event.

Calling a ticket records its calling time and claiming deadline.

A called ticket can subsequently be marked as served. The no-show operation is restricted until the claiming deadline has expired.

![Called and served tickets](screenshots/persistence-after-dashboard-icecream.png)

The captured dashboard shows:

- Ticket #006 marked as served.
- Ticket #007 marked as called.
- Ticket #008 remaining in waiting status.
- The claiming deadline associated with ticket #007.

The available portions remain unchanged when a ticket is called or served because its portion was already allocated when the student joined.

The screenshot also shows the expired claiming period. The actual server-side rejection of premature no-show requests requires separate targeted verification.

### Soft Delete — Leave the Queue

**Route:** `POST /queue/<service_id>/<ticket_id>/leave`

**Requirements:** FR-05, FR-16

Students can voluntarily leave an active queue.

Instead of deleting the corresponding ticket record, the application changes its status to `left`.

This releases the reserved portion while retaining the original ticket information for historical reporting.

![Soft-deleted ticket retained in history](screenshots/persistence-after-dashboard-pizza.png)

Ticket #004 remained visible in the Pizza event's history with Left status.

Ticket #005 remained waiting, and the event displayed 99 of 100 portions available.

This demonstrates that cancelled tickets can be retained without consuming a food portion.

### Hard Delete — Delete a Mistaken Ticket

**Route:** `POST /staff/tickets/<service_id>/<ticket_id>/delete`

**Requirement:** FR-14

Staff can permanently remove a mistakenly created non-served ticket.

The application requests confirmation before submitting the deletion form.

The backend prevents permanent deletion of served tickets because removing them would incorrectly increase the number of available food portions.

Ticket numbers are not reused after deletion.

![Staff deletion controls](screenshots/persistence-after-dashboard-icecream.png)

The captured dashboard shows Delete controls for active tickets and a retained indicator for served tickets.

This screenshot demonstrates the availability of the deletion controls but does not independently prove that a confirmed hard deletion successfully removed a database row.

<!-- Replace or supplement this evidence with a screenshot of a successful hard deletion. -->

### Service Management

The Manage services page provides database-backed event management.

| Method | Route | Purpose | Requirement |
| --- | --- | --- | --- |
| GET | `/staff/services` | View and manage existing events | FR-08, FR-09 |
| POST | `/staff/services` | Create an event | FR-08 |
| POST | `/staff/services/<service_id>/edit` | Edit an event or change its active state | FR-09, FR-13, FR-22 |
| POST | `/staff/services/<service_id>/delete` | Delete an event without associated tickets | FR-15 |

An event's name, organizer, location, food description, total portions, registration schedule and claiming grace period can be configured through the management interface.

Inactive events are excluded from student registrations while their existing tickets are retained.

The database foreign key prevents deletion of a service referenced by tickets.

![Service management form](screenshots/validation-browser-required-event.png)

### Additional Database Verification

Ticket timestamps were inspected directly in PostgreSQL.

![Ticket timestamp verification](screenshots/crud-ticket-timestamps.png)

Ticket counts were grouped by status.

![Ticket status counts](screenshots/crud-ticket-status-counts.png)

Event capacities, claiming periods, activation states and ticket numbering sequences were inspected.

![Service configuration](screenshots/crud-service-settings.png)

Available portions were calculated from allocated ticket statuses.

![Portion allocation verification](screenshots/crud-portion-allocation.png)

These screenshots provide supporting database evidence for the application's queue and event management operations.

---

## 9. Validation

BiteLine implements validation at three independent layers:

1. Browser-side HTML validation.
2. Flask server-side validation.
3. PostgreSQL database constraints.

The complete testing procedure, actual errors and screenshots are documented in [Validation in Three Layers](validation.md).

### Browser Validation

Browser validation provides immediate feedback for missing fields, invalid email addresses, oversized text input and numeric values outside permitted limits.

The tested conditions included:

- Empty student name.
- Invalid email address.
- Maximum name length.
- Zero total portions.
- Claiming period exceeding sixty minutes.
- Empty event name.
- Missing registration dates.

The validation report records that a 300-character pasted name was truncated to the permitted 120 characters.

![Required student name validation](screenshots/validation-browser-required-name.png)

![Invalid claiming period validation](screenshots/validation-browser-max-grace.png)

### Flask Validation

Five invalid requests were submitted directly using `curl.exe`, bypassing browser validation.

| Test | Observed HTTP response |
| --- | --- |
| Empty name and invalid email | 400 Bad Request |
| Name exceeding 120 characters | 400 Bad Request |
| Nonexistent service | 400 Bad Request |
| Invalid email | 400 Bad Request |
| Inactive service | 400 Bad Request |

![Flask rejection of invalid service](screenshots/validation-flask-invalid-service.png)

![Flask rejection of inactive service](screenshots/validation-flask-inactive-service.png)

All five requests returned the expected HTTP rejection response.

The available evidence does not establish immediate before-and-after database counts for these requests, so unchanged record counts were not independently confirmed.

### PostgreSQL Validation

Eleven invalid SQL operations were tested directly through psql.

| Constraint | Test result |
| --- | --- |
| Foreign key | Invalid service reference rejected |
| Unique email | Duplicate email rejected |
| Composite unique ticket number | Duplicate event ticket number rejected |
| Ticket status CHECK | Unsupported status rejected |
| Total portions CHECK | Zero portions rejected |
| Grace period CHECK | Invalid claiming period rejected |
| Registration schedule CHECK | Invalid event schedule rejected |
| NOT NULL | Missing student name rejected |
| ON DELETE RESTRICT | Referenced service deletion rejected |
| Primary key | Duplicate user ID rejected |
| Partial unique index | Duplicate active reservation rejected |

All eleven PostgreSQL constraint tests produced the expected rejection errors.

Each invalid SQL operation was executed inside a separate transaction and followed by a rollback.

The Flask application also handles database integrity errors with transaction rollback.

### Most Useful PostgreSQL Error

The partial unique index violation was particularly useful because it demonstrated that PostgreSQL independently prevents duplicate active reservations for the same user and event.

Actual error:

```text
ERROR: duplicate key value violates unique constraint "uq_ticket_user_service_active"
DETAIL: Key (user_id, service_id)=(1, 1) already exists.
```

![Duplicate active reservation rejected](screenshots/validation-db-partial-unique.png)

This protects the fairness of food distribution even if application validation is bypassed.

The ordinary composite ticket-number constraint alone would not prevent a user from receiving two differently numbered active reservations.

### Database Defaults

The database schema defines generated identity values and server-side defaults for user roles, ticket statuses and creation timestamps.

A direct insertion test produced a successful insertion followed by rollback.

However, the screenshot does not contain the complete returned default values.

The captured schema inspection confirms that these defaults are declared.

### SQL Injection Prevention

The Python source code was checked for SQL statements constructed using f-strings.

The executed grep commands returned no matching lines.

![SQL injection source-code verification](screenshots/validation-sql-injection.png)

Database operations use SQLAlchemy expressions and bound parameters rather than concatenating submitted values into SQL strings.

This source-code check supports the use of parameterized database operations but is not a comprehensive security audit.

### Validation Summary

| Validation area | Result |
| --- | --- |
| Browser validation | 7/7 recorded in validation report |
| Flask HTTP rejection | 5/5 confirmed |
| PostgreSQL constraints | 11/11 confirmed |
| SQL injection source-code check | Passed |

The exact browser name-length result is based on the reported manual observation.

Additional evidence remains desirable for the immediate before-and-after Flask record counts, complete database default values and the corrected layout for long student names.

---

## 10. Persistence

The restart test verifies NFR-01, which requires stored queue information to survive Flask and PostgreSQL restarts.

The complete procedure is documented in [Database Persistence and Reproducibility](persistence.md).

### Test Data

Five tickets were prepared across the two existing food events.

| Database ID | Event | Ticket number | Status |
| ---: | --- | --- | --- |
| 13 | Ice Cream | #006 | Served |
| 14 | Ice Cream | #007 | Called |
| 15 | Ice Cream | #008 | Waiting |
| 16 | Pizza Slices | #004 | Left |
| 17 | Pizza Slices | #005 | Waiting |

### Before Restart

#### Ice Cream Staff Dashboard

![Ice Cream dashboard before restart](screenshots/persistence-before-dashboard-icecream.png)

#### Pizza Staff Dashboard

![Pizza dashboard before restart](screenshots/persistence-before-dashboard-pizza.png)

#### PostgreSQL Records

The following query was executed before restarting:

```sql
SELECT id, status, service_id, created_at
FROM tickets
ORDER BY id;
```

![Database records before restart](screenshots/persistence-before-sql.png)

### Restart Procedure

Flask was stopped, and the database container was removed using:

```bash
docker compose down
docker compose ps
```

![Stopped database container](screenshots/persistence-containers-stopped.png)

The database was restarted using:

```bash
docker compose up -d
docker compose ps
```

The database container reported a healthy status.

![Restarted database container](screenshots/persistence-containers-restarted.png)

Flask was then restarted:

```bash
flask --app app run --debug
```

The PostgreSQL volume was retained throughout this test.

### After Restart

#### Ice Cream Staff Dashboard

![Ice Cream dashboard after restart](screenshots/persistence-after-dashboard-icecream.png)

#### Pizza Staff Dashboard

![Pizza dashboard after restart](screenshots/persistence-after-dashboard-pizza.png)

#### PostgreSQL Records

The same SQL query was executed again.

![Database records after restart](screenshots/persistence-after-sql.png)

### Persistence Comparison

| Property | Before restart | After restart | Result |
| --- | --- | --- | --- |
| Total tickets | 5 | 5 | PASS |
| Ticket IDs | 13–17 | 13–17 | PASS |
| Waiting tickets | 2 | 2 | PASS |
| Called tickets | 1 | 1 | PASS |
| Served tickets | 1 | 1 | PASS |
| Left tickets | 1 | 1 | PASS |
| Service associations | Services 1 and 2 | Services 1 and 2 | PASS |
| Creation timestamps | Original values | Identical values | PASS |
| Ice Cream availability | 47/50 | 47/50 | PASS |
| Pizza availability | 99/100 | 99/100 | PASS |

All five database records survived the restart with unchanged IDs, statuses, service associations and creation timestamps.

The claiming period of the called ticket expired during the test, but its stored status remained called until a staff member performed another action.

**NFR-01: PASS.**

### Rebuild From Scratch

After preserving the restart evidence, the database volume was intentionally deleted and recreated.

```bash
docker compose down -v
docker compose up -d
flask --app app db upgrade
flask --app app seed
```

The new database initially contained no application tables.

![Empty database after reset](screenshots/rebuild-empty-database.png)

Both migration revisions were applied successfully.

![Rebuilt database migrations](screenshots/rebuild-migrations.png)

The seed command was executed twice, creating two initial events on its first execution and no additional events on its second execution.

![Repeated seed verification](screenshots/rebuild-seed.png)

The reconstructed database contained the three application tables and the Alembic version table.

![Reconstructed database](screenshots/rebuild-database-verification.png)

Both food events appeared on the Join page with their full available capacities.

![Join page after rebuilding](screenshots/rebuild-join-page.png)

A new student successfully joined the Ice Cream queue and received ticket #001.

![New ticket after rebuilding](screenshots/rebuild-new-ticket.png)

The staff dashboard displayed the new waiting ticket, and available portions decreased from 50 to 49.

![Staff dashboard after rebuilding](screenshots/rebuild-staff-dashboard.png)

**Database reproducibility: PASS.**

The application successfully rebuilt its database using the existing migrations, Docker Compose configuration and seed command.

For normal development, `docker compose down` is used without `-v` to preserve stored records.

---

## 11. Reflection

### Hardest Part of Week 4

The most challenging part of Week 4 was transitioning the existing Flask application from Python dictionaries and in-memory lists to SQLAlchemy models and PostgreSQL transactions.

The original application relied on dictionary-based operations, while database-backed tickets are model objects with attributes and relationships. This required revising the routes, helper functions and Jinja2 templates.

One example was an AttributeError caused by calling `.copy()` on a SQLAlchemy Ticket object. Resolving this issue required adjusting the application to work with database model instances instead of treating them as dictionaries.

Maintaining consistent ticket numbering, food allocation and queue status transitions while introducing persistence also required careful consideration of database constraints and transaction behavior.

### Hardest Requirement to Make Testable

[Confirm that this is the requirement you personally found hardest to write.]

NFR-03 was particularly difficult to express and verify because it requires simultaneous registrations to never allocate more food portions than the event's configured capacity.

A simple test involving one student joining a queue does not demonstrate that the requirement holds when multiple users submit registrations at the same time.

The requirement therefore needs a measurable invariant: the number of waiting, called and served tickets must never exceed the configured total portions.

Service row locking and database transactions were introduced to coordinate allocation. A dedicated concurrent registration test would provide stronger verification of this requirement.

### Week 5 Reporting Idea

One report that would benefit Anna, the staff persona, is a daily food distribution summary grouped by event.

The report would include:

- Total students registered.
- Number of students served.
- Number of students who voluntarily left.
- Number of no-show tickets.
- Total food portions distributed.
- Remaining portions.
- Percentage of registrations resulting in successful food collection.

This information would help event organizers evaluate food demand, estimate how many portions to prepare for future events and identify how often students fail to collect their reserved food.

Because mistaken tickets may be permanently deleted, such deleted records would not be included in the resulting historical totals.

---

## 12. Declaration

### AI Assistance

OpenAI ChatGPT was used as a development and documentation assistant throughout Week 4.

Its assistance included:

- Reviewing and refining functional and non-functional requirements.
- Revising Flask routes, Jinja2 templates, JavaScript and CSS.
- Explaining errors and suggesting debugging approaches.

The application was executed and tested locally, and the screenshots included in this report were collected during those testing sessions.

### References

- CCC181 Week 4 activity instructions — Database Persistence.
- [BiteLine GitHub Repository](https://github.com/Jericho-Villadolid/queue-app).
- [Week 3 Report](../week3/report.md).
- [Requirements](../requirements.md).
- [Database Schema](schema.md).
- [Schema Self-Review](schema-review.md).
- [Validation Report](validation.md).
- [Persistence Report](persistence.md).

The implementation remains a classroom development application. Staff authentication, authorization, ticket ownership verification, CSRF protection and production secret management require additional work before public deployment.