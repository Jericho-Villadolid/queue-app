# BiteLine — Week 6 Report

## 1. Title Details

| Detail | Information |
| --- | --- |
| Application | BiteLine |
| Tagline | Virtual queues for free campus food |
| Setting | University campus food distribution events |
| Student name | Jericho Zhadraq S. Villadolid |
| Student ID | 2024-0059 |
| Section | CS3A |
| Date | December 7, 2026 |
| Repository | [BiteLine on GitHub](https://github.com/Jericho-Villadolid/queue-app) |
| Branch | `feature/week6-api` |
| Pull request | https://github.com/Jericho-Villadolid/queue-app/pull/7|
| Database | PostgreSQL 17.12 |
| Database environment | Docker Compose |
| Backend | Flask, SQLAlchemy and Flask-Migrate |

## 2. Plan

Week 6 extends BiteLine's PostgreSQL-backed queue management system
with advanced SQL queries, staff reports, transaction-safe queue
operations, database indexes and a versioned REST API.

The implementation supports Juan Fillibuster, a student who needs
to reserve food without physically waiting in line, and Anna de
Serva, a staff member responsible for fair and organized food
distribution.

- [Week 6 Plan](plan.md)
- [Application Requirements](../requirements.md)
- [REST API Documentation](../api.md)

## 3. Queries

### 3.1 Three-Table JOIN

**Requirements:** FR-07, FR-18

Retrieves ticket information with student and event names.

```sql
SELECT t.id, t.ticket_number, u.name AS person,
       s.name AS service, t.status, t.created_at,
       t.called_at, t.claim_deadline_at
FROM tickets t
JOIN users u ON u.id = t.user_id
JOIN services s ON s.id = t.service_id
WHERE t.status IN ('waiting', 'called')
  AND t.service_id = 1
ORDER BY t.created_at, t.id;
```

![Staff dashboard](screenshots/join-after-dashboard.png)

The SQL row counts matched the dashboard: three Ice Cream tickets
and one Pizza ticket. The original SELECT-count benchmark recorded
four statements both before and after optimization, so a measured
reduction was not established by that test.

### 3.2 Window Function

**Requirements:** FR-03, FR-11

Calculates each student's position among waiting tickets within
the same event.

```sql
WITH line AS (
    SELECT id,
           ROW_NUMBER() OVER (
               PARTITION BY service_id ORDER BY created_at, id
           ) AS position,
           COUNT(*) OVER (PARTITION BY service_id) AS in_line
    FROM tickets
    WHERE status = 'waiting'
)
SELECT position, in_line FROM line WHERE id = :ticket_id;
```

![Queue position](screenshots/window-before.png)

![Updated queue position](screenshots/window-after-left.png)

The tested student's position changed from 3 of 3 to 2 of 2 and
finally 1 of 1. A separate event maintained its independent queue.

### 3.3 Daily Summary

**Requirement:** FR-23

Reports registrations and ticket outcomes grouped by Philippine
Standard Time dates.

```sql
WITH daily AS (
    SELECT (created_at AT TIME ZONE 'Asia/Manila')::date AS day,
           COUNT(*) AS joined,
           COUNT(*) FILTER (WHERE status = 'served') AS served,
           COUNT(*) FILTER (WHERE status = 'no-show') AS no_show,
           COUNT(*) FILTER (WHERE status = 'left') AS left_queue
    FROM tickets
    GROUP BY 1
)
SELECT day, joined, served, no_show, left_queue,
       ROUND(100.0 * served / joined, 1) AS served_pct
FROM daily
ORDER BY day DESC
LIMIT 7;
```

![Daily summary](screenshots/reports-daily-summary.png)

### 3.4 Today by Service

**Requirement:** FR-24

Uses a LEFT JOIN to include events with no registrations and
calculates the average time taken to call students.

```sql
SELECT s.id, s.name, COUNT(t.id) AS tickets,
       AVG(t.called_at - t.created_at) AS avg_wait
FROM services s
LEFT JOIN tickets t ON t.service_id = s.id
    AND (t.created_at AT TIME ZONE 'Asia/Manila')::date
        = (now() AT TIME ZONE 'Asia/Manila')::date
GROUP BY s.id, s.name
ORDER BY tickets DESC, s.name, s.id;
```

![Today by service](screenshots/reports-today-by-service.png)

### 3.5 Scalar Subquery

**Requirement:** FR-25

Identifies waiting students whose elapsed waiting time exceeds
the historical average time taken to call students.

```sql
t.status = 'waiting' AND t.created_at < now() - (
    SELECT AVG(called_at - created_at)
    FROM tickets WHERE called_at IS NOT NULL
) AS waiting_long
```

This expression is included in the staff waiting-list query.

![Waiting long indicator](screenshots/reports-waiting-long-dashboard.png)

### 3.6 Food Distribution Report

**Requirement:** FR-26

Anna's setting-specific report tracks food allocation, distribution,
availability and successful collection.

```sql
WITH distribution AS (
    SELECT s.id, s.name, s.total_portions,
           COUNT(t.id) AS joined,
           COUNT(t.id) FILTER (WHERE t.status = 'waiting') AS waiting,
           COUNT(t.id) FILTER (WHERE t.status = 'called') AS called,
           COUNT(t.id) FILTER (WHERE t.status = 'served') AS served,
           COUNT(t.id) FILTER (WHERE t.status = 'no-show') AS no_show,
           COUNT(t.id) FILTER (WHERE t.status = 'left') AS left_queue
    FROM services s
    LEFT JOIN tickets t ON t.service_id = s.id
    GROUP BY s.id, s.name, s.total_portions
)
SELECT *,
       waiting + called + served AS allocated,
       GREATEST(0, total_portions - waiting - called - served) AS available,
       COALESCE(ROUND(100.0 * served / NULLIF(joined, 0), 1), 0.0) AS collection_pct,
       ROUND(100.0 * served / total_portions, 1) AS distribution_pct
FROM distribution
ORDER BY name, id;
```

![Food distribution report](screenshots/reports-food-distribution.png)

Additional evidence: [Database Queries](queries.md).

## 4. Correctness

Five tickets were used to verify the reports.

| Student | Event | Status |
| --- | --- | --- |
| John | Ice Cream | Served |
| Joanne | Ice Cream | Served |
| Joey | Ice Cream | Left |
| James | Pizza Slices | Waiting |
| Mary | Pizza Slices | Waiting |

| Query | Expected | Actual | Match? |
| --- | --- | --- | --- |
| Daily summary | Joined 5, served 2, no-show 0, left 1, served 40.0% | Joined 5, served 2, no-show 0, left 1, served 40.0% | Yes |
| Today by service | Ice Cream 3, Pizza 2, Donuts 0 | Ice Cream 3, Pizza 2, Donuts 0 | Yes |
| Average waiting time | 1.0 min | 1.0 min | Yes |
| Waiting long | James and Mary flagged | James and Mary flagged | Yes |
| Ice Cream distribution | Allocated 2, available 48, collection 66.7%, distribution 4.0% | Allocated 2, available 48, collection 66.7%, distribution 4.0% | Yes |
| Pizza distribution | Allocated 2, available 98, collection 0.0%, distribution 0.0% | Allocated 2, available 98, collection 0.0%, distribution 0.0% | Yes |
| Donuts distribution | Allocated 0, available 30, collection 0.0%, distribution 0.0% | Allocated 0, available 30, collection 0.0%, distribution 0.0% | Yes |

All seven report verification checks passed.

## 5. Concurrency

**Requirements:** FR-06, FR-10, NFR-02, NFR-03, NFR-09

Two PostgreSQL terminals were used to demonstrate row-level locking.

```sql
BEGIN;

SELECT id, ticket_number
FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE;
```

Terminal A locked ticket ID 10. Terminal B blocked until Terminal A
committed, then returned the same ticket.

![FOR UPDATE blocking](screenshots/concurrency-for-update-blocked.png)

The test was repeated using FOR UPDATE SKIP LOCKED.

```sql
BEGIN;

SELECT id, ticket_number
FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE SKIP LOCKED;
```

Terminal A returned ID 10, while Terminal B returned ID 11 without
waiting for the first locked row.

![SKIP LOCKED results](screenshots/concurrency-skip-locked.png)

Two Flask Call next requests also successfully called different
tickets while preserving their five-minute claiming deadlines.

![Call next dashboard](screenshots/concurrency-call-next-dashboard.png)

### Setting-Specific Race Condition

Two students could attempt to reserve the last available portion
simultaneously. BiteLine locks the service row before checking
availability and creating a ticket, ensuring that the second
transaction checks the updated capacity.

A unique constraint prevents duplicate event ticket numbers,
and a partial unique index prevents duplicate active reservations
for the same student and event.

The service-level lock also coordinates ticket mutations and
capacity changes.

Additional evidence: [Concurrency Tests](concurrency.md).

## 6. Performance

**Requirement:** NFR-10

The benchmark used 50 test users and 200,000 synthetic tickets
spanning approximately 90 days.

```sql
EXPLAIN ANALYZE
SELECT id FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id;
```

### Before Indexing

```text
Sort  (cost=202.87..203.01 rows=55 width=12) (actual time=0.042..0.045 rows=50 loops=1)
  Sort Key: created_at, id
  Sort Method: quicksort  Memory: 26kB
  ->  Bitmap Heap Scan on tickets  (cost=9.41..201.28 rows=55 width=12) (actual time=0.018..0.028 rows=50 loops=1)
        Recheck Cond: ((service_id = 2) AND ((status)::text = ANY ('{waiting,called}'::text[])))
        Filter: ((status)::text = 'waiting'::text)
        Heap Blocks: exact=2
        ->  Bitmap Index Scan on uq_ticket_user_service_active  (cost=0.00..9.40 rows=55 width=0) (actual time=0.009..0.010 rows=53 loops=1)
              Index Cond: (service_id = 2)
Planning Time: 0.177 ms
Execution Time: 0.067 ms
(11 rows)
```

![Before indexing](screenshots/performance-before-index.png)

### After Indexing

```text
Index Only Scan using ix_tickets_waiting on tickets  (cost=0.14..9.11 rows=55 width=12) (actual time=0.024..0.041 rows=50 loops=1)
  Index Cond: (service_id = 2)
  Heap Fetches: 35
Planning Time: 0.171 ms
Execution Time: 0.064 ms
(5 rows)
```

![After indexing](screenshots/performance-after-index.png)

| Measurement | Before | After |
| --- | --- | --- |
| Scan type | Bitmap Heap/Index Scan | Index Only Scan |
| Execution time | 0.067 ms | 0.064 ms |
| Rows returned | 50 | 50 |
| Separate sort | Yes | No |

The partial composite index eliminated the separate sorting
operation and reduced measured execution time by approximately
4.48%. The improvement is small and may be influenced by normal
timing variation.

Three indexes were added through Alembic, and the development
database was successfully rebuilt from its migrations.

Additional evidence: [Performance Benchmark](performance.md).

## 7. API

**Requirements:** FR-27, FR-28, FR-29

BiteLine exposes a versioned JSON API under /api/v1. The web
application and API share validation and queue operation rules.

| Method | Endpoint | Purpose | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | /api/v1/services | List events | 200 | 400 |
| GET | /api/v1/services/{id} | Read event | 200 | 404 |
| POST | /api/v1/services | Create event | 201 | 400, 422, 409 |
| PATCH | /api/v1/services/{id} | Edit event | 200 | 400, 404, 422, 409 |
| DELETE | /api/v1/services/{id} | Delete empty event | 204 | 404, 409 |
| GET | /api/v1/tickets | List tickets | 200 | 400 |
| GET | /api/v1/tickets/{id} | Read ticket | 200 | 404 |
| POST | /api/v1/tickets | Join queue | 201 | 400, 422, 409 |
| PATCH | /api/v1/tickets/{id} | Update ticket status | 200 | 400, 404, 422, 409 |
| DELETE | /api/v1/tickets/{id} | Delete eligible ticket | 204 | 404, 409 |
| POST | /api/v1/services/{id}/call-next | Call next ticket | 200 | 404, 409 |

### Successful Response

Creating a valid ticket returns HTTP 201 Created and a Location
header pointing to the new resource.

![Successful API request](screenshots/api-write-ticket-created.png)

### Error Response

Invalid registration fields return HTTP 422 with field-specific
validation messages.

![API validation error](screenshots/api-write-validation-422.png)

Full request and response examples are available in the
[REST API Documentation](../api.md).

## 8. Tests

**Requirement:** NFR-11

The automated Postman collection covers all 11 API endpoints,
including successful operations, invalid input, missing resources,
capacity conflicts, duplicate reservations and invalid transitions.

| Measurement | Result |
| --- | --- |
| Requests executed | 31 |
| Expected HTTP status matches | 31 |
| HTTP status mismatches | 0 |
| HTTP status verification | 100% |

![Postman Collection Runner](screenshots/api-collection-runner.png)

- [Postman Collection](biteline.postman_collection.json)
- [Test Output](test-output.txt)

## 9. Reflection

The most challenging part was preserving BiteLine's existing
business rules while implementing the REST API. Ticket creation
and status changes required more than basic CRUD because each
operation also affected portion availability, queue order and
claiming deadlines.

Before integrating Flutter, I would introduce authentication
and authorization to prevent external clients from modifying
other students' tickets or accessing staff-only operations.

## 10. Declaration

ChatGPT was used to assist with SQL queries, Flask and SQLAlchemy
implementation, debugging, Postman tests and documentation.
