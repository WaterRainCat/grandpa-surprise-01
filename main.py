#!/usr/bin/env python3
"""Grandpa Napping Through His Own Birthday Surprise.

A single flat editorial-cartoon image, drawn procedurally with the
Python standard library only (no PIL, no external assets, no embedded
image data). Renders at 2x and box-downsamples for clean edges,
then writes a 1024x1024 PNG using zlib + struct.

Usage:  python3 main.py [output_path]     (default /output/entry.png)
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersampling factor
RW, RH = W * SS, H * SS

# ---- palette -------------------------------------------------------------
INK    = (59, 42, 32)       # warm dark-brown outline
WALL   = (250, 231, 196)
WALL2  = (243, 214, 166)
FLOOR  = (198, 138, 90)
FLOOR2 = (178, 118, 74)
RUG    = (178, 74, 62)
RUG2   = (240, 199, 120)
CHAIR  = (166, 62, 48)
CHAIR2 = (140, 48, 38)
CHAIR3 = (196, 88, 66)
SKIN   = (248, 196, 150)
SKIN2  = (238, 172, 128)
SKIN3  = (198, 132, 92)     # deeper skin tone
SKIN4  = (150, 94, 62)
WHITE  = (255, 252, 245)
HAIRW  = (245, 242, 235)
MUSTARD= (232, 164, 52)
TEAL   = (46, 128, 128)
TEAL2  = (34, 102, 108)
PINK   = (238, 110, 140)
RED    = (214, 64, 64)
BLUE   = (74, 128, 204)
GREEN  = (96, 168, 92)
PURPLE = (140, 102, 190)
ORANGE = (242, 140, 56)
YELLOW = (250, 205, 72)
CREAM  = (255, 244, 214)
BROWN  = (110, 72, 44)
DARK   = (74, 44, 34)

buf = bytearray(RW * RH * 3)


def _set(x, y, c):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def rect(x0, y0, x1, y1, c):
    xa, xb = max(0, int(x0 * SS)), min(RW, int(x1 * SS))
    ya, yb = max(0, int(y0 * SS)), min(RH, int(y1 * SS))
    row = bytes(c) * max(0, xb - xa)
    for y in range(ya, yb):
        i = (y * RW + xa) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    r = max(rx, ry) + 2
    xa, xb = int((cx - r) * SS), int((cx + r) * SS)
    ya, yb = int((cy - r) * SS), int((cy + r) * SS)
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(max(0, ya), min(RH, yb)):
        py = y / SS - cy
        for x in range(max(0, xa), min(RW, xb)):
            px = x / SS - cx
            u = px * ca + py * sa
            v = -px * sa + py * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                _set(x, y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, rx, ry, wdt, c, rot=0.0, a0=None, a1=None):
    """Ellipse outline (optionally an arc, angles in radians)."""
    r = max(rx, ry) + wdt + 2
    xa, xb = int((cx - r) * SS), int((cx + r) * SS)
    ya, yb = int((cy - r) * SS), int((cy + r) * SS)
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(max(0, ya), min(RH, yb)):
        py = y / SS - cy
        for x in range(max(0, xa), min(RW, xb)):
            px = x / SS - cx
            u = px * ca + py * sa
            v = -px * sa + py * ca
            d = math.sqrt((u / rx) ** 2 + (v / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= wdt / 2:
                if a0 is not None:
                    ang = math.atan2(v / ry, u / rx)
                    if not (a0 <= ang <= a1):
                        continue
                _set(x, y, c)


def rrect(x0, y0, x1, y1, rad, c):
    xa, xb = int(x0 * SS), int(x1 * SS)
    ya, yb = int(y0 * SS), int(y1 * SS)
    for y in range(max(0, ya), min(RH, yb)):
        py = y / SS
        for x in range(max(0, xa), min(RW, xb)):
            px = x / SS
            qx = max(x0 + rad - px, 0, px - (x1 - rad))
            qy = max(y0 + rad - py, 0, py - (y1 - rad))
            if qx * qx + qy * qy <= rad * rad:
                _set(x, y, c)


def poly(pts, c):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    xa, xb = int(min(xs) * SS), int(max(xs) * SS)
    ya, yb = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for y in range(max(0, ya), min(RH, yb)):
        py = y / SS
        for x in range(max(0, xa), min(RW, xb)):
            px = x / SS
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > py) != (yj > py):
                    if px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                        inside = not inside
                j = i
            if inside:
                _set(x, y, c)


def line(x0, y0, x1, y1, wdt, c):
    r = wdt / 2 + 2
    xa = int((min(x0, x1) - r) * SS)
    xb = int((max(x0, x1) + r) * SS)
    ya = int((min(y0, y1) - r) * SS)
    yb = int((max(y0, y1) + r) * SS)
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, ya), min(RH, yb)):
        py = y / SS
        for x in range(max(0, xa), min(RW, xb)):
            px = x / SS
            t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
            ex, ey = px - (x0 + t * dx), py - (y0 + t * dy)
            if ex * ex + ey * ey <= (wdt / 2) ** 2:
                _set(x, y, c)


def path(pts, wdt, c):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], wdt, c)


def curve(p0, p1, p2, wdt, c, steps=28):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    path(pts, wdt, c)
    return pts


def outlined_ellipse(cx, cy, rx, ry, fill, ow=6, rot=0.0):
    ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def outlined_rrect(x0, y0, x1, y1, rad, fill, ow=6):
    rrect(x0 - ow / 2, y0 - ow / 2, x1 + ow / 2, y1 + ow / 2, rad + ow / 2, INK)
    rrect(x0, y0, x1, y1, rad, fill)


def outlined_poly(pts, fill, ow=6):
    poly(pts, fill)
    path(pts + [pts[0]], ow, INK)


# ---- scene pieces ---------------------------------------------------------

def background():
    rect(0, 0, W, 760, WALL)
    rect(0, 740, W, 756, BROWN)                # skirting
    rect(0, 756, W, H, FLOOR)
    for i, y in enumerate(range(800, H, 56)):  # floor planks
        rect(0, y, W, y + 5, FLOOR2)
        rect((i * 317) % W, y - 44, (i * 317) % W + 5, y, FLOOR2)
    outlined_ellipse(512, 905, 430, 96, RUG, 7)  # rug
    ellipse(512, 905, 352, 70, RUG2)
    ellipse(512, 905, 270, 48, RUG)


def bunting():
    cols = [RED, YELLOW, TEAL, PINK, BLUE, GREEN, ORANGE, PURPLE]
    for (x0, x1, sag) in ((-10, 512, 96), (512, 1034, 96)):
        pts = curve((x0, 18), ((x0 + x1) / 2, 18 + sag * 2), (x1, 18), 5, INK)
        for i in range(9):
            t = 0.06 + i * 0.11
            idx = min(len(pts) - 2, int(t * (len(pts) - 1)))
            (ax, ay), (bx, by) = pts[idx], pts[idx + 1]
            mx, my = (ax + bx) / 2, (ay + by) / 2
            wdt = 30
            outlined_poly([(mx - wdt, my - 4), (mx + wdt, my - 4),
                           (mx, my + 62)], cols[i % len(cols)], 5)


def balloon(cx, cy, rx, ry, c, string_to):
    curve((cx, cy + ry + 12), (cx + 26, cy + ry + 90), string_to, 4, INK)
    outlined_poly([(cx - 11, cy + ry - 2), (cx + 11, cy + ry - 2),
                   (cx, cy + ry + 16)], c, 5)
    outlined_ellipse(cx, cy, rx, ry, c, 6)
    ellipse(cx - rx * 0.36, cy - ry * 0.38, rx * 0.22, ry * 0.30,
            (255, 255, 255))
    ellipse(cx - rx * 0.36, cy - ry * 0.38, rx * 0.22, ry * 0.30, c)
    ellipse(cx - rx * 0.40, cy - ry * 0.42, rx * 0.13, ry * 0.18,
            (255, 255, 255))


def confetti(seed_pts):
    cols = [RED, YELLOW, TEAL, PINK, BLUE, GREEN, ORANGE, PURPLE]
    for i, (x, y, a) in enumerate(seed_pts):
        c = cols[i % len(cols)]
        if i % 3 == 0:
            circle(x, y, 7, c)
        elif i % 3 == 1:
            dx, dy = 13 * math.cos(a), 13 * math.sin(a)
            line(x - dx, y - dy, x + dx, y + dy, 9, c)
        else:
            outlined_poly([(x - 10, y + 7), (x + 10, y + 7), (x, y - 11)], c, 3)


def party_hat(cx, cy, tilt, c1, c2):
    """Cone hat; tilt shifts the tip sideways."""
    tip = (cx + tilt, cy - 96)
    outlined_poly([(cx - 40, cy + 8), (cx + 40, cy + 8), tip], c1, 6)
    # stripes clipped roughly by shrinking segments
    for f in (0.32, 0.58, 0.80):
        y = cy + 8 - f * 104
        half = 40 * (1 - f) + 3
        xc = cx + tilt * f
        line(xc - half, y, xc + half, y - tilt * 0.12, 11, c2)
    outlined_ellipse(cx, cy + 10, 42, 11, c2, 5)
    outlined_ellipse(tip[0], tip[1], 15, 15, YELLOW, 5)


def face_eyes_open(cx, cy, gap, look=0):
    for s in (-1, 1):
        outlined_ellipse(cx + s * gap, cy, 15, 18, WHITE, 5)
        circle(cx + s * gap + look, cy + 2, 7, INK)
        circle(cx + s * gap + look + 2, cy - 1, 2.5, WHITE)


def cheek(cx, cy):
    ellipse(cx, cy, 17, 10, (244, 150, 140))


# ---- family members -------------------------------------------------------

def woman_with_cake():
    """Left: leaning in with the birthday cake, shout frozen in her throat."""
    cx = 178
    # body (teal dress), leaning toward centre
    outlined_poly([(cx - 78, 760), (cx - 62, 520), (cx - 20, 452),
                   (cx + 62, 452), (cx + 96, 560), (cx + 88, 760)], TEAL, 7)
    outlined_poly([(cx - 78, 760), (cx + 88, 760), (cx + 84, 700),
                   (cx - 70, 700)], TEAL2, 5)
    # hair bun + head
    outlined_ellipse(cx - 44, 318, 30, 30, DARK, 6)
    outlined_ellipse(cx, 392, 66, 74, SKIN, 7)
    # hair sweep
    ellipse(cx - 6, 336, 64, 40, DARK)
    ellipse(cx + 4, 356, 58, 34, SKIN)
    ellipse(cx - 52, 400, 16, 52, DARK)
    party_hat(cx + 26, 322, 26, PINK, YELLOW)
    face_eyes_open(cx + 8, 398, 26, look=7)     # eyes darting to grandpa
    curve((cx - 24, 368), (cx - 4, 358), (cx + 16, 366), 6, INK)   # brows up
    curve((cx + 26, 366), (cx + 44, 356), (cx + 60, 364), 6, INK)
    ellipse(cx + 14, 424, 9, 13, SKIN2)         # nose
    outlined_ellipse(cx + 12, 458, 17, 22, (120, 40, 40), 6)  # frozen shout
    ellipse(cx + 12, 470, 10, 8, PINK)
    cheek(cx - 34, 440)
    cheek(cx + 52, 440)
    # cream collar, necklace and dress dots so the dress is not one flat block
    outlined_poly([(cx - 28, 460), (cx + 34, 460), (cx + 3, 496)], CREAM, 5)
    curve((cx - 15, 466), (cx + 3, 484), (cx + 21, 466), 4, YELLOW)
    circle(cx + 3, 486, 5, PINK)
    for dx, dy in ((-34, 560), (28, 592), (-40, 636), (18, 668)):
        circle(cx + dx, dy, 7, (120, 190, 186))
    # arm reaching out under the cake tray (cake drawn later, on top)
    line(cx + 66, 540, 330, 612, 34, TEAL)
    line(cx + 66, 540, 330, 612, 34, TEAL)
    path([(cx + 66, 523), (330, 595)], 5, INK)
    path([(cx + 66, 557), (330, 629)], 5, INK)
    outlined_ellipse(336, 614, 20, 14, SKIN, 5)


def cake():
    """Three-layer cake on a tray, candles lit, held at chair-arm height."""
    cx, top = 352, 452
    # candles + flames (behind top layer edge)
    for dx in (-52, 0, 52):
        rect(cx + dx - 6, top - 52, cx + dx + 6, top - 6, BLUE if dx else RED)
        outlined_ellipse(cx + dx, top - 66, 10, 16, ORANGE, 4)
        ellipse(cx + dx, top - 62, 5, 9, YELLOW)
    # layers
    outlined_rrect(cx - 66, top - 8, cx + 66, top + 40, 10, PINK, 6)
    outlined_rrect(cx - 82, top + 38, cx + 82, top + 92, 10, CREAM, 6)
    outlined_rrect(cx - 98, top + 90, cx + 98, top + 148, 10, (150, 92, 58), 6)
    # icing drips + cherries
    for dx in range(-84, 90, 28):
        ellipse(cx + dx, top + 96, 13, 16, PINK)
    for dx in (-48, -16, 16, 48):
        outlined_ellipse(cx + dx, top + 2, 11, 11, RED, 4)
    for dx in (-60, -20, 20, 60):
        circle(cx + dx, top + 66, 7, TEAL if dx < 0 else ORANGE)
    # tray + stem
    outlined_ellipse(cx, top + 156, 122, 17, (210, 214, 220), 6)
    outlined_poly([(cx - 16, top + 166), (cx + 16, top + 166),
                   (cx + 30, top + 196), (cx - 30, top + 196)],
                  (190, 196, 204), 5)
    # Mum's forearm reaching in under the tray from her dress (kept
    # below the cake so the cake cannot chop it into a floating stick)
    line(244, 634, cx - 6, top + 192, 36, INK)
    line(244, 634, cx - 6, top + 192, 26, TEAL)
    outlined_ellipse(cx, top + 196, 24, 13, SKIN, 5)


def man_with_blower():
    """Right: cheeks puffed, party blower unrolled toward grandpa."""
    cx = 848
    outlined_poly([(cx - 88, 760), (cx - 96, 560), (cx - 62, 452),
                   (cx + 20, 452), (cx + 62, 520), (cx + 78, 760)],
                  (84, 110, 180), 7)
    outlined_poly([(cx - 88, 760), (cx + 78, 760), (cx + 74, 700),
                   (cx - 84, 700)], (66, 90, 152), 5)
    outlined_ellipse(cx, 392, 66, 74, SKIN3, 7)
    ellipse(cx, 330, 62, 34, (40, 30, 26))      # hair cap
    ellipse(cx, 352, 56, 30, SKIN3)
    party_hat(cx - 24, 322, -30, BLUE, YELLOW)
    face_eyes_open(cx - 8, 396, 26, look=-8)    # eyes on grandpa
    curve((cx - 58, 364), (cx - 38, 354), (cx - 18, 362), 6, INK)
    curve((cx - 6, 362), (cx + 14, 352), (cx + 34, 360), 6, INK)
    # puffed cheeks
    outlined_ellipse(cx - 46, 442, 26, 22, SKIN3, 5)
    outlined_ellipse(cx + 34, 442, 26, 22, SKIN3, 5)
    ellipse(cx - 8, 422, 9, 13, (178, 114, 78))
    outlined_ellipse(cx - 26, 458, 13, 11, (120, 40, 40), 5)  # pursed lips
    # shirt V, buttons and a pocket to break up the flat blue block
    outlined_poly([(cx - 32, 462), (cx + 20, 462), (cx - 6, 498)], CREAM, 5)
    for y in (548, 600, 652):
        circle(cx - 6, y, 6, CREAM)
    outlined_rrect(cx - 62, 578, cx - 26, 614, 6, (66, 90, 152), 4)
    # raised free hand, frozen mid-wave
    line(cx + 58, 540, cx + 104, 452, 32, (84, 110, 180))
    outlined_ellipse(cx + 110, 438, 19, 24, SKIN3, 5)
    for dx in (-12, 0, 12):
        line(cx + 110 + dx, 420, cx + 110 + dx * 1.5, 392, 9, SKIN3)
        line(cx + 110 + dx, 420, cx + 110 + dx * 1.5, 392, 9, SKIN3)


def blower():
    """Unrolled paper blower from the man's mouth toward the chair."""
    # paper tube, slightly drooping, with curled tip
    path([(812, 458), (736, 470), (676, 492)], 30, INK)
    path([(812, 458), (736, 470), (676, 492)], 20, YELLOW)
    for x, y in ((772, 463), (730, 472), (696, 484)):
        line(x, y - 11, x - 6, y + 11, 9, RED)
    ring(656, 506, 24, 24, 13, INK)
    ring(656, 506, 24, 24, 7, PINK)
    circle(656, 506, 6, YELLOW)


