"""On-screen pictures for the growth-plan lines (Tal approved 19/12/2026): overlays/<code>.png for every code in captions.json "lines",
same style as make_overlays.py (Iowan Old Style 70, centred near the top). Never overwrites an existing picture.
usage (Mac, Pillow): /usr/bin/python3 make_line_overlays.py"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
here = os.path.dirname(os.path.abspath(__file__))
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Iowan Old Style.ttc', 70, index=0)
W, H, CY = 1080, 1920, 470
for code, text in json.load(open(os.path.join(here, 'captions.json')))['lines'].items():
    p = os.path.join(here, 'overlays', f'{code}.png')
    if os.path.exists(p): continue
    words = text.split(); rows = [text]
    if font.getlength(text) > 860:   # the split into 2 or 3 rows with the most even widths
        best = None
        for k in range(1, len(words)):
            r = [' '.join(words[:k]), ' '.join(words[k:])]
            if max(font.getlength(x) for x in r) <= 860 and (best is None or max(font.getlength(x) for x in r) < max(font.getlength(x) for x in best)): best = r
        if best is None:
            for a in range(1, len(words)):
                for b in range(a + 1, len(words)):
                    r = [' '.join(words[:a]), ' '.join(words[a:b]), ' '.join(words[b:])]
                    if max(font.getlength(x) for x in r) <= 860 and (best is None or max(font.getlength(x) for x in r) < max(font.getlength(x) for x in best)): best = r
        rows = best
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d, ds = ImageDraw.Draw(img), ImageDraw.Draw(sh)
    lh = 92; y0 = CY - lh * len(rows) // 2
    for k, row in enumerate(rows):
        w = d.textlength(row, font=font); x, y = (W - w) / 2, y0 + k * lh
        ds.text((x, y + 3), row, font=font, fill=(0, 10, 25, 230)); d.text((x, y), row, font=font, fill=(232, 245, 252, 255))
    Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), img).save(p); print(code, rows)
