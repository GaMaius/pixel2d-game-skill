"""효과음을 빚는 부품(2026-11-24). sfxr 의 한 겹짜리 파형 대신, 소리를 몸·때림·울림으로 나눠 겹쳐 만든다.

 - 잡음: 흰·분홍·갈색(낮은 소리가 많은)
 - 거르개: 고정 거르개(버터워스 sos), 움직이는 거르개(TPT 상태 변수 — 가운데 주파수가 표본마다 바뀐다)
 - 울림통(모달): 쇠·나무·종이 내는 어울리지 않는 배음들이 각자 다른 빠르기로 사라진다
 - 음높이가 미끄러지는 소리(쿵·꿀꺽), 짧은 방 울림(합성한 충격 응답을 겹쳐 곱하기)
 - 마무리: 직류 빼기, 끝을 0 으로, 가장 큰 100ms 의 크기로 맞추고 봉우리를 부드럽게 누름
모두 44100Hz 모노 float(-1~1). 같은 씨앗이면 늘 같은 소리.
"""
import math

import numpy as np
from scipy import signal

RATE = 44100


def n_of(seconds):
    return max(1, int(round(seconds * RATE)))


def times(n):
    return np.arange(n) / RATE


# ─── 잡음 ───

def white(n, rng):
    return rng.standard_normal(n)


