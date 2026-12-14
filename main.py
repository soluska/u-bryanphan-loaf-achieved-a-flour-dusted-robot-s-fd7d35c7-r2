#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Pure-stdlib procedural illustration. Renders at 2x and box-downscales to a
1024x1024 PNG so edges stay soft without any imaging library.
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024
CW = W * SS
buf = bytearray(CW * CW * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0.0:
            a = alpha
            buf[i] = int(buf[i] * (1 - a) + color[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    r = math.hypot(rx, ry)
    c, s = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * c + dy * s) / rx
            v = (-dx * s + dy * c) / ry
            if u * u + v * v <= 1.0:
                blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rrect(cx, cy, w, h, rad, color, alpha=1.0, rot=0.0):
    cx, cy, w, h, rad = cx * SS, cy * SS, w * SS, h * SS, rad * SS
    r = math.hypot(w, h) / 2
    c, s = math.cos(rot), math.sin(rot)
    hw, hh = w / 2 - rad, h / 2 - rad
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            dx, dy = x - cx, y - cy
            u = abs(dx * c + dy * s) - hw
            v = abs(-dx * s + dy * c) - hh
            if max(u, v) <= rad and (u <= 0 or v <= 0 or u * u + v * v <= rad * rad):
                blend(x, y, color, alpha)


def poly(points, color, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                blend(x, y, color, alpha)


def capsule(x1, y1, x2, y2, width, color, alpha=1.0):
    x1, y1, x2, y2, width = x1 * SS, y1 * SS, x2 * SS, y2 * SS, width * SS
    r = width / 2
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(int(min(y1, y2) - r), int(max(y1, y2) + r) + 1):
        for x in range(int(min(x1, x2) - r), int(max(x1, x2) + r) + 1):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            px, py = x1 + t * dx, y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                blend(x, y, color, alpha)


def arc(cx, cy, r, width, a0, a1, color, alpha=1.0):
    cx, cy, r, width = cx * SS, cy * SS, r * SS, width * SS
    outer = r + width / 2
    for y in range(int(cy - outer), int(cy + outer) + 1):
        for x in range(int(cx - outer), int(cx + outer) + 1):
            d = math.hypot(x - cx, y - cy)
            if abs(d - r) <= width / 2:
                ang = math.atan2(y - cy, x - cx) % (2 * math.pi)
                if a0 <= ang <= a1:
                    blend(x, y, color, alpha)


def heart(cx, cy, size, color, alpha=1.0):
    circle(cx - size * 0.45, cy - size * 0.25, size * 0.55, color, alpha)
    circle(cx + size * 0.45, cy - size * 0.25, size * 0.55, color, alpha)
    poly([(cx - size * 0.95, cy - size * 0.05), (cx + size * 0.95, cy - size * 0.05),
          (cx, cy + size * 1.05)], color, alpha)


# palette
CREAM = (255, 243, 222)
WALL_TOP = (255, 226, 188)
WALL_BOT = (250, 199, 155)
WOOD = (166, 106, 62)
WOOD_D = (128, 76, 42)
TEAL = (64, 166, 160)
TEAL_D = (38, 118, 118)
MINT = (168, 226, 208)
FACE = (36, 58, 66)
GLOW = (255, 214, 110)
PINK = (255, 150, 150)
CRUST = (214, 138, 62)
CRUST_D = (172, 96, 38)
CRUST_L = (240, 178, 96)
WHITE = (255, 252, 246)
INK = (74, 48, 36)


def background():
    for y in range(CW):
        t = y / CW
        col = tuple(int(WALL_TOP[i] * (1 - t) + WALL_BOT[i] * t) for i in range(3))
        row = bytes(col) * CW
        buf[y * CW * 3:(y + 1) * CW * 3] = row
    # soft sun glow, upper left
    for r, a in [(420, 0.10), (320, 0.12), (230, 0.14)]:
        circle(190, 170, r, (255, 240, 200), a)
    # wall tiles, faint
    for gy in range(90, 760, 92):
        capsule(0, gy, 1024, gy, 3, (255, 255, 255), 0.16)
    for gx in range(60, 1024, 122):
        capsule(gx, 0, gx, 760, 3, (255, 255, 255), 0.10)
    # arched window, left
    rrect(168, 300, 236, 400, 110, (255, 248, 226))
    rrect(168, 300, 204, 368, 94, (186, 226, 232))
    circle(118, 205, 42, (255, 222, 130))
    ellipse(205, 250, 58, 26, WHITE, 0.9)
    ellipse(150, 285, 70, 28, WHITE, 0.75)
    ellipse(168, 478, 82, 30, (150, 200, 150), 0.85)
    capsule(168, 122, 168, 482, 10, (255, 248, 226))
    capsule(72, 300, 264, 300, 10, (255, 248, 226))
    # shelf with jars, right
    rrect(838, 318, 300, 22, 10, WOOD)
    rrect(838, 332, 300, 10, 5, WOOD_D, 0.55)
    for jx, jc, jh in [(748, (240, 170, 90), 78), (822, (170, 210, 190), 96), (900, (245, 205, 120), 70)]:
        rrect(jx, 318 - jh / 2 - 8, 58, jh, 14, jc)
        rrect(jx, 318 - jh - 14, 64, 16, 7, WOOD_D)
        ellipse(jx - 12, 318 - jh / 2 - 16, 10, jh * 0.3, WHITE, 0.35)
    # hanging pan, right (kept clear of the loaf)
    capsule(944, 84, 944, 138, 7, WOOD_D)
    circle(944, 176, 36, TEAL)
    circle(944, 176, 23, (250, 210, 170))
    # bunting across the top
    cols = [(255, 150, 150), (255, 205, 110), (140, 210, 180), (150, 190, 240)]
    for i in range(9):
        x = 330 + i * 52
        y = 52 + int(26 * math.sin(i / 8 * math.pi))
        poly([(x, y), (x + 42, y + 4), (x + 20, y + 52)], cols[i % 4], 0.92)
    # counter / floor
    rrect(512, 905, 1100, 260, 30, (196, 132, 80))
    rrect(512, 792, 1100, 34, 14, (224, 160, 102))
    for gx in range(-40, 1080, 150):
        capsule(gx, 812, gx - 60, 1024, 5, WOOD_D, 0.28)
    ellipse(512, 948, 330, 46, (90, 50, 28), 0.22)


def flour_bag():
    # tipped-over flour bag at the robot's feet, spilling
    ellipse(238, 930, 150, 34, WHITE, 0.95)
    ellipse(330, 946, 110, 24, WHITE, 0.8)
    rrect(190, 862, 170, 150, 34, (240, 220, 190), 1.0, rot=0.5)
    rrect(190, 862, 170, 150, 34, (0, 0, 0), 0.0, rot=0.5)
    ellipse(252, 806, 62, 40, WHITE, 1.0, rot=0.5)
    ellipse(252, 806, 44, 26, (244, 238, 228), 1.0, rot=0.5)
    rrect(168, 880, 96, 62, 12, (222, 120, 92), 1.0, rot=0.5)
    capsule(140, 866, 196, 896, 9, WHITE, 0.9)
    capsule(150, 890, 188, 910, 7, WHITE, 0.75)
    # little bowl + eggs, right
    ellipse(812, 918, 96, 30, (90, 50, 28), 0.18)
    poly([(724, 872), (900, 872), (862, 934), (762, 934)], TEAL)
    ellipse(812, 872, 88, 20, MINT)
    for ex in (772, 812, 850):
        ellipse(ex, 856, 24, 30, (255, 240, 214))
    # rolling pin
    capsule(700, 968, 900, 940, 30, (232, 190, 140))
    capsule(668, 974, 706, 968, 15, WOOD)
    capsule(896, 941, 934, 934, 15, WOOD)


def robot():
    lean = 14  # body shifts right, countering the loaf
    # legs and feet (one tiptoe)
    capsule(452, 856, 438, 922, 34, TEAL_D)
    capsule(566, 856, 596, 908, 34, TEAL_D)
    ellipse(424, 938, 52, 22, (240, 120, 96))
    ellipse(424, 928, 52, 18, (255, 150, 120))
    ellipse(618, 922, 48, 20, (240, 120, 96), 1.0, rot=-0.35)
    ellipse(618, 913, 48, 16, (255, 150, 120), 1.0, rot=-0.35)
    # arms reaching up to the board (behind head/body top)
    capsule(392, 690, 302, 336, 30, TEAL)
    capsule(634, 690, 720, 462, 30, TEAL)
    # body
    rrect(512 + lean, 742, 300, 300, 110, TEAL)
    rrect(512 + lean, 742, 300, 300, 110, TEAL_D, 0.0)
    ellipse(512 + lean, 770, 118, 128, MINT)
    # apron, flour-dusted
    poly([(452 + lean, 660), (574 + lean, 660), (612 + lean, 872), (414 + lean, 872)], WHITE)
    capsule(452 + lean, 660, 574 + lean, 660, 16, (255, 190, 170))
    rrect(512 + lean, 812, 108, 74, 16, (250, 238, 226))
    capsule(466 + lean, 786, 558 + lean, 786, 6, (232, 205, 185))
    heart(512 + lean, 822, 20, PINK, 0.95)
    # flour dusted all over the apron and body
    ellipse(408 + lean, 800, 26, 40, WHITE, 0.45, rot=0.3)
    ellipse(624 + lean, 700, 22, 34, WHITE, 0.4, rot=-0.3)
    circle(440 + lean, 880, 14, WHITE, 0.85)
    circle(596 + lean, 866, 11, WHITE, 0.8)
    # neck + head
    rrect(512 + lean, 606, 74, 54, 18, TEAL_D)
    rrect(512 + lean, 492, 330, 272, 118, (244, 250, 246))
    rrect(512 + lean, 492, 330, 272, 118, TEAL, 0.0)
    # ear caps
    circle(352 + lean, 510, 34, (255, 190, 110))
    circle(352 + lean, 510, 18, (240, 150, 80))
    circle(672 + lean, 510, 34, (255, 190, 110))
    circle(672 + lean, 510, 18, (240, 150, 80))
    # face screen
    rrect(512 + lean, 500, 262, 202, 88, FACE)
    ellipse(452 + lean, 440, 90, 44, WHITE, 0.10, rot=-0.4)
    # eyes: left big and hopeful, right squinting with pride
    circle(452 + lean, 504, 33, GLOW)
    circle(452 + lean, 504, 33, (255, 240, 190), 0.35)
    circle(458 + lean, 510, 13, (120, 72, 30))
    circle(466 + lean, 492, 11, WHITE)
    arc(578 + lean, 512, 33, 14, math.pi * 1.10, math.pi * 1.90, GLOW)
    # brows: one up in alarm, one smug
    arc(452 + lean, 466, 34, 9, math.pi * 1.15, math.pi * 1.75, GLOW, 0.9)
    capsule(544 + lean, 472, 614 + lean, 460, 9, GLOW, 0.9)
    # cheeks + proud open smile
    ellipse(408 + lean, 548, 30, 18, PINK, 0.85)
    ellipse(618 + lean, 548, 30, 18, PINK, 0.85)
    ellipse(514 + lean, 556, 30, 24, (255, 170, 140))
    ellipse(514 + lean, 546, 30, 16, FACE)
    ellipse(514 + lean, 566, 16, 9, PINK)
    # flour smears on face and head
    ellipse(402 + lean, 420, 52, 26, WHITE, 0.92, rot=-0.5)
    ellipse(640 + lean, 586, 44, 22, WHITE, 0.85, rot=0.4)
    circle(596 + lean, 402, 20, WHITE, 0.9)
    circle(424 + lean, 606, 16, WHITE, 0.8)
    # tilted chef hat
    hx, hy = 386 + lean, 392
    ellipse(hx - 52, hy + 6, 52, 42, WHITE, 1.0, rot=-0.28)
    ellipse(hx + 8, hy - 26, 62, 52, WHITE, 1.0, rot=-0.28)
    ellipse(hx + 64, hy + 2, 48, 38, WHITE, 1.0, rot=-0.28)
    rrect(hx + 4, hy + 38, 168, 44, 18, (248, 240, 230), 1.0, rot=-0.28)
    ellipse(hx + 30, hy - 34, 30, 16, (240, 232, 220), 0.8, rot=-0.28)
    # antenna with a warm bulb, bent under the effort
    capsule(614 + lean, 384, 668 + lean, 320, 11, TEAL_D)
    circle(676 + lean, 308, 24, (255, 205, 110), 0.35)
    circle(676 + lean, 308, 15, (255, 220, 140))
    # hands gripping the board underside
    circle(300, 334, 27, (255, 205, 150))
    circle(722, 460, 27, (255, 205, 150))
    for fx in (-16, 0, 16):
        capsule(300 + fx, 324, 300 + fx, 300, 11, (255, 205, 150))
        capsule(722 + fx, 450, 722 + fx, 426, 11, (255, 205, 150))


def loaf():
    tilt = 0.30  # radians; the whole board leans, loaf sliding right-down
    # wooden board
    rrect(512, 382, 760, 44, 22, (214, 164, 108), 1.0, rot=tilt)
    rrect(512, 394, 760, 20, 10, WOOD, 0.55, rot=tilt)
    capsule(210, 296, 814, 470, 5, WOOD_D, 0.35)
    # the loaf: huge, lopsided, sagging off the right end
    cx, cy = 520, 240
    ellipse(cx, cy + 16, 300, 136, CRUST_D, 1.0, rot=tilt)
    ellipse(cx, cy, 300, 138, CRUST, 1.0, rot=tilt)
    ellipse(cx - 60, cy - 48, 226, 88, CRUST_L, 0.85, rot=tilt)
    # drooping lobe spilling past the board edge
    ellipse(816, 398, 88, 100, CRUST, 1.0, rot=0.5)
    ellipse(800, 372, 62, 68, CRUST_L, 0.8, rot=0.5)
    ellipse(842, 474, 44, 56, CRUST_D, 0.9, rot=0.4)
    # pale belly where it stretches
    ellipse(730, 348, 96, 48, (246, 205, 150), 0.75, rot=tilt)
    # scoring slashes: short, fat, leaf-like
    for i, (sx, sy) in enumerate([(342, 176), (460, 202), (578, 230), (684, 262)]):
        capsule(sx - 34, sy + 20, sx + 40, sy - 24, 34, (252, 228, 182))
        capsule(sx - 34, sy + 20, sx + 40, sy - 24, 13, (255, 244, 214))
    # flour dusting on top
    rng = random.Random(7)
    for _ in range(34):
        t = rng.uniform(-0.92, 0.92)
        px = cx + t * 252 * math.cos(tilt)
        py = cy - 92 + t * 252 * math.sin(tilt) + rng.uniform(-8, 30)
        ellipse(px, py, rng.uniform(8, 22), rng.uniform(4, 9), WHITE, rng.uniform(0.22, 0.5), rot=tilt)
    # steam curls, faint
    for sx, sy in [(402, 92), (556, 72), (688, 104)]:
        arc(sx, sy, 26, 10, math.pi * 0.15, math.pi * 1.25, WHITE, 0.45)
        arc(sx + 8, sy - 40, 19, 8, math.pi * 1.1, math.pi * 2.1, WHITE, 0.32)
    # crumbs tumbling off the droop
    for px, py, pr in [(872, 566, 13), (838, 626, 10), (896, 664, 8), (806, 700, 7)]:
        circle(px, py, pr, CRUST_L)
        circle(px - pr * 0.3, py - pr * 0.3, pr * 0.45, (252, 228, 182))
    # hands gripping the front edge of the board, drawn over it
    for hx, hy in [(300, 340), (722, 466)]:
        circle(hx, hy, 26, (255, 205, 150))
        for fx in (-15, 0, 15):
            capsule(hx + fx, hy - 6, hx + fx + 6, hy - 30, 11, (255, 205, 150))
        ellipse(hx - 6, hy + 8, 14, 8, WHITE, 0.75, rot=-0.4)


def flour_air():
    rng = random.Random(42)
    # puffs around the robot
    for px, py, pr in [(286, 640, 46), (748, 660, 52), (330, 800, 40),
                       (706, 806, 44), (512, 352, 0)]:
        if pr:
            circle(px, py, pr, WHITE, 0.16)
            circle(px + pr * 0.5, py - pr * 0.3, pr * 0.62, WHITE, 0.16)
            circle(px - pr * 0.45, py + pr * 0.2, pr * 0.55, WHITE, 0.14)
    # drifting flour specks
    for _ in range(130):
        px = rng.uniform(60, 964)
        py = rng.uniform(60, 900)
        pr = rng.uniform(2.5, 7)
        circle(px, py, pr, WHITE, rng.uniform(0.35, 0.9))
    # sparkles + tiny hearts of pride
    for px, py in [(206, 620), (824, 240), (902, 560), (150, 430)]:
        poly([(px, py - 26), (px + 7, py - 7), (px + 26, py), (px + 7, py + 7),
              (px, py + 26), (px - 7, py + 7), (px - 26, py), (px - 7, py - 7)],
             (255, 214, 110), 0.95)
    heart(838, 452, 24, PINK, 0.95)
    heart(196, 712, 18, PINK, 0.85)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    flour_bag()
    robot()
    loaf()
    flour_air()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        size = write_png(out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = "output/entry.png"
        size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
