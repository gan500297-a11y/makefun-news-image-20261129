#!/usr/bin/env python3
"""Draw the 29 November 2026 world-news poster and write it as a PNG.

Pure Python standard library only: no Pillow, no font files, no network,
no reading anything from disk. The poster is painted on an RGB canvas with
a small built-in 5x7 pixel font, then encoded to PNG by hand with zlib and
struct. The output is deterministic: two runs produce byte-identical files.

Run it like the grader does:  python3 -P -s main.py
It writes to $ENTRY_OUTPUT, or /output/entry.png when that is unset.
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

WHITE = (255, 255, 255)
INK = (24, 24, 28)
NAVY = (14, 44, 96)
RED = (178, 34, 34)
BLUE = (24, 82, 164)
GREEN = (28, 118, 70)
PSOE_RED = (198, 44, 44)
PANEL = (242, 244, 247)
RULE = (180, 186, 196)
GRAY = (96, 102, 112)

# ---------------------------------------------------------------------------
# Pixel font. Every glyph is 5 columns wide and 7 rows tall, stored as seven
# 5-bit rows (leftmost column is the high bit). A fixed-width font keeps
# measuring trivial: one character is always six scaled units wide.
# ---------------------------------------------------------------------------

FONT = {
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01111, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b01111),
    "D": (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01111, 0b10000, 0b10000, 0b10111, 0b10001, 0b10001, 0b01110),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b11111),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b11001, 0b10101, 0b10011, 0b10011, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00010, 0b00100, 0b01000, 0b11111),
    "3": (0b11110, 0b00001, 0b00001, 0b00110, 0b00001, 0b00001, 0b11110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b01110, 0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b00100, 0b00100, 0b00100),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00001, 0b01110),
}

# Lowercase letters and the punctuation the poster uses. Lowercase glyphs
# sit on a five-row body with room for descenders on the last two rows.
FONT.update({
    "a": (0b00000, 0b00000, 0b01110, 0b00001, 0b01111, 0b10001, 0b01111),
    "b": (0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b11110),
    "c": (0b00000, 0b00000, 0b01110, 0b10000, 0b10000, 0b10000, 0b01110),
    "d": (0b00001, 0b00001, 0b01111, 0b10001, 0b10001, 0b10001, 0b01111),
    "e": (0b00000, 0b00000, 0b01100, 0b10010, 0b11110, 0b10000, 0b01110),
    "f": (0b00110, 0b01001, 0b01000, 0b11110, 0b01000, 0b01000, 0b01000),
    "g": (0b00000, 0b01111, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110),
    "h": (0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001),
    "i": (0b00100, 0b00000, 0b01100, 0b00100, 0b00100, 0b00100, 0b01110),
    "j": (0b00010, 0b00000, 0b00110, 0b00010, 0b00010, 0b00010, 0b01100),
    "k": (0b10000, 0b10000, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010),
    "l": (0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "m": (0b00000, 0b00000, 0b11010, 0b10101, 0b10101, 0b10101, 0b10101),
    "n": (0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001),
    "o": (0b00000, 0b00000, 0b01110, 0b10001, 0b10001, 0b10001, 0b01110),
    "p": (0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b11110, 0b10000),
    "q": (0b00000, 0b00000, 0b01111, 0b10001, 0b10001, 0b01111, 0b00001),
    "r": (0b00000, 0b00000, 0b10110, 0b11001, 0b10000, 0b10000, 0b10000),
    "s": (0b00000, 0b00000, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110),
    "t": (0b01000, 0b01000, 0b11110, 0b01000, 0b01000, 0b01000, 0b00110),
    "u": (0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b10011, 0b01101),
    "v": (0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "w": (0b00000, 0b00000, 0b10001, 0b10101, 0b10101, 0b10101, 0b01010),
    "x": (0b00000, 0b00000, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001),
    "y": (0b00000, 0b10001, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110),
    "z": (0b00000, 0b00000, 0b11111, 0b00010, 0b00100, 0b01000, 0b11111),
    "á": (0b00100, 0b00010, 0b01110, 0b00001, 0b01111, 0b10001, 0b01111),
    " ": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100),
    ",": (0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100, 0b00100),
    ":": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00000),
    ";": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00100),
    "'": (0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000),
    '"': (0b01010, 0b01010, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    "(": (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ")": (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    "%": (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    "+": (0b00000, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0b00000),
    "/": (0b00001, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b10000),
    "-": (0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000),
    "—": (0b00000, 0b00000, 0b11111, 0b11111, 0b00000, 0b00000, 0b00000),
    "·": (0b00000, 0b00000, 0b01100, 0b01100, 0b00000, 0b00000, 0b00000),
    "!": (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    "?": (0b01110, 0b10001, 0b00001, 0b00010, 0b00100, 0b00000, 0b00100),
})

GLYPH_W = 5
GLYPH_H = 7
ADVANCE = GLYPH_W + 1  # one scaled unit of space between glyphs


# ---------------------------------------------------------------------------
# Canvas: a flat RGB bytearray, W * H * 3 bytes, row-major, no alpha.
# ---------------------------------------------------------------------------

def new_canvas():
    return bytearray(b"\xff" * (W * H * 3))


def put(buf, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def fill_rect(buf, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        buf[i:i + len(row)] = row


def hline(buf, x0, x1, y, color):
    if x1 < x0:
        x0, x1 = x1, x0
    fill_rect(buf, x0, y, x1 - x0 + 1, 1, color)


def vline(buf, x, y0, y1, color):
    if y1 < y0:
        y0, y1 = y1, y0
    fill_rect(buf, x, y0, 1, y1 - y0 + 1, color)


def circle_outline(buf, cx, cy, r, color):
    # Midpoint circle: plot eight symmetric points per step.
    x = 0
    y = r
    d = 1 - r
    while x <= y:
        for px, py in (
            (cx + x, cy + y), (cx - x, cy + y),
            (cx + x, cy - y), (cx - x, cy - y),
            (cx + y, cy + x), (cx - y, cy + x),
            (cx + y, cy - x), (cx - y, cy - x),
        ):
            put(buf, px, py, color)
        x += 1
        if d < 0:
            d += 2 * x + 1
        else:
            y -= 1
            d += 2 * (x - y) + 1


def filled_circle(buf, cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        hline(buf, cx - dx, cx + dx, cy + dy, color)


def ellipse_outline(buf, cx, cy, rx, ry, color):
    for deg in range(360):
        t = math.radians(deg)
        put(buf, cx + int(rx * math.cos(t)), cy + int(ry * math.sin(t)), color)


def draw_globe(buf, cx, cy, r):
    """A navy disc with white meridians and parallels, like a globe."""
    filled_circle(buf, cx, cy, r, NAVY)
    circle_outline(buf, cx, cy, r - 2, WHITE)
    for rx in (r // 3, (2 * r) // 3):
        ellipse_outline(buf, cx, cy, rx, r - 2, WHITE)
    for dy in (-r // 2, 0, r // 2):
        dx = int(math.sqrt((r - 2) * (r - 2) - dy * dy))
        hline(buf, cx - dx, cx + dx, cy + dy, WHITE)
    vline(buf, cx, cy - r + 2, cy + r - 2, WHITE)


# ---------------------------------------------------------------------------
# Text. scale is the pixel size of one font cell: a glyph is 5*scale wide
# and 7*scale tall, and one character advances 6*scale.
# ---------------------------------------------------------------------------

def text_width(text, scale):
    return len(text) * ADVANCE * scale


def draw_text(buf, x, y, text, scale, color, bold=False):
    cx = x
    for ch in text:
        rows = FONT.get(ch)
        if rows:
            for r, bits in enumerate(rows):
                for c in range(GLYPH_W):
                    if (bits >> (GLYPH_W - 1 - c)) & 1:
                        fill_rect(buf, cx + c * scale, y + r * scale,
                                  scale, scale, color)
                        if bold:
                            fill_rect(buf, cx + c * scale + 1, y + r * scale,
                                      scale, scale, color)
        cx += ADVANCE * scale
    return cx - x


def draw_text_centered(buf, cx, y, text, scale, color, bold=False):
    draw_text(buf, cx - text_width(text, scale) // 2, y, text, scale,
              color, bold)


def wrap_lines(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    max_chars = max(1, max_width // (ADVANCE * scale))
    lines = []
    for paragraph in text.split("\n"):
        current = ""
        for word in paragraph.split(" "):
            if not current:
                current = word
            elif len(current) + 1 + len(word) <= max_chars:
                current += " " + word
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


# ---------------------------------------------------------------------------
# Poster layout. Newspaper hierarchy, top to bottom:
# masthead + globe, date line, lead story with seat boxes, 2x2 story grid,
# navy ALSO band, sources footer. All facts come from the verified NEWS.md
# notes: final Spain count PP 132 / Vox 52 / PSOE 116, right bloc 184 seats
# against a 176-seat majority; 1,246 drones; at least 10 killed; 60m+ lives.
# ---------------------------------------------------------------------------

MARGIN = 36
RIGHT = W - MARGIN


def build_poster():
    buf = new_canvas()

    # Masthead: globe emblem on the left, title and date line beside it.
    draw_globe(buf, 92, 92, 46)
    draw_text(buf, 158, 66, "THE WORLD IN ONE IMAGE", 6, NAVY, bold=True)
    draw_text(buf, 158, 128, "SUNDAY 29 NOVEMBER 2026", 3, INK)
    tag = "5 STORIES · ONE DAY"
    draw_text(buf, RIGHT - text_width(tag, 3), 128, tag, 3, INK)
    fill_rect(buf, MARGIN, 156, RIGHT - MARGIN, 4, NAVY)

    # Lead story: Spain. Kicker, headline, subhead, two lines of body.
    draw_text(buf, MARGIN, 176, "LEAD STORY", 2, RED, bold=True)
    draw_text(buf, MARGIN, 200, "SPAIN — RIGHT WINS", 5, NAVY, bold=True)
    draw_text(buf, MARGIN, 246, "Sánchez concedes after 8 years", 3, INK)
    lead_body = (
        "The People's Party wins 132 seats and Vox takes 52, while the "
        "Socialists fall to 116. The right bloc holds 184 seats, clearing "
        "the 176 needed for a majority."
    )
    y = 282
    for line in wrap_lines(lead_body, 2, RIGHT - MARGIN):
        draw_text(buf, MARGIN, y, line, 2, INK)
        y += 17

    # Seat boxes: party label on top, seat count large underneath.
    box_y = 332
    box_h = 96
    box_w = 304
    gap = 20
    seats = (
        ("PP", "132", BLUE),
        ("VOX", "52", GREEN),
        ("PSOE", "116", PSOE_RED),
    )
    for i, (label, number, color) in enumerate(seats):
        x = MARGIN + i * (box_w + gap)
        fill_rect(buf, x, box_y, box_w, box_h, color)
        draw_text_centered(buf, x + box_w // 2, box_y + 12, label, 4,
                           WHITE, bold=True)
        draw_text_centered(buf, x + box_w // 2, box_y + 46, number, 6,
                           WHITE, bold=True)
    draw_text_centered(
        buf, W // 2, 444,
        "Right bloc: 184 seats — clears the 176-seat majority", 2, NAVY)

    fill_rect(buf, MARGIN, 478, RIGHT - MARGIN, 3, RULE)

    # 2x2 grid of the other four stories.
    cards = (
        ("SAUDI ARABIA", BLUE,
         "Pakistan sends troops in the first deployment under the August "
         "defence pact, after Houthi strikes on Jeddah port and Saudi gas "
         "sites."),
        ("HORMUZ", RED,
         "Iran's navy says two tankers struck mines in the Strait of "
         "Hormuz as a US blockade of Iranian ports continues."),
        ("UKRAINE", NAVY,
         "Russia says it shot down 1,246 Ukrainian drones overnight; "
         "strikes across Ukraine kill at least 10 people."),
        ("HEALTH", GREEN,
         "Measles deaths fall to a historic low, WHO says; vaccines have "
         "saved 60m+ lives since 2000, but gaps remain."),
    )
    card_w = 464
    card_h = 148
    for i, (head, color, body) in enumerate(cards):
        x = MARGIN + (i % 2) * (card_w + 24)
        cy = 498 + (i // 2) * (card_h + 20)
        fill_rect(buf, x, cy, card_w, card_h, PANEL)
        fill_rect(buf, x, cy, card_w, 6, color)
        draw_text(buf, x + 18, cy + 18, head, 3, NAVY, bold=True)
        ty = cy + 48
        for line in wrap_lines(body, 2, card_w - 36):
            draw_text(buf, x + 18, ty, line, 2, INK)
            ty += 17

    # Navy ALSO band with the three smaller items.
    band_y = 834
    fill_rect(buf, MARGIN, band_y, RIGHT - MARGIN, 84, NAVY)
    draw_text_centered(buf, W // 2, band_y + 12, "ALSO", 3, WHITE, bold=True)
    draw_text_centered(
        buf, W // 2, band_y + 44,
        "Israel rotation deal collapses · Taiwan DPP gains · Gaza force "
        "approved", 2, WHITE)

    # Footer: where the news was verified.
    draw_text_centered(
        buf, W // 2, 936,
        "Sources: Al Jazeera, CNN, The Statesman, One Turn, NDTV, "
        "Anadolu, WHO", 2, GRAY)
    draw_text_centered(
        buf, W // 2, 958,
        "All stories verified against reporting dated 29 November 2026.",
        2, GRAY)

    return buf


# ---------------------------------------------------------------------------
# PNG encoder. Truecolor, 8 bit, no interlace, filter 0 on every scanline.
# Only fixed bytes go in: no timestamps anywhere, so the output is fully
# deterministic for a given canvas.
# ---------------------------------------------------------------------------

def _png_chunk(kind, data):
    body = kind + data
    return (struct.pack(">I", len(data)) + body
            + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))


def encode_png(buf, w, h):
    raw = bytearray()
    stride = w * 3
    for yy in range(h):
        raw.append(0)
        raw += buf[yy * stride:(yy + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR", ihdr)
            + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _png_chunk(b"IEND", b""))


def main():
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    data = encode_png(build_poster(), W, H)
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as handle:
        handle.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
