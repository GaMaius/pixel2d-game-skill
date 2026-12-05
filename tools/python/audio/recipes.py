"""효과음 조리법(2026-11-24): 소리마다 몸·때림·울림을 나눠 그리고 겹친다(부품은 dsp.py).

원칙(docs/03-art-ui.md 10절, docs/08-art-rules.md 3.8절):
 - 손으로 만든 시골의 세계: 쇠는 무딘 칼과 쇠테, 나무는 마루와 문, 불은 장작과 화덕. 8비트 삑 소리를 내지 않는다.
 - 싸움 소리는 짧고 단단하게(닿는 순간 + 몸 + 갈라짐), 불은 숨처럼 부풀었다 가라앉게, 창(UI)은 작고 부드럽게(종이·나무).
 - 밝은 소리(종·반짝임)는 받아넘기기·배움·저장 같은 '좋은 순간'에만.
 - 변형 셋: 같은 조리법을 씨앗만 바꿔(길이·음높이·결이 조금씩 다르게). 게임이 음높이를 더 흔든다.
조리법은 (rng) → float 배열. 크기 맞춤은 build_sfx.py 가 한다.
"""
import numpy as np

from dsp import (bandpass, bell, brown, click, crackles, curve, decay, glide, highpass, lowpass, modal, n_of, pad, pink,
                 place, room, svf, white)


def vary(rng, x, spread=0.12):
    """값 하나를 ±spread 만큼 흔든다."""
    return x * (1.0 + rng.uniform(-spread, spread))


# ─── 싸움 ─────────────────────────────────────────────────────────────────────

def swing(rng):
    """가벼운 칼 휘두름: 공기를 가르는 쉭 — 가운데 주파수가 올라갔다 내려오는 띠 잡음 + 아주 옅은 칼날 울림."""
    n = n_of(vary(rng, 0.22))
    peak = rng.uniform(0.32, 0.42)
    f = curve(n, [(0, vary(rng, 700)), (peak, vary(rng, 2600)), (1, vary(rng, 900))])
    body = svf(svf(pink(n, rng), f, q=1.1), f, q=1.1) * curve(n, [(0, 0), (peak, 1), (1, 0)])
    blade = modal(n, [vary(rng, 3150, 0.05), 4730, 6220], [0.09, 0.06, 0.04], [0.5, 0.3, 0.2], rng) * curve(n, [(0, 0), (peak, 1), (1, 0.2)])
    return body + blade * 0.06


def swing_heavy(rng):
    """크게 드는 칼: 길고 낮은 쉬익 + 무게(낮은 바람)."""
    n = n_of(vary(rng, 0.36))
    peak = rng.uniform(0.38, 0.5)
    f = curve(n, [(0, vary(rng, 320)), (peak, vary(rng, 1500)), (1, vary(rng, 420))])
    env = curve(n, [(0, 0), (peak, 1), (1, 0)])
    body = svf(svf(pink(n, rng), f, q=0.9), f, q=0.9) * env
    low = lowpass(brown(n, rng), 260) * env
    return body + low * 0.55


def hit(rng):
    """벤 소리: 닿는 딱 + 몸의 퉁(낮게 떨어지는 음) + 가죽·털이 갈라지는 잡음."""
    n = n_of(0.28)
    out = np.zeros(n)
    place(out, lowpass(click(0.02, rng, hp=2500), 7000), 0, 0.45)
    m = n_of(0.16)
    place(out, glide(m, vary(rng, 150), vary(rng, 55), shape=6) * decay(m, vary(rng, 0.07)), 0, 0.9)
    m = n_of(0.12)
    place(out, bandpass(white(m, rng), 1300, 4200) * decay(m, vary(rng, 0.035)), 0.002, 0.55)
    place(out, bandpass(white(m, rng), 280, 950) * decay(m, vary(rng, 0.05)), 0.0, 0.5)
    return room(out, size=0.08, wet=0.08, rng=rng)


def hit_heavy(rng):
    """세게 벤 소리: 더 낮고 긴 쿵, 뒤따르는 뼈 갈라짐."""
    n = n_of(0.5)
    out = np.zeros(n)
    place(out, click(0.03, rng, hp=1800, length=0.004), 0, 0.8)
    m = n_of(0.35)
    place(out, glide(m, vary(rng, 120), vary(rng, 38), shape=5) * decay(m, vary(rng, 0.16)), 0, 1.0)
    m = n_of(0.2)
    place(out, bandpass(white(m, rng), 900, 3800) * decay(m, vary(rng, 0.06)), 0.0, 0.6)
    place(out, bandpass(white(m, rng), 2000, 5500) * decay(m, 0.02, attack=0.0003), rng.uniform(0.025, 0.04), 0.45)
    place(out, lowpass(brown(m, rng), 600) * decay(m, 0.08), 0, 0.5)
    return room(out, size=0.12, wet=0.12, rng=rng)