def kid_laughing():
    """Front-left kid: both hands over mouth, shoulders shaking."""
    cx, cy = 168, 716
    ellipse(cx, 966, 88, 15, (168, 104, 66))   # contact shadow
    outlined_poly([(cx - 70, 960), (cx - 58, 820), (cx - 24, 772),
                   (cx + 44, 772), (cx + 72, 850), (cx + 76, 960)],
                  ORANGE, 7)
    curve((cx - 32, 786), (cx, 810), (cx + 36, 786), 12, CREAM)  # collar
    line(cx - 58, 924, cx + 62, 924, 10, CREAM)                  # hem stripe
    outlined_ellipse(cx, cy, 60, 64, SKIN, 7)
    # curly hair
    for dx, dy in ((-44, -34), (-18, -52), (12, -54), (40, -38), (52, -12)):
        outlined_ellipse(cx + dx, cy + dy, 24, 24, BROWN, 5)
    party_hat(cx - 34, cy - 62, -34, GREEN, YELLOW)
    # squeezed-shut laughing eyes
    curve((cx - 40, cy + 2), (cx - 24, cy - 12), (cx - 8, cy + 2), 7, INK)
    curve((cx + 12, cy + 2), (cx + 28, cy - 12), (cx + 44, cy + 2), 7, INK)
    cheek(cx - 38, cy + 30)
    cheek(cx + 42, cy + 30)
    # arms up to the hands clamped over his mouth
    for s in (-1, 1):
        line(cx + s * 56, cy + 128, cx + s * 20, cy + 56, 36, INK)
        line(cx + s * 56, cy + 128, cx + s * 20, cy + 56, 26, ORANGE)
    outlined_ellipse(cx - 15, cy + 48, 29, 22, SKIN, 6, rot=0.5)
    outlined_ellipse(cx + 19, cy + 48, 29, 22, SKIN, 6, rot=-0.5)
    for dx in (-24, -13, 13, 24):
        line(cx + dx, cy + 40, cx + dx, cy + 54, 3.5, INK)
    # shake lines
    for sx, sy in ((cx - 92, cy + 60), (cx + 96, cy + 46)):
        curve((sx, sy - 26), (sx + (14 if sx < cx else -14), sy),
              (sx, sy + 26), 6, INK)


