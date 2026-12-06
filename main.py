#!/usr/bin/env python3
"""THE SUNDAY EDITION - a dense newspaper front page summing up the world news
of Sunday 6 December 2026 in a single 1024x1024 PNG.

Stdlib only (os, struct, zlib). No network at runtime: every story is embedded
below. Deterministic: same bytes on every run.

Writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette ---
PAPER   = (247, 243, 232)   # warm newsprint
CARD    = (255, 253, 246)   # card stock
INK     = (24, 24, 24)      # near-black ink
GREY    = (110, 108, 100)   # secondary ink
RED     = (178, 34, 34)     # masthead red
NAVY    = (31, 42, 68)      # markets strip / science
GOLD    = (201, 162, 39)
SKY     = (168, 205, 225)
SEA     = (38, 84, 124)
GREEN   = (46, 125, 71)
ORANGE  = (214, 110, 34)
TEAL    = (31, 122, 122)
SAFFRON = (232, 145, 30)
WHEAT   = (226, 196, 90)
WHITE   = (255, 255, 255)
BLACK   = (0, 0, 0)

# ------------------------------------------------------------------ buffer --
BUF = bytearray(W * H * 3)


def _set(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = c[0]
        BUF[i + 1] = c[1]
        BUF[i + 2] = c[2]


def fill(x, y, w, h, c):
    """Fill a rectangle, clipped to the canvas."""
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        BUF[i:i + len(row)] = row


def hline(x, y, w, c, t=1):
    fill(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    fill(x, y, t, h, c)


def border(x, y, w, h, c, t=1):
    hline(x, y, w, c, t)
    hline(x, y + h - t, w, c, t)
    vline(x, y, h, c, t)
    vline(x + w - t, y, h, c, t)


def line(x0, y0, x1, y1, c, t=1):
    """Bresenham line with optional thickness."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        fill(x0 - t // 2, y0 - t // 2, t, t, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, c):
    """Filled circle."""
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        hline(cx - dx, cy + dy, 2 * dx + 1, c)


def ring(cx, cy, r, c, t=2):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        dx2 = int(max(0, (r - t) * (r - t) - dy * dy) ** 0.5) if abs(dy) < r - t else 0
        hline(cx - dx, cy + dy, dx - dx2, c)
        hline(cx + dx2, cy + dy, dx - dx2, c)


def tri(p0, p1, p2, c):
    """Filled triangle, scanline fill."""
    pts = sorted([p0, p1, p2], key=lambda p: p[1])
    (x0, y0), (x1, y1), (x2, y2) = pts
    if y0 == y2:
        return
    def edge(xa, ya, xb, yb, y):
        if yb == ya:
            return xa
        return xa + (xb - xa) * (y - ya) / (yb - ya)
    for y in range(y0, y2 + 1):
        if y < y1:
            xa = edge(x0, y0, x1, y1, y)
            xb = edge(x0, y0, x2, y2, y)
        else:
            xa = edge(x1, y1, x2, y2, y)
            xb = edge(x0, y0, x2, y2, y)
        if xa > xb:
            xa, xb = xb, xa
        hline(int(xa), y, int(xb) - int(xa) + 1, c)


def ellipse(cx, cy, rx, ry, c):
    for dy in range(-ry, ry + 1):
        dx = int(rx * (1 - (dy * dy) / (ry * ry)) ** 0.5) if ry else 0
        hline(cx - dx, cy + dy, 2 * dx + 1, c)


