#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot.

A focused octopus chef runs a busy ramen kitchen, drawn entirely with a
small standard-library rasterizer (zlib/struct PNG writer, no Pillow).
Writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def blend(c, d, a):
    return (c[0] * a + d[0] * (255 - a)) // 255, \
           (c[1] * a + d[1] * (255 - a)) // 255, \
           (c[2] * a + d[2] * (255 - a)) // 255


def span(y, x1, x2, c, a=255):
    y = int(y)
    if y < 0 or y >= H:
        return
    x1 = max(0, int(x1)); x2 = min(W - 1, int(x2))
    if x2 < x1:
        return
    i = (y * W + x1) * 3
    if a >= 255:
        buf[i:i + (x2 - x1 + 1) * 3] = bytes(c) * (x2 - x1 + 1)
    else:
        for x in range(x1, x2 + 1):
            j = (y * W + x) * 3
            buf[j:j + 3] = bytes(blend(c, buf[j:j + 3], a))


def rect(x1, y1, x2, y2, c, a=255):
    for y in range(int(y1), int(y2) + 1):
        span(y, x1, x2, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def ring(cx, cy, rx, ry, wdt, c, a=255):
    # outline by stamping small circles along the ellipse path
    steps = max(24, int(2 * math.pi * max(rx, ry) / max(2, wdt * 0.5)))
    for i in range(steps + 1):
        t = 2 * math.pi * i / steps
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), wdt / 2, c, a)


def line(x1, y1, x2, y2, wdt, c, a=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.5, wdt * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, wdt / 2, c, a)


def bez(p0, p1, p2, p3, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def stroke(pts, w0, w1, c, a=255):
    n = len(pts) - 1
    for i, (x, y) in enumerate(pts):
        circle(x, y, (w0 + (w1 - w0) * i / n) / 2, c, a)


def poly(pts, c, a=255):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c, a)


# palette
INK = (58, 32, 40)
CORAL = (244, 120, 110)
CORAL_D = (214, 84, 92)
CORAL_L = (255, 168, 150)
CREAM = (255, 240, 214)
WOOD = (146, 90, 52)
WOOD_D = (104, 60, 36)
WOOD_L = (190, 128, 74)
RED = (196, 48, 52)
TEAL = (38, 92, 96)
GOLD = (246, 184, 76)
BROTH = (250, 196, 96)
NOODLE = (255, 226, 150)


def background():
    # warm vertical gradient wall
    top, mid, bot = (52, 44, 66), (128, 66, 58), (196, 108, 62)
    for y in range(H):
        t = y / H
        if t < 0.5:
            c = blend(mid, top, int(t * 2 * 255))
        else:
            c = blend(bot, mid, int((t - 0.5) * 2 * 255))
        span(y, 0, W - 1, c)
    # wall planks
    for x in range(0, W, 128):
        rect(x, 120, x + 4, 760, (0, 0, 0), 46)
    # glowing halo behind the chef
    for r, a in ((430, 26), (350, 34), (275, 42)):
        circle(512, 430, r, (255, 196, 110), a)
    # noren curtain across the top
    for i in range(5):
        x = 62 + i * 184
        rect(x, 0, x + 168, 128, TEAL)
        rect(x, 112, x + 168, 128, (26, 66, 70))
        circle(x + 84, 60, 34, CREAM)
        circle(x + 84, 60, 25, TEAL)
        circle(x + 84, 60, 10, RED)
    rect(0, 128, W, 140, WOOD_D)
    # hanging lanterns
    for cx, cy, c in ((118, 252, RED), (906, 252, GOLD)):
        line(cx, 140, cx, cy - 58, 5, INK)
        for r, a in ((92, 30), (70, 40)):
            circle(cx, cy, r, (255, 190, 100), a)
        ellipse(cx, cy, 52, 62, c)
        ellipse(cx - 14, cy - 16, 26, 40, blend((255, 255, 255), c, 70))
        for dy in (-34, -12, 12, 34):
            ring(cx, cy + dy, 50 - abs(dy) * 0.35, 8, 3, blend(INK, c, 90))
        rect(cx - 20, cy - 68, cx + 20, cy - 56, INK)
        rect(cx - 20, cy + 56, cx + 20, cy + 68, INK)
        line(cx, cy + 68, cx, cy + 96, 4, GOLD)
        circle(cx, cy + 100, 7, GOLD)


