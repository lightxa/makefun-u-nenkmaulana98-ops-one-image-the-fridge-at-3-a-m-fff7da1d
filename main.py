#!/usr/bin/env python3
"""The Fridge at 3 A.M. - one deterministic PNG, pure stdlib.

Inside a fridge at 3 a.m. the food throws its secret night party:
a milk carton dances, cheese wears sunglasses, eggs groove, a soda
can DJs, and a pizza slice sleeps through it all under a 3:00 clock.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def blend_px(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + c[k] * a)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            set_px(x, y, c)


def rrect(x0, y0, x1, y1, r, c):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            dx = max(x0 + r - x, 0, x - (x1 - r - 1))
            dy = max(y0 + r - y, 0, y - (y1 - r - 1))
            if dx * dx + dy * dy <= r * r:
                set_px(x, y, c)


def circle(cx, cy, r, c):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                set_px(x, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if rx and ry and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                set_px(x, y, c)


def poly(pts, c):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                set_px(x, y, c)


def line(x0, y0, x1, y1, w, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        x = int(x0 + (x1 - x0) * s / steps)
        y = int(y0 + (y1 - y0) * s / steps)
        circle(x, y, w, c)


def outline_rect(x0, y0, x1, y1, w, c):
    rect(x0, y0, x1, y0 + w, c); rect(x0, y1 - w, x1, y1, c)
    rect(x0, y0, x0 + w, y1, c); rect(x1 - w, y0, x1, y1, c)


FONT = {
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    ':': ["0", "1", "1", "0", "1", "1", "0"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'I': ["111", "010", "010", "010", "010", "010", "111"],
    'L': ["100", "100", "100", "100", "100", "100", "111"],
    'K': ["1001", "1001", "1010", "1100", "1010", "1001", "1001"],
    'Z': ["11111", "00010", "00100", "01000", "10000", "10000", "11111"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    ' ': ["000", "000", "000", "000", "000", "000", "000"],
}


def text(s, x, y, scale, c):
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT[' '])
        for row, line_s in enumerate(g):
            for col, bit in enumerate(line_s):
                if bit == '1':
                    rect(cx + col * scale, y + row * scale,
                         cx + (col + 1) * scale, y + (row + 1) * scale, c)
        cx += (len(g[0]) + 1) * scale
    return cx


def face(cx, cy, eye_dx, eye_r, ink, happy=True, look=0):
    for s in (-1, 1):
        circle(cx + s * eye_dx, cy, eye_r + 4, (255, 255, 255))
        circle(cx + s * eye_dx + look, cy + 2, eye_r, ink)
        circle(cx + s * eye_dx + look + 3, cy - 3, max(2, eye_r // 3), (255, 255, 255))
    if happy:
        for a in range(15, 166, 4):
            rad = math.radians(a)
            circle(int(cx + 26 * math.cos(rad)), int(cy + 16 + 20 * math.sin(rad)), 5, ink)
    # rosy cheeks
    ellipse(cx - eye_dx - 22, cy + 26, 14, 8, (255, 150, 160))
    ellipse(cx + eye_dx + 22, cy + 26, 14, 8, (255, 150, 160))


def star(cx, cy, r, c):
    poly([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
          (cx + r // 4, cy + r // 4), (cx, cy + r), (cx - r // 4, cy + r // 4),
          (cx - r, cy), (cx - r // 4, cy - r // 4)], c)


def note(cx, cy, c):
    ellipse(cx, cy, 16, 11, c)
    rect(cx + 12, cy - 52, cx + 18, cy, c)
    poly([(cx + 12, cy - 52), (cx + 40, cy - 40), (cx + 40, cy - 22), (cx + 18, cy - 34)], c)


INK = (28, 34, 64)
NIGHT = (13, 22, 54)
COLD = (168, 216, 240)
WARM = (255, 214, 130)


def draw():
    # night kitchen backdrop
    for y in range(H):
        t = y / H
        rect(0, y, W, y + 1, (int(10 + 18 * t), int(18 + 22 * t), int(48 + 30 * t)))
    for sx, sy, sr in [(60, 90, 12), (955, 70, 14), (40, 500, 10), (970, 470, 11),
                       (90, 900, 12), (940, 910, 13), (150, 40, 8), (880, 960, 9)]:
        star(sx, sy, sr, (255, 236, 170))
    circle(930, 130, 42, (245, 240, 205))
    circle(912, 118, 38, (16, 28, 66))  # crescent moon

    # fridge body, door swung open to the right
    rrect(120, 40, 820, 990, 36, (52, 92, 140))
    rrect(140, 60, 800, 970, 28, (188, 226, 248))
    # warm interior glow from the fridge light
    for y in range(80, 950):
        for x in range(160, 780):
            d = math.hypot(x - 470, y - 130) / 900.0
            a = max(0.0, 0.34 - d * 0.34)
            if a > 0.02:
                blend_px(x, y, WARM, a)
    circle(470, 118, 34, (255, 246, 200))
    circle(470, 118, 22, (255, 255, 235))
    # open door with bottles
    poly([(820, 70), (965, 130), (965, 930), (820, 965)], (70, 116, 166))
    poly([(838, 110), (945, 158), (945, 890), (838, 922)], (190, 224, 242))
    for i, (by, bc) in enumerate([(300, (230, 60, 60)), (560, (255, 170, 40)), (800, (90, 190, 90))]):
        poly([(848, by), (938, by - 28), (938, by - 8), (848, by + 20)], (150, 200, 225))
        rrect(880, by - 130, 918, by - 18, 12, bc)
        rect(892, by - 152, 906, by - 128, bc)
        circle(899, by - 80, 13, (255, 255, 255))
        circle(895, by - 82, 4, INK); circle(904, by - 82, 4, INK)

    # glass shelves
    for sy in (400, 650, 905):
        rect(165, sy, 775, sy + 16, (140, 195, 225))
        rect(165, sy, 775, sy + 5, (235, 250, 255))
        for x in range(185, 770, 46):
            rect(x, sy + 6, x + 22, sy + 10, (200, 232, 248))

    # clock showing 3:00, top left inside
    circle(252, 205, 72, (255, 255, 255))
    circle(252, 205, 72, (255, 255, 255))
    for a in range(0, 360, 30):
        rad = math.radians(a)
        circle(int(252 + 58 * math.sin(rad)), int(205 - 58 * math.cos(rad)), 5, INK)
    line(252, 205, 252, 158, 6, INK)          # minute hand up
    line(252, 205, 298, 205, 7, (225, 60, 70))  # hour hand at 3
    circle(252, 205, 10, INK)
    text("3:00", 190, 292, 6, INK)
    text("PARTY", 560, 96, 6, (200, 70, 110))
    for nx, ny, nc in [(660, 190, (200, 70, 160)), (725, 250, (70, 130, 220)), (610, 300, (240, 140, 40))]:
        note(nx, ny, nc)

    # ---- TOP SHELF: dancing milk carton (hero, left) ----
    # legs mid dance
    line(338, 385, 300, 400, 9, INK); line(393, 385, 436, 398, 9, INK)
    ellipse(290, 402, 22, 9, (225, 60, 70)); ellipse(446, 400, 22, 9, (225, 60, 70))
    # arms up
    line(306, 300, 248, 232, 9, INK); line(430, 300, 486, 232, 9, INK)
    circle(243, 226, 13, (255, 255, 255)); circle(492, 226, 13, (255, 255, 255))
    # carton body with gable top
    poly([(300, 392), (300, 252), (368, 196), (436, 252), (436, 392)], (255, 255, 255))
    poly([(300, 252), (368, 196), (436, 252)], (90, 170, 235))
    rect(300, 252, 436, 266, (90, 170, 235))
    rrect(320, 330, 416, 382, 10, (90, 170, 235))
    text("MILK", 334, 342, 5, (255, 255, 255))
    face(368, 292, 34, 9, INK, happy=True)
    star(470, 160, 16, (255, 200, 60)); star(500, 300, 14, (255, 200, 60))

    # ---- TOP SHELF: cheese wedge with sunglasses (right) ----
    line(560, 388, 535, 402, 8, INK); line(640, 388, 672, 400, 8, INK)
    ellipse(528, 404, 20, 8, INK); ellipse(680, 402, 20, 8, INK)
    line(655, 330, 720, 285, 8, INK); circle(726, 280, 12, (255, 205, 60))
    poly([(500, 392), (700, 392), (700, 250)], (255, 205, 60))
    poly([(500, 392), (700, 392), (700, 250)], (255, 205, 60))
    for hx, hy, hr in [(645, 340, 24), (590, 368, 16), (672, 292, 13), (555, 385, 10)]:
        circle(hx, hy, hr, (240, 175, 45))
    # sunglasses
    rrect(565, 292, 628, 330, 12, INK); rrect(636, 292, 699, 330, 12, INK)
    rect(624, 304, 640, 314, INK)
    line(580, 322, 606, 298, 5, (150, 220, 255)); line(652, 322, 678, 298, 5, (150, 220, 255))
    for a in range(20, 161, 5):  # cool grin
        rad = math.radians(a)
        circle(int(632 + 30 * math.cos(rad)), int(338 + 22 * math.sin(rad)), 5, INK)


    # ---- MIDDLE SHELF: three grooving eggs in a carton ----
    rrect(185, 598, 455, 652, 14, (196, 150, 105))
    rect(185, 598, 455, 616, (170, 124, 82))
    for i, (ex, ey, tilt) in enumerate([(238, 542, -10), (320, 524, 0), (402, 542, 10)]):
        ellipse(ex, ey, 46, 62, (255, 248, 232))
        ellipse(ex - 14, ey - 24, 14, 22, (255, 255, 255))
        face(ex, ey - 4, 18, 7, INK, happy=True, look=tilt // 5)
    line(196, 560, 162, 508, 8, INK); circle(160, 502, 11, (255, 248, 232))
    line(444, 560, 478, 508, 8, INK); circle(480, 502, 11, (255, 248, 232))
    note(205, 455, (200, 70, 160)); note(440, 448, (70, 160, 90))

    # ---- MIDDLE SHELF: soda can DJ with headphones + turntable ----
    rrect(520, 612, 755, 652, 10, INK)
    ellipse(590, 612, 52, 14, (40, 40, 55)); ellipse(590, 610, 20, 6, (225, 60, 70))
    ellipse(695, 612, 40, 11, (40, 40, 55)); ellipse(695, 610, 15, 5, (90, 170, 235))
    rrect(585, 452, 690, 615, 18, (225, 60, 70))
    rect(585, 452, 690, 478, (210, 215, 225))
    ellipse(637, 465, 26, 8, (170, 178, 195))
    rect(585, 545, 690, 578, (255, 255, 255))
    star(637, 562, 13, (225, 60, 70))
    face(637, 508, 28, 8, (255, 255, 255), happy=True)
    # headphones
    for a in range(180, 361, 4):
        rad = math.radians(a)
        circle(int(637 + 62 * math.cos(rad)), int(492 + 58 * math.sin(rad)), 8, INK)
    rrect(562, 478, 596, 532, 12, INK); rrect(678, 478, 712, 532, 12, INK)
    circle(579, 505, 10, (255, 205, 60)); circle(695, 505, 10, (255, 205, 60))
    line(600, 575, 592, 606, 8, INK); line(675, 575, 692, 606, 8, INK)
    note(500, 470, (240, 140, 40)); note(752, 455, (200, 70, 160))

    # ---- BOTTOM SHELF: carrot with leafy hair, waving ----
    line(240, 838, 205, 902, 8, INK); line(300, 838, 338, 900, 8, INK)
    ellipse(198, 905, 20, 8, INK); ellipse(346, 902, 20, 8, INK)
    line(215, 760, 155, 705, 8, (240, 130, 40)); circle(150, 700, 12, (240, 130, 40))
    poly([(205, 700), (335, 700), (270, 885)], (245, 140, 45))
    for ly in (745, 790, 832):
        wdt = int(58 * (885 - ly) / 185)
        line(270 - wdt // 2, ly, 270 - wdt // 4, ly, 5, (210, 105, 30))
        line(270 + wdt // 4, ly + 12, 270 + wdt // 2, ly + 12, 5, (210, 105, 30))
    for a, ln in [(-55, 78), (-25, 95), (0, 105), (25, 95), (55, 78)]:
        rad = math.radians(a - 90)
        line(270, 702, int(270 + ln * math.cos(rad)), int(702 + ln * math.sin(rad)), 11, (70, 185, 90))
    face(270, 738, 26, 8, INK, happy=True)

    # ---- BOTTOM SHELF: pickle jar, pickles peeking out ----
    rrect(395, 712, 525, 905, 20, (205, 240, 225))
    rrect(405, 790, 515, 895, 16, (120, 200, 130))
    rect(395, 712, 525, 740, (225, 60, 70))
    for px_, py_, tilt in [(432, 700, -18), (465, 682, 0), (498, 700, 18)]:
        ellipse(px_, py_, 24, 52, (85, 175, 85))
        for bx, by in [(-8, -24), (9, -6), (-7, 14), (8, 30)]:
            circle(px_ + bx, py_ + by, 4, (60, 140, 65))
        circle(px_ - 10, py_ - 22, 5, INK); circle(px_ + 10, py_ - 22, 5, INK)
        for a in range(20, 161, 8):
            rad = math.radians(a)
            circle(int(px_ + 12 * math.cos(rad)), int(py_ - 12 + 9 * math.sin(rad)), 3, INK)
    ellipse(460, 845, 34, 26, (255, 255, 255))
    face(460, 838, 15, 5, INK, happy=True)

    # ---- BOTTOM SHELF: pizza slice asleep through the party ----
    poly([(575, 700), (760, 760), (640, 905)], (255, 220, 140))
    line(575, 700, 760, 760, 20, (225, 160, 85))
    for cx_, cy_, cr in [(650, 770, 24), (700, 800, 19), (625, 830, 16)]:
        circle(cx_, cy_, cr, (215, 70, 70)); circle(cx_, cy_, cr - 7, (195, 55, 58))
    for dx, dy in [(610, 745), (720, 835), (665, 875)]:
        ellipse(dx, dy, 12, 7, (255, 240, 190))  # cheese drips
    # closed sleepy eyes + tiny smile
    for s in (-1, 1):
        for a in range(200, 341, 6):
            rad = math.radians(a)
            circle(int(662 + s * 30 + 15 * math.cos(rad)), int(792 + 11 * math.sin(rad)), 4, INK)
    ellipse(662, 822, 9, 12, (160, 80, 60))
    text("Z", 700, 662, 5, (70, 110, 210))
    text("Z", 732, 622, 7, (70, 110, 210))
    text("Z", 752, 566, 8, (70, 110, 210))

    # cold mist curls + sparkles over everything
    for mx, my in [(215, 430), (745, 425), (480, 675), (200, 680)]:
        for a in range(0, 300, 10):
            rad = math.radians(a)
            r = 6 + a / 14
            blend_px(int(mx + r * math.cos(rad)), int(my + r * 0.55 * math.sin(rad)),
                     (255, 255, 255), 0.5)
    for sx, sy in [(520, 180), (185, 330), (760, 330), (500, 470), (350, 680)]:
        star(sx, sy, 11, (255, 236, 170))
    # floor shadow strip
    rect(165, 921, 775, 945, (150, 195, 225))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
