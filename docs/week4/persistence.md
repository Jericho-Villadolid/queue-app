# Week 4 — Database Persistence and Reproducibility

## 1. Objective

Verify that BiteLine retains its data after restarting Flask and PostgreSQL, and that its database can be reconstructed using the existing migrations and seed command.

This test verifies NFR-01, which requires queue data to persist across application and database restarts.

## 2. Testing Environment

| Component | Details |
| --- | --- |
| Application | BiteLine |
| Branch | `feature/week4-database` |
| Operating system | Windows |
| Backend | Flask and SQLAlchemy |
| Database | PostgreSQL 17.12 |
| Database environment | Docker Compose |
| Database volume | `queue-app_pgdata` |
| Testing tools | Browser, PowerShell, psql |
| Test date | December 6, 2026 |

---

## 3. Restart Persistence Test (Part 11a)

### Test Procedure

1. Prepare five tickets across two food events.
2. Call a waiting student, mark a student as served and allow another student to leave the queue.
3. Capture the staff dashboards and database records.
4. Stop Flask and PostgreSQL without deleting the database volume.
5. Restart PostgreSQL and verify that the container is healthy.
6. Restart Flask.
7. Compare the dashboard and database records before and after restarting.

### Initial Test Data

Five tickets were prepared across the two existing food events.

| Database ID | Event Ticket | Service ID | Student | Status |
| ---: | ---: | ---: | --- | --- |
| 13 | 006 | 1 | John Ticket | Served |
| 14 | 007 | 1 | Joanne Ticket | Called |
| 15 | 008 | 1 | Joey Ticket | Waiting |
| 16 | 004 | 2 | Mark Ticket | Left |
| 17 | 005 | 2 | Mary Ticket | Waiting |

Service ID 1 represents Free Ice Cream: by CCS SC, while service ID 2 represents Free Pizza Slices: by CEBA SC.

Database IDs and event-specific ticket numbers are separate identifiers.

### 3.1 Before Restart

#### Ice Cream Staff Dashboard

The Ice Cream event contained one waiting ticket, one called ticket and one served ticket.

Of the original 50 portions, 47 remained available.

![Ice cream dashboard before restart](screenshots/persistence-before-dashboard-icecream.png)

#### Pizza Staff Dashboard

The Pizza event contained one waiting ticket and one ticket marked as left.

Of the original 100 portions, 99 remained available. The cancelled ticket did not consume a portion.

![Pizza dashboard before restart](screenshots/persistence-before-dashboard-pizza.png)

#### Database Records Before Restart

The following SQL query was executed in psql:

```sql
SELECT id, status, service_id, created_at
FROM tickets
ORDER BY id;
```

Observed output:

| id | status | service_id | created_at (UTC) |
| ---: | --- | ---: | --- |
| 13 | served | 1 | 2026-12-06 12:17:34.271082+00 |
| 14 | called | 1 | 2026-12-06 12:18:16.244732+00 |
| 15 | waiting | 1 | 2026-12-06 12:18:41.532061+00 |
| 16 | left | 2 | 2026-12-06 12:19:12.03714+00 |
| 17 | waiting | 2 | 2026-12-06 12:19:55.972708+00 |

Total records: 5.

![Database records before restart](screenshots/persistence-before-sql.png)

### 3.2 Stopping the Application

The Flask development server was stopped.

PostgreSQL was then stopped using:

```bash
docker compose down
docker compose ps
```

Docker removed the `biteline-db` container and the `queue-app_default` network.

The subsequent `docker compose ps` command showed no running containers.

The PostgreSQL named volume was retained because the `-v` option was not used.

![Stopped Docker containers](screenshots/persistence-containers-stopped.png)

### 3.3 Restarting the Application

PostgreSQL was restarted using:

```bash
docker compose up -d
docker compose ps
```

Docker recreated the network and started the database container.

The container reported a healthy status.

