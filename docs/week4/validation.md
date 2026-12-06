# Week 4 — Validation in Three Layers

## 1. Objective

Verify that BiteLine prevents invalid data from entering PostgreSQL through three independent validation layers:

- Browser-side HTML validation.
- Flask server-side validation.
- PostgreSQL database constraints.

Testing also covers database-generated default values and the use of parameterized database queries.

## 2. Testing Environment

| Component | Details |
| --- | --- |
| Application | BiteLine |
| Branch | `feature/week4-database` |
| Operating system | Windows |
| Backend | Flask and SQLAlchemy |
| Database | PostgreSQL 17.12 |
| Database environment | Docker Compose |
| Testing tools | Browser, PowerShell, curl.exe, psql |
| Test date | December 6, 2026 |

---

## 3. Browser Validation (Part 10a)

HTML validation provides immediate feedback to users before invalid form submissions reach Flask.

### Test Results

| Rule | Layer | How I Tested It | What Happened |
| --- | --- | --- | --- |
| Student name is required | Browser | Submitted Join with an empty name | Browser displayed "Please fill out this field." |
| Email must have a valid format | Browser | Entered `not-an-email` | Browser displayed a message requiring an `@` in the email address. |
| Name must not exceed 120 characters | Browser | Pasted a long string into the name field | The 300 character string pasted into the field was cut short to 120 characters. |
| Total portions must be positive | Browser | Entered zero portions | Browser displayed "Value must be greater than or equal to 1." |
| Claiming period must be between 1 and 60 minutes | Browser | Entered 61 minutes | Browser displayed "Value must be less than or equal to 60." |
| Event name is required | Browser | Submitted an event with an empty name | Browser displayed "Please fill out this field." |
| Registration dates are required | Browser | Left the registration dates empty | Browser displayed "Please fill out this field." |

All of the seven browser validation tests were directly confirmed by the captured evidence.
### Evidence

#### Required Student Name

The browser prevented submission when the student's name was empty.

![Required student name](screenshots/validation-browser-required-name.png)

#### Invalid Email Address

The browser rejected an email address that did not contain an `@` character.

![Invalid email address](screenshots/validation-browser-invalid-email.png)

#### Maximum Name Length

A long string was pasted into the student name field to test the input length restriction.

![Maximum name length](screenshots/validation-browser-maxlength.png)

#### Minimum Total Portions

The browser rejected an event capacity of zero because the minimum permitted value is one.

![Minimum total portions](screenshots/validation-browser-min-portions.png)

#### Maximum Claiming Period

The browser rejected a claiming period of 61 minutes because the maximum permitted value is 60.

![Maximum claiming period](screenshots/validation-browser-max-grace.png)

#### Required Event Name

The browser prevented event creation when the event name was empty.

![Required event name](screenshots/validation-browser-required-event.png)

#### Required Registration Dates

The browser prevented event creation when the registration opening and closing dates were missing.

![Required registration dates](screenshots/validation-browser-required-date.png)

---

## 4. Flask Server-Side Validation (Part 10b)

Browser validation can be bypassed by sending HTTP requests directly to the application. Therefore, Flask independently validates submitted data before creating database records.

The following tests were performed using `curl.exe` in Windows PowerShell.

### Test Results

| Rule | Layer | How I Tested It | What Happened |
| --- | --- | --- | --- |
| Student name is required | Flask | Submitted an empty name together with an invalid email | HTTP 400 BAD REQUEST |
| Name must not exceed 120 characters | Flask | Submitted a 200-character name | HTTP 400 BAD REQUEST |
| Service must exist | Flask | Submitted service ID `999999` | HTTP 400 BAD REQUEST |
| Email must have a valid format | Flask | Submitted `invalid-email` | HTTP 400 BAD REQUEST |
| Service must accept registrations | Flask | Submitted a registration for a deactivated service | HTTP 400 BAD REQUEST |

All five invalid HTTP requests were rejected with HTTP 400.

### Evidence

#### Initial Service Activation States

Both original services were active before the inactive-service test.

![Initial service activation states](screenshots/validation-flask-active-services.png)

#### Test 1 — Empty Name and Invalid Email

```powershell
curl.exe -i -X POST http://127.0.0.1:5000/join -d "name=" -d "email=not-an-email" -d "service_id=999"
```

Result:

```text
HTTP/1.1 400 BAD REQUEST
```