def shelf(x, y, flip=1):
    rect(x - 95, y, x + 95, y + 14, WOOD_D)
    rect(x - 95, y, x + 95, y + 5, WOOD_L)
    # jars
    for dx, c, h in ((-62, (226, 160, 84), 58), (-8, (120, 178, 160), 72),
                     (48, (214, 96, 84), 52)):
        rect(x + dx - 22, y - h, x + dx + 22, y, c)
        ellipse(x + dx, y - h, 22, 8, blend((255, 255, 255), c, 60))
        rect(x + dx - 16, y - h - 12, x + dx + 16, y - h - 2, WOOD_D)
        rect(x + dx - 22, y - h + 16, x + dx + 22, y - h + 30, CREAM, 200)


def steam(cx, cy, scale=1.0, a=150):
    for dx, ph in ((-26, 0.0), (24, 2.4)):
        for i in range(9):
            t = i / 8
            x = cx + dx * scale * (1 - t * 0.4) + math.sin(t * 3.6 + ph) * 12 * scale
            y = cy - t * 118 * scale
            rx = (15 + t * 17) * scale
            ellipse(x, y, rx, rx * 0.62, (255, 248, 238),
                    int(a * 0.16 * (1 - t * 0.55)))


def bowl(cx, cy, r, body=RED, toppings=True):
    # shadow, foot, body, rim, broth
    ellipse(cx, cy + r * 0.80, r * 0.92, r * 0.15, (0, 0, 0), 70)
    poly([(cx - r * 0.36, cy + r * 0.58), (cx + r * 0.36, cy + r * 0.58),
          (cx + r * 0.28, cy + r * 0.80), (cx - r * 0.28, cy + r * 0.80)], INK)
    for i in range(41):
        t = i / 40
        yy = cy + t * r * 0.66
        half = r * (1 - 0.62 * t * t)
        span(yy, cx - half, cx + half, blend((255, 255, 255), body, int(34 * (1 - t))))
    # shaded right flank + a cream stripe band
    for i in range(41):
        t = i / 40
        yy = cy + t * r * 0.66
        half = r * (1 - 0.62 * t * t)
        span(yy, cx + half * 0.45, cx + half, (0, 0, 0), 36)
        if 0.30 < t < 0.42:
            span(yy, cx - half, cx + half, CREAM, 215)
    ellipse(cx, cy, r, r * 0.30, INK)
    ellipse(cx, cy, r * 0.94, r * 0.26, CREAM)
    ellipse(cx, cy, r * 0.86, r * 0.22, BROTH)
    if toppings:
        # noodle swirls
        for dx, dy, rr in ((-0.38, 0, 0.30), (0.05, 0.04, 0.36), (0.45, -0.02, 0.26)):
            ring(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.42, 7, NOODLE)
            ring(cx + dx * r, cy + dy * r, rr * r * 0.55, rr * r * 0.24, 6, NOODLE)
        # egg half
        ellipse(cx - r * 0.52, cy - r * 0.06, r * 0.20, r * 0.13, (255, 252, 244))
        ellipse(cx - r * 0.52, cy - r * 0.06, r * 0.10, r * 0.07, (250, 168, 40))
        # narutomaki swirl
        circle(cx + r * 0.58, cy + r * 0.03, r * 0.13, (255, 252, 244))
        ring(cx + r * 0.58, cy + r * 0.03, r * 0.075, r * 0.075, 5, (244, 120, 160))
        # spring onion flecks
        for dx, dy in ((-0.2, -0.1), (0.25, 0.1), (0.0, -0.14), (0.4, 0.12), (-0.65, 0.08)):
            circle(cx + dx * r, cy + dy * r, 6, (84, 178, 92))


