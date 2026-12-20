import json, sys
from PIL import Image, ImageDraw
def ver(slug, hot, out):
    im = Image.open(f'/home/claude/oficina/img/{slug}.webp').convert('RGB'); W, H = im.size; d = ImageDraw.Draw(im)
    for k, pts in hot.items():
        for x, y in pts:
            X, Y = x / 100 * W, y / 100 * H; d.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(230, 0, 0), width=2); d.text((X + 10, Y - 6), k, fill=(0, 0, 255))
    im.thumbnail((1100, 1100)); im.save(out)
