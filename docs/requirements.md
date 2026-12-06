# BiteLine requirements

**Setting:** University campus events offering free food and snacks, organized by student councils and other campus organizations.

**People who wait:** University students, particularly those with limited time between classes ([Juan Fillibuster](week3/personas.md#juan-fillibuster-the-person-waiting)).

**People who serve:** Student council members and event volunteers responsible for distributing food ([Anna de Serva](week3/personas.md#anna-de-serva-the-staff-member)).

**Problem statement:** University students need a way to reserve available food portions and monitor their queue position remotely because physically waiting in long lines during short class breaks wastes time and does not guarantee food availability. Event volunteers need an organized queue and accurate portion tracking to distribute food fairly and avoid overcrowding.

## Functional requirements

★ indicates a requirement specific to BiteLine's campus food distribution setting.

| ID | Requirement | Priority | Stores data? | Status |
| --- | --- | --- | --- | --- |
| FR-01 ★ | A student can browse campus food events and see their remaining available portions. | Must | Yes | Built (Week 6) |
| FR-02 | A student can join an available event queue by entering their name and email. | Must | Yes | Built (Week 6) |
| FR-03 | A student can view their ticket number, status and current position out of all waiting students in the selected event. | Must | Yes | Built (Week 6) |
| FR-04 | A staff member can mark a called ticket as served or mark it as no-show only after the claiming grace period expires, releasing the reserved portion in the latter case. | Must | Yes | Built (Week 6) |
| FR-05 ★ | A student can leave an active queue and release their reserved food portion. | Must | Yes | Built (Week 6) |
| FR-06 | A staff member can call the earliest waiting ticket for an event. | Must | Yes | Built (Week 6) |
| FR-07 | A staff member can view the queue in joining order for a selected event. | Must | Yes | Built (Week 6) |
| FR-08 ★ | A staff member can create a food event with its organizer, location, food description, total portions and registration schedule. | Must | Yes | Built (Week 6) |
| FR-09 ★ | A staff member can edit a food event without reducing its capacity below the number of allocated portions. | Must | Yes | Built (Week 6) |
| FR-10 ★ | A student can reserve one food portion by joining an event only while registration is open, portions are available, and the student has no existing active ticket for that event. | Must | Yes | Built (Week 6) |
| FR-11 | A student can receive automatic updates to their ticket status and queue position without manually refreshing the page. | Must | No | Built Built (Week 6) |
| FR-12 | A staff member can view automatically updated waiting, called, served and available portion counts. | Must | No | Built (Week 6) |
| FR-13 | A staff member can disable an event to prevent new registrations while preserving existing tickets. | Must | Yes | Built (Week 6) |
| FR-14 | A staff member can permanently delete a mistakenly created non-served ticket after confirming the action. | Must | Yes | Built (Week 6) |
| FR-15 | A staff member can delete an event only when it has no associated tickets. | Must | Yes | Built (Week 6) |
| FR-16 | A staff member can distinguish voluntary queue departures from no-show tickets. | Must | Yes | Built (Week 6) |
| FR-17 | A student can view the time they joined the queue in Philippine Standard Time. | Could | Yes | Built (Week 6) |
| FR-18 | A staff member can view the time a student joined the queue. | Must | Yes | Built (Week 6) |
| FR-19 | A staff member can access event and ticket management functions only after authentication. | Must | Yes | Later |
| FR-20 | A student can receive a browser notification when their ticket is called while BiteLine remains open in a background tab, provided notification permission has been granted. | Must | No | Built (Week 4) |
| FR-21 ★ | A student can view the remaining time of a defined claiming grace period during which their reserved food portion is held after their ticket is called. | Must | Yes | Built (Week 4) |
| FR-22 ★ | A staff member can configure the claiming grace period duration in minutes for each food event. | Must | Yes | Built (Week 4) |
| FR-23 | A staff member can view a daily summary of registrations, served tickets, no-shows, voluntary departures and successful collection percentages for the seven most recent days with registrations. | Must | No | Built (Week 6) |
| FR-24 | A staff member can view today's registration count and average waiting time for every food event, including events with no registrations. | Must | No | Built (Week 6) |
| FR-25 | A staff member can identify waiting students whose elapsed waiting time exceeds the historical average time taken to call a student. | Must | No | Built (Week 6) |
| FR-26 ★ | A staff member can view a food distribution report for each event containing allocated, distributed and available portions, ticket outcomes and collection percentages. | Must | No | Built (Week 6) |
| FR-27 | An external client can retrieve food events and ticket information through versioned JSON API endpoints, with filtering and pagination for lists. | Must | No | Built (Week 6) |
| FR-28 | An external client can join a queue, change a ticket's status, call the next waiting student and permanently delete eligible tickets through the REST API. | Must | Yes | Built (Week 6) |
| FR-29 ★ | An external client can list, retrieve, create, edit, activate, deactivate and delete campus food distribution events through the REST API, subject to existing business rules. | Must | Yes | Built (Week 6) |

## Non-functional requirements

| ID | Requirement | Category | Priority | Status |
| --- | --- | --- | --- | --- |
| NFR-01 | All committed events, users and tickets remain available after restarting Flask and PostgreSQL. | Reliability | Must | Built (Week 4) |
| NFR-02 | No two tickets within the same event have the same displayed ticket number, even during simultaneous registrations. | Data integrity | Must | Built (Week 6) |
| NFR-03 | Simultaneous registrations never allocate more portions than an event's configured capacity. | Data integrity | Must | Built (Week 6) |
| NFR-04 | Every primary screen achieves a Lighthouse accessibility score of at least 90. | Accessibility | Must | Verify accessibility results |
| NFR-05 | No actual database password or production secret key is committed to the repository. | Security | Must | Verify before merge |
| NFR-06 | Active queue information refreshes approximately every 10 seconds while the application is visible and the connection is working normally. | Responsiveness | Must | Built (Week 3) |
| NFR-07 | The Join, My place and Staff screens remain usable at a viewport width of 375 pixels without page-level horizontal overflow. | Usability | Must | Built (Week 3) |
| NFR-08 | A student can complete a valid queue registration within 40 seconds during a usability test. | Usability | Should | Pending usability verification |
| NFR-09 | Two simultaneous Call next requests for the same event must never call the same waiting ticket. | Data integrity | Must | Built (Week 6) |
| NFR-10 | The indexed waiting queue query must use the intended index and demonstrate a lower measured execution time than the unindexed query when tested against the same synthetic dataset of 200,000 tickets. | Performance | Must | Built (Week 6) |
| NFR-11 | Every documented API endpoint must return its expected HTTP status code and response structure for at least one successful and one unsuccessful Postman test. | Reliability | Must | Built (Week 6) |

## Minimum viable product (MVP)

**Functional requirements:** FR-01 through FR-16, FR-18 through FR-29.

**Non-functional requirements:** NFR-01 through NFR-07, NFR-09 through NFR-11.

The MVP allows students to reserve available food portions and monitor their queue positions remotely while enabling event staff to distribute food fairly, manage capacity and evaluate food distribution statistics.

Persistent storage, advanced database queries, transaction safety and a documented REST API support reliable access through both the existing web application and future mobile clients.

Staff authentication remains part of the overall MVP but is scheduled for a later week.

## Out of scope

- **Online payments:** BiteLine is designed for free campus food events and does not require payment processing.
- **Delivery services:** Students collect their food at designated event venues; delivery would introduce unnecessary logistical complexity.

## Stakeholder validation

| Who | What they said | What I changed |
| --- | --- | --- |
| 2nd Year Student | Receiving a notification when called is important because students should not have to constantly monitor the application. | Changed FR-20 from Could to Must and scheduled browser notifications for this week. |
| 2nd Year Student | Students need enough time to reach the venue and claim their reserved food after being called. | Added FR-21 and FR-22, and revised FR-04 to enforce the claiming grace period. |
| 2nd Year Student | Knowing the exact time they joined the queue is not particularly important. | Changed FR-17 from Must to Could, but retained its Week 4 implementation to satisfy the assignment. |