def tentacle(pts, w0=64, w1=34, c=CORAL):
    stroke(pts, w0 + 10, w1 + 10, CORAL_D)          # outline pass
    stroke(pts, w0, w1, c)
    # top highlight
    hi = [(x - 8, y - 10) for x, y in pts]
    stroke(hi, w0 * 0.42, w1 * 0.42, CORAL_L, 120)
    # suckers along the underside
    n = len(pts)
    for i in range(6, n - 2, 7):
        x, y = pts[i]
        wdt = w0 + (w1 - w0) * i / n
        circle(x + 6, y + wdt * 0.22, wdt * 0.16, CREAM, 190)
        circle(x + 6, y + wdt * 0.22, wdt * 0.08, CORAL_D, 160)


def octopus():
    # ---- back arms (behind body) ----
    # arm 1: up-left, ladle over the big pot
    tentacle(bez((392, 470), (300, 400), (268, 330), (238, 300)), 60, 30)
    # arm 2: left, stirring the pot
    tentacle(bez((378, 560), (300, 560), (262, 600), (250, 648)), 62, 32)
    # arm 3: up-right, sprinkling spring onions
    tentacle(bez((632, 460), (716, 380), (748, 318), (762, 278)), 60, 30)
    # arm 4: right, holding a serving bowl high
    tentacle(bez((646, 545), (760, 540), (826, 560), (862, 600)), 62, 34)

    # ---- body / head ----
    ellipse(512, 640, 196, 150, CORAL_D)             # lower body shade
    ellipse(512, 470, 205, 215, CORAL)               # head
    ellipse(452, 392, 140, 150, CORAL_L, 110)        # light from lanterns
    ellipse(512, 640, 196, 120, CORAL)
    # head spots
    for x, y, r in ((392, 330, 16), (636, 318, 13), (664, 392, 10), (366, 420, 11)):
        circle(x, y, r, CORAL_D, 130)
    # apron
    poly([(428, 586), (596, 586), (636, 776), (388, 776)], CREAM)
    poly([(428, 586), (596, 586), (606, 640), (418, 640)], (240, 224, 196))
    line(466, 586, 512, 622, 13, TEAL)               # apron collar V
    line(558, 586, 512, 622, 13, TEAL)
    line(428, 586, 596, 586, 8, TEAL)
    circle(512, 690, 30, TEAL)
    circle(512, 690, 21, CREAM)
    circle(512, 690, 9, RED)
    rect(452, 724, 572, 732, TEAL)
    rect(560, 736, 616, 786, (240, 224, 196))         # apron pocket
    rect(560, 736, 616, 746, TEAL)
    line(578, 736, 584, 712, 7, WOOD_D)               # spare chopsticks
    line(592, 736, 604, 714, 7, WOOD_D)

    # ---- face: focused, eyes on the pot ----
    for cx in (442, 582):
        ellipse(cx, 478, 42, 48, (255, 252, 246))
        ellipse(cx - 13, 492, 20, 25, INK)           # pupils down-left
        circle(cx - 20, 482, 7, (255, 255, 255))
        circle(cx - 6, 500, 4, (255, 255, 255), 200)
    line(398, 416, 478, 442, 17, INK)                # determined brows
    line(626, 416, 546, 442, 17, INK)
    ellipse(382, 548, 34, 20, (250, 130, 130), 150)  # cheeks
    ellipse(642, 548, 34, 20, (250, 130, 130), 150)
    # small concentrated mouth
    ring(512, 562, 17, 13, 8, INK)
    ellipse(512, 566, 10, 7, (150, 60, 70))

    # ---- hachimaki headband ----
    band = bez((322, 372), (420, 300), (604, 300), (702, 372))
    stroke(band, 66, 66, INK)
    stroke(band, 54, 54, (252, 248, 238))
    circle(512, 318, 27, RED)
    circle(512, 318, 27, RED)
    ring(512, 318, 27, 27, 5, (160, 34, 40))
    # knot + tails on the right
    circle(700, 368, 24, (252, 248, 238))
    poly([(706, 380), (772, 430), (742, 462), (692, 412)], (252, 248, 238))
    poly([(692, 392), (736, 478), (700, 496), (668, 420)], (240, 232, 216))
    circle(700, 368, 10, RED)

    # ---- front arms ----
    # arm 5: left-down, sliding a finished bowl along the counter
    tentacle(bez((400, 660), (318, 700), (262, 726), (216, 742)), 60, 34)
    # arm 6: right-down, chopsticks lifting noodles
    tentacle(bez((628, 660), (712, 692), (764, 700), (806, 692)), 60, 32)
    # arm 7: lower-left, holding an order ticket
    tentacle(bez((452, 730), (392, 758), (340, 748), (306, 724)), 56, 30)
    # arm 8: lower-right, ringing the service bell
    tentacle(bez((576, 730), (638, 764), (686, 760), (718, 742)), 56, 30)


