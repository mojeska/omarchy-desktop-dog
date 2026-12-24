#!/usr/bin/env python3
"""Synthesises assets/bark.wav: two woofs, half a second apart to match the animation."""
import math, pathlib, random, struct, wave
R = 48000
random.seed(4)


def woof(length, base):
    n, out, phase = int(R*length), [], 0.0
    state = [[0.0, 0.0] for _ in range(3)]
    noise = 0.0
    for i in range(n):
        t = i/n
        pitch = base*(0.75 + 0.75*math.sin(math.pi*min(1, t*1.15))**0.8) * (1 + 0.03*random.uniform(-1, 1))
        phase = (phase + pitch/R) % 1
        noise = 0.6*noise + 0.4*random.uniform(-1, 1)
        src = (1 - 2*phase)*0.8 + noise*0.55
        opening = math.sin(math.pi*min(1, t*1.1))  # the mouth opens, then shuts
        v = 0
        for s, (f, bw, g) in zip(state, ((560+500*opening, 160, 1.0), (1290+670*opening, 240, .6), (3000, 450, .22))):
            r = math.exp(-math.pi*bw/R)
            y = src*(1-r) + 2*r*math.cos(2*math.pi*f/R)*s[0] - r*r*s[1]
            s[1], s[0] = s[0], y
            v += y*g
        out.append(v*min(1, i/(R*0.008))*(1-t)**1.3)
    return out


sound = [0.0]*int(R*0.85)
for at, length, base in ((0.0, 0.19, 415), (0.5, 0.22, 390)):
    for i, v in enumerate(woof(length, base)):
        sound[int(at*R)+i] += v
peak = max(map(abs, sound))
with wave.open(str(pathlib.Path(__file__).resolve().parent.parent/"assets/bark.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
    w.writeframes(b"".join(struct.pack("<h", int(math.tanh(1.6*v/peak)*22000)) for v in sound))
