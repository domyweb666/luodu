"""
《小晴的小鴨》插圖產生器：用程式畫扁平風插圖，輸出 2551x1819（216x154mm @300dpi，含出血）。
用法：python 畫圖.py      → 輸出到 img/
之後若改用 AI 產圖，直接用同檔名覆蓋 img/ 裡的圖即可，book.json 不用動。
"""
import math
import os

from PIL import Image, ImageDraw

W, H = 2551, 1819          # 含出血、300 dpi
S = 2                      # 超取樣倍率（畫大再縮，邊緣才平滑）
FLOOR_Y = 1250             # 牆與地板交界
FEET_Y = 1290              # 角色腳底

SKIN = (255, 224, 199)
CHEEK = (255, 178, 165)
HAIR = (74, 52, 40)
DRESS = (126, 200, 227)
DRESS_DOT = (232, 246, 252)
DUCK = (255, 212, 59)
DUCK_WING = (245, 190, 20)
BEAK = (255, 140, 66)
INK = (40, 30, 30)
FLOOR = (247, 239, 224)
BASE = (232, 220, 200)
BUBBLE_LINE = (160, 210, 228)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")


class Canvas:
    def __init__(self, bg):
        self.im = Image.new("RGB", (W * S, H * S), bg)
        self.d = ImageDraw.Draw(self.im)

    def _p(self, pts):
        return [(x * S, y * S) for x, y in pts]

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=0):
        self.d.ellipse((S * (cx - rx), S * (cy - ry), S * (cx + rx), S * (cy + ry)),
                       fill=fill, outline=outline, width=int(width * S))

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=0):
        self.d.rectangle((S * x0, S * y0, S * x1, S * y1), fill=fill, outline=outline, width=int(width * S))

    def rrect(self, x0, y0, x1, y1, rad, fill, outline=None, width=0):
        self.d.rounded_rectangle((S * x0, S * y0, S * x1, S * y1), radius=int(rad * S),
                                 fill=fill, outline=outline, width=int(width * S))

    def poly(self, pts, fill, outline=None, width=0):
        self.d.polygon(self._p(pts), fill=fill, outline=outline, width=int(width * S) or 1)

    def line(self, pts, fill, width):
        self.d.line(self._p(pts), fill=fill, width=int(width * S))
        for x, y in pts:  # 圓角接頭
            self.ell(x, y, width / 2, width / 2, fill)

    def arc(self, box, start, end, fill, width):
        self.d.arc([v * S for v in box], start, end, fill=fill, width=int(width * S))

    def chord(self, box, start, end, fill):
        self.d.chord([v * S for v in box], start, end, fill=fill)

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        self.im.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, name), dpi=(300, 300))
        print("ok", name)


# ---------- 場景元件 ----------

def room(c, wall, floor=FLOOR):
    c.rect(0, 0, W, FLOOR_Y, wall)
    c.rect(0, FLOOR_Y, W, H, floor)
    c.rect(0, FLOOR_Y - 14, W, FLOOR_Y + 4, BASE)


def shadow(c, cx, w, y=FEET_Y):
    c.ell(cx, y + 4, w, 26, (234, 222, 202))


def window(c, x0, y0, x1, y1):
    c.rrect(x0 - 22, y0 - 22, x1 + 22, y1 + 22, 18, (255, 255, 255))
    c.rect(x0, y0, x1, y1, (196, 230, 244))
    c.ell(x1 - 110, y0 + 110, 60, 60, (255, 236, 160))   # 遠方的太陽
    c.ell(x0 + 120, y1 - 90, 90, 40, (255, 255, 255))     # 雲
    c.ell(x0 + 190, y1 - 110, 70, 45, (255, 255, 255))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    c.rect(mx - 10, y0, mx + 10, y1, (255, 255, 255))
    c.rect(x0, my - 10, x1, my + 10, (255, 255, 255))


def bubble(c, cx, cy, r):
    c.ell(cx, cy, r, r, (255, 255, 255), outline=BUBBLE_LINE, width=max(4, r * 0.08))
    c.ell(cx - r * 0.35, cy - r * 0.35, r * 0.18, r * 0.18, (220, 240, 248))