def props():
    # big stock pot, left
    ellipse(238, 700, 150, 34, (0, 0, 0), 70)
    poly([(108, 588), (368, 588), (344, 706), (132, 706)], (70, 74, 92))
    poly([(108, 588), (180, 588), (168, 706), (132, 706)], (96, 102, 124))
    ellipse(238, 588, 132, 34, INK)
    ellipse(238, 588, 120, 29, BROTH)
    for dx, rr in ((-52, 42), (18, 52), (72, 34)):
        ring(238 + dx, 588, rr, rr * 0.30, 8, NOODLE)
    for dx, dy in ((-80, -8), (-10, 10), (55, -12), (92, 6)):
        circle(238 + dx, 588 + dy, 7, (84, 178, 92))
    rect(96, 612, 122, 640, INK)                     # handles
    rect(354, 612, 380, 640, INK)
    steam(238, 545, 1.05, 165)
    # ladle in arm 1, dripping broth
    line(238, 300, 252, 470, 13, WOOD_D)
    ellipse(254, 492, 44, 30, (120, 126, 146))
    ellipse(254, 484, 38, 22, BROTH)
    for x, y in ((238, 540), (262, 560), (248, 528)):
        ellipse(x, y, 6, 11, BROTH)
    # stirring spoon in arm 2
    line(250, 648, 300, 566, 12, WOOD_D)
    ellipse(306, 560, 26, 17, WOOD_L)
    # spring onions raining from arm 3
    for x, y in ((742, 330), (776, 356), (726, 392), (788, 412), (752, 448), (806, 452)):
        circle(x, y, 8, (84, 178, 92))
        circle(x, y, 4, (190, 240, 190))
    # plate of halved eggs balanced on arm 4
    ellipse(868, 566, 86, 20, INK)
    ellipse(868, 560, 86, 20, CREAM)
    ellipse(868, 558, 72, 15, (240, 224, 196))
    for dx in (-44, 0, 44):
        ellipse(868 + dx, 546, 24, 17, (255, 252, 244))
        ellipse(868 + dx, 546, 12, 9, (250, 168, 40))
        circle(868 + dx - 4, 542, 3, (255, 226, 160))
    # finished bowl under arm 5
    bowl(206, 748, 80, RED)
    steam(206, 712, 0.42, 120)
    # noodle lift under arm 6 chopsticks
    bowl(812, 748, 96, (52, 84, 140))
    for i in range(7):
        x = 772 + i * 13
        pts = []
        for j in range(31):
            t = j / 30
            pts.append((x + math.sin(t * 6.0 + i * 1.3) * 7 * t,
                        716 - t * 128))
        stroke(pts, 7, 6, NOODLE)
    line(806, 692, 862, 584, 9, WOOD_D)              # chopsticks
    line(820, 700, 884, 606, 9, WOOD_D)
    steam(812, 700, 0.55, 110)
    # order ticket in arm 7
    poly([(248, 650), (322, 664), (310, 748), (236, 734)], CREAM)
    poly([(248, 650), (322, 664), (320, 682), (246, 668)], (240, 224, 196))
    for i in range(3):
        line(256, 690 + i * 17, 308, 702 + i * 17, 6, (170, 150, 130))
    circle(284, 666, 9, RED)
    # service bell under arm 8
    ellipse(724, 796, 52, 13, (0, 0, 0), 70)
    ellipse(724, 782, 48, 32, GOLD)
    ellipse(706, 768, 20, 13, (255, 232, 170))
    rect(670, 790, 778, 802, INK)
    circle(724, 746, 10, INK)
    for r in (64, 84):
        ring(724, 782, r, r * 0.62, 5, GOLD, 120)


