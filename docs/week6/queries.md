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

## Part 4 — Aggregates, CTEs and Subqueries

**Requirements:** FR-23, FR-24, FR-25, FR-26

### 4a. Daily Summary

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

### 4b. Today by Service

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

![Average wait verification](screenshots/reports-average-wait-sql.png)

Manual average waiting time:

(1.0713679 + 0.8544657) / 2 = 0.9629168 minutes ≈ 1.0 minute.

### 4c. Waiting Longer Than Average

Scalar subquery added to the WAITING_LIST query:

```sql
t.status = 'waiting' AND t.created_at < now() - (
    SELECT AVG(called_at - created_at)
    FROM tickets WHERE called_at IS NOT NULL
) AS waiting_long
```

The historical average waiting time was 57.77501 seconds.
Mary waited approximately 3 minutes and 31 seconds, while James
waited approximately 3 minutes and 55 seconds. Both exceeded the
average and were correctly flagged.

![Scalar subquery results](screenshots/reports-waiting-long-sql.png)

![Waiting long badge](screenshots/reports-waiting-long-dashboard.png)

### 4d. Food Distribution Report

Anna's custom report tracks ticket outcomes, allocated and available
portions, and successful food collection.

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

### 4e. Expected vs Actual

Five tickets were registered on December 7, 2026 (PHT).

| Student | Event | Status |
| --- | --- | --- |
| John | Ice Cream | Served |
| Joanne | Ice Cream | Served |
| Joey | Ice Cream | Left |
| James | Pizza Slices | Waiting |
| Mary | Pizza Slices | Waiting |


| Query | Expected (by hand) | Actual | Match? |
| --- | --- | --- | --- |
| Daily summary | Joined 5, served 2, no-show 0, left 1, served 40.0% | Joined 5, served 2, no-show 0, left 1, served 40.0% | Yes |
| Today by service | Ice Cream 3, Pizza 2, Donuts 0 | Ice Cream 3, Pizza 2, Donuts 0 | Yes |
| Average waiting time | 1.0 min | 1.0 min | Yes |
| Waiting long | James and Mary flagged | James and Mary flagged | Yes |
| Ice Cream distribution | Allocated 2, available 48, collection 66.7%, distribution 4.0% | Allocated 2, available 48, collection 66.7%, distribution 4.0% | Yes |
| Pizza distribution | Allocated 2, available 98, collection 0.0%, distribution 0.0% | Allocated 2, available 98, collection 0.0%, distribution 0.0% | Yes |
| Donuts distribution | Allocated 0, available 30, collection 0.0%, distribution 0.0% | Allocated 0, available 30, collection 0.0%, distribution 0.0% | Yes |

All seven verification checks passed.