# -------------------------------------------------------------------- font --
# 5x7 bitmap font. Each glyph is 7 rows; each row is a 5-bit integer,
# bit 4 = leftmost pixel. Lowercase has a 2-row descender zone built in.
FONT = {
    "A": [14, 17, 17, 31, 17, 17, 17], "B": [30, 17, 17, 30, 17, 17, 30],
    "C": [14, 17, 16, 16, 16, 17, 14], "D": [30, 17, 17, 17, 17, 17, 30],
    "E": [31, 16, 16, 30, 16, 16, 31], "F": [31, 16, 16, 30, 16, 16, 16],
    "G": [14, 17, 16, 23, 17, 17, 15], "H": [17, 17, 17, 31, 17, 17, 17],
    "I": [14, 4, 4, 4, 4, 4, 14],       "J": [7, 2, 2, 2, 2, 18, 12],
    "K": [17, 18, 20, 24, 20, 18, 17], "L": [16, 16, 16, 16, 16, 16, 31],
    "M": [17, 27, 21, 21, 17, 17, 17], "N": [17, 25, 21, 19, 17, 17, 17],
    "O": [14, 17, 17, 17, 17, 17, 14], "P": [30, 17, 17, 30, 16, 16, 16],
    "Q": [14, 17, 17, 17, 21, 18, 13], "R": [30, 17, 17, 30, 20, 18, 17],
    "S": [15, 16, 16, 14, 1, 1, 30],   "T": [31, 4, 4, 4, 4, 4, 4],
    "U": [17, 17, 17, 17, 17, 17, 14], "V": [17, 17, 17, 17, 17, 10, 4],
    "W": [17, 17, 17, 21, 21, 27, 17], "X": [17, 17, 10, 4, 10, 17, 17],
    "Y": [17, 17, 10, 4, 4, 4, 4],     "Z": [31, 1, 2, 4, 8, 16, 31],
    "a": [0, 0, 14, 1, 15, 17, 15],     "b": [16, 16, 30, 17, 17, 17, 30],
    "c": [0, 0, 14, 16, 16, 17, 14],   "d": [1, 1, 15, 17, 17, 17, 15],
    "e": [0, 0, 14, 17, 31, 16, 14],   "f": [6, 8, 8, 30, 8, 8, 8],
    "g": [0, 15, 17, 17, 15, 1, 14],   "h": [16, 16, 30, 17, 17, 17, 17],
    "i": [4, 0, 12, 4, 4, 4, 14],      "j": [2, 0, 6, 2, 2, 18, 12],
    "k": [16, 16, 18, 20, 24, 20, 18], "l": [12, 4, 4, 4, 4, 4, 14],
    "m": [0, 0, 26, 21, 21, 21, 21],   "n": [0, 0, 30, 17, 17, 17, 17],
    "o": [0, 0, 14, 17, 17, 17, 14],   "p": [0, 30, 17, 17, 30, 16, 16],
    "q": [0, 15, 17, 17, 15, 1, 1],    "r": [0, 0, 22, 25, 16, 16, 16],
    "s": [0, 0, 15, 16, 14, 1, 30],    "t": [8, 8, 30, 8, 8, 8, 6],
    "u": [0, 0, 17, 17, 17, 19, 13],   "v": [0, 0, 17, 17, 17, 10, 4],
    "w": [0, 0, 17, 21, 21, 21, 10],   "x": [0, 0, 17, 10, 4, 10, 17],
    "y": [0, 0, 17, 17, 15, 1, 14],    "z": [0, 0, 31, 2, 4, 8, 31],
    "0": [14, 17, 19, 21, 25, 17, 14], "1": [4, 12, 4, 4, 4, 4, 14],
    "2": [14, 17, 1, 6, 8, 16, 31],    "3": [31, 2, 4, 2, 1, 17, 14],
    "4": [2, 6, 10, 18, 31, 2, 2],     "5": [31, 16, 30, 1, 1, 17, 14],
    "6": [6, 8, 16, 30, 17, 17, 14],   "7": [31, 1, 2, 4, 8, 8, 8],
    "8": [14, 17, 17, 14, 17, 17, 14], "9": [14, 17, 17, 15, 1, 2, 12],
    " ": [0, 0, 0, 0, 0, 0, 0],        ".": [0, 0, 0, 0, 0, 12, 12],
    ",": [0, 0, 0, 0, 12, 4, 8],       "'": [4, 4, 8, 0, 0, 0, 0],
    '"': [10, 10, 0, 0, 0, 0, 0],      "!": [4, 4, 4, 4, 4, 0, 4],
    "?": [14, 17, 1, 6, 4, 0, 4],      "-": [0, 0, 0, 14, 0, 0, 0],
    ":": [0, 12, 12, 0, 12, 12, 0],    ";": [0, 12, 12, 0, 12, 4, 8],
    "(": [2, 4, 8, 8, 8, 4, 2],        ")": [8, 4, 2, 2, 2, 4, 8],
    "/": [1, 2, 2, 4, 8, 8, 16],       "%": [25, 26, 2, 4, 8, 11, 19],
    "$": [4, 15, 20, 14, 5, 30, 4],    "&": [12, 18, 20, 8, 21, 18, 13],
    "+": [0, 4, 4, 31, 4, 4, 0],       "=": [0, 0, 31, 0, 31, 0, 0],
    "*": [0, 21, 14, 31, 14, 21, 0],   "#": [10, 10, 31, 10, 31, 10, 10],
    "@": [14, 17, 23, 21, 22, 16, 14], "_": [0, 0, 0, 0, 0, 0, 31],
    "\u2022": [0, 0, 12, 12, 12, 0, 0],  # bullet
    "[": [14, 8, 8, 8, 8, 8, 14],      "]": [14, 2, 2, 2, 2, 2, 14],
    "\u2014": [0, 0, 0, 31, 0, 0, 0],    # em dash
    "\u2019": [4, 4, 8, 0, 0, 0, 0],     # right single quote
}


