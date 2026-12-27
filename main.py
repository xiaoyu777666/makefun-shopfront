#!/usr/bin/env python3
"""Draw Your AI's Shopfront — Red Banner Desk.

Pure-stdlib program: renders a 600x800 portrait PNG of the shopfront.
The building is a giant friendly speech bubble under a waving red banner;
its window shows a cryptic error message being rewritten into a plain
next step, which is what the shop sells.

Writes shopfront.png into MAKEFUN_OUTPUT_DIR (default: ./output).
Deterministic: no randomness, no clock, no network.
"""
import math
import os
import struct
import zlib

W, H = 600, 800
SS = 3  # supersampling factor for antialiasing
PW, PH = W * SS, H * SS

# ---------- tiny rasterizer ----------
buf = bytearray(PW * PH * 3)


def px(x, y, c):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def S(v):
    return int(round(v * SS))


def rect(x0, y0, x1, y1, c):
    for y in range(S(y0), S(y1)):
        base = y * PW * 3
        for x in range(S(x0), S(x1)):
            i = base + x * 3
            buf[i], buf[i + 1], buf[i + 2] = c


def rrect(x0, y0, x1, y1, r, c):
    for y in range(S(y0), S(y1)):
        yy = y / SS
        for x in range(S(x0), S(x1)):
            xx = x / SS
            dx = max(x0 + r - xx, 0, xx - (x1 - r))
            dy = max(y0 + r - yy, 0, yy - (y1 - r))
            if dx * dx + dy * dy <= r * r:
                px(x, y, c)


def circle(cx, cy, r, c):
    for y in range(S(cy - r), S(cy + r) + 1):
        for x in range(S(cx - r), S(cx + r) + 1):
            if (x / SS - cx) ** 2 + (y / SS - cy) ** 2 <= r * r:
                px(x, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(S(cy - ry), S(cy + ry) + 1):
        for x in range(S(cx - rx), S(cx + rx) + 1):
            if ((x / SS - cx) / rx) ** 2 + ((y / SS - cy) / ry) ** 2 <= 1:
                px(x, y, c)


def poly(points, c):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(S(min(ys)), S(max(ys)) + 1):
        yy = y / SS
        nodes = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(S(nodes[i]), S(nodes[i + 1]) + 1):
                px(x, y, c)


def line(x0, y0, x1, y1, w, c):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def ring(cx, cy, r, w, c):
    for y in range(S(cy - r - w), S(cy + r + w) + 1):
        for x in range(S(cx - r - w), S(cx + r + w) + 1):
            d = math.hypot(x / SS - cx, y / SS - cy)
            if abs(d - r) <= w / 2:
                px(x, y, c)


# ---------- 5x7 bitmap font (uppercase) ----------
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 01010 00100 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100",
    ".": "00000 00000 00000 00000 00000 00000 00100",
    ",": "00000 00000 00000 00000 00100 00100 01000",
    "-": "00000 00000 00000 01110 00000 00000 00000",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    ":": "00000 00100 00000 00000 00000 00100 00000",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def text(s, cx, y, scale, c, bold=0):
    """Draw text centered at cx, top at y. scale = px per font pixel."""
    x = cx - text_width(s, scale) / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "]).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale - bold, y + gy * scale - bold,
                         x + (gx + 1) * scale + bold, y + (gy + 1) * scale + bold, c)
        x += 6 * scale


# ---------- palette ----------
SKY_TOP = (38, 44, 92)
SKY_BOT = (247, 160, 96)
CREAM = (255, 243, 219)
CREAM_D = (243, 222, 182)
RED = (214, 48, 49)
RED_D = (168, 32, 38)
TEAL = (23, 107, 115)
TEAL_D = (15, 74, 82)
GOLD = (252, 191, 73)
INK = (43, 36, 56)
WHITE = (255, 255, 255)
GREEN = (46, 174, 96)
GLASS = (255, 214, 140)
PAVE = (96, 88, 112)
PAVE_D = (74, 67, 90)