def duck(c, cx, cy, s, facing=1):
    f = facing
    c.poly([(cx - f * 0.75 * s, cy - 0.05 * s), (cx - f * 1.25 * s, cy - 0.7 * s), (cx - f * 0.45 * s, cy - 0.4 * s)], DUCK)
    c.ell(cx, cy, s, 0.62 * s, DUCK)
    c.ell(cx + f * 0.45 * s, cy - 0.68 * s, 0.48 * s, 0.48 * s, DUCK)
    c.ell(cx - f * 0.12 * s, cy - 0.02 * s, 0.46 * s, 0.27 * s, DUCK_WING)
    c.ell(cx + f * 0.98 * s, cy - 0.58 * s, 0.26 * s, 0.12 * s, BEAK)
    c.ell(cx + f * 0.6 * s, cy - 0.8 * s, 0.075 * s, 0.085 * s, INK)
    c.ell(cx + f * 0.62 * s, cy - 0.83 * s, 0.025 * s, 0.025 * s, (255, 255, 255))
    c.ell(cx + f * 0.55 * s, cy - 0.55 * s, 0.1 * s, 0.06 * s, (255, 170, 140))


def girl(c, cx, feet=FEET_Y, h=860, look=0, arms=("down", "down"), mouth="smile"):
    """畫小晴。回傳雙手中間點（拿東西用）。look: -1 看左、0 看前、1 看右。"""
    r = 0.2 * h
    hy = feet - h + r * 1.1
    dress_top = hy + 0.85 * r
    dress_bot = feet - 0.2 * h
    sy = dress_top + 0.28 * r
    shadow(c, cx, 1.1 * r, feet)

    # 腿與腳
    lw = 0.26 * r
    for sx in (-1, 1):
        lx = cx + sx * 0.36 * r
        c.rrect(lx - lw / 2, dress_bot - 20, lx + lw / 2, feet - 0.035 * h, lw / 2, SKIN)
        c.ell(lx + sx * 0.08 * r, feet - 0.045 * h, 0.25 * r, 0.12 * r, SKIN)

    # 洋裝
    c.ell(cx, dress_top + 0.35 * r, 0.55 * r, 0.4 * r, DRESS)
    c.poly([(cx - 0.52 * r, dress_top + 0.3 * r), (cx + 0.52 * r, dress_top + 0.3 * r),
            (cx + 1.02 * r, dress_bot), (cx - 1.02 * r, dress_bot)], DRESS)
    c.ell(cx, dress_bot, 1.02 * r, 0.12 * r, DRESS)
    for dx, dy in ((-0.5, 0.75), (0.15, 0.95), (0.6, 1.35), (-0.25, 1.5), (-0.75, 1.75), (0.35, 1.9), (0.8, 2.0)):
        y = dress_top + dy * r
        if y < dress_bot - 0.1 * r:
            c.ell(cx + dx * r, y, 0.07 * r, 0.07 * r, DRESS_DOT)
    c.ell(cx - 0.2 * r, dress_top + 0.08 * r, 0.22 * r, 0.12 * r, (255, 255, 255))   # 領子
    c.ell(cx + 0.2 * r, dress_top + 0.08 * r, 0.22 * r, 0.12 * r, (255, 255, 255))

    # 手
    hands = []
    for side, pose in zip((-1, 1), arms):
        x0 = cx + side * 0.5 * r
        P = {
            "down": [(x0 + side * 0.22 * r, sy + 0.5 * r), (x0 + side * 0.32 * r, sy + 1.0 * r)],
            "spread": [(x0 + side * 0.6 * r, sy + 0.45 * r), (x0 + side * 1.05 * r, sy - 0.05 * r)],
            "up": [(x0 + side * 0.4 * r, sy - 0.6 * r), (x0 + side * 0.55 * r, sy - 1.15 * r)],
            "point": [(x0 + side * 0.7 * r, sy + 0.05 * r), (x0 + side * 1.35 * r, sy - 0.05 * r)],
            "wave": [(x0 + side * 0.65 * r, sy - 0.15 * r), (x0 + side * 0.8 * r, sy - 0.95 * r)],
            "hold": [(x0 + side * 0.25 * r, sy + 0.6 * r), (cx + side * 0.28 * r, sy + 0.78 * r)],
            "clap": [(x0 + side * 0.45 * r, sy + 0.45 * r), (cx + side * 0.13 * r, sy + 0.1 * r)],
        }[pose]
        c.line([(x0, sy)] + P, SKIN, 0.24 * r)
        c.ell(P[-1][0], P[-1][1], 0.15 * r, 0.15 * r, SKIN)
        c.ell(x0, sy - 0.02 * r, 0.24 * r, 0.22 * r, DRESS)   # 袖子
        hands.append(P[-1])

    # 頭
    c.ell(cx, hy - 0.05 * r, 1.12 * r, 1.08 * r, HAIR)
    for sx in (-1, 1):
        a, b = sorted((cx + sx * 1.12 * r, cx + sx * 0.66 * r))
        c.rrect(a, hy - 0.2 * r, b, hy + 0.78 * r, 0.2 * r, HAIR)
    c.ell(cx, hy + 0.1 * r, 0.93 * r, 0.88 * r, SKIN)
    # 瀏海
    pts = []
    for i in range(0, 41):
        ang = math.radians(195 + i * (150 / 40))
        pts.append((cx + 1.12 * r * math.cos(ang), hy - 0.05 * r + 1.08 * r * math.sin(ang)))
    by = hy - 0.28 * r
    for i in range(7):
        x = cx + 1.0 * r - i * (2.0 * r / 6)
        pts.append((x, by + (0.1 * r if i % 2 else 0)))
    c.poly(pts, HAIR)
    # 太陽髮夾（小晴的「晴」）
    hx, hcy = cx + 0.72 * r, hy - 0.62 * r
    for k in range(8):
        a = math.radians(k * 45)
        c.line([(hx + 0.12 * r * math.cos(a), hcy + 0.12 * r * math.sin(a)),
                (hx + 0.24 * r * math.cos(a), hcy + 0.24 * r * math.sin(a))], (255, 170, 60), 0.06 * r)
    c.ell(hx, hcy, 0.14 * r, 0.14 * r, (255, 196, 70))

    # 臉
    ex = cx + look * 0.2 * r
    for s in (-1, 1):
        c.ell(ex + s * 0.35 * r, hy + 0.14 * r, 0.1 * r, 0.14 * r, INK)
        c.ell(ex + s * 0.35 * r + 0.035 * r, hy + 0.08 * r, 0.035 * r, 0.035 * r, (255, 255, 255))
        c.ell(cx + s * 0.6 * r + look * 0.1 * r, hy + 0.44 * r, 0.16 * r, 0.1 * r, CHEEK)
    my = hy + 0.5 * r
    if mouth == "smile":
        c.arc((ex - 0.16 * r, my - 0.12 * r, ex + 0.16 * r, my + 0.1 * r), 20, 160, (140, 70, 60), 0.05 * r)
    elif mouth == "o":
        c.ell(ex, my + 0.02 * r, 0.07 * r, 0.09 * r, (200, 90, 80))
    elif mouth == "happy":
        c.chord((ex - 0.18 * r, my - 0.14 * r, ex + 0.18 * r, my + 0.18 * r), 0, 180, (215, 90, 85))
    return hands


