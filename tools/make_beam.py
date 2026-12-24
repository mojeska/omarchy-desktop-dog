#!/usr/bin/env python3
"""Makes assets/beam-out.wav and beam-in.wav: an original 8-bit shimmer. Standard library only."""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 44100
LENGTH = 1.7  # as long as the picture takes
SCALE = [0, 2, 4, 7, 9]  # pentatonic, so any two notes sound well together


def pulse(phase, duty):
    return (1 if phase % 1 < duty else -1) - (2 * duty - 1)


def shimmer(rising):
    rng = random.Random(1701)
    total = int(RATE * LENGTH)
    out = [0.0] * total
    # Quick, quiet notes at random, wandering up or down two octaves.
    at = 0.0
    while at < LENGTH - 0.12:
        way = at / LENGTH if rising else 1 - at / LENGTH
        step = int(way * 10) + rng.randint(-2, 3)
        pitch = 76 + 12 * (step // 5) + SCALE[step % 5]
        freq, level = 440 * 2 ** ((pitch - 69) / 12), rng.uniform(0.5, 1)
        start = int(at * RATE)
        for i in range(min(int(0.16 * RATE), total - start)):
            t = i / RATE
            out[start + i] += level * 0.16 * pulse(freq * t, 0.25) * min(1, t / 0.002) * math.exp(-t * 26)
        at += 0.042
    # Under it, a soft two-note hum that slides the same way.
    phase = [0.0, 0.0]
    for i in range(total):
        t = i / RATE
        way = t / LENGTH if rising else 1 - t / LENGTH
        for v, base in enumerate((220, 330)):
            phase[v] += base * 2 ** (way * 0.5) * (1 + 0.006 * math.sin(2 * math.pi * 9 * t + v)) / RATE
            step = int(phase[v] % 1 * 32)
            out[i] += 0.09 * ((step if step < 16 else 31 - step) / 7.5 - 1)
        out[i] *= min(1, t / 0.15, (LENGTH - t) / 0.4)
    peak = max(map(abs, out))
    return [s / peak * 0.5 for s in out]


for name, rising in (("beam-out", False), ("beam-in", True)):
    path = Path(__file__).resolve().parent.parent / "assets" / f"{name}.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(s * 32767)) for s in shimmer(rising)))
    print(path.name, path.stat().st_size)
