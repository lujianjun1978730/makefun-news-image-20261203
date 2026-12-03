#!/usr/bin/env python3
"""make.fun bounty: "Sum up 3 December's world news in one image" — v3.

v3 change: copy the STRUCTURE of the top-3 entries (verified 21:51,
https://make.fun/bounty/news-image-20261203), not their text or images:
a dense newspaper-style infographic with 32 dated stories across
12 regions, 14 drawn scenes, a day timeline, an "Also on Thu 3 Dec"
list, a "Not 3 December" clarification, and a bottom numeric bar.

Top-3 structure reference:
- #1 @ikancesi 99.063%: 31 dated stories, 12 regions, 13 drawn scenes,
  day timeline, "Also on Thu 3 Dec" supplements, "Not 3 December" note.
- #2 @qpmboly 99.062%: 32 stories, 12 regions.
- #3 @uzumaki-ujang 99.034%: "14 DRAWN • 18 MORE • 12 REGIONS /
  SOURCES ON EVERY STORY • TIMES UTC", bottom numeric bar.

All 32 stories below were verified against news sources on 3 Dec 2026
(see README.md for the full list with sources). Nothing is invented:
stories that could not be verified (Europa Clipper, Hasina's return,
India parliament vote, Spotify Wrapped) were dropped.

- No network access at runtime; no external images or fonts fetched.
  Fonts are loaded from the local system (DejaVu Sans), with fallbacks.
- Deterministic: fixed text, fixed layout, no randomness, no timestamps
  in the image. Running the script twice produces byte-identical output.
- Output: output/entry.png (next to this file), and /output/entry.png
  when that directory exists (the bounty runtime layout).

Python 3.13 compatible; uses only the standard library and Pillow.
Tested locally with Python 3.12.3 / Pillow 10.2.0.
"""

import hashlib
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MX = 24  # outer margin

# --- Colours -------------------------------------------------------------
PAPER = (247, 243, 234)
INK = (18, 38, 63)
NAVY = (16, 32, 56)
GOLD = (232, 179, 75)
SUBHEAD = (198, 210, 226)
CARD = (255, 255, 255)
CARD_BORDER = (214, 206, 188)
BODY = (51, 57, 63)
MUTED = (108, 114, 120)
RED = (179, 64, 42)
BLUE = (31, 92, 139)
GREEN = (30, 122, 76)
ORANGE = (196, 110, 30)
PURPLE = (96, 74, 138)
TEAL = (18, 122, 118)

# --- The 32 stories ------------------------------------------------------
# Main 14 (drawn scenes). Regions: Middle East, Ukraine, Russia,
# Western Europe, East Asia, South Asia, Africa, North America,
# South America, Caribbean, Oceania, Global.
MAIN = [
    {"num": "01", "region": "MIDDLE EAST", "accent": RED,
     "headline": "Tanker explodes on a sea mine leaving the Strait of Hormuz",
     "body": "Left covertly, under U.S. air cover. — Reuters",
     "chip": "STRAIT OF HORMUZ", "ill": "tanker"},
    {"num": "02", "region": "UKRAINE", "accent": BLUE,
     "headline": "Kyiv mall hit in morning drone strike; four killed",
     "body": "Obolon mall roof hit; 29 hurt. — BBC",
     "chip": "4 KILLED IN KYIV", "ill": "city"},
    {"num": "03", "region": "GLOBAL", "accent": GREEN,
     "headline": "World passes 2\u00b0C of warming — years ahead of forecasts",
     "body": "November +2.05\u00b0C — warmest ever. — Copernicus",
     "chip": "+2.05\u00b0C \u2022 A FIRST", "ill": "earth"},
    {"num": "04", "region": "MIDDLE EAST", "accent": RED,
     "headline": "Winter storm floods 20,000 tents in Gaza",
     "body": "Sewage spreads; meningitis feared. — Al Jazeera",
     "chip": "20,000+ TENTS", "ill": "tents"},
    {"num": "05", "region": "SOUTH ASIA", "accent": ORANGE,
     "headline": "Nepal declares 3,915 missing flood victims dead",
     "body": "Aug glacial flood toll now 5,366. — AFP",
     "chip": "5,366 DEAD", "ill": "flood"},
    {"num": "06", "region": "EAST ASIA", "accent": PURPLE,
     "headline": "Kim Jong Un heads home after Xi summit",
     "body": "First NK state visit to China in 44 yrs. — Yonhap",
     "chip": "BEIJING \u2022 44 YRS", "ill": "train"},
    {"num": "07", "region": "EAST ASIA", "accent": PURPLE,
     "headline": "Ex-first lady Kim Keon Hee's 5-year term final",
     "body": "Court upholds term; total now 9 years. — Yonhap",
     "chip": "5 YRS \u2022 9 TOTAL", "ill": "gavel"},
    {"num": "08", "region": "MIDDLE EAST", "accent": RED,
     "headline": "Houthi missile debris hits Riyadh tower; 4 hurt",
     "body": "Coalition says it shot it down. — Reuters",
     "chip": "RIYADH \u2022 4 HURT", "ill": "tower"},
    {"num": "09", "region": "AFRICA", "accent": TEAL,
     "headline": "Migrant boat capsizes off Mauritania; 224 feared dead",
     "body": "395 aboard, 171 survived; toll disputed. — BBC",
     "chip": "224 FEARED DEAD", "ill": "boat"},
    {"num": "10", "region": "OCEANIA", "accent": TEAL,
     "headline": "M5.3 quake shakes Queensland coast",
     "body": "Mackay, 12:21pm; no tsunami threat. — ABC",
     "chip": "M5.3 \u2022 MACKAY", "ill": "quake"},
    {"num": "11", "region": "GLOBAL", "accent": GREEN,
     "headline": "El Ni\u00f1o now the strongest since the 1950s",
     "body": "WMO: set to peak in Dec\u2013Jan, run into 2027. — BBC",
     "chip": "STRONGEST ON RECORD", "ill": "elnino"},
    {"num": "12", "region": "NORTH AMERICA", "accent": NAVY,
     "headline": "Senate passes Epstein Files Transparency Act II",
     "body": "Unanimous; now to the President. (Dec 2) — NPR",
     "chip": "TO TRUMP'S DESK", "ill": "capitol"},
    {"num": "13", "region": "NORTH AMERICA", "accent": NAVY,
     "headline": "Nvidia's Huang faces Senate over chips to China",
     "body": "Public hearing; lawyer contradicted him. — AP",
     "chip": "SENATE HEARING", "ill": "chip"},
    {"num": "14", "region": "AFRICA", "accent": TEAL,
     "headline": "UN: famine \u2018flashing red\u2019 across the Horn",
     "body": "19m face hunger in Sudan; $2.8bn short. — AP",
     "chip": "19M AT RISK", "ill": "bowl"},
]

