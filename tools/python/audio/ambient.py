"""환경음과 발소리를 숫자로 만든다(2026-11-23). build_sfx.py 가 효과음 뒤에 부른다.

왜: 싸움 밖에서는 게임이 조용했다. 설계(docs/03-art-ui.md 10절)는 환경음(저녁 마을, 등불)과 발소리를 M1 [필수]로 둔다.
효과음처럼 파일을 사거나 내려받지 않고 숫자로 만든다.

환경음(반복 재생, 이음매 없음): 잡음을 주파수 공간에서 빚어 되돌리면 그 소리는 처음과 끝이 이어진 고리가 된다.
세기를 흔드는 느린 물결도 길이를 나누어떨어지는 주기만 쓴다. 그래서 몇 번을 되풀이해도 이음매에서 '틱'이 나지 않는다.
 - amb_wind: 바람골의 바람(낮게 깔린 쏴 소리가 몇 초마다 밀려왔다 빠진다)
 - amb_rain: 비(잘게 흩어지는 빗소리 + 가끔 굵은 방울)
 - amb_fire: 아궁이·화덕의 불(낮은 웅웅 + 장작 튀는 소리)
 - amb_room: 불 없는 돌방(아주 낮은 공기 울림)
발소리(짧은 것, 변형 셋): step_soft(흙·풀·마른 풀), step_hard(돌바닥·판석), step_wood(마루). 뒤꿈치·앞꿈치 두 닿음(2026-11-24).
"""
import math
import os
import zlib

import numpy as np

RATE = 44100


