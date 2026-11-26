from state import StateManager, gift_points, parse_birth


def t(name, ok):
    print("OK  " if ok else "FAIL", name)


def kind(job):
    return job["kind"] if job else None


m = StateManager()
m.on_gift("a", "A", 1, 0)
t("1 hoa -> que", kind(m.on_comment("a", "A", "@15/08/1998", 5)) == "que")

m = StateManager()
m.on_comment("b", "B", "@01-02-2000", 0)
t("comment truoc, 1 hoa -> que", kind(m.on_gift("b", "B", 1, 5)) == "que")

m = StateManager()
m.on_gift("c", "C", 5, 0)
t("5 diem -> phong thuy", kind(m.on_comment("c", "C", "@5.5.1995", 5)) == "phongthuy")

m = StateManager()
m.on_gift("d", "D", 3, 0)
t("3 hoa -> que", kind(m.on_comment("d", "D", "@15/08/1998", 1)) == "que")
t("con 2 diem", m.users["d"]["points"] == 2)
t("lan 2 -> que", kind(m.on_comment("d", "D", "@15/08/1998", 2)) == "que")
t("lan 3 -> que", kind(m.on_comment("d", "D", "@15/08/1998", 3)) == "que")
t("het diem thi xoa", "d" not in m.users)

m = StateManager()
m.on_gift("e", "E", 7, 0)
t("7 diem -> phong thuy", kind(m.on_comment("e", "E", "@15/08/1998", 1)) == "phongthuy")
t("con 2 diem", m.users["e"]["points"] == 2)

m = StateManager()
m.on_gift("f", "F", 5, 0)
t("het han TTL", m.on_comment("f", "F", "@15/08/1998", 400) is None)

m = StateManager()
t("khong co hoa", m.on_comment("g", "G", "@15/08/1998", 0) is None)

t("ngay sai", parse_birth("@31/02/2000") is None)
t("nam cu", parse_birth("@01/01/1800") is None)
t("thieu @", parse_birth("15/08/1998") is None)
t("dau cach", parse_birth("@ 15 08 1998") == "15/08/1998")

t("rose x5", gift_points("Rose", 1, 5) == 5)
t("qua lon x1", gift_points("Big", 99, 1) == 5)
t("qua lon x2", gift_points("Big", 99, 2) == 10)
t("qua nho bo qua", gift_points("Heart Me", 1, 10) == 0)
