## 1. Join queue, desktop (Juan)

**Works well:** The list sits on the left and the selected event's details sit on the right, with a thick border on the selected card. Juan can see when, where, what's available and the "Join queue" button in one view, so he knows what to do within 5 seconds. This supports FR-01 and FR-02, and the note under the button saying he can leave at any time reassures him before he commits.

**Problem:** "18 people in line" tells Juan how long the line is, not whether food will be left when he gets to the front. That is his core frustration, and it breaks rule 3 (show how many slots are left). This is a visibility of status failure. The wireframe also doesn't show what happens when an event is full.

**Change:** Replace the count with "22 of 40 portions left" in the detail panel and on each event card. When it reaches 0, the button becomes a disabled "Queue full". Pick one word, "queue" or "line", and use it everywhere, because the screen currently mixes them.

## 2. Join queue, mobile (Juan)

**Works well:** The date block (TODAY 12 PM), event name, place and status tag are laid out the same way as on the laptop. Juan can scan the three events in seconds while walking, and the highlighted Events tab tells him where he is. This is consistency across the two frames.

**Problem:** "Join queue" is at the very bottom, below the event list and a long detail panel. The panel also looks like a fourth card, and the button doesn't name the event it applies to. With only 30 minutes between classes, Juan has to scroll and remember that he picked Community Lunch. This is recognition rather than recall, and the phone doesn't show the key action first.

**Change:** Make "Join Community Lunch" a sticky bar above the tab bar so it's always visible. It names the event and shows the portions-left count, so capacity is visible at the moment of tapping. Shrink or drop the event image on the phone so the details sit closer to the list.

## 3. Queue position, desktop (Juan)

**Works well:** The huge "#048" with "12 people ahead" right beneath it sits in one bordered card in the center of the page, with a LIVE marker. This follows rule 1 (large, high-contrast numbers) and FR-03. "Now serving #035" and the progress bar add context without competing with the ticket.

**Problem:** The wireframe only designs the waiting state. The scenario says Juan will see "Next in line", but there is no status label on the card, and the 5-minute deadline is in small text in a box that is always shown. If Juan glances at the screen and it looks the same as before, he may miss that he has been called. This is visibility of status. The "keep this page open" message also works against rule 2, which says Juan should be able to wait anywhere.

**Change:** Add a status pill under the ticket number: WAITING (outlined), NEXT IN LINE, then CALLED (filled black). These match the pills on the staff dashboard. Add a "Called" frame with a black card, "Go to the serving table now" and a 5:00 countdown. Rewrite the notice to say how Juan will be notified, such as a browser alert or email, so he can wait in the shade. Rename "check-in table" to "serving table".

## 4. Queue position, mobile (Juan)

**Works well:** The ticket card is first, so "#048" and "12 people ahead" are visible on the first screen without scrolling. The progress bar and the notice fit below, and the active "My queue" tab confirms where Juan is. This answers the "most important thing first" question and follows rule 1.

**Problem:** "Leave this queue" is small plain text directly above the tab bar, so it looks like a label and sits where Juan's thumb already is. There is no confirmation. One accidental tap while he glances at his phone in the sun could cost him his ticket, and he can't get it back. This is error prevention.

**Change:** Turn it into a low-emphasis outlined button with space above the tab bar, so it stays secondary but is recognizable as a button. Tapping it opens a confirm dialog: "Leave Community Lunch? Ticket #048 will be lost." with "Stay in line" as the default action.

## 5. Staff dashboard, desktop (Anna)

**Works well:** The stat strip, the live queue and the "Now serving" panel fit on one laptop screen. Anna can see who is next, who is called and how many are waiting without clicking anywhere. The CALLED and WAITING pills differ in fill, so she can tell them apart at a glance. The LIVE marker supports rule 3 (refresh automatically).

**Problem:** The tiles count people (4 waiting, 1 called, 34 served) but nothing shows how much food is left. Anna's goal is to know portions left so she can warn students early, and her quote is about losing track of food while serving. Without that number she has to tally in her head, which is a visibility of status problem and also makes her rely on recall.

**Change:** Add a "Portions left" tile at the left of the strip, with a warning style when it drops to 5 or fewer. Turn "Event settings" into a small icon button so "Call next person" is the only large button in the top-right corner, which also helps rule 1.

## 6. Staff dashboard, mobile (Anna)

**Works well:** The order of the page matches Anna's routine: "Call next person" first, then the "Now serving" card, then the queue list. She doesn't have to scroll past the list to act, so the most frequent actions come first on the phone.

**Problem:** "Mark as served" and "Mark as DNA" sit side by side at the same size with a very small gap. Anna has busy hands in a noisy, crowded space, so a wrong tap could mark a student who is standing at the table as DNA, with no undo. This is error prevention, and it breaks rule 2 (large, clearly separated buttons). "Call next person" is also only half-width because "Event settings" shares its row.

**Change:** Stack the buttons: "Mark as served" as a large full-width black button, and "Mark as DNA" below it as a smaller outlined button with a clear gap. Both show a 10-second "Undo" message after the tap. Make "Call next person" full-width and move "Event settings" to an icon in the header.