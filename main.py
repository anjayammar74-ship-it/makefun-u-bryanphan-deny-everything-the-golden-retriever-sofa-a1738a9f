#!/usr/bin/env python3
"""Deny Everything: a golden retriever sitting proudly in the middle of a
sofa cushion that has exploded, wearing the calm of a dog who is certain
nothing happened.

One editorial-cartoon picture, drawn procedurally with the standard library
only (no Pillow, no network). The scene is rasterised at 2x with scanline
span fills, box-downsampled to 1024x1024 for clean edges, and written as a
PNG encoded by hand (zlib + struct) to /output/entry.png.

Deterministic: every shape, puff and stitch is a fixed literal, so two runs
produce byte-identical output from any working directory.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final picture is SIZE x SIZE
SS = 2               # supersampling factor while drawing
W = SIZE * SS        # canvas width/height in device pixels

# ---------------------------------------------------------------- palette
INK = (51, 42, 36)          # warm near-black outline
WALL = (243, 231, 205)      # cream wall
WALL_SHADE = (233, 216, 182)
FLOOR = (196, 148, 98)      # warm wood
FLOOR_LINE = (172, 124, 78)
RUG = (178, 84, 74)         # muted brick red
RUG_RING = (222, 178, 128)
SOFA = (43, 118, 128)       # deep teal
SOFA_DARK = (32, 92, 102)
SOFA_LIGHT = (74, 148, 156)
CUSHION = (96, 168, 172)
CUSHION_DARK = (70, 138, 146)
TEAR_DARK = (24, 54, 60)    # dark inside of the burst cushion
FLUFF = (255, 255, 255)
FLUFF_SHADE = (206, 220, 230)
FLUFF_LINE = (148, 170, 186)
GOLD = (232, 163, 61)       # golden retriever coat
GOLD_DARK = (201, 122, 36)  # ears / shading
GOLD_DEEP = (172, 98, 28)
CREAM = (250, 231, 190)     # muzzle, chest, paws
NOSE = (43, 34, 32)
PINK = (238, 138, 138)      # paw pad / tongue
COLLAR = (214, 69, 65)
TAG = (246, 196, 69)
SPRING = (120, 128, 136)
FRAME = (122, 82, 52)
ART_SKY = (168, 205, 220)
ART_HILL = (122, 176, 110)
ART_SUN = (250, 205, 84)

# ---------------------------------------------------------------- canvas
_rows = [bytearray(W * 3) for _ in range(W)]


def _span(y, x0, x1, color):
    """Fill one horizontal run of device pixels."""
    if y < 0 or y >= W:
        return
    if x0 > x1:
        x0, x1 = x1, x0
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    row = _rows[y]
    r, g, b = color
    seg = bytes((r, g, b)) * (x1 - x0 + 1)
    row[x0 * 3:(x1 + 1) * 3] = seg


def _dev(v):
    return int(round(v * SS))


# ---------------------------------------------------------------- shapes
def poly(points, color, outline=None, ow=6):
    """Filled polygon (scanline even-odd), points in picture coordinates."""
    pts = [(_dev(x), _dev(y)) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(max(0, min(ys)), min(W - 1, max(ys)) + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color)
    if outline is not None:
        polyline(points, ow, outline, close=True)


def ellipse(cx, cy, rx, ry, color, rot=0.0, outline=None, ow=6):
    """Filled (optionally rotated) ellipse, picture coordinates."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    reach = math.hypot(rx, ry)
    y_lo = _dev(cy - reach)
    y_hi = _dev(cy + reach)
    # Solve ((x')/rx)^2 + ((y')/ry)^2 = 1 for x on each scanline, where
    # x' = dx*ca + dy*sa and y' = -dx*sa + dy*ca, dx = x - cx, dy = y - cy.
    A = (ca / rx) ** 2 + (sa / ry) ** 2
    for yd in range(max(0, y_lo), min(W - 1, y_hi) + 1):
        dy = yd / SS - cy
        B = 2.0 * dy * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
        C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1.0
        disc = B * B - 4.0 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        x_lo = cx + (-B - root) / (2.0 * A)
        x_hi = cx + (-B + root) / (2.0 * A)
        _span(yd, _dev(x_lo), _dev(x_hi), color)
    if outline is not None:
        pts = []
        for i in range(72):
            t = 2.0 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        polyline(pts, ow, outline, close=True)