# The remaining 18, as one-line items.
ALSO = [
    ("Russia hits two cargo ships off Odesa", "Reuters"),
    ("Zelenskyy pleads for air defences", "Reuters"),
    ("Ukraine drones hit Russia; Moscow says 918 downed", "CNA"),
    ("Denmark, France sign nuclear deterrence pact", "Reuters"),
    ("Nobel Peace Prize chief Frydnes removed", "BBC"),
    ("Germany plans \u20ac6.7bn space package", "NDR / SZ"),
    ("39 Ukrainian drones enter Estonia airspace", "Reuters"),
    ("Eisenkot coalition back on track in Israel", "Reuters"),
    ("Trump: Syria eligible for U.S. military aid", "The Hill"),
    ("U.S. cuts off Pakistani bank's UAE branches", "Reuters"),
    ("Nvidia chips trained Iranian satellite AI", "CNBC"),
    ("South Korea marks 2 years since martial law", "Arirang"),
    ("Paraguay ex-first lady charged in bank collapse", "Reuters"),
    ("El Salvador mass trial of 564 gang suspects", "BBC"),
    ("Haiti police retake gang-held Maranatha", "BBC"),
    ("Venezuela interim chief offers protest pardons", "Al Jazeera"),
    ("PNG rejects Bougainville independence", "Qatar Tribune"),
    ("Cape Town police find 112 bodies in fraud probe", "Qatar Tribune"),
]

REGIONS = [
    ("MIDDLE EAST", 7), ("UKRAINE", 3), ("RUSSIA", 1),
    ("WESTERN EUROPE", 4), ("EAST ASIA", 3), ("SOUTH ASIA", 1),
    ("AFRICA", 3), ("NORTH AMERICA", 2), ("SOUTH AMERICA", 2),
    ("CARIBBEAN", 2), ("OCEANIA", 2), ("GLOBAL", 2),
]

TIMELINE = [
    ("01:15 UTC", "SEOUL — Kim Keon Hee term final"),
    ("02:21 UTC", "MACKAY — M5.3 quake"),
    ("MORNING", "KYIV — Mall hit in strike"),
    ("15:00 UTC", "WASHINGTON — Huang hearing"),
    ("DEC 3", "LONDON — Brent $95.53"),
]

NUMBERS = [
    ("33", "KILLED IN UKRAINE, PAST 24H"),
    ("+2.05\u00b0C", "NOVEMBER, FIRST ABOVE 2\u00b0C"),
    ("5,366", "NEPAL FLOOD DEAD"),
    ("20,000+", "GAZA TENTS FLOODED"),
    ("224", "FEARED DEAD, MAURITANIA"),
    ("$95.53", "BRENT CRUDE"),
]