def _shape(n, rng, lo, hi, tilt=0.0):
    """길이 n 의 고리 잡음: lo~hi Hz 를 통과시키고, tilt 만큼 높은 소리를 깎는다(1 이면 분홍빛)."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    gain = np.zeros_like(f)
    band = (f >= lo) & (f <= hi)
    gain[band] = 1.0 / np.maximum(f[band], 1.0) ** (tilt / 2.0)
    # 가장자리를 부드럽게(띠의 양 끝 20% 를 반 코사인으로)
    edge = (hi - lo) * 0.2
    soft = (f > lo) & (f < lo + edge)
    gain[soft] *= 0.5 - 0.5 * np.cos(math.pi * (f[soft] - lo) / edge)
    soft = (f < hi) & (f > hi - edge)
    gain[soft] *= 0.5 - 0.5 * np.cos(math.pi * (hi - f[soft]) / edge)
    out = np.fft.irfft(spec * gain, n)
    return out / (np.abs(out).max() + 1e-9)


def _wave(n, periods, depth, rng):
    """세기의 느린 물결: 주기마다 길이 n 을 나누어떨어지게(고리가 끊기지 않게)."""
    t = np.arange(n) / float(n)
    w = np.ones(n)
    for k, d in zip(periods, depth):
        w += d * np.sin(2 * math.pi * k * t + rng.uniform(0, 2 * math.pi))
    return np.clip(w, 0.05, None)


def _ticks(n, rng, count, length, lo, hi, amp=(0.3, 1.0)):
    """짧은 톡 소리들을 고리 위에 흩는다(끝을 넘는 것은 앞으로 돌아온다)."""
    out = np.zeros(n)
    m = int(length * RATE)
    env = np.exp(-np.arange(m) / (m / 5.0))
    for _ in range(count):
        at = rng.integers(0, n)
        burst = _shape(4096, rng, lo, hi)[:m] * env * rng.uniform(*amp)
        idx = (at + np.arange(m)) % n
        out[idx] += burst
    return out


def _level(x, rms):
    return x * (rms / (np.sqrt(np.mean(x * x)) + 1e-9))


def wind(rng):
    n = RATE * 12
    base = _shape(n, rng, 60, 900, tilt=1.2)
    hiss = _shape(n, rng, 900, 3200, tilt=1.0) * 0.25
    gust = _wave(n, (1, 3, 5), (0.35, 0.25, 0.12), rng)
    whistle = _shape(n, rng, 480, 620) * 0.12 * _wave(n, (2, 7), (0.6, 0.3), rng)
    return _level((base + hiss) * gust + whistle, 0.07)


def rain(rng):
    n = RATE * 10
    patter = _shape(n, rng, 800, 9000, tilt=0.8) * _wave(n, (4, 9), (0.08, 0.05), rng)
    drops = _ticks(n, rng, 260, 0.035, 1500, 6000, (0.2, 0.9))
    low = _shape(n, rng, 80, 400, tilt=1.0) * 0.35
    return _level(patter + drops * 0.6 + low, 0.06)


def fire(rng):
    n = RATE * 10
    rumble = _shape(n, rng, 40, 260, tilt=1.0) * _wave(n, (3, 7, 11), (0.3, 0.2, 0.1), rng)
    crackle = _ticks(n, rng, 90, 0.012, 1200, 7000, (0.2, 1.0))
    pops = _ticks(n, rng, 10, 0.05, 300, 1800, (0.6, 1.0))
    return _level(rumble * 0.8 + crackle * 0.9 + pops * 0.8, 0.05)


def room(rng):
    n = RATE * 8
    air = _shape(n, rng, 30, 220, tilt=1.0) * _wave(n, (1, 2), (0.15, 0.1), rng)
    return _level(air, 0.03)


def step(kind, rng):
    """발소리 한 걸음(0.15초 안쪽). 뒤꿈치가 먼저 닿고 앞꿈치가 따라 닿는 두 번의 닿음(2026-11-24: 한 덩이 퍽이 기계 같았다).
     - soft(흙·풀·마른 풀): 둔한 퍽 + 풀잎이 스치는 사각
     - hard(돌바닥·판석): 단단한 딱 + 짧은 돌 울림 + 모래알이 긁히는 결
     - wood(마루): 속이 빈 나무 울림(어울리지 않는 배음 셋) + 작은 삐걱"""
    from dsp import bandpass, lowpass, modal, white
    m = int(0.15 * RATE)
    t = np.arange(m) / RATE
    x = np.zeros(m)
    gap = int(rng.uniform(0.022, 0.04) * RATE)              # 뒤꿈치 → 앞꿈치
    for at, g in ((0, 1.0), (gap, rng.uniform(0.45, 0.65))):
        k = m - at
        tt = t[:k]
        if kind == "soft":
            body = lowpass(white(k, rng), rng.uniform(450, 650)) * np.exp(-tt / 0.022)
            grit = bandpass(white(k, rng), 2000, 6000) * np.exp(-tt / 0.01) * 0.12
            hit = body + grit
        elif kind == "hard":
            click = bandpass(white(k, rng), 2000, 7000) * np.exp(-tt / 0.004) * 0.7
            body = lowpass(white(k, rng), 500) * np.exp(-tt / 0.016)
            ring = modal(k, [rng.uniform(1900, 2300), rng.uniform(3300, 3700)], [0.012, 0.008], [0.3, 0.15], rng)
            hit = click + body + ring
        else:
            f0 = rng.uniform(150, 185)
            knock = modal(k, [f0, f0 * 2.31, f0 * 3.87], [0.04, 0.025, 0.012], [1.0, 0.45, 0.2], rng)
            click = bandpass(white(k, rng), 900, 4000) * np.exp(-tt / 0.006) * 0.35
            hit = knock * 0.8 + click
        x[at:] += hit * g * np.minimum(1.0, tt / 0.0015)
    if kind == "soft":                                       # 풀잎이 스치는 사각(발을 떼며)
        k = int(0.07 * RATE)
        rustle = bandpass(white(k, rng), 2500, 7000) * np.sin(np.linspace(0, np.pi, k)) * 0.08
        x[m - k:] += rustle
    x[-int(0.01 * RATE):] *= np.linspace(1.0, 0.0, int(0.01 * RATE))
    return _level(x, 0.05)


LOOPS = {"amb_wind": wind, "amb_rain": rain, "amb_fire": fire, "amb_room": room}
STEPS = ("soft", "hard", "wood")


def build_all(out_dir, write, report=None):
    """환경음 넷, 발소리 셋 × 변형 셋을 out_dir 에 쓴다. write(path, data) 는 build_sfx 의 것을 받는다."""
    for name, fn in LOOPS.items():
        rng = np.random.default_rng(zlib.crc32(name.encode()))       # 돌릴 때마다 같은 소리(hash 는 실행마다 바뀐다)
        data = np.clip(fn(rng), -0.95, 0.95)
        write(os.path.join(out_dir, name + ".wav"), data.tolist())
        if report is not None:
            seam = abs(float(data[-1]) - float(data[0]))
            report.append(f"{name:12} {len(data) / RATE:5.2f}초  꼭짓점 {np.abs(data).max():.2f}  크기 {np.sqrt(np.mean(data ** 2)):.3f}  "
                          f"이음매 차 {seam:.3f}  (반복)")
    for kind in STEPS:
        for k in range(3):
            rng = np.random.default_rng(1000 + 10 * STEPS.index(kind) + k)
            data = np.clip(step(kind, rng), -0.95, 0.95)
            write(os.path.join(out_dir, f"step_{kind}_{k}.wav"), data.tolist())
            if report is not None and k == 0:
                report.append(f"step_{kind:7} {len(data) / RATE:5.2f}초  꼭짓점 {np.abs(data).max():.2f}  크기 {np.sqrt(np.mean(data ** 2)):.3f}  발소리")
    print(f"환경음 {len(LOOPS)}가지, 발소리 {len(STEPS)}가지 × 3 -> {out_dir}")
