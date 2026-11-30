#!/usr/bin/env python3
"""make.fun bounty entry: Sum up 29 November's world news in one image.

Program (harness program/v1): draws the whole 1024x1024 newspaper poster
at runtime with pure Python + Pillow and writes it to /output/entry.png.

    python3 main.py

There is no pre-rendered image in this repository and no embedded image
data anywhere in this file: every rule, letter and number on the poster is
drawn by the code below from the verified story text in STORIES.

Deterministic by design:
  * No network access, no file reads besides the fonts below.
  * No randomness, no timestamps, no environment-dependent behaviour.
  * Fixed layout: every box, line and line-break is computed from the same
    constants and the same font metrics, so two runs produce byte-identical
    PNG output (Pillow writes no time metadata into the PNG).

Fonts: DejaVu Serif (headlines, body) and DejaVu Sans (kickers, labels),
the fonts the entry was built against. If a font file is missing on the
machine that runs this program, the loader falls back through Liberation
and Noto and finally to Pillow's built-in default font, and all wrapping
is measured with whichever font actually loaded, so text still fits.

The five stories and the ALSO line carry exactly the facts verified
against reporting dated 29 November 2026 (full per-story sources in
NEWS.md). Nothing on the poster is a new claim: seat counts are the final
counts (PP 132 / Vox 52 / PSOE 116, right bloc 184 of a 176 majority),
and the 27 November US bank failure is deliberately NOT presented as
29 November news.
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# Canvas and palette
# --------------------------------------------------------------------------

WIDTH, HEIGHT = 1024, 1024

PAPER = (247, 242, 233)      # newsprint off-white
INK = (17, 17, 17)           # near-black
RED = (163, 22, 33)          # kicker / accent red
NAVY = (20, 33, 61)          # ALSO band
GOLD = (232, 164, 65)        # ALSO label on navy
CREAM = (247, 242, 233)      # text on navy
GREY = (96, 90, 78)          # footer grey
BOX_FILL = (255, 255, 255)   # seat-count boxes
HAIRLINE = (178, 170, 153)   # thin divider rules

MARGIN = 64                  # left/right text margin
CONTENT = WIDTH - 2 * MARGIN  # 896 px of text width

OUTPUT = Path(os.environ.get("ENTRY_OUTPUT", "/output/entry.png"))

# --------------------------------------------------------------------------
# Fonts
# --------------------------------------------------------------------------

FONT_DIRS = (
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/truetype/noto",
)


def _load_font(candidates, size):
    """Return the first usable TrueType font from `candidates`.

    Each candidate is tried in every known font directory, then as an
    absolute path, so the program works whether the machine ships DejaVu,
    Liberation or Noto. Falls back to Pillow's built-in font.
    """
    for name in candidates:
        for directory in FONT_DIRS:
            path = os.path.join(directory, name)
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except OSError:
                    continue
        if os.path.exists(name):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size) if size else ImageFont.load_default()


def serif_bold(size):
    return _load_font(
        ("DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf",
         "NotoSerif-Bold.ttf", "NotoSerifBlack.ttf"),
        size,
    )


def serif(size):
    return _load_font(
        ("DejaVuSerif.ttf", "LiberationSerif-Regular.ttf",
         "NotoSerif-Regular.ttf"),
        size,
    )


def sans_bold(size):
    return _load_font(
        ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf",
         "NotoSans-Bold.ttf"),
        size,
    )


def sans(size):
    return _load_font(
        ("DejaVuSans.ttf", "LiberationSans-Regular.ttf",
         "NotoSans-Regular.ttf"),
        size,
    )


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def wrap_text(text, font, max_width):
    """Greedy word wrap; returns a list of lines that fit `max_width`.

    A single word longer than the box is hard-split by characters (never
    happens with the story text here, but keeps the program total).
    """
    lines = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if font.getlength(trial) <= max_width:
            current = trial
            continue
        if current:
            lines.append(current)
        while font.getlength(word) > max_width:
            cut = 1
            while (cut < len(word)
                   and font.getlength(word[:cut + 1]) <= max_width):
                cut += 1
            lines.append(word[:cut])
            word = word[cut:]
        current = word
    if current:
        lines.append(current)
    return lines


def draw_centered(draw, cx, y, text, font, fill):
    """Draw one line centred on `cx`, top edge at `y`."""
    draw.text((cx, y), text, font=font, fill=fill, anchor="ma")


def draw_lines(draw, x, y, lines, font, fill, leading):
    """Draw left-aligned lines starting at (x, y); return bottom y."""
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill, anchor="la")
        y += leading
    return y


def fit_font(loader, text, max_width, start_size, min_size=14):
    """Largest font size (from `start_size` down) that fits `max_width`."""
    size = start_size
    while size > min_size:
        font = loader(size)
        if font.getlength(text) <= max_width:
            return font
        size -= 1
    return loader(min_size)


# --------------------------------------------------------------------------
# The verified stories (facts as checked in NEWS.md — do not change)
# --------------------------------------------------------------------------

TITLE = "THE WORLD IN ONE IMAGE"
DATE_LINE = "SUNDAY 29 NOVEMBER 2026"
SUB_LINE = "5 STORIES · ONE DAY"

LEAD = {
    "kicker": "1 · SPAIN — ELECTION",
    "headline": "Right Wins, Sánchez Concedes",
    "body": (
        "The right wins Spain's election: the PP takes 132 seats, Vox 52 "
        "and the Socialists 116. The right bloc clears the 176-seat "
        "majority. PM Pedro Sánchez concedes after 8 years in office."
    ),
    "seats": (("PP", "132"), ("VOX", "52"), ("PSOE", "116")),
    "caption": "Right bloc: 184 seats — clears the 176-seat majority",
}

GRID = (
    {
        "kicker": "2 · SAUDI ARABIA",
        "headline": "Pakistan Sends Troops",
        "body": (
            "First deployment under the August defence pact, after Houthi "
            "strikes on Jeddah port and Saudi gas sites."
        ),
    },
    {
        "kicker": "3 · STRAIT OF HORMUZ",
        "headline": "Two Tankers Hit Mines",
        "body": (
            "Iran's navy says two tankers struck mines in the Strait as a "
            "US blockade of Iranian ports continues."
        ),
    },
    {
        "kicker": "4 · UKRAINE",
        "headline": "1,246 Drones Downed",
        "body": (
            "Russia says it shot down 1,246 Ukrainian drones overnight; "
            "strikes across Ukraine kill at least 10 people."
        ),
    },
    {
        "kicker": "5 · HEALTH",
        "headline": "Measles Deaths at Record Low",
        "body": (
            "WHO: measles deaths hit a historic low; vaccines have saved "
            "60m+ lives since 2000 — but gaps remain."
        ),
    },
)

ALSO_ITEMS = (
    "Israel rotation deal collapses",
    "Taiwan DPP gains",
    "Gaza force approved",
)

FOOTER = (
    "Sources: Al Jazeera · CNN · BBC · PBS NewsHour · CBS News · "
    "The Guardian · SCMP · WHO · France 24 — 29 November 2026"
)

# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------

def draw_globe(draw, cx, cy, radius):
    """Small programmatic globe emblem: circle, equator, latitudes,
    two meridians. Pure vector drawing, no image data."""
    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        outline=INK, width=2,
    )
    for dy in (-radius // 2, 0, radius // 2):
        half = int((radius * radius - dy * dy) ** 0.5)
        draw.line(
            (cx - half, cy + dy, cx + half, cy + dy), fill=INK, width=1,
        )
    draw.ellipse(
        (cx - radius // 2, cy - radius, cx + radius // 2, cy + radius),
        outline=INK, width=1,
    )
    draw.ellipse(
        (cx - radius, cy - radius // 2, cx + radius, cy + radius // 2),
        outline=INK, width=1,
    )


def draw_diamond(draw, cx, cy, size, fill):
    draw.polygon(
        [(cx, cy - size), (cx + size, cy), (cx, cy + size), (cx - size, cy)],
        fill=fill,
    )


def draw_masthead(draw):
    """Globe emblem, title, date line, 5-stories line, double rule."""
    y = 42
    draw_globe(draw, WIDTH // 2, y + 20, 20)
    y = 92
    title_font = fit_font(serif_bold, TITLE, CONTENT, 58)
    draw_centered(draw, WIDTH // 2, y, TITLE, title_font, INK)
    y = 162
    draw.line((MARGIN, y, WIDTH - MARGIN, y), fill=INK, width=2)
    y = 174
    draw_centered(draw, WIDTH // 2, y, DATE_LINE, sans_bold(24), INK)
    draw_diamond(draw, MARGIN + 120, y + 12, 5, RED)
    draw_diamond(draw, WIDTH - MARGIN - 120, y + 12, 5, RED)
    y = 206
    draw_centered(draw, WIDTH // 2, y, SUB_LINE, sans_bold(18), RED)
    y = 234
    draw.line((MARGIN, y, WIDTH - MARGIN, y), fill=INK, width=3)
    draw.line((MARGIN, y + 6, WIDTH - MARGIN, y + 6), fill=INK, width=1)
    return 252


def draw_lead(draw, y):
    """Story 1, full width: kicker, headline, body, seat boxes, caption."""
    draw.text((MARGIN, y), LEAD["kicker"], font=sans_bold(19), fill=RED,
              anchor="la")
    y += 30
    draw.text((MARGIN, y), LEAD["headline"], font=serif_bold(42), fill=INK,
              anchor="la")
    y += 54
    body_font = serif(21)
    lines = wrap_text(LEAD["body"], body_font, CONTENT)
    y = draw_lines(draw, MARGIN, y, lines, body_font, INK, 28)
    y += 12
    # Seat-count boxes: PP 132 / VOX 52 / PSOE 116.
    box_w, box_h, gap = 200, 56, 24
    total = 3 * box_w + 2 * gap
    x = MARGIN + (CONTENT - total) // 2
    for label, number in LEAD["seats"]:
        draw.rectangle((x, y, x + box_w, y + box_h), fill=BOX_FILL,
                       outline=INK, width=2)
        draw_centered(draw, x + box_w // 2, y + 5, number,
                      serif_bold(30), INK)
        draw_centered(draw, x + box_w // 2, y + 36, label,
                      sans_bold(14), RED)
        x += box_w + gap
    y += box_h + 10
    draw_centered(draw, WIDTH // 2, y, LEAD["caption"], sans_bold(18), RED)
    return y + 26


def draw_divider(draw, y):
    """Thin rule with a centre diamond between sections."""
    mid = (MARGIN + WIDTH - MARGIN) // 2
    draw.line((MARGIN, y, mid - 24, y), fill=HAIRLINE, width=1)
    draw.line((mid + 24, y, WIDTH - MARGIN, y), fill=HAIRLINE, width=1)
    draw_diamond(draw, mid, y, 5, INK)
    return y + 16


def draw_grid_cell(draw, x, y, width, story):
    """One grid story: kicker, headline, wrapped body. Returns bottom y."""
    draw.text((x, y), story["kicker"], font=sans_bold(17), fill=RED,
              anchor="la")
    y += 26
    head_font = fit_font(serif_bold, story["headline"], width, 29)
    head_lines = wrap_text(story["headline"], head_font, width)
    y = draw_lines(draw, x, y, head_lines, head_font, INK, 35)
    y += 4
    body_font = serif(19)
    body_lines = wrap_text(story["body"], body_font, width)
    y = draw_lines(draw, x, y, body_lines, body_font, INK, 25)
    return y


def draw_grid(draw, y):
    """Stories 2-5 in a 2x2 grid with column and row rules.

    Flow-based: each row starts below the previous row's actual content,
    so a two-line headline can never push a body under the ALSO band.
    """
    col_w = (CONTENT - 32) // 2
    left_x = MARGIN
    right_x = MARGIN + col_w + 32
    top = y
    row1_bottom = max(
        draw_grid_cell(draw, left_x, top, col_w, GRID[0]),
        draw_grid_cell(draw, right_x, top, col_w, GRID[1]),
    )
    row2_top = row1_bottom + 20
    row2_bottom = max(
        draw_grid_cell(draw, left_x, row2_top, col_w, GRID[2]),
        draw_grid_cell(draw, right_x, row2_top, col_w, GRID[3]),
    )
    # Vertical rule between columns, horizontal rule between rows.
    draw.line((WIDTH // 2, top, WIDTH // 2, row2_bottom), fill=HAIRLINE,
              width=1)
    mid_y = row1_bottom + 10
    draw.line((MARGIN, mid_y, WIDTH - MARGIN, mid_y), fill=HAIRLINE,
              width=1)
    return row2_bottom + 14


def draw_also(draw, y):
    """Navy ALSO band with the three remaining items on one line."""
    band_h = 48
    draw.rectangle((MARGIN, y, WIDTH - MARGIN, y + band_h), fill=NAVY)
    label = "ALSO"
    items = "  ·  ".join(ALSO_ITEMS)
    label_font = sans_bold(19)
    gap = 16
    avail = CONTENT - label_font.getlength(label) - gap - 24
    items_font = fit_font(sans, items, avail, 19)
    x = MARGIN + 12
    draw.text((x, y + 13), label, font=label_font, fill=GOLD, anchor="la")
    x += label_font.getlength(label) + gap
    draw.text((x, y + 14), items, font=items_font, fill=CREAM, anchor="la")
    return y + band_h


def draw_footer(draw, y):
    draw_centered(draw, WIDTH // 2, y, FOOTER, sans(13), GREY)


def build_poster():
    """Render the poster and return the Pillow image."""
    img = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(img)
    # Double frame.
    draw.rectangle((24, 24, WIDTH - 25, HEIGHT - 25), outline=INK, width=3)
    draw.rectangle((32, 32, WIDTH - 33, HEIGHT - 33), outline=INK, width=1)
    y = draw_masthead(draw)
    y = draw_lead(draw, y)
    y = draw_divider(draw, y)
    y = draw_grid(draw, y)
    y = draw_also(draw, y)
    draw_footer(draw, y + 12)
    return img


def main():
    img = build_poster()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Pillow writes no time metadata into PNG: same image, same bytes.
    img.save(OUTPUT, format="PNG")


if __name__ == "__main__":
    main()