def load_font(bold: bool, size: int):
    """Load a local system font; fall back to Pillow's default font."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def wrap(draw, text, font, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_chip(draw, x, y, text, font, fill):
    """Draw a filled rounded chip with centred text; returns its width."""
    pad_x, pad_y = 10, 5
    w = int(draw.textlength(text, font=font)) + 2 * pad_x
    h = font.size + 2 * pad_y
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=(255, 255, 255))
    return w


def burst_points(cx, cy, r_outer, r_inner, spikes):
    """Deterministic star-burst polygon points (alternating radii)."""
    pts = []
    for i in range(spikes * 2):
        r = r_outer if i % 2 == 0 else r_inner
        a = math.pi * i / spikes - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# --- Illustrations -------------------------------------------------------
# Each scene is drawn once at 320x180, then resized (LANCZOS) to fit.
ILL_W, ILL_H = 320, 180


def ill_tanker():
    img = Image.new("RGB", (ILL_W, ILL_H), (247, 203, 144))
    d = ImageDraw.Draw(img)
    d.ellipse([272, 14, 312, 54], fill=(255, 236, 170))
    for cx, cy, w in [(30, 26, 66), (140, 16, 54), (196, 40, 46)]:
        d.ellipse([cx, cy, cx + w, cy + 16], fill=(255, 238, 205))
    d.rectangle([0, 104, ILL_W, ILL_H], fill=(23, 84, 107))
    d.rectangle([0, 104, ILL_W, 110], fill=(42, 120, 145))
    for x0 in range(-20, ILL_W, 52):
        d.arc([x0, 138, x0 + 52, 162], start=200, end=340, fill=(255, 255, 255), width=3)
        d.arc([x0 + 26, 160, x0 + 78, 180], start=200, end=340, fill=(190, 224, 235), width=3)
    d.polygon([(24, 106), (236, 106), (222, 142), (38, 142)], fill=(31, 41, 55))
    d.polygon([(34, 132), (226, 132), (222, 142), (38, 142)], fill=(179, 64, 42))
    d.rectangle([52, 82, 88, 106], fill=(201, 84, 52))
    d.rectangle([92, 88, 128, 106], fill=(52, 128, 178))
    d.rectangle([132, 82, 168, 106], fill=(232, 179, 75))
    d.rectangle([172, 88, 200, 106], fill=(90, 160, 110))
    d.rectangle([208, 74, 234, 106], fill=(245, 244, 238))
    d.rectangle([214, 82, 228, 90], fill=(31, 92, 139))
    d.rectangle([214, 94, 228, 102], fill=(31, 92, 139))
    mx, my = 276, 128
    for a_deg in range(0, 360, 30):
        a = math.radians(a_deg)
        d.line([mx + 10 * math.cos(a), my + 10 * math.sin(a),
                mx + 19 * math.cos(a), my + 19 * math.sin(a)],
               fill=(20, 20, 24), width=3)
    d.ellipse([mx - 11, my - 11, mx + 11, my + 11], fill=(20, 20, 24))
    ex, ey = 262, 84
    d.polygon(burst_points(ex, ey, 52, 28, 9), fill=(245, 158, 31))
    d.polygon(burst_points(ex, ey, 36, 20, 9), fill=(232, 84, 32))
    d.polygon(burst_points(ex, ey, 21, 12, 8), fill=(255, 224, 120))
    for cx, cy, r in [(224, 60, 12), (288, 50, 14), (300, 74, 10)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(90, 88, 86))
    return img


def ill_city():
    img = Image.new("RGB", (ILL_W, ILL_H), (72, 58, 96))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, ILL_W, 66], fill=(72, 58, 96))
    d.rectangle([0, 66, ILL_W, 104], fill=(214, 116, 74))
    d.rectangle([0, 104, ILL_W, ILL_H], fill=(240, 180, 110))
    d.ellipse([272, 12, 302, 42], fill=(250, 240, 210))
    for x, y in [(28, 16), (64, 32), (110, 12), (158, 28), (204, 14), (236, 36), (88, 46), (140, 48)]:
        d.ellipse([x, y, x + 3, y + 3], fill=(255, 255, 255))
    back = [(0, 104, 42, 180), (48, 88, 84, 180), (88, 112, 118, 180),
            (124, 96, 160, 180), (164, 80, 202, 180), (206, 104, 238, 180),
            (242, 90, 278, 180), (282, 108, 320, 180)]
    for x0, y0, x1, y1 in back:
        d.rectangle([x0, y0, x1, y1], fill=(52, 44, 74))
    front = [(8, 122, 56, 180), (62, 108, 106, 180), (112, 130, 150, 180),
             (156, 114, 200, 180), (206, 100, 252, 180), (258, 124, 312, 180)]
    for x0, y0, x1, y1 in front:
        d.rectangle([x0, y0, x1, y1], fill=(28, 28, 44))
        for wy in range(y0 + 10, 176, 18):
            for wx in range(x0 + 7, x1 - 9, 14):
                if (wx + wy) % 3 == 0:
                    d.rectangle([wx, wy, wx + 6, wy + 8], fill=(255, 205, 110))
    bx0, bx1 = 112, 150
    d.polygon([(bx0, 180), (bx0, 138), (bx0 + 9, 128), (bx0 + 18, 136),
               (bx0 + 27, 126), (bx1, 138), (bx1, 180)], fill=(28, 28, 44))
    d.polygon([(bx0 + 7, 138), (bx0 + 14, 114), (bx0 + 21, 132), (bx0 + 28, 112),
               (bx0 + 35, 134)], fill=(245, 158, 31))
    d.polygon([(bx0 + 12, 138), (bx0 + 18, 122), (bx0 + 24, 134)], fill=(255, 224, 120))
    for cx, cy, r in [(132, 102, 10), (126, 82, 13), (140, 64, 15), (128, 42, 17), (144, 26, 12)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(96, 92, 96))
    d.rectangle([0, 170, ILL_W, ILL_H], fill=(20, 20, 32))
    return img


def ill_earth():
    img = Image.new("RGB", (ILL_W, ILL_H), (16, 42, 78))
    d = ImageDraw.Draw(img)
    for x, y in [(22, 22), (54, 52), (286, 18), (300, 58), (24, 110), (296, 118),
                 (82, 14), (224, 148), (16, 154), (272, 162)]:
        d.ellipse([x, y, x + 3, y + 3], fill=(255, 255, 255))
    d.ellipse([252, 16, 296, 60], fill=(255, 205, 80))
    for a_deg in range(0, 360, 30):
        a = math.radians(a_deg)
        d.line([274 + 27 * math.cos(a), 38 + 27 * math.sin(a),
                274 + 37 * math.cos(a), 38 + 37 * math.sin(a)],
               fill=(255, 205, 80), width=4)
    d.arc([52, 14, 212, 174], start=200, end=60, fill=(245, 120, 40), width=7)
    d.arc([52, 14, 212, 174], start=300, end=20, fill=(232, 64, 32), width=7)
    d.ellipse([66, 28, 198, 160], fill=(52, 128, 200))
    d.ellipse([86, 50, 122, 76], fill=(66, 168, 96))
    d.ellipse([116, 64, 152, 88], fill=(66, 168, 96))
    d.polygon([(138, 100), (168, 92), (180, 112), (160, 130), (136, 122)], fill=(66, 168, 96))
    d.ellipse([90, 104, 118, 126], fill=(86, 186, 110))
    d.ellipse([152, 44, 178, 62], fill=(86, 186, 110))
    for cx, cy, w in [(92, 88, 44), (138, 138, 50), (162, 72, 36)]:
        d.ellipse([cx, cy, cx + w, cy + 9], fill=(255, 255, 255))
    tx = 238
    d.rounded_rectangle([tx, 66, tx + 28, 148], radius=14, fill=(255, 255, 255))
    d.rounded_rectangle([tx + 6, 76, tx + 22, 136], radius=9, fill=(232, 232, 232))
    d.rounded_rectangle([tx + 6, 76, tx + 22, 104], radius=9, fill=(232, 64, 32))
    d.ellipse([tx - 3, 134, tx + 31, 168], fill=(232, 64, 32))
    d.ellipse([tx + 4, 141, tx + 24, 161], fill=(200, 40, 24))
    return img


def ill_tents():
    """Gaza: rows of tents in rain, puddles, grey storm sky."""
    img = Image.new("RGB", (ILL_W, ILL_H), (120, 128, 138))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, ILL_W, 84], fill=(96, 104, 116))
    for cx, cy, w in [(40, 22, 70), (180, 14, 60), (260, 34, 56)]:
        d.ellipse([cx, cy, cx + w, cy + 16], fill=(140, 148, 158))
    d.rectangle([0, 84, ILL_W, 118], fill=(168, 150, 120))
    d.rectangle([0, 118, ILL_W, ILL_H], fill=(96, 88, 74))
    # tents: triangles in a row
    for x0, col in [(16, (226, 214, 180)), (92, (200, 180, 140)),
                    (168, (226, 214, 180)), (244, (200, 180, 140))]:
        d.polygon([(x0, 118), (x0 + 32, 74), (x0 + 64, 118)], fill=col)
        d.polygon([(x0 + 26, 118), (x0 + 32, 100), (x0 + 38, 118)], fill=(60, 52, 44))
    # second row, smaller, behind
    for x0, col in [(54, (190, 168, 128)), (130, (210, 196, 162)),
                    (206, (190, 168, 128)), (282, (210, 196, 162))]:
        d.polygon([(x0, 92), (x0 + 22, 62), (x0 + 44, 92)], fill=col)
    # rain streaks
    for x, y in [(30, 10), (70, 40), (120, 6), (160, 44), (210, 12), (250, 38), (300, 8), (100, 60), (190, 66)]:
        d.line([x, y, x - 6, y + 16], fill=(220, 228, 235), width=2)
    # puddles
    for cx, cy, w in [(60, 150, 70), (190, 158, 84), (280, 146, 56)]:
        d.ellipse([cx, cy, cx + w, cy + 12], fill=(150, 170, 190))
    return img


def ill_flood():
    """Nepal: Himalayan peaks, a wall of flood water, houses."""
    img = Image.new("RGB", (ILL_W, ILL_H), (168, 204, 228))
    d = ImageDraw.Draw(img)
    d.ellipse([268, 14, 306, 52], fill=(255, 240, 190))
    # mountains
    d.polygon([(0, 120), (70, 30), (140, 120)], fill=(96, 116, 140))
    d.polygon([(52, 54), (70, 30), (88, 54)], fill=(255, 255, 255))
    d.polygon([(100, 120), (190, 10), (280, 120)], fill=(70, 92, 120))
    d.polygon([(168, 40), (190, 10), (212, 40)], fill=(255, 255, 255))
    d.polygon([(230, 120), (290, 50), (340, 120)], fill=(96, 116, 140))
    # flood wave wall
    d.polygon([(0, 180), (0, 118), (60, 100), (120, 122), (180, 102),
               (240, 124), (320, 104), (320, 180)], fill=(38, 110, 150))
    d.polygon([(0, 180), (0, 140), (80, 126), (160, 146), (240, 130), (320, 148), (320, 180)],
              fill=(22, 88, 128))
    for x0 in range(-10, ILL_W, 44):
        d.arc([x0, 150, x0 + 44, 172], start=200, end=340, fill=(255, 255, 255), width=3)
    # houses caught in the water
    for x0, y0 in [(40, 132), (140, 140), (240, 136)]:
        d.rectangle([x0, y0, x0 + 30, y0 + 22], fill=(201, 84, 52))
        d.polygon([(x0 - 4, y0), (x0 + 15, y0 - 12), (x0 + 34, y0)], fill=(120, 60, 40))
    # debris
    for x, y in [(90, 158), (200, 166), (280, 156)]:
        d.rectangle([x, y, x + 14, y + 4], fill=(120, 90, 60))
    return img


def ill_train():
    """Kim's train: red special train crossing mountains, two flags."""
    img = Image.new("RGB", (ILL_W, ILL_H), (214, 232, 240))
    d = ImageDraw.Draw(img)
    d.ellipse([272, 16, 306, 50], fill=(255, 220, 120))
    d.polygon([(0, 130), (90, 60), (180, 130)], fill=(140, 160, 150))
    d.polygon([(140, 130), (230, 46), (320, 130)], fill=(120, 142, 132))
    d.rectangle([0, 130, ILL_W, ILL_H], fill=(96, 116, 96))
    # tracks
    d.polygon([(0, 150), (320, 150), (320, 158), (0, 158)], fill=(70, 70, 78))
    for x in range(0, ILL_W, 26):
        d.line([x, 158, x + 8, 172], fill=(70, 70, 78), width=3)
    # train body
    d.rounded_rectangle([30, 96, 290, 150], radius=10, fill=(178, 34, 34))
    d.rectangle([30, 96, 290, 108], fill=(120, 20, 20))
    for x0 in range(44, 280, 34):
        d.rectangle([x0, 114, x0 + 22, 134], fill=(255, 244, 200))
    # wheels
    for cx in [70, 120, 170, 220, 262]:
        d.ellipse([cx - 9, 146, cx + 9, 164], fill=(30, 30, 34))
    # two flags on the engine
    d.line([46, 96, 46, 62], fill=(60, 60, 60), width=3)
    d.polygon([(46, 62), (70, 68), (46, 76)], fill=(205, 32, 32))
    d.line([286, 96, 286, 62], fill=(60, 60, 60), width=3)
    d.polygon([(286, 62), (262, 68), (286, 76)], fill=(222, 0, 0))
    # stars on flags
    d.ellipse([52, 66, 56, 70], fill=(255, 220, 0))
    d.ellipse([272, 66, 276, 70], fill=(255, 220, 0))
    return img