def towel(c, hands, color=(247, 168, 184)):
    (lx, ly), (rx, ry) = hands
    y = (ly + ry) / 2
    c.rrect(lx - 70, y - 50, rx + 70, y + 230, 30, color)
    c.rect(lx - 70, y + 170, rx + 70, y + 190, (255, 255, 255))
    c.ell(lx, ly, 26, 26, SKIN)
    c.ell(rx, ry, 26, 26, SKIN)


def tub(c, x0, x1, rim, bottom):
    for fx in (x0 + 120, x1 - 120):
        c.ell(fx, bottom + 18, 34, 30, (240, 200, 110))
    c.rrect(x0 + 30, rim, x1 - 30, bottom, 140, (255, 255, 255), outline=BUBBLE_LINE, width=8)
    c.rrect(x0, rim - 30, x1, rim + 40, 34, (255, 255, 255), outline=BUBBLE_LINE, width=8)


def tiles(c, x0, x1, color=(222, 241, 244), line=(205, 229, 234)):
    c.rect(x0, 0, x1, FLOOR_Y, color)
    step = 130
    x = x0
    while x < x1:
        c.rect(x, 0, x + 5, FLOOR_Y, line)
        x += step
    y = step
    while y < FLOOR_Y:
        c.rect(x0, y, x1, y + 5, line)
        y += step


