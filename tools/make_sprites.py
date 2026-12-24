#!/usr/bin/env python3
"""Draws the dog's sprite sheet and Frames.js. Run from anywhere; needs Pillow."""
import json, math, pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 40, 34
PAD = 6  # extra room on the left, for the tail
TOP = 8  # and above, for standing on hind legs
FW, FH = W+PAD, H+TOP  # a finished frame
# A Brittany: white coat, orange patches and ears, brown nose, stub tail.
OUT, COAT, LIGHT, EAR, FAR = "#3b2415", "#fbf5ea", "#ffffff", "#b4561d", "#d8ccba"
ORANGE, NOSE = "#dd7d33", "#7d4433"
INK, COLLAR, TONGUE = "#20140d", "#2f3542", "#ee8290"
FLOOR = H - 2  # last fill row; the outline goes one below


class Frame:
    def __init__(self):
        self.im = Image.new("RGBA", (W, FH))
        self.d = ImageDraw.Draw(self.im)
        self.rear = Image.new("RGBA", (FW, FH))  # drawn behind the body
        self.behind = ImageDraw.Draw(self.rear)
        self.top = TOP  # 0 when drawn to use the full height
        self.tag = None
        self.mouth = [35, 18]

    def outline(self):
        self.rear.paste(self.im, (PAD, self.top), self.im)
        self.im = self.rear
        self.mouth = [self.mouth[0]+PAD, self.mouth[1]+self.top]
        self.tag = self.tag and [self.tag[0]+PAD, self.tag[1]+self.top]
        src = self.im.copy().load()
        for y in range(FH):
            for x in range(FW):
                if src[x, y][3]:
                    continue
                if any(0 <= x+a < FW and 0 <= y+b < FH and src[x+a, y+b][3]
                       for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    self.im.putpixel((x, y), (0x3b, 0x24, 0x15, 255))
        return self

    def flipped(self, upside_down=False):
        """A finished frame, mirrored or laid on its back."""
        x0, y0, x1, y1 = self.im.getbbox()
        if upside_down:
            part = self.im.crop((0, y0, FW, y1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            self.im = Image.new("RGBA", (FW, FH))
            self.im.paste(part, (0, FH-(y1-y0)))
            turn = lambda p, size: p and [p[0], FH-1-(p[1]-y0)-(size-1)]
        else:
            self.im = self.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            turn = lambda p, size: p and [FW-1-p[0]-(size-1), p[1]]
        self.tag, self.mouth = turn(self.tag, 2), turn(self.mouth, 1)
        return self


def patch(f, box, colour=ORANGE):
    """Colour an ellipse, but only where there is already white coat."""
    m = Image.new("1", (W, FH))
    ImageDraw.Draw(m).ellipse(box, fill=1)
    coat = tuple(bytes.fromhex(COAT[1:])) + (255,)
    for y in range(FH):
        for x in range(W):
            if m.getpixel((x, y)) and f.im.getpixel((x, y)) == coat:
                f.d.point((x, y), fill=colour)


def haunch(f, box, a, b):
    """The thigh line: a darker shade of whatever coat it crosses."""
    m = Image.new("1", (W, FH))
    ImageDraw.Draw(m).arc(box, a, b, fill=1)
    orange = tuple(bytes.fromhex(ORANGE[1:])) + (255,)
    for y in range(FH):
        for x in range(W):
            if m.getpixel((x, y)):
                f.d.point((x, y), fill=EAR if f.im.getpixel((x, y)) == orange else FAR)


def gazing(f, x, y, tilt, eye="open"):
    """A head looking up (1, 2), level (0) or down (-1). x, y as for head()."""
    d, m = f.d, -2*tilt
    d.rounded_rectangle((x, y, x+12, y+11), 4, fill=COAT)
    patch(f, (x-3, y-2, x+9, y+9))
    # The muzzle swings up or down from the cheek.
    for i in range(9):
        rise = round(m*i/6)
        d.line((x+8+i, y+6+rise+(i == 8), x+8+i, y+11+rise-(i == 8)-(2 if tilt == 2 and i < 2 else 0)), fill=LIGHT)
    end = round(m*8/6)
    d.rectangle((x+15, y+5+end, x+16, y+6+end), fill=NOSE)
    for i in range(4, 8):
        d.point((x+8+i, y+9+round(m*i/6)), fill=OUT)
    d.point((x+10, y+8+round(m*2/6)), fill=ORANGE)
    up = -1 if tilt > 0 else 1 if tilt < 0 else 0
    if eye == "open":
        d.rectangle((x+7, y+4+up, x+8, y+6+up), fill=INK)
        d.point((x+8, y+4+up+(2 if tilt < 0 else 0)), fill="white")
    else:
        d.line((x+6, y+5+up, x+9, y+5+up), fill=INK)
    ear = max(-1, -tilt)  # swings back as the nose goes up
    back = 1 if tilt == 2 else 0
    d.rounded_rectangle((x-1-back, y+1-ear, x+4-back, y+8-ear), 2, fill=EAR)
    d.point([(x-1-back, y+8-ear), (x+1-back, y+9-ear), (x+3-back, y+9-ear)], fill=EAR)
    d.line((x+5-back, y+3-ear, x+5-back, y+7-ear), fill=OUT)
    f.mouth = [x+15, y+11+end]


def head(f, x, y, eye="open", mouth="closed", ear=0, tilt=None):
    """x, y: top left of a 13x12 skull."""
    if tilt is not None:
        return gazing(f, x, y, tilt, eye)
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
    elif eye == "dead":
        d.point([(x+6, y+3), (x+8, y+3), (x+7, y+4), (x+6, y+5), (x+8, y+5)], fill=INK)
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
        line.append((t, x+PAD+dx*t+nx*sag, y+f.top+dy*t+ny*sag))
    for t, cx, cy in line:
        if 0.2 < t < 0.92:  # strands of two lengths give a ragged edge
            reach = (3.6 if int(t*10) % 2 else 2.4) * math.sin(math.pi*min(1, 0.15+t*0.85))**0.5
            d.line((cx, cy, cx+nx*reach, cy+ny*reach), fill=COAT, width=2)
    for t, cx, cy in line:
        w = 1.0 + 0.6*math.sin(math.pi*t)
        d.ellipse((cx-w, cy-w, cx+w, cy+w), fill=ORANGE if t < 0.78 else LIGHT)


def stand(t=0, bob=0, legs=None, hx=21, hy=4, eye="open", mouth="closed", ear=0, tilt=None):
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
    head(f, hx, hy+bob, eye, mouth, ear, tilt)
    return f.outline()


def sit(t=0, eye="open", mouth="closed", hy=5, ear=0, scratch=None, tilt=None):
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
    head(f, 19, hy, eye, mouth, ear, tilt)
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


def chew(gnaw):
    """Lying down, head over the bone between its paws."""
    f = Frame()
    d = f.d
    tail(f, 7, 27, 3)
    d.ellipse((5, 20, 30, FLOOR+4), fill=COAT)
    d.rectangle((0, FLOOR+1, W, H), fill=(0, 0, 0, 0))
    patch(f, (4, 18, 14, 30))
    patch(f, (15, 17, 24, 26))
    haunch(f, (7, 23, 19, FLOOR+3), 190, 320)
    d.rectangle((25, FLOOR-3, 35, FLOOR), fill=COAT)
    d.rectangle((33, FLOOR-3, 36, FLOOR), fill=LIGHT)
    collar(f, 20, 25, 4)
    head(f, 20, FLOOR-20+gnaw, "closed" if gnaw else "open", "open" if gnaw else "closed", ear=gnaw)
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


def dead(twitch):
    legs = [(-2, 3), (1, 4), (1, 3+twitch), (3, 5-twitch)]
    return stand(1, 0, legs, hx=22, hy=15, eye="dead", mouth="pant").flipped(upside_down=True)


def beg(paw):
    """Up on the hind legs, front paws pedalling."""
    f = Frame()
    f.top, d, floor = 0, f.d, FLOOR+TOP
    tail(f, 13, 34, 1)
    d.line((22, 31, 24, floor-1), fill=FAR, width=3)
    d.rectangle((23, floor-1, 27, floor), fill=FAR)
    d.line((22, 21+paw, 28, 19+2*paw), fill=FAR, width=3)
    d.polygon([(15, 14), (23, 14), (24, 30), (21, 35), (13, 35), (12, 28)], fill=COAT)
    patch(f, (8, 25, 17, 37))
    patch(f, (10, 12, 17, 23))
    d.line((16, 33, 17, floor-1), fill=COAT, width=4)
    d.rectangle((15, floor-1, 20, floor), fill=LIGHT)
    d.line((21, 22, 27, 24-2*paw), fill=COAT, width=3)
    d.rectangle((27, 23-2*paw, 28, 25-2*paw), fill=LIGHT)
    collar(f, 15, 13)
    head(f, 14, 2, mouth="pant", ear=paw)
    return f.outline()


def jump(kind):
    if kind == "crouch":
        return stand(3, 3, [(-1, 0), (0, 0), (0, 0), (1, 0)], hy=6)
    return stand(0, -1, [(-4, 3), (-3, 4), (4, 4), (5, 5)], hy=3, eye="happy", mouth="pant", ear=2)


def tuck(turn):
    """Rolled up in a ball, turned clockwise by quarter turns."""
    f = Frame()
    d, cx, cy = f.d, 20, FLOOR-12
    # Paws, an ear and the tail stick out, so it reads as a dog and not a ball.
    d.line((cx-8, cy-7, cx-12, cy-11), fill=ORANGE, width=3)
    d.rectangle((cx-13, cy-12, cx-12, cy-11), fill=LIGHT)
    for x, y in ((cx+2, cy+12), (cx-5, cy+12)):
        d.rectangle((x, y-2, x+3, y), fill=LIGHT)
    d.rectangle((cx+10, cy+6, cx+13, cy+8), fill=LIGHT)
    d.ellipse((cx-11, cy-10, cx+11, cy+10), fill=COAT)
    patch(f, (cx-13, cy-12, cx-1, cy+2))
    patch(f, (cx+1, cy-14, cx+10, cy-5))
    d.line((cx-8, cy+9, cx+1, cy+10), fill=ORANGE, width=3)
    d.rectangle((cx+1, cy+9, cx+3, cy+11), fill=LIGHT)
    d.line((cx-3, cy+3, cx+4, cy+7), fill=FAR, width=3)
    d.rectangle((cx+3, cy+6, cx+5, cy+8), fill=LIGHT)
    head(f, cx-4, cy-7, eye="closed", mouth="open", ear=2)
    box = (cx-14, cy-14, cx+15, cy+15)
    part = f.im.crop(box).rotate(-90*turn)
    f.im.paste((0, 0, 0, 0), box)
    f.im.paste(part, box[:2])
    return f.outline()


def trip():
    """Front paws gone from under it, rump in the air."""
    f = Frame()
    d = f.d
    tail(f, 9, 14, 2)
    leg(f, 10, 20, -3, 3, far=True)
    d.polygon([(7, 12), (15, 11), (28, 22), (27, 31), (20, 30), (7, 22)], fill=COAT)
    patch(f, (4, 9, 14, 20))
    patch(f, (15, 13, 25, 24))
    leg(f, 7, 20, -4, 2)
    d.line((22, 30, 32, FLOOR-1), fill=COAT, width=3)
    collar(f, 21, 27, 5)
    head(f, 22, 18, eye="closed", mouth="open", ear=3)
    return f.outline()


def look_back():
    """Head turned right round to eye its own tail."""
    f = Frame()
    tail(f, 9, 20, 2)
    leg(f, 11, 23, 2, 0, far=True)
    leg(f, 22, 23, -2, 1, far=True)
    f.d.rounded_rectangle((7, 15, 26, 25), 5, fill=COAT)
    patch(f, (4, 12, 13, 22))
    patch(f, (17, 11, 26, 20))
    leg(f, 7, 23, 1, 1)
    leg(f, 19, 23, -1, 0)
    other = Frame()
    head(other, 10, 7, mouth="open", ear=1)
    turned = other.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)  # nose now at the left
    f.im.paste(turned, (0, 0), turned)
    f.d.rectangle((19, 18, 25, 19), fill=COLLAR)
    f.tag = [21, 20]
    return f.outline()


def end_on(front):
    """Halfway through a turn: seen from the front, or from behind."""
    f = Frame()
    d = f.d
    for x in (13, 22):
        d.rectangle((x+1, 22, x+3, FLOOR), fill=FAR)
        d.rectangle((x, 24, x+3, FLOOR), fill=COAT)
        d.rectangle((x, FLOOR-1, x+3, FLOOR), fill=LIGHT)
    d.rounded_rectangle((12, 14, 26, 27), 5, fill=COAT)
    if not front:
        patch(f, (12, 12, 26, 23))
    d.rounded_rectangle((13, 4, 25, 15), 4, fill=COAT)
    patch(f, (9, 2, 17 if front else 20, 13))
    patch(f, (21 if front else 18, 2, 29, 13))
    for x in (10, 25):
        d.rounded_rectangle((x, 5, x+3, 13), 1, fill=EAR)
    if front:
        d.rounded_rectangle((15, 9, 23, 15), 2, fill=LIGHT)
        d.rectangle((18, 9, 20, 10), fill=NOSE)
        d.rectangle((17, 13, 21, 14), fill=TONGUE)
        for x in (15, 22):
            d.rectangle((x, 6, x+1, 8), fill=INK)
        d.rectangle((15, 16, 23, 17), fill=COLLAR)
        f.tag = [18, 18]
    else:
        for i, w in enumerate((1, 2, 2, 3, 3, 3, 2, 1)):
            d.rectangle((19-w, 21-i, 19+w, 21-i), fill=ORANGE if i < 5 else LIGHT)
        d.line((16, 22, 16, 18), fill=OUT)
        d.line((22, 22, 22, 18), fill=OUT)
    return f.outline()


ANIMS = {
    # Looking down, level, up and right up; then the same, blinking.
    "watchsit": [sit(eye=e, tilt=t) for e in ("open", "closed") for t in (-1, 0, 1, 2)],
    "watchstand": [stand(eye=e, tilt=t) for e in ("open", "closed") for t in (-1, 0, 1, 2)],
    "dead": [dead(0), dead(1)],
    "beg": [beg(0), beg(1)],
    "jump": [jump("crouch"), jump("air")],
    "roll": [tuck(i) for i in range(4)],
    "trip": [trip()],
    "spin": [look_back(), end_on(True), look_back().flipped(), end_on(False)],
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
    "chew": [chew(0), chew(1)],
    "held": [held(1), held(-1)],
    "bark": [stand(0), stand(2, -1, hy=3, mouth="bark", ear=1)],
    "happy": [stand(1, 0, eye="happy", mouth="pant"), stand(2, -2, eye="happy", mouth="pant", ear=1)],
}

frames = [f for a in ANIMS.values() for f in a]
sheet = Image.new("RGBA", (FW*len(frames), FH))
meta, n = {}, 0
for name, fs in ANIMS.items():
    meta[name] = [{"i": n+k, "tag": f.tag, "mouth": f.mouth} for k, f in enumerate(fs)]
    n += len(fs)
for i, f in enumerate(frames):
    sheet.paste(f.im, (i*FW, 0))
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
art("bone.png", [".oo......oo.", "owwoooooowwo", "owwwwwwwwwwo", "owwwwwwwwsso", "owsooooooswo", ".oo......oo."],
    {"o": "#6b4a35", "w": "#fff6e0", "s": "#e3d0ab"})
art("ball.png", [".####.", "#ggwg#", "#gwgg#", "#wggw#", "#ggwg#", ".####."],
    {"#": "#5d7a1e", "g": "#c8e04a", "w": "#f7ffd8"})
(ROOT/"Frames.js").write_text(
    ".pragma library\n// Generated by tools/make_sprites.py\n"
    f"var W = {FW}, H = {FH}, COUNT = {len(frames)}\nvar ANIMS = {json.dumps(meta)}\n")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:  # contact sheet, for looking at
        s, cols = 5, 7
        rows = -(-len(frames)//cols)
        c = Image.new("RGBA", (cols*FW*s, rows*FH*s), "#7b8ba0")
        for i, f in enumerate(frames):
            im = f.im.copy()
            if f.tag:
                x, y = f.tag
                for a in (0, 1):
                    for b in (0, 1):
                        im.putpixel((x+a, min(FH-1, y+b)), (80, 220, 160, 255))
            im = im.resize((FW*s, FH*s), 0)
            c.paste(im, (i % cols*FW*s, i//cols*FH*s), im)
        c.save(sys.argv[1])