![Restarted database container](screenshots/persistence-containers-restarted.png)

The Flask application was restarted using:

```bash
flask --app app run --debug
```

No seed command or new ticket registration was performed before inspecting the restored records.

### 3.4 After Restart

#### Ice Cream Staff Dashboard

The Ice Cream event retained the same ticket numbers, student names and statuses.

Ticket #006 remained served, ticket #007 remained called and ticket #008 remained waiting.

The dashboard continued to display 47 of 50 portions available.

The claiming period for ticket #007 had expired during the elapsed testing time. However, the ticket remained called because expiration does not automatically mark a student as no-show.

![Ice cream dashboard after restart](screenshots/persistence-after-dashboard-icecream.png)

#### Pizza Staff Dashboard

The Pizza event retained ticket #005 with waiting status and ticket #004 with left status.

The dashboard continued to display 99 of 100 portions available.

The cancelled ticket remained visible in the ticket history, demonstrating that soft deletion preserves historical records.

![Pizza dashboard after restart](screenshots/persistence-after-dashboard-pizza.png)

#### Database Records After Restart

The same SQL query was executed again:

```sql
SELECT id, status, service_id, created_at
FROM tickets
ORDER BY id;
```

Observed output:

| id | status | service_id | created_at (UTC) |
| ---: | --- | ---: | --- |
| 13 | served | 1 | 2026-12-06 12:17:34.271082+00 |
| 14 | called | 1 | 2026-12-06 12:18:16.244732+00 |
| 15 | waiting | 1 | 2026-12-06 12:18:41.532061+00 |
| 16 | left | 2 | 2026-12-06 12:19:12.03714+00 |
| 17 | waiting | 2 | 2026-12-06 12:19:55.972708+00 |

Total records: 5.

![Database records after restart](screenshots/persistence-after-sql.png)

### 3.5 Before-and-After Comparison

| Property | Before Restart | After Restart | Result |
| --- | --- | --- | --- |
| Total tickets | 5 | 5 | PASS |
| Ticket IDs | 13–17 | 13–17 | PASS |
| Service associations | Services 1 and 2 | Services 1 and 2 | PASS |
| Waiting tickets | 2 | 2 | PASS |
| Called tickets | 1 | 1 | PASS |
| Served tickets | 1 | 1 | PASS |
| Left tickets | 1 | 1 | PASS |
| Creation timestamps | Original timestamps | Identical timestamps | PASS |
| Ice Cream available portions | 47/50 | 47/50 | PASS |
| Pizza available portions | 99/100 | 99/100 | PASS |

All five ticket records were preserved without any changes to their IDs, statuses, associated services or creation timestamps.

**NFR-01 result: PASS.**

The restart test demonstrates that BiteLine stores queue data persistently in PostgreSQL rather than relying on temporary Python in-memory data structures.

---

## 4. Rebuild From Scratch (Part 11b)

After completing the restart persistence test and saving its evidence, the database volume was intentionally deleted to verify reproducibility.

The objective was to reconstruct the database using only the existing application configuration, migration files and seed command.

### 4.1 Database Reset

The following commands were executed:

```bash
docker compose down -v
docker compose up -d
docker compose ps
```

Docker removed:

- The `biteline-db` container.
- The `queue-app_default` network.
- The `queue-app_pgdata` volume.

A new database volume, network and container were subsequently created.

The PostgreSQL container successfully reached a healthy status.

The empty database was inspected using:

```bash
docker compose exec db psql -U biteline
```

```sql
\dt
```

Actual output:

```text
Did not find any relations.
```

This confirms that the new database contained no existing application tables before the migrations were applied.

![Empty database after volume recreation](screenshots/rebuild-empty-database.png)

### 4.2 Reapplying Database Migrations

The existing migration files were applied using:

```bash
flask --app app db upgrade
flask --app app db current
```

Alembic successfully executed both migration revisions.