# ---------- 每一面 ----------

def cover():
    c = Canvas((255, 246, 220))
    c.ell(1335, 1660, 520, 70, (255, 236, 196))
    for bx, by, br in ((420, 760, 80), (560, 1050, 50), (2150, 820, 95), (2000, 1120, 55), (2300, 1300, 40), (380, 1350, 45), (720, 640, 35)):
        bubble(c, bx, by, br)
    hands = girl(c, 1335, feet=1640, h=1000, look=0, arms=("hold", "hold"), mouth="happy")
    mx = (hands[0][0] + hands[1][0]) / 2
    duck(c, mx, hands[0][1] - 40, 150, facing=1)
    for x, y in hands:
        c.ell(x, y, 30, 30, SKIN)
    c.save("00_cover.png")


def photo():
    c = Canvas((240, 246, 250))
    room(c, (240, 246, 250))
    c.rrect(340, 260, 1110, 1160, 24, (225, 215, 200))
    c.rrect(320, 240, 1090, 1140, 24, (255, 255, 255))
    c.rrect(380, 300, 1030, 1080, 12, (238, 232, 222))
    for i in range(0, 650, 60):   # 虛線框：照片貼這裡
        c.rect(400 + i, 320, 430 + i, 328, (210, 200, 185))
        c.rect(400 + i, 1052, 430 + i, 1060, (210, 200, 185))
    for j in range(0, 720, 60):
        c.rect(400, 340 + j, 408, 370 + j, (210, 200, 185))
        c.rect(1002, 340 + j, 1010, 370 + j, (210, 200, 185))
    girl(c, 1720, look=-1, arms=("down", "wave"), mouth="happy")
    c.save("01_photo.png")


def p1():
    c = Canvas((236, 244, 248))
    room(c, (236, 244, 248))
    window(c, 1680, 330, 2180, 780)
    hands = girl(c, 1080, look=0, arms=("hold", "hold"), mouth="o")
    towel(c, hands)
    c.save("p1.png")


def p2():
    c = Canvas((250, 240, 232))
    room(c, (250, 240, 232))
    x0, x1, top, bot = 1250, 1900, 830, 1285
    shadow(c, (x0 + x1) / 2, 360)
    c.ell(1420, 840, 120, 120, (235, 90, 80))                 # 球
    c.arc((1300, 720, 1540, 960), 200, 340, (255, 255, 255), 14)
    c.rrect(1560, 740, 1720, 900, 16, (110, 180, 120))       # 積木
    c.rrect(1690, 790, 1820, 920, 16, (100, 150, 220))
    c.poly([(x0, top), (x1, top), (x1 - 70, bot), (x0 + 70, bot)], (217, 160, 102))
    for k in range(1, 5):
        y = top + k * (bot - top) / 5
        c.rect(x0 + 20 + k * 12, y - 6, x1 - 20 - k * 12, y + 6, (192, 133, 80))
    c.rrect(x0 - 30, top - 30, x1 + 30, top + 40, 30, (192, 133, 80))
    girl(c, 720, look=1, arms=("down", "point"), mouth="o")
    c.save("p2.png")


def p3():
    c = Canvas((240, 247, 238))
    room(c, (240, 247, 238))
    x0, x1, top, bot = 1300, 1860, 420, 1240
    shadow(c, (x0 + x1) / 2 + 100, 380)
    for lx in (x0 + 50, x1 - 50):
        c.rect(lx - 18, bot, lx + 18, FEET_Y, (200, 160, 115))
    c.rrect(x0, top, x1, bot, 24, (242, 211, 168))
    c.rrect(x0 + 40, top + 40, x1 - 40, bot - 40, 12, (226, 186, 136))
    for sy in (top + 300, top + 560):
        c.rect(x0 + 40, sy, x1 - 40, sy + 20, (242, 211, 168))
    stacks = [((247, 168, 184), top + 300), ((168, 216, 185), top + 560), ((255, 255, 255), bot - 40)]
    for col, base in stacks:
        for k in range(3):
            y1 = base - k * 62
            c.rrect(x0 + 90, y1 - 58, x1 - 90, y1 - 4, 22, col, outline=(220, 200, 175), width=3)
    c.poly([(x1, top + 10), (x1 + 230, top + 70), (x1 + 230, bot - 70), (x1, bot - 10)], (248, 224, 190))
    c.ell(x1 + 190, (top + bot) / 2, 18, 18, (190, 140, 90))
    girl(c, 760, look=1, arms=("down", "point"), mouth="o")
    c.save("p3.png")


