"""Measures NFR-01, NFR-02 and NFR-03 and prints PASS/FAIL.
Run seed_load.py first:   python seed_load.py   then   python measure_performance.py"""
import time
from app import create_app
from app.db import fetch_one, fetch_all, transaction
from app.services.fare import estimate_fare
from app.services.matching import find_candidates
from app.services.ride_service import get_history

app = create_app()


def timed(fn, repeats=5):
    best = []
    for _ in range(repeats):
        t = time.perf_counter()
        fn()
        best.append(time.perf_counter() - t)
    return max(best)                                    # worst of the runs


with app.app_context():
    south = {"lat": 24.8886, "lng": 102.8606}
    airport = {"lat": 25.1019, "lng": 102.9292}

    t1 = timed(lambda: estimate_fare(south, airport))
    print(f"NFR-01 fare estimate     : {t1*1000:7.1f} ms (limit 2000 ms)  {'PASS' if t1 <= 2 else 'FAIL'}")

    online = fetch_one("SELECT COUNT(*) AS n FROM drivers WHERE driver_status='ONLINE_AVAILABLE'")["n"]

    def matching():
        with transaction() as cur:
            find_candidates(cur, 0, south["lat"], south["lng"])
    t2 = timed(matching)
    print(f"NFR-02 matching          : {t2*1000:7.1f} ms with {online} online drivers (limit 3000 ms)  "
          f"{'PASS' if t2 <= 3 else 'FAIL'}")

    pid = fetch_one("SELECT id FROM users WHERE phone='18899999999'")
    if pid:
        n = fetch_one("SELECT COUNT(*) AS n FROM rides WHERE passenger_id=%s", (pid["id"],))["n"]
        t3 = timed(lambda: get_history(pid["id"]))
        print(f"NFR-03 ride history      : {t3*1000:7.1f} ms with {n} rides (limit 3000 ms)  "
              f"{'PASS' if t3 <= 3 else 'FAIL'}")
    else:
        print("NFR-03: run seed_load.py first.")