| Revision | Description | Result |
| --- | --- | --- |
| `735d876cbea2` | Initial tables | Applied successfully |
| `6a3dc7b5aa74` | Add `services.is_active` | Applied successfully |

Actual migration output:

```text
INFO [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO [alembic.runtime.migration] Will assume transactional DDL.
INFO [alembic.runtime.migration] Running upgrade -> 735d876cbea2, initial tables
INFO [alembic.runtime.migration] Running upgrade 735d876cbea2 -> 6a3dc7b5aa74, add services.is_active
```

The current migration revision was confirmed as:

```text
6a3dc7b5aa74 (head)
```

![Reapplying database migrations](screenshots/rebuild-migrations.png)

No new migrations were generated during the rebuild. The existing migration history successfully reconstructed the database schema.

### 4.3 Seeding Initial Services

The seed command was executed twice:

```bash
flask --app app seed
flask --app app seed
```

Actual output:

```text
Services are ready. Added 2 event(s).
Services are ready. Added 0 event(s).
```

| Execution | Expected Result | Actual Result | Status |
| --- | --- | --- | --- |
| First seed | Two events created | Two events created | PASS |
| Second seed | No additional events | Zero events created | PASS |

![Seed command results](screenshots/rebuild-seed.png)

The second execution did not create duplicate services, demonstrating that the seed command is idempotent when executed repeatedly against the same initialized database.

### 4.4 Rebuilt Database Verification

The recreated database was inspected using:

```sql
\dt

SELECT id, name, total_portions, is_active
FROM services
ORDER BY id;
```

The following tables were present:

| Table | Purpose |
| --- | --- |
| `alembic_version` | Records the current database migration revision |
| `users` | Stores student and staff identities |
| `services` | Stores campus food events and configuration |
| `tickets` | Stores queue registrations and ticket statuses |

The service query returned:

| id | name | total_portions | is_active |
| ---: | --- | ---: | --- |
| 1 | Free Ice Cream: by CCS SC | 50 | true |
| 2 | Free Pizza Slices: by CEBA SC | 100 | true |

![Rebuilt database verification](screenshots/rebuild-database-verification.png)

Both original services were recreated with their intended capacities and active status.

The captured SQL evidence confirms the four database tables and two seeded services. Separate user and ticket count queries were not included in this screenshot.

### 4.5 Application Verification After Rebuilding

The Flask application was started again using:

```bash
flask --app app run --debug
```

The application was tested through the student registration page and staff dashboard.

#### Rebuilt Join Page

Route: `GET /join`

Both seeded food events were displayed successfully.

The Ice Cream event had 50 of 50 portions available, while the Pizza event had 100 of 100 portions available.

![Rebuilt Join page](screenshots/rebuild-join-page.png)

The full available capacities indicate that no portions had been allocated to active or served tickets at this point.

#### New Student Registration

Route: `POST /join`

A test student named Newer Ticket was registered for the Ice Cream event.

The application successfully created event-specific ticket #001 and redirected to the My place page.

The following details were displayed:

- Ticket number: #001.
- Event: Free Ice Cream: by CCS SC.
- Status: Waiting.
- Queue position: You're next!
- Joining time: December 6, 2026, 8:37 PM (PHT).

The application also displayed a successful registration notification.

![New ticket after rebuilding](screenshots/rebuild-new-ticket.png)

This demonstrates that the rebuilt database supports new registrations and correctly initializes event-specific ticket numbering.

#### Staff Dashboard

Route: `GET /staff`

The newly registered ticket appeared on the staff dashboard with its correct student name, ticket number, joining timestamp and waiting status.

The dashboard displayed:

| Property | Observed Value |
| --- | --- |
| Available portions | 49/50 |
| Waiting tickets | 1 |
| Called tickets | 0 |
| Served tickets | 0 |
| Next waiting ticket | #001 |
| Student | Newer Ticket |

