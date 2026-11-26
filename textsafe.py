import re
import unicodedata

BLOCKED = [
    "dm", "dmm", "dcm", "dcmm", "vcl", "vl", "cc", "cl", "dit", "dit me",
    "lon", "cac", "buoi", "du ma", "dm may", "con di", "me may",
    "giet", "chet", "tu sat", "sex", "xxx", "porn", "ma tuy",
    "co bac", "danh bac", "ca do", "lua dao", "hitler", "nazi",
]


def norm(s):
    s = s.lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def is_blocked(text):
    t = norm(text)
    padded = " " + t + " "
    squashed = t.replace(" ", "")
    for w in BLOCKED:
        flat = w.replace(" ", "")
        if len(flat) >= 4 and flat in squashed:
            return True
        if " " + w + " " in padded:
            return True
    return False


def safe_nick(nick, limit=20):
    chars = [c if (c.isalnum() or c == " ") else " " for c in nick]
    clean = " ".join("".join(chars).split())[:limit].strip()
    if len(clean) < 2 or is_blocked(clean):
        return "bạn"
    return clean