def _clank(rng, f0, length, n_seconds):
    """쇠끼리 부딪는 울림(쇠막대의 배음비)."""
    n = n_of(n_seconds)
    ratios = [1.0, 2.32, 4.25, 6.63, 9.38]
    decays = [length, length * 0.7, length * 0.5, length * 0.32, length * 0.2]
    amps = [1.0, 0.7, 0.5, 0.3, 0.18]
    return modal(n, [f0 * r * rng.uniform(0.98, 1.02) for r in ratios], decays, amps, rng, detune=6.0)


def block(rng):
    """막기: 칼이 막아 낸 쇠 소리(텅) + 받치는 손의 둔한 퉁."""
    n = n_of(0.5)
    out = np.zeros(n)
    place(out, click(0.02, rng, hp=3000), 0, 0.6)
    place(out, _clank(rng, vary(rng, 640, 0.06), 0.16, 0.5), 0, 0.55)
    m = n_of(0.1)
    place(out, glide(m, 170, 90, shape=5) * decay(m, 0.04), 0, 0.6)
    place(out, bandpass(white(m, rng), 2500, 7000) * decay(m, 0.015), 0, 0.35)
    return room(out, size=0.1, wet=0.1, rng=rng)


def parry(rng):
    """받아넘기기: 맑게 울리는 칼(팅) — 좋은 순간. 높은 쇠 울림이 길게, 반짝이는 쉭이 함께."""
    n = n_of(1.0)
    out = np.zeros(n)
    place(out, click(0.02, rng, hp=4000), 0, 0.5)
    f = vary(rng, 1320, 0.03)
    place(out, modal(n, [f, f * 2.01, f * 2.76, f * 4.07, f * 5.4], [0.55, 0.38, 0.26, 0.14, 0.08],
                     [1.0, 0.45, 0.35, 0.18, 0.1], rng, detune=4.0), 0, 0.6)
    m = n_of(0.18)
    place(out, highpass(white(m, rng), 5500) * curve(m, [(0, 0), (0.15, 1), (1, 0)]), 0, 0.22)
    return room(out, size=0.18, wet=0.18, rng=rng)


def dodge(rng):
    """구르기: 옷자락이 펄럭이는 짧은 쉭 + 끝에 흙을 쓰는 발."""
    n = n_of(vary(rng, 0.2))
    f = curve(n, [(0, 450), (0.4, vary(rng, 1300)), (1, 500)])
    out = svf(svf(pink(n, rng), f, q=0.8), f, q=0.8) * curve(n, [(0, 0), (0.35, 1), (1, 0)])
    m = n_of(0.06)
    place(out, lowpass(white(m, rng), 700) * decay(m, 0.02), len(out) / 44100 * 0.8, 0.5)
    return out


def hurt(rng):
    """맞음: 몸에 박히는 둔한 쿵 + 짧게 새는 숨(목소리가 아니라 숨결)."""
    n = n_of(0.3)
    out = np.zeros(n)
    m = n_of(0.2)
    place(out, glide(m, vary(rng, 130), 55, shape=5) * decay(m, 0.07), 0, 1.0)
    m = n_of(0.1)
    place(out, bandpass(white(m, rng), 400, 1600) * decay(m, 0.03), 0, 0.6)
    m = n_of(0.18)
    breath = svf(pink(m, rng), curve(m, [(0, 900), (1, 500)]), q=2.0) * curve(m, [(0, 0), (0.2, 1), (1, 0)])
    place(out, breath, 0.03, 0.35)
    return out


def guard_break(rng):
    """방어가 깨짐: 크게 텅 + 떨리는 쇠 + 아래로 무너지는 쿵."""
    n = n_of(0.8)
    out = np.zeros(n)
    place(out, click(0.03, rng, hp=2000, length=0.005), 0, 0.8)
    clank = _clank(rng, vary(rng, 430, 0.05), 0.3, 0.8)
    wobble = 1.0 + 0.35 * np.sin(2 * np.pi * rng.uniform(14, 20) * np.arange(len(clank)) / 44100)
    place(out, clank * wobble, 0, 0.55)
    m = n_of(0.4)
    place(out, glide(m, 100, 38, shape=4) * decay(m, 0.18), 0.01, 0.9)
    m = n_of(0.25)
    place(out, bandpass(white(m, rng), 1800, 6000) * decay(m, 0.05), 0, 0.5)
    return room(out, size=0.15, wet=0.15, rng=rng)