def pink(n, rng):
    """1/f 잡음(주파수 공간에서 기울여 만든다)."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    spec /= np.sqrt(np.maximum(f, 20.0))
    x = np.fft.irfft(spec, n)
    return x / (np.std(x) + 1e-12)


def brown(n, rng):
    x = np.cumsum(rng.standard_normal(n))
    x = signal.sosfilt(signal.butter(1, 20, "highpass", fs=RATE, output="sos"), x)   # 떠내려가지 않게
    return x / (np.std(x) + 1e-12)


# ─── 거르개 ───

def lowpass(x, f, order=2):
    return signal.sosfilt(signal.butter(order, min(f, RATE * 0.45), "lowpass", fs=RATE, output="sos"), x)


def highpass(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "highpass", fs=RATE, output="sos"), x)


def bandpass(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, min(hi, RATE * 0.45)], "bandpass", fs=RATE, output="sos"), x)


def svf(x, cutoff, q=0.8, mode="band"):
    """움직이는 거르개(Zavalishin TPT 상태 변수). cutoff: 수 하나 또는 표본마다의 배열(Hz)."""
    n = len(x)
    fc = np.broadcast_to(np.asarray(cutoff, dtype=np.float64), (n,))
    g = np.tan(np.pi * np.clip(fc, 20.0, RATE * 0.45) / RATE)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    out = np.empty(n)
    ic1 = ic2 = 0.0
    xs = x.tolist()
    a1l, a2l, a3l = a1.tolist(), a2.tolist(), a3.tolist()
    for i in range(n):
        v3 = xs[i] - ic2
        v1 = a1l[i] * ic1 + a2l[i] * v3
        v2 = ic2 + a2l[i] * ic1 + a3l[i] * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == "band":
            out[i] = v1
        elif mode == "low":
            out[i] = v2
        else:
            out[i] = xs[i] - k * v1 - v2
    return out


# ─── 꼴(포락) ───

def curve(n, points, smooth=True):
    """(0~1 의 때, 값) 점들을 잇는 꼴. smooth 면 점 사이를 부드러운 S 로."""
    t = np.linspace(0.0, 1.0, n)
    xs = np.array([p[0] for p in points])
    ys = np.array([p[1] for p in points])
    if not smooth:
        return np.interp(t, xs, ys)
    idx = np.clip(np.searchsorted(xs, t, side="right") - 1, 0, len(xs) - 2)
    x0, x1 = xs[idx], xs[idx + 1]
    u = np.clip((t - x0) / np.maximum(x1 - x0, 1e-9), 0.0, 1.0)
    u = u * u * (3 - 2 * u)
    return ys[idx] + (ys[idx + 1] - ys[idx]) * u


def decay(n, seconds, attack=0.002):
    """빠르게 올라 지수로 사라지는 꼴. seconds: 1/e 로 주는 때."""
    t = times(n)
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / max(seconds, 1e-4))


def pad(x, n):
    """길이 n 으로(모자라면 0, 넘치면 자름)."""
    out = np.zeros(n)
    m = min(n, len(x))
    out[:m] = x[:m]
    return out


def place(dst, src, at_seconds, gain=1.0):
    i = n_of(at_seconds) if at_seconds > 0 else 0
    if i >= len(dst):
        return dst
    m = min(len(src), len(dst) - i)
    piece = src[:m] * gain
    if m < len(src):                       # 잘리는 조각은 끝을 접는다(딸깍 방지)
        k = min(m, n_of(0.005))
        piece[-k:] *= np.linspace(1.0, 0.0, k)
    dst[i:i + m] += piece
    return dst


# ─── 음 ───

def glide(n, f0, f1, shape=3.0):
    """f0 에서 f1 로 미끄러지는 사인(앞에서 빨리 떨어진다)."""
    t = np.linspace(0.0, 1.0, n)
    f = f1 + (f0 - f1) * np.exp(-t * shape)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE)


def modal(n, freqs, decays, amps, rng, detune=0.0):
    """울림통: 어울리지 않는 배음들(쇠·나무·종). detune 이 있으면 배음마다 둘로 갈라 맥놀이를 낸다."""
    t = times(n)
    out = np.zeros(n)
    for f, d, a in zip(freqs, decays, amps):
        for cents in ((-detune, detune) if detune else (0.0,)):
            ff = f * 2 ** (cents / 1200.0)
            out += a * np.sin(2 * np.pi * ff * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d) / (2 if detune else 1)
    tail = np.clip((n - np.arange(n)) / max(1, int(n * 0.15)), 0.0, 1.0)     # 버퍼 끝에서 뚝 잘리지 않게
    return out * np.minimum(1.0, t / 0.0008) * tail


def bell(n, f, rng, length=0.9, bright=1.0):
    """작은 종: 1·2·2.76·5.4 배음."""
    return modal(n, [f, 2.0 * f, 2.76 * f, 5.4 * f], [length, length * 0.55, length * 0.35, length * 0.15],
                 [1.0, 0.35 * bright, 0.25 * bright, 0.10 * bright], rng, detune=3.0)


def click(n_seconds, rng, hp=2000.0, length=0.003):
    """짧은 때림 소리(닿는 순간)."""
    n = n_of(n_seconds)
    x = highpass(white(n, rng), hp) * decay(n, length, attack=0.0002)
    return x


def crackles(n, rng, count, lo=1500.0, hi=6000.0, gain=1.0):
    """불티·잿가루: 흩어진 짧은 딱 소리들(각자 다른 울림)."""
    out = np.zeros(n)
    for _ in range(count):
        at = rng.integers(0, max(1, n - 400))
        m = rng.integers(80, 400)
        f = rng.uniform(lo, hi)
        burst = svf(white(m, rng), f, q=rng.uniform(2.0, 6.0)) * decay(m, m / RATE / 4, attack=0.0004)
        out[at:at + m] += burst * rng.uniform(0.3, 1.0) * gain
    return lowpass(out, 8000)


# ─── 울림 ───

def room(x, size=0.25, damp=3500.0, wet=0.2, rng=None):
    """짧은 방 울림: 지수로 사라지는 잡음(어두워지는)을 충격 응답으로 겹쳐 곱한다. size: 잔향 길이(초)."""
    rng = rng or np.random.default_rng(7)
    n = n_of(size * 3)
    ir = white(n, rng) * np.exp(-times(n) / size)
    ir = lowpass(ir, damp)
    ir[:n_of(0.008)] = 0.0                 # 첫 반사는 조금 뒤에
    ir /= np.sqrt((ir ** 2).sum()) + 1e-12
    y = signal.fftconvolve(np.concatenate([x, np.zeros(n)]), ir)[:len(x) + n]
    dry = np.concatenate([x, np.zeros(n)])
    return dry * (1 - wet) + y * wet * 3.0


# ─── 마무리 ───

def finish(x, target, tail=0.02, air=11000.0):
    """직류를 빼고, air 위를 부드럽게 깎고, 끝을 0 으로, 가장 큰 100ms 창의 RMS 를 target 에 맞추고, 봉우리를 부드럽게 누른다."""
    x = highpass(np.asarray(x, dtype=np.float64), 25.0, order=1)
    x = lowpass(x, air, order=2)
    # 뒤의 거의 들리지 않는 꼬리는 자른다(-60dB)
    env = np.abs(x)
    thresh = env.max() * 1e-3
    last = np.nonzero(env > thresh)[0]
    if len(last):
        x = x[:min(len(x), last[-1] + n_of(0.01))]
    m = n_of(tail)
    if len(x) > m:
        x[-m:] *= np.linspace(1.0, 0.0, m) ** 2
    x[:16] *= np.linspace(0.0, 1.0, 16)
    w = n_of(0.1)
    if len(x) > w:
        power = np.convolve(x ** 2, np.ones(w) / w, mode="valid")
        loud = math.sqrt(power.max())
    else:
        loud = math.sqrt((x ** 2).mean())
    x = x * (target / max(loud, 1e-9))
    return np.tanh(x * 1.4) / 1.4 if np.abs(x).max() > 0.7 else x
