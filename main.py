#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A wordless sight gag drawn from scratch with a tiny pure-stdlib rasterizer:
Biscuit, a huge golden guard dog in a tilted navy cap, proudly works as a
waiter-elevator at 2 a.m., holding a tray that lifts a tiny masked raccoon
straight into the cookie jar on the kitchen counter. The raccoon, cheeks
stuffed, hauls an overflowing sack while Biscuit beams at the viewer and
gives a thumbs-up, tail wagging. No words anywhere; the pride is the joke.
Writes a 1024x1024 PNG to /output/entry.png (or ./out/entry.png locally).
"""
import math, os, struct, zlib

S = 2                      # supersample factor for anti-aliasing
W = H = 1024 * S
px = bytearray(W * H * 3)

def C(hexs):
    return bytes(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK    = C("3a2418")   # warm dark-brown outline
CREAM  = C("fff3d6")
WALL   = C("2e4a6b")   # night-blue kitchen wall
WALL2  = C("27405e")
MOON   = C("ffe9a8")
WOOD   = C("b06a35")
WOOD_D = C("7c4520")
COUNTER= C("e8b877")
CABINET= C("3f7d74")
CAB_D  = C("2f5f58")
DOG    = C("f2b04e")   # golden coat
DOG_L  = C("ffd98a")
DOG_D  = C("d98a2e")
EAR    = C("b96a24")
PINK   = C("ff8fa3")
NAVY   = C("22355e")
GOLD   = C("ffc93c")
RAC    = C("9aa3ad")   # raccoon grey
RAC_L  = C("e8ecf0")
RAC_D  = C("4a4f57")
COOKIE = C("d99a4e")
CHIP   = C("5a3418")
RED    = C("e4572e")
GREEN  = C("7fb069")
WHITE  = C("ffffff")
BLACK  = C("241a12")

def span(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S, col)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    # rotated ellipse via polygon approximation, scanline filled
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(72):
        t = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append(((cx + ex * ca - ey * sa) * S, (cy + ex * sa + ey * ca) * S))
    poly_px(pts, col)

def poly(pts, col):
    poly_px([(x * S, y * S) for x, y in pts], col)

def poly_px(pts, col):
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]; x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col)

def line(x1, y1, x2, y2, w, col):
    # capsule: quad plus round caps
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    ellipse(x1, y1, w / 2, w / 2, col)
    ellipse(x2, y2, w / 2, w / 2, col)

def outline_ellipse(cx, cy, rx, ry, col, w=7, rot=0.0):
    ellipse(cx, cy, rx, ry, INK, rot)
    ellipse(cx, cy, rx - w, ry - w, col, rot)

def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = 40
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p

def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col)

def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        t = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    poly(pts, col)

def cookie(cx, cy, r, rot=0.0):
    outline_ellipse(cx, cy, r, r * 0.94, COOKIE, 5, rot)
    for dx, dy, cr in ((-0.4, -0.25, 0.16), (0.25, -0.45, 0.13),
                       (0.45, 0.2, 0.17), (-0.15, 0.35, 0.14),
                       (0.05, -0.02, 0.11), (-0.55, 0.3, 0.1)):
        ellipse(cx + dx * r, cy + dy * r, cr * r, cr * r, CHIP)

# ---------------------------------------------------------------- scene ----
def background():
    rect(0, 0, 1024, 1024, WALL)
    # subtle wall panels
    for x in range(0, 1024, 128):
        rect(x, 0, 4, 760, WALL2)
    # moonlit window, top-left: it is clearly the middle of the night
    rrect(56, 48, 252, 300, 18, INK)
    rrect(70, 62, 224, 272, 12, C("16283f"))
    ellipse(238, 138, 42, 42, MOON)
    ellipse(222, 126, 38, 38, C("16283f"))          # crescent bite
    for sx, sy, sr in ((110, 110, 5), (150, 190, 4), (105, 265, 5),
                       (255, 250, 4), (185, 300, 4), (130, 320, 3)):
        star(sx, sy, sr * 2, MOON)
    rect(176, 62, 10, 272, INK)
    rect(70, 190, 224, 10, INK)
    # sleepy wall clock showing about two, hands only, no numerals
    outline_ellipse(880, 128, 66, 66, CREAM, 8)
    for i in range(12):
        t = i * math.pi / 6
        ellipse(880 + 50 * math.cos(t), 128 + 50 * math.sin(t), 4, 4, INK)
    line(880, 128, 880, 86, 9, INK)                  # minute hand up
    line(880, 128, 912, 146, 11, RED)                # hour hand near two
    ellipse(880, 128, 8, 8, INK)
    # hanging pans, kept quiet in the back
    for hx, hr in ((430, 44), (540, 36)):
        line(hx, 0, hx, 66, 7, INK)
        outline_ellipse(hx, 66 + hr, hr, hr, C("c7ccd4"), 6)
        outline_ellipse(hx, 66 + hr, hr * 0.62, hr * 0.62, C("9aa3ad"), 4)
    # floor
    rect(0, 884, 1024, 140, WOOD_D)
    for x in range(-80, 1100, 160):
        line(x, 1024, x + 90, 884, 5, C("663a1a"))
    rect(0, 876, 1024, 10, INK)
    # rug under the "guard post"
    ellipse(330, 952, 300, 52, C("8c3b2e"))
    ellipse(330, 952, 262, 40, C("a84a38"))
    ellipse(330, 952, 210, 30, C("8c3b2e"))

def counter():
    # kitchen counter running across the right two-thirds
    rrect(430, 560, 594, 46, 14, INK)
    rrect(438, 566, 578, 34, 10, COUNTER)
    rect(452, 606, 556, 276, CABINET)
    rect(452, 606, 556, 10, CAB_D)
    for cx in (560, 748, 918):                       # cabinet doors
        rrect(cx - 78, 636, 156, 214, 12, CAB_D)
        rrect(cx - 66, 648, 132, 190, 10, CABINET)
        ellipse(cx + 48, 742, 9, 9, GOLD)
    rect(452, 868, 556, 14, INK)
    # a knocked-over mug and crumbs: the heist is already underway
    outline_ellipse(500, 548, 34, 22, RED, 5, rot=0.5)
    arc(528, 540, 18, 14, -1.2, 1.4, 7, RED)
    for cx, cy, cr in ((560, 552, 7), (600, 558, 5), (950, 554, 6),
                       (905, 560, 5), (660, 556, 4)):
        ellipse(cx, cy, cr, cr * 0.7, COOKIE)

def cookie_jar():
    # giant glass jar on the counter, lid already helpfully removed
    outline_ellipse(852, 470, 118, 96, C("bfe3ea"), 7)
    rrect(748, 372, 208, 188, 40, INK)
    rrect(756, 380, 192, 172, 34, C("cfeaf2"))
    for cx, cy, cr in ((798, 514, 34), (862, 522, 36), (912, 500, 30),
                       (820, 458, 32), (892, 452, 30), (796, 424, 26)):
        cookie(cx, cy, cr)
    line(782, 408, 770, 516, 13, WHITE)              # highlight streak
    line(928, 420, 936, 500, 9, WHITE)
    ellipse(852, 384, 104, 30, INK)                  # open mouth
    ellipse(852, 384, 92, 22, C("6b4423"))
    cookie(818, 378, 30); cookie(886, 376, 27)       # cookies at the brim
    # the lid, politely set aside on the counter
    outline_ellipse(700, 548, 56, 18, RED, 6, rot=-0.25)
    ellipse(700, 534, 14, 12, GOLD)

def heart(cx, cy, r, col):
    ellipse(cx - r * 0.45, cy - r * 0.25, r * 0.55, r * 0.55, col)
    ellipse(cx + r * 0.45, cy - r * 0.25, r * 0.55, r * 0.55, col)
    poly([(cx - r * 0.95, cy), (cx + r * 0.95, cy), (cx, cy + r * 1.15)], col)

def dog():
    # wagging tail with motion arcs: pure joy, zero vigilance
    for r in (58, 92, 126):
        arc(168, 760, r, r * 0.8, 2.5, 4.4, 9, CREAM)
    line(215, 800, 108, 690, 52, INK)
    line(215, 800, 108, 690, 38, DOG)
    ellipse(104, 684, 30, 24, DOG_L)
    # hind legs and big feet planted proudly on the rug
    for fx in (238, 428):
        outline_ellipse(fx, 852, 56, 92, DOG, 7)
        outline_ellipse(fx + (14 if fx > 300 else -14), 940, 74, 34, DOG_L, 7)
        for tx in (-34, 0, 34):
            line(fx + (14 if fx > 300 else -14) + tx, 922,
                 fx + (14 if fx > 300 else -14) + tx, 944, 6, INK)
    # round belly body
    outline_ellipse(332, 656, 158, 208, DOG, 8)
    outline_ellipse(332, 700, 104, 150, DOG_L, 5)
    # left arm: an enormous thumbs-up to the viewer
    line(206, 606, 122, 512, 64, INK)
    line(206, 606, 122, 512, 48, DOG)
    outline_ellipse(112, 492, 44, 48, DOG_L, 7)      # fist
    line(126, 462, 138, 398, 40, INK)                # thumb
    line(126, 462, 138, 398, 28, DOG_L)
    ellipse(140, 392, 17, 15, PINK)
    for i, fy in enumerate((470, 494, 518)):         # curled fingers
        arc(96, fy, 26, 15, -1.4, 1.4, 6, INK)
    # right arm stretched out as a waiter, holding the tray level
    line(452, 612, 596, 512, 62, INK)
    line(452, 612, 596, 512, 46, DOG)
    outline_ellipse(612, 500, 42, 30, DOG_L, 7, rot=-0.4)
    # floppy ears
    outline_ellipse(196, 356, 52, 116, EAR, 7, rot=0.35)
    outline_ellipse(468, 356, 52, 116, EAR, 7, rot=-0.35)
    outline_ellipse(204, 372, 28, 82, DOG_D, 4, rot=0.35)
    outline_ellipse(460, 372, 28, 82, DOG_D, 4, rot=-0.35)
    # big dopey head
    outline_ellipse(332, 348, 156, 142, DOG, 8)
    ellipse(246, 408, 34, 22, PINK)                  # blushing cheeks
    ellipse(418, 408, 34, 22, PINK)
    # blissfully closed happy eyes
    arc(262, 344, 34, 30, math.pi * 1.08, math.pi * 1.92, 11, INK)
    arc(402, 344, 34, 30, math.pi * 1.08, math.pi * 1.92, 11, INK)
    arc(262, 300, 36, 18, math.pi * 1.15, math.pi * 1.85, 8, EAR)   # brows
    arc(402, 300, 36, 18, math.pi * 1.15, math.pi * 1.85, 8, EAR)
    # cream snout, huge open grin, tongue lolling
    outline_ellipse(332, 424, 96, 72, CREAM, 6)
    outline_ellipse(332, 386, 36, 26, BLACK, 4)
    ellipse(320, 378, 12, 8, WHITE)
    poly([(268, 436), (396, 436), (376, 492), (288, 492)], INK)
    outline_ellipse(332, 492, 34, 44, PINK, 6)       # tongue
    line(332, 466, 332, 516, 6, C("e56b82"))
    outline_ellipse(286, 442, 16, 20, WHITE, 4)      # one goofy fang
    # tilted guard cap, star badge, not a scrap of lettering
    poly([(238, 268), (262, 178), (330, 150), (404, 176), (430, 262),
          (372, 238), (292, 240)], INK)
    poly([(250, 262), (272, 190), (330, 164), (394, 188), (416, 256),
          (368, 230), (296, 232)], NAVY)
    outline_ellipse(414, 262, 74, 20, NAVY, 6, rot=0.18)   # brim, askew
    star(332, 206, 26, GOLD)
    # red collar with badge and the house keys he was trusted with
    arc(332, 470, 118, 66, 0.25, math.pi - 0.25, 30, RED)
    arc(332, 470, 118, 66, 0.25, math.pi - 0.25, 30, RED)
    outline_ellipse(332, 540, 27, 27, GOLD, 5)
    star(332, 540, 17, C("b8860b"))
    line(392, 522, 392, 566, 8, GOLD)                # dangling key
    outline_ellipse(392, 580, 15, 15, GOLD, 5)
    line(392, 594, 392, 624, 9, GOLD)
    line(392, 612, 410, 612, 8, GOLD)
    line(392, 624, 408, 624, 8, GOLD)
    # pride sparkles and a heart for his new best friend
    for sx, sy, sr in ((128, 250, 20), (540, 240, 16), (500, 140, 13),
                       (96, 380, 13)):
        star(sx, sy, sr, GOLD)
    heart(548, 330, 26, PINK)

def raccoon_and_tray():
    # silver waiter tray the dog is holding up like an elevator
    outline_ellipse(648, 478, 168, 30, C("c7ccd4"), 6)
    ellipse(648, 472, 150, 20, C("e8ecf0"))
    # the dog's paw, flat under the tray like a proud waiter's
    line(560, 540, 640, 502, 52, INK)
    line(560, 540, 640, 502, 38, DOG)
    outline_ellipse(652, 498, 46, 24, DOG_L, 6, rot=-0.15)
    # bulging loot sack hanging off the tray's edge, cookies spilling out
    outline_ellipse(512, 566, 66, 76, C("a9743f"), 7)
    outline_ellipse(512, 598, 48, 46, C("bf8850"), 4)
    poly([(496, 486), (560, 486), (542, 448), (514, 448)], INK)
    poly([(504, 482), (552, 482), (538, 454), (518, 454)], C("a9743f"))
    line(500, 492, 556, 492, 10, RED)                # tied with string
    cookie(500, 452, 26); cookie(556, 446, 23)
    poly([(528, 430), (578, 462), (528, 470)], GOLD) # cheese wedge
    poly([(528, 430), (578, 462), (528, 470)], GOLD)
    for hx, hy in ((540, 452), (554, 458)):
        ellipse(hx, hy, 6, 6, C("d99a2e"))
    cookie(452, 640, 24); cookie(486, 700, 20)       # escapees mid-fall
    # striped tail curling smugly behind
    line(612, 430, 516, 398, 46, INK)
    line(612, 430, 516, 398, 34, RAC)
    for tx, ty in ((578, 418), (544, 406), (516, 398)):
        line(tx, ty - 16, tx - 6, ty + 16, 13, RAC_D)
    ellipse(508, 396, 20, 18, RAC_D)
    # chubby body sitting on the tray
    outline_ellipse(656, 402, 66, 74, RAC, 7)
    outline_ellipse(656, 424, 42, 50, RAC_L, 4)
    outline_ellipse(612, 470, 34, 18, RAC_D, 5)      # feet on the tray
    outline_ellipse(702, 470, 34, 18, RAC_D, 5)
    # sausage links draped over one shoulder like a champion's sash
    for i, (sx, sy) in enumerate(((612, 356), (598, 392), (600, 428))):
        outline_ellipse(sx, sy, 20, 30, C("b5522f"), 5, rot=0.3)
    # left paw gripping the sack's neck
    line(606, 398, 548, 456, 34, INK)
    line(606, 398, 548, 456, 24, RAC)
    outline_ellipse(542, 462, 20, 17, RAC_D, 5)
    # right arm plunged deep into the cookie jar
    line(706, 378, 806, 372, 36, INK)
    line(706, 378, 806, 372, 25, RAC)
    outline_ellipse(820, 374, 24, 20, RAC_D, 5)
    cookie(842, 352, 26)                             # the prize, emerging
    # ears
    poly([(600, 292), (592, 238), (640, 264)], INK)
    poly([(606, 286), (602, 252), (632, 268)], RAC)
    poly([(712, 292), (720, 238), (672, 264)], INK)
    poly([(706, 286), (710, 252), (680, 268)], RAC)
    ellipse(612, 268, 10, 14, PINK)
    ellipse(700, 268, 10, 14, PINK)
    # head with bandit mask and stuffed cheeks
    outline_ellipse(656, 318, 72, 62, RAC, 7)
    outline_ellipse(596, 352, 26, 22, RAC_L, 4)       # cheek pouches, full
    outline_ellipse(716, 352, 26, 22, RAC_L, 4)
    poly([(588, 300), (724, 300), (718, 340), (656, 352), (594, 340)], RAC_D)
    # smug half-lidded eyes, glancing at the viewer
    for ex in (626, 686):
        ellipse(ex, 322, 15, 13, WHITE)
        ellipse(ex + 4, 324, 7, 8, BLACK)
        ellipse(ex + 6, 320, 3, 3, WHITE)
        arc(ex, 316, 17, 12, math.pi * 1.05, math.pi * 1.95, 7, RAC_D)
    outline_ellipse(656, 352, 40, 28, RAC_L, 4)       # muzzle
    outline_ellipse(656, 340, 13, 10, BLACK, 3)
    arc(640, 356, 17, 13, 0.15, math.pi * 0.85, 6, INK)   # lopsided smirk
    ellipse(676, 366, 5, 4, COOKIE)                   # crumbs on the chin
    ellipse(640, 372, 4, 3, COOKIE)
    for sx, sy, sr in ((760, 250, 15), (576, 210, 12)):
        star(sx, sy, sr, GOLD)

def save_png(path):
    # box-downsample the supersampled buffer to 1024x1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3; r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j]     = (px[i0] + px[i0+3] + px[i1] + px[i1+3]) // 4
            out[j + 1] = (px[i0+1] + px[i0+4] + px[i1+1] + px[i1+4]) // 4
            out[j + 2] = (px[i0+2] + px[i0+5] + px[i1+2] + px[i1+5]) // 4
    raw = b"".join(b"\x00" + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    background()
    counter()
    cookie_jar()
    dog()
    raccoon_and_tray()
    target = "/output/entry.png" if os.path.isdir("/output") else "out/entry.png"
    size = save_png(target)
    print(f"wrote {target}: 1024x1024 PNG, {size} bytes")

if __name__ == "__main__":
    main()