def ill_gavel():
    """Court: columns, gavel and scales of justice."""
    img = Image.new("RGB", (ILL_W, ILL_H), (232, 226, 212))
    d = ImageDraw.Draw(img)
    # courthouse pediment
    d.polygon([(20, 62), (160, 14), (300, 62)], fill=(120, 110, 96))
    d.ellipse([150, 30, 170, 50], fill=(232, 226, 212))
    # columns
    for x0 in [44, 104, 164, 224, 284]:
        d.rectangle([x0, 62, x0 + 16, 150], fill=(245, 242, 232))
        d.rectangle([x0 - 4, 56, x0 + 20, 64], fill=(220, 214, 198))
        d.rectangle([x0 - 4, 150, x0 + 20, 158], fill=(220, 214, 198))
    d.rectangle([20, 158, 300, 180], fill=(96, 88, 76))
    # gavel, diagonal, centre-left
    d.line([96, 96, 150, 62], fill=(120, 72, 32), width=8)
    d.rectangle([132, 52, 168, 74], fill=(146, 92, 40))
    d.ellipse([128, 48, 172, 78], fill=(120, 72, 32))
    # scales, right
    d.line([240, 84, 240, 132], fill=(90, 80, 66), width=4)
    d.line([212, 88, 268, 88], fill=(90, 80, 66), width=4)
    d.line([212, 88, 200, 118], fill=(90, 80, 66), width=3)
    d.line([212, 88, 224, 118], fill=(90, 80, 66), width=3)
    d.polygon([(194, 118), (230, 118), (212, 132)], fill=(232, 179, 75))
    d.line([268, 88, 256, 118], fill=(90, 80, 66), width=3)
    d.line([268, 88, 280, 118], fill=(90, 80, 66), width=3)
    d.polygon([(250, 118), (286, 118), (268, 132)], fill=(232, 179, 75))
    return img


