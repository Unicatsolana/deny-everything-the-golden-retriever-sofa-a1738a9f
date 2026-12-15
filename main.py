#!/usr/bin/env python3
"""Deny Everything: golden retriever in exploded sofa cushion fluff.

Editorial cartoon, drawn by a hand-written rasterizer using only the
Python standard library (math, os, sys, zlib, struct, binascii).
No imaging library, no font files, no assets: shapes are scanline-filled polygons,
ellipses and rounded rectangles on an RGB bytearray, the caption is a
stroke font defined below, and the PNG container is encoded by hand.

Scene: a golden retriever sits upright on a mound of white cushion
fluff spilling off a teal sofa, right paw planted on the torn coral
cushion remnant, half-lidded side-eye slid away from the evidence,
fluff on his head and at his mouth corner, saying
"It was already like this."

Rendered at 2x and box-downscaled for anti-aliasing. Deterministic:
every position is fixed in the source, no randomness anywhere.

Output: entry.png (1024x1024) in $MAKEFUN_OUTPUT_DIR if set, else
argv[1] if given, else /output.
"""

import binascii
import math
import os
import struct
import sys
import zlib

S = 2       # supersampling factor; drawing coords are in 1024 space
W = 1024    # final image is W x W
SS = W * S  # supersampled canvas edge

INK = (51, 36, 26)
WALL = (246, 231, 200)
FLOOR = (201, 139, 90)
FLOOR_LINE = (176, 116, 72)
RUG = (168, 64, 56)
RUG_RING = (196, 96, 84)
SOFA = (31, 111, 107)
SOFA_LIGHT = (46, 140, 134)
SOFA_DARK = (22, 82, 79)
CUSHION = (232, 98, 62)
CUSHION_DARK = (196, 72, 44)
HOLE = (74, 34, 24)
GOLD = (232, 163, 61)
GOLD_DARK = (199, 124, 40)
GOLD_EAR_LINE = (168, 98, 30)
GOLD_LIGHT = (246, 196, 110)
CREAM = (252, 240, 214)
FLUFF = (255, 253, 248)
FLUFF_SHADE = (214, 226, 232)
COLLAR = (168, 44, 44)
TAG = (244, 197, 66)
TAG_DARK = (196, 148, 32)
WHITE = (255, 255, 255)
NOSE_SHINE = (120, 96, 84)
PAW_PRINT = (214, 190, 150)
FRAME_SKY = (150, 196, 205)
FRAME_HILL = (96, 150, 96)
LEG_WOOD = (90, 58, 36)


# ---------------------------------------------------------------- raster

