# BiteLine

**Virtual queues for free campus food.**

BiteLine is a Flask web application developed for CCC181 that helps students join virtual queues for campus events offering free food or snacks. Instead of standing in line only to discover that supplies have run out, students can check available portions, reserve a portion by joining a queue, and monitor their place while waiting elsewhere.

Staff members can manage individual events, call students in order, record served and no-show tickets, and monitor food availability through a responsive dashboard.

## Project documentation

- [BiteLine requirements](docs/requirements.md)
- [Week 4 — Validation in Three Layers](docs/week4/validation.md)

## Features

### Students

- Browse food events with their organizer, food description, location, schedule and available portions.
- Join an event using a name and email address, subject to its registration schedule and capacity.
- Receive an event-specific ticket number and view the number of people ahead.
- Monitor ticket status and queue progress without manually refreshing the page.
- Return to the most recently created ticket through **My place**.
- Leave an active queue through a confirmation dialog, releasing the allocated portion.
- Receive readable status messages for waiting, called, served and no-show tickets.

### Staff

- Manage one event at a time, with a service filter and the first event selected by default.
- View available portions, waiting, called and served ticket counts.
- Call the earliest waiting ticket through **Call next person**.
- Use the **Now serving** panel to mark called tickets as served or no-show.
- Create or edit events through **Settings**, beside Apply filter.
- Configure event name, location, organizer, food, total portions, start date/time and end date/time.
- Receive non-blocking bottom notifications after actions without automatically moving keyboard focus to the message.

## Screens and interface design

| Screen | Desktop | Mobile |
| --- | --- | --- |
| Join | Event list and selected event details/form side by side | Stacked event cards and registration form |
| My place | Centered ticket, queue progress and instructions | Vertically stacked ticket information and actions |
| Staff | Summary cards, live queue and Now serving panel | Summary cards, Call next directly above Now serving, followed by the queue |

The layouts follow BiteLine's cream, orange and forest-green palette. Inter is used for body text and Source Serif 4 for headings. Mobile bottom navigation provides access to Events, My place and Staff.

## Queue and portion management

Each event has its own ticket numbering sequence, beginning at `#001`. Tickets are identified by both their service ID and their number, so different events can have the same displayed ticket number. Closed ticket numbers are not reused during the current server run.

Each waiting, called or served ticket accounts for one portion:

```text
Available to join = Total portions - (Waiting + Called + Served)
```

| Action | Effect on available portions |
| --- | --- |
| Join queue | Decreases by one |
| Call ticket | No change |
| Serve ticket | No change; the portion was already allocated |
| Leave queue | Increases by one |
| Mark called ticket as no-show | Increases by one |

The Join screen and staff dashboard use the same availability calculation. The server rejects registrations when no portions remain. A process-local thread lock protects capacity checks, ticket number allocation and queue mutations from overlapping requests within one Flask process.

Staff may call waiting tickets in order. Serve and No-show are permitted only for called tickets, and closed tickets cannot be reopened through staff actions. Students may voluntarily leave while waiting or called. The current implementation records voluntary cancellations using the `no-show` status.

People ahead includes earlier waiting and called tickets in the same event. Queue progress measures earlier tickets already closed, not estimated waiting time.

## Event settings and schedules

On the staff dashboard, select an event and apply the filter. Open **Settings** to edit the current event or create a new one. New events start with no tickets; editing an event preserves its ticket history.

All schedules use Philippine Standard Time (PHT, UTC+08:00). Registration is allowed at or after the start date/time and strictly before the end date/time, provided portions remain available.

| Registration state | Meaning |
| --- | --- |
| Upcoming | Registration has not opened |
| Queue open | Within the scheduled period and portions are available |
| Queue full | Within the scheduled period but no portions are available |
| Queue closed | The scheduled end has been reached |

The server enforces these rules even if a stale page still displays an enabled Join button. Closing registration does not invalidate existing tickets: staff can continue processing them. Event validation prevents invalid schedules and capacity reductions below the number of portions already taken.

## Automatic updates and notifications

The application uses HTTP polling at approximately ten-second intervals rather than WebSockets:

- **Join:** refreshes event information, registration states and available portions without replacing the input form.
- **My place:** refreshes active ticket status, people ahead, queue progress and event details; polling stops when the ticket closes.
- **Staff:** refreshes queue statistics, event information and live dashboard content. Content replacement may be deferred while a user is interacting with the live region to preserve keyboard focus.

Success and informational flash messages appear as floating bottom notifications and normally dismiss after eight seconds. Warnings and errors remain until dismissed. Informational messages remain visible while hovered over or focused. Notifications do not automatically receive focus or occupy space in the page layout.

Staff ticket actions retain the POST-Redirect-GET workflow, with scroll and action-focus restoration where possible. The Join form disables its submit button while submitting to reduce accidental double submissions.

## Accessibility

The interface includes:

- Semantic HTML, visible form labels, descriptive validation messages and ticket-specific accessible button names.
- Skip-to-content navigation and visible keyboard focus indicators, including high-contrast support.
- Native keyboard-operable controls, accessible dialogs and safe initial focus in the leave confirmation dialog.
- Text-based status labels alongside colors and live status regions for assistive technology.
- Approximately 44-pixel minimum touch targets for primary controls and responsive layouts designed for small screens.
- A keyboard-focusable responsive queue table and focus preservation during live updates.

Use Tab and Shift+Tab to move between controls, Enter or Space to activate them, arrow keys for native dropdowns and scrollable regions, and Escape to dismiss dialogs.