def p4():
    c = Canvas((244, 238, 250))
    room(c, (244, 238, 250))
    shadow(c, 1550, 620)
    c.rrect(2060, 600, 2200, FEET_Y, 40, (201, 162, 126))              # 床頭板
    for lx in (980, 2020):
        c.rect(lx - 22, 1130, lx + 22, FEET_Y, (201, 162, 126))
    c.rrect(950, 1040, 2090, 1150, 30, (201, 162, 126))               # 床架
    c.rrect(960, 950, 2080, 1070, 40, (255, 255, 255))                # 床單
    c.ell(1900, 930, 150, 70, (255, 255, 255), outline=(225, 220, 235), width=5)   # 枕頭
    c.rrect(1000, 990, 1300, 1050, 25, (232, 232, 242))               # 掀開後空空的地方
    blanket = (249, 198, 211)
    c.poly([(1300, 900), (2060, 900), (2060, 1120), (1300, 1120)], blanket)
    c.poly([(1300, 900), (1080, 720), (960, 790), (1300, 1120)], (244, 180, 198))  # 掀起的一角
    for dx, dy in ((1450, 980), (1650, 1050), (1850, 990), (1550, 1090), (1950, 1080), (1750, 940)):
        c.ell(dx, dy, 16, 16, (255, 255, 255))
    girl(c, 560, look=1, arms=("down", "point"), mouth="o")
    c.save("p4.png")


def p5():
    c = Canvas((240, 244, 248))
    room(c, (240, 244, 248))
    tiles(c, 2000, W)
    c.rect(1970, 0, 2000, FLOOR_Y, (255, 255, 255))   # 門框
    rim = 980
    c.poly([(2330, rim + 10), (2235, rim - 150), (2300, rim - 120), (2420, rim + 10)], DUCK)   # 只露一截小鴨尾巴
    c.poly([(2300, rim - 120), (2420, rim + 10), (2360, rim + 10)], DUCK_WING)
    tub(c, 2110, 2900, rim, 1220)
    bubble(c, 2180, rim - 120, 34)
    bubble(c, 2260, rim - 230, 24)
    girl(c, 1180, look=1, arms=("spread", "spread"), mouth="o")
    c.save("p5.png")


def p6():
    c = Canvas((222, 241, 244))
    tiles(c, 0, W)
    c.rect(0, FLOOR_Y, W, H, FLOOR)
    c.rect(0, FLOOR_Y - 14, W, FLOOR_Y + 4, BASE)
    shadow(c, 1420, 560)
    tub(c, 880, 1960, 840, 1230)
    for bx, by, br in ((1000, 790, 70), (1110, 740, 85), (1240, 780, 60), (1650, 760, 80), (1780, 790, 70), (1880, 780, 50),
                       (1150, 600, 40), (1750, 560, 32), (1880, 650, 26)):
        bubble(c, bx, by, br)
    duck(c, 1430, 720, 190, facing=-1)
    for bx, by, br in ((1290, 815, 55), (1560, 815, 60)):
        bubble(c, bx, by, br)
    girl(c, 520, look=1, arms=("clap", "clap"), mouth="happy")
    c.save("p6.png")


def back():
    c = Canvas((236, 244, 248))
    room(c, (236, 244, 248))
    c.ell(1275, 1180, 420, 90, (190, 228, 200))
    c.ell(1275, 1180, 380, 70, (205, 236, 212))
    duck(c, 1275, 1100, 150, facing=1)
    for bx, by, br in ((900, 850, 50), (1000, 700, 34), (1650, 820, 60), (1560, 650, 30), (1780, 1000, 36)):
        bubble(c, bx, by, br)
    c.save("99_back.png")


if __name__ == "__main__":
    for fn in (cover, photo, p1, p2, p3, p4, p5, p6, back):
        fn()