class Canvas:
    """RGB bytearray canvas with scanline shape fills.

    Public methods take coordinates in 1024 space (plus a movable
    origin oy, used to lift the dog onto the sofa seat); internally
    everything is scaled by S onto the supersampled buffer.
    """

    def __init__(self, bg):
        self.px = bytearray(bytes(bg) * (SS * SS))
        self.oy = 0.0

    # -- low level ---------------------------------------------------
    def _span(self, y, x0, x1, color):
        """Fill pixels [x0, x1) on supersampled row y."""
        if y < 0 or y >= SS:
            return
        if x0 < 0:
            x0 = 0
        if x1 > SS:
            x1 = SS
        if x1 <= x0:
            return
        i = (y * SS + x0) * 3
        self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def _ellipse_span(self, cx, cy, rx, ry, y):
        """x interval of the ellipse on row y, or None."""
        dy = (y + 0.5 - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            return None
        dx = rx * math.sqrt(1.0 - dy * dy)
        return (int(math.floor(cx - dx)), int(math.ceil(cx + dx)))

    def _fill_ellipse_ss(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry))):
            sp = self._ellipse_span(cx, cy, rx, ry, y)
            if sp:
                self._span(y, sp[0], sp[1], color)

    def _ring_ellipse_ss(self, cx, cy, rx, ry, width, color):
        irx, iry = rx - width, ry - width
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry))):
            outer = self._ellipse_span(cx, cy, rx, ry, y)
            if not outer:
                continue
            inner = (self._ellipse_span(cx, cy, irx, iry, y)
                     if irx > 0 and iry > 0 else None)
            if inner is None:
                self._span(y, outer[0], outer[1], color)
            else:
                self._span(y, outer[0], inner[0], color)
                self._span(y, inner[1], outer[1], color)

    def _rrect_span(self, x0, y0, x1, y1, r, y):
        """x interval of a rounded rect on row y, or None."""
        yc = y + 0.5
        if yc < y0 or yc >= y1:
            return None
        if y0 + r <= yc < y1 - r:
            return (int(math.floor(x0)), int(math.ceil(x1)))
        cy = y0 + r if yc < y0 + r else y1 - r
        dy = (yc - cy) / r if r > 0 else 0.0
        if dy <= -1.0 or dy >= 1.0:
            return None
        dx = r * math.sqrt(1.0 - dy * dy)
        return (int(math.floor(x0 + r - dx)), int(math.ceil(x1 - r + dx)))

    def _fill_rrect_ss(self, x0, y0, x1, y1, r, color):
        r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        for y in range(int(math.floor(y0)), int(math.ceil(y1))):
            sp = self._rrect_span(x0, y0, x1, y1, r, y)
            if sp:
                self._span(y, sp[0], sp[1], color)

    # -- shapes in 1024 space ----------------------------------------
    def rect(self, box, fill):
        x0, y0, x1, y1 = box
        for y in range(int((y0 + self.oy) * S), int((y1 + self.oy) * S)):
            self._span(y, int(x0 * S), int(x1 * S), fill)

    def ellipse(self, box, fill, outline=INK, width=6):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2.0 * S, (y0 + y1) / 2.0 * S + self.oy * S
        rx, ry = (x1 - x0) / 2.0 * S, (y1 - y0) / 2.0 * S
        if outline and fill:
            self._fill_ellipse_ss(cx, cy, rx, ry, outline)
            w = width * S
            self._fill_ellipse_ss(cx, cy, rx - w, ry - w, fill)
        elif outline:
            self._ring_ellipse_ss(cx, cy, rx, ry, width * S, outline)
        elif fill:
            self._fill_ellipse_ss(cx, cy, rx, ry, fill)

    def rrect(self, box, radius, fill, outline=INK, width=6):
        x0, y0, x1, y1 = box
        y0, y1 = y0 + self.oy, y1 + self.oy
        if outline and fill:
            self._fill_rrect_ss(x0 * S, y0 * S, x1 * S, y1 * S,
                                radius * S, outline)
            w = width
            self._fill_rrect_ss((x0 + w) * S, (y0 + w) * S,
                                (x1 - w) * S, (y1 - w) * S,
                                max(radius - w, 0) * S, fill)
        elif outline:
            # ring: outer interval minus inner interval, row by row
            r = min(radius, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
            for y in range(int(math.floor(y0 * S)),
                           int(math.ceil(y1 * S))):
                outer = self._rrect_span(x0 * S, y0 * S, x1 * S, y1 * S,
                                         r * S, y)
                if not outer:
                    continue
                inner = self._rrect_span((x0 + width) * S,
                                         (y0 + width) * S,
                                         (x1 - width) * S,
                                         (y1 - width) * S,
                                         max(r - width, 0) * S, y)
                if inner is None:
                    self._span(y, outer[0], outer[1], outline)
                else:
                    self._span(y, outer[0], inner[0], outline)
                    self._span(y, inner[1], outer[1], outline)
        elif fill:
            self._fill_rrect_ss(x0 * S, y0 * S, x1 * S, y1 * S,
                                radius * S, fill)

    def poly(self, pts, fill, outline=INK, width=6):
        p = [(x * S, (y + self.oy) * S) for x, y in pts]
        if fill:
            ys = [q[1] for q in p]
            n = len(p)
            for y in range(int(math.floor(min(ys))),
                           int(math.ceil(max(ys)))):
                yc = y + 0.5
                hits = []
                for i in range(n):
                    ax, ay = p[i]
                    bx, by = p[(i + 1) % n]
                    if (ay <= yc < by) or (by <= yc < ay):
                        hits.append(ax + (yc - ay) * (bx - ax) / (by - ay))
                hits.sort()
                for i in range(0, len(hits) - 1, 2):
                    self._span(y, int(math.floor(hits[i])),
                               int(math.ceil(hits[i + 1])), fill)
        if outline and width:
            self.line(list(pts) + [pts[0]], fill=outline, width=width)

    def line(self, pts, fill=INK, width=6):
        """Thick polyline: filled circles stamped along each segment,
        which gives round caps and round joints for free."""
        r = width * S / 2.0
        p = [(x * S, (y + self.oy) * S) for x, y in pts]
        if len(p) == 1:
            self._fill_ellipse_ss(p[0][0], p[0][1], r, r, fill)
            return
        step = max(1.0, r * 0.45)
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            dist = math.hypot(bx - ax, by - ay)
            n = max(1, int(math.ceil(dist / step)))
            for i in range(n + 1):
                t = i / n
                self._fill_ellipse_ss(ax + (bx - ax) * t,
                                      ay + (by - ay) * t, r, r, fill)

    def arc(self, box, start, end, fill=INK, width=6):
        """Elliptical arc, degrees clockwise from 3 o'clock (y down)."""
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        sweep = (end - start) % 360
        if sweep == 0:
            sweep = 360
        n = max(8, int(sweep / 3))
        pts = []
        for i in range(n + 1):
            a = math.radians(start + sweep * i / n)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, fill=fill, width=width)

    def cloud(self, cx, cy, r, shade=True):
        """A puff of cushion fluff: ink silhouette pass, then white."""
        bumps = [(0, 0, 1.0), (-0.75, 0.18, 0.68), (0.75, 0.15, 0.72),
                 (-0.38, -0.42, 0.62), (0.42, -0.4, 0.66), (0, 0.38, 0.7)]
        for color, grow in ((INK, 5), (FLUFF, 0)):
            for dx, dy, k in bumps:
                rr = r * k + grow
                self.ellipse([cx + dx * r - rr, cy + dy * r - rr,
                              cx + dx * r + rr, cy + dy * r + rr],
                             fill=color, outline=None)
        if shade:
            self.arc([cx - r * 0.55, cy - r * 0.1, cx + r * 0.15,
                      cy + r * 0.75], 20, 150, fill=FLUFF_SHADE, width=5)
            self.arc([cx + r * 0.05, cy - r * 0.55, cx + r * 0.75,
                      cy + r * 0.25], 300, 80, fill=FLUFF_SHADE, width=5)

    def text(self, center, s, size, fill=INK):
        draw_text(self, center, s, size, fill)


