#!/usr/bin/env python3
"""Render one 1024x1024 PNG front page summing up the world news of
Sunday 29 November 2026. Standard library only, no network, deterministic.

Layout: newspaper masthead + dateline, one big lead story (Spain's snap
general election) with a drawn ballot-box scene, then a 2x3 grid of
secondary stories, each with a small drawn icon, and a bottom ticker with
two more stories. All glyphs are drawn from a 5x7 bitmap font defined
below; all pictures are drawn procedurally from rectangles, lines,
circles and polygons.
"""

import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 231)
INK = (18, 18, 18)
RED = (178, 34, 28)
BLUE = (29, 74, 137)
GOLD = (212, 160, 23)
SKY = (205, 226, 242)
SEA = (46, 110, 160)
GREEN = (34, 120, 62)
GREY = (110, 108, 100)
LIGHT = (255, 255, 255)
DARKBLUE = (24, 48, 84)
ORANGE = (214, 110, 30)
TEAL = (18, 120, 110)

# ------------------------------------------------------------------- font
# 5x7 bitmap glyphs, one string of five 0/1 chars per row, top to bottom.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00100", "01000", "01011", "10011", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}
BLANK = ("00000",) * 7


def text_width(text, scale):
    """Pixel width of text at the given scale (6 units per glyph)."""
    return len(text) * 6 * scale - scale


