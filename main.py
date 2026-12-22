#!/usr/bin/env python3
"""Night Shift, Register Two.

A flat-vector scene drawn with a small stdlib-only rasteriser:
an exhausted orange tabby cat working the till at a convenience
store at 3 a.m.  Rendered at 2x and downsampled to 1024x1024 PNG.
No text, letters or numbers appear anywhere in the picture.
"""
import math
import os
import struct
import zlib
from pathlib import Path

S = 2                 # supersampling factor
W = H = 1024 * S      # render buffer size
OUT = 1024            # final image size


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x1, x2, col):
        if y < 0 or y >= H:
            return
        x1 = max(0, int(x1))
        x2 = min(W - 1, int(x2))
        if x2 < x1:
            return
        i = (y * W + x1) * 3
        n = x2 - x1 + 1
        self.buf[i:i + n * 3] = bytes(col) * n

    def rect(self, x, y, w, h, col):
        x1, x2 = x * S, (x + w) * S - 1
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x1, x2, col)

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y1, y2 = int(cy - ry), int(cy + ry)
        for yy in range(y1, y2 + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def rrect(self, x, y, w, h, r, col):
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)

    def poly(self, pts, col):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        y1, y2 = int(min(ys)), int(max(ys))
        n = len(p)
        for yy in range(y1, y2 + 1):
            xs = []
            for i in range(n):
                x1, y1e = p[i]
                x2, y2e = p[(i + 1) % n]
                if (y1e <= yy < y2e) or (y2e <= yy < y1e):
                    xs.append(x1 + (yy - y1e) * (x2 - x1) / (y2e - y1e))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], col)

    def line(self, x1, y1, x2, y2, w, col):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)

    def curve(self, pts, w, col):
        """Thick polyline through pts (already densely sampled)."""
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)

    def arc(self, cx, cy, rx, ry, a1, a2, w, col):
        pts = []
        steps = 48
        for i in range(steps + 1):
            a = math.radians(a1 + (a2 - a1) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.curve(pts, w, col)


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


# palette
WALL = C("#f0d9ac"); WALL_D = C("#e2c48d"); CEIL = C("#f7e8c8")
FLOOR = C("#d99a5b"); FLOOR_D = C("#b97a42")
TEAL = C("#14666b"); TEAL_D = C("#0d4a50"); TEAL_L = C("#1d858c")
NIGHT = C("#16294d"); NIGHT_D = C("#0e1c38"); MOON = C("#f6e7b8")
GLASS = C("#bfe6ef"); GLASS_D = C("#8fc9d8")
ORANGE = C("#ef8f2e"); ORANGE_D = C("#c96a17"); ORANGE_L = C("#f7ab4f")
CREAM = C("#fdeeda"); PINK = C("#e58a8a"); INK = C("#33302e")
COUNTER_TOP = C("#cfd8dc"); COUNTER = C("#eebd8d"); COUNTER_D = C("#d9a066")
WHITE = C("#ffffff"); GREY = C("#8b9299"); DARK = C("#2e3138")
RED = C("#e2452e")
SNACK = [C("#f2a03d"), C("#e2672e"), C("#4d9db5"), C("#7fb069"),
         C("#c65d8f"), C("#e9c46a"), C("#5b7fb8"), C("#d1603d")]


def bottle(cv, x, y, w, h, col):
    cv.rrect(x, y + h * 0.22, w, h * 0.78, 4, col)
    cv.rect(x + w * 0.32, y + h * 0.08, w * 0.36, h * 0.18, col)
    cv.rect(x + w * 0.28, y, w * 0.44, h * 0.1, C("#37414a"))
    cv.rect(x + 3, y + h * 0.45, w - 6, h * 0.3, C("#ffffff"))


def draw_background(cv):
    # walls, ceiling, floor
    cv.rect(0, 0, 1024, 1024, WALL)
    cv.poly([(0, 0), (1024, 0), (1024, 92), (0, 130)], CEIL)
    cv.poly([(0, 900), (1024, 860), (1024, 1024), (0, 1024)], FLOOR)
    for i in range(6):
        y = 918 + i * 20
        cv.line(0, y + 22, 1024, y - 18, 3, FLOOR_D)
    for x in (140, 420, 700, 930):
        cv.line(x, 1024, x + 60, 884, 3, FLOOR_D)
    # ceiling lights
    for x in (90, 560):
        cv.rrect(x, 26, 300, 34, 8, C("#fff6d8"))
        cv.rrect(x, 26, 300, 10, 5, C("#d8c9a3"))
        cv.poly([(x + 20, 62), (x + 280, 62), (x + 340, 210), (x - 40, 210)],
                C("#f6e3b0"))

    # ---- left shelving unit ----
    cv.rect(0, 118, 392, 470, TEAL_D)
    cv.rect(10, 128, 372, 450, C("#1a5a60"))
    shelf_ys = [128, 238, 348, 458]
    for row, sy in enumerate(shelf_ys):
        if row in (0, 1):  # snack packets
            for i in range(6):
                x = 22 + i * 61
                col = SNACK[(i + row * 3) % len(SNACK)]
                cv.rrect(x, sy + 18, 50, 76, 7, col)
                cv.circle(x + 25, sy + 52, 14, C("#ffffff"))
                cv.circle(x + 25, sy + 52, 8, SNACK[(i + row + 4) % len(SNACK)])
                cv.rect(x + 6, sy + 78, 38, 6, C("#00000022") if False else col)
        elif row == 2:  # bottles
            for i in range(9):
                bottle(cv, 20 + i * 41, sy + 16, 28, 84,
                       SNACK[(i * 2 + 1) % len(SNACK)])
        else:  # jars / cans
            for i in range(8):
                x = 22 + i * 46
                col = SNACK[(i + 5) % len(SNACK)]
                cv.rrect(x, sy + 34, 36, 58, 5, col)
                cv.rect(x, sy + 26, 36, 10, GREY)
                cv.circle(x + 18, sy + 62, 10, WHITE)
        cv.rect(8, sy + 100, 376, 10, C("#e8d9b8"))

    # ---- night window / door, far right ----
    cv.rect(856, 96, 168, 620, TEAL_D)
    cv.rect(868, 108, 144, 596, NIGHT)
    cv.rect(868, 108, 144, 596, NIGHT)
    cv.poly([(868, 560), (1012, 520), (1012, 704), (868, 704)], NIGHT_D)
    for sx, sy in ((890, 150), (930, 200), (985, 140), (900, 260), (970, 300)):
        cv.circle(sx, sy, 3, MOON)
    cv.circle(958, 168, 26, MOON)          # crescent moon
    cv.circle(972, 158, 24, NIGHT)
    cv.line(868, 400, 1012, 400, 8, TEAL_D)
    cv.circle(892, 430, 7, GREY)           # door handle dot

    # ---- drinks fridge, right of cat ----
    cv.rrect(692, 196, 176, 442, 10, C("#dfe9ec"))
    cv.rrect(704, 212, 152, 398, 6, GLASS)
    for row in range(4):
        y = 226 + row * 96
        for i in range(4):
            bottle(cv, 714 + i * 37, y, 26, 76, SNACK[(i + row * 2) % len(SNACK)])
        cv.rect(706, y + 82, 148, 6, GLASS_D)
    cv.rect(692, 196, 176, 16, GREY)

    # ---- wall clock showing three ----
    cv.circle(528, 168, 56, TEAL)
    cv.circle(528, 168, 47, WHITE)
    for k in range(12):
        a = math.radians(k * 30)
        cv.circle(528 + 38 * math.sin(a), 168 - 38 * math.cos(a), 3, INK)
    cv.line(528, 168, 528, 134, 7, INK)    # minute hand up
    cv.line(528, 168, 556, 168, 7, INK)    # hour hand at three
    cv.circle(528, 168, 6, RED)

    # small hanging plant high in the corner, clear of the cat's ear
    cv.line(648, 92, 648, 118, 3, INK)
    cv.poly([(628, 118), (668, 118), (660, 144), (636, 144)], C("#b56545"))
    for dx, dy, r in ((-18, -4, 14), (0, -12, 16), (18, -4, 14)):
        cv.circle(648 + dx, 118 + dy, r, C("#4d8f57"))


def draw_cat_body(cv):
    # torso in a teal staff vest, behind the counter
    cv.ellipse(560, 630, 200, 185, ORANGE)                 # shoulders / arms base
    cv.ellipse(560, 645, 168, 175, TEAL)                   # vest
    cv.poly([(492, 500), (628, 500), (560, 660)], CREAM)   # chest opening
    cv.poly([(492, 500), (560, 660), (520, 700), (452, 560)], TEAL_L)
    cv.poly([(628, 500), (560, 660), (600, 700), (668, 560)], TEAL_L)
    for y in (612, 652, 692):                              # vest buttons
        cv.circle(560, y, 8, TEAL_D)
    # blank name tag (no lettering)
    cv.poly([(452, 578), (512, 568), (518, 606), (458, 616)], WHITE)
    cv.poly([(452, 578), (512, 568), (514, 582), (454, 592)], C("#d7dee2"))
    cv.circle(482, 566, 7, GREY)


def draw_cat_head(cv):
    # ears
    cv.poly([(408, 322), (424, 158), (528, 252)], ORANGE)
    cv.poly([(702, 322), (686, 158), (582, 252)], ORANGE)
    cv.poly([(432, 292), (442, 196), (500, 254)], PINK)
    cv.poly([(678, 292), (668, 196), (610, 254)], PINK)
    # head with cheek fluff
    cv.ellipse(555, 390, 178, 158, ORANGE)
    cv.poly([(392, 430), (352, 500), (420, 500)], ORANGE)
    cv.poly([(718, 430), (758, 500), (690, 500)], ORANGE)
    cv.poly([(420, 520), (392, 566), (470, 548)], ORANGE)
    cv.poly([(690, 520), (718, 566), (640, 548)], ORANGE)
    # forehead tabby stripes
    for dx, ln in ((-72, 52), (-36, 68), (0, 76), (36, 68), (72, 52)):
        cv.curve(bez((555 + dx, 248), (555 + dx * 0.92, 282),
                     (555 + dx * 0.88, 300), (555 + dx * 0.85, 248 + ln)), 11, ORANGE_D)
    # cheek stripes
    for sgn in (-1, 1):
        for i, dy in enumerate((0, 34, 68)):
            x = 555 + sgn * 150
            cv.line(x, 430 + dy, x - sgn * 52, 442 + dy, 9, ORANGE_D)
    # muzzle
    cv.ellipse(555, 492, 102, 62, CREAM)
    cv.ellipse(500, 478, 52, 40, CREAM)
    cv.ellipse(610, 478, 52, 40, CREAM)
    # exhausted eyes: heavy lids, dark bags
    for cx in (478, 632):
        cv.ellipse(cx, 404, 46, 30, WHITE)
        cv.circle(cx, 412, 19, C("#7a4a21"))               # iris, low in the eye
        cv.circle(cx, 414, 10, INK)                        # pupil
        cv.circle(cx + 6, 406, 4, WHITE)                   # glint
        cv.ellipse(cx, 380, 50, 30, ORANGE)                # heavy upper lid
        cv.arc(cx, 398, 47, 26, 195, 345, 8, INK)          # lid line
        cv.arc(cx, 424, 40, 20, 25, 155, 7, C("#8a5a6b"))  # eye bag
        cv.arc(cx, 434, 34, 16, 30, 150, 5, C("#a9747f"))
    # sad, tired brows (inner ends raised)
    cv.line(428, 348, 516, 330, 11, ORANGE_D)
    cv.line(682, 348, 594, 330, 11, ORANGE_D)
    # nose and small downturned mouth
    cv.poly([(538, 466), (572, 466), (555, 486)], C("#d96a6a"))
    cv.line(555, 486, 555, 498, 5, INK)
    cv.arc(538, 494, 18, 12, 20, 130, 6, INK)
    cv.arc(572, 494, 18, 12, 50, 160, 6, INK)
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 16)):
            x0 = 555 + sgn * 78
            cv.line(x0, 486 + dy, x0 + sgn * 118, 486 + dy + tilt, 4, C("#b98a5e"))