# ------------------------------------------------------------- stroke font
# Hand-drawn glyphs on a grid: x 0..6, cap top y=0, x-height top y=5,
# baseline y=14, descender y=18. Each glyph is a list of strokes; a
# stroke is a polyline, or ("dot", x, y) for a filled round dot.
# Only the letters the caption needs are defined.

def _oval(cx, cy, rx, ry, a0=0, a1=360, n=20):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


GLYPHS = {
    "I": [[(1, 0), (5, 0)], [(3, 0), (3, 14)], [(1, 14), (5, 14)]],
    "t": [[(3, 2), (3, 11.5), (3.8, 13.4), (5.4, 14)],
          [(0.6, 5), (5.4, 5)]],
    "w": [[(0, 5), (1.4, 14), (3, 7.2), (4.6, 14), (6, 5)]],
    "a": [_oval(2.8, 9.5, 2.8, 4.5), [(5.6, 5), (5.6, 14)]],
    "s": [[(5.4, 6.6), (4.2, 5.1), (2.2, 5.0), (0.9, 6.4), (1.2, 8.2),
           (3.0, 9.4), (4.9, 10.6), (5.2, 12.4), (3.9, 13.9),
           (1.8, 14.0), (0.6, 12.6)]],
    "l": [[(3, 0), (3, 14)]],
    "r": [[(1, 5), (1, 14)],
          [(1, 8.6), (2.2, 5.8), (4.4, 5.0), (5.8, 6.2)]],
    "e": [[(0.4, 9.2), (5.6, 9.2)],
          _oval(3.0, 9.5, 2.9, 4.5, a0=-32, a1=-328, n=22)],
    "d": [_oval(2.8, 9.5, 2.8, 4.5), [(5.6, 0), (5.6, 14)]],
    "y": [[(0, 5), (3, 11), (6, 5)],
          [(3, 11), (2.4, 15.5), (1.2, 17.8), (0.2, 18.2)]],
    "i": [("dot", 3, 1.6), [(3, 5), (3, 14)]],
    "k": [[(1, 0), (1, 14)], [(5.6, 5), (1.6, 10.2)],
          [(2.8, 8.6), (6, 14)]],
    "h": [[(1, 0), (1, 14)],
          [(1, 9.4), (1.8, 6.2), (3.8, 5.0), (5.4, 6.4), (5.6, 9),
           (5.6, 14)]],
    ".": [("dot", 3, 13.4)],
    " ": [],
}
ADVANCE = 7.4        # grid units per character
SPACE_ADVANCE = 5.2


