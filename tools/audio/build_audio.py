#!/usr/bin/env python3
"""Gera o audio do CITY HELL: uma biblioteca de gravacoes CC0 reais (tools/audio/sources,
ver LICENSES.md) com sintese so onde nao existe material real bom (vento, zumbido, UI, whoosh).

Uso: python3 tools/audio/build_audio.py
Requer ffmpeg no PATH. Saida: assets/audio/*.wav (mono, 44.1 kHz, 16 bits).
Os loops (chuva, vento e zumbido) usam filtragem circular: o fim encaixa no comeco sem clique.
Depois de gerar, rode `godot --headless --import --path .` e rode este script de novo: ele ajusta
nos .wav.import o loop (edit/loop_mode=2) e o formato PCM (compress/mode=0) que o jogo espera.
"""
import re
import subprocess
import math
import os
import random
import struct
import wave

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "audio")


def n_samples(seconds):
    return int(SR * seconds)


def noise(n, rng):
    return [rng.uniform(-1.0, 1.0) for _ in range(n)]


def lowpass(x, fc):
    a = 1.0 - math.exp(-2.0 * math.pi * fc / SR)
    y, s = [], 0.0
    for v in x:
        s += a * (v - s)
        y.append(s)
    return y


def highpass(x, fc):
    low = lowpass(x, fc)
    return [v - l for v, l in zip(x, low)]


def circular(fn, x):
    """Aplica um filtro em dois ciclos seguidos e devolve o segundo: resultado periodico."""
    n = len(x)
    return fn(x + x)[n:]


def normalize(x, peak=0.9):
    m = max(abs(v) for v in x) or 1.0
    return [v * peak / m for v in x]


def fade(x, fin=0.002, fout=0.01):
    n = len(x)
    a, b = int(SR * fin), int(SR * fout)
    for i in range(min(a, n)):
        x[i] *= i / a
    for i in range(min(b, n)):
        x[n - 1 - i] *= i / b
    return x


def write_wav(name, x):
    os.makedirs(OUT, exist_ok=True)
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in x)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)
    print("ok", name, "%.2fs" % (len(x) / SR))


def pink(x):
    """Ruido rosa aproximado: soma de passa-baixas em oitavas (menos agudo que o ruido branco)."""
    parts = [lowpass(x, fc) for fc in (60.0, 150.0, 400.0, 1000.0, 2500.0)]
    return [sum(p[i] * w for p, w in zip(parts, (1.0, 1.1, 1.3, 1.6, 2.0))) for i in range(len(x))]


SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sources")
REAL = "rubberduck/"


def load_src(name, start=0.0, length=None, pitch=1.0, lowpass_hz=None):
    """Decodifica uma fonte CC0 com o ffmpeg para mono 44.1 kHz (lista de floats). pitch muda tom e duracao."""
    filters = []
    if pitch != 1.0:
        filters.append("asetrate=%d,aresample=%d" % (int(SR * pitch), SR))
    if lowpass_hz:
        filters.append("lowpass=f=%d" % lowpass_hz)
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)]
    if length:
        cmd += ["-t", str(length)]
    cmd += ["-i", os.path.join(SRC, name), "-ac", "1", "-ar", str(SR)]
    if filters:
        cmd += ["-af", ",".join(filters)]
    cmd += ["-f", "f32le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return list(struct.unpack("<%df" % (len(raw) // 4), raw))


def crossfade_loop(x, seconds):
    """Faz o fim fundir com o comeco (potencia constante): o loop nao tem emenda."""
    n, f = len(x), int(SR * seconds)
    head, tail = x[:f], x[n - f:]
    mix = []
    for i in range(f):
        t = i / f
        mix.append(tail[i] * math.cos(t * math.pi / 2) + head[i] * math.sin(t * math.pi / 2))
    return mix + x[f:n - f]


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x))


def rain_loop():
    """Chuva real (Ylmir, CC0): 30 s com 3 s de fusao nas pontas."""
    x = load_src("rain_ylmir_3.mp3", 4.0, 33.0)
    x = crossfade_loop(x, 3.0)
    gain = 0.09 / rms(x)
    write_wav("rain_loop.wav", [v * gain for v in x])


