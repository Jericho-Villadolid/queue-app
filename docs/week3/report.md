# BiteLine — Week 3 Interface Report

## Title details

| Field | Details |
| --- | --- |
| App name | BiteLine |
| Setting | Queue up for food and snack distribution at campus events |
| Full name | Jericho Zhadraq S. Villadolid |
| Student ID | 2024-0059 |
| Section | CS3A |
| Date | December 6, 2026 |
| Branch | `feature/week3-interface` |
| Pull request | https://github.com/Jericho-Villadolid/queue-app/pull/2 |

## Personas

**Juan Fillibuster — the person waiting.** Juan is a 19-year-old second-year CA student who has short breaks between classes and wears glasses. His main tasks are finding an available food event, joining its queue, checking his ticket number and position, and leaving when necessary.

> “I just want to grab a snack and go, especially when I'm in a rush.”

**Anna de Serva — the staff member.** Anna is a 22-year-old fourth-year CCS student and Student Council volunteer who serves food in a busy, crowded setting. Her main tasks are viewing the queue in order, calling the next student, marking tickets as served or no-show, and keeping track of available portions.

> “It's hard to keep track of how many people have been served, how much food is left, and serving the food all at the same time.”

See [personas.md](personas.md) for the full personas and requirement IDs.

## Screens

### Join — mobile

![Join on mobile](screenshots/join-mobile.png)
![alt text](screenshots/join-mobile2.png)

Juan browses event cards, checks availability, location and schedule, and joins his chosen event using the mobile form (FR-01, FR-02).

### Join — desktop

![Join on a desktop](screenshots/join-desktop.png)

Juan uses the side-by-side event list and selected event details to compare events and obtain a ticket (FR-01, FR-02).

### My place — mobile

![My place on mobile](screenshots/ticket-mobile.png)

Juan checks his large ticket number, people ahead, status and event location while waiting away from the serving table, or leaves through the confirmation dialog (FR-03, FR-05).

### My place — desktop

![My place on a desktop](screenshots/ticket-desktop.png)

Juan sees his ticket, queue progress, event schedule and automatically updated instructions in a centered layout, with the option to leave (FR-03, FR-05).

### Staff — mobile

![Staff dashboard on mobile](screenshots/dashboard-mobile.png)
![Staff dashboard on mobile](screenshots/dashboard-mobile2.png)

Anna checks available portions and uses the full-width Call next button directly above Now serving, followed by the live queue (FR-01, FR-02, FR-04).

### Staff — desktop

![Staff dashboard on a desktop](screenshots/dashboard-desktop.png)

Anna manages one event at a time using the summary cards, ordered queue and separate Now serving panel, with settings for creating and editing events (FR-01, FR-02, FR-04).

## Design decisions

1. **Make ticket information easy to recognize.** I placed the ticket number in large, high-contrast text and grouped it with the written status and queue position. This follows Juan's need to check his mobile quickly outdoors. The location and schedule are displayed near the event name, and the ticket updates automatically every ten seconds.
2. **Show availability before students commit.** Juan's main frustration is reaching the front of a queue after the food has run out. I followed the wireframe's event-list and detail-panel layout and displayed the same available-portion count on Join and Staff. Each issued ticket consumes one portion, and only cancellation or no-show releases it. Registration is also restricted to the event's scheduled opening period.
3. **Group staff actions and prevent mistakes.** Anna needs to serve students with minimal distraction. I placed Call next above the Now serving card on mobile and kept Serve and No-show separate and available only for called tickets. Feedback appears as a bottom notification instead of taking focus or scrolling the page.

## Self-review

My [wireframe feedback](feedback.md) identified the following problems and changes:

| Problem in the wireframes | Change in the interface |
| --- | --- |
| Queue length did not tell Juan whether food was available. | Added live portion counts, capacity enforcement and a disabled Join button when full. |
| The mobile Join action did not identify the chosen event. | Added an event-specific Join button, selected event details and mobile bottom navigation. |
| The waiting and called states were insufficiently distinct. | Added written status badges, queue progress, called instructions and automatic polling. |
| Leaving could accidentally cost a student their ticket. | Added an outlined Leave button and confirmation dialog with initial focus on Stay in line. |
| Staff could not see remaining portions. | Added an Available to join statistic and low-availability warnings. |
| Staff actions were too close together and the mobile Call next action was inconvenient. | Added a separate Now serving panel, stacked action buttons and a full-width Call next button immediately above the panel on mobile. |

## Accessibility

Lighthouse mobile scores:

| Screen | Previously recorded score | Latest layout retest |
| --- | ---: | --- |
| Join | 99/100 | 99/100 |
| My place | 99/100 | 99/100 |
| Staff | 99/100 | 98/100 |

The most important fix was making keyboard focus visible and predictable using consistent focus indicators, a skip link, native controls and accessible dialogs. I subsequently removed notification autofocus because it caused unwanted scrolling during staff actions. I also improved text contrast, touch targets, headings and status labels.

See [accessibility.md](accessibility.md) for the detailed checks.

## Usability test

| Task | Predicted completion | Estimated time | Observation |
| --- | --- | --- | --- |
| Join the ice cream queue | Yes | 34 seconds | The Join action was easy to locate, but the earlier interface did not show remaining portions. |
| Identify ticket number and people ahead | Yes | 2 seconds | The large number and plain-language position were prominent. |
| Call the next person and mark them served | Yes | 12 seconds | The earlier dashboard allowed staff to serve a waiting ticket accidentally. |

**One improvement:** I addressed accidental ticket removal by restricting both Serve and No-show to called tickets, in the interface and on the server. The dashboard now shows one event at a time, with independent numbering, and groups the actions in the Now serving panel. This supports Anna's need to manage queues fairly and avoid accidental actions.

**Before:** Waiting tickets could be served or marked no-show without first being called.

![Staff dashboard before the improvement](screenshots/dashboard-before.png)

**After:** Serve and No-show are unavailable until a ticket is called.

![Staff dashboard after the improvement](screenshots/dashboard-desktop.png)

## Reflection

The hardest part of this week was maintaining a consistent interface while introducing responsive layouts, keyboard accessibility and automatic updates. A stylesheet regression made me realize how important it is to preserve existing styles and test every screen after a change. I also had to make sure the student and staff screens agreed on ticket status and portion availability, especially after introducing separate numbering and scheduled events.

## Declaration

I used ChatGPT to review wireframes and source code, assist with Flask routes, CSS and JavaScript, and identify accessibility and usability problems. The application uses Flask, Jinja2, Bootstrap and Google Fonts; Chrome DevTools Lighthouse is referenced in the accessibility record.
