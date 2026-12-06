"""Builds thumbnail.png (144 x 144, shown in Factorio's mod list and on the mod portal)
by scaling down dev/thumbnail-source.png, the full-size artwork.

Usage: python3 dev/make_thumbnail.py [OUTPUT.png]     (needs `pip install pillow`)
"""
import os, sys
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "thumbnail.png")
Image.open(os.path.join(here, "thumbnail-source.png")).convert("RGB").resize((144, 144), Image.LANCZOS).save(out, optimize=True)