def thunder_distant():
    """Trovao real (WuxiaScrub, CC0) filtrado para soar longe: tira a chuva e os agudos."""
    x = load_src("rain_thunder_wuxiascrub.ogg", 20.3, 22.0, lowpass_hz=450)
    write_wav("thunder_distant.wav", fade(normalize(x, 0.85), 0.01, 1.5))


STONE = {"walk": ("L1", "R1", "L2", "R2"), "run": ("L3", "R3", "L1", "R1")}


def step_hard(kind, seed):
    """Passos em pedra (Fantozzi, CC0). A corrida usa tom mais grave e volume maior."""
    run = kind == "run"
    pitch = 0.86 if run and seed > 2 else (0.94 if run else 1.0)
    x = load_src("Fantozzi-Stone%s.ogg" % STONE[kind][seed - 1], pitch=pitch)
    add_at(x, thump(70.0, 42.0, 0.1, 0.02), 0.0, 0.35)  # corpo: baque grave sob o passo, sem clique de tabua
    write_wav("step_%s_%d.wav" % (kind, seed), fade(normalize(x, 0.9 if run else 0.55), 0.001, 0.05))


def step_wood(seed):
    """Passo em piso de madeira (interiores). Fonte TinyWorlds CC0, tom variado por passo."""
    x = load_src("kdd_steps/wood0%d.ogg" % (1 + seed % 3), pitch=(1.0, 0.92, 1.08, 0.86)[seed - 1])
    write_wav("step_wood_%d.wav" % seed, fade(normalize(x, 0.6), 0.001, 0.05))


METAL_ONSETS = (0.35, 0.62, 0.95, 1.24)


def step_metal(seed):
    """Passo em metal (capo de carro, telhado de chapa). Fonte Thimras CC0, um passo recortado por arquivo."""
    x = load_src("metal_steps/metal_steps.ogg", METAL_ONSETS[seed - 1] - 0.02, 0.32)
    write_wav("step_metal_%d.wav" % seed, fade(normalize(x, 0.6), 0.001, 0.08))


def step_water(seed):
    """Pisada em poca: respingo real (Peludo, CC0) sobre um passo em pedra abafado."""
    splash = load_src("splash%d_peludo.wav" % (1 + seed % 2), 0.55, 0.7, pitch=(1.0, 1.0, 0.9, 1.12)[seed - 1])
    step = load_src("Fantozzi-Stone%s.ogg" % STONE["walk"][seed - 1], lowpass_hz=1400)
    n = max(len(splash), len(step))
    splash += [0.0] * (n - len(splash))
    step += [0.0] * (n - len(step))
    peak_a = max(abs(v) for v in splash) or 1.0
    peak_b = max(abs(v) for v in step) or 1.0
    out = [a / peak_a + 0.6 * b / peak_b for a, b in zip(splash, step)]
    write_wav("step_water_%d.wav" % seed, fade(normalize(out, 0.7), 0.001, 0.08))


def wind_loop():
    """Vento urbano grave, com rajadas lentas. Cada modulacao tem ciclos inteiros: loop sem emenda."""
    rng = random.Random(41)
    seconds = 8.0
    n = n_samples(seconds)
    body = circular(lambda s: lowpass(highpass(pink(s), 70.0), 450.0), noise(n, rng))
    whistle = circular(lambda s: lowpass(highpass(s, 500.0), 1100.0), noise(n, rng))
    out = []
    for i in range(n):
        t = i / SR
        gust = 0.55 + 0.25 * math.sin(2 * math.pi * 2 * t / seconds + 0.7) + 0.2 * math.sin(2 * math.pi * 5 * t / seconds + 2.1)
        air = 0.3 + 0.7 * max(0.0, math.sin(2 * math.pi * 3 * t / seconds + 1.3))
        out.append(body[i] * gust + whistle[i] * 0.08 * air * gust)
    write_wav("wind_loop.wav", normalize(out, 0.7))


def flashlight_click():
    rng = random.Random(7)
    n = n_samples(0.14)
    out = [0.0] * n
    for off, amp, freq in ((0.0, 1.0, 2600.0), (0.045, 0.7, 1900.0)):
        a = int(off * SR)
        burst = highpass(noise(n - a, rng), 1200.0)
        for k in range(n - a):
            env = math.exp(-k / (SR * 0.004))
            out[a + k] += amp * (burst[k] * 0.6 + math.sin(2 * math.pi * freq * k / SR) * 0.7) * env
    write_wav("flashlight_click.wav", fade(normalize(out, 0.7), 0.0005, 0.02))


