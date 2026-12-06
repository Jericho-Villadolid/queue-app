# Week 6 — Indexes and Performance

**Requirement:** NFR-10

## 6a. Test Dataset

A synthetic dataset was generated in the development database using
50 benchmark users and 200,000 tickets spanning approximately 90 days.

| Status | Count |
| --- | ---: |
| Waiting | 150 |
| Served | 139,895 |
| No-show | 19,985 |
| Left | 39,970 |
| **Total** | **200,000** |

Each of the three services contained 50 waiting tickets.

![Benchmark dataset](screenshots/performance-test-data.png)

## 6b. Before Indexing

The following query was used for both measurements:

```sql
EXPLAIN ANALYZE
SELECT id FROM tickets
WHERE service_id = 2 AND status = 'waiting'
ORDER BY created_at, id;
```

Execution plan:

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

## 6c. Index Migration

Three indexes were added through Alembic migration `f87d3be6ab30`.

| Index | Columns | Purpose |
| --- | --- | --- |
| ix_tickets_user_id | user_id | User-related ticket lookups |
| ix_tickets_waiting | service_id, created_at, id | Ordered waiting queue |
| ix_tickets_created_at | created_at | Timestamp range queries |

The waiting index is partial, containing only tickets with
`status = 'waiting'`.

![Migration](screenshots/performance-index-migration.png)

![Index verification](screenshots/performance-index-verification.png)

## 6d. After Indexing

Execution plan:

```text
Index Only Scan using ix_tickets_waiting on tickets  (cost=0.14..9.11 rows=55 width=12) (actual time=0.024..0.041 rows=50 loops=1)
  Index Cond: (service_id = 2)
  Heap Fetches: 35
Planning Time: 0.171 ms
Execution Time: 0.064 ms
(5 rows)
```

![After indexing](screenshots/performance-after-index.png)

### Comparison

| Measurement | Before | After |
| --- | --- | --- |
| Scan type | Bitmap Heap/Index Scan | Index Only Scan |
| Index used | uq_ticket_user_service_active | ix_tickets_waiting |
| Separate sort | Yes | No |
| Planning time | 0.177 ms | 0.171 ms |
| Execution time | 0.067 ms | 0.064 ms |
| Rows returned | 50 | 50 |

**Execution time reduction:** 4.48%

Before indexing, PostgreSQL used the existing partial unique index
and required a separate sorting operation. After indexing, PostgreSQL
used ix_tickets_waiting through an Index Only Scan, eliminating the
separate sort while returning the same 50 records. Execution time
decreased from 0.067 ms to 0.064 ms, although the small improvement
may be affected by normal timing variation.

## 6e. Database Rebuild

The development database was rebuilt using:

```powershell
docker compose down -v
docker compose up -d
flask --app app db upgrade
flask --app app seed
```

| Verification | Expected | Actual | Result |
| --- | --- | --- | --- |
| Migration head | f87d3be6ab30 | f87d3be6ab30 | PASS |
| Seeded services | 2 | 2 | PASS |
| Ice Cream capacity | 50 | 50 | PASS |
| Pizza Slices capacity | 100 | 100 | PASS |
| Remaining tickets | 0 | 0 | PASS |
| New indexes | 3 | 3 | PASS |

![Database rebuild](screenshots/performance-database-rebuild.png)

The synthetic dataset was removed, and all three new indexes were
successfully recreated through the migrations.