def girl_gasping():
    """Front-right girl: hands on cheeks, gasp frozen, balloon in fist."""
    cx, cy = 862, 716
    ellipse(cx, 966, 88, 15, (168, 104, 66))   # contact shadow
    outlined_poly([(cx - 76, 960), (cx - 72, 850), (cx - 44, 772),
                   (cx + 24, 772), (cx + 58, 820), (cx + 70, 960)],
                  PURPLE, 7)
    # pigtails
    outlined_ellipse(cx - 66, cy - 6, 24, 44, DARK, 6, rot=0.35)
    outlined_ellipse(cx + 66, cy - 6, 24, 44, DARK, 6, rot=-0.35)
    outlined_ellipse(cx - 52, cy - 44, 13, 13, PINK, 4)
    outlined_ellipse(cx + 52, cy - 44, 13, 13, PINK, 4)
    curve((cx - 30, 786), (cx, 810), (cx + 32, 786), 12, CREAM)  # collar
    line(cx - 62, 924, cx + 58, 924, 10, PINK)                   # hem stripe
    for dx, dy in ((-34, 856), (30, 884), (-28, 892)):
        circle(cx + dx, dy, 6, (186, 158, 224))
    outlined_ellipse(cx, cy, 60, 64, SKIN3, 7)
    ellipse(cx, cy - 40, 58, 32, DARK)
    ellipse(cx, cy - 22, 52, 26, SKIN3)
    party_hat(cx + 30, cy - 60, 34, RED, YELLOW)
    face_eyes_open(cx, cy + 6, 24, look=-6)
    curve((cx - 38, cy - 22), (cx - 22, cy - 32), (cx - 6, cy - 24), 6, INK)
    curve((cx + 8, cy - 24), (cx + 24, cy - 32), (cx + 38, cy - 22), 6, INK)
    outlined_ellipse(cx, cy + 44, 14, 18, (120, 40, 40), 6)  # gasp O
    cheek(cx - 40, cy + 32)
    cheek(cx + 40, cy + 32)
    # arms up to the hands pressed to her cheeks
    for s in (-1, 1):
        line(cx + s * 58, cy + 132, cx + s * 48, cy + 58, 36, INK)
        line(cx + s * 58, cy + 132, cx + s * 48, cy + 58, 26, PURPLE)
    outlined_ellipse(cx - 47, cy + 38, 18, 26, SKIN3, 6, rot=0.3)
    outlined_ellipse(cx + 47, cy + 38, 18, 26, SKIN3, 6, rot=-0.3)