def ill_tower():
    """Riyadh: night skyline, a tall tower, missile debris burst."""
    img = Image.new("RGB", (ILL_W, ILL_H), (24, 30, 54))
    d = ImageDraw.Draw(img)
    for x, y in [(24, 20), (70, 44), (130, 16), (190, 36), (240, 18), (300, 50), (110, 60)]:
        d.ellipse([x, y, x + 3, y + 3], fill=(255, 255, 255))
    d.ellipse([282, 16, 306, 40], fill=(240, 236, 210))
    # back buildings
    for x0, y0, x1 in [(0, 120, 52), (58, 96, 104), (110, 128, 150),
                       (200, 108, 244), (250, 124, 288), (292, 104, 320)]:
        d.rectangle([x0, y0, x1, 180], fill=(44, 52, 78))
        for wy in range(y0 + 10, 176, 16):
            for wx in range(x0 + 6, x1 - 8, 12):
                if (wx + wy) % 4 == 0:
                    d.rectangle([wx, wy, wx + 5, wy + 7], fill=(255, 205, 110))
    # the tower: tapered, lit, antenna
    d.polygon([(158, 180), (164, 44), (176, 44), (182, 180)], fill=(70, 96, 140))
    d.line([170, 44, 170, 18], fill=(200, 200, 200), width=3)
    d.ellipse([166, 12, 174, 20], fill=(255, 80, 60))
    for yy in range(60, 176, 18):
        d.rectangle([164, yy, 176, yy + 8], fill=(255, 220, 130))
    # debris burst beside the tower
    ex, ey = 216, 66
    d.polygon(burst_points(ex, ey, 34, 18, 8), fill=(245, 158, 31))
    d.polygon(burst_points(ex, ey, 20, 11, 8), fill=(255, 224, 120))
    for cx, cy, r in [(236, 48, 8), (196, 44, 7), (228, 86, 6)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(120, 118, 116))
    # falling debris dots
    for x, y in [(206, 100), (226, 116), (196, 128), (240, 132)]:
        d.ellipse([x, y, x + 5, y + 5], fill=(245, 158, 31))
    return img


def ill_boat():
    """Mauritania: capsized boat in heavy Atlantic waves, life ring."""
    img = Image.new("RGB", (ILL_W, ILL_H), (52, 96, 128))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, ILL_W, 66], fill=(168, 196, 214))
    d.ellipse([262, 12, 300, 50], fill=(255, 238, 180))
    for cx, cy, w in [(30, 20, 60), (150, 12, 52), (210, 34, 48)]:
        d.ellipse([cx, cy, cx + w, cy + 13], fill=(240, 246, 250))
    d.rectangle([0, 66, ILL_W, ILL_H], fill=(30, 76, 110))
    for x0 in range(-16, ILL_W, 48):
        d.arc([x0, 96, x0 + 48, 122], start=200, end=340, fill=(255, 255, 255), width=4)
        d.arc([x0 + 24, 132, x0 + 72, 156], start=200, end=340, fill=(170, 205, 225), width=4)
        d.arc([x0, 158, x0 + 48, 178], start=200, end=340, fill=(140, 185, 210), width=3)
    # capsized hull, upside down, bow up
    d.polygon([(90, 96), (230, 96), (206, 128), (112, 128)], fill=(120, 52, 36))
    d.polygon([(90, 96), (230, 96), (222, 106), (100, 106)], fill=(60, 30, 22))
    d.rectangle([150, 78, 170, 96], fill=(90, 40, 28))
    # life ring floating
    d.ellipse([52, 128, 96, 172], fill=(255, 255, 255))
    d.ellipse([64, 140, 84, 160], fill=(30, 76, 110))
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        d.line([74 + 16 * math.cos(r), 150 + 16 * math.sin(r),
                74 + 22 * math.cos(r), 150 + 22 * math.sin(r)],
               fill=(232, 64, 32), width=7)
    # small figures / debris
    for x, y in [(250, 120), (272, 140), (238, 156)]:
        d.ellipse([x, y, x + 8, y + 8], fill=(255, 205, 110))
    return img


