#!/usr/bin/env python3
"""The card's picture, 384 x 256 in 16 colours (Upic), and the scroller's strip.
The skyline is an own drawing. Used by mkassets.py."""
import random
from PIL import Image, ImageDraw, ImageFont
W, H, HOR = 384, 256, 198                       # the quay's edge
SKYRGB = (6, 8, 38)
PAL = [SKYRGB, (38, 30, 88), (8, 6, 18), (74, 52, 70), (255, 196, 84), (255, 255, 255),
       (178, 236, 145), (132, 197, 204), (134, 122, 222), (192, 129, 120), (147, 81, 182),
       SKYRGB, SKYRGB, SKYRGB, SKYRGB, (150, 112, 96)]
SKY, GLOW, DARK, BRICK, LIGHT, WHITE, FIRE, LIT = 0, 1, 2, 3, 4, 5, 11, 15    # 11-14: one for each burst
BAND, BAND_H = 222, 32                          # the scroller
LOGO = {(178, 236, 145): 6, (132, 197, 204): 7, (134, 122, 222): 8, (192, 129, 120): 9, (147, 81, 182): 10, (255, 255, 255): 5}
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
TOP = 36                                        # NTSC shows rows 36-255 only
BARS = (6, 7, 8, 10, 9, LIGHT)                  # the letters' colours, line by line
def raster(y, x):
    k, part = divmod(max(0, y - 4) * 6 / 26, 1); k = min(5, int(k))
    return BARS[min(5, k + 1)] if part > .66 and (x + y) & 1 else BARS[k]
def water(x, y):                                # the band behind the letters: the same all along
    return GLOW if y in (3, 9, 14, 20, 27) and (x + y) & 1 else DARK