# ---- grandpa in his armchair ----------------------------------------------

def armchair():
    ellipse(512, 884, 196, 32, (160, 66, 54))   # contact shadow on rug
    # legs
    for x in (392, 612):
        outlined_poly([(x, 820), (x + 26, 820), (x + 20, 884),
                       (x + 4, 884)], BROWN, 6)
    # tall back
    outlined_rrect(348, 300, 676, 700, 90, CHAIR, 8)
    outlined_rrect(386, 338, 638, 668, 70, CHAIR3, 5)
    # button tufts
    for x in (440, 512, 584):
        for y in (400, 480, 560):
            circle(x, y, 7, CHAIR2)
    # seat + arms
    outlined_rrect(372, 640, 652, 760, 40, CHAIR2, 7)
    outlined_rrect(322, 560, 428, 800, 52, CHAIR, 8)    # left arm
    outlined_rrect(596, 560, 702, 800, 52, CHAIR, 8)    # right arm
    ellipse(375, 592, 44, 26, CHAIR3)
    ellipse(649, 592, 44, 26, CHAIR3)
    outlined_rrect(360, 740, 664, 836, 36, CHAIR, 8)    # base front


def grandpa():
    cx = 512
    # sweater torso sinking into the chair
    outlined_poly([(cx - 104, 700), (cx - 96, 540), (cx - 52, 478),
                   (cx + 52, 478), (cx + 96, 540), (cx + 104, 700)],
                  MUSTARD, 7)
    # cardigan V + buttons
    outlined_poly([(cx - 34, 482), (cx + 34, 482), (cx, 580)], CREAM, 5)
    for y in (596, 632, 668):
        circle(cx, y, 7, BROWN)
    # head, tilted to his left (viewer right), chin dropping
    hx, hy = cx + 16, 392
    outlined_ellipse(hx - 78, hy + 6, 20, 28, SKIN, 6)   # ears
    outlined_ellipse(hx + 78, hy + 18, 20, 28, SKIN, 6)
    outlined_ellipse(hx, hy, 80, 86, SKIN, 8, rot=0.10)
    # white hair only at the sides; bald dome with a shine
    ellipse(hx - 66, hy - 34, 26, 52, HAIRW, rot=0.35)
    ellipse(hx + 70, hy - 20, 24, 48, HAIRW, rot=-0.3)
    ellipse(hx - 30, hy - 58, 30, 14, (255, 226, 190), rot=-0.35)
    # crooked party hat someone perched on him
    party_hat(hx - 52, hy - 78, -52, TEAL, YELLOW)
    # bushy white brows, peacefully closed eyes (above the slipped glasses)
    curve((hx - 56, hy - 26), (hx - 34, hy - 36), (hx - 12, hy - 28), 12, HAIRW)
    curve((hx + 16, hy - 20), (hx + 38, hy - 29), (hx + 58, hy - 18), 12, HAIRW)
    curve((hx - 52, hy - 2), (hx - 32, hy + 10), (hx - 14, hy - 2), 7, INK)
    curve((hx + 18, hy + 4), (hx + 36, hy + 16), (hx + 54, hy + 4), 7, INK)
    cheek(hx - 58, hy + 34)
    cheek(hx + 64, hy + 40)
    # moustache split wide so the snoring mouth stays visible between it
    ellipse(hx - 40, hy + 66, 34, 14, HAIRW, rot=0.25)
    ellipse(hx + 44, hy + 70, 34, 14, HAIRW, rot=-0.20)
    # mouth hanging open in a snore, big enough to read at a glance
    outlined_ellipse(hx + 2, hy + 76, 18, 13, (120, 40, 40), 6)
    ellipse(hx + 2, hy + 82, 10, 6, PINK)
    # glasses slipped down below his closed eyes, smaller so they stop
    # swallowing his nose and moustache
    ring(hx - 34, hy + 38, 21, 21, 6, INK)
    ring(hx + 38, hy + 44, 21, 21, 6, INK)
    line(hx - 13, hy + 40, hx + 17, hy + 43, 6, INK)
    # big nose poking out between the slipped glasses, drawn last
    outlined_ellipse(hx + 2, hy + 44, 15, 22, SKIN2, 5, rot=0.12)
    ellipse(hx - 3, hy + 36, 5, 8, (255, 226, 190), rot=0.12)
    # sleeves resting down to his lap
    for s in (-1, 1):
        line(cx + s * 88, 548, cx + s * 52, 668, 54, INK)
        line(cx + s * 88, 548, cx + s * 52, 668, 42, MUSTARD)
    # trouser legs emerging under the blanket, so the slippers are worn,
    # not floating ovals (blanket hem drawn next overlaps their tops)
    outlined_rrect(cx - 90, 788, cx - 36, 862, 16, (104, 92, 124), 6)
    outlined_rrect(cx + 38, 788, cx + 92, 862, 16, (104, 92, 124), 6)
    # soft plaid blanket draped over his lap: tapered sides and a wavy
    # hem so it reads as cloth over knees, not a suitcase
    outlined_poly([(cx - 104, 660), (cx + 104, 660), (cx + 122, 682),
                   (cx + 112, 802), (cx + 72, 822), (cx + 24, 812),
                   (cx - 24, 824), (cx - 72, 814), (cx - 110, 800),
                   (cx - 122, 682)], TEAL, 8)
    # knee mounds under the cloth, so it drapes over legs, not a box
    ellipse(cx - 56, 744, 52, 40, (70, 152, 148))
    ellipse(cx + 56, 744, 52, 40, (70, 152, 148))
    # gentle plaid, both directions, kept inside the drape
    for x in (cx - 84, cx - 28, cx + 28, cx + 84):
        line(x, 692, x + (6 if x < cx else -6), 800, 5, TEAL2)
    for y in (728, 776):
        line(cx - 108, y, cx + 108, y - 6, 5, TEAL2)
        line(cx - 108, y + 9, cx + 108, y + 3, 4, (240, 199, 120))
    # curved drape folds either side of the knees
    curve((cx - 96, 700), (cx - 104, 756), (cx - 92, 802), 5, TEAL2)
    curve((cx + 96, 700), (cx + 104, 756), (cx + 92, 802), 5, TEAL2)
    # short gold fringe along the hem
    for fx in range(cx - 96, cx + 97, 24):
        line(fx, 816, fx - 3, 832, 6, RUG2)
    # folded top edge peeking out either side of his folded hands
    curve((cx - 114, 702), (cx, 678), (cx + 114, 704), 18, INK)
    curve((cx - 114, 702), (cx, 678), (cx + 114, 704), 10, CREAM)
    # hands folded on top of the blanket, rising with his breathing
    outlined_ellipse(cx - 28, 676, 32, 19, SKIN, 6, rot=0.3)
    outlined_ellipse(cx + 28, 680, 32, 19, SKIN, 6, rot=-0.3)
    for dx in (-13, 0, 13):
        line(cx - 28 + dx, 666, cx - 24 + dx, 686, 4, INK)
        line(cx + 28 + dx, 670, cx + 32 + dx, 690, 4, INK)
    # slippers poking out under the blanket
    outlined_ellipse(cx - 62, 862, 46, 24, (120, 84, 160), 7, rot=0.12)
    outlined_ellipse(cx + 66, 862, 46, 24, (120, 84, 160), 7, rot=-0.12)
    ellipse(cx - 78, 852, 18, 10, (168, 138, 205))
    ellipse(cx + 50, 852, 18, 10, (168, 138, 205))