def counter_and_customers():
    # counter top + front
    rect(0, 792, W, 836, WOOD_L)
    rect(0, 792, W, 802, (226, 168, 104))
    rect(0, 836, W, H, WOOD)
    for x in range(64, W, 128):
        rect(x, 836, x + 5, H, WOOD_D, 160)
    rect(0, 836, W, 848, WOOD_D)
    # hanging menu boards on the counter front
    for cx in (300, 512, 724):
        rect(cx - 62, 878, cx + 62, 972, (66, 44, 40))
        rect(cx - 52, 888, cx + 52, 962, CREAM)
        circle(cx, 916, 17, RED)
        circle(cx, 916, 10, CREAM)
        for i in range(2):
            line(cx - 34, 944 + i * 13, cx + 34, 944 + i * 13, 6, (170, 150, 130))
    # customer silhouettes, backs of heads at the corners (bustling!)
    # cat customer, bottom-left
    poly([(58, 880), (86, 806), (128, 866)], (44, 40, 58))
    poly([(150, 866), (196, 808), (214, 888)], (44, 40, 58))
    ellipse(136, 946, 96, 92, (44, 40, 58))
    ellipse(104, 906, 52, 44, (70, 64, 88), 160)
    # rabbit customer, bottom-right
    ellipse(872, 838, 26, 86, (58, 48, 66))
    ellipse(936, 838, 26, 86, (58, 48, 66))
    ellipse(872, 846, 12, 58, (214, 140, 160))
    ellipse(936, 846, 12, 58, (214, 140, 160))
    ellipse(904, 952, 92, 88, (58, 48, 66))
    ellipse(872, 914, 48, 40, (88, 76, 98), 160)
    # their bowls on the counter edge
    bowl(300, 800, 62, TEAL)


def finish():
    # floating sparkles / warmth motes
    for x, y, r in ((168, 430, 9), (858, 404, 8), (700, 208, 7), (330, 214, 7),
                    (120, 620, 7), (918, 640, 8), (452, 176, 6), (596, 700, 6)):
        line(x - r, y, x + r, y, 5, GOLD, 200)
        line(x, y - r, x, y + r, 5, GOLD, 200)
        circle(x, y, 4, (255, 240, 200))
    # vignette
    for i in range(26):
        a = int(120 * (1 - i / 26))
        rect(0, i * 2, W, i * 2 + 1, (20, 10, 16), a // 3)
        rect(0, H - i * 2 - 2, W, H - i * 2 - 1, (20, 10, 16), a // 2)
        rect(i * 2, 0, i * 2 + 1, H, (20, 10, 16), a // 3)
        rect(W - i * 2 - 2, 0, W - i * 2 - 1, H, (20, 10, 16), a // 3)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    shelf(140, 470)
    shelf(884, 470)
    octopus()
    counter_and_customers()
    props()
    finish()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
