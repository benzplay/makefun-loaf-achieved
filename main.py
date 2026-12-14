#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its first sourdough.

Original flat-shape picture with soft shading, drawn by a tiny stdlib
PNG rasterizer at double size and downsampled for smooth edges.
Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png), 1024x1024.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)

# Warm kitchen palette.
CREAM = (252, 232, 196)
PEACH = (247, 199, 154)
WALL_D = (232, 168, 118)
WOOD = (154, 96, 58)
WOOD_D = (116, 68, 40)
WOOD_L = (190, 128, 80)
INK = (43, 38, 52)
TEAL = (38, 140, 148)
TEAL_D = (24, 96, 108)
TEAL_L = (110, 199, 198)
ENAMEL = (250, 246, 236)
APRON = (255, 252, 244)
APRON_SH = (232, 222, 204)
CORAL = (240, 110, 88)
CORAL_D = (205, 78, 62)
GOLD = (250, 193, 80)
BREAD = (214, 144, 74)
BREAD_D = (168, 100, 46)
BREAD_L = (240, 190, 120)
CRUST = (146, 82, 38)
FLOUR = (255, 255, 250)
FLOUR_SH = (238, 234, 222)
VISOR = (34, 40, 58)
EYE = (140, 240, 235)
PINK = (250, 160, 150)
SAGE = (140, 172, 128)
SAGE_D = (104, 140, 96)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, c):
    """Fill one horizontal run (1024-space coords) with a solid colour."""
    yy = int(y * S)
    if yy < 0 or yy >= H:
        return
    xa = max(0, int(x0 * S))
    xb = min(W, int(x1 * S))
    if xb <= xa:
        return
    row = yy * W * 3
    px[row + xa * 3:row + xb * 3] = bytes(c) * (xb - xa)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S)):
        span(y / S, x0, x1, c)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient rectangle."""
    steps = max(1, int((y1 - y0) * S))
    for i in range(steps):
        span(y0 + i / S, x0, x1, lerp(top, bottom, i / steps))


def ellipse(cx, cy, rx, ry, c, rot=0.0, top=None, bottom=None):
    """Filled ellipse; optional vertical gradient top->bottom."""
    co, si = math.cos(rot), math.sin(rot)
    r = max(rx, ry) + 2
    y_lo, y_hi = int((cy - r) * S), int((cy + r) * S)
    for yy in range(y_lo, y_hi + 1):
        y = yy / S
        dy = y - cy
        # Solve the rotated ellipse equation for x at this y.
        a = (co / rx) ** 2 + (si / ry) ** 2
        b = 2 * dy * co * si * (1 / rx ** 2 - 1 / ry ** 2)
        cc = dy * dy * ((si / rx) ** 2 + (co / ry) ** 2) - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        x0 = cx + (-b - root) / (2 * a)
        x1 = cx + (-b + root) / (2 * a)
        if top is not None:
            t = min(1.0, max(0.0, (y - (cy - ry)) / (2 * ry)))
            span(y, x0, x1, lerp(top, bottom, t))
        else:
            span(y, x0, x1, c)


def blend_span(y, x0, x1, c, alpha):
    yy = int(y * S)
    if yy < 0 or yy >= H:
        return
    xa = max(0, int(x0 * S))
    xb = min(W, int(x1 * S))
    row = yy * W * 3
    ia = 1.0 - alpha
    for x in range(xa, xb):
        i = row + x * 3
        px[i] = int(px[i] * ia + c[0] * alpha)
        px[i + 1] = int(px[i + 1] * ia + c[1] * alpha)
        px[i + 2] = int(px[i + 2] * ia + c[2] * alpha)


def soft_ellipse(cx, cy, rx, ry, c, alpha, rot=0.0):
    """Translucent ellipse for shadows, glows and flour dust."""
    co, si = math.cos(rot), math.sin(rot)
    r = max(rx, ry) + 2
    for yy in range(int((cy - r) * S), int((cy + r) * S) + 1):
        y = yy / S
        dy = y - cy
        a = (co / rx) ** 2 + (si / ry) ** 2
        b = 2 * dy * co * si * (1 / rx ** 2 - 1 / ry ** 2)
        cc = dy * dy * ((si / rx) ** 2 + (co / ry) ** 2) - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        blend_span(y, cx + (-b - root) / (2 * a),
                   cx + (-b + root) / (2 * a), c, alpha)


def poly(points, c):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        hits = []
        j = len(points) - 1
        for i in range(len(points)):
            xi, yi = points[i]
            xj, yj = points[j]
            if (yi > y) != (yj > y):
                hits.append(xi + (y - yi) * (xj - xi) / (yj - yi))
            j = i
        hits.sort()
        for k in range(0, len(hits) - 1, 2):
            span(y, hits[k], hits[k + 1], c)


def line(x0, y0, x1, y1, width, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 1.5))
    for s in range(steps + 1):
        t = s / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                width / 2, width / 2, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    steps = 80
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, c)
        prev = p


def rrect(x0, y0, x1, y1, r, c, top=None, bottom=None):
    """Rounded rectangle, optionally with a vertical gradient."""
    for yy in range(int(y0 * S), int(y1 * S) + 1):
        y = yy / S
        inset = 0.0
        if y < y0 + r:
            d = y0 + r - y
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        elif y > y1 - r:
            d = y - (y1 - r)
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        if top is not None:
            t = (y - y0) / max(1.0, y1 - y0)
            span(y, x0 + inset, x1 - inset, lerp(top, bottom, t))
        else:
            span(y, x0 + inset, x1 - inset, c)


def speckle(cx, cy, rx, ry, n, c, seed, rmax=5.0):
    """Deterministic dusting of small dots inside an ellipse."""
    rng = random.Random(seed)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.uniform(0, 1))
        x = cx + math.cos(a) * rx * d
        y = cy + math.sin(a) * ry * d
        r = rng.uniform(1.2, rmax)
        ellipse(x, y, r, r * 0.75, c)


def kitchen():
    vgrad(0, 0, 1024, 800, CREAM, PEACH)
    # Soft morning light washing in from the left.
    soft_ellipse(180, 260, 340, 300, (255, 244, 200), 0.35)
    soft_ellipse(880, 120, 300, 220, (255, 226, 180), 0.30)

    # Arched window, left: pale sky, a low sun, green hills.
    rrect(64, 84, 306, 452, 120, SAGE_D)
    rrect(82, 102, 288, 434, 104, (196, 228, 226))
    ellipse(150, 190, 46, 46, GOLD)
    soft_ellipse(150, 190, 78, 78, GOLD, 0.25)
    hill = [(82 + i * 206 / 24, 392 - 44 * math.sin(i / 24 * math.pi)
             - 14 * math.sin(i / 24 * 2.4 * math.pi)) for i in range(25)]
    poly(hill + [(288, 434), (82, 434)], SAGE)
    hill2 = [(82 + i * 206 / 24, 414 - 26 * math.sin(i / 24 * math.pi + 0.7))
             for i in range(25)]
    poly(hill2 + [(288, 434), (82, 434)], SAGE_D)
    rect(176, 102, 194, 434, SAGE_D)
    rect(82, 258, 288, 276, SAGE_D)
    rrect(48, 438, 322, 470, 14, WOOD_L)
    # A tiny potted herb on the sill.
    poly([(238, 438), (286, 438), (276, 398), (248, 398)], CORAL)
    for dx, dy in ((-16, -34), (0, -48), (16, -34), (-8, -22), (10, -24)):
        ellipse(262 + dx, 398 + dy, 13, 20, SAGE, rot=dx * 0.02)

    # Shelf, right: two jars and a hanging plant, nothing more.
    rrect(716, 352, 976, 376, 10, WOOD)
    rrect(716, 366, 976, 376, 6, WOOD_D)
    for x, h, c in ((736, 88, TEAL_L), (806, 112, GOLD)):
        rrect(x, 352 - h, x + 54, 352, 12, c)
        rrect(x - 3, 352 - h - 16, x + 57, 352 - h + 4, 8, WOOD_D)
        soft_ellipse(x + 16, 352 - h + 30, 9, 26, FLOUR, 0.35)
    poly([(892, 352), (940, 352), (932, 310), (900, 310)], CORAL)
    for dx, dy in ((-18, -30), (0, -44), (18, -30), (-8, -18), (10, -20)):
        ellipse(916 + dx, 310 + dy, 13, 20, SAGE, rot=dx * 0.02)

    # String of warm bulbs sagging across the top corners.
    for x0, x1, sag in ((0, 360, 66), (664, 1024, 66)):
        prev = None
        for s in range(41):
            t = s / 40
            x = x0 + (x1 - x0) * t
            y = 6 + sag * 4 * t * (1 - t)
            if prev:
                line(prev[0], prev[1], x, y, 4, INK)
            prev = (x, y)
            if s % 5 == 2:
                soft_ellipse(x, y + 20, 26, 26, GOLD, 0.30)
                ellipse(x, y + 20, 11, 14, GOLD)
                ellipse(x - 3, y + 15, 4, 5, FLOUR)

    # Tiled backsplash, kept quiet.
    for y in range(540, 800, 64):
        rect(0, y, 1024, y + 4, (240, 190, 150))
    for x in range(40, 1024, 128):
        rect(x, 540, x + 4, 800, (242, 196, 158))

    # Wooden counter the little robot stands on.
    vgrad(0, 792, 1024, 1024, WOOD_L, WOOD_D)
    rect(0, 792, 1024, 812, (206, 146, 92))
    for y, c in ((856, WOOD), (922, WOOD_D), (978, WOOD)):
        rect(0, y, 1024, y + 5, c)
    for x, y, ln in ((90, 888, 220), (640, 888, 260), (300, 952, 300),
                     (760, 1000, 200), (60, 1000, 240)):
        line(x, y, x + ln, y, 4, WOOD_D)


def props():
    # The flour bag it lost the fight with, tipped over on the left.
    soft_ellipse(178, 918, 150, 30, INK, 0.18)
    poly([(96, 918), (118, 760), (238, 738), (268, 900)], (236, 214, 178))
    poly([(118, 760), (238, 738), (252, 800), (128, 824)], (246, 228, 196))
    poly([(96, 918), (268, 900), (262, 862), (104, 878)], (222, 196, 156))
    # Wheat sprig printed on the bag.
    line(182, 892, 182, 812, 6, BREAD_D)
    for i in range(4):
        y = 884 - i * 20
        ellipse(164, y, 17, 9, BREAD, rot=-0.6)
        ellipse(200, y, 17, 9, BREAD, rot=0.6)
    # Spilled flour: a soft pile and a trail toward the robot.
    ellipse(292, 916, 96, 30, FLOUR_SH)
    ellipse(292, 906, 78, 30, FLOUR)
    ellipse(388, 928, 52, 16, FLOUR)
    speckle(330, 922, 130, 22, 46, FLOUR, seed=7, rmax=4)
    # A scoop half-buried in the pile.
    ellipse(330, 884, 34, 20, TEAL, rot=-0.4)
    line(352, 872, 392, 846, 13, TEAL_D)

    # Mixing bowl on the right, dough resting, spoon leaning out.
    soft_ellipse(852, 922, 128, 26, INK, 0.18)
    line(896, 800, 946, 724, 15, WOOD_D)
    ellipse(950, 716, 20, 27, WOOD_L, rot=0.6)
    ellipse(852, 838, 122, 42, (246, 228, 196))
    poly([(730, 838), (974, 838), (922, 928), (782, 928)], CORAL)
    poly([(730, 838), (974, 838), (958, 876), (746, 876)], CORAL_D)
    soft_ellipse(796, 896, 20, 34, FLOUR, 0.28, rot=0.3)
    speckle(852, 920, 110, 16, 30, FLOUR, seed=11, rmax=3.5)


def robot():
    # Ground shadow and a dusting of flour where it stands.
    soft_ellipse(512, 946, 250, 40, INK, 0.22)
    ellipse(512, 940, 220, 30, FLOUR_SH)
    ellipse(512, 934, 190, 26, FLOUR)
    speckle(512, 936, 230, 26, 60, FLOUR, seed=3, rmax=4)

    # Arms hoisted high, elbows bent with effort, drawn behind the body.
    for sx, ex, hx, hy in ((372, 292, 352, 330), (652, 736, 678, 286)):
        line(sx, 636, ex, 486, 64, TEAL_D)
        line(sx, 636, ex, 486, 48, TEAL)
        line(ex, 486, hx, hy, 58, TEAL_D)
        line(ex, 486, hx, hy, 43, TEAL)
        ellipse(ex, 486, 34, 34, CORAL)
        ellipse(ex, 486, 22, 22, CORAL_D)
        soft_ellipse(ex - 18, 452, 26, 40, FLOUR, 0.5, rot=0.4)

    # Little legs: one planted, one up on tiptoe with the strain.
    line(452, 852, 440, 918, 44, TEAL_D)
    line(452, 852, 440, 918, 32, TEAL)
    line(578, 852, 606, 904, 44, TEAL_D)
    line(578, 852, 606, 904, 32, TEAL)
    ellipse(432, 934, 62, 26, CORAL_D)
    ellipse(432, 926, 62, 26, CORAL)
    ellipse(618, 916, 56, 24, CORAL_D, rot=-0.35)
    ellipse(618, 908, 56, 24, CORAL, rot=-0.35)
    speckle(440, 922, 56, 18, 16, FLOUR, seed=5, rmax=3.5)

    # Round enamel body.
    ellipse(512, 726, 216, 196, TEAL_D)
    ellipse(512, 726, 216, 196, TEAL, top=TEAL_L, bottom=TEAL_D)
    soft_ellipse(392, 640, 60, 110, FLOUR, 0.30, rot=0.35)
    # Shoulder caps where the arms bolt on.
    ellipse(356, 632, 46, 46, CORAL)
    ellipse(668, 632, 46, 46, CORAL)
    ellipse(356, 632, 20, 20, GOLD)
    ellipse(668, 632, 20, 20, GOLD)

    # The apron: bib, straps, pocket, and the evidence all over it.
    line(452, 612, 408, 548, 26, APRON_SH)
    line(572, 612, 616, 548, 26, APRON_SH)
    rrect(404, 600, 620, 884, 56, APRON, top=FLOUR, bottom=APRON_SH)
    arc(512, 606, 108, 30, 0.1, math.pi - 0.1, 8, APRON_SH)
    # Waist tie knotted at the side, tails tucked behind the body.
    ellipse(628, 734, 16, 13, APRON_SH, rot=0.5)
    ellipse(620, 742, 11, 11, CORAL)
    # Pocket with a wooden spoon poking out.
    line(556, 786, 586, 724, 13, WOOD_D)
    ellipse(590, 716, 16, 22, WOOD_L, rot=0.45)
    rrect(448, 776, 576, 862, 22, (214, 198, 172))
    rrect(458, 786, 566, 852, 18, APRON)
    # Flour handprint and smears across the apron front.
    ellipse(470, 716, 28, 32, (224, 206, 178))
    for dx, dy in ((-28, -36), (-10, -46), (10, -46), (28, -34)):
        ellipse(470 + dx, 716 + dy, 9, 16, (224, 206, 178), rot=dx * 0.012)
    soft_ellipse(566, 664, 52, 30, FLOUR, 0.65, rot=-0.4)
    soft_ellipse(452, 822, 44, 24, FLOUR, 0.55, rot=0.3)
    speckle(512, 730, 96, 130, 90, FLOUR, seed=9, rmax=4)

    # Head: big, round, hopeful. Ear caps and a bent antenna.
    line(512, 338, 492, 282, 13, TEAL_D)
    line(492, 282, 528, 258, 13, TEAL_D)
    ellipse(536, 254, 21, 21, GOLD)
    soft_ellipse(536, 244, 24, 15, FLOUR, 0.8)
    ellipse(326, 478, 40, 56, CORAL_D)
    ellipse(326, 478, 30, 45, CORAL)
    ellipse(698, 478, 40, 56, CORAL_D)
    ellipse(698, 478, 30, 45, CORAL)
    ellipse(512, 478, 196, 172, TEAL_D)
    ellipse(512, 478, 196, 172, ENAMEL, top=FLOUR, bottom=(238, 226, 204))
    soft_ellipse(402, 402, 62, 44, FLOUR, 0.35, rot=-0.5)

    # Dark visor face.
    rrect(366, 398, 658, 562, 82, VISOR, top=(52, 62, 88), bottom=VISOR)
    soft_ellipse(452, 428, 110, 30, FLOUR, 0.16, rot=-0.18)
    # One eye wide with hope, the other squinting with pride.
    soft_ellipse(452, 478, 44, 52, EYE, 0.35)
    ellipse(452, 478, 30, 40, EYE)
    ellipse(442, 462, 10, 14, FLOUR)
    arc(576, 486, 38, 30, math.pi * 1.08, math.pi * 1.92, 17, EYE)
    soft_ellipse(576, 470, 44, 26, EYE, 0.25)
    # Raised brow over the wide eye, determined brow over the squint.
    arc(452, 428, 40, 20, math.pi * 1.15, math.pi * 1.85, 10, TEAL_L)
    line(538, 438, 614, 452, 11, TEAL_L)
    # Small open smile, cheeks glowing through the flour.
    arc(512, 516, 34, 26, 0.15, math.pi - 0.15, 11, GOLD)
    soft_ellipse(398, 522, 30, 19, PINK, 0.75)
    soft_ellipse(626, 522, 30, 19, PINK, 0.75)

    # Flour lost the fight all over the face and crown.
    soft_ellipse(430, 356, 80, 32, FLOUR, 0.75, rot=-0.25)
    soft_ellipse(596, 372, 70, 32, FLOUR, 0.85, rot=0.3)
    soft_ellipse(352, 540, 30, 44, FLOUR, 0.45, rot=0.3)
    soft_ellipse(640, 548, 26, 34, FLOUR, 0.45, rot=-0.3)
    speckle(512, 392, 170, 66, 70, FLOUR, seed=13, rmax=4.5)
    speckle(512, 560, 150, 40, 34, FLOUR, seed=17, rmax=3.5)


def sparkle(cx, cy, r, c=GOLD):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], c)


def loaf_and_board():
    # The board, hoisted overhead and tilting with the weight.
    board = [(192, 348), (840, 256), (854, 290), (206, 384)]
    poly([(x, y + 14) for x, y in board], WOOD_D)
    poly(board, WOOD_L)
    line(222, 356, 826, 274, 5, WOOD)
    line(234, 370, 834, 286, 5, WOOD)
    ellipse(216, 364, 16, 16, WOOD_D)          # handle hole end
    ellipse(216, 364, 7, 7, CREAM)

    # The loaf: a great lopsided dome sagging toward the low end,
    # one shoulder slumping over the board's edge like it might slide.
    ellipse(516, 230, 262, 130, CRUST, rot=-0.12)
    ellipse(516, 222, 262, 130, BREAD, rot=-0.12,
            top=BREAD_L, bottom=BREAD_D)
    ellipse(302, 282, 112, 84, BREAD_D, rot=-0.35)     # sagging lobe
    ellipse(302, 274, 104, 78, BREAD, rot=-0.35,
            top=BREAD_L, bottom=BREAD_D)
    ellipse(716, 196, 96, 74, BREAD, rot=-0.1,
            top=BREAD_L, bottom=BREAD_D)
    soft_ellipse(430, 150, 170, 58, (255, 220, 170), 0.55, rot=-0.14)
    # Baked scoring slashes opening along the crown.
    for cx, cy, rx in ((392, 168, 62), (520, 138, 70), (648, 128, 56)):
        arc(cx, cy, rx, 30, math.pi * 1.12, math.pi * 1.88, 17, CRUST)
        arc(cx, cy - 5, rx - 8, 26, math.pi * 1.14, math.pi * 1.86,
            11, (248, 222, 178))
    # Flour dusted over the crust, thicker where it sagged.
    soft_ellipse(500, 128, 160, 36, FLOUR, 0.4, rot=-0.1)
    soft_ellipse(318, 232, 48, 20, FLOUR, 0.35, rot=-0.35)
    speckle(516, 190, 250, 105, 110, FLOUR, seed=19, rmax=4)
    speckle(516, 262, 260, 70, 60, BREAD_D, seed=23, rmax=3.5)
    # Crumbs escaping off the low end.
    for x, y, r in ((212, 386, 9), (238, 424, 7), (196, 448, 6),
                    (262, 470, 5)):
        ellipse(x, y, r, r * 0.8, BREAD)
        ellipse(x - 2, y - 2, r * 0.5, r * 0.4, BREAD_L)

    # Mitten hands gripping the board from underneath, fingers over
    # the front edge so the hoist reads at a glance.
    for hx, hy in ((352, 338), (678, 292)):
        ellipse(hx, hy + 16, 40, 32, TEAL_D)
        ellipse(hx, hy + 12, 38, 30, ENAMEL)
        for dx in (-26, -9, 9, 26):
            ellipse(hx + dx, hy - 8, 11, 19, ENAMEL, rot=dx * 0.008)
            ellipse(hx + dx, hy - 20, 10, 8, FLOUR)
        speckle(hx, hy + 12, 34, 24, 18, FLOUR, seed=hx, rmax=3)

    # Pride sparkles and puffs of flour still settling.
    for x, y, r in ((196, 150, 30), (824, 118, 36), (872, 252, 24),
                    (150, 286, 20), (770, 330, 18)):
        sparkle(x, y, r)
    for x, y, r in ((238, 210, 34), (806, 196, 28), (640, 84, 24),
                    (360, 74, 20)):
        soft_ellipse(x, y, r, r * 0.72, FLOUR, 0.55)
        soft_ellipse(x + r * 0.6, y + 8, r * 0.6, r * 0.45, FLOUR, 0.45)
    speckle(512, 300, 380, 190, 70, FLOUR, seed=29, rmax=3.5)


def draw():
    kitchen()
    props()
    robot()
    loaf_and_board()


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def write_png(path):
    # Downsample the supersampled buffer to 1024x1024 (box average).
    out = bytearray(1024 * 1024 * 3)
    stride = W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4]
                          + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5]
                          + px[i1 + 2] + px[i1 + 5]) >> 2
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2,
                                        0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
