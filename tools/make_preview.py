#!/usr/bin/env python3
"""Draws preview.gif and preview.png from the sprite sheet. Run after make_sprites.py."""
import json, pathlib, re
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
js = (ROOT/"Frames.js").read_text()
FW, FH = (int(re.search(rf"\b{k} = (\d+)", js)[1]) for k in "WH")
ANIMS = json.loads(js[js.index("var ANIMS = ")+12:])
sheet, heart, woof = (Image.open(ROOT/"assets"/n).convert("RGBA") for n in ("dog.png", "heart.png", "woof.png"))
CW, CH, ZOOM, GROUND = 192, 108, 5, 84


def scene(anim, k, x, up=0, extra=None):
    im = Image.new("RGBA", (CW, CH), "#24304a")
    d = ImageDraw.Draw(im)
    for sx, sy in ((18, 14), (47, 30), (83, 12), (120, 26), (156, 10), (178, 34), (66, 44), (139, 48)):
        d.point((sx, sy), fill="#8fa3cc")
    d.rectangle((0, GROUND, CW, CH), fill="#3d5a57")
    d.line((0, GROUND, CW, GROUND), fill="#5d8478")
    f = ANIMS[anim][k]
    dog = sheet.crop((f["i"]*FW, 0, (f["i"]+1)*FW, FH))
    y = GROUND+5-FH-up
    im.paste(dog, (round(x), round(y)), dog)
    if f["tag"]:
        tx, ty = round(x)+f["tag"][0], round(y)+f["tag"][1]
        d.rectangle((tx, ty, tx+1, ty+1), fill="#7fd4ff")
    if extra == "woof":
        im.paste(woof, (round(x)+FW+1, round(y)+14), woof)
    elif extra is not None:
        im.paste(heart, (round(x)+FW-10, round(y)+2-extra), heart)
    return im.convert("RGB").resize((CW*ZOOM, CH*ZOOM), 0)


out, x = [], -30.0
for i in range(18):
    x += 4.2; out.append(scene("walk", i//2 % 4, x))
for k in (0, 0, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0):
    out.append(scene("bark", k, x, extra="woof" if k else None))
for i in range(16):
    out.append(scene("beg", i//3 % 2, x))
for _ in range(2):
    out += [scene("jump", 0, x)]*2
    out += [scene("jump", 1, x, 96*t*(1-t)) for t in (.15, .32, .5, .68, .85)]
for i in range(12):
    out.append(scene("spin", i % 4, x))
for i in range(6):
    x += 7; out.append(scene("run", i % 2, x))
for i in range(2):
    x += 3; out.append(scene("trip", 0, x))
for i in range(9):
    x += 3.4*(1-i/9); out.append(scene("roll", min(8, i) % 4, x))
for i in range(14):
    out.append(scene("happy", i//2 % 2, x, extra=min(i, 9)))
out[0].save(ROOT/"preview.gif", save_all=True, append_images=out[1:], duration=90, loop=0, optimize=True)
out[-8].save(ROOT/"preview.png", optimize=True)
out_strip = out
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:  # a contact sheet, for looking at
        pick = out_strip[::6]
        c = Image.new("RGB", (4*480, -(-len(pick)//4)*270))
        for i, im in enumerate(pick):
            c.paste(im.resize((480, 270), 0), (i % 4*480, i//4*270))
        c.save(sys.argv[1])
