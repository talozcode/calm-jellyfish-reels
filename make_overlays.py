"""Make the on-screen text pictures (1080x1920, transparent) that post.py lays over the first seconds of each reel.
Tal 28/11/2026 approved the first three lines ("yes, i like the lines. maybe add some few more to the rotation").
Lines 4 to 8 were added on that note and shown to Tal the same day; they come after the approved three in the rotation.
Font: Iowan Old Style, the site's title font (macOS only, so run this on the Mac; the PNGs are committed).
Needs Pillow. usage: python3 make_overlays.py"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
here = os.path.dirname(os.path.abspath(__file__))
lines = json.load(open(os.path.join(here, 'captions.json')))['overlays']
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Iowan Old Style.ttc', 70, index=0)
W, H, CY = 1080, 1920, 470          # text centred around 24% from the top: clear of Instagram's top bar and bottom caption
caps = json.load(open(os.path.join(here, 'captions.json')))
lines = [(f'{i:02d}', t) for i, t in enumerate(lines, 1)] + ([('follow', caps['follow_line'])] if caps.get('follow_line') else [])
for i, text in lines:
    words = text.split()            # one line if it fits, else the two-line split with the most even widths (no orphan words)
    if '\n' in text: rows = text.split('\n')   # a line with its own break
    elif font.getlength(text) <= 860: rows = [text]
    else: rows = min(([' '.join(words[:k]), ' '.join(words[k:])] for k in range(1, len(words))), key=lambda r: max(font.getlength(x) for x in r))
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(img), ImageDraw.Draw(shadow)
    lh = 92; y0 = CY - lh * len(rows) // 2
    for k, row in enumerate(rows):
        w = d.textlength(row, font=font); x, y = (W - w) / 2, y0 + k * lh
        ds.text((x, y + 3), row, font=font, fill=(0, 10, 25, 200))
        d.text((x, y), row, font=font, fill=(232, 245, 252, 255))
    out = Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)), img)
    out.save(os.path.join(here, 'overlays', f'{i}.png')); print(i, rows)
