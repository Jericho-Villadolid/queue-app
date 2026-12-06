# Week 6 — Transactions and Row Locking

**Requirements:** FR-06, FR-10, NFR-02, NFR-03, NFR-09

## 5a. FOR UPDATE

The following query was executed in two PostgreSQL terminals:

```sql
BEGIN;

SELECT id, ticket_number
FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE;
```

Terminal A locked ticket ID 10 (#001). Terminal B blocked until
Terminal A executed COMMIT, after which it returned the same ticket.

![Blocked transaction](screenshots/concurrency-for-update-blocked.png)

![Released transaction](screenshots/concurrency-for-update-released.png)

## 5b. FOR UPDATE SKIP LOCKED

The test was repeated using:

```sql
BEGIN;

SELECT id, ticket_number
FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE SKIP LOCKED;
```

Terminal A returned ticket ID 10 (#001), while Terminal B skipped
the locked row and returned ticket ID 11 (#002) without waiting.

![Skip locked results](screenshots/concurrency-skip-locked.png)

## 5c. Flask Call Next

The application uses `with_for_update(skip_locked=True)` to select
and call the oldest available waiting ticket within a transaction.

Two Call next requests were submitted for the Pizza event.
Both tickets were successfully called.

![Call next dashboard](screenshots/concurrency-call-next-dashboard.png)

The resulting database records were:

| ID | Ticket | Status | Called at (UTC) | Claim deadline (UTC) |
| --- | --- | --- | --- | --- |
| 10 | #001 | called | 17:36:00.273528 | 17:41:00.273528 |
| 11 | #002 | called | 17:36:02.546388 | 17:41:02.546388 |

![Called ticket records](screenshots/concurrency-call-next-sql.png)

| Test | Expected | Actual | Result |
| --- | --- | --- | --- |
| FOR UPDATE | Terminal B blocks | Blocked | PASS |
| After COMMIT | Terminal B resumes | Returned ID 10 | PASS |
| SKIP LOCKED | Different tickets | IDs 10 and 11 | PASS |
| Flask Call next | Two distinct tickets called | IDs 10 and 11 called | PASS |
| Claiming deadline | 5 minutes | 5 minutes | PASS |
| Waiting tickets | 0 | 0 | PASS |
| Called tickets | 2 | 2 | PASS |
| Available portions | 98/100 | 98/100 | PASS |

The service-level lock is retained to coordinate ticket operations
and capacity changes. Simultaneous row-locking behavior was
demonstrated separately through the two-terminal PostgreSQL test.

## 5d. BiteLine-Specific Race Condition

Two students may attempt to reserve the last available food portion
at the same time. Without synchronization, both could see one
available portion and create reservations exceeding event capacity.

BiteLine prevents this by locking the service row using FOR UPDATE
before checking availability and inserting a ticket. The second
request waits until the first commits and then checks the updated
availability.

A UNIQUE constraint on (service_id, ticket_number) prevents duplicate
ticket numbers. A partial unique index on (user_id, service_id)
prevents duplicate active reservations.

The row lock protects portion capacity, while the unique constraints
protect ticket numbering and reservation uniqueness.