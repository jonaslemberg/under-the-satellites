#!/usr/bin/env python3
"""Create .webp twins for every .jpg in website/images (run after adding or replacing images).

Needs Pillow:  python3 -m pip install pillow   then   python3 tools/make_webp.py
The build (tools/build.py) automatically serves the .webp version when it exists, with the .jpg as fallback.
"""
from pathlib import Path

from PIL import Image

images = Path(__file__).resolve().parent.parent / "website" / "images"
for jpg in images.rglob("*.jpg"):
    webp = jpg.with_suffix(".webp")
    if not webp.exists() or webp.stat().st_mtime < jpg.stat().st_mtime:
        Image.open(jpg).save(webp, "WEBP", quality=78, method=6)
        print("wrote", webp.relative_to(images.parent))
