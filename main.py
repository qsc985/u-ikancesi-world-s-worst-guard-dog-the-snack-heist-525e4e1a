#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

Pure-stdlib program: draws one wordless comedic scene (a beaming guard dog
boosting a smug raccoon into the cookie jar) and writes it as a 1024x1024 PNG.
Rendered at 2x and downsampled for anti-aliasing. No Pillow, no fonts, no text.
"""
import math
import os
import struct
import zlib

S = 2                # supersampling factor
W = H = 1024         # final size
CW, CH = W * S, H * S

# palette
INK = (43, 32, 38)
WALL_T = (38, 84, 92)
WALL_B = (62, 122, 116)
FLOOR = (146, 96, 58)
FLOOR_D = (122, 78, 46)
NIGHT = (24, 34, 74)
MOON = (250, 231, 160)
CREAM = (255, 243, 214)
COUNTER = (250, 226, 178)
CABINET = (44, 96, 96)
CABINET_D = (34, 76, 78)
DOG = (240, 170, 74)
DOG_D = (196, 122, 48)
DOG_L = (255, 205, 120)
EAR = (146, 88, 46)
BELLY = (255, 230, 185)
PINK = (244, 130, 150)
TONGUE = (238, 105, 125)
MOUTH = (120, 40, 48)
NAVY = (36, 52, 102)
RED = (206, 62, 62)
GOLD = (250, 196, 64)
RAC = (140, 148, 160)
RAC_D = (74, 80, 96)
RAC_L = (214, 220, 228)
COOKIE = (196, 130, 70)
COOKIE_D = (150, 94, 48)
CHIP = (92, 54, 32)
GLASS = (178, 222, 232)
GLASS_D = (120, 180, 198)
WHITE = (255, 255, 255)
CHEESE = (250, 200, 70)
DONUT = (240, 130, 180)

buf = bytearray(CW * CH * 3)


def _set(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i:i + 3] = bytes(col)


def _span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    x, y, w, h = int(x * S), int(y * S), int(w * S), int(h * S)
    for yy in range(y, y + h):
        _span(yy, x, x + w - 1, col)


def rrect(x, y, w, h, r, col, outline=None, ow=5):
    if outline:
        rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col)


def ellipse(cx, cy, rx, ry, col, outline=None, ow=5):
    if outline:
        ellipse(cx, cy, rx + ow, ry + ow, outline)
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), col)


def rellipse(cx, cy, rx, ry, deg, col, outline=None, ow=5):
    if outline:
        rellipse(cx, cy, rx + ow, ry + ow, deg, outline)
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
    exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
    for yy in range(int((cy - exty) * S), int((cy + exty) * S) + 1):
        py = yy / S - cy
        # solve (ca*x+sa*py)^2/rx^2 + (-sa*x+ca*py)^2/ry^2 = 1 for x
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * py * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
        Cc = (sa * py / rx) ** 2 + (ca * py / ry) ** 2 - 1
        disc = B * B - 4 * A * Cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        x0 = cx + (-B - sq) / (2 * A)
        x1 = cx + (-B + sq) / (2 * A)
        _span(yy, int(x0 * S), int(x1 * S), col)


def poly(pts, col, outline=None, ow=5):
    if outline:
        gx = sum(p[0] for p in pts) / len(pts)
        gy = sum(p[1] for p in pts) / len(pts)
        grown = []
        for x, y in pts:
            dx, dy = x - gx, y - gy
            d = math.hypot(dx, dy) or 1
            grown.append((x + dx / d * ow, y + dy / d * ow))
        poly(grown, outline)
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        py = yy / S
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                xs.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i] * S), int(xs[i + 1] * S), col)


def line(x1, y1, x2, y2, w, col):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, col)


def curve(p0, p1, p2, w, col, outline=None, ow=5):
    if outline:
        curve(p0, p1, p2, w + 2 * ow, outline)
    steps = 60
    prev = None
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        if prev:
            line(prev[0], prev[1], x, y, w, col)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, w, col):
    steps = 40
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if prev:
            line(prev[0], prev[1], x, y, w, col)
        prev = (x, y)


def star(cx, cy, r, col, outline=None, ow=4):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col, outline, ow)


def cookie(cx, cy, r, outline=INK):
    ellipse(cx, cy, r, r * 0.92, COOKIE, outline, 4)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.1, 0.15),
                   (-0.45, 0.35), (0.5, 0.4), (-0.05, -0.65)):
        ellipse(cx + dx * r, cy + dy * r, r * 0.16, r * 0.16, CHIP)


def sparkle(cx, cy, r, col=GOLD):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], col)


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        rect(0, y, W, 1, col)
    # subtle wall tiles behind counter
    for gx in range(560, W, 92):
        rect(gx, 120, 3, 340, (52, 108, 104))
    for gy in range(120, 470, 92):
        rect(560, gy, W - 560, 3, (52, 108, 104))
    # window with moon (night heist), top-left
    rrect(52, 52, 252, 292, 18, NIGHT, INK, 7)
    ellipse(228, 128, 42, 42, MOON)
    ellipse(206, 112, 38, 38, NIGHT)
    for sx, sy, sr in ((96, 104, 5), (150, 76, 4), (110, 196, 4),
                       (262, 224, 5), (84, 272, 4), (196, 292, 4)):
        sparkle(sx, sy, sr * 2.2, (255, 244, 190))
    rect(170, 52, 10, 292, (92, 60, 40))
    rect(52, 190, 252, 10, (92, 60, 40))
    rrect(38, 336, 280, 22, 8, (110, 72, 44), INK, 5)
    # hanging lamp glow over counter
    line(860, 0, 860, 74, 8, INK)
    poly([(792, 148), (928, 148), (888, 74), (832, 74)], (226, 96, 74), INK, 6)
    ellipse(860, 156, 30, 16, MOON)
    # floor
    rect(0, 852, W, H - 852, FLOOR)
    rect(0, 852, W, 8, FLOOR_D)
    for fx in range(60, W, 170):
        line(fx, 860, fx - 40, H, 5, FLOOR_D)
    ellipse(330, 952, 300, 52, (176, 84, 84), INK, 5)
    ellipse(330, 952, 238, 36, (196, 104, 96))
    ellipse(330, 952, 168, 24, (176, 84, 84))


def counter_and_jar():
    # cabinet block, right side
    rect(596, 492, W - 596, 360, CABINET)
    rect(596, 492, W - 596, 360, CABINET)
    for dx in (624, 796):
        rrect(dx, 528, 140, 140, 12, CABINET_D, INK, 5)
        rrect(dx, 696, 140, 128, 12, CABINET_D, INK, 5)
        ellipse(dx + 118, 598, 9, 9, GOLD, INK, 3)
        ellipse(dx + 118, 760, 9, 9, GOLD, INK, 3)
    # counter top slab
    rrect(572, 452, 452, 48, 14, COUNTER, INK, 6)
    # snack pile left of jar: cheese, donut, cupcake
    poly([(640, 452), (716, 452), (716, 402)], CHEESE, INK, 5)
    for hx, hy, hr in ((688, 436, 9), (706, 420, 6), (668, 446, 5)):
        ellipse(hx, hy, hr, hr, (226, 168, 44))
    ellipse(612, 430, 34, 26, COOKIE, INK, 5)
    ellipse(612, 424, 34, 24, DONUT)
    ellipse(612, 424, 11, 8, COUNTER, INK, 3)
    for dx, dy in ((-18, -8), (14, -12), (20, 4), (-8, 6)):
        line(612 + dx, 424 + dy, 620 + dx, 420 + dy, 5, WHITE)
    # cookie jar, open, cookies heaped above the rim
    rrect(806, 300, 168, 156, 26, GLASS, INK, 6)
    rrect(806, 300, 168, 156, 26, GLASS)
    for cx, cy, r in ((846, 416, 30), (920, 420, 32), (884, 372, 30),
                       (838, 356, 26), (932, 356, 27)):
        cookie(cx, cy, r, outline=None)
    rect(820, 316, 20, 120, (214, 240, 248))          # glass shine
    rrect(796, 282, 188, 34, 14, GLASS_D, INK, 6)     # rim
    cookie(848, 272, 34)
    cookie(918, 266, 36)
    cookie(884, 238, 32)
    # lid leaning on the counter, cookies spilling down the front
    rellipse(758, 446, 44, 16, -18, RED, INK, 5)
    ellipse(758, 434, 12, 10, GOLD, INK, 4)
    cookie(786, 470, 24)
    cookie(730, 486, 20)
    # cheese wedge raided too, teetering at the counter's far edge
    poly([(928, 452), (1012, 452), (1012, 398)], CHEESE, INK, 5)
    for hx, hy, hr in ((982, 436, 9), (998, 418, 6), (958, 446, 5)):
        ellipse(hx, hy, hr, hr, (226, 168, 44))


def dog_tail_and_body():
    # wagging tail, far left, with motion arcs
    curve((196, 742), (92, 722), (78, 596), 44, DOG, INK, 6)
    curve((94, 670), (82, 628), (78, 596), 40, BELLY)
    arc(132, 644, 92, 152, 232, 9, CREAM)
    arc(132, 644, 122, 158, 226, 9, CREAM)
    # body + cream belly
    rellipse(336, 648, 158, 208, -8, DOG, INK, 7)
    rellipse(362, 682, 104, 150, -8, BELLY)
    # hind legs + big feet (standing on tiptoe, one foot up on a stool,
    # straining to boost the raccoon that last inch)
    rellipse(268, 826, 52, 82, 14, DOG, INK, 6)
    curve((420, 780), (478, 806), (508, 848), 74, DOG, INK, 6)
    # stool under the raised foot
    rrect(428, 876, 176, 26, 10, (110, 72, 44), INK, 5)
    line(454, 902, 438, 978, 16, (92, 60, 40))
    line(578, 902, 596, 978, 16, (92, 60, 40))
    line(446, 942, 588, 942, 10, (92, 60, 40))
    ellipse(252, 918, 78, 34, DOG, INK, 6)
    ellipse(528, 862, 78, 32, DOG, INK, 6)
    for tx in (206, 244, 282):
        arc(tx, 906, 17, 200, 330, 6, DOG_D)
    for tx in (484, 522, 560):
        arc(tx, 850, 16, 200, 330, 6, DOG_D)
    # guard collar + gold badge (star shape, no lettering)
    rellipse(352, 492, 118, 40, -6, RED, INK, 6)
    ellipse(392, 532, 30, 30, GOLD, INK, 5)
    star(392, 532, 17, (196, 140, 30))


def dog_arms():
    # both front paws stretched up, boosting the raccoon toward the jar
    curve((448, 586), (532, 566), (584, 512), 56, DOG, INK, 6)
    curve((428, 648), (540, 646), (646, 556), 56, DOG, INK, 6)
    ellipse(588, 506, 44, 36, DOG_L, INK, 6)
    ellipse(652, 552, 44, 36, DOG_L, INK, 6)
    for px, py in ((568, 492), (596, 486), (632, 540), (660, 534)):
        ellipse(px, py, 10, 12, PINK, INK, 3)


def dog_head():
    # floppy ears: one down, one flying up with excitement
    rellipse(196, 348, 56, 138, 18, EAR, INK, 7)
    rellipse(206, 366, 30, 96, 18, DOG_D)
    rellipse(508, 238, 50, 122, -52, EAR, INK, 7)
    rellipse(516, 246, 26, 84, -52, DOG_D)
    # head
    ellipse(352, 338, 168, 156, DOG, INK, 7)
    ellipse(300, 262, 92, 62, DOG_L)               # forehead sheen patch
    # guard cap, tilted, gold star badge (no lettering)
    rellipse(330, 196, 128, 66, -10, NAVY, INK, 7)
    rellipse(404, 238, 104, 26, -8, (26, 38, 78), INK, 6)
    star(316, 182, 26, GOLD, INK, 4)
    ellipse(330, 132, 16, 14, GOLD, INK, 4)
    # eyes: huge, pupils gazing up-right at the raccoon, dopey pride
    ellipse(300, 322, 40, 48, WHITE, INK, 6)
    ellipse(404, 314, 40, 48, WHITE, INK, 6)
    ellipse(318, 300, 19, 24, INK)
    ellipse(422, 292, 19, 24, INK)
    ellipse(325, 290, 7, 9, WHITE)
    ellipse(429, 282, 7, 9, WHITE)
    arc(300, 268, 44, 205, 320, 11, EAR)            # raised brows
    arc(404, 260, 44, 215, 330, 11, EAR)
    # muzzle + enormous open grin, tongue lolling
    ellipse(372, 428, 108, 78, BELLY, INK, 6)
    rellipse(388, 452, 72, 52, 6, MOUTH, INK, 6)
    rrect(330, 404, 116, 30, 12, WHITE, INK, 5)     # top teeth
    line(388, 406, 388, 432, 5, (210, 200, 190))
    rellipse(404, 496, 40, 34, 14, TONGUE, INK, 5)
    curve((404, 472), (410, 496), (420, 518), 6, (206, 74, 96))
    ellipse(392, 392, 40, 28, INK)                  # nose
    ellipse(378, 382, 13, 9, (120, 110, 120))
    ellipse(252, 424, 30, 20, PINK)                 # blush
    ellipse(492, 404, 28, 19, PINK)


def raccoon():
    # big striped tail dangling down beside the dog's arm, tip curled up
    pts = [(592, 496), (536, 566), (512, 648), (528, 716), (578, 738)]
    cols = [RAC_D, RAC, RAC_D, RAC]
    for i in range(4):
        curve(pts[i], ((pts[i][0] + pts[i + 1][0]) / 2 - 10,
                       (pts[i][1] + pts[i + 1][1]) / 2),
              pts[i + 1], 58 - i * 5, cols[i], INK, 6)
    ellipse(584, 736, 27, 25, RAC_L, INK, 5)
    # dangling kicking feet
    rellipse(606, 566, 24, 44, 24, RAC_D, INK, 5)
    rellipse(688, 556, 24, 44, -18, RAC_D, INK, 5)
    # body leaning toward the jar, perched on the dog's paws
    rellipse(648, 462, 92, 104, -24, RAC, INK, 7)
    rellipse(668, 486, 58, 72, -24, RAC_L)
    # one paw clutching a stack of cookies to its chest
    cookie(716, 500, 36)
    cookie(706, 462, 34)
    curve((676, 452), (716, 478), (724, 512), 34, RAC, INK, 5)
    ellipse(726, 516, 24, 20, RAC_D, INK, 5)
    # other arm stretched deep toward the jar rim, grabbing a cookie
    curve((706, 404), (776, 356), (846, 300), 36, RAC, INK, 5)
    cookie(862, 282, 30)
    ellipse(848, 302, 26, 22, RAC_D, INK, 5)
    # head
    poly([(624, 268), (600, 196), (668, 224)], RAC, INK, 6)   # ears
    poly([(742, 240), (782, 178), (796, 252)], RAC, INK, 6)
    poly([(630, 248), (620, 214), (652, 230)], PINK)
    poly([(752, 234), (776, 200), (784, 240)], PINK)
    ellipse(702, 316, 96, 84, RAC, INK, 7)
    # bandit mask
    rellipse(706, 306, 92, 40, -6, RAC_D)
    ellipse(702, 366, 62, 44, RAC_L)                # muzzle / stuffed cheeks
    ellipse(648, 356, 34, 30, RAC_L)
    ellipse(756, 350, 34, 30, RAC_L)
    # smug closed happy eyes inside the mask
    arc(664, 308, 22, 15, 165, 9, WHITE)
    arc(744, 300, 22, 15, 165, 9, WHITE)
    ellipse(706, 344, 17, 13, INK)                  # nose
    arc(706, 352, 34, 25, 155, 8, INK)              # smug grin
    cookie(748, 384, 24)                            # cookie in cheek corner
    ellipse(636, 384, 20, 14, PINK)
    # crumbs flying off the heist
    for cx, cy, r in ((800, 210, 8), (758, 168, 6), (838, 158, 7),
                      (700, 150, 6), (790, 420, 7), (664, 586, 6)):
        ellipse(cx, cy, r, r, COOKIE_D)
    sparkle(776, 238, 20)
    sparkle(600, 300, 16)
    sparkle(940, 180, 18)


def foreground():
    # fallen cookies + crumbs on the floor, lid rolling away
    cookie(120, 972, 30)
    cookie(700, 966, 28)
    cookie(790, 992, 24)
    rellipse(884, 962, 46, 18, 12, RED, INK, 5)
    ellipse(884, 950, 12, 10, GOLD, INK, 4)
    # a donut escaping across the floor, sprinkles and all
    ellipse(668, 906, 36, 28, COOKIE, INK, 5)
    ellipse(668, 900, 36, 26, DONUT)
    ellipse(668, 900, 12, 9, FLOOR, INK, 3)
    for dx, dy in ((-20, -8), (16, -12), (22, 6), (-10, 8)):
        line(668 + dx, 900 + dy, 676 + dx, 896 + dy, 5, WHITE)
    arc(612, 906, 30, 140, 250, 7, CREAM)
    for cx, cy in ((180, 930), (640, 926), (756, 940), (500, 980)):
        ellipse(cx, cy, 7, 6, COOKIE_D)
    # hearts of pure dopey joy above the dog
    for hx, hy, s in ((150, 120, 20), (560, 150, 16)):
        ellipse(hx - s * 0.55, hy, s * 0.62, s * 0.62, PINK, INK, 4)
        ellipse(hx + s * 0.55, hy, s * 0.62, s * 0.62, PINK, INK, 4)
        poly([(hx - s * 1.05, hy + s * 0.3), (hx + s * 1.05, hy + s * 0.3),
              (hx, hy + s * 1.5)], PINK, INK, 4)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    counter_and_jar()
    dog_tail_and_body()
    dog_arms()
    raccoon()
    dog_head()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
