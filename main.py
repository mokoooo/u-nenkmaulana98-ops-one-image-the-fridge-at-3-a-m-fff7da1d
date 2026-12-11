#!/usr/bin/env python3
"""Draw one 1024x1024 PNG: the guilty cake, caught at 3 a.m.

Pure standard library. The scene is rasterised at 2x and box-downsampled
for anti-aliasing, then written as a deterministic PNG.
"""
import math
import os
import struct
import zlib
from pathlib import Path

SS = 2
W = H = 1024
SW = W * SS

# palette
NAVY = (13, 22, 48)
NAVY2 = (24, 38, 76)
WALL_TOP = (196, 226, 238)
WALL_BOT = (132, 178, 205)
FRAME = (225, 238, 245)
FRAME_D = (150, 180, 198)
INK = (32, 38, 58)
WHITE = (252, 253, 255)
CREAM = (255, 244, 214)
SPONGE = (250, 205, 130)
SPONGE_D = (232, 170, 92)
PINK = (244, 114, 158)
PINK_D = (214, 74, 122)
RED = (214, 40, 57)
BLUE = (52, 120, 198)
BLUE_D = (32, 84, 150)
GREEN = (74, 160, 74)
GREEN_D = (42, 116, 56)
PICKLE = (110, 190, 96)
GLASS = (205, 235, 240)
YELLOW = (250, 199, 60)
ORANGE = (244, 130, 40)
SILVER = (198, 210, 220)
SILVER_D = (140, 158, 174)
BROWN = (146, 92, 52)


