#!/usr/bin/env python3
"""Gera assets/audio/wrench_ratchet.wav: catraca de chave de boca (~1,2 s) para a desmontagem de veiculos.
Uso: python3 tools/audio/build_ratchet.py   (so biblioteca padrao; mono, 44.1 kHz, 16 bits)
"""
import math
import os
import random
import struct
import wave

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "audio", "wrench_ratchet.wav")


def click(buf, t0, gain, rng):
    """Um dente da catraca: estalo de ruido curto mais dois parciais metalicos que decaem."""
    start = int(t0 * SR)
    for i in range(int(0.07 * SR)):
        if start + i >= len(buf):
            break
        t = i / SR
        env = math.exp(-t * 70.0)
        tone = math.sin(2 * math.pi * 3100.0 * t) * 0.5 + math.sin(2 * math.pi * 1870.0 * t) * 0.35
        buf[start + i] += gain * env * (tone + rng.uniform(-1.0, 1.0) * 0.6)


def main():
    rng = random.Random(7)
    buf = [0.0] * int(1.2 * SR)
    t = 0.04
    gap = 0.16
    for k in range(9):
        click(buf, t, 0.55 + 0.25 * (k % 2), rng)
        t += gap
        gap *= 0.93
    peak = max(abs(v) for v in buf) or 1.0
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v / peak * 0.85)) * 32767)) for v in buf))


if __name__ == "__main__":
    main()