def text_w(s, scale):
    """Pixel width of string s at scale (no trailing advance)."""
    if not s:
        return 0
    return len(s) * 6 * scale - scale


def draw_glyph(x, y, ch, scale, c, bold=False):
    rows = FONT.get(ch)
    if rows is None:
        rows = FONT["?"]
    for r in range(7):
        bits = rows[r]
        if not bits:
            continue
        for col in range(5):
            if bits & (1 << (4 - col)):
                fill(x + col * scale, y + r * scale, scale, scale, c)
                if bold:
                    fill(x + col * scale + 1, y + r * scale, scale, scale, c)


def draw_text(x, y, s, scale, c, bold=False):
    for ch in s:
        draw_glyph(x, y, ch, scale, c, bold)
        x += 6 * scale
    return x


def draw_text_centered(cx, y, s, scale, c, bold=False):
    draw_text(cx - text_w(s, scale) // 2, y, s, scale, c, bold)


def wrap(s, scale, max_w):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    lines = []
    for para in s.split("\n"):
        words = para.split(" ")
        cur = ""
        for wd in words:
            trial = wd if not cur else cur + " " + wd
            if text_w(trial, scale) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # hard-split overlong words
                while text_w(wd, scale) > max_w:
                    cut = max_w // (6 * scale)
                    lines.append(wd[:cut])
                    wd = wd[cut:]
                cur = wd
        if cur or not lines:
            lines.append(cur)
    return lines


def draw_para(x, y, s, scale, max_w, c, pitch=None, bold=False, max_lines=None):
    """Draw wrapped paragraph; returns number of lines drawn."""
    if pitch is None:
        pitch = 7 * scale + 1
    lines = wrap(s, scale, max_w)
    if max_lines is not None:
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        draw_text(x, y + i * pitch, ln, scale, c, bold)
    return len(lines)


# ---------------------------------------------------------------- PNG writer
def save_png(path, w, h, buf):
    raw = bytearray()
    for yy in range(h):
        raw.append(0)  # filter: none
        raw += buf[yy * w * 3:(yy + 1) * w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ------------------------------------------------------------- illustrations
# Every scene is drawn flat, inside its own small box (x, y, w, h).

def scene_chart(x, y, w, h):
    """Bitcoin week: $58k -> $40.8k low -> $43.7k. Mon-Sun, 1-6 Dec 2026."""
    fill(x, y, w, h, (238, 240, 244))
    border(x, y, w, h, INK)
    # gridlines
    for gy in (y + 22, y + 52, y + 82, y + 112):
        hline(x + 8, gy, w - 16, (205, 208, 214))
    vals = [58.0, 56.5, 53.0, 50.0, 46.5, 40.833, 43.7]
    top, bot = 62.0, 38.0
    pts = []
    for i, v in enumerate(vals):
        px = x + 14 + i * (w - 28) // 6
        py = y + 12 + int((top - v) / (top - bot) * (h - 40))
        pts.append((px, py))
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], RED, 3)
    for i, (px, py) in enumerate(pts):
        circle(px, py, 4, RED if i < 5 else GOLD)
    # low + close labels
    draw_text(x + 8, y + 4, "$58K", 1, GREY)
    lx, ly = pts[5]
    draw_text(lx - 8, ly + 8, "$40.8K", 1, RED, bold=True)
    draw_text(x + w - 92, y + 4, "$43,700", 2, INK, bold=True)
    # day labels
    for i, d in enumerate("MTWTFSS"):
        draw_text(x + 10 + i * (w - 28) // 6, y + h - 12, d, 1, GREY)
    draw_text(x + 8, y + h - 24, "1-6 DEC", 1, GREY)


def scene_mine(x, y, w, h):
    fill(x, y, w, h, (232, 214, 178))
    circle(x + w - 14, y + 12, 8, GOLD)
    tri((x, y + h), (x + w // 2, y + 8), (x + w, y + h), (150, 104, 66))
    tri((x + 8, y + h), (x + w // 2, y + 30), (x + w - 8, y + h), (120, 82, 52))
    # mine entrance
    fill(x + w // 2 - 10, y + h - 22, 20, 22, (40, 30, 22))
    ellipse(x + w // 2, y + h - 22, 10, 6, (40, 30, 22))
    # pickaxe
    line(x + 10, y + h - 8, x + 22, y + h - 22, (90, 60, 30), 2)
    line(x + 22, y + h - 22, x + 28, y + h - 16, (90, 60, 30), 2)
    # rocks
    circle(x + w - 16, y + h - 6, 5, (120, 110, 96))
    circle(x + w - 26, y + h - 4, 4, (140, 130, 116))


def scene_jet(x, y, w, h):
    fill(x, y, w, h, SKY)
    circle(x + 12, y + 12, 8, (255, 244, 190))
    # sea
    fill(x, y + h - 16, w, 16, SEA)
    hline(x, y + h - 16, w, WHITE)
    # jet: fuselage + wings + tail
    tri((x + 6, y + 26), (x + 52, y + 30), (x + 6, y + 34), (90, 96, 104))
    tri((x + 24, y + 30), (x + 34, y + 10), (x + 40, y + 30), (70, 76, 84))
    tri((x + 24, y + 30), (x + 34, y + 48), (x + 40, y + 30), (70, 76, 84))
    tri((x + 8, y + 26), (x + 14, y + 16), (x + 18, y + 28), (70, 76, 84))
    # drone boat
    fill(x + w - 26, y + h - 12, 20, 6, WHITE)
    vline(x + w - 16, y + h - 22, 10, INK, 2)
    tri((x + w - 16, y + h - 22), (x + w - 10, y + h - 16), (x + w - 16, y + h - 16), RED)


def scene_tankers(x, y, w, h):
    fill(x, y, w, h, (44, 52, 66))
    fill(x, y + h - 22, w, 22, (22, 38, 58))
    for i, sx in enumerate((x + 2, x + w // 2 - 12, x + w - 26)):
        # hull
        fill(sx, y + h - 34, 24, 10, (30, 30, 34))
        tri((sx + 24, y + h - 34), (sx + 30, y + h - 28), (sx + 24, y + h - 24), (30, 30, 34))
        # flame
        tri((sx + 4, y + h - 34), (sx + 10, y + h - 52 - i * 3), (sx + 16, y + h - 34), ORANGE)
        tri((sx + 7, y + h - 34), (sx + 11, y + h - 44), (sx + 15, y + h - 34), GOLD)
        # smoke
        circle(sx + 11, y + h - 56 - i * 3, 4, (140, 140, 140))
    hline(x, y + h - 22, w, (90, 110, 140))


def scene_court(x, y, w, h):
    fill(x, y, w, h, (226, 220, 204))
    # pediment + columns
    tri((x + 4, y + 18), (x + w // 2, y + 2), (x + w - 4, y + 18), (120, 110, 92))
    for cx in (x + 8, x + w // 2 - 3, x + w - 14):
        fill(cx, y + 20, 6, h - 34, WHITE)
        fill(cx - 2, y + 18, 10, 3, WHITE)
        fill(cx - 2, y + h - 16, 10, 3, WHITE)
    # steps
    fill(x + 2, y + h - 14, w - 4, 3, (160, 150, 130))
    fill(x + 6, y + h - 10, w - 12, 3, (170, 160, 140))
    fill(x + 10, y + h - 6, w - 20, 3, (180, 170, 150))
    # flag
    vline(x + w - 8, y + 2, 16, INK, 2)
    tri((x + w - 8, y + 2), (x + w - 8, y + 10), (x + w - 2, y + 6), RED)


def scene_marbles(x, y, w, h):
    fill(x, y, w, h, (222, 236, 222))
    circle(x + w - 12, y + 12, 8, GOLD)
    # ballot drum
    fill(x + w // 2 - 14, y + 14, 28, h - 22, (120, 72, 40))
    ellipse(x + w // 2, y + 14, 14, 5, (150, 95, 55))
    fill(x + w // 2 - 14, y + 12, 28, 4, (150, 95, 55))
    hline(x + w // 2 - 14, y + h - 8, 28, (90, 55, 30), 2)
    # glass marbles
    for mx, my, mc in ((x + 8, y + h - 10, (90, 160, 220)),
                       (x + 16, y + h - 6, (220, 90, 90)),
                       (x + w - 10, y + h - 8, (90, 200, 120)),
                       (x + w - 20, y + h - 5, (240, 200, 60))):
        circle(mx, my, 5, mc)
        circle(mx - 1, my - 1, 2, WHITE)


def scene_tunnel(x, y, w, h):
    fill(x, y, w, h, (200, 196, 188))
    # tunnel mouth
    ellipse(x + w // 2, y + h - 8, w // 2 - 2, h - 12, (52, 48, 46))
    fill(x, y + h - 8, w, 8, (70, 66, 62))
    # road
    fill(x + w // 2 - 12, y + h - 8, 24, 8, (120, 118, 112))
    # truck
    fill(x + w // 2 - 16, y + h - 26, 20, 12, (200, 60, 40))
    fill(x + w // 2 + 4, y + h - 22, 10, 8, (220, 90, 50))
    circle(x + w // 2 - 10, y + h - 12, 3, BLACK)
    circle(x + w // 2 + 8, y + h - 12, 3, BLACK)
    # flame
    tri((x + w // 2 - 6, y + h - 26), (x + w // 2, y + h - 44), (x + w // 2 + 6, y + h - 26), ORANGE)
    tri((x + w // 2 - 3, y + h - 26), (x + w // 2, y + h - 36), (x + w // 2 + 3, y + h - 26), GOLD)


def scene_skyline(x, y, w, h):
    fill(x, y, w, h, (196, 216, 228))
    circle(x + w - 12, y + 12, 8, (255, 244, 190))
    # buildings
    for bx, bw, bh in ((x + 2, 12, 34), (x + 16, 14, 44), (x + 32, 12, 30), (x + 46, 14, 40)):
        fill(bx, y + h - bh, bw, bh, (96, 104, 116))
        for wy in range(y + h - bh + 4, y + h - 4, 8):
            for wx in range(bx + 3, bx + bw - 3, 6):
                fill(wx, wy, 2, 3, GOLD)
    # dove
    ellipse(x + 14, y + 14, 10, 4, WHITE)
    circle(x + 24, y + 11, 3, WHITE)
    tri((x + 26, y + 11), (x + 30, y + 12), (x + 26, y + 13), GOLD)
    tri((x + 10, y + 12), (x + 16, y + 4), (x + 20, y + 12), WHITE)


def scene_dam(x, y, w, h):
    fill(x, y, w, h, (198, 214, 226))
    # dam wall
    fill(x + 4, y + 16, w - 8, h - 30, (150, 148, 140))
    for wx in range(x + 8, x + w - 8, 10):
        vline(wx, y + 18, h - 34, (130, 128, 120), 2)
    # water
    fill(x, y + h - 14, w, 14, SEA)
    for wx in range(x + 2, x + w - 6, 12):
        hline(wx, y + h - 9, 8, WHITE, 2)
        hline(wx + 4, y + h - 5, 8, WHITE, 2)
    # wheat stalk
    line(x + w - 8, y + 8, x + w - 8, y + 26, GOLD, 2)
    for wy in (10, 14, 18, 22):
        ellipse(x + w - 11, y + wy, 2, 4, WHEAT)
        ellipse(x + w - 5, y + wy, 2, 4, WHEAT)


def scene_jobs(x, y, w, h):
    fill(x, y, w, h, (228, 228, 232))
    # briefcase
    fill(x + 8, y + 22, w - 16, 26, (122, 84, 50))
    fill(x + 8, y + 22, w - 16, 8, (98, 66, 38))
    fill(x + w // 2 - 8, y + 16, 16, 6, (98, 66, 38))
    fill(x + w // 2 - 3, y + 30, 6, 6, GOLD)
    vline(x + w // 2, y + 30, 18, (98, 66, 38), 2)
    # down arrow
    line(x + w - 16, y + 8, x + w - 16, y + 26, RED, 3)
    tri((x + w - 22, y + 22), (x + w - 10, y + 22), (x + w - 16, y + 32), RED)
    # chart bars falling
    for i, bh in enumerate((26, 20, 14, 8)):
        fill(x + 8 + i * 10, y + h - 6 - bh, 6, bh, (90, 110, 140))


def scene_india(x, y, w, h):
    fill(x, y, w, h, (240, 232, 210))
    # dome
    ellipse(x + w // 2, y + 26, 20, 16, (190, 170, 130))
    fill(x + w // 2 - 20, y + 26, 40, h - 34, (210, 192, 150))
    vline(x + w // 2, y + 4, 10, INK, 2)
    circle(x + w // 2, y + 4, 2, GOLD)
    # flag stripes
    fx, fy = x + w - 22, y + 8
    fill(fx, fy, 18, 4, SAFFRON)
    fill(fx, fy + 4, 18, 4, WHITE)
    fill(fx, fy + 8, 18, 4, GREEN)
    circle(fx + 9, fy + 6, 2, NAVY)
    # tiger stripes hint
    for sx in range(x + 6, x + 20, 5):
        vline(sx, y + h - 10, 6, INK, 2)


def scene_sport(x, y, w, h):
    fill(x, y, w, h, (214, 232, 214))
    # pitch lines
    fill(x, y + h - 14, w, 14, GREEN)
    hline(x, y + h - 14, w, WHITE, 2)
    # soccer ball
    circle(x + 18, y + 22, 14, WHITE)
    ring(x + 18, y + 22, 14, INK, 1)
    circle(x + 18, y + 22, 4, INK)
    for px, py in ((x + 8, y + 14), (x + 28, y + 14), (x + 8, y + 30), (x + 28, y + 30)):
        circle(px, py, 2, INK)
    # chequered flag
    vline(x + w - 10, y + 8, 34, INK, 2)
    for r in range(3):
        for cc in range(4):
            if (r + cc) % 2 == 0:
                fill(x + w - 34 + cc * 6, y + 8 + r * 6, 6, 6, INK)
            else:
                fill(x + w - 34 + cc * 6, y + 8 + r * 6, 6, 6, WHITE)


def scene_science(x, y, w, h):
    fill(x, y, w, h, NAVY)
    # stars
    for sx, sy in ((6, 8), (18, 14), (30, 6), (44, 12), (54, 8), (10, 26), (24, 30), (40, 26)):
        circle(x + sx, y + sy, 1, WHITE)
    # ringed planet
    circle(x + 20, y + h - 22, 12, (214, 140, 90))
    line(x + 4, y + h - 16, x + 36, y + h - 28, GOLD, 2)
    # satellite
    fill(x + w - 24, y + 10, 12, 8, (200, 205, 215))
    fill(x + w - 32, y + 12, 8, 4, (120, 160, 220))
    fill(x + w - 12, y + 12, 8, 4, (120, 160, 220))
    line(x + w - 18, y + 18, x + w - 14, y + 24, (200, 205, 215), 2)


# ------------------------------------------------------------------- cards --
def card(x, y, w, h, accent, headline, body, source, scene):
    """One story card: coloured top rule, headline, body, source, scene."""
    fill(x, y, w, h, CARD)
    border(x, y, w, h, INK)
    hline(x, y, w, accent, 3)
    tx = x + 8
    tw = w - 16 - 64 - 8  # text width, scene takes 64px on the right
    draw_para(tx, y + 8, headline, 2, tw, INK, bold=True, max_lines=2)
    n_head = len(wrap(headline, 2, tw))
    body_y = y + 8 + n_head * 15 + 3
    draw_para(tx, body_y, body, 2, tw, INK, max_lines=3)
    draw_text(tx, y + h - 16, source, 2, GREY)
    scene(x + w - 8 - 64, y + 10, 64, h - 20)


def feature_card(x, y, w, h, accent, headline, body, source, scene):
    fill(x, y, w, h, CARD)
    border(x, y, w, h, INK)
    hline(x, y, w, accent, 3)
    tx = x + 8
    tw = w - 16 - 64 - 8
    draw_para(tx, y + 8, headline, 2, tw, INK, bold=True, max_lines=1)
    draw_para(tx, y + 26, body, 2, tw, INK, pitch=14, max_lines=4)
    draw_text(tx, y + h - 16, source, 2, GREY)
    scene(x + w - 8 - 64, y + 10, 64, h - 20)

# --------------------------------------------------------------------- page --
# Story list (headline, body, source, scene, accent). All stories are real,
# dated Sunday 6 December 2026 (or the weekend it closes), with the source
# printed on the page.
STORIES = [
    ("MINE RAID KILLS EIGHT",
     "Baloch militants stormed the Reko Diq mine camp on Friday night; eight workers were killed.",
     "REUTERS \u2022 AP \u2022 6 DEC 2026", scene_mine, (150, 104, 66)),
    ("F-16 DOWN NEAR HORMUZ",
     "A US F-16 went down off Oman on Friday; the pilot was rescued by an unmanned drone boat.",
     "US AIR FORCE \u2022 AP \u2022 6 DEC 2026", scene_jet, SEA),
    ("FIVE TANKERS ABLAZE",
     "Five tankers caught fire in the Strait of Hormuz, Iran said, as tensions in the Gulf stayed high.",
     "IRAN STATE MEDIA \u2022 6 DEC 2026", scene_tankers, (44, 52, 66)),
    ("US MILITARY EXECUTES HASAN",
     "Nidal Hasan was executed by firing squad in Texas, the first US military execution since 1961.",
     "AP \u2022 US ARMY \u2022 6 DEC 2026", scene_court, (90, 90, 90)),
    ("GAMBIA VOTES WITH MARBLES",
     "Gambians voted on Saturday, dropping glass marbles into drums. Barrow seeks a third term.",
     "REUTERS \u2022 AFP \u2022 6 DEC 2026", scene_marbles, GREEN),
    ("TUNNEL FIRE KILLS 26 IN CHINA",
     "A truck tyre fire in the Jikeng tunnel in Fujian killed 26 people, state media said.",
     "XINHUA \u2022 SCMP \u2022 6 DEC 2026", scene_tunnel, ORANGE),
    ("ISRAEL SAYS HAMAS CHIEF KILLED",
     "Israel said it killed the military chief of Hamas in Gaza, the IDF announced on Sunday.",
     "IDF \u2022 REUTERS \u2022 6 DEC 2026", scene_skyline, TEAL),
    ("TWELVE DEAD IN RUSSIAN STRIKES",
     "Russian attacks killed 12 people across Ukraine, and the Kaniv dam was targeted, officials said.",
     "REUTERS \u2022 KYIV IND. \u2022 6 DEC 2026", scene_dam, (60, 90, 140)),
    ("US PAYROLLS FELL BY 6,000",
     "US employers shed 6,000 jobs in November, the Bureau of Labor Statistics reported.",
     "US BLS \u2022 6 DEC 2026", scene_jobs, (110, 90, 130)),
    ("INDIA BILL CLEARS PARLIAMENT",
     "Women's quota Bill cleared Parliament. A tiger fled Chennai zoo; mehndi made UNESCO's list.",
     "EXPRESS \u2022 NDTV \u2022 6 DEC 2026", scene_india, SAFFRON),
]

FEATURES = [
    ("SPORT: CHELSEA 3-0 LIVERPOOL",
     "Chelsea 3-0 Liverpool (10 men); Man Utd 3-1 Coventry; Brentford 1-1 City; Villa 3-3 Palace. Hadjar took a first F1 pole.",
     "TIMES \u2022 ANI \u2022 F1 \u2022 6 DEC 2026", scene_sport, GREEN),
    ("SCIENCE: GAIA MAPS 2BN STARS",
     "Gaia released a map of two billion stars; Europa Clipper buzzed Earth. Australia's under-16 ban hit 1.5m accounts.",
     "ESA \u2022 NASA \u2022 ABC \u2022 6 DEC 2026", scene_science, NAVY),
]

LEAD_HEADLINE = "BITCOIN SINKS BELOW\n$44,000 ON QUANTUM FEARS"
LEAD_BODY = (
    "Bitcoin traded near $43,700 on Sunday, down about 26% in a week after a US "
    "NSA advisory on post-quantum cryptography rattled holders. Saturday's low "
    "of $40,833 was the weakest since January 2024. Ethereum fell to about $1,315."
)
LEAD_SOURCE = "FINANCEFEEDS \u2022 COINGECKO \u2022 CNBC \u2022 6 DEC 2026"


def draw_masthead():
    draw_text_centered(W // 2, 18, "THE SUNDAY EDITION", 7, INK, bold=True)
    draw_text_centered(
        W // 2, 74,
        "SUNDAY, 6 DECEMBER 2026 \u2022 ALL THE NEWS THAT FITS ON ONE PAGE",
        2, GREY)
    hline(16, 92, W - 32, INK, 2)
    hline(16, 95, W - 32, INK)


def draw_markets():
    fill(16, 98, W - 32, 22, NAVY)
    draw_text_centered(
        W // 2, 103,
        "BITCOIN $43,700 -26% WK \u2022 ETH $1,315 \u2022 NASDAQ -2.4% FRI \u2022 FED DECIDES WED",
        2, WHITE, bold=True)


def draw_lead():
    x, y, w, h = 16, 124, 992, 196
    fill(x, y, w, h, CARD)
    border(x, y, w, h, INK)
    hline(x, y, w, RED, 3)
    tx = x + 12
    tw = 624
    draw_text(tx, y + 10, "MARKETS IN TURMOIL", 2, RED, bold=True)
    draw_para(tx, y + 30, LEAD_HEADLINE, 4, tw, INK, pitch=29, bold=True)
    draw_para(tx, y + 92, LEAD_BODY, 2, tw, INK, max_lines=6)
    draw_text(tx, y + h - 16, LEAD_SOURCE, 2, GREY)
    scene_chart(x + 652, y + 10, w - 664, h - 20)


def draw_grid():
    cw, ch, gap = 488, 94, 8
    x0, y0 = 16, 328
    for i, (headline, body, source, scene, accent) in enumerate(STORIES):
        row, col = divmod(i, 2)
        card(x0 + col * (cw + gap), y0 + row * (ch + gap), cw, ch,
             accent, headline, body, source, scene)


def draw_features():
    cw, ch, gap = 488, 100, 8
    x0, y0 = 16, 838
    for i, (headline, body, source, scene, accent) in enumerate(FEATURES):
        feature_card(x0 + i * (cw + gap), y0, cw, ch,
                     accent, headline, body, source, scene)


def draw_bottom():
    # Bottom band: 4 lines at 17px pitch inside a 74px box (946..1020),
    # so every line clears its neighbours and the box border; the last
    # glyph row ends at 1017, 3px above the border, 4px above the page edge.
    x, y = 16, 946
    fill(x, y, 992, 74, CARD)
    border(x, y, 992, 74, INK)
    draw_text(x + 10, y + 6,
              "IN BRIEF \u2014 Trump pardons Billie Holiday \u2022 Barcelona 4-1 Celta \u2022 Gaza tents flood",
              2, INK)
    draw_text(x + 10, y + 23,
              "Ecuador floods kill one \u2022 Papua toll 62 \u2022 Arsenal can go six clear at Spurs",
              2, INK)
    draw_text(x + 10, y + 40,
              "THE WEEKEND IN ORDER \u2014 FRI: Reko Diq attack; F-16 down off Oman",
              2, RED, bold=True)
    draw_text(x + 10, y + 57,
              "SAT: Bitcoin hits $40,833; Gambia votes \u2022 SUN: Results due; Arsenal v Spurs",
              2, INK)


def render():
    fill(0, 0, W, H, PAPER)
    draw_masthead()
    draw_markets()
    draw_lead()
    draw_grid()
    draw_features()
    draw_bottom()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    render()
    path = os.path.join(out_dir, "entry.png")
    size = save_png(path, W, H, BUF)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))


if __name__ == "__main__":
    main()
