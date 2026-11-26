import hashlib
from datetime import date

from textsafe import safe_nick

STARTS = [
    (1, 20, "Bảo Bình"), (2, 19, "Song Ngư"), (3, 21, "Bạch Dương"),
    (4, 20, "Kim Ngưu"), (5, 21, "Song Tử"), (6, 21, "Cự Giải"),
    (7, 23, "Sư Tử"), (8, 23, "Xử Nữ"), (9, 23, "Thiên Bình"),
    (10, 23, "Bọ Cạp"), (11, 22, "Nhân Mã"), (12, 22, "Ma Kết"),
]

TRAIT = {
    "Bảo Bình": "Tính bạn độc lập, đầu óc lúc nào cũng nảy số ý tưởng mới, không thích dựa dẫm ai, đúng nhận sai cãi cho cô!",
    "Song Ngư": "Bạn sống cực có tâm, cực có đức nhưng hay suy nghĩ nên dễ khổ về tâm, trả lời tôi cái, đúng chưa ạ?",
    "Bạch Dương": "Bạn nhiệt huyết, dám nghĩ dám làm, công kia việc nọ tay to việc lớn cái gì cũng đến tay, đúng nhận sai cãi giúp cô!",
    "Kim Ngưu": "Bạn vững vàng, thực tế, bàn tay này là bàn tay làm ăn giữ của cực chắc, đúng hay sai?",
    "Song Tử": "Bạn ăn nói khéo léo, xoay xở cực nhanh, ra ngoài rất có duyên buôn bán và lộc kinh doanh nhé!",
    "Cự Giải": "Bạn nặng tình nặng nghĩa, hay lo toan cho gia đình, nhiều khi chịu thiệt về mình mà chẳng kêu ca, đúng nhận sai cãi cho cô!",
    "Sư Tử": "Bạn có khí chất tự tin, đi đâu cũng tỏa sáng, số làm chủ hoặc đứng đầu mới hợp, đừng cãi với cô làm gì cho tốn thời gian!",
    "Xử Nữ": "Bạn cẩn thận, chu toàn từng li từng tí, việc vào tay bạn là gọn gàng sạch đẹp, đúng nhận sai cãi nào!",
    "Thiên Bình": "Bạn khéo đối nhân xử thế, được nhiều người quý mến, nhưng đôi lúc hay lưỡng lự trước ngã rẽ, đúng chưa ạ?",
    "Bọ Cạp": "Bạn sâu sắc, bản lĩnh thép, từng tự hai bàn tay trắng vượt khó vươn lên chứ không dễ khuất phục đâu nhé!",
    "Nhân Mã": "Số bạn hợp đi đây đi đó, phải xa nhà lập nghiệp mới phát tài phát lộc được, trả lời tôi cái, đúng hay sai?",
    "Ma Kết": "Bạn cực kỳ kỷ luật và bền bỉ, không nhờ nội ngoại đôi bên vẫn tự tay làm nên cơ đồ, đúng nhận sai cãi giúp cô!",
}

LIFE = {
    1: "số bạn sinh ra để tự đứng trên đôi chân mình, dẫn đầu và mở đường, không chịu làm cái bóng của ai",
    2: "bạn có duyên kết nối, biết lắng nghe, làm ăn có quý nhân hoặc bạn đồng hành trợ lực",
    3: "bạn có lộc ăn nói, sáng tạo và giao tiếp, càng cởi mở thì lộc kinh doanh càng tới",
    4: "bạn đi lên từ hai bàn tay trắng, xây nền móng chắc chắn từng bước một bằng chính mồ hôi công sức của mình",
    5: "số bạn năng động, hợp bươn chải xa nhà hoặc đổi mới công việc thì mới bứt phá mạnh",
    6: "bạn sống hết lòng vì gia đình và người thân, cái gì nặng nhất cũng gánh hết về phần mình",
    7: "bạn sâu sắc, trực giác rất nhạy, nhìn thấu chuyện đời nhưng hay giữ tâm sự trong lòng",
    8: "bạn có căn lộc kinh doanh, đầu óc tính toán làm ăn rất nhạy, càng rèn bản lĩnh càng phát",
    9: "bạn cực tử tế, cực có đức, hay giúp đỡ người khác nên sau này phúc đức tự quay về",
}

