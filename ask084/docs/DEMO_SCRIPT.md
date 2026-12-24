# Demo script (about 5 minutes)

Open three browser windows (use private/incognito windows so the logins do not mix):
**A** Passenger `19900000001`, **B** Driver `19900000011`, **C** Admin `19900000000`.
Before you start run `python seed_users.py`. Driver 19900000015 is pending approval.

1. **C (Admin)** Drivers page: approve `Driver Pending Xu`. Fares page: show ¥8.00 / ¥2.30.
2. **B (Driver)** choose "Kunming South Railway Station", press **Go online**.
3. **A (Passenger)** Book a ride: South Station to Changshui Airport. Show fare (¥64.81) and the "calculated in X ms" line. Press **Confirm ride**.
4. **B** the request appears with a countdown. Press **Accept**.
5. **A** ride page shows driver, plate, rating and the moving position (reloads every 3 s).
6. **B** press **Start trip**, then **Complete trip**. Show the earning (80%).
7. **A** press Pay, tick the demo box once to show a failed attempt, pay again, then rate 5 stars.
8. **B** Earnings page. **A** History page.
9. **Extra cases to show if asked**
   - Reject: book again, driver presses Reject: request moves to the next driver. After 3 offers: "No driver available".
   - Do nothing for 20 s: the offer times out and moves on.
   - Cancel after 2 minutes: fee confirmation page (¥5.00).
   - **C** change the rate to ¥2.50: a new ride uses it, old rides do not change.
   - **C** suspend the passenger: they are logged out on the next click.
10. Close with the roles: open `/admin/` as the passenger and show the 403 page.

Backup: record this whole run with a screen recorder before the presentation.