def dead(rng):
    """쓰러짐: 몸이 두 번 땅에 닿는 쿵(앞·뒤), 흙먼지, 마지막 숨."""
    n = n_of(0.9)
    out = np.zeros(n)
    for at, g in ((0.0, 0.9), (rng.uniform(0.08, 0.13), 0.65)):
        m = n_of(0.3)
        place(out, glide(m, vary(rng, 95), 42, shape=4) * decay(m, 0.1), at, g)
        place(out, lowpass(white(m, rng), 900) * decay(m, 0.06), at, 0.35 * g)
    m = n_of(0.5)
    dust = lowpass(pink(m, rng), 1400) * curve(m, [(0, 0), (0.1, 1), (1, 0)])
    place(out, dust, 0.05, 0.25)
    m = n_of(0.45)
    sigh = svf(pink(m, rng), curve(m, [(0, 700), (1, 350)]), q=1.6) * curve(m, [(0, 0), (0.25, 1), (1, 0)])
    place(out, sigh, 0.22, 0.3)
    return out


# ─── 불 ───────────────────────────────────────────────────────────────────────

def ignite(rng):
    """불이 붙음: 불티가 튀고(칙) 확 피어올라(후웅) 잦아들며 타닥."""
    n = n_of(0.95)
    out = np.zeros(n)
    place(out, crackles(n_of(0.05), rng, 4, 2500, 7000), 0, 0.5)
    m = n_of(0.85)
    f = curve(m, [(0, 250), (0.18, vary(rng, 2400)), (1, 700)])
    roar = svf(pink(m, rng), f, q=0.7, mode="low") * curve(m, [(0, 0), (0.12, 1), (0.4, 0.55), (1, 0)])
    place(out, roar, 0.03, 0.9)
    m = n_of(0.25)
    place(out, glide(m, 90, 45, shape=4) * decay(m, 0.08, attack=0.01), 0.03, 0.5)
    place(out, crackles(n_of(0.7), rng, 9, 1500, 5500), 0.2, 0.35)
    return out


def ignite_fail(rng):
    """붙지 않음: 피식 — 김 빠지는 쉬 + 작은 튐 두셋."""
    n = n_of(0.35)
    out = bandpass(white(n, rng), 2200, 8000) * curve(n, [(0, 0), (0.06, 1), (1, 0)]) * 0.5
    m = n_of(0.05)
    place(out, lowpass(white(m, rng), 500) * decay(m, 0.015), 0, 0.6)
    place(out, crackles(n_of(0.3), rng, 3, 1800, 4500), 0.03, 0.5)
    return out


def fire_big(rng):
    """큰 불·터짐: 낮은 쿵, 크게 부푸는 불길, 쏟아지는 불티."""
    n = n_of(1.6)
    out = np.zeros(n)
    m = n_of(0.5)
    place(out, glide(m, 70, 32, shape=3) * decay(m, 0.2, attack=0.005), 0, 1.0)
    m = n_of(1.5)
    f = curve(m, [(0, 200), (0.15, vary(rng, 1800)), (0.5, 900), (1, 400)])
    roar = svf(pink(m, rng), f, q=0.6, mode="low") * curve(m, [(0, 0), (0.08, 1), (0.5, 0.5), (1, 0)])
    place(out, roar, 0, 1.0)
    place(out, lowpass(brown(m, rng), 180) * curve(m, [(0, 0), (0.1, 1), (1, 0)]), 0, 0.6)
    place(out, crackles(n_of(1.3), rng, 22, 1200, 6000), 0.1, 0.4)
    return room(out, size=0.2, wet=0.15, rng=rng)


def breath(rng):
    """재먹이의 잿숨: 목구멍에서 길게 내뿜는 거친 숨(두 겹의 모음 같은 울림) + 낮은 우르릉 + 잿가루."""
    n = n_of(vary(rng, 1.0, 0.08))
    env = curve(n, [(0, 0), (0.2, 1), (0.7, 0.8), (1, 0)])
    src = pink(n, rng)
    voice = svf(src, vary(rng, 420), q=3.0) + 0.7 * svf(src, vary(rng, 950), q=3.0)
    rumble = lowpass(brown(n, rng), 160)
    out = (voice * 0.8 + rumble * 0.6) * env
    out += crackles(n, rng, 14, 1500, 5000) * 0.25 * env
    return room(out, size=0.2, wet=0.15, rng=rng)