## Technology stack

- Python and Flask
- Jinja2 templates
- HTML5, CSS and Bootstrap 5.3.3
- Vanilla JavaScript (Fetch API, polling and session storage)
- Google Fonts (Inter and Source Serif 4)
- In-memory Python lists for events and tickets

Bootstrap and Google Fonts are loaded from external CDNs; internet access is recommended for the intended appearance and Bootstrap interactions.

## Getting started

### Prerequisites

- Python 3 and pip (a version compatible with the packages in `requirements.txt`)
- Git
- A modern web browser

### Installation

Clone the repository using its GitHub clone URL, then enter the project directory and select the Week 3 branch:

```bash
cd queue-app
git switch feature/week3-interface
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install the existing pinned dependencies and start Flask:

```bash
python -m pip install -r requirements.txt
flask --app app run --debug
```

Open <http://127.0.0.1:5000> in your browser. No database setup is required for this branch.

### Demo data

| Event | Service ID | Total portions | Initial available | Sample ticket |
| --- | ---: | ---: | ---: | --- |
| Free Ice Cream: by CCS SC | 1 | 50 | 49 | Ana — #001 |
| Free Pizza Slices: by CEBA SC | 2 | 100 | 99 | Ben — #001 |

Both sample events open at midnight on the day the server starts and close at midnight the following day (PHT). Their default location is `To be announced`. Use staff settings to configure realistic demonstration venues and schedules.

### Testing on a phone

On a trusted local network, start the server without debug mode:

```bash
flask --app app run --host 0.0.0.0
```

Connect the phone to the same Wi-Fi network and open `http://<laptop-ip>:5000`. On Windows, use `ipconfig` to find the laptop's IPv4 address. Do not expose this development application to the public internet.

## Application routes

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/` | Home page |
| GET | `/join` | Browse events and display join form |
| POST | `/join` | Validate registration and issue ticket |
| GET | `/queue/<service_id>/<ticket_id>` | Student ticket page |
| GET | `/queue/<service_id>/<ticket_id>/status.json` | Live ticket and event information |
| POST | `/queue/<service_id>/<ticket_id>/leave` | Cancel active ticket |
| GET | `/events/status.json` | Live event summaries |
| GET | `/staff` | Staff dashboard; optional `service_id` query parameter |
| GET | `/staff/<service_id>/live` | Live dashboard HTML fragment |
| POST | `/staff/tickets/<service_id>/<ticket_id>/<action>` | Call, serve or mark no-show |
| POST | `/staff/events/create` | Create event |
| POST | `/staff/events/<service_id>/edit` | Edit event |
| GET | `/hello` | Original Flask test route |

All data-changing actions use POST. Number-only ticket URLs from earlier versions are no longer supported.

## Project structure

```text
queue-app/
├── README.md
├── app.py                     # Flask routes, event and ticket logic
├── requirements.txt           # Python dependencies
├── templates/
│   ├── base.html              # Shared layout, navigation and notifications
│   ├── index.html             # Home page
│   ├── join.html              # Event discovery and registration
│   ├── ticket.html            # My place and leave confirmation
│   ├── staff.html             # Staff dashboard and live update logic
│   ├── _staff_live.html       # Live dashboard partial
│   └── _event_settings.html   # Event editor modal
├── static/
│   ├── css/
│   │   └── style.css          # BiteLine design and responsive styling
│   └── js/
│       └── main.js            # Shared interaction and polling helpers
└── docs/
    └── week3/
        ├── personas.md
        ├── feedback.md
        ├── accessibility.md
        ├── usability-test.md
        ├── report.md
        └── screenshots/       # Interface and testing evidence
```

Keep the virtual environment, Python caches and local secrets out of version control.

## Verification checklist

After installing or changing the interface, verify the following locally:

- [ ] Join both demo events and confirm independent ticket numbering.
- [ ] Verify that Join and Staff agree on available portions.
- [ ] Confirm that calling and serving do not deduct another portion, while leaving or no-show releases one.
- [ ] Confirm that staff cannot serve or mark a waiting ticket as no-show.
- [ ] Create and edit an event; verify upcoming, open, full and closed registration states.
- [ ] Open Join, My place and Staff in separate windows and observe automatic updates.
- [ ] Complete the student and staff workflows using only the keyboard.
- [ ] Check the mobile layout at 375 px and verify notifications do not steal focus.
- [ ] Rerun Lighthouse and record the final accessibility results.

## Current limitations

- Events and tickets are stored in memory and reset on server restart. Created events and edited schedules are not persistent.
- Staff authentication and authorization are not implemented. Anyone with application access can manage events and tickets.
- My place remembers the latest ticket in the browser session, but does not verify ownership. Remembered identifiers can become stale or point to another ticket after a restart.
- CSRF protection, production secret management and server-side duplicate registration prevention are not implemented. The submit-button guard only prevents ordinary accidental repeated submissions in the browser.
- The thread lock does not coordinate multiple server processes or provide database transactions.
- Polling is not instantaneous and may be delayed by browser throttling, network errors or focus preservation.
- Arrival countdowns, push/email notifications and undo actions are not implemented.
- Full accessibility conformance and final real-user usability results must be verified separately.

This project is intended for local development and classroom demonstrations, not production use.

### Authentication and authorization

Staff routes are currently accessible without authentication.
This is a temporary development limitation scheduled for Week 11.

Tracked in: #4