def zzz():
    """Three growing Z's drifting up from the snore (comic symbol)."""
    for (x, y, s, wdt) in ((618, 300, 26, 9), (668, 238, 38, 12),
                           (734, 158, 54, 16)):
        path([(x, y), (x + s, y), (x, y + s), (x + s, y + s)], wdt, BLUE)
        path([(x, y), (x + s, y), (x, y + s), (x + s, y + s)],
             max(3, wdt - 6), (150, 190, 240))


def streamer(x, y, c):
    pts = [(x + 26 * math.sin(i / 2.6), y + i * 13) for i in range(9)]
    path(pts, 9, c)


def draw():
    background()
    bunting()
    balloon(96, 168, 56, 70, RED, (150, 470))
    balloon(196, 116, 46, 58, TEAL, (205, 430))
    balloon(928, 168, 56, 70, PURPLE, (880, 470))
    balloon(828, 116, 46, 58, ORANGE, (820, 430))
    streamer(268, 150, PINK)
    streamer(756, 150, TEAL)
    confetti([(300, 210, 0.4), (420, 150, 1.1), (610, 180, 0.2),
              (716, 260, 0.9), (250, 330, 1.4), (780, 350, 0.5),
              (356, 268, 0.8), (660, 320, 1.2), (470, 208, 0.3),
              (560, 128, 1.0), (88, 432, 0.6), (968, 522, 1.3)])
    woman_with_cake()
    man_with_blower()
    armchair()
    grandpa()
    cake()               # held in front of the chair arm
    blower()             # unrolled toward grandpa's ear
    kid_laughing()
    girl_gasping()
    confetti([(312, 356, 0.7), (724, 416, 0.2), (512, 250, 1.2),
              (408, 330, 0.5), (294, 706, 0.9),
              (730, 706, 0.4), (452, 140, 0.6)])
    zzz()


# ---- PNG output -----------------------------------------------------------

def downsample():
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * RW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, pixels):
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    size = write_png(out, downsample())
    print(f"wrote {out} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