def ill_quake():
    """Mackay: shaking buildings, cracked ground, seismograph line."""
    img = Image.new("RGB", (ILL_W, ILL_H), (214, 226, 232))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, ILL_W, 96], fill=(168, 196, 216))
    d.ellipse([268, 14, 304, 50], fill=(255, 236, 170))
    for cx, cy, w in [(36, 24, 64), (160, 16, 56), (220, 38, 50)]:
        d.ellipse([cx, cy, cx + w, cy + 14], fill=(255, 255, 255))
    # tilted buildings
    d.polygon([(20, 180), (24, 96), (66, 92), (70, 180)], fill=(90, 104, 124))
    d.polygon([(84, 180), (88, 70), (134, 76), (138, 180)], fill=(70, 84, 104))
    d.polygon([(150, 180), (154, 104), (196, 100), (200, 180)], fill=(110, 122, 140))
    d.polygon([(214, 180), (218, 84), (262, 88), (266, 180)], fill=(80, 94, 114))
    d.polygon([(278, 180), (282, 110), (316, 106), (320, 180)], fill=(96, 110, 130))
    for x0, y0, x1 in [(24, 96, 66), (88, 70, 134), (154, 104, 196), (218, 84, 262), (282, 110, 316)]:
        for wy in range(y0 + 12, 176, 18):
            for wx in range(x0 + 8, x1 - 8, 14):
                if (wx * 7 + wy) % 5 == 0:
                    d.rectangle([wx, wy, wx + 6, wy + 8], fill=(255, 220, 130))
    # cracked ground
    d.rectangle([0, 148, ILL_W, ILL_H], fill=(120, 108, 92))
    d.line([(0, 162), (60, 152), (110, 166), (170, 154), (230, 168), (290, 156), (320, 164)],
           fill=(60, 52, 44), width=4)
    # seismograph strip
    d.rectangle([0, 96, ILL_W, 118], fill=(255, 255, 255))
    pts = []
    for i, x in enumerate(range(0, ILL_W + 1, 8)):
        y = 107 + (14 if i % 4 == 1 else -12 if i % 4 == 3 else 2)
        pts.append((x, y))
    d.line(pts, fill=(200, 40, 40), width=3)
    return img


def ill_elnino():
    """El Niño: warm Pacific, sun, rising thermometer, arrows."""
    img = Image.new("RGB", (ILL_W, ILL_H), (24, 64, 110))
    d = ImageDraw.Draw(img)
    d.ellipse([24, 16, 66, 58], fill=(255, 205, 80))
    for a_deg in range(0, 360, 30):
        a = math.radians(a_deg)
        d.line([45 + 26 * math.cos(a), 37 + 26 * math.sin(a),
                45 + 36 * math.cos(a), 37 + 36 * math.sin(a)],
               fill=(255, 205, 80), width=4)
    # warm current band across the ocean
    d.ellipse([40, 84, 280, 158], fill=(245, 120, 40))
    d.ellipse([60, 96, 260, 146], fill=(232, 84, 32))
    d.ellipse([80, 106, 240, 136], fill=(245, 158, 31))
    # waves
    for x0 in range(-12, ILL_W, 46):
        d.arc([x0, 146, x0 + 46, 168], start=200, end=340, fill=(255, 255, 255), width=3)
    # thermometer, right
    tx = 276
    d.rounded_rectangle([tx, 70, tx + 28, 152], radius=14, fill=(255, 255, 255))
    d.rounded_rectangle([tx + 6, 80, tx + 22, 140], radius=9, fill=(232, 232, 232))
    d.rounded_rectangle([tx + 6, 80, tx + 22, 108], radius=9, fill=(232, 64, 32))
    d.ellipse([tx - 3, 138, tx + 31, 172], fill=(232, 64, 32))
    # rising arrows
    for x0 in [110, 160, 210]:
        d.line([(x0, 78), (x0, 52)], fill=(255, 255, 255), width=4)
        d.polygon([(x0 - 7, 58), (x0 + 7, 58), (x0, 46)], fill=(255, 255, 255))
    return img


def ill_capitol():
    """U.S. Capitol: dome, columns, flag."""
    img = Image.new("RGB", (ILL_W, ILL_H), (168, 196, 220))
    d = ImageDraw.Draw(img)
    d.ellipse([272, 14, 304, 46], fill=(255, 238, 180))
    for cx, cy, w in [(30, 22, 62), (150, 14, 54), (210, 36, 48)]:
        d.ellipse([cx, cy, cx + w, cy + 14], fill=(255, 255, 255))
    # dome
    d.pieslice([120, 26, 200, 110], start=180, end=360, fill=(245, 244, 238))
    d.rectangle([116, 96, 204, 108], fill=(232, 228, 216))
    d.line([160, 26, 160, 12], fill=(120, 110, 96), width=4)
    d.ellipse([156, 8, 164, 16], fill=(120, 110, 96))
    # columns row
    for x0 in [36, 76, 116, 156, 196, 236, 276]:
        d.rectangle([x0, 108, x0 + 14, 158], fill=(245, 244, 238))
        d.rectangle([x0 - 3, 102, x0 + 17, 110], fill=(232, 228, 216))
    d.rectangle([20, 158, 300, 180], fill=(120, 110, 96))
    d.rectangle([20, 158, 300, 166], fill=(140, 130, 114))
    # flag
    d.line([296, 60, 296, 20], fill=(60, 60, 60), width=3)
    d.polygon([(296, 20), (272, 26), (296, 34)], fill=(178, 34, 34))
    for yy in (24, 29):
        d.rectangle([276, yy, 292, yy + 2], fill=(255, 255, 255))
    # stars on dome base
    for x in (130, 150, 170, 190):
        d.ellipse([x, 112, x + 4, 116], fill=(31, 92, 139))
    return img


