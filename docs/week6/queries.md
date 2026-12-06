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