def draw_text(c, center, s, size, fill):
    """Centered caption text; size is cap-to-baseline height in px."""
    unit = size / 14.0
    width_units = sum(SPACE_ADVANCE if ch == " " else ADVANCE
                      for ch in s) - (ADVANCE - 6.0)
    x = center[0] - width_units * unit / 2.0
    top = center[1] - size / 2.0
    stroke = max(3.0, size * 0.145)
    for ch in s:
        if ch == " ":
            x += SPACE_ADVANCE * unit
            continue
        for glyph_stroke in GLYPHS[ch]:
            if glyph_stroke and glyph_stroke[0] == "dot":
                _, gx, gy = glyph_stroke
                cx, cy = x + gx * unit, top + gy * unit
                r = stroke * 0.62
                c.ellipse([cx - r, cy - r, cx + r, cy + r],
                          fill=fill, outline=None)
            else:
                pts = [(x + gx * unit, top + gy * unit)
                       for gx, gy in glyph_stroke]
                c.line(pts, fill=fill, width=stroke)
        x += ADVANCE * unit


# ------------------------------------------------------------------- scene

def jagged(cx, cy, rx, ry, spikes=11, seed=0):
    pts = []
    for i in range(spikes * 2):
        a = math.pi * i / spikes + seed
        k = 1.0 if i % 2 == 0 else 0.58
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def draw_room(c):
    c.rect([0, 800, W, W], fill=FLOOR)
    for y in (852, 908, 964):
        c.line([(0, y), (W, y)], fill=FLOOR_LINE, width=4)
    c.ellipse([120, 838, 904, 1006], fill=RUG, width=6)
    c.ellipse([185, 862, 839, 982], fill=None, outline=RUG_RING, width=5)
    # picture frame knocked crooked by the explosion, top right
    c.poly([(806, 96), (952, 70), (968, 214), (822, 240)], fill=CREAM)
    c.poly([(826, 114), (934, 94), (946, 196), (838, 218)],
           fill=FRAME_SKY, width=4)
    c.ellipse([862, 118, 902, 158], fill=TAG, width=4)      # little sun
    c.poly([(838, 218), (886, 168), (920, 202), (946, 196), (946, 214)],
           fill=FRAME_HILL, width=4)
    # paw print stamped on the wall, more evidence
    for dx, dy, r in ((0, 0, 17), (-30, -26, 10), (-10, -36, 10),
                      (12, -36, 10), (30, -24, 10)):
        c.ellipse([716 + dx - r, 196 + dy - r, 716 + dx + r, 196 + dy + r],
                  fill=PAW_PRINT, outline=None)


def draw_sofa(c):
    for x in (168, 812):                                    # legs
        c.rrect([x, 862, x + 34, 922], 8, fill=LEG_WOOD)
    c.rrect([105, 338, 920, 726], 64, fill=SOFA_DARK)       # backrest
    c.rrect([140, 372, 488, 668], 48, fill=SOFA)            # back cushions
    c.rrect([512, 372, 885, 668], 48, fill=SOFA)
    for x in (314, 698):                                    # buttons
        c.ellipse([x - 9, 510, x + 9, 528], fill=SOFA_DARK, outline=None)
    c.rrect([140, 690, 885, 884], 36, fill=SOFA_DARK)       # seat base
    c.rrect([196, 652, 452, 772], 34, fill=SOFA_LIGHT)      # intact cushion
    c.line([(222, 686), (426, 686)], fill=SOFA, width=5)
    c.rrect([66, 512, 218, 878], 58, fill=SOFA)             # arms
    c.rrect([806, 512, 958, 878], 58, fill=SOFA)
    c.ellipse([86, 532, 198, 616], fill=SOFA_LIGHT, width=5)
    c.ellipse([826, 532, 938, 616], fill=SOFA_LIGHT, width=5)


