# BiteLine — Week 6 Query and API Plan

## Objective

Extend BiteLine's persistent queue management system with advanced PostgreSQL queries, staff reports, transaction-safe queue operations and a REST API that supports external clients, including the upcoming Flutter application.

## 1a. Questions the Application Asks

| Question | Who asks | Requirement | Kind of query |
| --- | --- | --- | --- |
| Who is waiting or called, with their name, ticket number and food event? | Anna de Serva — Staff | FR-07, FR-18 | JOIN of users, services and tickets |
| What is my current position out of all waiting students in my event? | Juan Fillibuster — Student | FR-03 | Window functions using ROW_NUMBER and COUNT |
| How many students joined, were served, became no-shows or left each day? | Anna — Staff | FR-23 | GROUP BY, aggregate FILTER and CTE |
| Which food events received registrations today, including events with no registrations? | Anna — Staff | FR-24 | LEFT JOIN with GROUP BY |
| How long did students wait before being called for each event today? | Anna — Staff | FR-24 | LEFT JOIN and AVG of timestamp intervals |
| Which waiting students have waited longer than the historical average? | Anna — Staff | FR-25 | Scalar subquery |
| How many portions were allocated, distributed and left available for each food event, and what percentage of registrations resulted in successful collection? | Anna — Staff | FR-26 | CTE, GROUP BY and conditional aggregation |
| Who is the next waiting student for the selected event? | Anna — Staff | FR-06, NFR-09 | Ordered SELECT with FOR UPDATE SKIP LOCKED |
| How many portions remain available for registration? | Juan — Student; Anna — Staff | FR-01, FR-10 | Conditional aggregation |
| Does the student already have an active reservation for this event? | Juan — Student | FR-10 | Filtered lookup and partial unique index |
| Which food events are active and available for registration? | Juan — Student | FR-01, FR-13 | Filtered SELECT with calculated availability |
| What is the current ticket status and claiming deadline? | Juan — Student | FR-03, FR-21 | SELECT with ticket and service information |

### Query Design Rules

- Use named parameters for raw SQL executed through SQLAlchemy text().
- Never construct SQL statements by interpolating user input into strings.
- Use created_at and id together for deterministic queue ordering.
- Calculate queue positions separately for each event.
- Store timestamps using timezone-aware PostgreSQL types.
- Group daily reports using Asia/Manila dates.
- Preserve services with zero tickets using LEFT JOIN.
- Protect ticket allocation and status changes through database transactions.
- Calculate available portions from waiting, called and served tickets.

### Queue Position Semantics

The new queue position represents the student's position among waiting tickets for the same food event.

For example, a student with position 3 and in_line 5 is third among five waiting students.

Called, served, left and no-show tickets are excluded from the waiting-line window function.

The existing ticket number remains unchanged. Queue position is calculated dynamically and changes when earlier waiting tickets leave the waiting state.

Non-waiting tickets return null for position and in_line.

### Staff Persona's Custom Report

Anna needs a food distribution report that helps campus organizations evaluate demand, successful food collection and unused portions.

The report will display the following information for each event:

- Total configured portions.
- Total recorded registrations.
- Waiting tickets.
- Called tickets.
- Served tickets.
- No-show tickets.
- Tickets marked as left.
- Allocated portions.
- Available portions.
- Successful collection percentage.
- Food distribution percentage.

The calculations will use:

```text
Allocated portions = Waiting + Called + Served

Available portions = Total portions - Allocated portions

Collection percentage = Served / Recorded registrations × 100

Distribution percentage = Served / Total portions × 100
```

Events with no registrations will remain visible.

Collection percentage will be displayed as zero when an event has no recorded registrations.

The report will use a CTE and conditional aggregation, grouped by event ID.

Permanently deleted mistaken tickets will not be included in historical registration totals.

This report serves FR-26 and extends the Week 5 reporting idea identified in the Week 4 reflection.

## 1b. REST API Endpoints

All REST API endpoints will use the /api/v1 prefix and exchange JSON data.

### Endpoint Table