class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SW * 3)

    def span(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= SW:
            return
        x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
        if x1 < x0:
            return
        base = (y * SW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            for i in range(base, base + n * 3, 3):
                self.px[i] = int(self.px[i] * (1 - a) + color[0] * a)
                self.px[i + 1] = int(self.px[i + 1] * (1 - a) + color[1] * a)
                self.px[i + 2] = int(self.px[i + 2] * (1 - a) + color[2] * a)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self.span(x0 * SS, x1 * SS, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        for yy in range(int(y0), int(y1) + 1):
            dy = 0
            if yy < y0 + r:
                dy = (y0 + r) - yy
            elif yy > y1 - r:
                dy = yy - (y1 - r)
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            for y in range(yy * SS, yy * SS + SS):
                self.span((x0 + inset) * SS, (x1 - inset) * SS, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            for y in range(yy * SS, yy * SS + SS):
                self.span((cx - dx) * SS, (cx + dx) * SS, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if y1 == y2:
                    continue
                if min(y1, y2) <= yy < max(y1, y2):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for y in range(yy * SS, yy * SS + SS):
                    self.span(xs[i] * SS, xs[i + 1] * SS, y, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, alpha)

    def outline_ellipse(self, cx, cy, rx, ry, width, color):
        steps = 140
        prev = None
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def eyes(c, x, y, gap, look_x, look_y, angry=False, wide=False, r=14):
    if wide:
        r = 17
    for s in (-1, 1):
        cx = x + s * gap
        c.ellipse(cx, y, r, r + 4, WHITE)
        c.outline_ellipse(cx, y, r, r + 4, 3, INK)
        c.circle(cx + look_x, y + look_y, 6, INK)
        c.circle(cx + look_x + 2, y + look_y - 2, 2, WHITE)
        if angry:
            c.line(cx + s * 17, y - 34, cx - s * 15, y - 19, 8, INK)


def draw():
    c = Canvas()
    # night kitchen backdrop
    c.rect(0, 0, 1023, 1023, NAVY)
    for i in range(46):
        x = (i * 173) % 1024; y = (i * 97) % 1024
        if 60 < x < 964 and 40 < y < 984:
            continue
        c.circle(x, y, 2, (150, 175, 220))
    # fridge body + open interior
    c.rrect(58, 34, 966, 990, 42, FRAME_D)
    c.rrect(74, 50, 950, 974, 34, FRAME)
    for yy in range(78, 947):
        t = (yy - 78) / 868
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        c.rect(104, yy, 920, yy, col)
    c.rrect(104, 78, 920, 946, 22, WALL_TOP, alpha=0)  # no-op keeps corners soft in code path
    # side walls shading
    c.poly([(104, 78), (150, 120), (150, 900), (104, 946)], (160, 200, 220))
    c.poly([(920, 78), (874, 120), (874, 900), (920, 946)], (148, 190, 212))
    # top light + spotlight cone
    c.rrect(452, 92, 572, 122, 14, YELLOW)
    c.rrect(452, 92, 572, 122, 14, WHITE, alpha=70)
    c.poly([(470, 122), (554, 122), (760, 690), (264, 690)], (255, 240, 170), alpha=52)
    # clock showing 3:00, moon magnet
    c.circle(812, 176, 56, WHITE)
    c.outline_ellipse(812, 176, 56, 56, 7, INK)
    for a in range(0, 360, 30):
        r1 = 44
        c.circle(812 + r1 * math.cos(math.radians(a)), 176 + r1 * math.sin(math.radians(a)), 3, INK)
    c.line(812, 176, 812, 140, 8, INK)          # minute hand up
    c.line(812, 176, 848, 176, 10, RED)         # hour hand at 3
    c.circle(812, 176, 7, INK)
    c.circle(196, 176, 34, YELLOW)
    c.circle(214, 164, 30, (183, 217, 233))     # crescent cut
    c.circle(262, 140, 7, YELLOW); c.circle(150, 250, 5, YELLOW)

    # ---- milk carton (left, accusing) ----
    c.poly([(150, 330), (205, 272), (300, 272), (300, 330)], BLUE_D)      # gable side
    c.poly([(122, 330), (150, 330), (205, 272), (178, 272)], BLUE)
    c.rrect(122, 330, 300, 662, 12, WHITE)
    c.rect(122, 330, 300, 392, BLUE)
    c.ellipse(211, 552, 56, 62, (210, 232, 250))
    c.poly([(211, 500), (244, 556), (178, 556)], BLUE)
    c.circle(211, 562, 34, BLUE)
    c.circle(198, 552, 10, WHITE)
    eyes(c, 211, 452, 34, 7, 0, angry=True)
    c.line(190, 492, 232, 492, 7, INK)          # flat annoyed mouth
    c.line(140, 580, 104, 640, 17, WHITE)       # other arm on hip-ish

    # ---- pickle jar (right, accusing) ----
    c.rrect(738, 318, 912, 362, 10, GREEN_D)    # lid
    for x in range(752, 906, 22):
        c.rect(x, 322, x + 7, 358, GREEN)
    c.rrect(726, 362, 924, 662, 26, GLASS, alpha=215)
    for i, x in enumerate((770, 825, 878)):
        c.ellipse(x, 520, 34, 128, PICKLE if i != 1 else GREEN)
        for dy in (-70, -25, 25, 70):
            c.circle(x + (10 if dy % 2 else -10), 520 + dy, 5, GREEN_D)
    eyes(c, 825, 452, 30, -7, 0, angry=True)
    c.ellipse(825, 500, 15, 19, INK)            # shocked O mouth (middle pickle)
    c.rrect(726, 362, 924, 662, 26, WHITE, alpha=38)
    c.line(742, 392, 742, 620, 10, WHITE, alpha=120)  # glass shine
    c.line(730, 376, 730, 648, 6, (140, 185, 200))
    c.line(920, 376, 920, 648, 6, (140, 185, 200))
    c.line(736, 656, 914, 656, 6, (140, 185, 200))
    c.line(730, 512, 636, 458, 20, PICKLE)      # pointing arm
    c.circle(630, 456, 16, PICKLE)
    c.line(630, 456, 598, 448, 11, PICKLE)
    c.outline_ellipse(630, 456, 16, 16, 3, GREEN_D)


    # ---- the guilty cake (centre) ----
    c.ellipse(512, 686, 252, 40, (120, 160, 190))       # plate shadow
    c.ellipse(512, 674, 248, 42, WHITE)                  # plate
    c.ellipse(512, 670, 196, 30, (214, 232, 242))
    c.rrect(338, 438, 686, 664, 26, SPONGE)              # cake body
    c.rect(338, 548, 686, 586, CREAM)                    # cream layer
    c.rect(338, 618, 686, 664, SPONGE_D)
    c.ellipse(512, 442, 178, 52, PINK)                   # frosting top
    for x, ln in ((356, 44), (410, 66), (470, 40), (536, 62), (598, 42), (652, 56)):
        c.rrect(x, 438, x + 34, 438 + ln, 16, PINK)     # drips
    # a few big crumbs scattered where the slice was eaten
    for x, y, r in ((648, 470, 8), (636, 512, 7), (652, 556, 8)):
        c.circle(x, y, r, SPONGE_D)
    # cherry, knocked sideways
    c.line(452, 398, 486, 356, 7, BROWN)
    c.circle(446, 410, 30, RED)
    c.circle(436, 398, 9, (255, 150, 150))
    # guilty face: wide eyes darting sideways, raised brows, wavy mouth
    eyes(c, 500, 528, 42, -9, -3, wide=True)
    c.line(434, 472, 476, 458, 8, INK)
    c.line(524, 458, 566, 472, 8, INK)
    pts = [(468 + i * 8, 592 + (7 if i % 2 else -7)) for i in range(9)]
    for a, b in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], 7, INK)
    c.ellipse(416, 566, 24, 13, PINK, alpha=150)         # blush
    c.ellipse(584, 566, 24, 13, PINK, alpha=150)
    # crumbs on its cheek and chin -- the evidence
    for x, y, r in ((560, 560, 7), (580, 578, 5), (545, 584, 6), (596, 552, 5), (500, 622, 6)):
        c.circle(x, y, r, SPONGE_D)
    # one arm shrugging, the other behind its back holding the fork
    c.line(344, 560, 282, 612, 19, SPONGE)
    c.circle(276, 616, 16, SPONGE)
    c.line(676, 580, 712, 628, 19, SPONGE)
    c.circle(714, 632, 16, SPONGE)
    # crumb trail on the plate
    for x, y, r in ((640, 676, 6), (672, 688, 5), (706, 682, 7), (600, 690, 5)):
        c.circle(x, y, r, SPONGE_D)

    # the fork, held behind the cake's back: handle ends in its right hand,
    # tines up against the pickle jar, frosting still smeared on them
    c.line(714, 632, 738, 424, 23, SILVER_D)
    c.line(714, 632, 738, 424, 13, SILVER)
    for dx in (-24, -8, 8, 24):
        c.line(738 + dx, 424, 744 + dx, 336, 11, SILVER_D)
        c.line(738 + dx, 424, 744 + dx, 336, 6, SILVER)
    c.line(712, 426, 764, 426, 14, SILVER_D)
    c.ellipse(738, 392, 30, 19, PINK)
    c.ellipse(724, 410, 13, 10, PINK)
    c.circle(714, 632, 17, SPONGE)              # hand gripping the handle
    c.outline_ellipse(714, 632, 17, 17, 3, SPONGE_D)

    # accusing arms drawn in front, outlined so they read at thumbnail size
    c.line(292, 528, 366, 562, 27, INK)
    c.line(292, 528, 366, 562, 18, WHITE)
    c.circle(372, 557, 18, WHITE)
    c.outline_ellipse(372, 557, 18, 18, 4, INK)
    c.line(372, 557, 404, 557, 12, WHITE)
    c.line(732, 528, 660, 562, 27, GREEN_D)
    c.line(732, 528, 660, 562, 18, PICKLE)
    c.circle(654, 559, 17, PICKLE)
    c.outline_ellipse(654, 559, 17, 17, 4, GREEN_D)
    c.line(654, 559, 622, 559, 12, PICKLE)

    # glass shelf
    c.rect(116, 700, 908, 712, (220, 242, 250), alpha=190)
    c.rect(116, 712, 908, 718, FRAME_D)
    # ---- bottom shelf witnesses ----
    # egg carton, eggs staring up
    c.rrect(150, 836, 356, 912, 14, (196, 164, 120))
    for i, x in enumerate((196, 253, 310)):
        c.ellipse(x, 820, 34, 44, CREAM)
        eyes(c, x, 818, 12, 0, -5, r=10)
    # leftover tub with a sleepy lid, centre
    c.rrect(430, 806, 610, 916, 16, (240, 248, 252))
    c.rrect(418, 782, 622, 818, 14, ORANGE)
    eyes(c, 520, 862, 30, 0, -7)
    c.ellipse(520, 896, 13, 9, INK)             # yawning
    # cheese wedge, right, also pointing up at the cake
    c.poly([(700, 916), (700, 800), (884, 916)], YELLOW)
    c.poly([(700, 800), (884, 916), (884, 916)], YELLOW)
    for x, y, r in ((756, 872, 17), (820, 896, 13), (736, 902, 10)):
        c.circle(x, y, r, (226, 168, 44))
    eyes(c, 782, 852, 26, -5, -6)
    c.line(716, 846, 664, 776, 16, YELLOW)
    c.circle(660, 770, 14, YELLOW)
    # cold mist
    for cx, cy, rx in ((300, 934, 190), (640, 940, 230), (850, 928, 130)):
        c.ellipse(cx, cy, rx, 22, WHITE, alpha=70)
    # door edge hint on the right (open fridge)
    c.rrect(928, 120, 962, 920, 16, FRAME)
    c.rect(940, 420, 952, 620, FRAME_D)
    return c


def png_bytes(c):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((c.px[i0 + ch] + c.px[i0 + 3 + ch] +
                            c.px[i1 + ch] + c.px[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(png_bytes(draw()))
    os.chmod(target, 0o644)


if __name__ == "__main__":
    main()
