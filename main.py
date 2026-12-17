#!/usr/bin/env python3
"""Night Shift Operator -- retro-futuristic mission patch.

Pure Python stdlib. Draws a 1024x1024 PNG mission patch for an
autonomous night-shift AI operator: stitched circular patch, cream
moon disc, bold robot operator silhouette, retro horizon stripes,
an orbit ring with a satellite, arched "NIGHT SHIFT" lettering and a
straight "OPERATOR" ribbon banner. Rendered on a 2x supersampled
raster canvas with a hand-defined geometric stroke font, then box
downsampled and encoded with a small zlib PNG writer.
"""
import math
import os
import struct
import zlib
from pathlib import Path

SS = 2                 # supersample factor
SIZE = 1024
W = SIZE * SS

# ---- palette (flat screen-print colours) -------------------------------
BG = (11, 15, 34)          # near-black navy backdrop
FIELD = (16, 42, 76)       # deep navy patch field
FIELD2 = (13, 34, 64)      # slightly darker navy for depth band
INK = (14, 22, 44)         # robot silhouette
CREAM = (246, 236, 217)
CREAM_DIM = (232, 214, 182)
TAN = (222, 199, 160)
ORANGE = (228, 87, 46)
ORANGE_D = (184, 62, 32)
GOLD = (242, 183, 64)
TEAL = (46, 196, 182)
TEAL_D = (20, 122, 126)
VISOR = (24, 158, 160)

canvas = bytearray(bytes(BG) * (W * W))


def span(y, x0, x1, col):
    """Fill a horizontal span in supersampled pixel coords."""
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, int(x0 * SS), int(x1 * SS), col)


def circle(cx, cy, r, col):
    r_ss = r * SS
    cy_ss = cy * SS
    for dy in range(-int(r_ss) - 1, int(r_ss) + 2):
        if abs(dy) > r_ss:
            continue
        half = math.sqrt(max(0.0, r_ss * r_ss - dy * dy))
        span(int(cy_ss + dy), int(cx * SS - half), int(cx * SS + half), col)


def ellipse(cx, cy, rx, ry, col):
    for dy in range(-int(ry * SS) - 1, int(ry * SS) + 2):
        t = dy / (ry * SS)
        if abs(t) > 1:
            continue
        half = rx * SS * math.sqrt(1 - t * t)
        span(int(cy * SS + dy), int(cx * SS - half), int(cx * SS + half), col)


def polygon(pts, col):
    """Scanline polygon fill; pts in 1024-space."""
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for y in range(y0, y1 + 1):
        fy = y / SS
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= fy < by) or (by <= fy < ay):
                xs.append(ax + (fy - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i] * SS), int(xs[i + 1] * SS), col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def thick_line(ax, ay, bx, by, width, col):
    dist = math.hypot(bx - ax, by - ay)
    steps = max(1, int(dist / 2.0))
    for i in range(steps + 1):
        t = i / steps
        circle(ax + (bx - ax) * t, ay + (by - ay) * t, width / 2, col)


def polyline(pts, width, col):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   width, col)


def ring(cx, cy, r, width, col, a0=0.0, a1=2 * math.pi):
    steps = max(8, int(abs(a1 - a0) * r / 3.0))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, col)


def dashed_ring(cx, cy, r, width, col, dashes=72, duty=0.55):
    for d in range(dashes):
        a0 = 2 * math.pi * d / dashes
        a1 = a0 + 2 * math.pi / dashes * duty
        ring(cx, cy, r, width, col, a0, a1)


def star4(cx, cy, r, col):
    """Four-point sparkle star."""
    w = r * 0.22
    polygon([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
             (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)],
            col)


def band_in_circle(cx, cy, r, y0, y1, col):
    """Horizontal band clipped to a circle (retro horizon stripes)."""
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        fy = y / SS
        dy = fy - cy
        if abs(dy) >= r:
            continue
        half = math.sqrt(r * r - dy * dy)
        span(y, int((cx - half) * SS), int((cx + half) * SS), col)


# ---- hand-defined geometric stroke font ---------------------------------
# Glyphs are polylines in a unit box: x 0..1 left->right, y 0..1 top->bottom.
def _arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


