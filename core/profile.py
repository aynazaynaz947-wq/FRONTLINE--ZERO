"""Local player progression."""
import datetime, json, os

GOAL = 20  # daily mission: eliminations

KEYS = ("xp", "wins", "losses", "kills", "deaths", "day", "today")

def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return {k: max(0, int(d.get(k, 0))) for k in KEYS}
    except (OSError, ValueError, TypeError, AttributeError):
        return dict.fromkeys(KEYS, 0)

def record(path, kills, deaths, won):
    """won: True, False or None (draw)."""
    d = load(path)
    day = datetime.date.today().toordinal()
    if d["day"] != day:
        d["day"], d["today"] = day, 0
    if d["today"] < GOAL <= d["today"]+kills:
        d["xp"] += 300
    d["today"] += kills
    d["kills"] += kills; d["deaths"] += deaths
    d["xp"] += 50 + kills*50 + (200 if won else 0)
    if won is not None:
        d["wins" if won else "losses"] += 1
    with open(path+".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(path+".tmp", path)

def level(d):
    return 1 + d["xp"]//500

def rank(d):
    return min(4, (level(d)-1)//3)

def daily(d):
    return min(GOAL, d["today"]) if d["day"] == datetime.date.today().toordinal() else 0

def achievements(d):
    return sum((d["kills"] >= 1, d["kills"] >= 100, d["wins"] >= 10))
