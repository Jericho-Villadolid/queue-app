## Lighthouse test scores

| Screen | Final accessibility score |
| --- | ---: |
| Join Screen | 99/100 |
| Ticket View | 99/100 |
| Staff Dashboard | 99/100 |

**Join Screen:**
![alt text](screenshots/joinqueue-lighthouse.png)

**Ticket View:**
![alt text](screenshots/ticketview-lighthouse.png)

**Staff Dashboard:**
![alt text](screenshots/dashboard-lighthouse.png)

### Lighthouse retest

**Join Screen:**
![alt text](screenshots/new-joinqueue-lighthouse.png)

**Ticket View:**
![alt text](screenshots/new-ticketview-lighthouse.png)

**Staff Dashboard:**
![alt text](screenshots/new-dashboard-lighthouse.png)

## Keyboard only test

During initial testing, I was unable to comfortably navigate through the screens using only my keyboard. Using the Tab and Enter keys to navigate would behave unexpectedly, such as suddenly switching to a different window.

To improve keyboard navigation, I added consistent visible focus indicators, a focusable skip-to-content destination, and a Home and My place link in the shared navigation. The My place link appears after joining a queue. The join form moves focus to the first invalid field, and the leave-queue confirmation dialog initially focuses the safer Stay in line button. The staff table is keyboard focusable, and staff action feedback receives focus after an action. Live ticket updates preserve focus when possible and move it to Join a queue if the focused action disappears.

## Retest

**Home and Join**
- [x] First Tab reveals the skip-to-content link.
- [x] Enter on the skip link moves focus into the main content.
- [x] Navigate to Join the queue using only the keyboard.
- [x] Reach and complete every input field.
- [x] Choose a service using arrow keys.
- [x] Submit the form using Enter or Space.
- [x] Submit invalid data and verify focus moves to the first invalid field.

**My place**
- [x] Navigate to My place from the navbar.
- [x] Reach and activate Leave the queue.
- [x] Initial modal focus lands on Stay in line.
- [x] Tab and Shift+Tab cycle through the modal controls.
- [x] Cancel the modal and verify focus returns.
- [x] Live ticket updates do not unexpectedly move focus.
- [x] Focus is preserved when an active ticket closes.

**Staff dashboard**
- [x] Navigate to Staff using the navbar.
- [x] Reach the service filter.
- [x] Select a service using arrow keys.
- [x] Activate Apply filter.
- [x] Activate Call next.
- [x] Activate Serve for a ticket.
- [x] Reach and activate No-show for another ticket.
- [x] Staff feedback receives focus after an action.
- [x] Scrollable table can be focused and scrolled using arrow keys.

## Manual Checklist

| Check | Join | My place | Staff |
| --- | --- | --- | --- |
| Every input has a visible label | ✅ | N/A No visible inputs | ✅ |
| Error messages say what to do, in text | ✅  | ✅ | ✅ |
| Status is shown in words, not only color | ✅ | ✅ | ✅ |
| Text and buttons are readable at 375 px with no sideways page scroll | ✅ | ✅ | ✅ |
| Buttons are at least about 44 × 44 px on a phone | ✅ | ✅ | ✅ |
| Page has one `<h1>` and headings in order | ✅ | ✅ | ✅ |
| `<html lang="en">` is set | ✅ | ✅ | ✅ |