def draw_counter(cv):
    cv.poly([(36, 648), (988, 648), (946, 718), (78, 718)], COUNTER_TOP)
    cv.poly([(36, 648), (988, 648), (980, 664), (44, 664)], C("#e6edf0"))
    cv.rect(78, 718, 868, 222, COUNTER)
    cv.rect(78, 718, 868, 16, COUNTER_D)
    cv.rect(78, 902, 868, 38, TEAL_D)                      # kick plate
    cv.line(512, 742, 512, 896, 5, COUNTER_D)               # panel seam
    for px in (128, 562):                                   # inset front panels
        cv.rrect(px, 756, 330, 128, 10, C("#e3ac72"))
        cv.rrect(px + 12, 768, 306, 104, 8, COUNTER)
    cv.poly([(946, 718), (988, 648), (988, 880), (946, 940)], C("#cf9257"))


def draw_till_and_receipt(cv):
    # long receipt spilling to the floor (blank, faint ruled dashes only)
    cv.poly([(104, 548), (168, 556), (146, 690), (188, 820), (146, 936),
             (224, 970), (330, 954), (286, 918), (210, 912), (240, 806),
             (206, 682), (222, 562)], WHITE)
    cv.curve(bez((136, 570), (128, 720), (176, 850), (182, 928)), 4, C("#c9cfd4"))
    cv.curve(bez((196, 576), (196, 700), (224, 820), (222, 910)), 4, C("#dde2e6"))
    cv.ellipse(282, 958, 96, 20, WHITE)
    cv.arc(282, 958, 78, 14, 15, 165, 4, C("#c9cfd4"))
    # receipt curling out of the top of the till
    cv.poly([(132, 528), (172, 524), (186, 470), (160, 446), (138, 470),
             (146, 512)], WHITE)
    cv.arc(160, 470, 20, 16, 200, 340, 4, C("#c9cfd4"))
    # register body
    cv.rrect(96, 606, 218, 46, 8, DARK)                    # drawer
    cv.poly([(112, 606), (140, 516), (286, 516), (314, 606)], C("#e9e2d2"))
    cv.poly([(112, 606), (314, 606), (306, 622), (120, 622)], C("#cfc4ab"))
    # screen on a stalk
    cv.rect(196, 492, 16, 34, DARK)
    cv.poly([(146, 428), (262, 416), (272, 500), (156, 512)], DARK)
    cv.poly([(158, 440), (250, 430), (258, 490), (166, 500)], C("#a8d8de"))
    cv.poly([(166, 492), (214, 436), (238, 434), (196, 494)], C("#d9f0f2"))
    # keypad: coloured keys, no numerals
    for r in range(3):
        for i in range(5):
            x = 196 + i * 22 - r * 4
            y = 532 + r * 22
            cv.rrect(x, y, 18, 16, 3, SNACK[(i + r * 2) % len(SNACK)])
    cv.rrect(128, 540, 52, 44, 5, C("#f4ecd9"))            # paper slot block
    cv.poly([(128, 540), (180, 540), (168, 512), (140, 512)], WHITE)


