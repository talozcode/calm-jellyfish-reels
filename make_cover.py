"""Cover for one reel (Tal 28/11/2026 picked option C: the reel's own line, "random sentences, otherwise everything will be 1 minute").
Picks the moment (of 12, after the video's own line has faded) with the clearest space where the text goes and jellyfish in view,
adds a soft shade at the top and the line in Iowan Old Style, inside the 3:4 area the profile grid shows.
usage: .venv/bin/python make_cover.py VIDEO "line" OUT.jpg   (needs Pillow + numpy: the .venv in this folder)"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
F = '/System/Library/Fonts/Supplemental/Iowan Old Style.ttc'; INK = (236, 247, 253, 255)
def make(video, text, out):
    tmp = tempfile.mkdtemp(); best = None
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout or 60)
    for t in (range(7, 56, 4) if dur > 30 else range(5, 12)):   # 02/12/2026: 18 s hook reels, after the start line fades and before the end line
        p = os.path.join(tmp, f'{t}.png')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(t), '-i', video, '-frames:v', '1', '-vf', 'scale=540:960', p], check=True)
        a = np.asarray(Image.open(p).convert('L'), dtype=float)
        score = a[130:300, 90:450].mean() - 0.6 * a[300:840].mean()
        if best is None or score < best[0]: best = (score, t)
    full = os.path.join(tmp, 'full.png')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(best[1]), '-i', video, '-frames:v', '1', full], check=True)
    img = Image.open(full).convert('RGBA')
    g = np.array([[int(120 * max(0.0, min(1.0, (720 - y) / 420)))] * 1080 for y in range(1920)], dtype=np.uint8)
    sh = Image.new('RGBA', img.size, (2, 8, 20, 0)); sh.putalpha(Image.fromarray(g)); img = Image.alpha_composite(img, sh)
    f = ImageFont.truetype(F, 88, index=0); words = text.split()
    rows = [text] if f.getlength(text) <= 900 else min(([' '.join(words[:k]), ' '.join(words[k:])] for k in range(1, len(words))), key=lambda r: max(f.getlength(x) for x in r))
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0)); fg = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for layer, colour, o in ((shadow, (0, 8, 22, 200), 3), (fg, INK, 0)):
        d = ImageDraw.Draw(layer)
        for k, row in enumerate(rows): d.text(((1080 - f.getlength(row)) / 2, 320 + k * 112 + o), row, font=f, fill=colour)
    img = Image.alpha_composite(Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(10))), fg)
    img.convert('RGB').save(out, quality=90); return best[1]
if __name__ == '__main__': print('frame at', make(sys.argv[1], sys.argv[2], sys.argv[3]), 's')
