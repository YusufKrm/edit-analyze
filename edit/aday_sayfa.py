import sys, json
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

video, spec, out = sys.argv[1], sys.argv[2], sys.argv[3]
cands = json.load(open(spec, encoding="utf-8"))
cap = cv2.VideoCapture(video)
W = 300
font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
rows = []
for name, times in cands.items():
    tiles = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            fr = np.zeros((169, W, 3), np.uint8)
        fr = cv2.resize(fr, (W, int(fr.shape[0] * W / fr.shape[1])))
        im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 120, 20], fill=(0, 0, 0))
        d.text((3, 1), f"{name} {t:.1f}", font=font, fill=(255, 255, 0))
        tiles.append(im)
    row = Image.new("RGB", (sum(i.width for i in tiles) + 2 * len(tiles), tiles[0].height))
    x = 0
    for i in tiles:
        row.paste(i, (x, 0)); x += i.width + 2
    rows.append(row)
H = sum(r.height + 2 for r in rows)
sheet = Image.new("RGB", (max(r.width for r in rows), H))
y = 0
for r in rows:
    sheet.paste(r, (0, y)); y += r.height + 2
sheet.save(out, quality=88)
print(out, sheet.size)
