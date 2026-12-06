# BiteLine — Week 6 Demo Plan

## Seven-Minute Presentation

| Time | Part | What I will demonstrate |
| --- | --- | --- |
| 0:00–1:00 | Problem | Campus food distribution, Juan Fillibuster and Anna de Serva, long physical queues and BiteLine's MVP |
| 1:00–3:00 | User flow | Join an event, view My place, call the next student and mark the ticket as served |
| 3:00–4:00 | Data | ERD, PostgreSQL ticket records and staff Reports page |
| 4:00–6:00 | API | Run the Postman collection and demonstrate a rejected registration returning HTTP 422 or 409 |
| 6:00–7:00 | Code | Explain the window function and transaction-safe Call next query |

## Failure Plan

- Start Docker and Flask before the presentation.
- Apply migrations and verify that the seeded events exist.
- Ensure the registration schedules are currently open.
- Prepare test students and waiting tickets.
- Open the browser, PostgreSQL terminal, Postman and VS Code beforehand.
- Keep screenshots of the reports, queue positions, SQL queries and Postman results available if the live demonstration fails.

## Technical Questions

### Data: Why these tables and keys? What happens on delete?

Users represent students, services represent campus food events,
and tickets connect students to events.

Primary keys identify individual records. Foreign keys preserve
relationships between users, services and tickets.

An event-specific UNIQUE constraint prevents duplicate displayed
ticket numbers. A partial unique index prevents duplicate active
reservations.

Foreign keys use RESTRICT to prevent deleting referenced users or
services. Served tickets cannot be deleted through the application.

### Queries: Walk me through your JOIN. Where is the index used?

The staff dashboard joins tickets, users and services using their
primary and foreign keys. This retrieves student names, event names
and ticket information in one queue query.

ROW_NUMBER and COUNT calculate waiting positions independently
for each service, ordered by created_at and id.

The partial ix_tickets_waiting index contains only waiting tickets.
Its column order supports filtering by service and FIFO ordering.

EXPLAIN ANALYZE confirmed that PostgreSQL uses this index.

### Concurrency: What if two users act simultaneously?

Call next locks the selected waiting ticket using FOR UPDATE
SKIP LOCKED before changing its status.

The service-level lock also coordinates operations affecting the
same event.

When two students attempt to reserve the last portion, the service
row lock ensures that the second request checks availability after
the first transaction commits.

Unique constraints additionally prevent duplicate ticket numbers
and active reservations.

### API Design: Why these status codes? Why PATCH instead of PUT?

GET returns 200 for successful retrieval.

POST returns 201 and a Location header when a resource is created.

PATCH returns 200 after changing selected resource fields without
requiring a complete replacement.

DELETE returns 204 when deletion succeeds.

Malformed requests return 400, missing resources return 404,
unsupported methods return 405, business-rule conflicts return 409,
and invalid field values return 422.

### Validation: What stops bad data if someone skips the form?

Server-side validation checks names, emails, service IDs, capacity,
schedules and allowed status transitions.

The web application and API share business operations.

PostgreSQL CHECK, UNIQUE and foreign key constraints provide an
additional layer of protection.

### Process: Show your GitHub workflow.

Show the Week 6 issue, feature/week6-api branch, individual commits,
pull request into main and week6 release tag.

## Rehearsal

Target duration: 7 minutes.

Actual rehearsal duration: 9 minutes

## Final Demonstration — December 16, 2026

Extend the web and API presentation with 2–3 minutes demonstrating
the Flutter application and its integration with the BiteLine API.

Address any feedback received from the initial presentation.