def ill_chip():
    """AI chip: square die, pins, circuit traces, magnifier."""
    img = Image.new("RGB", (ILL_W, ILL_H), (28, 34, 48))
    d = ImageDraw.Draw(img)
    # circuit traces
    for x0, y0, x1, y1 in [(20, 30, 90, 30), (20, 30, 20, 90), (300, 40, 240, 40),
                           (300, 150, 240, 150), (40, 160, 40, 120), (280, 20, 280, 60),
                           (20, 90, 60, 90), (300, 100, 270, 100)]:
        d.line([(x0, y0), (x1, y1)], fill=(60, 120, 160), width=3)
    for x, y in [(90, 30), (20, 90), (240, 40), (240, 150), (40, 120), (280, 60), (60, 90), (270, 100)]:
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(60, 120, 160))
    # chip body
    d.rounded_rectangle([110, 46, 230, 166], radius=10, fill=(52, 92, 140))
    d.rounded_rectangle([126, 62, 214, 150], radius=6, fill=(31, 64, 104))
    # pins
    for i in range(6):
        d.rectangle([110 + i * 20, 36, 118 + i * 20, 46], fill=(200, 200, 200))
        d.rectangle([110 + i * 20, 166, 118 + i * 20, 176], fill=(200, 200, 200))
        d.rectangle([100, 56 + i * 18, 110, 64 + i * 18], fill=(200, 200, 200))
        d.rectangle([230, 56 + i * 18, 240, 64 + i * 18], fill=(200, 200, 200))
    # die text
    d.text((142, 92), "AI", font=load_font(True, 34), fill=(255, 255, 255))
    # magnifier over the chip
    d.ellipse([216, 96, 272, 152], outline=(255, 205, 80), width=6)
    d.line([(258, 138), (282, 162)], fill=(255, 205, 80), width=8)
    return img


def ill_bowl():
    """Famine: empty bowl, crossed wheat, cracked earth, harsh sun."""
    img = Image.new("RGB", (ILL_W, ILL_H), (232, 196, 130))
    d = ImageDraw.Draw(img)
    d.ellipse([262, 12, 300, 50], fill=(255, 160, 60))
    for a_deg in range(0, 360, 30):
        a = math.radians(a_deg)
        d.line([281 + 24 * math.cos(a), 31 + 24 * math.sin(a),
                281 + 33 * math.cos(a), 31 + 33 * math.sin(a)],
               fill=(255, 160, 60), width=4)
    # cracked earth
    d.rectangle([0, 110, ILL_W, ILL_H], fill=(190, 150, 96))
    d.line([(0, 132), (70, 122), (130, 138), (200, 124), (260, 140), (320, 128)],
           fill=(140, 100, 60), width=4)
    d.line([(90, 138), (110, 158), (140, 150)], fill=(140, 100, 60), width=3)
    d.line([(220, 140), (240, 160), (270, 152)], fill=(140, 100, 60), width=3)
    # empty bowl
    d.pieslice([90, 96, 230, 168], start=0, end=180, fill=(120, 84, 60))
    d.ellipse([90, 96, 230, 132], fill=(160, 116, 80))
    d.ellipse([104, 102, 216, 126], fill=(90, 60, 42))
    # crossed wheat stalks, dry
    d.line([(150, 60), (120, 108)], fill=(200, 160, 60), width=4)
    d.line([(170, 60), (200, 108)], fill=(200, 160, 60), width=4)
    for x, y in [(136, 78), (146, 66), (128, 92), (184, 78), (174, 66), (192, 92)]:
        d.ellipse([x - 5, y - 3, x + 5, y + 3], fill=(220, 180, 80))
    return img


ILLUSTRATIONS = {
    "tanker": ill_tanker, "city": ill_city, "earth": ill_earth,
    "tents": ill_tents, "flood": ill_flood, "train": ill_train,
    "gavel": ill_gavel, "tower": ill_tower, "boat": ill_boat,
    "quake": ill_quake, "elnino": ill_elnino, "capitol": ill_capitol,
    "chip": ill_chip, "bowl": ill_bowl,
}


def ill_at(name, w, h):
    """Render a scene at 320x180 and resize deterministically."""
    base = ILLUSTRATIONS[name]()
    return base.resize((w, h), Image.LANCZOS)


