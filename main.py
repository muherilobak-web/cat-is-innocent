# The Birthday Alibi - a very innocent cat beside a very guilty cake.
# Pure-stdlib rasterizer: shapes are drawn at 2x and downsampled for
# anti-aliasing, then encoded as a PNG with zlib/struct. No text anywhere.
import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = 1024         # final image is W x W
CW = W * S       # canvas width/height

# palette
INK = (38, 50, 56)
WALL_TOP = (255, 243, 214)
WALL_BOT = (214, 240, 231)
FLOOR = (146, 205, 190)
FLOOR_DARK = (116, 182, 168)
WHITE = (255, 253, 247)
CAT_SHADE = (238, 240, 238)
GREY = (154, 168, 178)
GREY_DARK = (110, 126, 138)
PINK = (244, 114, 182)
PINK_DEEP = (219, 39, 119)
PINK_DARK = (157, 23, 77)
PINK_LIGHT = (251, 182, 216)
SPONGE = (253, 230, 170)
SPONGE_DARK = (240, 199, 110)
CREAM = (255, 248, 230)
ORANGE = (251, 146, 60)
YELLOW = (253, 224, 71)
TEAL = (45, 150, 150)
RED = (220, 38, 38)


class Canvas:
    def __init__(self):
        self.buf = bytearray(CW * CW * 3)

    def _span(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= CW:
            return
        x0 = max(0, int(x0))
        x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        buf = self.buf
        base = y * CW * 3
        r, g, b = color
        if alpha >= 1.0:
            row = bytes((r, g, b)) * (x1 - x0 + 1)
            buf[base + x0 * 3: base + (x1 + 1) * 3] = row
        else:
            ia = 1.0 - alpha
            for x in range(x0, x1 + 1):
                i = base + x * 3
                buf[i] = int(buf[i] * ia + r * alpha)
                buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
                buf[i + 2] = int(buf[i + 2] * ia + b * alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self._span(y, x0 * S, x1 * S, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, cx - dx, cx + dx, color, alpha)

    def ellipse_out(self, cx, cy, rx, ry, color, width, fill=None):
        self.ellipse(cx, cy, rx, ry, color)
        self.ellipse(cx, cy, rx - width, ry - width,
                     fill if fill is not None else WHITE)

    def polygon(self, pts, color, alpha=1.0):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, xs[i], xs[i + 1], color, alpha)

    def polygon_out(self, pts, color, width, fill):
        self.polygon(pts, fill)
        n = len(pts)
        for i in range(n):
            self.line(pts[i], pts[(i + 1) % n], width, color)

    def line(self, p1, p2, width, color, alpha=1.0):
        x1, y1 = p1
        x2, y2 = p2
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist * S / 2))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                          width / 2, width / 2, color, alpha)

    def curve(self, p0, p1, p2, width, color):
        prev = p0
        for i in range(1, 41):
            t = i / 40
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.line(prev, (x, y), width, color)
            prev = (x, y)

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color, alpha)

    def rounded_rect_out(self, x0, y0, x1, y1, r, color, width, fill):
        self.rounded_rect(x0, y0, x1, y1, r, color)
        self.rounded_rect(x0 + width, y0 + width, x1 - width, y1 - width,
                          max(2, r - width), fill)


def paw(c, cx, cy, scale, color, rim=None):
    """A paw print: one big pad plus four toe beans in an arc."""
    toes = [(-0.98, -0.55, 0.23), (-0.35, -0.86, 0.26),
            (0.35, -0.86, 0.26), (0.98, -0.55, 0.23)]
    if rim is not None:
        paw(c, cx, cy, scale * 1.14, rim)
    c.ellipse(cx, cy + 0.28 * scale, 0.72 * scale, 0.56 * scale, color)
    for tx, ty, tr in toes:
        c.ellipse(cx + tx * scale, cy + ty * scale,
                  tr * scale, tr * 1.18 * scale, color)