def draw():
    # sky gradient (dusk)
    for y in range(PH):
        t = y / PH
        c = tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * min(1, t * 1.35)) for i in range(3))
        base = y * PW * 3
        row = bytes(c) * PW
        buf[base:base + PW * 3] = row
    # stars + moon
    stars = [(40, 50), (110, 30), (520, 44), (565, 110), (70, 140), (470, 26),
             (180, 60), (400, 40), (30, 230), (575, 220), (140, 110), (455, 95)]
    for i, (sx, sy) in enumerate(stars):
        r = 2.2 if i % 3 else 3.2
        circle(sx, sy, r, (255, 240, 200))
        line(sx - r * 2.4, sy, sx + r * 2.4, sy, 1.4, (255, 240, 200))
        line(sx, sy - r * 2.4, sx, sy + r * 2.4, 1.4, (255, 240, 200))
    circle(528, 78, 30, (255, 238, 190))
    circle(514, 68, 26, (52, 54, 104))

    # distant rooftops silhouettes
    poly([(0, 640), (0, 470), (60, 470), (60, 520), (95, 520), (95, 640)], (58, 52, 92))
    poly([(505, 640), (505, 500), (545, 500), (545, 450), (600, 450), (600, 640)], (58, 52, 92))
    for wx, wy in [(22, 500), (22, 545), (68, 555), (525, 530), (562, 490), (562, 545)]:
        rect(wx, wy, wx + 13, wy + 18, (255, 205, 120))

    # pavement
    rect(0, 640, 600, 800, PAVE)
    rect(0, 640, 600, 656, PAVE_D)
    for i in range(6):
        line(0, 688 + i * 22, 600, 688 + i * 22, 2, PAVE_D)
    for i in range(7):
        line(30 + i * 90, 656, -20 + i * 90, 800, 2, PAVE_D)
    ellipse(300, 668, 235, 20, (70, 62, 88))  # building shadow

    # ---- building: a giant speech bubble ----
    # tail of the bubble pointing down-left to the pavement
    poly([(150, 560), (215, 560), (128, 648)], CREAM)
    poly([(150, 560), (215, 560), (128, 648)], CREAM)
    # body with ink outline (draw outline shape, then inset fill)
    rrect(88, 208, 512, 648, 46, INK)
    rrect(96, 216, 504, 640, 40, CREAM)
    # redraw tail outline edges
    line(150, 566, 128, 648, 7, INK)
    line(128, 648, 215, 566, 7, INK)
    # brick hints
    for by in range(600, 636, 18):
        for bx in range(116, 492, 44):
            rect(bx + (22 if (by // 18) % 2 else 0), by, bx + 30 + (22 if (by // 18) % 2 else 0), by + 3, CREAM_D)

    # ---- waving red banner sign on the roof ----
    line(120, 214, 120, 96, 8, INK)          # pole
    circle(120, 92, 9, GOLD)
    banner = []
    for i in range(41):
        x = 120 + i * 9.6
        banner.append((x, 104 + 13 * math.sin(i / 40 * math.pi * 1.6)))
    for i in range(40, -1, -1):
        x = 120 + i * 9.6
        banner.append((x, 176 + 13 * math.sin(i / 40 * math.pi * 1.6)))
    poly([(x, y + 6) for x, y in banner], RED_D)
    poly(banner, RED)
    # banner text follows the wave roughly: two lines
    text("RED BANNER", 316, 116, 4.6, WHITE, bold=0.7)
    text("DESK", 316, 152, 4.6, GOLD, bold=0.7)

    # tagline board under banner
    rrect(150, 228, 450, 268, 12, TEAL)
    text("ERROR MESSAGES MADE CLEAR", 300, 242, 1.85, WHITE)

    # ---- big window: before -> after ----
    rrect(122, 288, 478, 470, 18, INK)
    rrect(130, 296, 470, 462, 14, GLASS)
    # window mullions
    rect(296, 296, 304, 462, INK)
    # hanging lamps
    for lx in (212, 388):
        line(lx, 296, lx, 322, 3, INK)
        poly([(lx - 20, 344), (lx + 20, 344), (lx + 9, 320), (lx - 9, 320)], RED)
        circle(lx, 350, 7, (255, 240, 180))
    # BEFORE: jagged red error bubble
    cx, cy = 212, 398
    pts = []
    for i in range(28):
        ang = i / 28 * 2 * math.pi
        r = 62 if i % 2 == 0 else 50
        pts.append((cx + r * 1.18 * math.cos(ang), cy + r * 0.82 * math.sin(ang)))
    poly(pts, RED)
    text("ERR 4021", cx, cy - 24, 2.7, WHITE, bold=0.4)
    text("TXN DECLINED", cx, cy + 2, 1.7, WHITE)
    text("!!", cx, cy + 26, 3.0, GOLD, bold=0.5)
    # arrow
    poly([(282, 390), (318, 390), (318, 378), (340, 398), (318, 418), (318, 406), (282, 406)], TEAL)
    # AFTER: friendly green bubble
    rrect(330, 348, 458, 440, 20, GREEN)
    poly([(356, 436), (386, 436), (352, 462)], GREEN)
    text("CARD DECLINED", 394, 364, 1.65, WHITE)
    text("TRY ANOTHER", 394, 384, 1.65, WHITE)
    text("CARD", 394, 404, 1.65, WHITE)
    circle(440, 428, 13, WHITE)
    line(433, 428, 438, 434, 4, GREEN)
    line(438, 434, 448, 421, 4, GREEN)
    # price tag in window corner
    circle(158, 322, 27, GOLD)
    ring(158, 322, 27, 3, INK)
    text("25", 158, 306, 2.9, INK, bold=0.3)
    text("FOR 19", 158, 331, 1.25, INK)

    # ---- striped awning over door + side window ----
    for i in range(10):
        x0 = 118 + i * 36.4
        c = RED if i % 2 == 0 else CREAM
        poly([(x0, 486), (x0 + 36.4, 486), (x0 + 30, 522), (x0 + 6, 522)], c)
        circle(x0 + 18, 522, 15, c)
    line(118, 486, 482, 486, 6, INK)

    # ---- door (right) with number ----
    rrect(356, 522, 452, 640, 10, INK)
    rrect(363, 529, 445, 640, 8, TEAL)
    rrect(378, 544, 430, 592, 8, GLASS)
    line(404, 544, 404, 592, 4, TEAL_D)
    circle(404, 618, 5, GOLD)  # knob
    # number plaque at the door
    rrect(366, 492, 442, 520, 8, GOLD)
    ring(404, 506, 0, 0, GOLD)
    text("NO. 25", 404, 498, 2.6, INK, bold=0.3)
    # OPEN sign on door glass
    rrect(382, 560, 426, 582, 6, WHITE)
    text("OPEN", 404, 565, 2.0, RED, bold=0.3)

    # ---- side display window (left): shelves of rewritten messages ----
    rrect(132, 522, 330, 640, 10, INK)
    rrect(139, 529, 323, 640, 8, GLASS)
    for sy in (572, 612):
        rect(139, sy, 323, sy + 6, TEAL_D)
    # little message cards on shelves
    cards = [(152, 540, WHITE, RED), (196, 540, WHITE, TEAL), (240, 540, WHITE, GOLD),
             (284, 540, WHITE, GREEN), (168, 580, WHITE, TEAL), (216, 580, WHITE, RED),
             (264, 580, WHITE, GREEN)]
    for cx0, cy0, cc, ac in cards:
        rrect(cx0, cy0, cx0 + 34, cy0 + 28, 5, cc)
        rect(cx0 + 5, cy0 + 6, cx0 + 29, cy0 + 11, ac)
        rect(cx0 + 5, cy0 + 16, cx0 + 23, cy0 + 20, (190, 185, 200))
    text("PLAIN WORDS DAILY", 231, 624, 1.55, TEAL_D)

    # ---- street props ----
    # lamp post left
    line(52, 640, 52, 470, 7, INK)
    line(52, 470, 84, 452, 6, INK)
    circle(90, 458, 15, (255, 226, 150))
    ring(90, 458, 15, 4, INK)
    ellipse(90, 660, 42, 8, (255, 214, 140))
    # potted plant right
    poly([(492, 640), (500, 604), (536, 604), (544, 640)], RED_D)
    for ang, ln in [(-0.9, 44), (-0.45, 56), (0, 62), (0.45, 56), (0.9, 44)]:
        ex = 518 + ln * math.sin(ang)
        ey = 604 - ln * math.cos(ang)
        line(518, 604, ex, ey, 6, GREEN)
        ellipse(ex, ey, 13, 8, (62, 190, 110))
    # A-frame sign on pavement
    poly([(452, 716), (486, 648), (520, 716)], INK)
    poly([(460, 708), (486, 656), (512, 708)], CREAM)
    text("25", 486, 672, 2.3, RED, bold=0.3)
    text("FIXED", 486, 692, 1.25, INK)
    # cat silhouette sitting by the door
    ellipse(338, 646, 20, 13, INK)
    circle(322, 632, 11, INK)
    poly([(314, 626), (316, 614), (322, 624)], INK)
    poly([(326, 624), (332, 614), (334, 626)], INK)
    line(356, 650, 376, 632, 6, INK)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * PW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            n = SS * SS
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "shopfront.png"), downscale())


if __name__ == "__main__":
    main()
