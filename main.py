#!/usr/bin/env python3
"""Deny Everything: golden retriever in exploded sofa cushion fluff.

One editorial cartoon drawn with PIL shapes only. A golden retriever sits
upright on a mound of white cushion fluff spilling off a teal sofa, right
paw planted on the torn coral cushion remnant, half-lidded side-eye slid
away from the evidence, fluff on his head and at his mouth corner, saying
"It was already like this."

Writes entry.png (1024x1024) into the output directory given as argv[1],
default /output. Rendered at 2x and downscaled for anti-aliasing.
Deterministic: every position is fixed in the source.
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

S = 2  # supersampling factor; all coordinates below are in 1024 space
W = 1024

INK = (51, 36, 26)          # warm near-black outline
WALL = (246, 231, 200)      # cream wall
FLOOR = (201, 139, 90)      # wood floor
FLOOR_LINE = (176, 116, 72)
RUG = (168, 64, 56)         # deep red rug
SOFA = (31, 111, 107)       # teal sofa
SOFA_LIGHT = (46, 140, 134)
SOFA_DARK = (22, 82, 79)
CUSHION = (232, 98, 62)     # coral torn cushion
CUSHION_DARK = (196, 72, 44)
GOLD = (232, 163, 61)       # retriever coat
GOLD_DARK = (199, 124, 40)  # ears, shading
GOLD_LIGHT = (246, 196, 110)
CREAM = (252, 240, 214)     # muzzle, chest
FLUFF = (255, 253, 248)
FLUFF_SHADE = (214, 226, 232)
COLLAR = (168, 44, 44)
TAG = (244, 197, 66)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, W * S), WALL)
        self.d = ImageDraw.Draw(self.img)
        self.ox = 0
        self.oy = 0

    def sc(self, box):
        x0, y0, x1, y1 = box
        return [(x0 + self.ox) * S, (y0 + self.oy) * S,
                (x1 + self.ox) * S, (y1 + self.oy) * S]

    def ellipse(self, box, fill, outline=INK, width=6):
        self.d.ellipse(self.sc(box), fill=fill,
                       outline=outline, width=width * S if outline else 1)

    def rrect(self, box, radius, fill, outline=INK, width=6):
        self.d.rounded_rectangle(self.sc(box), radius=radius * S, fill=fill,
                                 outline=outline,
                                 width=width * S if outline else 1)

    def poly(self, pts, fill, outline=INK, width=6):
        p = [((x + self.ox) * S, (y + self.oy) * S) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline and width:
            self.d.line(p + [p[0]], fill=outline, width=width * S,
                        joint="curve")

    def line(self, pts, fill=INK, width=6):
        p = [((x + self.ox) * S, (y + self.oy) * S) for x, y in pts]
        self.d.line(p, fill=fill, width=width * S, joint="curve")
        for x, y in (p[0], p[-1]):  # round caps
            r = width * S / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def arc(self, box, start, end, fill=INK, width=6):
        self.d.arc(self.sc(box), start, end, fill=fill, width=width * S)

    def cloud(self, cx, cy, r, shade=True):
        """A puff of cushion fluff: ink silhouette pass, then white fill."""
        bumps = [(0, 0, 1.0), (-0.75, 0.18, 0.68), (0.75, 0.15, 0.72),
                 (-0.38, -0.42, 0.62), (0.42, -0.4, 0.66), (0, 0.38, 0.7)]
        for color, grow in ((INK, 5), (FLUFF, 0)):
            for dx, dy, k in bumps:
                rr = r * k + grow
                self.d.ellipse(self.sc([cx + dx * r - rr, cy + dy * r - rr,
                                   cx + dx * r + rr, cy + dy * r + rr]),
                               fill=color)
        if shade:
            self.arc([cx - r * 0.55, cy - r * 0.1, cx + r * 0.15,
                      cy + r * 0.75], 20, 150, fill=FLUFF_SHADE, width=5)
            self.arc([cx + r * 0.05, cy - r * 0.55, cx + r * 0.75,
                      cy + r * 0.25], 300, 80, fill=FLUFF_SHADE, width=5)

    def text(self, xy, s, size, fill=INK, anchor="mm"):
        font = None
        for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
            if os.path.exists(path):
                font = ImageFont.truetype(path, size * S)
                break
        if font is None:
            font = ImageFont.load_default(size=size * S)
        self.d.text((xy[0] * S, xy[1] * S), s, font=font, fill=fill,
                    anchor=anchor)


def jagged(cx, cy, rx, ry, spikes=11, seed=0):
    pts = []
    for i in range(spikes * 2):
        a = math.pi * i / spikes + seed
        k = 1.0 if i % 2 == 0 else 0.58
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def draw_room(c):
    c.d.rectangle(c.sc([0, 800, W, W]), fill=FLOOR)
    for y in (852, 908, 964):
        c.line([(0, y), (W, y)], fill=FLOOR_LINE, width=4)
    c.ellipse([120, 838, 904, 1006], fill=RUG, width=6)
    c.ellipse([185, 862, 839, 982], fill=None, outline=(196, 96, 84),
              width=5)
    # picture frame knocked crooked by the explosion, top right
    c.poly([(806, 96), (952, 70), (968, 214), (822, 240)], fill=CREAM)
    c.poly([(826, 114), (934, 94), (946, 196), (838, 218)],
           fill=(150, 196, 205), width=4)
    c.ellipse([862, 118, 902, 158], fill=TAG, width=4)      # little sun
    c.poly([(838, 218), (886, 168), (920, 202), (946, 196), (946, 214)],
           fill=(96, 150, 96), width=4)
    # paw print stamped on the wall, more evidence
    for dx, dy, r in ((0, 0, 17), (-30, -26, 10), (-10, -36, 10),
                      (12, -36, 10), (30, -24, 10)):
        c.ellipse([716 + dx - r, 196 + dy - r, 716 + dx + r, 196 + dy + r],
                  fill=(214, 190, 150), outline=None)


def draw_sofa(c):
    # legs
    for x in (168, 812):
        c.rrect([x, 862, x + 34, 922], 8, fill=(90, 58, 36))
    # backrest and back cushions
    c.rrect([105, 338, 920, 726], 64, fill=SOFA_DARK)
    c.rrect([140, 372, 488, 668], 48, fill=SOFA)
    c.rrect([512, 372, 885, 668], 48, fill=SOFA)
    for x in (314, 698):  # cushion buttons
        c.ellipse([x - 9, 510, x + 9, 528], fill=SOFA_DARK, outline=None)
    # seat base
    c.rrect([140, 690, 885, 884], 36, fill=SOFA_DARK)
    # intact left seat cushion
    c.rrect([196, 652, 452, 772], 34, fill=SOFA_LIGHT)
    c.line([(222, 686), (426, 686)], fill=SOFA, width=5)
    # arms
    c.rrect([66, 512, 218, 878], 58, fill=SOFA)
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
           fill=(74, 34, 24), width=5)
    c.cloud(716, 620, 44)
    c.cloud(648, 672, 34)
    c.cloud(784, 668, 36)
    # torn fabric strip hanging off the bottom-left edge
    c.poly([(606, 772), (646, 780), (638, 852), (618, 820), (602, 846)],
           fill=CUSHION_DARK)
    # burst ticks
    for (x1, y1, x2, y2) in ((596, 484, 574, 454), (716, 500, 716, 464),
                             (842, 512, 864, 484)):
        c.line([(x1, y1), (x2, y2)], width=7)


def draw_dog(c):
    cx = 470
    # tail buried in the fluff mound; haunches and body
    c.ellipse([252, 668, 448, 896], fill=GOLD)
    c.ellipse([492, 668, 688, 896], fill=GOLD)
    c.ellipse([302, 512, 638, 884], fill=GOLD)
    c.ellipse([386, 556, 554, 836], fill=CREAM, outline=None)
    # hind paws splayed in the fluff
    for box in ([236, 842, 402, 916], [538, 842, 704, 916]):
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
    c.arc([280, 336, 378, 522], 90, 260, fill=(168, 98, 30), width=6)
    c.arc([562, 336, 660, 522], 280, 90, fill=(168, 98, 30), width=6)
    # head, chin up
    c.ellipse([298, 208, 642, 548], fill=GOLD)
    # forehead shine
    c.arc([372, 238, 520, 340], 190, 320, fill=GOLD_LIGHT, width=10)
    # muzzle
    c.ellipse([386, 392, 554, 536], fill=CREAM)
    c.ellipse([432, 398, 508, 456], fill=INK, outline=None)
    c.ellipse([448, 406, 478, 424], fill=(120, 96, 84), outline=None)
    c.line([(470, 454), (470, 486)], width=6)
    # smug asymmetric mouth: one corner curled up, the other flat
    c.arc([398, 452, 478, 522], 15, 105, width=7)
    c.arc([462, 446, 552, 512], 30, 118, width=7)
    # fluff wisp hanging from the mouth corner, unexplained
    c.cloud(552, 500, 26)
    c.line([(540, 516), (528, 548)], fill=FLUFF, width=9)
    # eyes: half-lidded, pupils slid left, away from the evidence
    for ex in (392, 528):
        c.ellipse([ex - 40, 322, ex + 40, 380], fill=(255, 255, 255))
        c.ellipse([ex - 30, 330, ex + 2, 372], fill=INK, outline=None)
        c.ellipse([ex - 24, 336, ex - 12, 348], fill=(255, 255, 255),
                  outline=None)
        # heavy lid line across the top of the eye
        c.line([(ex - 44, 338), (ex + 44, 330)], width=10)
        c.poly([(ex - 44, 338), (ex + 44, 330), (ex + 40, 318),
                (ex - 40, 326)], fill=GOLD, outline=None)
    # brows: left one raised in innocence, right one flat
    c.line([(350, 268), (394, 254), (440, 262)], width=9)
    c.line([(492, 292), (574, 286)], width=9)
    # whisker dots on the muzzle
    for (x, y) in ((420, 472), (444, 482), (496, 482), (518, 470)):
        c.ellipse([x - 4, y - 4, x + 4, y + 4], fill=GOLD_DARK,
                  outline=None)
    # collar and tag
    c.arc([352, 452, 588, 612], 25, 155, fill=COLLAR, width=26)
    c.ellipse([446, 560, 494, 608], fill=TAG)
    c.ellipse([462, 576, 478, 592], fill=(196, 148, 32), outline=None)
    # fluff tuft on top of the head, worn like a wig he chose himself
    c.cloud(cx - 6, 198, 52)
    c.cloud(cx + 66, 224, 34)


def draw_fluff(c):
    # mound he sits on, spilling over the seat front to the floor
    for (x, y, r) in ((300, 806, 70), (420, 842, 82), (548, 836, 76),
                      (656, 812, 60), (364, 762, 58), (586, 758, 54),
                      (472, 786, 66)):
        c.cloud(x, y, r)
    # drifts on the floor
    for (x, y, r) in ((128, 946, 52), (886, 952, 56), (768, 902, 40),
                      (196, 892, 38)):
        c.cloud(x, y, r)
    # puffs still hanging in the air, kept off the sofa upholstery
    for (x, y, r) in ((176, 404, 30), (866, 404, 32), (262, 282, 22),
                      (706, 322, 24), (640, 206, 20), (118, 640, 24),
                      (912, 648, 22)):
        c.cloud(x, y, r)
    # loose strands
    for pts in ([(238, 512), (268, 540)], [(820, 330), (848, 362)],
                [(168, 806), (198, 830)]):
        c.line(pts, fill=FLUFF, width=8)


def draw_bubble(c):
    c.poly([(316, 140), (386, 206), (244, 156)], fill=FLUFF)
    c.rrect([40, 34, 444, 176], 42, fill=FLUFF)
    c.text((242, 80), "It was already", 46)
    c.text((242, 136), "like this.", 46)


def render(caption=True):
    c = Canvas()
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
    return c.img.resize((W, W), Image.LANCZOS)


def main(argv):
    out_dir = argv[1] if len(argv) > 1 else "/output"
    caption = "--no-caption" not in argv
    os.makedirs(out_dir, exist_ok=True)
    img = render(caption=caption)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, "PNG", optimize=True)
    size = os.path.getsize(path)
    assert img.size == (1024, 1024), img.size
    assert size <= 1_048_576, size
    print(f"wrote {path} {img.size[0]}x{img.size[1]} {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