def draw():
    c = Canvas()

    # ---- background: warm wall, teal floor ----
    for y in range(0, 740):
        t = y / 740
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, W, y + 1, col)
    c.rect(0, 740, W, W, FLOOR)
    c.rect(0, 740, W, 752, FLOOR_DARK)
    # soft party bunting across the top (no text, just flags)
    flag_cols = [PINK, YELLOW, TEAL, ORANGE, PINK_LIGHT]
    for i in range(9):
        x = 30 + i * 118
        sag = 26 * math.sin(i / 8 * math.pi)
        c.polygon([(x, 6 + sag), (x + 78, 6 + sag + 8), (x + 39, 86 + sag)],
                  flag_cols[i % len(flag_cols)], alpha=0.85)

    # ground shadows
    c.ellipse(272, 838, 252, 42, FLOOR_DARK, alpha=0.55)
    c.ellipse(742, 912, 238, 44, FLOOR_DARK, alpha=0.55)

    # ================= CAKE (left) =================
    # plate
    c.ellipse_out(272, 818, 248, 40, INK, 7, fill=CREAM)
    c.ellipse(272, 810, 210, 30, (240, 232, 210))
    # bottom tier
    c.rounded_rect_out(72, 588, 472, 812, 34, INK, 8, PINK)
    c.rounded_rect(88, 604, 456, 700, 26, PINK_LIGHT, alpha=0.45)
    # top tier
    c.rounded_rect_out(122, 412, 422, 612, 32, INK, 8, PINK)
    # frosting cap + drips on both tiers
    for x0, x1, ytop in ((122, 422, 412), (72, 472, 588)):
        c.rounded_rect(x0 + 6, ytop + 4, x1 - 6, ytop + 52, 24, CREAM)
        for i, dx in enumerate(range(int(x0) + 34, int(x1) - 20, 52)):
            drip = 20 + (16 if i % 2 else 0)
            c.ellipse(dx, ytop + 46 + drip / 2, 17, drip / 2 + 12, CREAM)
    # sprinkles (fixed pseudo-random scatter, deterministic)
    sprinkle_cols = [TEAL, YELLOW, RED, (124, 58, 237), ORANGE, WHITE]
    seed = 1234567
    for _ in range(52):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = 96 + seed % 352
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = 640 + seed % 140
        col = sprinkle_cols[seed % len(sprinkle_cols)]
        c.line((sx, sy), (sx + 11, sy + 5), 6, col)
    for _ in range(24):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = 146 + seed % 252
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = 478 + seed % 108
        col = sprinkle_cols[seed % len(sprinkle_cols)]
        c.line((sx, sy), (sx + 12, sy + 5), 7, col)

    # THE SCOOP: a paw pressed deep into the top tier's frosting.
    # Dark rim, sponge showing inside - reads as a hole, not decoration.
    paw(c, 266, 548, 66, SPONGE, rim=PINK_DARK)
    paw(c, 266, 554, 50, SPONGE_DARK)
    paw(c, 260, 544, 45, SPONGE)
    # a frosting drip escaping from under the scoop
    c.line((300, 596), (302, 622), 13, PINK_DEEP)
    c.ellipse(302, 628, 9, 11, PINK_DEEP)

    for chx in (158, 386):
        c.curve((chx, 428), (chx + 14, 404), (chx + 30, 400), 6, (22, 101, 52))
        c.ellipse_out(chx, 440, 21, 21, INK, 5, fill=RED)
        c.ellipse(chx - 7, 432, 6, 6, CREAM)

    # candles (still lit - the crime is fresh)
    for i, cx in enumerate((190, 272, 354)):
        c.rounded_rect_out(cx - 15, 322, cx + 15, 424, 8, INK, 5, WHITE)
        for sy in range(338, 416, 26):
            c.line((cx - 13, sy), (cx + 13, sy - 12), 9,
                   TEAL if i % 2 == 0 else PINK_DEEP)
        c.ellipse(cx, 292, 21, 34, ORANGE)
        c.ellipse(cx, 300, 11, 20, YELLOW)
        c.ellipse(cx, 308, 5, 9, CREAM)

    # ================= PAW TRAIL =================
    # frosting prints leading from the cake straight to the suspect
    trail = [(452, 892, 27), (522, 938, 31), (596, 900, 34)]
    for tx, ty, ts in trail:
        paw(c, tx, ty, ts, PINK_DEEP)

    # ================= CAT (right) =================
    # tail curled neatly around the base, grey with stripes
    c.curve((918, 742), (972, 884), (820, 934), 62, INK)
    c.curve((918, 742), (972, 884), (820, 934), 46, GREY)
    c.curve((820, 934), (700, 952), (592, 928), 62, INK)
    c.curve((820, 934), (700, 952), (592, 928), 46, GREY)
    for tx, ty in ((946, 838), (920, 892), (664, 940)):
        c.line((tx - 8, ty - 20), (tx + 8, ty + 20), 13, GREY_DARK)

    # body: a plump, upright, statue-still loaf
    c.ellipse_out(748, 668, 212, 262, INK, 9, fill=WHITE)
    c.ellipse(856, 612, 46, 82, GREY)                  # grey side patch

    # ears
    c.polygon_out([(592, 300), (612, 128), (716, 222)], INK, 9, WHITE)
    c.polygon_out([(904, 300), (884, 128), (780, 222)], INK, 9, GREY)
    c.polygon([(622, 272), (634, 176), (688, 228)], PINK_LIGHT)
    c.polygon([(874, 272), (862, 176), (808, 228)], PINK_LIGHT)

    # head, chin up
    c.ellipse_out(748, 352, 196, 172, INK, 9, fill=WHITE)
    # forehead stripes
    for dx in (-46, 0, 46):
        c.line((748 + dx, 196), (748 + dx, 238), 13, GREY)

    # serene closed eyes (arched), raised innocent brows
    c.curve((614, 356), (656, 392), (700, 356), 13, INK)
    c.curve((796, 356), (838, 392), (882, 356), 13, INK)
    c.curve((622, 300), (656, 282), (692, 298), 9, GREY_DARK)
    c.curve((804, 298), (840, 282), (874, 300), 9, GREY_DARK)
    # blush
    c.ellipse(622, 432, 34, 19, PINK_LIGHT, alpha=0.85)
    c.ellipse(874, 432, 34, 19, PINK_LIGHT, alpha=0.85)
    # tiny nose + smug little mouth
    c.polygon([(730, 416), (766, 416), (748, 438)], PINK_DEEP)
    c.curve((748, 438), (734, 458), (714, 452), 8, INK)
    c.curve((748, 438), (762, 458), (782, 452), 8, INK)
    # frosting blob ON the nose, with a drip - evidence on the face
    c.ellipse(752, 414, 27, 19, PINK)
    c.ellipse(742, 406, 13, 9, PINK_LIGHT)
    c.line((770, 424), (772, 448), 11, PINK)
    c.ellipse(772, 452, 8, 10, PINK)
    # whiskers (one carries frosting)
    for (x1, y1, x2, y2) in ((660, 420, 548, 398), (662, 444, 552, 452),
                             (836, 420, 948, 398), (834, 444, 944, 452)):
        c.line((x1, y1), (x2, y2), 6, INK)
    c.ellipse(596, 446, 17, 12, PINK)
    c.ellipse(578, 452, 10, 8, PINK_DEEP)

    # front leg down, prim and proper (viewer right)
    c.line((824, 700), (824, 872), 74, INK)
    c.line((824, 700), (824, 872), 56, WHITE)
    c.ellipse_out(824, 892, 52, 34, INK, 8, fill=WHITE)
    for dx in (-20, 0, 20):
        c.line((824 + dx, 872), (824 + dx, 892), 6, GREY_DARK)

    # the guilty paw: raised toward the cake, coated in pink frosting
    c.line((684, 718), (600, 744), 88, INK)
    c.line((684, 718), (600, 744), 70, WHITE)
    c.ellipse_out(562, 750, 66, 60, INK, 8, fill=PINK)
    c.ellipse(548, 728, 30, 20, PINK_LIGHT)            # frosting sheen
    for dx, dy in ((-34, -30), (-4, -42), (28, -32)):  # drips off the paw
        c.line((566 + dx, 748 + dy + 44), (566 + dx, 748 + dy + 78), 15, PINK)
        c.ellipse(566 + dx, 748 + dy + 84, 10, 13, PINK)
    paw(c, 566, 752, 34, PINK_DARK)                    # toe beans in frosting

    return c


def encode_png(c):
    # downsample 2x2 -> 1024x1024 RGB rows
    buf = c.buf
    raw = bytearray()
    row_len = CW * 3
    for y in range(W):
        raw.append(0)
        r0 = (2 * y) * row_len
        r1 = (2 * y + 1) * row_len
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png(draw()))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