| Method and path | Purpose | Success | Errors | Requirement |
| --- | --- | --- | --- | --- |
| `GET /api/v1/services` | List active food events and their availability | 200 | 400 | FR-01, FR-13, FR-27 |
| `GET /api/v1/tickets?status=waiting` | List tickets with status filtering, event filtering and pagination | 200 | 400 | FR-07, FR-18, FR-27 |
| `POST /api/v1/tickets` | Register a student for a food event | 201 | 400, 409, 422 | FR-02, FR-10, FR-28 |
| `GET /api/v1/tickets/{id}` | Retrieve a ticket, queue position and claiming information | 200 | 404 | FR-03, FR-17, FR-21, FR-27 |
| `PATCH /api/v1/tickets/{id}` | Change a ticket's status according to allowed transitions | 200 | 400, 404, 409, 422 | FR-04, FR-05, FR-06, FR-16, FR-28 |
| `DELETE /api/v1/tickets/{id}` | Permanently delete a mistaken non-served ticket | 204 | 404, 409 | FR-14, FR-28 |
| `POST /api/v1/services/{id}/call-next` | Call the earliest available waiting ticket for an event | 200 | 404, 409 | FR-06, FR-21, FR-28, NFR-09 |
| `GET /api/v1/services/{id}` | Retrieve one food event and its current configuration | 200 | 404 | FR-01, FR-22, FR-29 |
| `GET /api/v1/services?active_only=false` | List all food events, including inactive events | 200 | 400 | FR-13, FR-29 |
| `POST /api/v1/services` | Create a campus food distribution event | 201 | 400, 422 | FR-08, FR-22, FR-29 |
| `PATCH /api/v1/services/{id}` | Edit event details, capacity, schedule, activation or claiming period | 200 | 400, 404, 409, 422 | FR-09, FR-13, FR-22, FR-29 |
| `DELETE /api/v1/services/{id}` | Delete an event only when it has no associated tickets | 204 | 404, 409 | FR-15, FR-29 |

All endpoints will use consistent JSON errors for routing errors, invalid HTTP methods and unexpected server failures.

The two service list variations represent the same endpoint with different query parameters.

### Setting-Specific Resource

BiteLine's setting-specific resource is the campus food distribution event, represented by the existing services table.

Unlike a generic queue service, a BiteLine event includes:

- Event name.
- Organizing campus organization.
- Collection location.
- Food description.
- Total food portions.
- Available portions.
- Registration opening time.
- Registration closing time.
- Activation state.
- Claiming grace period.

The API will support listing, reading, creating, editing and deleting these events while preserving the existing capacity, scheduling and deletion rules.

No additional database entity is required for this resource.

### Resource Identifiers

The REST API will use internal PostgreSQL primary keys in resource URLs.

For example:

```text
GET /api/v1/tickets/57
```

The value 57 represents tickets.id rather than the event-specific displayed ticket number.

The response will include both id and ticket_number so that mobile clients can identify the database resource while displaying the familiar event ticket number.

The existing web application will retain its service-specific ticket URLs.

### Planned Ticket Representation

```json
{
  "id": 57,
  "ticket_number": 3,
  "service_id": 1,
  "service": "Free Ice Cream: by CCS SC",
  "status": "waiting",
  "position": 2,
  "in_line": 4,
  "created_at": "2026-12-06T12:00:00+00:00",
  "called_at": null,
  "claim_deadline_at": null
}
```

These values are illustrative examples of the planned API contract, not captured API responses.

### Planned Service Representation

```json
{
  "id": 1,
  "name": "Free Ice Cream: by CCS SC",
  "organizer": "CCS SC",
  "location": "To be announced",
  "food_description": "Free ice cream",
  "total_portions": 50,
  "available_portions": 46,
  "opens_at": "2026-12-05T16:00:00+00:00",
  "closes_at": "2026-12-06T16:00:00+00:00",
  "is_active": true,
  "grace_period_minutes": 5
}
```

The API will use explicit serializers rather than returning complete database model objects.

Personal email addresses and unnecessary internal fields will not be exposed in ticket responses.

### Pagination and Filtering

Ticket lists will support the following query parameters:

| Parameter | Default | Description |
| --- | --- | --- |
| `status` | waiting | Filter by a supported ticket status |
| `service_id` | None | Restrict results to one event |
| `limit` | 20 | Maximum records per page, between 1 and 100 |
| `offset` | 0 | Number of records to skip |

Example:

```text
GET /api/v1/tickets?status=waiting&service_id=1&limit=20&offset=0
```

List results will be ordered by created_at and id.

Ticket list responses will use the following structure:

```json
{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

Invalid filter values and malformed pagination parameters will return HTTP 400.

The service list will support active_only, limit and offset parameters. It will use the same pagination defaults and response structure, ordered by event name and ID.

### Ticket Status Transitions

| Current status | Allowed next statuses | Conditions |
| --- | --- | --- |
| waiting | called, left | Calling must respect queue order |
| called | served, no-show, left | No-show requires the claiming deadline to expire |
| served | None | Terminal status; permanent deletion prohibited |
| no-show | None | Terminal status |
| left | None | Terminal status |

The API will preserve BiteLine's existing lifecycle rules rather than introducing unsupported transitions.

Calling a ticket sets both called_at and claim_deadline_at.

The original claiming deadline remains unchanged when an event's grace period is edited.

Students may voluntarily leave an active reservation.

Invalid status values return HTTP 422. Valid statuses that violate the permitted transition rules return HTTP 409.

### Call Next and Concurrency

Both the web application and REST API will use shared transaction-safe Call next logic.

The next waiting ticket will be selected using created_at and id with FOR UPDATE SKIP LOCKED.

The operation will preserve the existing service-level locking strategy where required to coordinate registration, capacity changes and ticket mutations.

Calling a ticket will not allocate another food portion because its portion was reserved when it joined the queue.

Concurrent registrations must not:

- Allocate duplicate event-specific ticket numbers.
- Create duplicate active reservations.
- Allocate more portions than the configured event capacity.

Database transactions, row-level locking and unique constraints will protect these operations.

### JSON Error Format

Every API error will use a consistent structure:

```json
{
  "title": "Invalid ticket.",
  "status": 422,
  "errors": {
    "email": "Enter a valid email address."
  }
}
```

The errors object is included when individual input fields require validation messages.

| HTTP status | Meaning |
| --- | --- |
| 400 | Malformed request or invalid query parameters |
| 404 | Requested resource or API path does not exist |
| 405 | HTTP method is not supported |
| 409 | Request conflicts with current resource state or business rules |
| 422 | Valid JSON containing invalid field values |
| 500 | Unexpected server failure |

Unexpected server errors will be logged internally, and database transactions will be rolled back when necessary.

API responses will not expose SQL statements or stack traces.

### Successful HTTP Responses

| HTTP status | Purpose |
| --- | --- |
| 200 | Successful retrieval, update or Call next |
| 201 | Successful creation, with a Location header |
| 204 | Successful permanent deletion, with an empty response body |

### Shared Business Rules

The web interface and API must apply the same rules for:

- Name and email validation.
- Normalized user email addresses.
- Registration opening and closing times.
- Event activation.
- Available food portions.
- Duplicate active reservations.
- Event-specific ticket numbering.
- Allowed ticket status transitions.
- Claiming deadlines.
- Capacity reductions.
- Served-ticket retention.
- Event deletion restrictions.

Shared functions will be introduced or reused to prevent conflicting behavior between HTML routes and REST endpoints.

### Security Scope

FR-19 remains scheduled for Week 11.

The Week 6 API is intended for local development and classroom demonstration. Staff authentication, authorization and ticket ownership verification are not implemented as part of this activity.

The API must not be deployed publicly without appropriate access controls.

## 2. Query Performance Plan

The performance test will use 200,000 synthetic tickets in the development database.

The generated data must satisfy BiteLine's existing constraints, including:

- Unique event-specific ticket numbers.
- No duplicate active reservations.
- Valid ticket status values.
- Consistent calling timestamps and claiming deadlines.
- Valid user and service references.

The waiting queue query will be measured before and after adding indexes using EXPLAIN ANALYZE.

Planned indexes:

| Index | Columns | Purpose |
| --- | --- | --- |
| ix_tickets_user_id | user_id | User-to-ticket lookups and foreign key operations |
| ix_tickets_waiting | service_id, created_at, id | Ordered waiting queue and Call next; partial index for waiting tickets |
| ix_tickets_created_at | created_at | Timestamp range queries and reporting |

Indexes will be introduced through a reviewed Alembic migration.

The actual execution plans and measured performance will be recorded in performance.md.

The development database will be rebuilt after benchmarking.

## 3. Verification Plan

| Part | Verification | Evidence |
| --- | --- | --- |
| 2 | Compare dashboard SELECT counts before and after the JOIN | queries.md and screenshots |
| 3 | Verify independent event positions and automatic updates | queries.md and screenshots |
| 4 | Compare manually calculated report values with actual results | queries.md and screenshots |
| 5 | Compare FOR UPDATE and FOR UPDATE SKIP LOCKED in two terminals | concurrency.md and screenshots |
| 6 | Compare execution plans and measured query times | performance.md and screenshots |
| 7 | Verify JSON read responses and consistent routing errors | API test screenshots |
| 8 | Verify creation, status transitions, deletion and event management | API test screenshots |
| 9 | Run success and failure requests for every endpoint | Postman collection and runner results |
| 10 | Verify the final application, documentation and GitHub workflow | report.md and demo-plan.md |

## 4. Requirements Coverage

The activity extends FR-01 through FR-18, FR-21 and FR-22 with advanced queries or REST API access where applicable.

New requirements introduced for Week 6 are FR-23 through FR-29 and NFR-09 through NFR-11.

Existing browser notifications under FR-20 will be preserved.

Staff authentication under FR-19 remains deferred.

See [Application Requirements](../requirements.md).

## 5. Deliverables

- queries.py
- api.py
- Updated app.py and models.py
- Reports page and updated queue interfaces
- Database index migration
- docs/week6/queries.md
- docs/week6/concurrency.md
- docs/week6/performance.md
- docs/api.md
- docs/week6/biteline.postman_collection.json
- docs/week6/test-output.txt
- docs/week6/demo-plan.md
- docs/week6/report.md
- Supporting screenshots
