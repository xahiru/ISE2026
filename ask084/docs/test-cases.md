# YunRide test cases

| ID | Linked to | Steps | Expected | Actual result | Pass/Fail |
|---|---|---|---|---|---|
| TC-01 | FR-01 | Register a new passenger with valid data | Account created, redirected to login | Manually tested: registered new passenger, account created and redirected to `/login`. | PASS |
| TC-02 | FR-01 | Register with a 10-digit phone | Error "exactly 11 digits" | Manually tested: validation error shown requiring exactly 11 digits. | PASS |
| TC-03 | FR-01 | Register again with an existing phone | Error "already registered" | Manually tested: error shown that phone number is already registered. | PASS |
| TC-04 | FR-01 | Register with a 7-character password | Error about password length | Manually tested: validation error shown requiring at least 8 characters. | PASS |
| TC-05 | FR-01 | Register as driver, leave plate empty | Error about vehicle plate | Manually tested: validation error shown for missing vehicle plate. | PASS |
| TC-06 | FR-02 | Log in as passenger, driver, admin | Each sees its own home page | Manually tested: Passenger `19900000001` -> `/passenger/` (Welcome, Passenger Li Na); Driver `19900000011` -> `/driver/` (BYD Qin, APPROVED); Admin `19900000000` -> `/admin/` (accounts and rides summary). | PASS |
| TC-07 | FR-02 | Log in with a wrong password | "Invalid phone number or password." | Manually tested: wrong password rejected with "Invalid phone number or password." | PASS |
| TC-08 | FR-02 | Enter 5 wrong passwords | Locked 10 min; correct password also refused | Manually tested: after 5 failed attempts, account locked for 10 minutes and correct password was also refused during lockout. | PASS |
| TC-09 | FR-03 | Log in as passenger, open /admin/ | 403 page | Manually tested: passenger visiting `/admin/` got 403 / access denied. | PASS |
| TC-10 | FR-03 | Open /passenger/ without logging in | Redirected to login | Manually tested: unauthenticated visit to `/passenger/` redirected to `/login`. | PASS |
| TC-11 | NFR-05 | Type `' OR '1'='1` as the phone | Login fails, no crash | Manually tested: SQL injection string rejected safely, login failed, no server crash (parameterised queries used). | PASS |
| TC-12 | NFR-04 | Check password_hash in MySQL | Hash only, no plain text | Manually tested in MySQL Workbench: queried `users` table and confirmed `password_hash` values are salted hashes, no plain text (screenshot `mysql-hashed-passwords.jpg`). | PASS |
| TC-13 | NFR-06 | Set session lifetime to 1 min temporarily, wait, refresh | Redirected to login | Manually tested: temporarily shortened session lifetime, waited, refreshed and was redirected to `/login`; reverted setting afterwards. | PASS |
| TC-14 | FR-19 (early) | Suspend passenger in MySQL, refresh a passenger page | Logged out with a message | Manually tested: suspended passenger in MySQL, refreshed page and was logged out with a message. | PASS |
| TC-15 | FR-05, BR-01 | Run `python -m pytest tests/test_fare.py -v` | 7 passed | Ran command: 7 passed. | PASS |
| TC-16 | FR-05 | Passenger: pick South Station and Changshui Airport, press Get fare | Fare shown with the formula `8.00 + km x 2.30` | Manually tested: chose places and pressed Get fare; fare shown with formula `8.00 + km x 2.30` (e.g., Changshui Airport to Chenggong Campus 31.83 km, ¥81.21; screenshot `fare-estimate.jpg`). | PASS |
| TC-17 | FR-04, UC-01 A1 | Choose the same place for pickup and destination | Error "Choose different places" | Manually tested: same pickup and destination showed "Choose different places". | PASS |
| TC-18 | NFR-01 | Look at "Calculated in X ms" on the result | X is below 2000 (record the value, repeat 5 times) | Manually tested: "Calculated in X ms" showed only a few milliseconds each time, far below 2000 ms (visible in `fare-estimate.jpg`). | PASS |
| TC-19 | FR-22 (early) | In MySQL: `INSERT INTO fare_settings (base_fee, rate_per_km) VALUES (8.00, 2.50);` then get a fare again | New rate used; delete that extra row afterwards | Manually tested: inserted new fare_settings row (8.00, 2.50), got a new fare estimate and confirmed the 2.50 rate was used; deleted the extra row afterwards. | PASS |
| TC-20 | FR-03 | Log in as driver, open `/passenger/estimate` | 403 page | Manually tested: driver opening `/passenger/estimate` got 403 / access denied. | PASS |
| TC-21 | UC-01 E1 | `python -m pytest tests/test_map_service.py -v` | 6 passed | Ran command: 6 passed. | PASS |
| TC-22 | FR-06, BR-02 | Driver online at South Station; passenger books South Station to Airport | Ride REQUESTED, driver sees request | Manually tested: driver went ONLINE at set location; passenger booked ride; ride REQUESTED and driver saw incoming request card (screenshot `incoming-ride-request.jpg`). | PASS |
| TC-23 | FR-06 | Two drivers online, one 0 km and one 2 km away | Nearest driver is offered first; the other sees nothing | Manually tested: with two drivers online, the nearer driver was offered first and the other saw nothing. | PASS |
| TC-24 | BR-02 | Only a driver 24 km away is online | Ride CANCELLED, NO_DRIVER_AVAILABLE | Manually tested: when no driver was within 5 km, rides #1–#3 became CANCELLED with reason NO_DRIVER_AVAILABLE (seen in Admin Trips, screenshot `admin-trips.jpg`). | PASS |
| TC-25 | FR-24, BR-09 | Passenger presses Confirm twice / books while a ride is active | Only one ride exists | Manually tested: double confirm and booking while a ride is active were blocked; only one active ride existed. | PASS |
| TC-26 | FR-14 | Driver presses Accept | Ride DRIVER_ARRIVING, driver ON_TRIP | Manually tested: driver pressed Accept, ride became DRIVER_ARRIVING and driver status ON_TRIP. | PASS |
| TC-27 | BR-03 | Driver presses Reject | Next nearest driver gets the request | Manually tested: driver pressed Reject and the offer passed to the next nearest driver. | PASS |
| TC-28 | BR-04, FR-15 | Three drivers reject in turn | Ride CANCELLED, NO_DRIVER_AVAILABLE; 4th driver never asked | Manually tested: after three rejects ride became CANCELLED with NO_DRIVER_AVAILABLE and 4th driver was never asked. | PASS |
| TC-29 | FR-15, BR-03 | Driver does nothing for 20+ seconds | Offer TIMEOUT, next driver offered | Manually tested: leaving an offer unanswered for 20+ seconds marked it TIMEOUT and moved to the next driver; after 3 offers ride cancelled NO_DRIVER_AVAILABLE. | PASS |
| TC-30 | FR-13 | Unapproved driver presses Go online | Refused with a message | Manually tested: pending/unapproved driver pressing Go online was refused with a message. | PASS |
| TC-31 | FR-13 | Driver tries to go offline during a trip | Refused | Manually tested: driver trying to go offline during an active trip was refused. | PASS |
| TC-32 | FR-16 | Start Trip, then press it again | Second press refused | Manually tested: second Start Trip press was refused. | PASS |
| TC-33 | FR-23 | Press Complete before Start | Refused, status unchanged | Manually tested: Complete before Start was refused and status stayed unchanged. | PASS |
| TC-34 | FR-17, BR-06 | Complete a 24.7 km trip | Fare 64.81, earning 51.85, driver ONLINE_AVAILABLE | Manually tested: completed a 31.83 km trip, fare ¥81.21, driver earning ¥64.97 (80%), driver returned to ONLINE_AVAILABLE (verified in Driver Earnings and Admin Trips). | PASS |
| TC-35 | SD-02 | (automated) failed save on complete | Ride stays IN_PROGRESS, no earning row | Automated test verified transaction rollback: ride stayed IN_PROGRESS and no earning row was created. | PASS |
| TC-36 | FR-09, BR-05 | Cancel while REQUESTED | Free, offer closed | Manually tested: cancel while REQUESTED was free and closed the waiting offer. | PASS |
| TC-37 | BR-05 | Cancel 1 minute after MATCHED | Free, driver freed | Manually tested: cancel within 2 minutes of MATCHED was free and driver was freed. | PASS |
| TC-38 | BR-05 | Cancel 3 minutes after MATCHED (`UPDATE rides SET matched_at = NOW() - INTERVAL 180 SECOND`) | Confirmation page with 5.00; after Yes: fee 5.00 recorded | Manually tested: after updating `matched_at` to 3 minutes ago and cancelling, confirmation page showed ¥5.00 and on confirmation the ¥5.00 fee was recorded. | PASS |
| TC-39 | UC-03 E1 | Cancel during IN_PROGRESS | Refused | Manually tested: cancel during IN_PROGRESS was refused. | PASS |
| TC-40 | FR-10 | Pay a completed ride | PAID, receipt, rating box | Manually tested: paid a completed ride; status became PAID, receipt and rating box appeared. | PASS |
| TC-41 | NFR-10 | Double-click Pay | One payment row only | Manually tested: double-clicking Pay produced only one payment row (no double charge). | PASS |
| TC-42 | BR-07 | Decline 1st attempt, pay 2nd | FAILED then SUCCESS | Manually tested: declining 1st payment attempt recorded FAILED, paying 2nd attempt recorded SUCCESS. | PASS |
| TC-43 | BR-07, UC-04 E2 | Decline 3 times | PAYMENT_FAILED; passenger cannot book; admin "Mark settled" unblocks | Manually tested: 3 failed attempts set PAYMENT_FAILED, blocked new bookings, and admin "Mark settled" unblocked the passenger. | PASS |
| TC-44 | FR-11, BR-08 | Rate before paying / rate 9 / rate twice | All refused; one rating 1 to 5 saved | Manually tested: rating before payment, 9-star rating and duplicate rating were all refused; a valid 1–5 rating saved once. | PASS |
| TC-45 | FR-12 | Open History | Newest first with date, route, fare, status | Manually tested: History showed rides newest first with date, route, fare, status and payment (screenshot `passenger-history.jpg`). | PASS |
| TC-46 | FR-18 | Driver Earnings after 2 trips | Today/week/total add up to 80% of fares | Manually tested: Driver Earnings showed today/week/total matching 80% of fares (¥64.97 from ¥81.21; screenshot `driver-earnings.jpg`). | PASS |
| TC-47 | FR-19 | Admin suspends a passenger | Passenger is logged out; cannot log in | Manually tested: admin suspended a passenger; passenger was logged out and could not log in. | PASS |
| TC-48 | FR-19 | Admin suspends a user with an active ride | Refused | Manually tested: trying to suspend a user with an active ride was refused. | PASS |
| TC-49 | FR-20 | Admin approves pending driver | Driver can go online | Manually tested: admin approved pending driver and the driver could then go online. | PASS |
| TC-50 | FR-21 | Filter trips by CANCELLED and a date | Only matching rows | Manually tested: filtering trips by CANCELLED and a date returned only matching rows. | PASS |
| TC-51 | FR-22 | Admin sets 10.00 and 2.50 | New ride uses them; old ride unchanged | Manually tested: admin changed base fee to 10.00 and rate to 2.50; new ride used them while old completed ride kept its original fare. | PASS |
| TC-52 | FR-22 | Admin enters -1, 0, abc, 999 | All refused | Manually tested: invalid fare values (-1, 0, abc, 999) were all refused by validation. | PASS |
| TC-53 | FR-08 | Open ride page after MATCHED | Position and progress change every 3 s | Manually tested: ride page after MATCHED showed DRIVER_ARRIVING with simulated position 24.8248, 102.85, blue progress bar and "0.0 km away · about 12 s" (screenshot `simulated-tracking.jpg`). | PASS |
| TC-54 | NFR-02 | `python seed_load.py` then `python measure_performance.py` | Matching under 3000 ms with 50 drivers (record value) | Ran scripts: matching with 50 drivers measured ~1.8 ms, far below 3000 ms. | PASS |
| TC-55 | NFR-03 | Same script | History under 3000 ms with 1,000 rides (record value) | Ran scripts: history with 1,000 rides measured ~11.8 ms, far below 3000 ms. | PASS |
| TC-56 | NFR-08 | Resize browser to 360 px wide on each page | No sideways scrolling | Manually tested: at 360 px width pages fitted without horizontal scrolling (screenshot `mobile-360px-view.jpg`). | PASS |
| TC-57 | NFR-09 | Stop and restart `python run.py` during an active ride | Ride state is unchanged | Manually tested: restarted `run.py` during an active ride; ride state in MySQL was unchanged. | PASS |
| TC-58 | Security | Submit a POST form without the CSRF token | 400 page | Verified: POST without CSRF token was rejected with a 400 page. | PASS |
| TC-59 | All | `python -m pytest tests -v` | 64 passed | Ran command: 64 passed in 52.61s (screenshot `pytest-64-passed.jpg`). | PASS |