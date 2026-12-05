"""트레일러의 배경 음악: 숫자로 합성하는 잔잔한 화음(패드)·낮은 울림·종소리·북. 진짜 작곡이 아니라 자리를 채우는 밑깔개다.
음악이 앞에 나서지 않게 작게 두고, 게임의 환경음·효과음이 장면을 끌고 간다(make_trailer.py).

score(length, sr, sections) → (n, 2) float32. sections: [(시작 초, 끝 초, 종류)] 종류 = "title" | "calm" | "tense" | "end".
"""
import math

import numpy as np

A4 = 440.0


def hz(note):
    """'D3', 'F#4', 'Bb2' → 주파수."""
    names = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
    n = names[note[0]]
    rest = note[1:]
    if rest.startswith("#"):
        n, rest = n + 1, rest[1:]
    elif rest.startswith("b"):
        n, rest = n - 1, rest[1:]
    octave = int(rest)
    return A4 * 2 ** ((n + (octave - 4) * 12) / 12.0)


def envelope(n, sr, attack, release):
    t = np.arange(n) / sr
    env = np.minimum(1.0, t / max(attack, 1e-3))
    tail = np.clip((n / sr - t) / max(release, 1e-3), 0.0, 1.0)
    return env * tail


def pad_note(f, dur, sr, seed):
    """부드러운 패드 한 음: 조금씩 어긋난 사인 셋과 배음 둘, 느린 떨림."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    for detune in (-0.12, 0.0, 0.13):
        ph = rng.uniform(0, 2 * math.pi)
        ff = f * 2 ** (detune / 12.0)
        out += np.sin(2 * math.pi * ff * t + ph)
        out += 0.28 * np.sin(2 * math.pi * 2 * ff * t + ph * 1.3)
        out += 0.10 * np.sin(2 * math.pi * 3 * ff * t + ph * 0.7)
    out *= 1.0 + 0.15 * np.sin(2 * math.pi * 0.21 * t + rng.uniform(0, 6))
    return out / 4.0 * envelope(n, sr, min(1.6, dur / 3), min(2.2, dur / 2))


def bell(f, sr, dur=3.5):
    """종소리: 어울리지 않는 배음(2.76·5.4)이 빨리 사라진다."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    out = np.sin(2 * math.pi * f * t) * np.exp(-t * 1.6)
    out += 0.5 * np.sin(2 * math.pi * f * 2.76 * t) * np.exp(-t * 3.2)
    out += 0.25 * np.sin(2 * math.pi * f * 5.40 * t) * np.exp(-t * 6.0)
    return out * np.minimum(1.0, t / 0.004)


def drum(sr, dur=0.9):
    """낮은 북: 120Hz 에서 42Hz 로 떨어지는 사인과 짧은 잡음."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    f = 42 + 78 * np.exp(-t * 18)
    ph = 2 * math.pi * np.cumsum(f) / sr
    rng = np.random.default_rng(7)
    noise = rng.uniform(-1, 1, n) * np.exp(-t * 60) * 0.25
    return (np.sin(ph) * np.exp(-t * 5.5) + noise) * np.minimum(1.0, t / 0.002)


# D 단조 바탕의 느린 진행(두 마디씩): Dm — Bb — F — C, 긴장 구간은 Dm — Eb — Dm — C
CALM = [["D3", "A3", "F4", "A4"], ["Bb2", "F3", "D4", "F4"], ["F2", "C4", "F4", "A4"], ["C3", "G3", "E4", "G4"]]
TENSE = [["D3", "A3", "D4", "F4"], ["Eb3", "Bb3", "Eb4", "G4"], ["D3", "A3", "D4", "F4"], ["C3", "G3", "C4", "E4"]]


def score(length, sr, sections, chord_len=4.0):
    n = int(length * sr)
    left, right = np.zeros(n), np.zeros(n)
    k = 0
    for start, end, kind in sections:
        if kind == "title":
            for i, (at, note) in enumerate([(0.3, "D5"), (1.4, "A4"), (2.3, "F5")]):
                b = bell(hz(note), sr) * 0.22
                s = int((start + at) * sr)
                e = min(n, s + len(b))
                pan = 0.35 + 0.3 * (i % 2)
                left[s:e] += b[:e - s] * (1 - pan)
                right[s:e] += b[:e - s] * pan
            continue
        prog = TENSE if kind == "tense" else CALM
        t = start
        while t < end - 0.5:
            dur = min(chord_len + 1.5, end - t + 1.2)
            chord = prog[k % len(prog)]
            k += 1
            s = int(t * sr)
            for j, note in enumerate(chord):
                v = pad_note(hz(note), dur, sr, seed=k * 10 + j)
                v *= 0.11 if j else 0.15          # 맨 아래 음을 조금 크게
                e = min(n, s + len(v))
                pan = 0.25 + 0.5 * (j / 3.0)
                left[s:e] += v[:e - s] * (1 - pan)
                right[s:e] += v[:e - s] * pan
            if kind == "tense":                    # 한 박(0.67초)마다 낮은 북, 두 박째는 약하게
                beat = 60 / 90.0
                for b in range(int(dur / beat)):
                    d = drum(sr) * (0.42 if b % 2 == 0 else 0.22)
                    ds = s + int(b * beat * sr)
                    de = min(n, ds + len(d))
                    if ds < n and t + b * beat < end:
                        left[ds:de] += d[:de - ds]
                        right[ds:de] += d[:de - ds]
            if kind == "end" and t == start:
                b = bell(hz("D5"), sr, 5.0) * 0.20
                e = min(n, s + len(b))
                left[s:e] += b[:e - s]
                right[s:e] += b[:e - s]
            t += chord_len
    return np.stack([left, right], axis=1).astype(np.float32)
