import re
from datetime import date

TTL = 300
BIG_MIN = 5
BIG_POINTS = 5
PT_COST = 5
SHOUTOUT_ROSES = 10
ROSES = {"rose", "hoa hồng"}
DATE_RE = re.compile(r"@\s*(\d{1,2})\s*[/\-. ]\s*(\d{1,2})\s*[/\-. ]\s*(\d{4})")


def parse_birth(text):
    m = DATE_RE.search(text)
    if not m:
        return None
    d, mo, y = map(int, m.groups())
    try:
        date(y, mo, d)
    except ValueError:
        return None
    if not 1930 <= y <= date.today().year - 5:
        return None
    return "%02d/%02d/%04d" % (d, mo, y)


def is_rose(name):
    return (name or "").strip().lower() in ROSES


def gift_points(name, diamonds, count):
    if is_rose(name):
        return count
    if diamonds >= BIG_MIN:
        return BIG_POINTS * count
    return 0


class StateManager:
    def __init__(self, ttl=TTL):
        self.ttl = ttl
        self.users = {}
        self.rose_counts = {}

    def purge(self, now):
        old = [u for u, s in self.users.items() if now - s["seen"] > self.ttl]
        for u in old:
            del self.users[u]
        old_r = [u for u, r in self.rose_counts.items() if now - r["seen"] > self.ttl]
        for u in old_r:
            del self.rose_counts[u]

    def get(self, uid, nick, now):
        s = self.users.setdefault(
            uid, {"nick": nick, "points": 0, "birth": None, "seen": now})
        s["nick"] = nick
        s["seen"] = now
        return s

    def check(self, uid):
        s = self.users[uid]
        if not s["birth"] or s["points"] < 1:
            return None
        if s["points"] >= PT_COST:
            kind = "phongthuy"
            s["points"] -= PT_COST
        else:
            kind = "que"
            s["points"] -= 1
        job = {"user_id": uid, "nick": s["nick"], "birth": s["birth"], "kind": kind}
        s["birth"] = None
        if s["points"] == 0:
            del self.users[uid]
        return job

    def on_gift(self, uid, nick, points, now):
        self.purge(now)
        s = self.get(uid, nick, now)
        s["points"] += points
        return self.check(uid)

    def add_roses(self, uid, nick, count, now):
        self.purge(now)
        r = self.rose_counts.setdefault(uid, {"nick": nick, "count": 0, "seen": now})
        r["nick"] = nick
        r["seen"] = now
        r["count"] += count
        shoutouts = r["count"] // SHOUTOUT_ROSES
        r["count"] %= SHOUTOUT_ROSES
        if r["count"] == 0:
            del self.rose_counts[uid]
        return shoutouts

    def on_comment(self, uid, nick, text, now):
        self.purge(now)
        birth = parse_birth(text)
        if not birth:
            return None
        self.get(uid, nick, now)["birth"] = birth
        return self.check(uid)