def lamp_hum():
    rng = random.Random(5)
    seconds = 2.0
    n = n_samples(seconds)
    out = [0.0] * n
    for h, amp in ((1, 0.5), (2, 1.0), (3, 0.35), (4, 0.45), (6, 0.2)):
        ph = rng.uniform(0.0, 6.28)
        for i in range(n):
            out[i] += amp * math.sin(2 * math.pi * 50.0 * h * i / SR + ph)
    buzz = circular(lambda s: lowpass(highpass(s, 2000.0), 5000.0), noise(n, rng))
    out = [o + b * 0.08 * (0.6 + 0.4 * math.sin(2 * math.pi * 100.0 * i / SR)) for i, (o, b) in enumerate(zip(out, buzz))]
    write_wav("lamp_hum.wav", normalize(out, 0.5))


def tone(freqs, length, decay, amp=0.6):
    n = n_samples(length)
    out = [0.0] * n
    seg = n // len(freqs)
    for i in range(n):
        f = freqs[min(i // seg, len(freqs) - 1)]
        t = (i % seg) / SR
        out[i] = amp * math.sin(2 * math.pi * f * i / SR) * math.exp(-t / decay)
    return fade(out, 0.002, 0.02)


def ui_sounds():
    """Menu: sons gravados (fvcalderan, CC0): change = mover, accept = confirmar, cancel = voltar."""
    for name, src, peak in (("ui_move", "menu_change", 0.5), ("ui_confirm", "menu_accept", 0.6), ("ui_back", "menu_cancel", 0.55)):
        x = load_src("menu_sounds/%s.ogg" % src)
        write_wav(name + ".wav", fade(normalize(x, peak), 0.001, 0.05))


def sweep_noise(n, rng, f0, f1):
    """Ruido com passa-baixas cujo corte varia de f0 a f1 (base dos whooshes e rangidos)."""
    out, s = [], 0.0
    for i in range(n):
        fc = f0 + (f1 - f0) * i / n
        s += (1.0 - math.exp(-2.0 * math.pi * fc / SR)) * (rng.uniform(-1.0, 1.0) - s)
        out.append(s)
    return out


def add_at(out, x, start, gain=1.0):
    a = int(start * SR)
    for i, v in enumerate(x):
        if a + i < len(out):
            out[a + i] += v * gain


def thump(f0, f1, length, decay):
    n = n_samples(length)
    out, ph = [], 0.0
    for i in range(n):
        ph += 2 * math.pi * (f1 + (f0 - f1) * math.exp(-i / (SR * 0.03))) / SR
        out.append(math.sin(ph) * math.exp(-i / (SR * decay)))
    return out


def burst(length, decay, rng, hp=0.0, lp=0.0):
    x = noise(n_samples(length), rng)
    if hp:
        x = highpass(x, hp)
    if lp:
        x = lowpass(x, lp)
    return [v * math.exp(-i / (SR * decay)) for i, v in enumerate(x)]


def whoosh(name, length, f0, f1, peak, seed):
    rng = random.Random(seed)
    n = n_samples(length)
    x = sweep_noise(n, rng, f0, f1)
    out = []
    for i, v in enumerate(x):
        t = i / n
        env = math.sin(math.pi * t ** (math.log(0.5) / math.log(peak))) ** 2
        out.append(v * env)
    write_wav(name, fade(normalize(out, 0.7), 0.003, 0.02))


def combat_swings():
    """Golpes reais (artisticdude, CC0, pacote Swishes): pé-de-cabra em dois cortes e soco."""
    write_wav("swing_crowbar_1.wav", fade(normalize(load_src("swishes/swish-3.wav", 0.0, 0.34), 0.7), 0.003, 0.02))
    write_wav("swing_crowbar_2.wav", fade(normalize(load_src("swishes/swish-9.wav", 0.0, 0.34), 0.7), 0.003, 0.02))
    write_wav("punch_whoosh.wav", fade(normalize(load_src("swishes/swish-12.wav", 0.0, 0.18), 0.7), 0.003, 0.02))


def hit_sounds():
    """Impactos reais (rubberduck, CC0): madeira, metal e vidro gravados no lugar de palhetas sintetizadas."""
    wood = load_src(REAL + "wood_hit_03.ogg")
    add_at(wood, thump(130.0, 55.0, 0.16, 0.035), 0.0, 0.5)  # corpo grave: madeira batida nao soa so como clique
    write_wav("hit_wood.wav", fade(normalize(wood, 0.85), 0.0005, 0.05))
    write_wav("hit_metal.wav", fade(normalize(load_src(REAL + "metal_hit_02.ogg", 0.0, 0.5), 0.85), 0.0005, 0.08))
    write_wav("hit_glass.wav", fade(normalize(load_src(REAL + "glass_02.ogg"), 0.85), 0.0005, 0.05))


def hit_flesh():
    """Golpe em corpo (pessoa ou bicho): baque grave curto, ar saindo abafado e um estalo no inicio ("pxuu")."""
    rng = random.Random(71)
    out = [0.0] * n_samples(0.42)
    add_at(out, thump(160.0, 62.0, 0.26, 0.045), 0.0, 1.0)
    add_at(out, burst(0.2, 0.05, rng, 220.0, 1100.0), 0.0, 0.55)
    add_at(out, burst(0.07, 0.015, rng, 900.0, 2600.0), 0.0, 0.25)
    write_wav("hit_flesh.wav", fade(normalize(out, 0.85), 0.0005, 0.06))


def hit_trash():
    """Golpe em lixo, pneu e saco: folhagem amassando e baque surdo, sem som de madeira."""
    rng = random.Random(72)
    out = [0.0] * n_samples(0.3)
    add_at(out, load_src("kdd_steps/leaves01.ogg", 0.0, 0.3), 0.0, 0.8)
    add_at(out, thump(110.0, 55.0, 0.15, 0.03), 0.0, 0.7)
    add_at(out, burst(0.12, 0.04, rng, 400.0, 3000.0), 0.0, 0.4)
    write_wav("hit_trash.wav", fade(normalize(out, 0.8), 0.0005, 0.05))


def grunt(name, f0, length, seed, glide, gain):
    """Grunido de bicho: fonte glotal (harmonicos) com a voz caindo de tom, tremulo rapido e um sopro por cima."""
    rng = random.Random(seed)
    n = n_samples(length)
    src, ph = [], 0.0
    for i in range(n):
        t = i / SR
        ph += 2.0 * math.pi * f0 * (1.0 + glide * math.exp(-t / 0.1)) / SR
        src.append(sum(math.sin(k * ph) / k for k in range(1, 13)))
    voice = lowpass(src, 1000.0)
    breath = burst(length, 0.2, rng, 1500.0, 4500.0)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.03) * math.exp(-max(0.0, t - 0.08) / 0.09)
        trem = 1.0 + 0.35 * math.sin(2.0 * math.pi * 24.0 * t)
        out.append(env * (voice[i] * trem + 0.12 * breath[i]))
    write_wav(name + ".wav", fade(normalize(out, gain), 0.002, 0.05))


def grunts():
    grunt("grunt_1", 118.0, 0.42, 81, 0.18, 0.7)
    grunt("grunt_2", 104.0, 0.38, 82, 0.15, 0.7)
    grunt("grunt_3", 132.0, 0.34, 83, 0.2, 0.7)
    grunt("grunt_brute", 78.0, 0.6, 84, 0.12, 0.75)


def break_sounds():
    """Quebras reais (rubberduck e greenfox, CC0) com camada extra de estilhaco e chapa."""
    out = [0.0] * n_samples(0.7)
    add_at(out, load_src(REAL + "wood_breaking_01.ogg"), 0.0, 1.0)
    add_at(out, load_src(REAL + "wood_cracking_02.ogg", pitch=0.9), 0.08, 0.6)
    write_wav("break_wood.wav", fade(normalize(out, 0.85), 0.0005, 0.07))
    out = [0.0] * n_samples(0.9)
    add_at(out, load_src(REAL + "metal_slam_01.ogg"), 0.0, 1.0)
    add_at(out, load_src(REAL + "metal_sheet_03.ogg", pitch=1.08), 0.06, 0.5)
    add_at(out, load_src(REAL + "bfh1_metal_falling_01.ogg", 0.05, 0.8), 0.1, 0.5)
    write_wav("break_metal.wav", fade(normalize(out, 0.85), 0.0005, 0.1))
    out = [0.0] * n_samples(1.3)
    add_at(out, load_src("greenfox/glass_breaking.wav", 0.0, 1.2), 0.0, 1.0)
    add_at(out, load_src(REAL + "glass_02.ogg", pitch=1.2), 0.12, 0.5)
    write_wav("break_glass.wav", fade(normalize(out, 0.82), 0.0005, 0.12))


def door_sounds():
    """Portas reais (rubberduck, CC0): fecho, folha de madeira e dobradica gravados, em camadas."""
    out = [0.0] * n_samples(0.85)
    add_at(out, load_src(REAL + "lock_open_01.ogg", 0.0, 0.22), 0.0, 0.5)
    add_at(out, load_src(REAL + "door_open_01.ogg"), 0.05, 1.0)
    add_at(out, load_src(REAL + "wood_squeak_02.ogg", pitch=0.8), 0.18, 0.15)
    write_wav("door_open.wav", fade(normalize(out, 0.78), 0.001, 0.07))
    out = [0.0] * n_samples(0.8)
    add_at(out, load_src(REAL + "wood_close_02.ogg"), 0.0, 1.0)
    add_at(out, load_src(REAL + "wood_slam_01.ogg", pitch=0.94), 0.04, 0.35)
    add_at(out, load_src(REAL + "lock_open_01.ogg", 0.05, 0.18), 0.3, 0.3)
    write_wav("door_close.wav", fade(normalize(out, 0.82), 0.001, 0.08))


def shutter_open():
    """Porta de enrolar real (rubberduck, CC0): chapa subindo, trilho batendo e trava no fim do curso."""
    out = [0.0] * n_samples(1.6)
    add_at(out, load_src(REAL + "metal_open_01.ogg", 0.0, 1.25), 0.0, 1.0)
    add_at(out, load_src(REAL + "metal_sheet_05.ogg", pitch=1.05), 0.12, 0.3)
    add_at(out, load_src(REAL + "metal_sheet_03.ogg", pitch=0.95), 0.62, 0.26)
    add_at(out, load_src(REAL + "metal_slam_01.ogg", 0.0, 0.5), 1.12, 0.45)
    write_wav("shutter_open.wav", fade(normalize(out, 0.78), 0.002, 0.12))


def jump_land():
    rng = random.Random(61)
    out = [0.0] * n_samples(0.32)
    add_at(out, load_src("Fantozzi-StoneL1.ogg", 0.0, 0.3, lowpass_hz=900), 0.0, 0.8)  # pedra, nao madeira
    add_at(out, thump(95.0, 45.0, 0.24, 0.06), 0.0, 0.9)
    add_at(out, burst(0.1, 0.02, rng, 300.0, 2200.0), 0.0, 0.25)
    write_wav("jump_land.wav", fade(normalize(out, 0.78), 0.0005, 0.05))


def tune_imports():
    """Loop nos ambientes e PCM sem compressao em todos, editando os .wav.import ja criados pela Godot."""
    loops = ("rain_loop", "wind_loop", "lamp_hum")
    for name in sorted(os.listdir(OUT)):
        if not name.endswith(".wav.import"):
            continue
        path = os.path.join(OUT, name)
        text = open(path).read()
        mode = 2 if name[: -len(".wav.import")] in loops else 0
        text = re.sub(r"edit/loop_mode=\d+", "edit/loop_mode=%d" % mode, text)
        text = re.sub(r"compress/mode=\d+", "compress/mode=0", text)
        open(path, "w").write(text)


if __name__ == "__main__":
    rain_loop()
    thunder_distant()
    wind_loop()
    for i in range(1, 5):
        step_hard("walk", i)
        step_hard("run", i)
        step_water(i)
        step_wood(i)
        step_metal(i)
    flashlight_click()
    lamp_hum()
    ui_sounds()
    combat_swings()
    hit_sounds()
    hit_flesh()
    hit_trash()
    grunts()
    break_sounds()
    door_sounds()
    shutter_open()
    jump_land()
    tune_imports()