def scene(ntsc=False):
    """The picture. For NTSC the logo and the Dom tower are lower, and the towers less high."""
    n = int(ntsc); down = 24 * n
    im = Image.new("P", (W, H), SKY); im.putpalette([v for c in PAL for v in c]); d = ImageDraw.Draw(im); R = random.Random(2027)
    put = lambda x, y, c: 0 <= x < W and 0 <= y < H and im.putpixel((int(x), int(y)), c)
    for y in range(90, HOR):                        # the glow over the city
        for x in range(W):
            if (y - 90) / 118 * 15 > BAYER[y & 3][x & 3] + 0.5: put(x, y, GLOW)
    for _ in range(70):
        x, y = R.randrange(W), R.randrange(150); y = TOP + y * 112 // 150 if ntsc else y; put(x, y, R.choice((WHITE, 8, 7, BRICK)))
    def poly(p, c): d.polygon(p, fill=c)
    def box(x0, y0, x1, y1, c): d.rectangle([x0, y0, x1, y1], fill=c)
    # --- far houses and churches
    x = 0
    while x < W:
        w = R.randrange(9, 19); h = R.randrange(18, 32); k = R.randrange(3)
        box(x, HOR - h, x + w, HOR, BRICK)
        if k == 0: poly([(x, HOR - h), (x + w / 2, HOR - h - 8), (x + w, HOR - h)], BRICK)
        elif k == 1: poly([(x + 2, HOR - h), (x + 4, HOR - h - 5), (x + w - 4, HOR - h - 5), (x + w - 2, HOR - h)], BRICK)
        x += w + 1
    def spire(x, w, h, s, c=BRICK):                 # a tower with a pointed roof
        box(x - w, HOR - h, x + w, HOR, c); poly([(x - w - 1, HOR - h), (x, HOR - h - s), (x + w + 1, HOR - h)], c); d.line([x, HOR - h - s - 5, x, HOR - h - s], fill=c)
    spire(34, 6, 56 - 14 * n, 34 - 12 * n); box(40, HOR - 40, 74, HOR, BRICK); poly([(40, HOR - 40), (46, HOR - 52), (70, HOR - 52), (76, HOR - 40)], BRICK)      # Jacobikerk
    k = HOR + 10 * n; box(120, k - 58, 138, HOR, BRICK); box(118, k - 60, 140, k - 57, BRICK); poly([(122, k - 60), (129, k - 68), (136, k - 60)], BRICK)  # Buurkerk
    box(138, HOR - 36, 168, HOR, BRICK); poly([(138, HOR - 36), (143, HOR - 46), (163, HOR - 46), (168, HOR - 36)], BRICK)
    spire(203, 5, 48 - 8 * n, 16); spire(219, 5, 48 - 8 * n, 24 - 6 * n); box(219, HOR - 32, 242, HOR, BRICK); poly([(222, HOR - 32), (227, HOR - 41), (240, HOR - 41), (244, HOR - 32)], BRICK)  # Nicolaikerk
    # --- the Dom church (choir and transept, apart from the tower)
    box(330, HOR - 54, 383, HOR, BRICK); poly([(326, HOR - 54), (334, HOR - 76), (383, HOR - 76), (383, HOR - 54)], BRICK)
    poly([(328, HOR - 54), (336, HOR - 80), (344, HOR - 54)], BRICK); box(328, HOR - 54, 344, HOR, BRICK)
    for bx in range(350, 384, 9): d.line([bx, HOR - 62, bx, HOR - 20], fill=DARK); poly([(bx - 1, HOR - 60), (bx, HOR - 67), (bx + 1, HOR - 60)], BRICK)
    for bx in (354, 363, 372, 381): box(bx - 1, HOR - 48, bx + 1, HOR - 26, LIGHT); put(bx, HOR - 49, LIGHT); d.line([bx, HOR - 48, bx, HOR - 26], fill=BRICK)
    box(333, HOR - 50, 339, HOR - 24, LIGHT); poly([(333, HOR - 50), (336, HOR - 56), (339, HOR - 50)], LIGHT)
    for q in (334, 336, 338): d.line([q, HOR - 53, q, HOR - 24], fill=BRICK)
    # --- the Dom tower: two square blocks and the open eight-sided lantern
    C = 288
    def stage(hw, y0, y1):
        box(C - hw, y0, C + hw, y1, BRICK); box(C - hw, y0, C - hw + 2, y1, LIT); box(C + hw - 2, y0, C + hw, y1, DARK)
        box(C - hw - 1, y0 - 2, C + hw + 1, y0, LIT)
        for q in range(C - hw - 1, C + hw + 2, 3): put(q, y0 - 3, LIT); put(q, y0 - 4, BRICK)
        for q in (C - hw - 1, C + hw + 1): d.line([q, y0 - 9, q, y0], fill=LIT)
    def arch(x, w, y0, y1, c):
        box(x - w, y0 + w, x + w, y1, c); poly([(x - w, y0 + w), (x, y0 - 1), (x + w, y0 + w)], c)
    L, M = 30 * n, 18 * n                       # how much lower: the lantern, the lower block
    stage(19, 134 + M, HOR); stage(15, 88 + L, 131 + M)
    for q in (-10, 0, 10):                          # blind arches, sound holes
        arch(C + q, 2, 142 + M, 172 + M // 2, DARK); d.line([C + q, 146 + M, C + q, 172 + M // 2], fill=BRICK)
    arch(C, 6, 182, HOR, DARK); arch(C, 4, 186, HOR, LIGHT)
    for q in (-7, 0, 7):
        arch(C + q, 2, 96 + L, 125 + M, DARK); d.line([C + q, 101 + L, C + q, 125 + M], fill=BRICK)
        for y in range(106 + L, 125 + M, 4): d.line([C + q - 2, y, C + q + 2, y], fill=BRICK)
    for q in (-10, -5, 0, 5, 10): d.line([C + q, 45 + L, C + q, 85 + L], fill=LIT if q < 0 else BRICK)     # the lantern
    for y0, y1 in ((44, 47), (82, 85), (62, 63)): box(C - 10, y0 + L, C + 10, y1 + L, LIT if y0 != 62 else BRICK)
    for a, b in ((-10, -5), (-5, 0), (0, 5), (5, 10)):
        box(C + a + 1, 66 + L, C + b - 1, 81 + L, LIGHT if a in (-5, 0) else 9); box(C + a + 1, 50 + L, C + b - 1, 61 + L, LIGHT if a in (-5, 0) else 9)
        m = C + (a + b) // 2
        for t in (49 + L, 65 + L): d.line([C + a, t, m, t - 3], fill=BRICK); d.line([m, t - 3, C + b, t], fill=BRICK)
    for q in range(-11, 12, 2): put(C + q, 43 + L, LIT); put(C + q, 42 + L, BRICK)
    for q in (-10, -5, 5, 10): d.line([C + q, 38 + L, C + q, 43 + L], fill=LIT)
    poly([(C - 9, 41 + L), (C - 5, 33 + L), (C, 22 + L), (C + 5, 33 + L), (C + 9, 41 + L)], BRICK); d.line([C - 8, 41 + L, C - 1, 25 + L], fill=LIT)
    d.line([C, 11 + L, C, 23 + L], fill=LIT); d.line([C - 2, 14 + L, C + 2, 14 + L], fill=LIT); put(C, 10 + L, LIGHT); put(C + 1, 10 + L, LIGHT)
    # --- the houses on the canal, in front
    x = -4
    while x < W:
        w = R.randrange(15, 25); h = R.randrange(20, 31); k = R.randrange(4); t = HOR - h
        if abs(x + w / 2 - C) < 22: h -= 7; t += 7
        box(x, t, x + w - 1, HOR, DARK); m = x + w // 2
        if k == 0: poly([(x, t), (m, t - 11), (x + w - 1, t)], DARK)                              # pointed
        elif k == 1:                                                                             # stepped
            for i in range(4): box(x + 2 * i + 1, t - 3 * i - 3, x + w - 2 - 2 * i, t, DARK)
        elif k == 2: box(m - 4, t - 9, m + 4, t, DARK); poly([(x + 1, t), (m - 4, t - 6), (m + 4, t - 6), (x + w - 2, t)], DARK); poly([(m - 5, t - 9), (m, t - 12), (m + 5, t - 9)], DARK)  # neck
        else: poly([(x, t), (x + 3, t - 6), (x + w - 4, t - 6), (x + w - 1, t)], DARK); box(x + 3, t - 10, x + 5, t, DARK)
        for wy in range(t + 3, HOR - 5, 8):
            for wx in range(x + 3, x + w - 4, 5):
                if R.random() < .42: box(wx, wy, wx + 1, wy + 3, LIGHT if R.random() < .75 else LIT)
        x += w
    # --- the water, the quay's wall with its cellars, a bridge
    box(0, HOR, W, H, DARK); box(0, HOR, W, HOR, LIT)
    for x in range(6, W, 16): arch(x + 3, 3, HOR + 3, HOR + 9, LIGHT if R.random() < .3 else BRICK)
    box(0, HOR + 10, W, HOR + 10, BRICK)
    for x in range(0, W + 1, 48):                   # strings of coloured lanterns over the quay
        d.line([x, HOR - 13, x, HOR], fill=LIT)
        for q in range(4, 46, 6):
            y = HOR - 13 + int(7 * (1 - ((q - 24) / 24) ** 2)); put(x + q - 3, y - 1, BRICK); put(x + q + 2, y - 1, BRICK)
            k = (6, 7, LIGHT, 9, 10, 8)[(x // 6 + q // 6) % 6]; box(x + q - 1, y, x + q, y + 1, k)
    for y in range(HOR + 11, BAND):                 # reflections: city lights, and the fireworks' own colours
        for x in range(W):
            src = im.getpixel((min(W - 1, max(0, x + R.choice((-1, 0, 0, 1)))), HOR - 2 * (y - HOR - 10)))
            if src in (LIGHT, LIT, 6, 7, 8, 9, 10) and R.random() < .5: put(x, y, src if R.random() < .5 else BRICK)
            elif (y * 5 + (x + 3 * y) // 7) % 4 == 0 and R.random() < .8: put(x, y, FIRE + (x // 19 + y // 3 * 3) % 4)
            elif (y * 7 + x // 9) % 13 == 0 and R.random() < .55: put(x, y, GLOW)
    for y in range(BAND, H):
        for x in range(W): put(x, y, water(x, y - BAND))
    d2 = Image.open("assets/idi8b-logo.png").convert("RGBA")
    for y in range(95):
        for x in range(214):
            p = d2.getpixel((x, y))
            if p[3]: put(x + 20, y + 16 + down, LOGO[p[:3]])
    return im

im, im_ntsc = scene(), scene(True)

def packed(p):                                  # byte columns, the left pixel in the low nybble
    px, w, h = p.load(), p.width, p.height
    return bytes(px[x, y] | px[x + 1, y] << 4 for x in range(0, w, 2) for y in range(h))

def strip(paragraphs, slow=False):
    """slow: for 48 MHz, a block font with dots of 2 x 2"""
    n = 2 if slow else 1
    if slow: f = ImageFont.truetype("assets/font/Jersey20-Regular.ttf", 20)
    else: f = ImageFont.truetype("assets/font/Lobster-Regular.ttf", 26)
    x, words = W, []
    for p in paragraphs:
        for wd in p.split():
            words.append((x, wd)); x += round(f.getlength(wd + " ")) * n + (0 if slow else 2)
        words.append((x + 14, "*")); x += 70
    words.pop(); w = (x + W) // 2 * 2
    o = Image.new("P", (w, BAND_H)); o.putpalette(im.getpalette()); q = o.load()
    for y in range(BAND_H):
        for i in range(w): q[i, y] = (GLOW if y in (3, 14, 27) else DARK) if slow else water(i, y)
    for x, wd in words:
        m = Image.new("L", (round(f.getlength(wd)) + 12, 48)); d = ImageDraw.Draw(m)
        if slow: d.fontmode = "1"
        d.text((4, 0), wd, font=f, fill=255); v = m.load()
        for y in range(1, 48):
            for i in range(m.width):
                if slow:
                    t = 2 * y - TOP48
                    if v[i, y] and 0 <= t < BAND_H - 1:
                        for k in range(4):
                            a, b = x // 2 * 2 + 2 * i - 8 + (k & 1), t + (k >> 1)
                            q[a, b] = WHITE if k < 2 and not v[i, y - 1] else raster(b + 1, a // 2)
                elif v[i, y] > 60 and y <= BAND_H:
                    q[x + i - 4, y - 1] = BRICK if v[i, y] < 125 else WHITE if v[i, y - 1] < 125 and v[i, y] > 150 else raster(y - 1, x + i)
    return o

TOP48 = 7                                       # rows left out above the 48 MHz letters
SMALL = {k: v.split() for k, v in {             # 5 x 7
    "I": "### .#. .#. .#. .#. .#. ###", "D": "####. #...# #...# #...# #...# #...# ####.",
    "r": ".... .... #.## ##.. #... #... #...", "e": "..... ..... .###. #...# ##### #.... .###.",
    "a": "..... ..... .###. ....# .#### #...# .####", "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.#",
    "t": ".#.. .#.. #### .#.. .#.. .#.. ..##", "n": "..... ..... ####. #...# #...# #...# #...#",
    "8": ".###. #...# #...# .###. #...# #...# .###.", "B": "####. #...# #...# ####. #...# #...# ####.",
    "i": ".# .. ## .# .# .# .#", "s": "..... ..... .#### #.... .###. ....# ####.", ".": ". . . . . . #",
    "c": "..... ..... .#### #.... #.... #.... .####", "o": "..... ..... .###. #...# #...# #...# .###."}.items()}

def picture48(ntsc=False):
    """The picture for 48 MHz, where dot 4m is two dots wide and 4m + 1 is not shown:
    thin lines kept, the web address drawn larger with lines two dots wide."""
    down = 24 * ntsc; o = (im_ntsc if ntsc else im).copy(); q = o.load(); back = {SKY: 0, GLOW: 0, DARK: 1, BRICK: 2}
    for y in range(104 + down, 116 + down):
        for x in range(50, 200):
            if q[x, y] == WHITE: q[x, y] = q[x + (1 if (x ^ 1) & 1 else 0), y - 16 if q[x, y - 16] in (SKY, GLOW) else y] if False else GLOW if (y - 90) / 118 * 15 > BAYER[y & 3][x & 3] + 0.5 else SKY
    s = "IDreamtIn8Bits.com"
    wide = sum(2 * len(SMALL[ch][0]) + 2 for ch in s) - 2
    x = (20 + 234 - wide) // 4 * 2                  # in the middle under the logo
    for ch in s:
        g = SMALL[ch]
        for y in range(7):
            for i in range(len(g[y])):
                if g[y][i] == "#":
                    for k in range(4): q[x + 2 * i + (k & 1), 102 + down + 2 * y + (k >> 1)] = WHITE
        x += 2 * len(g[0]) + 2
    for y in range(BAND):
        for x in range(0, W, 4):
            a, b = q[x, y], q[x + 1, y]
            q[x, y] = q[x + 1, y] = b if back.get(b, 3) > back.get(a, 3) and not (a == DARK and b == BRICK and y > 185) else a
    return o

def shown48(p):
    o = p.copy(); q = o.load()
    for y in range(o.height):
        for x in range(0, o.width - 1, 4): q[x + 1, y] = q[x, y]
    return o

if __name__ == "__main__":
    t = [open("assets/greeting.txt").read().split("\n")[0], "2026 was a busy year (GeoUltra), g j p y Q"]
    a, b = strip(t), strip(t, slow=True)
    for name, p, s in (("picture", im.copy(), a), ("picture48", picture48(), b), ("picture-ntsc", im_ntsc.copy(), a), ("picture48-ntsc", picture48(True), b)):
        p.paste(s.crop((W + 2, 0, 2 * W + 2, BAND_H)), (0, BAND))
        if "48" in name: p = shown48(p)
        if "ntsc" in name: p = p.crop((0, TOP, W, H))
        p.convert("RGB").resize((W * 3, p.height * 3), 0).save("build/%s.png" % name)