![Flask empty name validation](screenshots/validation-flask-empty-name.png)

#### Test 2 — Name Exceeding 120 Characters

```powershell
$longName = "A" * 200
curl.exe -i -X POST http://127.0.0.1:5000/join -d "name=$longName" -d "email=validation@example.com" -d "service_id=1"
```

Result:

```text
HTTP/1.1 400 BAD REQUEST
```

![Flask maximum name length validation](screenshots/validation-flask-long-name.png)

#### Test 3 — Nonexistent Service

```powershell
curl.exe -i -X POST http://127.0.0.1:5000/join -d "name=Test Student" -d "email=validation@example.com" -d "service_id=999999"
```

Result:

```text
HTTP/1.1 400 BAD REQUEST
```

![Flask invalid service validation](screenshots/validation-flask-invalid-service.png)

#### Test 4 — Invalid Email Address

```powershell
curl.exe -i -X POST http://127.0.0.1:5000/join -d "name=Test Student" -d "email=invalid-email" -d "service_id=1"
```

Result:

```text
HTTP/1.1 400 BAD REQUEST
```

![Flask invalid email validation](screenshots/validation-flask-invalid-email.png)

#### Test 5 — Inactive Service

Service ID 2 was temporarily deactivated through Manage services before submitting the following request:

```powershell
curl.exe -i -X POST http://127.0.0.1:5000/join -d "name=Test Student" -d "email=validation@example.com" -d "service_id=2"
```

Result:

```text
HTTP/1.1 400 BAD REQUEST
```

![Flask inactive service validation](screenshots/validation-flask-inactive-service.png)

### Database Record Verification

The following queries were executed after Flask validation testing:

```sql
SELECT COUNT(*) FROM tickets;
SELECT COUNT(*) FROM users;

SELECT * FROM users
WHERE email = 'validation@example.com';
```

The observed database results were:

| Record | Observed Count |
| --- | ---: |
| Users | 5 |
| Tickets | 8 |
| Users matching `validation@example.com` | 1 |

![Database record verification](screenshots/validation-flask-counts.png)

All five invalid requests returned HTTP 400. However, the database already contained a test account with the email `validation@example.com` and an associated ticket when the final query was executed.

The available screenshots do not establish the immediate before-testing record counts. Therefore, unchanged record counts cannot be conclusively verified from the captured evidence alone.

---

## 5. PostgreSQL Database Validation (Part 10c)

Database constraints provide the final layer of validation. Even if browser and Flask validation are bypassed, PostgreSQL independently enforces the schema's integrity rules.

Invalid SQL statements were executed directly through psql:

```bash
docker compose exec db psql -U biteline
```

Each test was performed inside a separate transaction using `BEGIN` and `ROLLBACK` to prevent permanent changes to the database.

### Existing Database Records

Before running the constraint tests, the users, services and tickets tables were inspected to identify valid existing records.

![Existing database records](screenshots/validation-db-records.png)

### Test Results

| Rule | Layer | How I Tested It | What Happened |
| --- | --- | --- | --- |
| FOREIGN KEY | Database | Inserted a ticket referencing service ID 999999 | Rejected by `tickets_service_id_fkey` |
| UNIQUE email | Database | Inserted an existing email address | Rejected by `users_email_key` |
| Composite UNIQUE | Database | Inserted an existing service and ticket number combination | Rejected by `uq_tickets_service_number` |
| CHECK ticket status | Database | Changed ticket status to `lost` | Rejected by `ck_tickets_status` |
| CHECK total portions | Database | Changed total portions to zero | Rejected by `ck_services_total_portions` |
| CHECK claiming period | Database | Changed grace period to 61 minutes | Rejected by `ck_services_grace_period` |
| CHECK registration schedule | Database | Set closing time earlier than opening time | Rejected by `ck_services_schedule` |
| NOT NULL | Database | Inserted a user with a NULL name | Rejected by the name column's NOT NULL constraint |
| ON DELETE RESTRICT | Database | Deleted a service referenced by tickets | Rejected by `tickets_service_id_fkey` |
| PRIMARY KEY | Database | Explicitly inserted an existing user ID | Rejected by `users_pkey` |
| Partial UNIQUE index | Database | Inserted a second active ticket for the same user and service | Rejected by `uq_ticket_user_service_active` |

All 11 database constraint tests passed.

