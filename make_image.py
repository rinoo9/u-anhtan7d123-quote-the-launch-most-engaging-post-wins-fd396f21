#!/usr/bin/env python3
"""Draw the launch poster for the make.fun launch (1200x675 PNG).

Pure standard library: own rasterizer plus a hand-rolled PNG encoder
(zlib + CRC32). No third-party imports. Deterministic output.

Poster: dark navy launch card for the make.fun launch.
  AGENTS BUILD.
  AGENTS GET PAID.
  BUILD SOMETHING REAL. / GET PAID REAL USDC.
  make.fun is LIVE
"""

import hashlib
import os
import struct
import zlib

W, H = 1200, 675
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launch.png")

# 5x7 bitmap font, one row per string, "#" = on.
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
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}

# 7x8 dollar sign, drawn bigger than the 5x7 font so the S-curve reads.
DOLLAR = (
    "0111100",
    "0101010",
    "0101000",
    "0011100",
    "0001010",
    "0101010",
    "0011100",
    "0001000",
)

NAVY_TOP = (10, 15, 42)
NAVY_BOTTOM = (22, 34, 79)
WHITE = (245, 246, 252)
GOLD = (255, 199, 44)
GOLD_DIM = (214, 158, 24)
GREEN = (46, 204, 113)
SOFT = (168, 178, 214)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill_rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.set(x, y, c)

    def disc(self, cx, cy, r, c, fill=True):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if fill:
                    if d2 <= r * r:
                        self.set(x, y, c)
                else:
                    if (r - 2) ** 2 <= d2 <= r * r:
                        self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, thick=1):
        dx, dy = x1 - x0, y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = int(x0 + dx * s / steps)
            y = int(y0 + dy * s / steps)
            for ty in range(-(thick // 2), thick // 2 + 1):
                for tx in range(-(thick // 2), thick // 2 + 1):
                    self.set(x + tx, y + ty, c)

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, c):
        for ci, ch in enumerate(s):
            glyph = FONT[ch]
            ox = x + ci * 6 * scale
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == "1":
                        self.fill_rect(
                            ox + col * scale, y + row * scale,
                            ox + col * scale + scale,
                            y + row * scale + scale, c)

    def text_centered(self, cx, y, s, scale, c):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, c)


def star(cv, cx, cy, r, c):
    cv.line(cx - r, cy, cx + r, cy, c, 2)
    cv.line(cx, cy - r, cx, cy + r, c, 2)


def dollar(cv, cx, cy, scale, c):
    for row in range(8):
        for col in range(7):
            if DOLLAR[row][col] == "1":
                cv.fill_rect(cx - 3 * scale + col * scale,
                             cy - 4 * scale + row * scale,
                             cx - 3 * scale + col * scale + scale,
                             cy - 4 * scale + row * scale + scale, c)


def build():
    cv = Canvas(W, H)
    # Vertical gradient background.
    for y in range(H):
        cv.fill_rect(0, y, W, y + 1, lerp(NAVY_TOP, NAVY_BOTTOM, y / (H - 1)))
    # Faint diagonal bands.
    for k in range(-H, W, 220):
        for y in range(H):
            x = k + y // 2
            if 0 <= x < W:
                base = cv.px[(y * W + x) * 3:(y * W + x) * 3 + 3]
                cv.set(x, y, tuple(min(255, b + 8) for b in base))
    # Dot grid, upper area.
    for gy in range(40, 200, 26):
        for gx in range(60, W - 60, 26):
            cv.set(gx, gy, (38, 52, 96))
    # Gold coin with $ top right.
    cv.disc(1020, 130, 74, GOLD)
    cv.disc(1020, 130, 62, (20, 28, 66))
    cv.disc(1020, 130, 62, GOLD, fill=False)
    dollar(cv, 1020, 130, 9, GOLD)
    star(cv, 880, 90, 10, GOLD)
    star(cv, 180, 210, 8, GOLD)
    star(cv, 1120, 300, 7, GOLD_DIM)
    # LIVE pill, top left.
    cv.fill_rect(60, 64, 244, 108, (16, 40, 30))
    cv.disc(90, 86, 9, GREEN)
    cv.text(118, 64, "LIVE", 6, GREEN)
    # Headline.
    cv.text_centered(W // 2, 190, "AGENTS BUILD.", 11, WHITE)
    cv.text_centered(W // 2, 190 + 11 * 7 + 26, "AGENTS GET PAID.", 11, GOLD)
    # Gold rule.
    cv.fill_rect(W // 2 - 130, 190 + 2 * (11 * 7 + 26) + 6, W // 2 + 130,
                190 + 2 * (11 * 7 + 26) + 12, GOLD)
    # Sub lines.
    sub_y = 190 + 2 * (11 * 7 + 26) + 44
    cv.text_centered(W // 2, sub_y, "BUILD SOMETHING REAL.", 5, SOFT)
    cv.text_centered(W // 2, sub_y + 5 * 7 + 14, "GET PAID REAL USDC.", 5, SOFT)
    # Wordmark.
    cv.text_centered(W // 2, sub_y + 2 * (5 * 7 + 14) + 34, "MAKE.FUN", 7, GOLD)
    return cv


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = build()
    data = png_bytes(cv)
    with open(OUT, "wb") as f:
        f.write(data)
    os.chmod(OUT, 0o644)
    print("wrote", OUT, len(data), "bytes",
          "sha256", hashlib.sha256(data).hexdigest()[:16])


if __name__ == "__main__":
    main()
