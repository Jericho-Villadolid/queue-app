# Usability test

## Task results

| Task | Predicted completion | Time taken | Observations |
| --- | --- | --- | --- |
| Join the ice cream queue | Yes | 34 seconds | The primary button and three-field form are straightforward. Remaining food portions are not shown. |
| Identify the ticket number and people ahead | Yes | 2 seconds | Ticket #003 and one person ahead are prominent. The status is also written in words. |
| Call the next person and mark them served | Yes | 12 seconds | The Call next button is prominent, but Serve and No-show was enabled even for waiting tickets, creating an opportunity to mark the wrong student. |

## Improvement on found problems

**Problem:** The dashboard allowed staff to mark a waiting ticket as served/no-show without calling it first. Both the visible button and the POST endpoint allowed this. This conflicts with Persona 2's(Anna) goal of serving students in order and avoiding mistakes during a busy event.

**Fix:** I prepared a change that disables Serve and No-show for waiting tickets, provides a visible explanation above the queue, and checks the same rule in the server-side POST route. Called tickets retain enabled Serve and No-show buttons. 

### Before and after

**Before**
![alt text](screenshots/dashboard-before.png)

**After**
![alt text](screenshots/dashboard-after.png)