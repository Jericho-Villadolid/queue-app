# Week 6 — Database Queries

## Part 2 — JOIN

**Requirements:** FR-07, FR-18

### SQL Query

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

![Three-table JOIN](screenshots/join-three-tables-sql.png)

### SELECT Statement Comparison

| Measurement | Before | After |
| --- | ---: | ---: |
| Expected SELECT statements | 4 | 2 |
| Measured SELECT statements | 4 | 4 |

Expected reduction: 50%.

![Before optimization](screenshots/join-before-selects.png)

![After optimization](screenshots/join-after-selects.png)

### Row Count Check

| Service | SQL count | Dashboard count | Result |
| --- | ---: | ---: | --- |
| Ice Cream | 3 | 3 | PASS |
| Pizza Slices | 1 | 1 | PASS |
| Total | 4 | 4 | PASS |

![SQL row count](screenshots/join-row-count-sql.png)

![Original dashboard](screenshots/join-before-dashboard.png)

![Optimized dashboard](screenshots/join-after-dashboard.png)

![Pizza queue](screenshots/join-after-filter-pizza.png)

## Part 3 — Window Function

**Requirements:** FR-03, FR-11

### SQL Query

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

![Window function results](screenshots/window-position-sql.png)

### Position Verification

| Test | Expected | Actual | Result |
| --- | --- | --- | --- |
| Before serving | 3 of 3 | 3 of 3 | PASS |
| First ticket served | 2 of 2 | 2 of 2 | PASS |
| Second ticket left | 1 of 1 | 1 of 1 | PASS |
| Separate service | 1 of 1 | 1 of 1 | PASS |
| JSON response | position: 1, in_line: 1 | position: 1, in_line: 1 | PASS |

![Before serving](screenshots/window-before.png)

![After serving](screenshots/window-after-served.png)

![After leaving](screenshots/window-after-left.png)

![Separate service](screenshots/window-separate-service.png)

![JSON response](screenshots/window-status-json.png)

The window function correctly calculates positions independently per
service and excludes served and cancelled tickets from the waiting line.