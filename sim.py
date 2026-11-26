from types import SimpleNamespace as NS

import ingest


def user(uid, nick):
    return NS(id=uid, unique_id=nick.lower(), nickname=nick)


def gift(u, name, count, diamonds=1, streaking=False, streakable=True):
    g = NS(name=name, streakable=streakable, diamond_count=diamonds)
    ev = NS(user=u, gift=g, streaking=streaking, repeat_count=count)
    return ingest.process_gift(ev)


def cmt(u, text):
    return ingest.process_comment(NS(user=u, comment=text))


jobs = []


def run(r):
    if r:
        jobs.append((r["nick"], r["kind"]))


An = user(1, "An")
Binh = user(2, "Binh")
Chi = user(3, "Chi")
Dung = user(4, "Dung")
Em = user(5, "Em")
Phuc = user(6, "Phuc")

print("--- An: streak 1..4 dang chay, ket thuc 5, roi comment")
for n in (1, 2, 3, 4):
    run(gift(An, "Rose", n, streaking=True))
run(gift(An, "Rose", 5))
run(cmt(An, "@15/08/1998"))

print("--- Binh: 1 hoa + comment")
run(gift(Binh, "Rose", 1))
run(cmt(Binh, "@01-02-2000"))

print("--- Chi: qua lon 99 xu + comment")
run(gift(Chi, "Big Gift", 1, diamonds=99, streakable=False))
run(cmt(Chi, "@10/10/1990"))

print("--- Dung: comment truoc, roi 1 hoa")
run(cmt(Dung, "@12/12/2001"))
run(gift(Dung, "Rose", 1))

print("--- Em: qua nho khac + comment")
run(gift(Em, "Heart Me", 10))
run(cmt(Em, "@20/03/1999"))

print("--- Phuc: 3 hoa + comment")
run(gift(Phuc, "Rose", 3))
run(cmt(Phuc, "@07/07/1997"))

expected = [("An", "phongthuy"), ("Binh", "que"), ("Chi", "phongthuy"),
            ("Dung", "que"), ("Phuc", "que")]
print()
print("Job nhan duoc:", jobs)
print("DUNG" if jobs == expected else "SAI")
