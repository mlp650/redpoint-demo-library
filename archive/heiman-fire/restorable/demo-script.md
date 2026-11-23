# Heiman Fire: Maps demo script (first pass, about 12 minutes)

For Ben Temple and Nicholas Larsen, inside Dalton's hour-long call. The question behind it: can Salesforce help the
field reps without making them do order entry? Keep the coordinator in the story. She does the quotes; Maps makes sure
she gets good information, and Nicholas finally sees who the reps are visiting.

Open from the **Heiman Fire** app. Have the route saved and the dashboard refreshed.

## 1. Monday morning (2 min): the route is the GPS

- Home: today's tasks are the five stops. Open **Maps** > route **Demo day – Sioux Falls metro**.
- "Your rep wakes up and this is the day: five stations, in driving order, with times."
- Turn on **Heiman – Fire Departments**: green is buying, orange has gone quiet, blue has never bought from us.

## 2. Pull up to the first station (3 min): what do I need to know before I walk in?

- Click **Big Sioux Valley Fire & Rescue** (Brandon). Read the tooltip: Active, last purchase 16 days ago, 12-month
  sales, and the focus line ("Gear shipped 2 weeks ago: confirm fit. Meet Cody...").
- Open the record > Related > **Who We Know**: Chief Kessler and the board treasurer are known. Cody Vanderwal, the
  new training officer, is **Not Yet Met**. "That's who to ask for today."
- **Orders and Invoices**: the turnout gear order (Activated, entered by Sales Support), the hose order with its
  invoice #. "Read-only for the rep, at the touch of a button," which is what Ben asked for.

## 3. A station we've never sold to (1 min)

- Stop 4, **Tea Area Fire & Rescue**: blue pin, no orders, no contacts, Visit Due. Turn on **Heiman – Never
  Purchased** to show how many more are out there.

## 4. Check in, check out (3 min): the part that replaces "log it when you get home"

- Stop 3, **Prairie Ridge** (Harrisburg): **Check In**, then **Check Out**. Fill in the form as in maps-setup step 7:
  spoke with Megan Ruiz, Chief Olander is retiring, wants SCBA cylinder pricing, **Send to Sales Support**.
- "Thirty seconds in the truck. The rep doesn't build the quote; this goes to your sales support coordinator."
- Open Reports > **Quote Requests for Sales Support**: the request is on top, next to the two already waiting.
- **Contact Changes from Visits**: the retirement is there for the coordinator and for marketing. Ben's
  customer-change form, done from the field.

## 5. What Nicholas gets (2 min)

- Home dashboard **Heiman Sales Visits** (Refresh): visits by rep, what came out of them, who is overdue for a
  visit, sales by rep.
- Back on the map: **Heiman – Visit Due**. "Here's who nobody has seen in 90 days."
- Stop 5, **Split Rock** (Hartford): lapsed, $43k the year before last, nothing since. "Who's buying from them now?"

## Questions to hand to Dalton for the rest of the hour

- What would a rep need to see on the tooltip that isn't here?
- Who should the check-out go to besides the coordinator (marketing, the industrial team)?
- Which reps would use this first? Is it the four industrial reps, or the ones moving off CPQ?

Delete the test check-in afterwards (maps-setup step 7.4).
