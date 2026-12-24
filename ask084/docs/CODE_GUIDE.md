# YunRide code guide: steps 1 to 11

Run every command from the `ask084` folder with the virtual environment active.
Commit after each step, for example `git commit -m "Add ride request and matching"`.

## Decisions taken in this version (tell your teacher, and update the report)
1. **Active-ride check happens when the passenger presses Confirm** (matches SD-01 message 12).
   AD-01 must show the check after "Confirm ride?", not before the fare estimate.
2. **Cancellation fee is recorded, not collected.** The ¥5.00 is stored in `rides.cancellation_fee`,
   shown to the passenger, in history and in the admin trip list. Collecting it (adding it to the
   next ride or charging a card) is a Future Development item. Update UC-03, AD-02 and BR-05 wording.
3. **A PAYMENT_FAILED ride is settled by the administrator** ("Mark settled" on the Trips page).
   Until then the passenger cannot book (UC-04 E2). Update AD-03 and UC-04 E2.
4. **The 20-second timeout uses the database, not a timer.** Each offer stores `offered_at`; any
   page load calls `expire_offers()`. SD-01 stays valid: it shows behaviour, not implementation.
5. **Offer closed by a passenger cancel is stored as TIMEOUT** (the ENUM has no CANCELLED value).
6. **Drop-off = the destination place.** `complete_trip` calculates the final fare from the stored
   pickup/destination and the rates saved in the ride, so it equals the estimate.
7. **Simulated payment has a "decline" checkbox** so you can demonstrate failures and retries.
8. **CSRF protection added**: every POST form carries a secret token (the old "no CSRF" limit is gone).

## Step 1: Database (FR-23, NFR-09, NFR-11)
Files: `sql/schema.sql`, `sql/seed.sql`.  Run both in MySQL (Workbench or `mysql -u ... < file`).
Check: `SHOW TABLES;` gives 10 tables, `places` has 8 rows.

## Step 2: Accounts and roles (FR-01 to 03, NFR-04 to 06)
Files: `config.py`, `db.py`, `security.py`, `services/auth_service.py`, `routes/auth.py`, login/register templates.
Run: `python seed_users.py`. Demo logins are in README.

## Step 3: Fare estimate (FR-04, FR-05, BR-01, NFR-01)
Files: `services/map_service.py` (simulated Map/GPS), `services/fare.py`, `/passenger/estimate`.

## Step 4: Ride request and matching (FR-06, FR-24, BR-02, BR-04, BR-09)
Files: `services/ride_state.py`, `services/matching.py`, `services/ride_service.py` (create_ride),
`routes/passenger.py`, `ride.html`.
Key idea: `create_ride` locks the passenger row, checks there is no active ride, inserts the ride as
REQUESTED, and `offer_next_driver` offers it to the nearest free driver within 5 km.

## Step 5: Driver online/offline, accept/reject, timeout (FR-13 to 15, BR-03, FR-20 check)
Files: `services/driver_service.py`, `services/matching.py` (accept_offer, reject_offer, expire_offers),
`routes/driver.py`, `driver_home.html`.
The driver page reloads every 3 s, so offers appear and the countdown moves.

## Step 6: Trip start and complete (FR-16, FR-17, FR-23, BR-06)
Files: `services/ride_service.py` (start_trip, complete_trip).
`complete_trip` is one transaction: status + final fare + earning + driver state. If anything fails
everything is undone and the ride stays IN_PROGRESS (SD-02).

## Step 7: Cancel ride (FR-09, BR-05)
Files: `services/ride_service.py` (cancellation_fee_for, cancel_ride), `cancel_confirm.html`.
Free while REQUESTED or within 2 minutes of MATCHED. After that the passenger must confirm a ¥5.00 fee.
Not allowed in IN_PROGRESS.

## Step 8: Simulated payment (FR-10, BR-07, NFR-10)
Files: `services/payment_sim.py`, `services/payment_service.py`.
The ride row is locked while paying, and `UNIQUE(ride_id, attempt_no)` is a second guard: no double charge.

## Step 9: Rating, history, earnings (FR-11, FR-12, FR-18, BR-08)
Files: `services/ride_service.py` (rate_driver, get_history), `services/driver_service.py` (get_earnings),
`history.html`, `driver_earnings.html`.

## Step 10: Administrator (FR-19 to FR-22)
Files: `services/admin_service.py`, `routes/admin.py`, `admin_*.html`.
Users (search, suspend, reactivate), driver approval, trips (filter by status and date),
fare settings (new row; old rides keep their own rates), settle failed payments.

## Step 11 (optional): Simulated tracking (FR-08)
File: `services/tracking.py`. The driver "moves" in a straight line to the pickup over 30 s
(`SIM_ARRIVAL_SECONDS`). The passenger's ride page shows position, distance left and a progress bar.
To drop it: delete the `tracking` block in `routes/passenger.py` and `templates/ride.html`.

## Tests
- `python -m pytest tests -v` : 64 tests. Unit tests need nothing.
- Integration tests need the test database (once):
  ```sql
  CREATE DATABASE yunride_test CHARACTER SET utf8mb4;
  GRANT ALL ON yunride_test.* TO 'yunride_user'@'localhost';
  ```
  Without it they are skipped, not failed.
- Performance: `python seed_load.py`, `python measure_performance.py`, then `python seed_load.py --clean`.

## Diagram updates needed (do these by hand in draw.io)
- AD-01: move "Passenger has active ride?" to after "Confirm ride? [Yes]". Move the timeout branch to the System lane.
- SD-01: alt for message 12; message 15 return; `insertOffer` with `offered_at`; accept/reject update `ride_offers.response`.
- SD-02: `validateTransition` first; status update inside the transaction.
- AD-02: add "close pending offers" and note the fee is recorded only.
- AD-03: "Show reason" in the System lane; admin settles after 3 failures.
- ER: draw the 3 missing lines; widen the cut-off boxes.
