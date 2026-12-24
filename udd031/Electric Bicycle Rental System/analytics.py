"""Read-only queries behind the dashboard.

They are kept out of app.py so that every number on the dashboard points to one
small SQL statement.
"""

from datetime import datetime, timedelta

import db


def week_series(days=7):
    """Rides and revenue for each of the last `days` days, oldest first."""
    rows = db.query("""
        SELECT substr(start_time, 1, 10) AS day,
               COUNT(*)                  AS rides,
               COALESCE(SUM(fee), 0)     AS revenue
        FROM rentals
        GROUP BY day
    """)
    totals = {row["day"]: row for row in rows}

    series = []
    for days_ago in range(days - 1, -1, -1):
        day = datetime.now().date() - timedelta(days=days_ago)
        key = day.strftime("%Y-%m-%d")
        row = totals.get(key)
        series.append({
            "date": key,
            "label": day.strftime("%a")[:2],
            "rides": row["rides"] if row else 0,
            "revenue": row["revenue"] if row else 0,
        })

    # a bar is as tall as its day is busy, against the busiest day of the week
    tallest = max((day["rides"] for day in series), default=0)
    for day in series:
        day["height"] = round(100 * day["rides"] / tallest) if tallest else 0

    return series


def fleet_summary():
    """How many bicycles are available, in use or under maintenance."""
    counts = {"available": 0, "in_use": 0, "maintenance": 0}
    for row in db.query("SELECT status, COUNT(*) AS n FROM bikes GROUP BY status"):
        counts[row["status"]] = row["n"]

    total = sum(counts.values())
    segments = []
    offset = 0
    for name, count in counts.items():
        share = round(100 * count / total) if total else 0
        segments.append({"name": name, "count": count, "share": share, "offset": offset})
        offset -= share          # the next segment starts where this one ends

    return {"total": total, "counts": counts, "segments": segments}


def station_occupancy():
    """How full each station is, fullest first."""
    rows = db.query("""
        SELECT s.id, s.name, s.capacity,
               (SELECT COUNT(*) FROM bikes b
                 WHERE b.station_id = s.id AND b.status = 'available') AS available
        FROM stations s
        ORDER BY s.id
    """)

    stations = []
    for row in rows:
        capacity = row["capacity"] or 1
        stations.append({
            "name": row["name"],
            "available": row["available"],
            "capacity": row["capacity"],
            "percent": min(100, round(100 * row["available"] / capacity)),
        })

    stations.sort(key=lambda station: station["percent"], reverse=True)
    return stations


def attention_bikes(limit=5):
    """Bicycles an administrator should look at: flat batteries or repairs."""
    return db.query("""
        SELECT code, battery, status
        FROM bikes
        WHERE status = 'maintenance' OR battery < 25
        ORDER BY battery
        LIMIT ?
    """, (limit,))


def sparkline(values, width=112, height=30, pad=3):
    """Turn a list of numbers into the point list of an SVG polyline."""
    if not values:
        return ""

    highest = max(values) or 1
    step = (width - pad * 2) / max(1, len(values) - 1)
    points = []
    for index, value in enumerate(values):
        x = round(pad + index * step, 1)
        y = round(height - pad - (value / highest) * (height - pad * 2), 1)
        points.append("%s,%s" % (x, y))
    return " ".join(points)