def circle(cx, cy, r, color, outline=None, ow=6):
    ellipse(cx, cy, r, r, color, outline=outline, ow=ow)


def line(p1, p2, width, color):
    """Thick segment with round caps."""
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, width / 2.0, color)
    circle(x2, y2, width / 2.0, color)


def polyline(points, width, color, close=False):
    pts = list(points)
    if close and pts:
        pts.append(pts[0])
    for i in range(len(pts) - 1):
        line(pts[i], pts[i + 1], width, color)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, color, rot=0.0):
    """Elliptical arc stroke, angles in degrees (0 = right, clockwise)."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    steps = max(8, int(abs(end_deg - start_deg) / 4))
    pts = []
    for i in range(steps + 1):
        t = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    polyline(pts, width, color)


def rrect(x, y, w, h, r, color, outline=None, ow=6):
    """Rounded rectangle, top-left corner plus size."""
    poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
          (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)],
         color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)
    poly([(x, y + r), (x + w, y + r), (x + w, y + h - r), (x, y + h - r)],
         color)
    poly([(x + r, y), (x + w - r, y), (x + w - r, y + h), (x + r, y + h)],
         color)
    if outline is not None:
        pts = []
        corners = ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                   (x + r, y + h - r, 90), (x + r, y + r, 180))
        for cx, cy, start in corners:
            for i in range(13):
                t = math.radians(start + 90 * i / 12)
                pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        polyline(pts, ow, outline, close=True)


def puff(cx, cy, scale, shade=True):
    """One cloud of cushion stuffing: overlapping white lobes, pale outline,
    a soft blue-grey shadow crescent underneath."""
    lobes = [(-0.62, 0.10, 0.42), (-0.28, -0.22, 0.52), (0.14, -0.30, 0.56),
             (0.52, -0.10, 0.46), (0.66, 0.18, 0.36), (0.24, 0.22, 0.48),
             (-0.22, 0.24, 0.46)]
    if shade:
        for ox, oy, orr in lobes:
            circle(cx + ox * scale, cy + (oy + 0.10) * scale,
                   orr * scale, FLUFF_SHADE)
    for ox, oy, orr in lobes:
        circle(cx + ox * scale, cy + oy * scale, orr * scale + 3, FLUFF_LINE)
    for ox, oy, orr in lobes:
        circle(cx + ox * scale, cy + oy * scale, orr * scale, FLUFF)


def tuft(cx, cy, scale, color=GOLD_DARK):
    """Small zig-zag fur tuft pointing down."""
    pts = [(cx - scale, cy), (cx - scale * 0.45, cy + scale * 0.9),
           (cx - scale * 0.18, cy + scale * 0.25),
           (cx + scale * 0.12, cy + scale * 1.05),
           (cx + scale * 0.38, cy + scale * 0.25),
           (cx + scale * 0.68, cy + scale * 0.85), (cx + scale, cy),
           (cx + scale * 0.5, cy - scale * 0.35),
           (cx - scale * 0.5, cy - scale * 0.35)]
    poly(pts, color)


def dashed(points, width, color, dash=16, gap=12):
    """Dashed stitch line along a polyline."""
    for i in range(len(points) - 1):
        (x1, y1), (x2, y2) = points[i], points[i + 1]
        length = math.hypot(x2 - x1, y2 - y1)
        if length == 0:
            continue
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        t = 0.0
        while t < length:
            t2 = min(length, t + dash)
            line((x1 + ux * t, y1 + uy * t), (x1 + ux * t2, y1 + uy * t2),
                 width, color)
            t = t2 + gap


# ---------------------------------------------------------------- scene
def draw_room():
    poly([(0, 0), (1024, 0), (1024, 712), (0, 712)], WALL)
    poly([(0, 712), (1024, 712), (1024, 1024), (0, 1024)], FLOOR)
    # floor boards
    for y in (768, 836, 916):
        line((0, y), (1024, y), 4, FLOOR_LINE)
    for x, y in ((180, 712), (520, 768), (860, 712), (330, 836),
                 (700, 916), (90, 916)):
        line((x, y), (x - 26, y + 56), 4, FLOOR_LINE)
    # skirting board
    poly([(0, 692), (1024, 692), (1024, 716), (0, 716)], WALL_SHADE)
    line((0, 692), (1024, 692), 4, INK)
    # rug
    ellipse(512, 912, 448, 98, RUG, outline=INK, ow=6)
    ellipse(512, 912, 388, 76, RUG_RING)
    ellipse(512, 912, 340, 60, RUG)
    # picture frame, knocked crooked by the blast (rotated quad)
    cx, cy, ang = 196, 178, math.radians(-9)
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(px, py):
        return (cx + px * ca - py * sa, cy + px * sa + py * ca)

    poly([rot(-118, -88), rot(118, -88), rot(118, 88), rot(-118, 88)],
         FRAME, outline=INK, ow=6)
    poly([rot(-96, -66), rot(96, -66), rot(96, 66), rot(-96, 66)], ART_SKY)
    sun = rot(52, -34)
    circle(sun[0], sun[1], 24, ART_SUN)
    poly([rot(-96, 66), rot(-30, 6), rot(28, 40), rot(66, 12), rot(96, 44),
          rot(96, 66)], ART_HILL)
    # a second, smaller frame on the right, also crooked the other way
    cx, cy, ang = 842, 162, math.radians(7)
    ca, sa = math.cos(ang), math.sin(ang)
    poly([rot(-76, -96), rot(76, -96), rot(76, 96), rot(-76, 96)],
         FRAME, outline=INK, ow=6)
    poly([rot(-56, -76), rot(56, -76), rot(56, 76), rot(-56, 76)], CREAM)
    head = rot(0, -18)
    circle(head[0], head[1], 30, GOLD)
    ear_l, ear_r = rot(-34, -6), rot(34, -6)
    ellipse(ear_l[0], ear_l[1], 13, 30, GOLD_DARK, rot=14)
    ellipse(ear_r[0], ear_r[1], 13, 30, GOLD_DARK, rot=-14)
    nose = rot(0, -4)
    ellipse(nose[0], nose[1], 11, 8, NOSE)
    for ex in (-16, 16):
        eye = rot(ex, -28)
        circle(eye[0], eye[1], 5, NOSE)


def draw_sofa():
    # legs
    for x in (168, 812):
        poly([(x, 768), (x + 44, 768), (x + 36, 838), (x + 8, 838)],
             FRAME, outline=INK, ow=5)
    # backrest
    rrect(118, 322, 788, 348, 78, SOFA, outline=INK, ow=7)
    # back cushions, left and right of the blast zone
    rrect(168, 356, 252, 252, 52, CUSHION, outline=INK, ow=6)
    rrect(604, 356, 252, 252, 52, CUSHION, outline=INK, ow=6)
    # middle back cushion: burst open, dark tear with jagged fabric lips
    poly([(412, 356), (612, 356), (612, 608), (412, 608)], CUSHION_DARK,
         outline=INK, ow=6)
    poly([(436, 392), (512, 356), (590, 394), (572, 470), (600, 544),
          (520, 602), (452, 570), (472, 486), (424, 450)], TEAR_DARK)
    polyline([(436, 392), (512, 356), (590, 394), (572, 470), (600, 544)],
             12, CUSHION)
    polyline([(424, 450), (472, 486), (452, 570), (520, 602)], 12, CUSHION)
    # seat base / front panel
    rrect(118, 612, 788, 172, 42, SOFA_DARK, outline=INK, ow=7)
    line((150, 706), (874, 706), 5, TEAR_DARK)
    # surviving seat cushions, shoved sideways and askew
    poly([(196, 596), (420, 578), (438, 664), (210, 682)], CUSHION,
         outline=INK, ow=6)
    poly([(604, 578), (828, 596), (814, 682), (586, 664)], CUSHION,
         outline=INK, ow=6)
    dashed([(222, 618), (408, 602)], 5, CUSHION_DARK)
    dashed([(616, 602), (802, 618)], 5, CUSHION_DARK)
    # armrests
    rrect(76, 462, 156, 322, 64, SOFA, outline=INK, ow=7)
    rrect(792, 462, 156, 322, 64, SOFA, outline=INK, ow=7)
    ellipse(154, 492, 62, 30, SOFA_LIGHT)
    ellipse(870, 492, 62, 30, SOFA_LIGHT)


def draw_blast():
    """The exploded middle cushion: stuffing halo, torn halves, a spring."""
    # dark crater the dog is planted in
    ellipse(512, 640, 196, 92, TEAR_DARK)
    # halo of stuffing bursting out behind the dog
    for cx, cy, s in ((312, 462, 78), (392, 408, 64), (512, 392, 56),
                      (640, 410, 64), (714, 466, 72), (330, 606, 64),
                      (694, 606, 64)):
        puff(cx, cy, s)
    # torn cushion halves leaning away, jagged white seam edges
    poly([(262, 552), (446, 534), (418, 584), (454, 612), (412, 646),
          (448, 682), (406, 710), (282, 700), (248, 618)], CUSHION,
         outline=INK, ow=6)
    poly([(762, 552), (578, 534), (606, 584), (570, 612), (612, 646),
          (576, 682), (618, 710), (742, 700), (776, 618)], CUSHION,
         outline=INK, ow=6)
    # white stuffing strip along each jagged edge
    polyline([(446, 534), (418, 584), (454, 612), (412, 646), (448, 682),
              (406, 710)], 23, FLUFF)
    polyline([(578, 534), (606, 584), (570, 612), (612, 646), (576, 682),
              (618, 710)], 23, FLUFF)
    dashed([(316, 592), (404, 580)], 5, CUSHION_DARK)
    dashed([(620, 580), (708, 592)], 5, CUSHION_DARK)
    # stuffing still bursting out of both torn seams, beside the haunches
    puff(404, 584, 46)
    puff(620, 584, 46)
    # a coil spring has escaped and is still bouncing, left of the dog
    spring = [(338, 636), (306, 612), (352, 592), (310, 570), (354, 550),
              (322, 528)]
    polyline(spring, 11, SPRING)
    polyline(spring, 4, INK)
    puff(326, 500, 40)
    # torn fabric flap hanging over the front edge
    poly([(286, 688), (372, 680), (360, 742), (330, 716), (312, 758),
          (292, 726)], CUSHION_DARK, outline=INK, ow=5)


def draw_dog():
    # feathery tail plume sweeping up along the seat to the left, wagging
    ellipse(276, 648, 108, 38, GOLD_DARK, rot=-30, outline=INK, ow=6)
    ellipse(268, 640, 88, 26, GOLD, rot=-30)
    ellipse(244, 630, 42, 15, CREAM, rot=-30)
    # haunches
    ellipse(398, 694, 98, 88, GOLD, outline=INK, ow=7)
    ellipse(626, 694, 98, 88, GOLD, outline=INK, ow=7)
    # hind paws splayed in the fluff
    ellipse(366, 778, 58, 27, CREAM, outline=INK, ow=6)
    ellipse(658, 778, 58, 27, CREAM, outline=INK, ow=6)
    for px in (366, 658):
        line((px - 18, 760), (px - 18, 786), 5, GOLD_DARK)
        line((px + 16, 760), (px + 16, 786), 5, GOLD_DARK)
    # body: proud upright chest tapering to the hips
    poly([(428, 452), (596, 452), (640, 580), (656, 716), (368, 716),
          (384, 580)], GOLD, outline=INK, ow=7)
    ellipse(512, 606, 96, 142, CREAM)
    tuft(512, 690, 44, CREAM)
    # planted front leg (viewer left), paw flat in the crater
    rrect(448, 606, 50, 146, 24, GOLD, outline=INK, ow=6)
    ellipse(473, 614, 34, 22, GOLD)
    ellipse(473, 762, 50, 26, CREAM, outline=INK, ow=6)
    line((455, 746), (455, 774), 5, GOLD_DARK)
    line((491, 746), (491, 774), 5, GOLD_DARK)
    # collar and tag
    arc(512, 452, 104, 62, 18, 162, 26, COLLAR)
    arc(512, 452, 104, 62, 18, 162, 26, COLLAR)
    circle(512, 524, 17, TAG, outline=INK, ow=5)
    circle(512, 524, 6, COLLAR)
    # ears: long, floppy, darker than the coat
    ellipse(374, 392, 56, 128, GOLD_DARK, rot=13, outline=INK, ow=7)
    ellipse(650, 392, 56, 128, GOLD_DARK, rot=-13, outline=INK, ow=7)
    ellipse(382, 404, 30, 92, GOLD_DEEP, rot=13)
    ellipse(642, 404, 30, 92, GOLD_DEEP, rot=-13)
    # head, chin up
    ellipse(512, 356, 152, 138, GOLD, outline=INK, ow=7)
    tuft(512, 226, 40, GOLD)
    # cheek ruffs
    tuft(392, 420, 34, GOLD)
    tuft(632, 420, 34, GOLD)
    # muzzle
    ellipse(512, 426, 84, 60, CREAM, outline=INK, ow=6)
    ellipse(512, 396, 36, 25, NOSE)
    ellipse(500, 388, 12, 7, (120, 108, 104))
    line((512, 420), (512, 442), 6, INK)
    # smug little smile, one corner lifted
    arc(486, 438, 30, 20, 18, 118, 7, INK)
    arc(540, 436, 30, 20, 62, 158, 7, INK)
    # eyes: half-lidded, pupils slid sideways -- total innocence
    for ex in (452, 572):
        ellipse(ex, 344, 31, 27, FLUFF, outline=INK, ow=6)
        circle(ex - 13, 350, 12, NOSE)
        circle(ex - 17, 345, 4, FLUFF)
        # heavy calm eyelid across the top half
        poly([(ex - 32, 338), (ex + 32, 338), (ex + 26, 316),
              (ex - 26, 316)], GOLD)
        arc(ex, 340, 32, 24, 180, 360, 7, INK)
        line((ex - 32, 338), (ex + 32, 338), 7, INK)
    # raised innocent brows
    arc(452, 306, 34, 18, 195, 345, 8, GOLD_DEEP)
    arc(572, 306, 34, 18, 195, 345, 8, GOLD_DEEP)
    # faint blush
    ellipse(408, 404, 24, 13, PINK)
    ellipse(616, 404, 24, 13, PINK)
    # raised front paw beside the face: the universal sign for "wasn't me",
    # drawn last so the pad reads clearly against ear and sofa
    line((588, 574), (692, 492), 62, INK)
    line((588, 574), (692, 492), 48, GOLD)
    ellipse(720, 458, 46, 54, CREAM, outline=INK, ow=7)
    ellipse(720, 474, 21, 16, PINK)
    for ox, oy in ((-27, 432), (-9, 420), (10, 420), (28, 432)):
        ellipse(720 + ox, oy, 9, 12, PINK)
    # the incriminating tufts: one perched on his head, one in his mouth
    puff(578, 222, 42)
    puff(404, 258, 26)
    puff(596, 456, 16)


def draw_fluff_everywhere():
    # stuffing burying the haunches and spilling over the front edge:
    # he is planted right in the middle of the wreckage
    puff(344, 744, 46)
    puff(682, 744, 46)
    puff(512, 816, 42)
    # drifts on the armrests and backrest
    puff(150, 452, 56)
    puff(878, 448, 60)
    puff(238, 330, 44)
    puff(800, 326, 48)
    # piles spilling onto the floor
    puff(196, 856, 96)
    puff(838, 862, 102)
    puff(512, 902, 72)
    puff(330, 918, 58)
    puff(700, 924, 62)
    # airborne fluff, still settling, with motion ticks
    for cx, cy, s in ((128, 250, 40), (292, 150, 34), (700, 132, 38),
                      (918, 268, 42), (176, 560, 36), (856, 580, 38),
                      (452, 108, 30), (612, 84, 26)):
        puff(cx, cy, s)
    for x, y in ((104, 320), (330, 216), (742, 196), (884, 344)):
        arc(x, y, 30, 20, 200, 320, 6, FLUFF_LINE)
    # single stray wisps
    for cx, cy, r in ((368, 96, 13), (540, 150, 11), (96, 420, 12),
                      (938, 452, 13), (258, 742, 12), (776, 748, 12),
                      (452, 838, 11), (596, 852, 10)):
        circle(cx, cy, r + 3, FLUFF_LINE)
        circle(cx, cy, r, FLUFF)


def render():
    draw_room()
    draw_sofa()
    draw_blast()
    draw_dog()
    draw_fluff_everywhere()
    # box-downsample SS x SS blocks to the final size
    out = []
    for y in range(SIZE):
        row = bytearray(SIZE * 3)
        src = [_rows[y * SS + k] for k in range(SS)]
        for x in range(SIZE):
            base = x * SS * 3
            for ch in range(3):
                total = 0
                for k in range(SS):
                    srow = src[k]
                    for j in range(SS):
                        total += srow[base + j * 3 + ch]
                row[x * 3 + ch] = total // (SS * SS)
        out.append(bytes(row))
    return out


def png_bytes(rows):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = png_bytes(render())
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
