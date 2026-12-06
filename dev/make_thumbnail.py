"""Draws thumbnail.png: three mini projectors on the corner of a ship's hull, their shields
joined into one bend. Usage: python3 dev/make_thumbnail.py [output file]"""
import math, os, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE, SS = 144, 4
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "thumbnail.png")
S = SIZE * SS
u = lambda v: round(v * SS)                             # thumbnail pixels to working pixels
TILE = 13                                          # one game tile, in thumbnail pixels
CX, CY = 50, 98                                    # the point the three shields share as a centre
RADIUS = 6 * TILE

# ---------------------------------------------------------------- space
img = Image.new("RGB", (S, S), (9, 11, 20))
d = ImageDraw.Draw(img)
for y in range(S):                                 # a faint lift toward the top right
    shade = int(10 * (1 - y / S))
    d.line([0, y, S, y], fill=(9 + shade // 2, 11 + shade, 20 + shade * 2))
rng = random.Random(7)
for _ in range(70):
    x, y, b = rng.uniform(0, S), rng.uniform(0, S), rng.randint(70, 200)
    r = rng.choice((1, 1, 1, 2)) * SS / 2
    d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 30)))

# ---------------------------------------------------------------- the shield
def arc_points(radius, start=-22.5, end=112.5, steps=90):
    pts = []
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps - 90)
        pts.append((u(CX + radius * math.cos(a)), u(CY + radius * math.sin(a))))
    return pts

glow = Image.new("RGB", (S, S), (0, 0, 0))
g = ImageDraw.Draw(glow)
for depth, colour in ((16, (4, 22, 30)), (11, (8, 40, 54)), (6, (14, 66, 86))):   # the curtain, fading inward
    g.polygon(arc_points(RADIUS) + arc_points(RADIUS - depth)[::-1], fill=colour)
g.line(arc_points(RADIUS), fill=(40, 170, 215), width=u(5), joint="curve")
glow = glow.filter(ImageFilter.GaussianBlur(u(2.6)))
img = ImageChops.screen(img, glow)
core = Image.new("RGB", (S, S), (0, 0, 0))
c = ImageDraw.Draw(core)
c.line(arc_points(RADIUS), fill=(120, 225, 250), width=u(2.6), joint="curve")
core = core.filter(ImageFilter.GaussianBlur(u(0.5)))
img = ImageChops.screen(img, core)
d = ImageDraw.Draw(img)
d.line(arc_points(RADIUS), fill=(225, 252, 255), width=u(1), joint="curve")

# ---------------------------------------------------------------- the hull
left, top = -2, CY - 3 * TILE                      # the hull fills the bottom left, its corner under the projectors
right = CX + 3 * TILE
hull = [(left, top), (right - 5, top), (right, top + 5), (right, SIZE + 2), (left, SIZE + 2)]
d.polygon([(u(x), u(y)) for x, y in hull], fill=(44, 50, 64))
for i in range(-8, 12):                            # plating
    x, y = CX + i * TILE, CY + i * TILE
    if left < x < right: d.line([u(x), u(top + 1), u(x), u(SIZE)], fill=(36, 41, 53), width=u(0.6))
    if top < y < SIZE: d.line([u(left), u(y), u(right - 1), u(y)], fill=(36, 41, 53), width=u(0.6))
d.line([(u(x), u(y)) for x, y in hull[:4]], fill=(112, 124, 148), width=u(1.4), joint="curve")

# ---------------------------------------------------------------- the projectors
def projector(tx, ty, facing):
    x, y, h = CX + tx * TILE, CY + ty * TILE, TILE - 1.5
    d.rounded_rectangle([u(x - h), u(y - h), u(x + h), u(y + h)], radius=u(3), fill=(24, 27, 36))
    d.rounded_rectangle([u(x - h + 1), u(y - h + 1), u(x + h - 1), u(y + h - 1)], radius=u(2.5), fill=(86, 94, 112), outline=(150, 160, 182), width=u(0.8))
    d.ellipse([u(x - 6.5), u(y - 6.5), u(x + 6.5), u(y + 6.5)], fill=(30, 36, 48), outline=(20, 23, 30), width=u(0.8))
    a = math.radians(facing - 90)                  # the emitter sits toward the side the shield is on
    ex, ey = x + 1.6 * math.cos(a), y + 1.6 * math.sin(a)
    d.ellipse([u(ex - 4), u(ey - 4), u(ex + 4), u(ey + 4)], fill=(30, 150, 195))
    d.ellipse([u(ex - 2.4), u(ey - 2.4), u(ex + 2.4), u(ey + 2.4)], fill=(190, 248, 255))

projector(0, -2, 0)
projector(2, -2, 45)
projector(2, 0, 90)

img.resize((SIZE, SIZE), Image.LANCZOS).save(out)
