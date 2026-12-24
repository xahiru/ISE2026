# YunRide - Ride-Hailing Prototype (Kunming)

Final project for Introduction to Software Engineering (Yunnan University, 2026).
Stack: Python, Flask, MySQL. GPS and payment are simulated.

## Setup
1. Install Python 3.10+ and MySQL 8.
2. In MySQL create the database and user:
   ```sql
   CREATE DATABASE yunride CHARACTER SET utf8mb4;
   CREATE USER 'yunride_user'@'localhost' IDENTIFIED BY 'your_password';
   GRANT ALL ON yunride.* TO 'yunride_user'@'localhost';
   ```
3. Create the tables: run `sql/schema.sql`, then `sql/seed.sql`.
4. Create a virtual environment and install packages:
   ```
   python -m venv venv
   venv\Scripts\activate          (Windows)   |   source venv/bin/activate  (macOS/Linux)
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and fill in your values.
6. Create demo users: `python seed_users.py`
7. Run tests: `python -m pytest tests -v`
8. Start the app: `python run.py` then open http://127.0.0.1:5000

## Demo accounts
| Role | Phone | Password |
|---|---|---|
| Admin | 19900000000 | Admin@2026 |
| Passenger | 19900000001 | Pass@2026 |
| Driver (approved) | 19900000011 | Drive@2026 |

## Optional: test database and extras
```sql
CREATE DATABASE yunride_test CHARACTER SET utf8mb4;
GRANT ALL ON yunride_test.* TO 'yunride_user'@'localhost';
```
Performance data: `python seed_load.py`, `python measure_performance.py`, `python seed_load.py --clean`.
Demo walk-through: `docs/DEMO_SCRIPT.md`. Step-by-step explanation: `docs/CODE_GUIDE.md`.

## Progress
- [x] Step 1: database schema and seed data
- [x] Step 2: config, login, registration, roles
- [x] Step 3: fare estimate (map_service, fare)
- [x] Step 4: ride request and nearest-driver matching
- [x] Step 5: driver online/offline, accept/reject, 20 s timeout
- [x] Step 6: trip start and complete (transaction)
- [x] Step 7: cancel ride with fee rule
- [x] Step 8: simulated payment, retries, no double charge
- [x] Step 9: rating, history, earnings
- [x] Step 10: administrator features
- [x] Step 11: simulated tracking