def draw_torn_cushion(c):
    # coral cushion propped upright on the right seat, tilted, seam burst
    # wide open toward the viewer so the wreck reads at a glance
    c.poly([(598, 512), (838, 548), (822, 812), (584, 776)], fill=CUSHION)
    c.poly([(598, 512), (838, 548), (834, 586), (596, 552)],
           fill=CUSHION_DARK, width=5)
    # stitching along the top seam, split apart in the middle
    for x in range(616, 688, 26):
        c.line([(x, 538 + (x - 616) // 8), (x + 14, 540 + (x - 616) // 8)],
               fill=CREAM, width=5)
    for x in range(752, 812, 26):
        c.line([(x, 556 + (x - 752) // 8), (x + 14, 558 + (x - 752) // 8)],
               fill=CREAM, width=5)
    # peeled fabric flaps around the hole
    c.poly([(632, 604), (702, 570), (692, 652)], fill=CUSHION_DARK)
    c.poly([(800, 616), (736, 578), (744, 660)], fill=CUSHION_DARK)
    # jagged hole high on the cushion, stuffing bursting above the paw
    c.poly(jagged(716, 650, 102, 78, spikes=10, seed=0.4),
           fill=HOLE, width=5)
    c.cloud(716, 620, 44)
    c.cloud(648, 672, 34)
    c.cloud(784, 668, 36)
    # torn fabric strip hanging off the bottom-left edge
    c.poly([(606, 772), (646, 780), (638, 852), (618, 820), (602, 846)],
           fill=CUSHION_DARK)
    for (x1, y1, x2, y2) in ((596, 484, 574, 454), (716, 500, 716, 464),
                             (842, 512, 864, 484)):        # burst ticks
        c.line([(x1, y1), (x2, y2)], width=7)


def draw_dog(c):
    cx = 470
    c.ellipse([252, 668, 448, 896], fill=GOLD)              # haunches
    c.ellipse([492, 668, 688, 896], fill=GOLD)
    c.ellipse([302, 512, 638, 884], fill=GOLD)              # body
    c.ellipse([386, 556, 554, 836], fill=CREAM, outline=None)  # chest
    for box in ([236, 842, 402, 916], [538, 842, 704, 916]):  # hind paws
        c.ellipse(box, fill=GOLD_LIGHT)
    for x in (292, 338, 594, 640):
        c.line([(x, 862), (x, 896)], width=5)
    # left front leg straight down, chest out, sitting proud
    c.rrect([392, 622, 468, 866], 34, fill=GOLD)
    c.ellipse([378, 838, 482, 902], fill=GOLD_LIGHT)
    for x in (412, 446):
        c.line([(x, 856), (x, 886)], width=5)
    # right front leg bent at the elbow, paw planted on the cushion
    # remnant, half covering the burst seam like hiding evidence
    c.line([(540, 616), (618, 700)], fill=INK, width=80)
    c.line([(618, 700), (700, 742)], fill=INK, width=68)
    c.line([(540, 616), (618, 700)], fill=GOLD, width=64)
    c.line([(618, 700), (700, 742)], fill=GOLD, width=52)
    c.ellipse([652, 706, 764, 786], fill=GOLD_LIGHT)
    for x in (692, 724):
        c.line([(x, 740), (x + 4, 768)], width=5)
    # ears, broad and floppy, retriever length not spaniel length
    c.ellipse([246, 288, 398, 552], fill=GOLD_DARK)
    c.ellipse([542, 288, 694, 552], fill=GOLD_DARK)
    c.arc([280, 336, 378, 522], 90, 260, fill=GOLD_EAR_LINE, width=6)
    c.arc([562, 336, 660, 522], 280, 90, fill=GOLD_EAR_LINE, width=6)
    c.ellipse([298, 208, 642, 548], fill=GOLD)              # head, chin up
    c.arc([372, 238, 520, 340], 190, 320, fill=GOLD_LIGHT, width=10)
    c.ellipse([386, 392, 554, 536], fill=CREAM)             # muzzle
    c.ellipse([432, 398, 508, 456], fill=INK, outline=None)  # nose
    c.ellipse([448, 406, 478, 424], fill=NOSE_SHINE, outline=None)
    c.line([(470, 454), (470, 486)], width=6)
    # smug asymmetric mouth: one corner curled up, the other flat
    c.arc([398, 452, 478, 522], 15, 105, width=7)
    c.arc([462, 446, 552, 512], 30, 118, width=7)
    # fluff wisp hanging from the mouth corner, unexplained
    c.cloud(552, 500, 26)
    c.line([(540, 516), (528, 548)], fill=FLUFF, width=9)
    # eyes: half-lidded, pupils slid left, away from the evidence
    for ex in (392, 528):
        c.ellipse([ex - 40, 322, ex + 40, 380], fill=WHITE)
        c.ellipse([ex - 30, 330, ex + 2, 372], fill=INK, outline=None)
        c.ellipse([ex - 24, 336, ex - 12, 348], fill=WHITE, outline=None)
        c.line([(ex - 44, 338), (ex + 44, 330)], width=10)  # heavy lid
        c.poly([(ex - 44, 338), (ex + 44, 330), (ex + 40, 318),
                (ex - 40, 326)], fill=GOLD, outline=None)
    # brows: left one raised in innocence, right one flat
    c.line([(350, 268), (394, 254), (440, 262)], width=9)
    c.line([(492, 292), (574, 286)], width=9)
    for (x, y) in ((420, 472), (444, 482), (496, 482), (518, 470)):
        c.ellipse([x - 4, y - 4, x + 4, y + 4], fill=GOLD_DARK,
                  outline=None)                             # whisker dots
    c.arc([352, 452, 588, 612], 25, 155, fill=COLLAR, width=26)
    c.ellipse([446, 560, 494, 608], fill=TAG)               # collar tag
    c.ellipse([462, 576, 478, 592], fill=TAG_DARK, outline=None)
    # fluff tuft on top of the head, worn like a wig he chose himself
    c.cloud(cx - 6, 198, 52)
    c.cloud(cx + 66, 224, 34)


def draw_fluff(c):
    # mound he sits on, spilling over the seat front to the floor
    for (x, y, r) in ((300, 806, 70), (420, 842, 82), (548, 836, 76),
                      (656, 812, 60), (364, 762, 58), (586, 758, 54),
                      (472, 786, 66)):
        c.cloud(x, y, r)
    for (x, y, r) in ((128, 946, 52), (886, 952, 56), (768, 902, 40),
                      (196, 892, 38)):                      # floor drifts
        c.cloud(x, y, r)
    # puffs still hanging in the air, kept off the sofa upholstery
    for (x, y, r) in ((176, 404, 30), (866, 404, 32), (262, 282, 22),
                      (706, 322, 24), (640, 206, 20), (118, 640, 24),
                      (912, 648, 22)):
        c.cloud(x, y, r)
    for pts in ([(238, 512), (268, 540)], [(820, 330), (848, 362)],
                [(168, 806), (198, 830)]):                  # loose strands
        c.line(pts, fill=FLUFF, width=8)


def draw_bubble(c):
    c.poly([(316, 140), (386, 206), (244, 156)], fill=FLUFF)  # tail
    c.rrect([40, 34, 444, 176], 42, fill=FLUFF)
    c.text((242, 80), "It was already", 46)
    c.text((242, 136), "like this.", 46)


def render(caption=True):
    c = Canvas(WALL)
    draw_room(c)
    draw_sofa(c)
    draw_torn_cushion(c)
    draw_fluff(c)          # mound behind the dog's paws line
    c.oy = -55             # lift the dog onto the sofa seat
    draw_dog(c)
    c.oy = 0
    # a few puffs in front of the paws so he sits IN the fluff
    for (x, y, r) in ((352, 858, 44), (596, 862, 46), (472, 884, 40)):
        c.cloud(x, y, r)
    if caption:
        draw_bubble(c)
    return downscale(c.px)


# ------------------------------------------------------------ PNG encoding

def downscale(px):
    """2x2 box filter: supersampled RGB bytearray -> 1024x1024 rows."""
    rows = []
    stride = SS * 3
    for y in range(W):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(W * 3)
        for x in range(W):
            i = top + x * 6
            j = bot + x * 6
            o = x * 3
            row[o] = (px[i] + px[i + 3] + px[j] + px[j + 3] + 2) >> 2
            row[o + 1] = (px[i + 1] + px[i + 4] + px[j + 1]
                          + px[j + 4] + 2) >> 2
            row[o + 2] = (px[i + 2] + px[i + 5] + px[j + 2]
                          + px[j + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(rows):
    """8-bit RGB PNG. Sub filter on every row: flat cartoon areas
    collapse to zero runs, which zlib crushes well."""
    raw = bytearray()
    for row in rows:
        raw.append(1)  # filter type: Sub
        filt = bytearray(len(row))
        for i, b in enumerate(row):
            left = row[i - 3] if i >= 3 else 0
            filt[i] = (b - left) & 0xFF
        raw += filt
    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def main(argv):
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR")
               or (argv[1] if len(argv) > 1 and not argv[1].startswith("--")
                   else "/output"))
    caption = "--no-caption" not in argv
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(render(caption=caption))
    assert len(png) <= 1_048_576, len(png)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s %dx%d %d bytes" % (path, W, W, len(png)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
