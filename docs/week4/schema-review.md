# BiteLine — Week 4 schema self-review

## Review questions

1. **Coverage:** The users, services and tickets tables support all Week 4 requirements that need persistent data. Juan's tasks are supported by event details, ticket ownership, ticket numbers and statuses. Anna's tasks are supported by ticket statuses, joining timestamps, event capacity and claiming deadlines. Staff authentication remains deferred under FR-19.

2. **One fact in one place:** User names and emails are stored in users, while event details are stored in services. Tickets reference these records using foreign keys instead of duplicating their information.

3. **Facts, not results:** Queue position, remaining portions, dashboard counts and grace period countdowns are calculated rather than stored. The next ticket number is an allocation sequence, not a calculated queue count. The claiming deadline represents the original deadline promised to a student.

4. **Bad data:** The existing constraints reject invalid statuses, negative capacities, duplicate ticket numbers and invalid foreign keys. However, duplicate active reservations and malformed email addresses require additional validation. Selecting an unintended but valid event cannot be detected by a database constraint alone.

5. **Deletes:** Both foreign keys intentionally use RESTRICT to preserve ticket ownership and event history. However, deleting an already served ticket would incorrectly release a consumed portion.

6. **Types:** All moments in time use timestamptz. Food quantities, ticket numbers and grace period durations use integers. Event activation uses a boolean. Names, descriptions, locations and email addresses use appropriate character types.

## Entry 1 — Duplicate active reservations

**Works well:** The composite unique constraint on service_id and ticket_number ensures that displayed ticket numbers remain unique within each food event while allowing different events to use independent numbering.

**Problem:** Question 4 (Bad data) revealed that a student could accidentally submit the registration form twice and receive two active tickets for the same event. The existing composite unique constraint does not prevent this because each ticket receives a different number.

**Change:** Add a partial unique index on user_id and service_id for tickets whose status is waiting or called. This prevents duplicate active reservations while allowing students to rejoin after leaving or being marked no-show. Update schema.md and annotate the tickets table in the ERD with this constraint.

## Entry 2 — Email validation

**Works well:** The users table stores normalized email addresses with a unique constraint, allowing an existing user to be reused when joining another queue.

**Problem:** Question 4 (Bad data) revealed that the current normalization and nonblank constraints do not reject malformed email addresses such as juan123.

**Change:** Add a basic email format CHECK constraint to users.email and perform email validation in Flask before inserting a user. Document the constraint in schema.md. Keep the existing ERD column type because varchar(120) remains appropriate. Email ownership verification is outside the current scope.

## Entry 3 — Preserving served ticket history

**Works well:** Both foreign keys use RESTRICT, preventing deletion of users or food events that still have associated tickets.

**Problem:** Question 5 (Deletes) revealed that permanently deleting a served ticket would reduce the calculated served count and incorrectly increase available portions, even though the food has already been consumed.

**Change:** Restrict normal staff hard deletion to non-served tickets and require confirmation before deletion. Retain served tickets as distribution history. Enforce this rule in the application transaction and document it in schema.md. The ERD relationships remain unchanged because no additional table or foreign key is required.

## Entry 4 — Claiming deadline consistency

**Works well:** The schema separates the event's configurable grace period from the actual deadline promised to an individual student.

**Problem:** Questions 2 and 3 raised the possibility that storing claim_deadline_at might be unnecessary because it could be calculated using called_at and grace_period_minutes. However, calculating it using the current event configuration would change existing deadlines whenever staff edits the grace period.

**Change:** Retain claim_deadline_at as a historical commitment rather than a live calculated countdown. Set it when the ticket is called and preserve it when the event configuration changes. Calculate the remaining time dynamically.

## Final design decisions

- Retain the three-table design: users, services and tickets.
- Use a default claiming grace period of five minutes, configurable from one to sixty minutes.
- Prevent duplicate active reservations for the same user and event.
- Validate email formatting at both the application and database levels.
- Preserve served ticket records.
- Keep event-specific ticket numbers increasing without reuse.
- Preserve existing claiming deadlines when an event's grace period is edited.
- Continue using manual no-show handling after the claiming deadline expires.
- Defer staff authentication to a later week.
