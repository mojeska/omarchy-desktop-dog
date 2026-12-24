#!/usr/bin/env python3
"""Draws the dog's sprite sheet and Frames.js. Run from anywhere; needs Pillow."""
import json, math, pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 40, 34
PAD = 6  # extra room on the left, for the tail
# A Brittany: white coat, orange patches and ears, brown nose, stub tail.
OUT, COAT, LIGHT, EAR, FAR = "#3b2415", "#fbf5ea", "#ffffff", "#b4561d", "#d8ccba"
ORANGE, NOSE = "#dd7d33", "#7d4433"
INK, COLLAR, TONGUE = "#20140d", "#2f3542", "#ee8290"
FLOOR = H - 2  # last fill row; the outline goes one below


class Frame:
    def __init__(self):
        self.im = Image.new("RGBA", (W, H))
        self.d = ImageDraw.Draw(self.im)
        self.rear = Image.new("RGBA", (W+PAD, H))  # drawn behind the body
        self.behind = ImageDraw.Draw(self.rear)
        self.tag = None
        self.mouth = [35, 18]

    def outline(self):
        self.rear.paste(self.im, (PAD, 0), self.im)
        self.im = self.rear
        self.mouth = [self.mouth[0]+PAD, self.mouth[1]]
        self.tag = [self.tag[0]+PAD, self.tag[1]]
        src = self.im.copy().load()
        for y in range(H):
            for x in range(W+PAD):
                if src[x, y][3]:
                    continue
                if any(0 <= x+a < W+PAD and 0 <= y+b < H and src[x+a, y+b][3]
                       for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    self.im.putpixel((x, y), (0x3b, 0x24, 0x15, 255))
        return self


def patch(f, box, colour=ORANGE):
    """Colour an ellipse, but only where there is already white coat."""
    m = Image.new("1", (W, H))
    ImageDraw.Draw(m).ellipse(box, fill=1)
    coat = tuple(bytes.fromhex(COAT[1:])) + (255,)
    for y in range(H):
        for x in range(W):
            if m.getpixel((x, y)) and f.im.getpixel((x, y)) == coat:
                f.d.point((x, y), fill=colour)


def haunch(f, box, a, b):
    """The thigh line: a darker shade of whatever coat it crosses."""
    m = Image.new("1", (W, H))
    ImageDraw.Draw(m).arc(box, a, b, fill=1)
    orange = tuple(bytes.fromhex(ORANGE[1:])) + (255,)
    for y in range(H):
        for x in range(W):
            if m.getpixel((x, y)):
                f.d.point((x, y), fill=EAR if f.im.getpixel((x, y)) == orange else FAR)


def head(f, x, y, eye="open", mouth="closed", ear=0):
    """x, y: top left of a 13x12 skull."""
    d = f.d
    d.rounded_rectangle((x, y, x+12, y+11), 4, fill=COAT)
    patch(f, (x-3, y-2, x+9, y+9))
    d.rounded_rectangle((x+8, y+6, x+16, y+11), 2, fill=LIGHT)
    d.rectangle((x+15, y+5, x+16, y+6), fill=NOSE)
    d.point([(x+10, y+8), (x+12, y+7)], fill=ORANGE)
    if mouth == "open":
        d.rectangle((x+10, y+11, x+14, y+13), fill=INK)
        d.rectangle((x+11, y+12, x+13, y+13), fill=TONGUE)
    elif mouth == "bark":
        d.rectangle((x+10, y+9, x+15, y+11), fill=INK)
        d.rectangle((x+9, y+12, x+14, y+13), fill=LIGHT)
        d.rectangle((x+11, y+11, x+13, y+11), fill=TONGUE)
    elif mouth == "pant":
        d.line((x+10, y+9, x+15, y+9), fill=OUT)
        d.rectangle((x+11, y+10, x+13, y+13), fill=TONGUE)
    else:
        d.line((x+11, y+9, x+15, y+9), fill=OUT)
    if eye == "open":
        d.rectangle((x+7, y+4, x+8, y+6), fill=INK)
        d.point((x+8, y+4), fill="white")
    elif eye == "happy":
        d.point([(x+6, y+5), (x+7, y+4), (x+8, y+4), (x+9, y+5)], fill=INK)
    else:
        d.line((x+6, y+5, x+9, y+5), fill=INK)
    d.rounded_rectangle((x-1, y+1-ear, x+4, y+8-ear), 2, fill=EAR)
    d.point([(x-1, y+8-ear), (x+1, y+9-ear), (x+3, y+9-ear)], fill=EAR)  # wavy fringe
    d.line((x+5, y+3-ear, x+5, y+7-ear), fill=OUT)
    f.mouth = [x+15, y+11]


def collar(f, x, y, w=7):
    f.d.rectangle((x, y, x+w, y+1), fill=COLLAR)
    f.tag = [x+w-2, y+2]


def leg(f, x, top, dx=0, lift=0, far=False):
    c = FAR if far else COAT
    f.d.line((x+1, top, x+1+dx, FLOOR-lift-1), fill=c, width=3)
    f.d.rectangle((x+dx, FLOOR-lift-1, x+3+dx, FLOOR-lift), fill=FAR if far else LIGHT)
    if not far:
        f.d.point([(x-1, top+3), (x-1, top+4)], fill=c)
        f.d.point((x+1+dx, FLOOR-lift-3), fill=ORANGE)


def tail(f, x, y, pose):
    """A curved plume: orange on top, white feathering underneath, tapering to a white tip."""
    dx, dy, curl = {0: (-9, -8, 2), 1: (-10, -4, 2), 2: (-6, -11, 2), 3: (-10, 0, 2)}[pose]
    size = math.hypot(dx, dy)
    nx, ny = dy/size, -dx/size  # across the tail, on its rear, lower side
    d = f.behind
    line = []
    for i in range(31):
        t = i/30
        sag = curl*math.sin(math.pi*t)
        line.append((t, x+PAD+dx*t+nx*sag, y+dy*t+ny*sag))
    for t, cx, cy in line:
        if 0.2 < t < 0.92:  # strands of two lengths give a ragged edge
            reach = (3.6 if int(t*10) % 2 else 2.4) * math.sin(math.pi*min(1, 0.15+t*0.85))**0.5
            d.line((cx, cy, cx+nx*reach, cy+ny*reach), fill=COAT, width=2)
    for t, cx, cy in line:
        w = 1.0 + 0.6*math.sin(math.pi*t)
        d.ellipse((cx-w, cy-w, cx+w, cy+w), fill=ORANGE if t < 0.78 else LIGHT)


def stand(t=0, bob=0, legs=None, hx=21, hy=4, eye="open", mouth="closed", ear=0):
    f = Frame()
    legs = legs or [(0, 0)] * 4
    top = 23 + bob
    leg(f, 11, top, *legs[1], far=True)
    leg(f, 23, top, *legs[3], far=True)
    tail(f, 9, 18+bob, t)
    f.d.rounded_rectangle((7, 15+bob, 26, 25+bob), 4, fill=COAT)
    patch(f, (4, 12+bob, 13, 22+bob))
    patch(f, (15, 11+bob, 23, 20+bob))
    leg(f, 7, top, *legs[0])
    leg(f, 19, top, *legs[2])
    collar(f, 20, 15+bob+max(0, hy-6))
    head(f, hx, hy+bob, eye, mouth, ear)
    return f.outline()


def sit(t=0, eye="open", mouth="closed", hy=5, ear=0, scratch=None):
    f = Frame()
    d = f.d
    tail(f, 9, [28, 26][t], [1, 3][t])
    d.polygon([(19, 15), (26, 15), (26, 29), (10, 30), (10, 24)], fill=COAT)
    d.ellipse((8, 21, 20, FLOOR), fill=COAT)
    patch(f, (6, 19, 15, 28))
    patch(f, (15, 14, 21, 22))
    d.rectangle((23, 25, 25, FLOOR), fill=COAT)
    d.rectangle((23, FLOOR-1, 27, FLOOR), fill=LIGHT)
    if scratch is None:
        haunch(f, (9, 22, 19, FLOOR), 200, 350)
        d.rectangle((14, FLOOR-1, 20, FLOOR), fill=LIGHT)
    collar(f, 19, hy+11)
    head(f, 19, hy, eye, mouth, ear)
    if scratch is not None:
        d.line((14, 25, 17, 14+scratch), fill=FAR, width=3)
        d.rectangle((16, 12+scratch, 19, 13+scratch), fill=LIGHT)
    return f.outline()


def sleep(up):
    f = Frame()
    d = f.d
    d.ellipse((5, 19-up, 32, FLOOR+3), fill=COAT)
    d.rectangle((0, FLOOR+1, W, H), fill=(0, 0, 0, 0))
    patch(f, (4, 17-up, 14, 29-up))
    patch(f, (16, 15-up, 25, 25-up))
    haunch(f, (7, 21-up, 20, FLOOR+3), 190, 320)
    collar(f, 18, 29, 4)
    head(f, 20, FLOOR-11, "closed")
    d.line((6, FLOOR-1, 17, FLOOR-1), fill=FAR, width=3)
    d.rectangle((16, FLOOR-2, 18, FLOOR), fill=LIGHT)
    return f.outline()


def held(s):
    return stand(3, -1, [(s, 1), (-s, 0), (s, 0), (-s, 1)], eye="open", ear=-1)


def walk(i, **k):
    a = [(-2, 0), (0, 0), (2, 0), (0, 2)]
    b = a[2:] + a[:2]
    return stand([0, 1, 0, 2][i], [0, -1, 0, -1][i], [a[i], b[i], b[i], a[i]], **k)


def run(i):
    legs = [[(-4, 1), (-3, 2), (4, 1), (5, 2)], [(3, 1), (4, 0), (-3, 1), (-2, 0)]][i]
    return stand(i, -2 if i == 0 else 0, legs, mouth="pant", ear=[2, 0][i])


ANIMS = {
    "stand": [stand(), stand(eye="closed")],
    "wag": [stand(0), stand(1), stand(0), stand(2)],
    "sit": [sit(), sit(eye="closed")],
    "sitwag": [sit(0), sit(1)],
    "walk": [walk(i) for i in range(4)],
    "run": [run(0), run(1)],
    "sniff": [stand(0, hy=15, hx=22), stand(1, hy=16, hx=22)],
    "scratch": [sit(eye="closed", scratch=0), sit(eye="closed", scratch=3)],
    "yawn": [sit(eye="closed", mouth="open", hy=4), sit(eye="closed", mouth="open", hy=3)],
    "sleep": [sleep(0), sleep(1)],
    "held": [held(1), held(-1)],
    "bark": [stand(0), stand(2, -1, hy=3, mouth="bark", ear=1)],
    "happy": [stand(1, 0, eye="happy", mouth="pant"), stand(2, -2, eye="happy", mouth="pant", ear=1)],
}

frames = [f for a in ANIMS.values() for f in a]
W += PAD
sheet = Image.new("RGBA", (W*len(frames), H))
meta, n = {}, 0
for name, fs in ANIMS.items():
    meta[name] = [{"i": n+k, "tag": f.tag, "mouth": f.mouth} for k, f in enumerate(fs)]
    n += len(fs)
for i, f in enumerate(frames):
    sheet.paste(f.im, (i*W, 0))
(ROOT/"assets").mkdir(exist_ok=True)
sheet.save(ROOT/"assets/dog.png")


def art(name, rows, colours):
    im = Image.new("RGBA", (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                im.paste(colours[c], (x, y, x+1, y+1))
    im.save(ROOT/"assets"/name)


art("heart.png", [".##.##.", "#######", "#w#####", "#######", ".#####.", "..###..", "...#..."],
    {"#": "#e8536b", "w": "#ffd0d6"})
art("woof.png", ["..#", ".#.", "#..", "...", "###", "...", "#..", ".#.", "..#"], {"#": OUT})
art("ball.png", [".####.", "#ggwg#", "#gwgg#", "#wggw#", "#ggwg#", ".####."],
    {"#": "#5d7a1e", "g": "#c8e04a", "w": "#f7ffd8"})
(ROOT/"Frames.js").write_text(
    ".pragma library\n// Generated by tools/make_sprites.py\n"
    f"var W = {W}, H = {H}, COUNT = {len(frames)}\nvar ANIMS = {json.dumps(meta)}\n")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:  # contact sheet, for looking at
        s, cols = 5, 7
        rows = -(-len(frames)//cols)
        c = Image.new("RGBA", (cols*W*s, rows*H*s), "#7b8ba0")
        for i, f in enumerate(frames):
            im = f.im.copy()
            if f.tag:
                x, y = f.tag
                for a in (0, 1):
                    for b in (0, 1):
                        im.putpixel((x+a, min(H-1, y+b)), (80, 220, 160, 255))
            im = im.resize((W*s, H*s), 0)
            c.paste(im, (i % cols*W*s, i//cols*H*s), im)
        c.save(sys.argv[1])
