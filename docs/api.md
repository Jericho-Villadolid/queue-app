# BiteLine REST API v1
Base URL: `http://127.0.0.1:5000/api/v1`. JSON request bodies use `Content-Type: application/json`. Authentication is not implemented yet; use locally only. Errors contain `title`, `status` and optional field-keyed `errors`. Ticket IDs are internal primary keys; `ticket_number` is event-specific. Queue positions are null outside waiting status.
| Method | Path | Purpose | Success / errors |
| --- | --- | --- | --- |
| GET | `/api/v1/services` | List food events | 200 / 400 |
| GET | `/api/v1/services/{id}` | Read a food event | 200 / 404 |
| POST | `/api/v1/services` | Create a food event | 201 / 400, 422, 409 |
| PATCH | `/api/v1/services/{id}` | Edit a food event | 200 / 400, 404, 422, 409 |
| DELETE | `/api/v1/services/{id}` | Delete an empty event | 204 / 404, 409 |
| GET | `/api/v1/tickets` | List tickets | 200 / 400 |
| GET | `/api/v1/tickets/{id}` | Read a ticket | 200 / 404 |
| POST | `/api/v1/tickets` | Join a queue | 201 / 400, 422, 409 |
| PATCH | `/api/v1/tickets/{id}` | Change ticket status | 200 / 400, 404, 422, 409 |
| DELETE | `/api/v1/tickets/{id}` | Delete a non-served ticket | 204 / 404, 409 |
| POST | `/api/v1/services/{id}/call-next` | Call the oldest waiting ticket | 200 / 404, 409 |
## GET /api/v1/services
List food events. Query: `active_only` (true by default), `limit` (1–100, default 20), `offset` (default 0). No body.
**Success request**
```http
GET http://127.0.0.1:5000/api/v1/services?limit=2
```
**HTTP 200**
```json
{
  "items": [
    {
      "available_portions": 2,
      "closes_at": "2026-12-07T19:39:02.605000+00:00",
      "food_description": "Donuts",
      "grace_period_minutes": 5,
      "id": 6,
      "is_active": true,
      "location": "Test location",
      "name": "API Test 1796585942605-xv7v0p",
      "opens_at": "2026-12-06T18:39:02.605000+00:00",
      "organizer": "Test organizer",
      "total_portions": 2
    },
    {
      "available_portions": 47,
      "closes_at": "2026-12-07T16:00:00+00:00",
      "food_description": "Ice cream",
      "grace_period_minutes": 5,
      "id": 1,
      "is_active": true,
      "location": "To be announced",
      "name": "Free Ice Cream: by CCS SC",
      "opens_at": "2026-12-06T16:00:00+00:00",
      "organizer": "CCS SC",
      "total_portions": 50
    }
  ],
  "limit": 2,
  "offset": 0,
  "total": 3
}
```
**Error request**
```http
GET http://127.0.0.1:5000/api/v1/services?active_only=nope
```
**HTTP 400**
```json
{
  "status": 400,
  "title": "active_only must be true or false."
}
```
## GET /api/v1/services/{id}
Read a food event. Path: integer service ID. No body.
**Success request**
```http
GET http://127.0.0.1:5000/api/v1/services/6
```
**HTTP 200**
```json
{
  "available_portions": 2,
  "closes_at": "2026-12-07T19:39:02.605000+00:00",
  "food_description": "Donuts",
  "grace_period_minutes": 5,
  "id": 6,
  "is_active": true,
  "location": "Test location",
  "name": "API Test 1796585942605-xv7v0p",
  "opens_at": "2026-12-06T18:39:02.605000+00:00",
  "organizer": "Test organizer",
  "total_portions": 2
}
```
**Error request**
```http
GET http://127.0.0.1:5000/api/v1/services/2147483648
```
**HTTP 404**
```json
{"status": 404, "title": "Not Found"}
```
## POST /api/v1/services
Create a food event. JSON: `name`, `organizer` (1–120 chars), `location`, `food_description` (1–200 chars), `total_portions` (positive integer), `opens_at`, `closes_at` (ISO 8601 with timezone; closing after opening), optional `grace_period_minutes` (1–60, default 5), `is_active` (boolean, default true).
**Success request**
```http
POST http://127.0.0.1:5000/api/v1/services
Content-Type: application/json
{
  "name": "API Test 1796585942605-xv7v0p",
  "organizer": "Test organizer",
  "location": "Test location",
  "food_description": "Donuts",
  "total_portions": 2,
  "opens_at": "2026-12-06T18:39:02.605Z",
  "closes_at": "2026-12-07T19:39:02.605Z",
  "grace_period_minutes": 5,
  "is_active": true
}
```
**HTTP 201** · `Location: /api/v1/services/6`
```json
{
  "available_portions": 2,
  "closes_at": "2026-12-07T19:39:02.605000+00:00",
  "food_description": "Donuts",
  "grace_period_minutes": 5,
  "id": 6,
  "is_active": true,
  "location": "Test location",
  "name": "API Test 1796585942605-xv7v0p",
  "opens_at": "2026-12-06T18:39:02.605000+00:00",
  "organizer": "Test organizer",
  "total_portions": 2
}
```
**Error request**
```http
POST http://127.0.0.1:5000/api/v1/services
Content-Type: application/json
{
  "name": "",
  "total_portions": 0
}
```
**HTTP 422**
```json
{
  "errors": {
    "closes_at": "Enter an ISO 8601 date and time with timezone.",
    "food_description": "Enter 1 to 200 characters.",
    "location": "Enter 1 to 200 characters.",
    "name": "Enter 1 to 120 characters.",
    "opens_at": "Enter an ISO 8601 date and time with timezone.",
    "organizer": "Enter 1 to 120 characters.",
    "total_portions": "Enter an integer from 1 to 2147483647."
  },
  "status": 422,
  "title": "Invalid food event."
}
```
## PATCH /api/v1/services/{id}
Edit a food event. Path: integer service ID. JSON: any subset of the creation fields. Capacity cannot fall below allocated portions.
**Success request**
```http
PATCH http://127.0.0.1:5000/api/v1/services/6
Content-Type: application/json
{
  "total_portions": 30,
  "grace_period_minutes": 10,
  "is_active": false
}
```
**HTTP 200**
```json
{
  "available_portions": 29,
  "closes_at": "2026-12-07T19:39:02.605000+00:00",
  "food_description": "Donuts",
  "grace_period_minutes": 10,
  "id": 6,
  "is_active": false,
  "location": "Test location",
  "name": "API Test 1796585942605-xv7v0p",
  "opens_at": "2026-12-06T18:39:02.605000+00:00",
  "organizer": "Test organizer",
  "total_portions": 30
}
```
**Error request**
```http
PATCH http://127.0.0.1:5000/api/v1/services/6
Content-Type: application/json
{
  "total_portions": -5,
  "grace_period_minutes": 0
}
```
**HTTP 422**
```json
{
  "errors": {
    "grace_period_minutes": "Enter an integer from 1 to 60.",
    "total_portions": "Enter an integer from 1 to 2147483647."
  },
  "status": 422,
  "title": "Invalid food event."
}
```
## DELETE /api/v1/services/{id}
Delete an empty event. Path: integer service ID. No body. Events with tickets cannot be deleted.
**Success request**
```http
DELETE http://127.0.0.1:5000/api/v1/services/7
```
**HTTP 204**
Empty response body.
**Error request**
```http
DELETE http://127.0.0.1:5000/api/v1/services/6
```
**HTTP 409**
```json
{
  "status": 409,
  "title": "This event has tickets and cannot be deleted. Turn it off instead."
}
```
## GET /api/v1/tickets
List tickets. Query: `status` (waiting by default; waiting, called, served, no-show, left), optional `service_id`, `limit` (1–100, default 20), `offset` (default 0). No body.
**Success request**
```http
GET http://127.0.0.1:5000/api/v1/tickets?service_id=6&status=waiting&limit=1&offset=1
```
**HTTP 200**
```json
{
  "items": [
    {
      "called_at": null,
      "claim_deadline_at": null,
      "created_at": "2026-12-06T19:39:03.504096+00:00",
      "id": 11,
      "in_line": 2,
      "position": 2,
      "service": "API Test 1796585942605-xv7v0p",
      "service_id": 6,
      "status": "waiting",
      "ticket_number": 2
    }
  ],
  "limit": 1,
  "offset": 1,
  "total": 2
}
```
**Error request**
```http
GET http://127.0.0.1:5000/api/v1/tickets?status=nope
```
**HTTP 400**
```json
{
  "status": 400,
  "title": "Unknown status 'nope'."
}
```
## GET /api/v1/tickets/{id}
Read a ticket. Path: internal integer ticket ID, not the displayed ticket number. No body.
**Success request**
```http
GET http://127.0.0.1:5000/api/v1/tickets/10
```
**HTTP 200**
```json
{
  "called_at": null,
  "claim_deadline_at": null,
  "created_at": "2026-12-06T19:39:03.236578+00:00",
  "id": 10,
  "in_line": 2,
  "position": 1,
  "service": "API Test 1796585942605-xv7v0p",
  "service_id": 6,
  "status": "waiting",
  "ticket_number": 1
}
```
**Error request**
```http
GET http://127.0.0.1:5000/api/v1/tickets/2147483648
```
**HTTP 404**
```json
{"status": 404, "title": "Not Found"}
```
## POST /api/v1/tickets
Join a queue. JSON: `name` (1–120 chars), `email` (valid email, max 120 chars), `service_id` (positive integer of active event). Event must be open, with capacity and no duplicate active reservation.
**Success request**
```http
POST http://127.0.0.1:5000/api/v1/tickets
Content-Type: application/json
{"name":"Runner One","email":"runner-one-1796585942605-xv7v0p@example.com","service_id":6}
```
**HTTP 201** · `Location: /api/v1/tickets/10`
```json
{
  "called_at": null,
  "claim_deadline_at": null,
  "created_at": "2026-12-06T19:39:03.236578+00:00",
  "id": 10,
  "in_line": 1,
  "position": 1,
  "service": "API Test 1796585942605-xv7v0p",
  "service_id": 6,
  "status": "waiting",
  "ticket_number": 1
}
```
**Error request**
```http
POST http://127.0.0.1:5000/api/v1/tickets
Content-Type: application/json
{
  "name": "",
  "email": "bad",
  "service_id": true
}
```
**HTTP 422**
```json
{
  "errors": {
    "email": "Enter a valid email address.",
    "name": "Enter your name (up to 120 characters).",
    "service_id": "Choose a valid service ID."
  },
  "status": 422,
  "title": "Invalid ticket."
}
```
## PATCH /api/v1/tickets/{id}
Change ticket status. Path: internal integer ticket ID. JSON: `status`. Allowed: waiting → called or left; called → served, no-show or left. Calling respects FIFO; no-show requires expired deadline.
**Success request**
```http
PATCH http://127.0.0.1:5000/api/v1/tickets/10
Content-Type: application/json
{
  "status": "served"
}
```
**HTTP 200**
```json
{
  "called_at": "2026-12-06T19:39:04.047062+00:00",
  "claim_deadline_at": "2026-12-06T19:44:04.047062+00:00",
  "created_at": "2026-12-06T19:39:03.236578+00:00",
  "id": 10,
  "in_line": null,
  "position": null,
  "service": "API Test 1796585942605-xv7v0p",
  "service_id": 6,
  "status": "served",
  "ticket_number": 1
}
```
**Error request**
```http
PATCH http://127.0.0.1:5000/api/v1/tickets/10
Content-Type: application/json
{
  "status": "served"
}
```
**HTTP 409**
```json
{
  "status": 409,
  "title": "Cannot go from waiting to served."
}
```
## DELETE /api/v1/tickets/{id}
Delete a non-served ticket. Path: internal integer ticket ID. No body. Served tickets are retained.
**Success request**
```http
DELETE http://127.0.0.1:5000/api/v1/tickets/11
```
**HTTP 204**
Empty response body.
**Error request**
```http
DELETE http://127.0.0.1:5000/api/v1/tickets/10
```
**HTTP 409**
```json
{
  "status": 409,
  "title": "Served tickets cannot be deleted because their portions were consumed."
}
```
## POST /api/v1/services/{id}/call-next
Call the oldest waiting ticket. Path: integer service ID. No body. Uses shared transactional row locking.
**Success request**
```http
POST http://127.0.0.1:5000/api/v1/services/6/call-next
```
**HTTP 200**
```json
{
  "called_at": "2026-12-06T19:39:04.047062+00:00",
  "claim_deadline_at": "2026-12-06T19:44:04.047062+00:00",
  "created_at": "2026-12-06T19:39:03.236578+00:00",
  "id": 10,
  "in_line": null,
  "position": null,
  "service": "API Test 1796585942605-xv7v0p",
  "service_id": 6,
  "status": "called",
  "ticket_number": 1
}
```
**Error request**
```http
POST http://127.0.0.1:5000/api/v1/services/6/call-next
```
**HTTP 409**
```json
{
  "status": 409,
  "title": "No one is waiting for this service."
}
```