def wrap(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    limit = max(1, max_width // (6 * scale))
    lines = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            if len(cur) + 1 + len(word) <= limit:
                cur += " " + word
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.buf), 3):
            self.buf[i] = r
            self.buf[i + 1] = g
            self.buf[i + 2] = b

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x - thick // 2, y - thick // 2, thick, thick, color) \
                if False else None
            for ox in range(thick):
                for oy in range(thick):
                    self.px(x0 + ox - thick // 2, y0 + oy - thick // 2, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px(xx, yy, color)

    def ring(self, cx, cy, r, color, thick=2):
        for yy in range(cy - r - 1, cy + r + 2):
            for xx in range(cx - r - 1, cx + r + 2):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick < d <= r:
                    self.px(xx, yy, color)

    def poly(self, pts, color):
        """Fill a polygon given as a list of (x, y) vertices."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    if y1 != y0:
                        xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for xx in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.px(xx, yy, color)

    def char(self, x, y, ch, scale, color):
        glyph = FONT.get(ch, BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    self.rect(x + col * scale, y + row * scale,
                              scale, scale, color)

    def text(self, x, y, s, scale, color):
        s = s.upper()
        for ch in s:
            self.char(x, y, ch, scale, color)
            x += 6 * scale
        return x

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - text_width(s.upper(), scale) // 2, y, s, scale, color)

    def block(self, x, y, s, scale, color, max_width, line_gap=4):
        """Wrapped text block; returns y just below the last line."""
        for ln in wrap(s, scale, max_width):
            self.text(x, y, ln, scale, color)
            y += 7 * scale + line_gap
        return y


# --------------------------------------------------------------- pictures
def draw_ballot_box(cv, x, y, w, h, box_color=DARKBLUE):
    """A ballot box with a paper going in and a big check mark."""
    cv.rect(x, y + h // 3, w, h - h // 3, box_color)
    cv.rect(x - 4, y + h // 3 - 8, w + 8, 10, box_color)
    cv.rect(x + w // 2 - 14, y + h // 3 - 4, 28, 5, INK)
    # ballot paper sliding into the slot
    cv.rect(x + w // 2 - 18, y + 2, 36, h // 3 + 2, LIGHT)
    cv.rect(x + w // 2 - 18, y + 2, 36, h // 3 + 2, INK) if False else None
    cv.line(x + w // 2 - 18, y + 2, x + w // 2 + 18, y + 2, INK, 2)
    cv.line(x + w // 2 - 18, y + 2, x + w // 2 - 18, y + h // 3 + 2, INK, 2)
    cv.line(x + w // 2 + 18, y + 2, x + w // 2 + 18, y + h // 3 + 2, INK, 2)
    # check mark on the paper
    cv.line(x + w // 2 - 10, y + 12, x + w // 2 - 3, y + 22, GREEN, 4)
    cv.line(x + w // 2 - 3, y + 22, x + w // 2 + 12, y + 4, GREEN, 4)
    # cross on the box front
    cv.line(x + 14, y + h // 2 + 4, x + w // 2 - 6, y + h - 12, LIGHT, 3)
    cv.line(x + w // 2 - 6, y + h - 12, x + w - 14, y + h // 2 + 4, LIGHT, 3)


def draw_flag_spain(cv, x, y, w, h):
    cv.rect(x, y, w, h // 4, RED)
    cv.rect(x, y + h // 4, w, h // 2, GOLD)
    cv.rect(x, y + 3 * h // 4, w, h // 4, RED)


def draw_icon_ballot(cv, x, y, s):
    cv.rect(x, y, s, s, SKY)
    draw_ballot_box(cv, x + 8, y + 8, s - 16, s - 16)


def draw_icon_school(cv, x, y, s):
    cv.rect(x, y, s, s, (232, 214, 190))
    cv.poly([(x + 6, y + 26), (x + s // 2, y + 8), (x + s - 6, y + 26)], RED)
    cv.rect(x + 10, y + 26, s - 20, s - 26 - 8, LIGHT)
    cv.rect(x + s // 2 - 5, y + 34, 10, s - 34 - 8, DARKBLUE)
    cv.line(x + s // 2, y + 8, x + s // 2, y + 2, INK, 2)


def draw_icon_ship(cv, x, y, s):
    cv.rect(x, y, s, s, SKY)
    cv.rect(x, y + s - 18, s, 18, SEA)
    cv.poly([(x + 8, y + s - 18), (x + s - 8, y + s - 18),
             (x + s - 14, y + s - 8), (x + 14, y + s - 8)], INK)
    cv.rect(x + s // 2 - 4, y + 12, 8, s - 30, INK)
    cv.rect(x + s // 2 + 4, y + 12, 12, 8, RED)
    # spiky mine
    mx, my = x + s - 14, y + 12
    cv.circle(mx, my, 5, INK)
    for dx, dy in ((-7, 0), (7, 0), (0, -7), (0, 7), (-5, -5), (5, -5)):
        cv.line(mx, my, mx + dx, my + dy, INK, 2)
    # flame
    cv.poly([(x + 12, y + 22), (x + 18, y + 12), (x + 20, y + 20),
             (x + 26, y + 10), (x + 28, y + 22)], ORANGE)


def draw_icon_quake(cv, x, y, s):
    cv.rect(x, y, s, s, (238, 228, 205))
    cv.rect(x + 6, y + 14, 14, s - 14 - 12, DARKBLUE)
    cv.rect(x + s - 24, y + 20, 14, s - 20 - 12, BLUE)
    cv.line(x + 6, y + s - 12, x + 14, y + s - 20, INK, 3)
    cv.line(x + 14, y + s - 20, x + 24, y + s - 12, INK, 3)
    cv.line(x + 24, y + s - 12, x + 32, y + s - 22, INK, 3)
    cv.line(x + 32, y + s - 22, x + 42, y + s - 12, INK, 3)
    cv.line(x + s - 24, y + 20, x + s - 10, y + 8, RED, 3)
    cv.line(x + s - 10, y + 8, x + s - 6, y + 20, RED, 3)


def draw_icon_flags(cv, x, y, s):
    cv.rect(x, y, s, s, SKY)
    # two flag poles
    cv.line(x + 12, y + 8, x + 12, y + s - 8, INK, 2)
    cv.line(x + s - 12, y + 8, x + s - 12, y + s - 8, INK, 2)
    cv.rect(x + 12, y + 8, 16, 10, LIGHT)
    cv.rect(x + 12, y + 8, 16, 3, BLUE)
    cv.rect(x + 12, y + 15, 16, 3, BLUE)
    cv.rect(x + s - 28, y + 8, 16, 10, LIGHT)
    cv.rect(x + s - 28, y + 8, 16, 3, BLUE)
    cv.rect(x + s - 28, y + 15, 16, 3, BLUE)
    # podium
    cv.rect(x + s // 2 - 12, y + s - 22, 24, 14, DARKBLUE)
    cv.circle(x + s // 2, y + s - 28, 5, (222, 180, 140))


def draw_icon_cloud(cv, x, y, s):
    cv.rect(x, y, s, s, (220, 228, 235))
    cv.circle(x + 16, y + 22, 10, LIGHT)
    cv.circle(x + 26, y + 16, 12, LIGHT)
    cv.circle(x + 36, y + 24, 9, LIGHT)
    cv.rect(x + 10, y + 22, 32, 12, LIGHT)
    # lightning crack
    cv.poly([(x + 24, y + 32), (x + 30, y + 32), (x + 26, y + 40),
             (x + 32, y + 40), (x + 22, y + 50), (x + 26, y + 42),
             (x + 21, y + 42)], GOLD)
    # padlock
    cv.rect(x + 8, y + 38, 12, 10, RED)
    cv.ring(x + 14, y + 38, 5, RED, 2)


def draw_icon_trophy(cv, x, y, s):
    cv.rect(x, y, s, s, (240, 232, 200))
    cv.poly([(x + 12, y + 10), (x + s - 12, y + 10), (x + s - 18, y + 28),
             (x + 18, y + 28)], GOLD)
    cv.rect(x + s // 2 - 3, y + 28, 6, 8, GOLD)
    cv.rect(x + s // 2 - 10, y + 36, 20, 5, GOLD)
    cv.line(x + 12, y + 14, x + 6, y + 20, GOLD, 3)
    cv.line(x + s - 12, y + 14, x + s - 6, y + 20, GOLD, 3)
    # tennis ball
    cv.circle(x + s - 14, y + s - 12, 8, GREEN)
    cv.line(x + s - 20, y + s - 18, x + s - 8, y + s - 6, LIGHT, 2)


# ------------------------------------------------------------------- png
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.buf[yy * stride:(yy + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ page
def render():
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.text_center(W // 2, 22, "THE WORLD TODAY", 8, INK)
    cv.hline(28, 96, W - 56, INK, 3)
    cv.text_center(W // 2, 106, "SUNDAY, 29 NOVEMBER 2026", 3, RED)
    cv.hline(28, 134, W - 56, INK, 2)

    # ---- lead story
    lx, lw = 28, W - 56
    y = 150
    cv.text(lx, y, "LEAD STORY - EUROPE", 2, RED)
    y += 20
    cv.text(lx, y, "SPAIN VOTES IN", 6, INK)
    y += 48
    cv.text(lx, y, "SNAP ELECTION", 6, INK)
    y += 48
    cv.block(lx, y, "38.7 MILLION VOTERS DECIDE 350 SEATS AS POLLS OPEN 09:00-20:00",
             3, INK, lw, line_gap=5)
    y += 52
    # lead picture: polling-day scene
    pic_y, pic_h = y, 120
    cv.rect(lx, pic_y, lw, pic_h, SKY)
    cv.rect(lx, pic_y, lw, pic_h, INK) if False else None
    cv.hline(lx, pic_y, lw, INK, 2)
    cv.hline(lx, pic_y + pic_h - 2, lw, INK, 2)
    cv.vline(lx, pic_y, pic_h, INK, 2)
    cv.vline(lx + lw - 2, pic_y, pic_h, INK, 2)
    # sun
    cv.circle(lx + 90, pic_y + 28, 18, GOLD)
    # Spanish flag banner on the left
    draw_flag_spain(cv, lx + 24, pic_y + 56, 150, 46)
    cv.line(lx + 24, pic_y + 56, lx + 24, pic_y + 116, INK, 3)
    # ballot box, centre
    draw_ballot_box(cv, lx + 330, pic_y + 14, 150, 92)
    # queue of voters, right
    for i, col in enumerate((RED, BLUE, GREEN, ORANGE, TEAL, RED)):
        vx = lx + 560 + i * 62
        cv.circle(vx, pic_y + 46, 12, col)
        cv.rect(vx - 12, pic_y + 58, 24, 40, col)
    cv.text(lx + 560, pic_y + 104, "VOTERS QUEUE", 2, INK)
    y = pic_y + pic_h + 14

    # ---- secondary stories: 2 columns x 3 rows
    stories = [
        ("ASIA", "TAIWAN: KMT WINS LOCAL POLLS",
         "NUCLEAR REFERENDUM PASSES 62% TO 38%; KMT TAKES 11 OF 22 POSTS",
         draw_icon_ballot, RED),
        ("MIDDLE EAST", "TWO MORE TANKERS HIT MINES IN HORMUZ",
         "SHIPS ABLAZE NEAR KHASAB AS GULF TENSIONS RISE",
         draw_icon_ship, SEA),
        ("ASIA", "SCHOOL BLAST KILLS 10 IN AFGHANISTAN",
         "110 WOUNDED, MOSTLY CHILDREN, AT DEPOT BLAST IN KUNAR",
         draw_icon_school, ORANGE),
        ("AMERICAS", "5.0 QUAKE RATTLES LOS ANGELES",
         "TREMORS FELT ACROSS THE CITY; NO MAJOR DAMAGE REPORTED",
         draw_icon_quake, BLUE),
        ("MIDDLE EAST", "NETANYAHU OFFERS RIVAL FIRST TURN AS PM",
         "UNITY DEAL WOULD PUT EISENKOT IN OFFICE FIRST",
         draw_icon_flags, TEAL),
        ("TECH", "HACKERS BREACH U.S. AIR FORCE CLOUD",
         "CLOUD ONE PLATFORM HIT, REUTERS REPORTS; KEY SYSTEMS SAFE",
         draw_icon_cloud, DARKBLUE),
    ]
    col_w = (W - 56 - 20) // 2
    row_h = 118
    gx, gy = 28, y
    for idx, (kicker, head, deck, icon, accent) in enumerate(stories):
        cx = gx + (idx % 2) * (col_w + 20)
        cy = gy + (idx // 2) * (row_h + 8)
        cv.hline(cx, cy, col_w, accent, 4)
        cv.text(cx, cy + 10, kicker, 2, accent)
        icon(cv, cx + col_w - 56, cy + 8, 56)
        text_w = col_w - 66
        yy = cy + 30
        for ln in wrap(head, 3, text_w):
            cv.text(cx, yy, ln, 3, INK)
            yy += 25
        yy += 2
        for ln in wrap(deck, 2, col_w - 8):
            cv.text(cx, yy, ln, 2, GREY)
            yy += 18

    # ---- sport strip + ticker
    ty = gy + 3 * (row_h + 8) + 4
    cv.hline(28, ty, W - 56, INK, 2)
    cv.text(28, ty + 10, "SPORT", 2, RED)
    cv.text(28, ty + 30, "SPAIN INTO DAVIS CUP FINAL", 4, INK)
    cv.text(28, ty + 62, "ALCARAZ LEADS 2-0 WIN OVER BRITAIN IN BOLOGNA",
            3, GREY)
    draw_icon_trophy(cv, W - 28 - 84, ty + 6, 84)
    ty += 96
    cv.hline(28, ty, W - 56, INK, 2)
    cv.text(28, ty + 8, "ALSO TODAY", 2, RED)
    cv.text(28, ty + 26, "MYANMAR AIRSTRIKES KILL ABOUT 60, WEDDING HIT",
            3, INK)
    cv.text(28, ty + 52, "MACY'S 100TH PARADE STEPS OFF AFTER STORM DELAY",
            3, INK)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(render())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
