#!/usr/bin/env python3
"""contact_sheet.py out.png file1 file2 ...   Thumbnails with index labels, for eyeballing crops."""
import sys
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
cols, cell = 4, (420, 330)
rows = (len(files) + cols - 1) // cols
S = Image.new("RGB", (cols * cell[0], rows * cell[1]), "white")
d = ImageDraw.Draw(S)
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB")
    im.thumbnail((cell[0] - 10, cell[1] - 24))
    x, y = (i % cols) * cell[0] + 5, (i // cols) * cell[1] + 20
    S.paste(im, (x, y))
    d.text((x, y - 16), f"{i}: " + f.split("/")[-1][-34:], fill="red")
S.save(out)
