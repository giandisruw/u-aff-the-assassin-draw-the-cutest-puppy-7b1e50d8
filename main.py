#!/usr/bin/env python3
"""Draw the Cutest Puppy — make.fun entry.

Pure-stdlib procedural drawing (Python 3.13, no PIL, no network).
Renders a cute cartoon puppy at 2x supersampling, downsamples to
1024x1024, and writes a PNG with a hand-rolled encoder (zlib+struct).

Deterministic: no clock, no randomness, no I/O besides the output.
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------- canvas

W = 1024          # final image size
SS = 2            # supersampling factor
CW = W * SS       # working canvas size


def rgb(hexcol):
    """'#RRGGBB' -> (r, g, b)."""
    h = hexcol.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _span(self, y, x0, x1, color, alpha=1.0):
        """Fill one horizontal run on row y (clipped)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            buf = self.buf
            for i in range(n):
                o = base + i * 3
                buf[o] = int(buf[o] * (1 - alpha) + r * alpha)
                buf[o + 1] = int(buf[o + 1] * (1 - alpha) + g * alpha)
                buf[o + 2] = int(buf[o + 2] * (1 - alpha) + b * alpha)

    def vgrad(self, top, bottom):
        """Vertical gradient background."""
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
            self._span(y, 0, self.w - 1, c)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
            self._span(y, cx - dx, cx + dx, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=1.0):
        """Filled ellipse rotated by deg degrees (clockwise positive)."""
        th = math.radians(deg)
        c, s = math.cos(th), math.sin(th)
        a = c * c / (rx * rx) + s * s / (ry * ry)
        b0 = 2 * c * s * (1.0 / (rx * rx) - 1.0 / (ry * ry))
        cc = s * s / (rx * rx) + c * c / (ry * ry)
        extent = math.sqrt(rx * rx * c * c + ry * ry * s * s)
        yextent = math.sqrt(rx * rx * s * s + ry * ry * c * c)
        for y in range(int(cy - yextent) - 1, int(cy + yextent) + 2):
            dy = y - cy
            b = b0 * dy
            ccv = cc * dy * dy - 1
            disc = b * b - 4 * a * ccv
            if disc < 0:
                continue
            root = math.sqrt(disc) / (2 * a)
            mid = -b / (2 * a)
            self._span(y, cx + mid - root, cx + mid + root, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Scanline fill of a simple polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        ymin, ymax = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(ymin, ymax + 1):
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
                self._span(y, xs[i], xs[i + 1], color, alpha)

    def bezier_stamp(self, p0, p1, p2, radius, color, steps=48):
        """Thick quadratic-bezier stroke drawn as stamped circles."""
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
            y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
            self.circle(x, y, radius, color)

    def heart(self, cx, cy, s, color, alpha=1.0):
        """Small heart: two circles + a downward triangle."""
        self.circle(cx - 0.55 * s, cy - 0.25 * s, 0.62 * s, color, alpha)
        self.circle(cx + 0.55 * s, cy - 0.25 * s, 0.62 * s, color, alpha)
        self.polygon([(cx - 1.12 * s, cy - 0.05 * s),
                      (cx + 1.12 * s, cy - 0.05 * s),
                      (cx, cy + 1.05 * s)], color, alpha)

    def pawprint(self, cx, cy, s, color, alpha=1.0):
        """Tiny paw print: one pad + three toes."""
        self.ellipse(cx, cy + 0.25 * s, 0.85 * s, 0.62 * s, color, alpha)
        for dx in (-0.85, 0.0, 0.85):
            self.circle(cx + dx * s, cy - 0.55 * s, 0.34 * s, color, alpha)

    def downsample(self):
        """Average 2x2 blocks -> final W x W RGB bytes."""
        out = bytearray(W * W * 3)
        src = self.buf
        sw = self.w
        for y in range(W):
            sy = y * SS
            for x in range(W):
                sx = x * SS
                o = (y * W + x) * 3
                acc = [0, 0, 0]
                for dy in (0, 1):
                    base = ((sy + dy) * sw + sx) * 3
                    for dx in (0, 1):
                        p = base + dx * 3
                        acc[0] += src[p]
                        acc[1] += src[p + 1]
                        acc[2] += src[p + 2]
                out[o] = acc[0] // 4
                out[o + 1] = acc[1] // 4
                out[o + 2] = acc[2] // 4
        return bytes(out)


# ---------------------------------------------------------------- PNG encoder

def write_png(path, w, h, rgb_bytes):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: None
        raw += rgb_bytes[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- the puppy

# Palette (warm, soft, high-charm cartoon)
CREAM_TOP = rgb("#FFF7EA")
CREAM_BOT = rgb("#FBE2B8")
HALO = rgb("#FFFDF6")
FUR = rgb("#E9A75E")        # golden tan fur
FUR_DARK = rgb("#C97F3D")   # ear / patch fur
FUR_LIGHT = rgb("#F6C98A")  # belly / inner ear
MUZZLE = rgb("#FFF3DF")
NOSE = rgb("#4A2A1A")
EYE = rgb("#2E1B10")
WHITE = rgb("#FFFFFF")
BLUSH = rgb("#F6A8A0")
TONGUE = rgb("#F28B9A")
TONGUE_DARK = rgb("#D96A7E")
BOW = rgb("#E4574C")
BOW_DARK = rgb("#C23E35")
HEART = rgb("#F27D8D")
SHADOW = rgb("#8A5A2E")
OUTLINE = rgb("#7A4A22")


def draw(c, s):
    """Draw the whole scene on canvas c; s = supersample scale."""
    def P(x, y):
        return (x * s, y * s)

    # --- background: warm cream gradient + soft halo behind the pup
    c.vgrad(CREAM_TOP, CREAM_BOT)
    c.circle(512 * s, 500 * s, 430 * s, HALO, alpha=0.35)
    c.circle(512 * s, 500 * s, 330 * s, HALO, alpha=0.30)

    # --- decorations: tiny hearts + paw prints (soft, low-key)
    c.heart(150 * s, 170 * s, 26 * s, HEART, alpha=0.55)
    c.heart(872 * s, 150 * s, 20 * s, HEART, alpha=0.45)
    c.heart(905 * s, 640 * s, 16 * s, HEART, alpha=0.40)
    c.heart(120 * s, 620 * s, 14 * s, HEART, alpha=0.35)
    c.pawprint(130 * s, 880 * s, 22 * s, FUR_DARK, alpha=0.30)
    c.pawprint(895 * s, 890 * s, 20 * s, FUR_DARK, alpha=0.30)
    c.circle(240 * s, 110 * s, 7 * s, HEART, alpha=0.35)
    c.circle(790 * s, 90 * s, 6 * s, HEART, alpha=0.35)
    c.circle(60 * s, 420 * s, 6 * s, HEART, alpha=0.30)
    c.circle(960 * s, 420 * s, 6 * s, HEART, alpha=0.30)

    # --- ground shadow
    c.ellipse(512 * s, 925 * s, 330 * s, 42 * s, SHADOW, alpha=0.16)

    # (No tail: a front-facing sitting pup reads cleanest without one;
    # earlier tail attempts looked like a detached blob or a third leg.)

    # --- body (sitting) + light belly
    c.ellipse(512 * s, 765 * s, 215 * s, 168 * s, FUR)
    c.ellipse(512 * s, 795 * s, 138 * s, 112 * s, FUR_LIGHT)

    # --- floppy ears (behind the head so the tops tuck under it)
    c.rot_ellipse(318 * s, 420 * s, 92 * s, 195 * s, 24, FUR_DARK)
    c.rot_ellipse(318 * s, 430 * s, 55 * s, 140 * s, 24, FUR_LIGHT)
    c.rot_ellipse(706 * s, 420 * s, 92 * s, 195 * s, -24, FUR_DARK)
    c.rot_ellipse(706 * s, 430 * s, 55 * s, 140 * s, -24, FUR_LIGHT)

    # --- head
    c.circle(512 * s, 440 * s, 235 * s, FUR)

    # --- hair tuft on top of the head
    c.polygon([P(470, 225), P(492, 180), P(512, 222)], FUR_DARK)
    c.polygon([P(505, 222), P(528, 172), P(545, 220)], FUR_DARK)
    c.polygon([P(540, 220), P(565, 182), P(580, 226)], FUR_DARK)

    # --- little red bow on the left ear-top (originality touch)
    bx, by = 330 * s, 240 * s
    c.polygon([(bx, by), (bx - 48 * s, by - 30 * s), (bx - 48 * s, by + 30 * s)], BOW)
    c.polygon([(bx, by), (bx + 48 * s, by - 30 * s), (bx + 48 * s, by + 30 * s)], BOW)
    c.circle(bx, by, 15 * s, BOW_DARK)
    c.circle(bx - 4 * s, by - 4 * s, 5 * s, WHITE, alpha=0.7)

    # --- tan patch over the right eye (character spot)
    c.rot_ellipse(622 * s, 415 * s, 82 * s, 76 * s, -14, FUR_DARK)

    # --- muzzle (cream) + chin
    c.ellipse(512 * s, 552 * s, 132 * s, 62 * s, MUZZLE)
    c.ellipse(512 * s, 580 * s, 62 * s, 38 * s, MUZZLE)

    # --- blush cheeks
    c.ellipse(338 * s, 540 * s, 44 * s, 26 * s, BLUSH, alpha=0.45)
    c.ellipse(686 * s, 540 * s, 44 * s, 26 * s, BLUSH, alpha=0.45)

    # --- eyes: big, round, glossy (dark ring, dark eye, two highlights)
    for ex in (405, 619):
        c.circle(ex * s, 432 * s, 58 * s, OUTLINE)
        c.circle(ex * s, 432 * s, 52 * s, EYE)
        c.circle((ex - 18) * s, 414 * s, 17 * s, WHITE)
        c.circle((ex + 20) * s, 450 * s, 7 * s, WHITE, alpha=0.85)

    # --- happy raised eyebrows
    c.bezier_stamp(P(362, 352), P(405, 330), P(448, 350), 7 * s, OUTLINE)
    c.bezier_stamp(P(576, 350), P(619, 330), P(662, 352), 7 * s, OUTLINE)

    # --- nose (rounded triangle) + highlight
    c.polygon([P(480, 505), P(544, 505), P(536, 540), P(512, 554),
               P(488, 540)], NOSE)
    c.circle(512 * s, 550 * s, 11 * s, NOSE)
    c.ellipse(500 * s, 516 * s, 9 * s, 5 * s, WHITE, alpha=0.75)

    # --- mouth: little "w" smile under the nose (two separate curves,
    # a small gap at the centre so it reads as a smile, not an X)
    c.bezier_stamp(P(500, 560), P(484, 584), P(460, 596), 6 * s, NOSE)
    c.bezier_stamp(P(524, 560), P(540, 584), P(564, 596), 6 * s, NOSE)

    # --- tongue peeking out, happy and pink
    c.ellipse(512 * s, 618 * s, 36 * s, 28 * s, TONGUE)
    c.polygon([P(508, 598), P(516, 598), P(516, 642), P(508, 642)],
              TONGUE_DARK)

    # --- front paws (cream, resting at the bottom of the body)
    for px in (415, 609):
        c.ellipse(px * s, 878 * s, 76 * s, 56 * s, MUZZLE)
        c.ellipse(px * s, 872 * s, 76 * s, 50 * s, FUR_LIGHT)
        for tx in (px - 26, px + 26):
            c.polygon([P(tx - 3, 850), P(tx + 3, 850),
                       P(tx + 3, 905), P(tx - 3, 905)], OUTLINE)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")

    c = Canvas(CW, CW)
    draw(c, SS)
    pixels = c.downsample()
    size = write_png(path, W, W, pixels)

    assert size <= 1_048_576, f"entry.png too big: {size} bytes"
    print(f"wrote {path}: {W}x{W}, {size} bytes")


if __name__ == "__main__":
    main()