OPEN = [
    "Bổ quả cau này này, lá số của {nick} lộ rõ lắm nhé.",
    "Bổ quả cau này ra cho {nick}, đúng nhận sai cãi giúp cô nào!",
    "Nào, {nick} ngồi ngay ngắn nghe cô bổ cau xem quẻ cho nhé.",
]

LIGHT = [
    "Quả cau này báo hiệu sắp tới có lộc nhỏ từ người quen hoặc khách hàng cũ mang lại, đúng nhận sai cãi cho cô!",
    "Bổ cau thấy cung công việc sáng rực, sắp có tin vui hoặc cơ hội làm ăn mới gõ cửa đấy nhé!",
    "Lá số hôm nay nhắc bạn giữ cái đầu thật tỉnh, bình tâm xử lý là mọi khúc mắc tự khắc gỡ xong.",
    "Hôm nay bạn có duyên gặp cuộc trò chuyện mở ra hướng đi mới rất đáng cân nhắc, một câu thôi ạ, sẵn sàng chưa?",
    "Thành quả hôm nay hoàn toàn từ chính sức lực bạn bỏ ra chứ chẳng nhờ ai được nổi cái vảy móng tay, rất đáng tự hào!",
]

ADVICE = [
    "Cô dặn một câu thôi ạ: việc lớn cứ chậm lại một nhịp mà tính cho kỹ, chớ nóng vội.",
    "Lời khuyên cho bạn: bớt ôm đồm việc thiên hạ lại, dành thời gian nghỉ ngơi và chăm bản thân nữa nhé.",
    "Đừng ngại bắt đầu điều bạn đã ấp ủ bấy lâu nay, mạnh dạn làm tới đi nào!",
    "Giữ tinh thần phơi phới lên, khó mấy rồi cũng qua, cô đồng kéo viu chúc bạn tám ba tám sáu nhé.",
    "Hãy lắng nghe trực giác của mình nhiều hơn, câu trả lời thật ra nằm sẵn trong lòng bạn rồi.",
]

WISH = [
    "Chúc {nick} sức khỏe, bình an, công việc tám ba tám sáu nhé.",
    "Chúc {nick} lộc kinh doanh ngập tràn, mãi đỉnh mãi đỉnh luôn!",
]

CLOSE = "Quẻ bổ cau giải trí cho vui thôi nhé, đúng nhận sai cãi chứ mọi sự vẫn do lý trí bản thân mình quyết định."

CAN = ["Canh", "Tân", "Nhâm", "Quý", "Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ"]
CHI = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]
ANIMAL = ["Chuột", "Trâu", "Hổ", "Mèo", "Rồng", "Rắn", "Ngựa", "Dê", "Khỉ", "Gà", "Chó", "Heo"]
CAN_V = {"Giáp": 1, "Ất": 1, "Bính": 2, "Đinh": 2, "Mậu": 3,
         "Kỷ": 3, "Canh": 4, "Tân": 4, "Nhâm": 5, "Quý": 5}
CHI_V = {"Tý": 0, "Sửu": 0, "Ngọ": 0, "Mùi": 0, "Dần": 1, "Mão": 1,
         "Thân": 1, "Dậu": 1, "Thìn": 2, "Tỵ": 2, "Tuất": 2, "Hợi": 2}
MENH_NAMES = {1: "Kim", 2: "Thủy", 3: "Hỏa", 4: "Thổ", 5: "Mộc"}

MENH = {
    "Kim": ("Người mệnh Kim quyết đoán, thẳng thắn, trọng chữ tín, đừng ai cãi với bạn làm gì cho tốn thời gian ra!",
            "trắng, xám và vàng nâu", "Tây hoặc Tây Bắc", "4 và 9"),
    "Mộc": ("Người mệnh Mộc cực có đức, cực có tâm, nhân hậu và lúc nào cũng muốn vươn lên học hỏi.",
            "xanh lá và xanh dương", "Đông hoặc Đông Nam", "1, 3 và 4"),
    "Thủy": ("Người mệnh Thủy đầu óc linh hoạt, khéo thích nghi, rất có duyên làm ăn và lộc kinh doanh đấy nhé!",
             "xanh dương, đen và trắng", "Bắc", "1, 6 và 7"),
    "Hỏa": ("Người mệnh Hỏa nhiệt huyết, máu lửa, tay to việc lớn cái gì cũng xông pha gánh vác.",
            "đỏ, cam, hồng và xanh lá", "Nam", "3, 4 và 9"),
    "Thổ": ("Người mệnh Thổ điềm đạm, chắc chắn, từng hai bàn tay trắng gây dựng cơ đồ cực kỳ đáng tin cậy.",
            "vàng, nâu và cam", "Tây Nam hoặc Đông Bắc", "2, 5, 8 và 9"),
}

