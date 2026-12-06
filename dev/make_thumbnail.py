"""Draws thumbnail.png: a mini projector and its one shield segment, seen from above.
Usage: python3 dev/make_thumbnail.py [output file]"""
import math, os, sys
from PIL import Image, ImageDraw

SIZE, SS = 144, 4
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "thumbnail.png")
S = SIZE * SS
img = Image.new("RGB", (S, S), (22, 24, 30))
d = ImageDraw.Draw(img, "RGBA")
tile = S / 9                       # 9 tiles across
cx, cy = S / 2, S * 0.62           # centre of the circle the shields share
for gx in range(10):
    d.line([gx * tile, 0, gx * tile, S], fill=(34, 37, 46), width=SS)
    d.line([0, gx * tile, S, gx * tile], fill=(34, 37, 46), width=SS)
radius = 3.1 * tile
for facing in (-45, 0, 45):        # three minis round a corner, one smooth bend
    mid = math.radians(facing - 90)
    steps = [mid + math.radians(-22.5 + 45 * i / 24) for i in range(25)]
    outer = [(cx + (radius + 0.08 * tile) * math.cos(a), cy + (radius + 0.08 * tile) * math.sin(a)) for a in steps]
    inner = [(cx + (radius - 0.45 * tile) * math.cos(a), cy + (radius - 0.45 * tile) * math.sin(a)) for a in reversed(steps)]
    d.polygon(outer + inner, fill=(70, 200, 235, 120))
    d.line(outer, fill=(175, 245, 255), width=int(0.1 * tile))
for (x, y), colour in (((0, -1), (230, 120, 150)), ((1, -1), (240, 170, 90)), ((1, 0), (230, 120, 150))):
    px, py = cx + x * tile, cy + y * tile
    d.rectangle([px - tile / 2 + SS, py - tile / 2 + SS, px + tile / 2 - SS, py + tile / 2 - SS], fill=colour, outline=(250, 250, 250), width=SS)
img.resize((SIZE, SIZE), Image.LANCZOS).save(out)
