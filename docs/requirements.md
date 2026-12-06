# BiteLine requirements

**Setting:** University campus events offering free food and snacks, organized by student councils and other campus organizations.

**People who wait:** University students, particularly those with limited time between classes ([Juan Fillibuster](week3/personas.md#juan-fillibuster-the-person-waiting)).

**People who serve:** Student council members and event volunteers responsible for distributing food ([Anna de Serva](week3/personas.md#anna-de-serva-the-staff-member)).

**Problem statement:** University students need a way to reserve available food portions and monitor their queue position remotely because physically waiting in long lines during short class breaks wastes time and does not guarantee food availability. Event volunteers need an organized queue and accurate portion tracking to distribute food fairly and avoid overcrowding.

## Functional requirements

★ indicates a requirement specific to BiteLine's campus food distribution setting.

| ID | Requirement | Priority | Stores data? | Status |
| --- | --- | --- | --- | --- |
| FR-01 ★ | A student can browse campus food events and see their remaining available portions. | Must | Yes | Built (Week 3) |
| FR-02 | A student can join an available event queue by entering their name and email. | Must | Yes | Built (Week 3) |
| FR-03 | A student can view their ticket number, status and number of people ahead. | Must | Yes | Built (Week 3) |
| FR-04 | A staff member can mark a called ticket as served or mark it as no-show only after the claiming grace period expires, releasing the reserved portion in the latter case. | Must | Yes | This week |
| FR-05 ★ | A student can leave an active queue and release their reserved food portion. | Must | Yes | Built (Week 3) |
| FR-06 | A staff member can call the earliest waiting ticket for an event. | Must | Yes | Built (Week 3) |
| FR-07 | A staff member can view the queue in joining order for a selected event. | Must | Yes | Built (Week 3) |
| FR-08 ★ | A staff member can create a food event with its organizer, location, food description, total portions and registration schedule. | Must | Yes | Built (Week 3) |
| FR-09 ★ | A staff member can edit a food event without reducing its capacity below the number of allocated portions. | Must | Yes | Built (Week 3) |
| FR-10 ★ | A student can reserve one food portion by joining an event only while registration is open, portions are available, and the student has no existing active ticket for that event. | Must | Yes | This week |
| FR-11 | A student can receive automatic updates to their ticket status and queue position without manually refreshing the page. | Must | No | Built (Week 3) |
| FR-12 | A staff member can view automatically updated waiting, called, served and available portion counts. | Must | No | Built (Week 3) |
| FR-13 | A staff member can disable an event to prevent new registrations while preserving existing tickets. | Must | Yes | This week |
| FR-14 | A staff member can permanently delete a mistakenly created non-served ticket after confirming the action. | Must | Yes | This week |
| FR-15 | A staff member can delete an event only when it has no associated tickets. | Must | Yes | This week |
| FR-16 | A staff member can distinguish voluntary queue departures from no-show tickets. | Must | Yes | This week |
| FR-17 | A student can view the time they joined the queue in Philippine Standard Time. | Could | Yes | This week |
| FR-18 | A staff member can view the time a student joined the queue. | Must | Yes | This week |
| FR-19 | A staff member can access event and ticket management functions only after authentication. | Must | Yes | Later |
| FR-20 | A student can receive a browser notification when their ticket is called while BiteLine remains open in a background tab, provided notification permission has been granted. | Must | No | This week |
| FR-21 ★ | A student can view the remaining time of a defined claiming grace period during which their reserved food portion is held after their ticket is called. | Must | Yes | This week |
| FR-22 ★ | A staff member can configure the claiming grace period duration in minutes for each food event. | Must | Yes | This week |

## Non-functional requirements

| ID | Requirement | Category | Priority |
| --- | --- | --- | --- |
| NFR-01 | All committed events, users and tickets remain available after restarting Flask and PostgreSQL. | Reliability | Must |
| NFR-02 | No two tickets within the same event have the same displayed ticket number, even during simultaneous registrations. | Data integrity | Must |
| NFR-03 | Simultaneous registrations never allocate more portions than an event's configured capacity. | Data integrity | Must |
| NFR-04 | Every primary screen achieves a Lighthouse accessibility score of at least 90. | Accessibility | Must |
| NFR-05 | No actual database password or production secret key is committed to the repository. | Security | Must |
| NFR-06 | Active queue information refreshes approximately every 10 seconds while the application is visible and the connection is working normally. | Responsiveness | Must |
| NFR-07 | The Join, My place and Staff screens remain usable at a viewport width of 375 pixels without page-level horizontal overflow. | Usability | Must |
| NFR-08 | A student can complete a valid queue registration within 40 seconds during a usability test. | Usability | Should |

## Minimum viable product (MVP)

**Functional requirements:** FR-01 through FR-16, FR-18 through FR-22.

**Non-functional requirements:** NFR-01 through NFR-07.

The MVP allows students to reserve available food portions and monitor their place remotely while enabling event staff to distribute food fairly and manage event capacity. Persistent storage, data integrity and accessible interfaces ensure that the queue remains reliable and usable.

Staff authentication is part of the overall MVP but is scheduled for a later week.

## Out of scope

- **Online payments:** BiteLine is designed for free campus food events and does not require payment processing.
- **Delivery services:** Students collect their food at designated event venues; delivery would introduce unnecessary logistical complexity.

## Stakeholder validation

| Who | What they said | What I changed |
| --- | --- | --- |
| 2nd Year Student | Receiving a notification when called is important because students should not have to constantly monitor the application. | Changed FR-20 from Could to Must and scheduled browser notifications for this week. |
| 2nd Year Student | Students need enough time to reach the venue and claim their reserved food after being called. | Added FR-21 and FR-22, and revised FR-04 to enforce the claiming grace period. |
| 2nd Year Student | Knowing the exact time they joined the queue is not particularly important. | Changed FR-17 from Must to Could, but retained its Week 4 implementation to satisfy the assignment. |