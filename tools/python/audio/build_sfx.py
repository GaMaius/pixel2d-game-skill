"""게임의 효과음을 만든다: 소리마다 몸·때림·울림을 나눠 그린 조리법(recipes.py, 부품은 dsp.py)으로 변형 셋씩 WAV 로 쓴다.
사용: python tools/audio/build_sfx.py [--report] [--sheet 그림.png]
      →  assets/sfx/<이름>_<번호>.wav  (export_to_unity.py 가 Resources/Sfx 로)

원칙(docs/03-art-ui.md 10절, docs/08-art-rules.md 3.8절):
 - 같은 소리는 변형 셋을 번갈아 쓰고, 게임이 음높이를 ±5% 흔든다(같은 소리가 기계처럼 되풀이되지 않게).
 - 크기는 소리마다 '가장 큰 100ms 의 RMS'로 맞춘다(TARGET). 짧게 때리는 소리와 길게 끄는 소리가 같은 기준에서 견줘진다.
   값은 2026-11-23 의 sfxr 판에서 잰 것을 그대로 이어받았다 — 게임 안의 섞임(전투 > 불 > 알림 > 창)을 바꾸지 않으려고.
 - 고전 8비트처럼 날카롭게 두지 않는다: 이 세계는 손으로 만든 시골이다(쇠는 무딘 칼, 나무는 마루, 불은 장작).
 - 44100Hz 16비트 모노.
2026-11-24 판: sfxr(jsfxr 를 옮긴 sfxr.py) 한 겹짜리 파형이 삑·지직 같은 옛 게임 소리로 들려, 같은 이름·같은 크기로
다시 만들었다(sfxr.py 는 옛 길로 남긴다). 환경음과 발소리는 ambient.py.
"""
import math
import os
import sys
import wave
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from dsp import RATE, finish  # noqa: E402
from recipes import RECIPES  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "sfx")
VARIANTS = 3

# 가장 큰 100ms 의 RMS(2026-11-23 sfxr 판에서 잰 값). 큰 불만 조금 낮췄다(0.39 — 다른 소리를 덮었다).
TARGET = {
    "swing": 0.128, "swing_heavy": 0.164, "hit": 0.208, "hit_heavy": 0.216, "block": 0.179, "parry": 0.243, "dodge": 0.085,
    "hurt": 0.183, "guard_break": 0.279, "dead": 0.257, "ignite": 0.224, "ignite_fail": 0.103, "fire_big": 0.34,
    "breath": 0.198, "inhale": 0.162, "eat": 0.120, "learn": 0.154, "door": 0.168, "save": 0.096,
    "ui_select": 0.045, "ui_confirm": 0.061, "ui_open": 0.062, "ui_page": 0.041, "ui_close": 0.040, "talk": 0.035,
}


def build(name, k):
    # 씨앗은 이름과 번호로 늘 같게(hash() 는 파이썬을 켤 때마다 바뀐다)
    rng = np.random.default_rng(zlib.crc32(f"{name}:{k}".encode()))
    recipe, _ = RECIPES[name]
    return finish(recipe(rng), TARGET[name])


def write(path, data):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        pcm = np.clip(np.asarray(data, dtype=np.float64), -1.0, 1.0)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())


def describe(name, data, note):
    data = np.asarray(data)
    peak = float(np.abs(data).max())
    w = int(RATE * 0.1)
    loud = math.sqrt(np.convolve(data ** 2, np.ones(w) / w, "valid").max()) if len(data) > w else math.sqrt((data ** 2).mean())
    spec = np.abs(np.fft.rfft(data))
    f = np.fft.rfftfreq(len(data), 1.0 / RATE)
    centroid = float((spec * f).sum() / max(spec.sum(), 1e-9))
    return f"{name:12} {len(data) / RATE:5.2f}초  꼭짓점 {peak:.2f}  크기 {loud:.3f}  무게중심 {centroid:5.0f}Hz  {note}"


def sheet(path, items):
    """소리마다 첫 변형의 스펙트로그램을 한 장에(귀 대신 눈으로 결을 본다)."""
    from PIL import Image, ImageDraw
    from scipy import signal
    rows = []
    for name, data in items:
        f, t, s = signal.spectrogram(np.asarray(data), RATE, nperseg=512, noverlap=384)
        db = 10 * np.log10(s + 1e-12)
        db = np.clip((db - db.max() + 50) / 50, 0, 1)[:128][::-1]          # 0~11kHz, 50dB
        img = Image.fromarray((db * 255).astype(np.uint8)).resize((360, 120))
        tile = Image.new("RGB", (480, 130), (16, 16, 20))
        tile.paste(Image.merge("RGB", (img, img.point(lambda v: v * 0.7), img.point(lambda v: v * 0.4))), (110, 5))
        ImageDraw.Draw(tile).text((6, 55), name, fill=(230, 230, 230))
        rows.append(tile)
    cols = 3
    out = Image.new("RGB", (480 * cols, 130 * ((len(rows) + cols - 1) // cols)), (0, 0, 0))
    for i, r in enumerate(rows):
        out.paste(r, ((i % cols) * 480, (i // cols) * 130))
    out.save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".wav"):
            os.remove(os.path.join(OUT, f))
    report, firsts = [], []
    for name, (_, note) in RECIPES.items():
        for k in range(VARIANTS):
            data = build(name, k)
            write(os.path.join(OUT, f"{name}_{k}.wav"), data)
            if k == 0:
                report.append(describe(name, data, note))
                firsts.append((name, data))
    print(f"{len(RECIPES)}가지 × {VARIANTS} -> {OUT}")
    import ambient                                    # 환경음(반복)과 발소리
    ambient.build_all(OUT, write, report)
    if "--report" in sys.argv:
        print("\n".join(report))
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1], firsts)


if __name__ == "__main__":
    main()