![Staff dashboard after rebuilding](screenshots/rebuild-staff-dashboard.png)

The available portions decreased from 50 to 49 after registration, confirming that the application correctly calculates portion allocation from the rebuilt database.

### 4.6 Rebuild Test Results

| Test | Actual Result | Status |
| --- | --- | --- |
| Original database volume removed | Docker reported volume removal | PASS |
| New database volume created | Docker reported volume creation | PASS |
| PostgreSQL container starts | Container became healthy | PASS |
| Database initially empty | No relations found | PASS |
| Initial migration applied | Revision `735d876cbea2` applied | PASS |
| Second migration applied | Revision `6a3dc7b5aa74` applied | PASS |
| Database reaches latest revision | `6a3dc7b5aa74 (head)` | PASS |
| Required tables recreated | Four tables present | PASS |
| First seed execution | Two services created | PASS |
| Second seed execution | Zero additional services | PASS |
| Join page displays services | Both events displayed | PASS |
| New ticket registration | Ticket #001 created | PASS |
| Staff dashboard displays ticket | New waiting ticket displayed | PASS |
| Portion allocation recalculated | Ice Cream availability changed to 49/50 | PASS |

**Database reproducibility result: PASS.**

The application successfully reconstructed its database from the existing migrations and seed command without manually recreating tables.

---

## 5. Requirements Verified

| Requirement | Description | Evidence | Result |
| --- | --- | --- | --- |
| NFR-01 | Queue data persists across restarts | Identical SQL records before and after restarting | PASS |
| FR-01 | Browse food events and available portions | Rebuilt Join page | PASS |
| FR-02 | Register for a food event | New ticket #001 created | PASS |
| FR-03 | View ticket status and queue position | My place page displays waiting status and queue position | PASS |
| FR-05 | Leave the queue and release a portion | Cancelled Pizza ticket retained with left status | PASS |
| FR-06 | Call the earliest waiting ticket | Called ticket retained in staff dashboard | Called state verified |
| FR-07 | View the queue in joining order | Staff dashboard displays active tickets | PASS |
| FR-10 | Allocate portions to registrations | Availability decreases after registration | Allocation verified |
| FR-16 | Distinguish left and no-show statuses | Left ticket displayed separately in ticket history | Left status verified |
| FR-17 | Display student joining time | My place page shows joining timestamp in PHT | PASS |
| FR-18 | Display staff joining time | Staff dashboard shows joining timestamp in PHT | PASS |

These results describe the specific behavior observed during the persistence and rebuild tests. They do not constitute exhaustive testing of every requirement's edge cases.

For additional validation results, refer to [Validation in Three Layers](validation.md).

## 6. Persistence and Rebuild Summary

| Test Area | Result |
| --- | --- |
| Database persistence | PASS |
| Ticket identity preservation | PASS |
| Ticket status preservation | PASS |
| Creation timestamp preservation | PASS |
| Historical ticket preservation | PASS |
| Database reconstruction | PASS |
| Migration reproducibility | PASS |
| Seed idempotency | PASS |
| Application functionality after rebuilding | PASS |

## 7. Conclusion

The restart and rebuild tests demonstrate that BiteLine successfully uses PostgreSQL for persistent queue storage. During the restart test, all five ticket records across two food events survived the shutdown and recreation of the database container. Their IDs, statuses, service associations and creation timestamps remained unchanged. The staff dashboards also retained their waiting, called, served and cancelled ticket information, along with the correct available portion counts.

During the rebuild test, the original PostgreSQL volume was deleted and replaced with a new empty volume. Both existing Alembic migrations were applied successfully, and the seed command recreated the two original food events without producing duplicates when executed again.
A new student successfully registered after the rebuild, received ticket #001 and appeared on the staff dashboard. The event's available portion count was recalculated correctly. These results confirm that BiteLine satisfies NFR-01 and that its database can be reproduced using the existing project configuration, migrations and seed data.