def draw_scanner_and_can(cv):
    # tuna can on the counter, clear of the paw
    cv.ellipse(344, 706, 66, 15, C("#9aa4ab"))             # shadow
    cv.rect(292, 660, 104, 44, C("#5b9db8"))
    cv.ellipse(344, 660, 52, 14, C("#d7dee2"))             # lid
    cv.ellipse(344, 660, 38, 9, C("#f2c9a0"))
    cv.ellipse(344, 704, 52, 12, C("#4a86a0"))
    # little fish silhouette on the label (picture, not lettering)
    cv.ellipse(338, 684, 23, 10, WHITE)
    cv.poly([(358, 684), (376, 672), (376, 696)], WHITE)
    cv.circle(326, 681, 3, C("#5b9db8"))
    # red scan glow between scanner head and can
    cv.poly([(296, 632), (392, 632), (378, 658), (310, 658)], C("#f6a08e"))
    cv.line(344, 634, 344, 656, 6, RED)
    # handheld scanner: head bar over the can, handle rising to the paw
    cv.poly([(388, 552), (432, 562), (420, 634), (380, 632), (378, 588)], C("#454e5c"))
    cv.rrect(300, 604, 132, 34, 12, C("#454e5c"))
    cv.rect(314, 632, 104, 9, RED)