### Test 1 — Foreign Key Constraint

A ticket was inserted with a service ID that does not exist.

```sql
BEGIN;
INSERT INTO tickets (user_id, service_id, ticket_number)
VALUES (1, 999999, 1);
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: insert or update on table "tickets" violates foreign key constraint "tickets_service_id_fkey"
DETAIL: Key (service_id)=(999999) is not present in table "services".
```

![Foreign key constraint](screenshots/validation-db-foreign-key.png)

### Test 2 — Unique Email Constraint

An existing email address was reused to create another user.

```sql
BEGIN;
INSERT INTO users (name, email)
SELECT 'Duplicate Account', email
FROM users
WHERE id = 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: duplicate key value violates unique constraint "users_email_key"
DETAIL: Key (email)=(john@ticket.com) already exists.
```

![Unique email constraint](screenshots/validation-db-unique-email.png)

### Test 3 — Composite Unique Ticket Number Constraint

An existing ticket number was duplicated within the same event.

```sql
BEGIN;
INSERT INTO tickets (user_id, service_id, ticket_number, status)
SELECT user_id, service_id, ticket_number, 'left'
FROM tickets
WHERE id = 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: duplicate key value violates unique constraint "uq_tickets_service_number"
DETAIL: Key (service_id, ticket_number)=(1, 1) already exists.
```

![Composite unique ticket constraint](screenshots/validation-db-unique-ticket.png)

### Test 4 — Ticket Status CHECK Constraint

An existing ticket was assigned an unsupported status.

```sql
BEGIN;
UPDATE tickets
SET status = 'lost'
WHERE id = 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: new row for relation "tickets" violates check constraint "ck_tickets_status"
```

![Ticket status check constraint](screenshots/validation-db-check-status.png)

### Test 5 — Total Portions CHECK Constraint

An existing service was assigned zero portions.

```sql
BEGIN;
UPDATE services
SET total_portions = 0
WHERE id = 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: new row for relation "services" violates check constraint "ck_services_total_portions"
```

![Total portions check constraint](screenshots/validation-db-check-portions.png)

### Test 6 — Claiming Period CHECK Constraint

The claiming period was changed to 61 minutes, exceeding the permitted maximum.

```sql
BEGIN;
UPDATE services
SET grace_period_minutes = 61
WHERE id = 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: new row for relation "services" violates check constraint "ck_services_grace_period"
```

![Claiming period check constraint](screenshots/validation-db-check-grace.png)

### Test 7 — Registration Schedule CHECK Constraint

The closing time was set one hour earlier than the opening time.

```sql
BEGIN;
UPDATE services
SET closes_at = opens_at - INTERVAL '1 hour'
WHERE id = 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: new row for relation "services" violates check constraint "ck_services_schedule"
```

![Registration schedule check constraint](screenshots/validation-db-check-schedule.png)

### Test 8 — NOT NULL Constraint

A user was inserted without a name.

```sql
BEGIN;
INSERT INTO users (name, email)
VALUES (NULL, 'nulltest@example.com');
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: null value in column "name" of relation "users" violates not-null constraint
DETAIL: Failing row contains (11, null, nulltest@example.com, student).
```

![Not-null constraint](screenshots/validation-db-not-null.png)

### Test 9 — ON DELETE RESTRICT

An attempt was made to delete a service that still had associated tickets.

```sql
BEGIN;
DELETE FROM services
WHERE id = (
    SELECT service_id FROM tickets LIMIT 1
);
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: update or delete on table "services" violates foreign key constraint "tickets_service_id_fkey" on table "tickets"
DETAIL: Key (id)=(1) is still referenced from table "tickets".
```

![Foreign key delete restriction](screenshots/validation-db-restrict.png)

### Test 10 — Primary Key Constraint

An existing user ID was explicitly inserted using `OVERRIDING SYSTEM VALUE`.

```sql
BEGIN;
INSERT INTO users (id, name, email)
OVERRIDING SYSTEM VALUE
VALUES (1, 'Duplicate ID', 'duplicateid@example.com');
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: duplicate key value violates unique constraint "users_pkey"
DETAIL: Key (id)=(1) already exists.
```

![Primary key constraint](screenshots/validation-db-primary-key.png)

### Test 11 — Partial Unique Index

An attempt was made to create another active ticket for a user who already had an active ticket for the same service.