def inhale(rng):
    """숨 들이켜기: 빨려 드는 바람 — 점점 높아지고 커지다 뚝."""
    n = n_of(vary(rng, 0.9, 0.08))
    f = curve(n, [(0, 300), (1, vary(rng, 1700))], smooth=False)
    env = curve(n, [(0, 0), (0.85, 1), (1, 0)])
    out = svf(pink(n, rng), f, q=1.0) * env
    out += svf(white(n, rng), f * 1.6, q=7.0) * env * 0.25       # 좁은 틈으로 드는 휘파람
    return out


def eat(rng):
    """불을 핥아 먹음: 혀가 훑는 축축한 소리 서넛 + 마지막에 꿀꺽."""
    n = n_of(0.9)
    out = np.zeros(n)
    at = 0.0
    for _ in range(rng.integers(3, 5)):
        m = n_of(rng.uniform(0.08, 0.12))
        lick = svf(white(m, rng), curve(m, [(0, vary(rng, 1400)), (1, 450)]), q=2.5) * curve(m, [(0, 0), (0.2, 1), (1, 0)])
        place(out, lick, at, 0.7)
        at += rng.uniform(0.11, 0.16)
    m = n_of(0.2)
    place(out, glide(m, 220, 75, shape=5) * decay(m, 0.06, attack=0.01), at + 0.02, 0.8)
    place(out, lowpass(white(m, rng), 500) * decay(m, 0.04), at + 0.02, 0.4)
    return out


# ─── 좋은 순간 ────────────────────────────────────────────────────────────────

def learn(rng):
    """배웠다·증명했다: 작은 종 넷이 위로 이어 울리고(D 장조), 숨결 같은 반짝임이 감싼다."""
    n = n_of(1.8)
    out = np.zeros(n)
    notes = [587.3, 740.0, 880.0, 1174.7]
    for i, f in enumerate(notes):
        place(out, bell(n_of(1.4), f, rng, length=0.8, bright=0.7), i * 0.075, 0.5 - i * 0.05)
    m = n_of(1.0)
    place(out, highpass(pink(m, rng), 4500) * curve(m, [(0, 0), (0.3, 1), (1, 0)]), 0.05, 0.12)
    place(out, np.sin(2 * np.pi * 293.7 * np.arange(m) / 44100) * curve(m, [(0, 0), (0.2, 1), (1, 0)]), 0, 0.15)
    return room(out, size=0.35, wet=0.3, rng=rng)


def door(rng):
    """돌문이 열림: 무거운 돌이 갈리며 밀리는 우르릉(거친 결) + 끝에 멎는 쿵."""
    n = n_of(vary(rng, 1.2, 0.08))
    env = curve(n, [(0, 0), (0.15, 1), (0.8, 0.85), (1, 0)])
    rough = 0.6 + 0.4 * np.abs(lowpass(white(n, rng), 40))
    rough /= rough.max()
    grind = lowpass(brown(n, rng), 320) * env * rough
    scrape = bandpass(white(n, rng), 500, 1300) * env * rough * 0.35
    out = pad(grind + scrape, n + n_of(0.4))
    m = n_of(0.35)
    place(out, glide(m, 75, 40, shape=4) * decay(m, 0.12), len(out) / 44100 - 0.42, 0.9)
    return room(out, size=0.35, wet=0.25, rng=rng)


def save(rng):
    """저장: 작은 종 둘(라 → 미), 부드럽게."""
    n = n_of(1.3)
    out = np.zeros(n)
    place(out, bell(n_of(1.1), 880.0, rng, length=0.6, bright=0.5), 0, 0.6)
    place(out, bell(n_of(1.1), 1318.5, rng, length=0.7, bright=0.5), 0.11, 0.5)
    return room(out, size=0.25, wet=0.25, rng=rng)


# ─── 창(UI) — 종이와 나무 ──────────────────────────────────────────────────────

def _wood_tick(rng, f0, length=0.035):
    n = n_of(length * 4)
    body = modal(n, [f0, f0 * 2.57, f0 * 4.1], [length, length * 0.6, length * 0.35], [1.0, 0.45, 0.2], rng)
    return body + click(length * 4, rng, hp=3000, length=0.0015) * 0.3