def draw_mug_and_tail(cv):
    # steaming mug, clear of the propping arm so the steam reads
    cv.ellipse(788, 716, 62, 13, C("#9aa4ab"))
    cv.arc(844, 672, 28, 32, -80, 80, 13, WHITE)           # handle
    cv.rrect(740, 628, 96, 86, 12, WHITE)
    cv.ellipse(788, 630, 48, 13, C("#5b3a24"))             # coffee
    cv.ellipse(772, 628, 18, 5, C("#8a5f3a"))
    # paw print on the mug
    cv.ellipse(788, 684, 17, 13, ORANGE)
    for dx, dy in ((-22, -14), (-8, -20), (8, -20), (22, -14)):
        cv.circle(788 + dx, 684 + dy, 7, ORANGE)
    # steam curls
    for dx in (-18, 16):
        cv.curve(bez((788 + dx, 606), (770 + dx, 578), (806 + dx, 556),
                     (788 + dx, 522)), 7, C("#f4efe2"))
    # tail curled around the mug: the comic detail
    tail = (bez((884, 660), (916, 724), (856, 752), (764, 748)) +
            bez((764, 748), (680, 744), (644, 716), (672, 694)))
    cv.curve(tail, 40, ORANGE)
    for t in (0.18, 0.38, 0.58, 0.78):
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        cv.line(x - 4, y - 18, x + 6, y + 18, 10, ORANGE_D)
    cv.circle(672, 694, 20, ORANGE_L)                      # tail tip