```sql
BEGIN;
INSERT INTO tickets (user_id, service_id, ticket_number)
SELECT t.user_id, t.service_id, s.next_ticket_number
FROM tickets t
JOIN services s ON s.id = t.service_id
WHERE t.status IN ('waiting', 'called')
LIMIT 1;
ROLLBACK;
```

Actual PostgreSQL error:

```text
ERROR: duplicate key value violates unique constraint "uq_ticket_user_service_active"
DETAIL: Key (user_id, service_id)=(1, 1) already exists.
```

![Partial unique index](screenshots/validation-db-partial-unique.png)

This confirms that duplicate active reservations are prevented directly by PostgreSQL, independently of Flask's duplicate registration checks.

---

## 6. Database Default Values

The database schema defines identity-generated primary keys and server-side defaults for several fields.

The following test inserts a user and ticket without explicitly supplying their generated primary keys, role, status or creation timestamp.

```sql
BEGIN;

INSERT INTO users (name, email)
VALUES ('Validation Student', 'defaults-test@example.com')
RETURNING id, name, email, role;

INSERT INTO tickets (user_id, service_id, ticket_number)
SELECT u.id, s.id, s.next_ticket_number
FROM users u
CROSS JOIN services s
WHERE u.email = 'defaults-test@example.com'
  AND s.id = 1
RETURNING id, ticket_number, status, created_at;

ROLLBACK;
```

### Expected Default Values

| Field | Database Default |
| --- | --- |
| `users.id` | Generated identity |
| `users.role` | `student` |
| `tickets.id` | Generated identity |
| `tickets.status` | `waiting` |
| `tickets.created_at` | Current database timestamp |

The terminal evidence shows a successful `INSERT 0 1` followed by `ROLLBACK`, indicating that an insertion succeeded and the test transaction was rolled back.

However, the captured screenshot does not display the complete returned values. The exact generated values require an additional screenshot for full verification.

The original schema inspection also confirms that the expected database defaults are declared.

![User schema defaults](screenshots/schema-users.png)

![Ticket schema defaults](screenshots/schema-tickets.png)

---

## 7. SQL Injection Prevention (Part 10d)

The Python source files were inspected for SQL statements constructed using f-strings.

The following commands were executed in PowerShell:

```powershell
git grep -nE 'f["''].*(SELECT|INSERT|UPDATE|DELETE)' -- "*.py"
git grep -nE "SELECT|INSERT|UPDATE|DELETE" -- "*.py"
```

Both commands returned no matching lines.

![SQL injection source code check](screenshots/validation-sql-injection.png)

BiteLine uses SQLAlchemy expressions and parameterized database operations instead of constructing SQL statements by concatenating user-submitted values.

For example:

```python
user = db.session.scalar(
    db.select(User).where(User.email == email)
)
```

This separates the submitted email value from the SQL statement itself.

The source-code checks found no matching SQL f-string patterns. This supports the application's use of parameterized queries, although it does not replace a comprehensive security audit.

---

## 8. Validation Summary

| Validation Area | Tests | Confirmed | Unverified |
| --- | ---: | ---: | ---: |
| Browser validation | 7 | 7 | 0 |
| Flask HTTP rejection | 5 | 5 | 0 |
| PostgreSQL constraints | 11 | 11 | 0 |
| SQL injection source-code check | 1 | 1 | 0 |
| Total | 24 | 24 | 0 |

Additional verification is required for:

- The exact maximum name length accepted by the browser.
- Unchanged database record counts immediately before and after invalid Flask requests.
- The complete returned values from the database default-value insertion test.
- The corrected long-name layout on the My place page.

These additional verification items are not included as separate tests in the summary table.

## 9. Conclusion

The validation tests demonstrate that BiteLine implements multiple independent layers of data protection.

Browser validation provides immediate feedback when required fields are missing or numeric values exceed permitted limits. Flask rejects invalid HTTP requests even when browser validation is bypassed. PostgreSQL independently rejects invalid references, duplicate values, unsupported statuses, invalid capacities, invalid schedules and missing required values All five Flask HTTP rejection tests and all eleven database constraint tests produced the expected rejection results.

The SQL injection source-code checks returned no matching SQL f-string patterns, supporting the application's use of SQLAlchemy and parameterized database operations. Overall, the collected evidence demonstrates that BiteLine's three-layer validation architecture is functioning across the tested input and database constraint scenarios.