ADVICE_PT = [
    "Góc làm việc nhớ dọn cho gọn gàng sạch sẽ để đón lộc kinh doanh vào nhà nhé.",
    "Thêm chút cây xanh hoặc ánh sáng tự nhiên vào bàn làm việc là tinh thần sáng suốt ngay.",
    "Giữ không gian sống thoáng đãng, buông bớt chuyện cũ để hút thêm vận may tám ba tám sáu nhé.",
    "Sắp xếp lại bàn ghế hướng thoáng mát, làm việc tập trung thì tiền tài tự khắc ở lại.",
]


def zodiac(d, m):
    sign = "Ma Kết"
    for mm, dd, name in STARTS:
        if (m, d) >= (mm, dd):
            sign = name
    return sign


def life_path(d, m, y):
    n = sum(int(c) for c in "%d%d%d" % (d, m, y))
    while n > 9:
        n = sum(int(c) for c in str(n))
    return n


def can_chi(y):
    can = CAN[y % 10]
    i = (y - 4) % 12
    v = CAN_V[can] + CHI_V[CHI[i]]
    if v > 5:
        v -= 5
    return can, CHI[i], ANIMAL[i], MENH_NAMES[v]


def pick(items, h, shift):
    return items[(h >> shift) % len(items)]


def make_que(nick, birth, today):
    d, m, y = map(int, birth.split("/"))
    h = int(hashlib.md5((birth + today).encode()).hexdigest(), 16)
    sign = zodiac(d, m)
    n = life_path(d, m, y)
    parts = [
        pick(OPEN, h, 0).format(nick=nick),
        "Sinh ngày %d tháng %d năm %d, cung %s." % (d, m, y, sign),
        TRAIT[sign],
        "Con số chủ đạo là %d, cho thấy %s." % (n, LIFE[n]),
        pick(LIGHT, h, 8),
        pick(ADVICE, h, 16),
        pick(WISH, h, 24).format(nick=nick),
        CLOSE,
    ]
    return " ".join(parts)


def make_phongthuy(nick, birth, today):
    d, m, y = map(int, birth.split("/"))
    h = int(hashlib.md5((birth + today + "pt").encode()).hexdigest(), 16)
    can, chi, animal, menh = can_chi(y)
    trait, color, direction, nums = MENH[menh]
    parts = [
        "Bổ quả cau này ra xem phong thủy can chi cho %s nhé, đúng nhận sai cãi cho cô!" % nick,
        "Tuổi %s %s, năm sinh %d, con giáp là %s, thuộc mệnh %s." % (can, chi, y, animal, menh),
        trait,
        "Màu hợp bản mệnh là %s. Hướng thuận lợi là hướng %s, con số may mắn là %s." % (color, direction, nums),
        pick(ADVICE_PT, h, 0),
        pick(WISH, h, 8).format(nick=nick),
        CLOSE,
    ]
    return " ".join(parts)


def make_fortune(nick, birth, kind="que", today=None):
    nick = safe_nick(nick)
    today = today or date.today().isoformat()
    if kind == "phongthuy":
        return make_phongthuy(nick, birth, today)
    return make_que(nick, birth, today)


def make_shoutout(nick, roses=10):
    nick = safe_nick(nick, limit=26)
    return (
        f"Cảm ơn {nick} đã tặng {roses} bông hoa hồng nhé! "
        f"Cô đồng ma phi a in tơ nét, bà trùm kéo viu số hai Việt Nam "
        f"chúc {nick} sức khỏe, chúc {nick} bình an, chúc công việc của {nick} gặp nhiều may mắn, "
        f"tám ba tám sáu {nick} nhé. {nick} mãi đỉnh mãi đỉnh luôn!"
    )


if __name__ == "__main__":
    for b in ("15/08/1998", "01/01/2000", "22/12/1985"):
        for k in ("que", "phongthuy"):
            t = make_fortune("An", b, k)
            print(k, "-", t)
            print(len(t.split()), "tu\n")
    print("reoten -", make_shoutout("Minh Anh"))