def draw_arms(cv):
    # viewer-left arm reaching to the scanner handle
    cv.curve(bez((452, 566), (410, 570), (404, 584), (408, 604)), 74, ORANGE)
    for x, y in ((428, 572), (412, 590)):
        cv.line(x - 14, y - 26, x + 22, y + 20, 10, ORANGE_D)
    cv.ellipse(410, 598, 50, 32, ORANGE)                   # paw gripping handle
    for dx in (-28, 0, 28):
        cv.line(410 + dx, 620, 410 + dx, 600, 5, ORANGE_D)
    # viewer-right arm propping up the cheek
    cv.curve(bez((676, 620), (742, 596), (736, 540), (712, 500)), 80, ORANGE)
    for x, y in ((724, 574), (730, 534)):
        cv.line(x - 28, y + 8, x + 26, y - 14, 10, ORANGE_D)
    cv.ellipse(706, 468, 48, 58, ORANGE_L)                 # paw under cheek
    cv.arc(706, 468, 48, 58, 95, 265, 6, ORANGE_D)         # paw outline vs cheek
    for dx in (-24, 0, 24):
        cv.line(706 + dx, 424, 706 + dx, 450, 6, ORANGE_D)


def render():
    cv = Canvas()
    draw_background(cv)
    draw_cat_body(cv)
    draw_cat_head(cv)
    draw_counter(cv)
    draw_till_and_receipt(cv)
    draw_scanner_and_can(cv)
    draw_mug_and_tail(cv)
    draw_arms(cv)
    return cv.buf


def downsample(buf):
    """Average each 2x2 block of the render buffer."""
    out = bytearray(OUT * OUT * 3)
    for y in range(OUT):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * OUT * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    png = encode_png(downsample(render()))
    path = out_dir / "entry.png"
    path.write_bytes(png)
    # read-back verification against the gate
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (1024, 1024), (width, height)
    assert len(data) <= 1048576, len(data)
    print(f"entry.png written: {width}x{height}, {len(data)} bytes")


if __name__ == "__main__":
    main()