def ui_select(rng):
    """고르기: 작은 나무 똑."""
    return _wood_tick(rng, vary(rng, 1250, 0.04), 0.03)


def ui_confirm(rng):
    """정하기: 나무 실로폰 두 음(솔 → 레)."""
    n = n_of(0.5)
    out = np.zeros(n)
    for at, f in ((0.0, 784.0), (0.075, 1174.7)):
        m = n_of(0.4)
        mar = modal(m, [f, f * 3.9, f * 9.2], [0.16, 0.04, 0.015], [1.0, 0.25, 0.08], rng)
        place(out, mar, at, 0.7)
    return out


def _rustle(rng, seconds, lo, hi, flutter):
    n = n_of(seconds)
    am = np.abs(lowpass(white(n, rng), flutter)) * 3
    return bandpass(white(n, rng), lo, hi) * np.clip(am, 0, 1.5)


def ui_open(rng):
    """수첩·책을 폄: 가죽 표지의 툭 + 종이 바스락."""
    n = n_of(0.35)
    out = np.zeros(n)
    m = n_of(0.08)
    place(out, glide(m, 160, 90, shape=5) * decay(m, 0.025), 0, 0.6)
    r = _rustle(rng, 0.28, 1800, 6500, 60) * curve(n_of(0.28), [(0, 0), (0.15, 1), (1, 0)])
    place(out, r, 0.02, 0.5)
    return out


def ui_page(rng):
    """쪽 넘김: 종이가 스치며 휘는 소리."""
    n = n_of(vary(rng, 0.24))
    f = curve(n, [(0, 1600), (0.45, vary(rng, 4800)), (1, 2200)])
    out = svf(svf(pink(n, rng), f, q=1.0), f, q=1.0) * curve(n, [(0, 0), (0.4, 1), (1, 0)])
    out *= np.clip(np.abs(lowpass(white(n, rng), 45)) * 3, 0.3, 1.4)
    return out


def ui_close(rng):
    """덮음: 짧은 바스락 + 표지가 닫히는 툭."""
    n = n_of(0.3)
    out = np.zeros(n)
    r = _rustle(rng, 0.12, 1500, 5000, 50) * curve(n_of(0.12), [(0, 0), (0.3, 1), (1, 0)])
    place(out, r, 0, 0.4)
    m = n_of(0.09)
    place(out, glide(m, 140, 70, shape=5) * decay(m, 0.03), 0.08, 0.8)
    place(out, lowpass(white(m, rng), 900) * decay(m, 0.015), 0.08, 0.3)
    return out


def talk(rng):
    """대화 넘김: 아주 작게 톡(나무 건반 하나). 자주 나므로 귀에 걸리지 않게."""
    n = n_of(0.15)
    f = vary(rng, 520, 0.05)
    return modal(n, [f, f * 3.9], [0.05, 0.012], [1.0, 0.15], rng) + click(0.15, rng, hp=2500, length=0.001) * 0.15


# 이름 → (조리법, 설명). 크기는 build_sfx.TARGET 이 정한다.
RECIPES = {
    "swing": (swing, "가벼운 칼 휘두름"), "swing_heavy": (swing_heavy, "크게 드는 칼"),
    "hit": (hit, "벤 소리"), "hit_heavy": (hit_heavy, "세게 벤 소리"),
    "block": (block, "막기"), "parry": (parry, "받아넘기기"), "dodge": (dodge, "구르기"),
    "hurt": (hurt, "맞음"), "guard_break": (guard_break, "방어가 깨짐"), "dead": (dead, "쓰러짐"),
    "ignite": (ignite, "불이 붙음"), "ignite_fail": (ignite_fail, "붙지 않음"), "fire_big": (fire_big, "큰 불·터짐"),
    "breath": (breath, "재먹이의 잿숨"), "inhale": (inhale, "숨 들이켜기"), "eat": (eat, "불을 핥아 먹음"),
    "learn": (learn, "배웠다·증명했다"), "door": (door, "돌문이 열림"), "save": (save, "저장"),
    "ui_select": (ui_select, "고르기"), "ui_confirm": (ui_confirm, "정하기"), "ui_open": (ui_open, "수첩·책을 폄"),
    "ui_page": (ui_page, "쪽 넘김"), "ui_close": (ui_close, "덮음"), "talk": (talk, "대화 넘김"),
}