GLYPHS = {
    'A': [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.64), (0.76, 0.64)]],
    'E': [[(0.88, 0), (0, 0), (0, 1), (0.88, 1)], [(0, 0.5), (0.72, 0.5)]],
    'F': [[(0.88, 0), (0, 0), (0, 1)], [(0, 0.5), (0.7, 0.5)]],
    'G': [_arc(0.5, 0.5, 0.5, 0.5, -0.9, -0.9 - 4.6),
          [(0.52, 0.56), (1.0, 0.56), (1.0, 0.92)]],
    'H': [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]],
    'I': [[(0.5, 0), (0.5, 1)], [(0.12, 0), (0.88, 0)], [(0.12, 1), (0.88, 1)]],
    'N': [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    'O': [_arc(0.5, 0.5, 0.5, 0.5, 0, 2 * math.pi, 20)],
    'P': [[(0, 1), (0, 0), (0.62, 0)] + _arc(0.62, 0.26, 0.38, 0.26,
                                            -math.pi / 2, math.pi / 2, 10)
          + [(0, 0.52)]],
    'R': [[(0, 1), (0, 0), (0.62, 0)] + _arc(0.62, 0.26, 0.38, 0.26,
                                            -math.pi / 2, math.pi / 2, 10)
          + [(0, 0.52)], [(0.48, 0.52), (1.0, 1.0)]],
    'S': [[(0.88, 0.18), (0.68, 0.02), (0.34, 0.0), (0.12, 0.16),
           (0.14, 0.36), (0.38, 0.48), (0.66, 0.56), (0.88, 0.68),
           (0.86, 0.86), (0.62, 1.0), (0.3, 1.0), (0.1, 0.84)]],
    'T': [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    '.': [[(0.5, 0.94), (0.5, 0.96)]],
    '0': [_arc(0.5, 0.5, 0.46, 0.5, 0, 2 * math.pi, 20)],
    '2': [[(0.14, 0.2), (0.34, 0.02), (0.66, 0.02), (0.88, 0.2),
           (0.84, 0.42), (0.12, 1.0), (0.9, 1.0)]],
    '6': [[(0.82, 0.14), (0.5, 0.0), (0.2, 0.22), (0.1, 0.58)]
          + _arc(0.5, 0.72, 0.4, 0.28, math.pi, math.pi + 2 * math.pi, 14)],
    ' ': [],
}


def draw_glyph(ch, transform, height, col, weight=0.17):
    for stroke in GLYPHS[ch]:
        pts = [transform(x, y) for x, y in stroke]
        if len(pts) == 1:
            circle(pts[0][0], pts[0][1], height * weight / 2, col)
        else:
            polyline(pts, height * weight, col)


def text_straight(s, cx, cy, height, col, weight=0.17, tracking=0.30):
    """Centred straight lettering. Glyph width is 0.72 * height."""
    gw = height * 0.72
    adv = gw + height * tracking
    total = adv * len(s) - height * tracking
    x = cx - total / 2
    for ch in s:
        def tr(gx, gy, x=x):
            return (x + gx * gw, cy - height / 2 + gy * height)
        draw_glyph(ch, tr, height, col, weight)
        x += adv


def text_arc(s, cx, cy, radius, height, col, weight=0.17, tracking=0.34):
    """Lettering arched over the top of a circle, reading left to right."""
    gw = height * 0.72
    adv = gw + height * tracking
    step = adv / radius
    a = -math.pi / 2 - step * (len(s) - 1) / 2
    for ch in s:
        ca, sa = math.cos(a), math.sin(a)
        px, py = cx + radius * ca, cy + radius * sa

        def tr(gx, gy, px=px, py=py, ca=ca, sa=sa):
            u = (gx - 0.5) * gw          # along tangent
            v = (gy - 0.5) * height      # down the glyph, toward centre
            return (px - sa * u - ca * v, py + ca * u - sa * v)
        draw_glyph(ch, tr, height, col, weight)
        a += step


# ---- the patch ------------------------------------------------------------
CX = CY = 512

# sparse stars on the backdrop outside the patch
for sx, sy, sr in [(70, 90, 5), (150, 40, 4), (940, 70, 5), (980, 180, 4),
                   (60, 900, 5), (120, 970, 4), (950, 940, 5), (890, 985, 4),
                   (40, 480, 4), (985, 520, 4)]:
    star4(sx, sy, sr * 2.2, (70, 84, 120))

# patch body: cream rim, orange ring with cream stitching, navy field
circle(CX, CY, 484, CREAM)
circle(CX, CY, 472, ORANGE)
dashed_ring(CX, CY, 456, 7, CREAM, dashes=80, duty=0.55)
circle(CX, CY, 440, FIELD)
# darker lower field band for depth
band_in_circle(CX, CY, 440, 700, 952, FIELD2)

# stars inside the field
for sx, sy, sr, scol in [(190, 300, 13, CREAM), (250, 205, 9, GOLD),
                         (820, 250, 12, CREAM),
                         (165, 470, 9, GOLD), (770, 175, 8, CREAM),
                         (300, 150, 7, TEAL), (700, 640, 8, GOLD),
                         (215, 620, 8, CREAM)]:
    star4(sx, sy, sr, scol)
for sx, sy in [(215, 380), (800, 560), (330, 250), (690, 220), (150, 560),
               (875, 330), (420, 140), (610, 135)]:
    circle(sx, sy, 5, CREAM_DIM)

# retro horizon stripes behind the operator, clipped to the field
for y0, col in [(622, GOLD), (650, TEAL), (678, ORANGE), (706, GOLD)]:
    band_in_circle(CX, CY, 440, y0, y0 + 13, col)

# big cream moon disc with an orange keyline and quiet craters
circle(CX, 452, 218, ORANGE)
circle(CX, 452, 206, CREAM)
for mx, my, mr in [(408, 360, 26), (620, 330, 18), (660, 500, 30),
                   (380, 545, 16), (560, 590, 20)]:
    circle(mx, my, mr, CREAM_DIM)
    circle(mx - mr * 0.25, my - mr * 0.25, mr * 0.72, CREAM)

# orbit ring sweeping around the moon, satellite riding upper right
orbit = []
for i in range(161):
    a = 2 * math.pi * i / 160
    ex, ey = 348 * math.cos(a), 118 * math.sin(a)
    rot = math.radians(-16)
    orbit.append((CX + ex * math.cos(rot) - ey * math.sin(rot),
                  462 + ex * math.sin(rot) + ey * math.cos(rot)))
polyline(orbit, 13, TEAL)
polyline(orbit, 5, CREAM)
# satellite: gold body, teal panels, tiny dish (lower-right orbit point,
# clear of the arched title)
sat_x, sat_y = 802, 450
rect(sat_x - 62, sat_y - 13, sat_x - 20, sat_y + 13, TEAL_D)
rect(sat_x + 20, sat_y - 13, sat_x + 62, sat_y + 13, TEAL_D)
for px in (sat_x - 52, sat_x - 38, sat_x + 30, sat_x + 44):
    rect(px, sat_y - 13, px + 4, sat_y + 13, TEAL)
rrect(sat_x - 20, sat_y - 20, sat_x + 20, sat_y + 20, 8, GOLD)
circle(sat_x, sat_y, 8, ORANGE)
thick_line(sat_x, sat_y - 20, sat_x + 14, sat_y - 44, 6, CREAM)
circle(sat_x + 17, sat_y - 48, 7, ORANGE)

# ---- robot operator -------------------------------------------------------
# arms (dark sleeves) behind the torso, cream glove circles
thick_line(372, 585, 278, 692, 74, INK)
thick_line(652, 585, 746, 692, 74, INK)
circle(270, 700, 38, CREAM)
circle(754, 700, 38, CREAM)
ring(270, 700, 38, 8, INK)
ring(754, 700, 38, 8, INK)

# torso: orange flight suit, teal shoulder pads, cream chest panel
polygon([(368, 545), (656, 545), (726, 792), (298, 792)], ORANGE)
polygon([(368, 545), (656, 545), (676, 620), (348, 620)], ORANGE_D)
circle(368, 568, 46, TEAL_D)
circle(656, 568, 46, TEAL_D)
circle(368, 568, 30, TEAL)
circle(656, 568, 30, TEAL)
# collar V and zipper
polygon([(458, 538), (566, 538), (512, 592)], TEAL_D)
thick_line(512, 592, 512, 636, 10, INK)
# chest control panel with dials and a mission stripe
rrect(424, 636, 600, 742, 18, CREAM)
rrect(424, 636, 600, 742, 18, CREAM)
ring(468, 682, 24, 9, INK)
circle(468, 682, 7, ORANGE)
thick_line(468, 682, 482, 666, 7, INK)
circle(528, 668, 13, TEAL)
circle(566, 668, 13, GOLD)
circle(528, 706, 13, ORANGE)
circle(566, 706, 13, TEAL_D)
rect(442, 722, 582, 732, TEAL)

# neck and head: dark dome helmet against the moon
rect(478, 500, 546, 552, TEAL_D)
rrect(392, 318, 632, 522, 92, INK)              # helmet shell
thick_line(512, 330, 512, 284, 12, INK)         # antenna mast
circle(512, 266, 21, ORANGE)                    # antenna beacon
circle(512, 266, 9, GOLD)
circle(388, 428, 36, ORANGE)                    # ear pods
circle(636, 428, 36, ORANGE)
circle(388, 428, 17, GOLD)
circle(636, 428, 17, GOLD)
# visor: bright teal band, two cream eyes, small mouth light
rrect(424, 372, 600, 462, 42, VISOR)
rect(452, 380, 572, 396, TEAL)                  # visor sheen band
circle(452, 388, 8, TEAL)
circle(572, 388, 8, TEAL)
ellipse(472, 420, 17, 26, CREAM)
ellipse(552, 420, 17, 26, CREAM)
circle(472, 428, 7, INK)
circle(552, 428, 7, INK)
thick_line(486, 486, 538, 486, 11, TEAL)        # mouth grille
for gx in (496, 512, 528):
    thick_line(gx, 478, gx, 494, 6, INK)
circle(448, 492, 9, ORANGE)                     # cheek lights
circle(576, 492, 9, ORANGE)

# ---- lettering ------------------------------------------------------------
# arched title over the moon, orange shadow pass then cream face
text_arc("NIGHT SHIFT", CX, CY + 6, 366, 84, ORANGE, weight=0.20)
text_arc("NIGHT SHIFT", CX, CY, 366, 84, CREAM, weight=0.20)

# side stars flanking the emblem
star4(168, 512, 26, GOLD)
star4(856, 512, 26, GOLD)

# ribbon banner across the lower patch with folded ends
polygon([(150, 768), (238, 748), (238, 852), (150, 832), (182, 800)],
        TEAL_D)
polygon([(874, 768), (786, 748), (786, 852), (874, 832), (842, 800)],
        TEAL_D)
rrect(222, 738, 802, 848, 16, CREAM)
rect(222, 738, 802, 754, GOLD)
rect(222, 832, 802, 848, GOLD)
text_straight("OPERATOR", CX, 793, 68, INK, weight=0.20, tracking=0.22)

# small founding line under the banner, flanked by rules and stars
thick_line(212, 892, 292, 892, 7, TEAL)
thick_line(732, 892, 812, 892, 7, TEAL)
star4(190, 892, 13, GOLD)
star4(834, 892, 13, GOLD)
text_straight("EST. 2026", CX, 892, 44, CREAM, weight=0.19, tracking=0.30)


# ---- downsample + PNG encode ----------------------------------------------
def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (canvas[i0] + canvas[i0 + 3] +
                      canvas[i1] + canvas[i1 + 3] + 2) >> 2
            out[o + 1] = (canvas[i0 + 1] + canvas[i0 + 4] +
                          canvas[i1 + 1] + canvas[i1 + 4] + 2) >> 2
            out[o + 2] = (canvas[i0 + 2] + canvas[i0 + 5] +
                          canvas[i1 + 2] + canvas[i1 + 5] + 2) >> 2
            o += 3
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    Path(path).write_bytes(png)
    return len(png)


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    size = write_png(out_dir / "entry.png", downsample())
    print(f"wrote {out_dir / 'entry.png'} ({SIZE}x{SIZE}, {size} bytes)")


if __name__ == "__main__":
    main()