# --- Render ----------------------------------------------------------------
def render() -> Image.Image:
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    f_title = load_font(True, 40)
    f_counts = load_font(True, 14)
    f_time = load_font(True, 10)
    f_tl = load_font(False, 10)
    f_num = load_font(True, 15)
    f_region = load_font(True, 9)
    f_head_f = load_font(True, 16)
    f_body_f = load_font(False, 11)
    f_chip = load_font(True, 10)
    f_head_g = load_font(True, 12)
    f_body_g = load_font(False, 9)
    f_chip_g = load_font(True, 8)
    f_sec = load_font(True, 13)
    f_also = load_font(False, 10)
    f_src = load_font(False, 9)
    f_big = load_font(True, 20)
    f_lab = load_font(True, 8)
    f_foot = load_font(False, 10)

    # --- Masthead --------------------------------------------------------
    draw.rectangle([0, 0, W, 78], fill=NAVY)
    draw.rectangle([0, 78, W, 82], fill=GOLD)
    draw.text((MX, 8), "THE WORLD IN ONE DAY", font=f_title, fill=(255, 255, 255))
    draw.text((MX, 54),
              "THURSDAY, DECEMBER 3, 2026  •  32 STORIES \u2022 12 REGIONS \u2022 "
              "14 DRAWN SCENES \u2022 SOURCES ON EVERY STORY \u2022 TIMES UTC",
              font=f_counts, fill=GOLD)

    # --- Day timeline ----------------------------------------------------
    ty = 90
    draw.text((MX, ty), "THE DAY", font=f_time, fill=RED)
    x = MX + 62
    seg = (W - MX - x) // len(TIMELINE)
    for i, (when, what) in enumerate(TIMELINE):
        cx = x + i * seg
        draw.text((cx, ty), when, font=f_time, fill=INK)
        draw.text((cx, ty + 14), what, font=f_tl, fill=BODY)
    draw.line([(MX, 116), (W - MX, 116)], fill=CARD_BORDER, width=1)

    # --- Feature row: stories 1-3 ---------------------------------------
    feat_w = (W - 2 * MX - 2 * 10) // 3
    feat_h, fy = 196, 124
    for i, s in enumerate(MAIN[:3]):
        x0 = MX + i * (feat_w + 10)
        draw.rounded_rectangle([x0, fy, x0 + feat_w, fy + feat_h], radius=8,
                               fill=CARD, outline=CARD_BORDER, width=1)
        ill = ill_at(s["ill"], feat_w - 2, 96)
        mask = Image.new("L", (feat_w - 2, 96), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, feat_w - 3, 95], radius=8, fill=255)
        img.paste(ill, (x0 + 1, fy + 1), mask)
        tx, tw = x0 + 10, feat_w - 20
        ty2 = fy + 102
        draw.text((tx, ty2), s["num"], font=f_num, fill=s["accent"])
        nw = draw.textlength(s["num"], font=f_num)
        draw.text((tx + nw + 8, ty2 + 3), s["region"], font=f_region, fill=MUTED)
        hl = wrap(draw, s["headline"], f_head_f, tw)[:2]
        hy = ty2 + 20
        for line in hl:
            draw.text((tx, hy), line, font=f_head_f, fill=INK)
            hy += 19
        bl = wrap(draw, s["body"], f_body_f, tw)[:1]
        for line in bl:
            draw.text((tx, hy + 2), line, font=f_body_f, fill=BODY)
        draw_chip(draw, tx, fy + feat_h - 20, s["chip"], f_chip, s["accent"])

    # --- Scene grid rows: stories 4-14 + regions panel ------------------
    grid_w = (W - 2 * MX - 3 * 8) // 4
    grid_h, gy = 148, 328
    cells = [(s, False) for s in MAIN[3:]] + [(None, True)]  # 11 + regions = 12
    for idx, (s, is_regions) in enumerate(cells):
        row, col = divmod(idx, 4)
        x0 = MX + col * (grid_w + 8)
        y0 = gy + row * (grid_h + 8)
        draw.rounded_rectangle([x0, y0, x0 + grid_w, y0 + grid_h], radius=8,
                               fill=CARD, outline=CARD_BORDER, width=1)
        if is_regions:
            draw.text((x0 + 10, y0 + 8), "12 REGIONS", font=f_sec, fill=INK)
            draw.line([(x0 + 10, y0 + 28), (x0 + grid_w - 10, y0 + 28)],
                      fill=CARD_BORDER, width=1)
            ry = y0 + 34
            for j, (name, n) in enumerate(REGIONS):
                col2 = j % 2
                row2 = j // 2
                rx = x0 + 10 + col2 * (grid_w // 2)
                draw.text((rx, ry + row2 * 16), f"{name} {n}", font=f_src, fill=BODY)
            continue
        ill = ill_at(s["ill"], grid_w - 2, 64)
        mask = Image.new("L", (grid_w - 2, 64), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, grid_w - 3, 63], radius=8, fill=255)
        img.paste(ill, (x0 + 1, y0 + 1), mask)
        tx, tw = x0 + 8, grid_w - 16
        ty2 = y0 + 70
        draw.text((tx, ty2), s["num"], font=f_num, fill=s["accent"])
        nw = draw.textlength(s["num"], font=f_num)
        draw.text((tx + nw + 6, ty2 + 3), s["region"], font=f_region, fill=MUTED)
        hl = wrap(draw, s["headline"], f_head_g, tw)[:2]
        hy = ty2 + 19
        for line in hl:
            draw.text((tx, hy), line, font=f_head_g, fill=INK)
            hy += 14
        bl = wrap(draw, s["body"], f_body_g, tw)[:1]
        for line in bl:
            draw.text((tx, hy + 1), line, font=f_body_g, fill=BODY)
        draw_chip(draw, tx, y0 + grid_h - 18, s["chip"], f_chip_g, s["accent"])

    # --- "Also on Thu 3 Dec" ---------------------------------------------
    ay = gy + 3 * (grid_h + 8) + 2
    draw.text((MX, ay), "ALSO ON THU 3 DEC", font=f_sec, fill=INK)
    draw.line([(MX, ay + 18), (W - MX, ay + 18)], fill=CARD_BORDER, width=1)
    col_w = (W - 2 * MX - 2 * 16) // 3
    for i, (head, src) in enumerate(ALSO):
        col, row = divmod(i, 6)
        x0 = MX + col * (col_w + 16)
        y0 = ay + 24 + row * 19
        draw.text((x0, y0), "\u2022", font=f_also, fill=RED)
        line = f"{head} — {src}"
        draw.text((x0 + 10, y0), line, font=f_also, fill=BODY)

    # --- Numeric bar ------------------------------------------------------
    ny = ay + 24 + 6 * 19 + 8
    bar_w = (W - 2 * MX - 5 * 6) // 6
    for i, (num, lab) in enumerate(NUMBERS):
        x0 = MX + i * (bar_w + 6)
        draw.rounded_rectangle([x0, ny, x0 + bar_w, ny + 44], radius=6, fill=NAVY)
        draw.text((x0 + 8, ny + 5), num, font=f_big, fill=GOLD)
        lab_lines = wrap(draw, lab, f_lab, bar_w - 16)
        ly = ny + 27
        for line in lab_lines[:1]:
            draw.text((x0 + 8, ly), line, font=f_lab, fill=(255, 255, 255))

    # --- Footer ------------------------------------------------------------
    fy2 = ny + 50
    draw.text((MX, fy2),
              "Sources: Reuters \u2022 BBC \u2022 AP \u2022 AFP \u2022 CNA \u2022 CNBC \u2022 "
              "Copernicus \u2022 WMO \u2022 Yonhap \u2022 Al Jazeera \u2022 The Hill \u2022 "
              "Arirang \u2022 Qatar Tribune \u2022 Just Security",
              font=f_foot, fill=MUTED)
    draw.text((MX, fy2 + 14),
              "NOT 3 DECEMBER: Nepal's flood was 26 Aug — the Dec 3 news is the death-toll "
              "declaration. The Epstein bill passed the Senate on Dec 2.",
              font=f_foot, fill=MUTED)
    return img


def main() -> None:
    img = render()
    here = Path(__file__).resolve().parent
    targets = [here / "output" / "entry.png"]
    if Path("/output").is_dir():
        targets.append(Path("/output/entry.png"))
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        img.save(target, format="PNG")
        data = target.read_bytes()
        print(f"{target}: {len(data)} bytes, sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
