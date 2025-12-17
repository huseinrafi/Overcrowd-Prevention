
import time
import json
import random
from datetime import datetime
import redis
from backend.db import insert_log
import numpy as np

# =========================
# REDIS
# =========================
r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

# =========================
# VENUE PROFILES
# =========================
VENUES = [
    {"venue_id": "A101", "max_capacity": 120, "profile": "HOT"},
    {"venue_id": "A102", "max_capacity": 200, "profile": "HOT"},
    {"venue_id": "A103", "max_capacity": 300, "profile": "BUSY"},
    {"venue_id": "A104", "max_capacity": 80,  "profile": "QUIET"},
    {"venue_id": "A105", "max_capacity": 150, "profile": "QUIET"},
]

# =========================
# INITIAL COUNTS
# =========================
current_counts = {}
for v in VENUES:
    cap = v["max_capacity"]
    if v["profile"] == "HOT":
        current_counts[v["venue_id"]] = int(cap * 0.85)
    elif v["profile"] == "BUSY":
        current_counts[v["venue_id"]] = int(cap * 0.65)
    else:
        current_counts[v["venue_id"]] = int(cap * 0.35)

# =========================
# STATUS LOGIC
# =========================
def determine_status(count, max_cap):
    if count >= max_cap:
        return "CRITICAL"
    elif count >= int(max_cap * 0.75):
        return "WARNING"
    return "SAFE"

def choose_method(count):
    return "CSRNet" if count > 40 else "YOLOv8"

def generate_confidence():
    return round(random.uniform(0.85, 0.99), 2)

# =========================
# MAIN LOOP
# =========================
print("Starting producer demo... CTRL+C to stop")

while True:
    for v in VENUES:
        vid = v["venue_id"]
        cap = v["max_capacity"]
        profile = v["profile"]

        current = current_counts[vid]

        # =========================
        # CROWD DYNAMICS PER PROFILE
        # =========================
        if profile == "HOT":
            inflow = random.randint(8, 16)
            outflow = random.randint(0, 3)

        elif profile == "BUSY":
            inflow = random.randint(4, 8)
            outflow = random.randint(2, 5)

        else:  # QUIET
            inflow = random.randint(1, 4)
            outflow = random.randint(3, 7)

        noise = np.random.normal(0, 0.8)

        new_count = int(current + inflow - outflow + noise)

        # =========================
        # SATURATION EFFECT
        # =========================
        if new_count >= int(cap * 0.85):
            new_count += random.choice([0, 1])
        if new_count >= cap:
            new_count -= random.choice([0, 1])

        # =========================
        # HARD BOUNDS
        # =========================
        if profile == "HOT":
            new_count = max(int(cap * 0.85), min(new_count, int(cap * 1.1)))
        elif profile == "BUSY":
            new_count = max(int(cap * 0.65), min(new_count, int(cap * 0.9)))
        else:
            new_count = max(int(cap * 0.25), min(new_count, int(cap * 0.6)))

        current_counts[vid] = new_count

        status = determine_status(new_count, cap)
        method = choose_method(new_count)
        confidence = generate_confidence()

        event_time = datetime.utcnow().isoformat()

        payload = {
            "venue_id": vid,
            "event_time": event_time,
            "count": new_count,
            "status": status,
            "max_capacity": cap,
            "method": method,
            "confidence": confidence
        }

        r.set(f"venue:{vid}", json.dumps(payload))

        insert_log(
            event_time,
            vid,
            new_count,
            status,
            cap,
            method,
            confidence
        )

        print(f"[{vid}] {profile} | count={new_count} | status={status}")

    time.sleep(2)

