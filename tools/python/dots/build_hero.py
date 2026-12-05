"""주인공(3.5등신, 4방향)의 생성 그림을 게임용 스프라이트 묶음으로 만든다. 그림 생성은 하지 않는다.
규칙: docs/08-art-rules.md. 요청문: tools/pixelfactory/batches/make_batch_hero35.py.

사용: python tools/dots/build_hero.py [--preview out.png] [--gif out.gif]
  assets_src/2d/pixelfactory/q_hero_35h-source.png (서 있는 네 방향), h35_<동작>_<방향>-source.png (네 프레임)
  → assets/sprites/hero35/hero35_<동작>.png + hero35.json   (칸 104×108점, 8줄, 한 점 = 화면 2픽셀)

하는 일:
 1) 시트를 원본의 도트 격자 그대로 옮긴다(dots.native). 줄이지 않는다: 줄이면 얼굴이 뭉개진다.
    인물의 키는 약 85점(화면 170픽셀)이 된다. 동작 시트끼리 키가 3% 넘게 어긋날 때만 가장 가까운 점 집기로 맞춘다.
 2) 발밑을 한자리에 맞춘다. 3) 모든 프레임을 같은 색 목록으로 맞추고 바깥 테를 한 색으로 긋는다(dots.polish).
 4) 치는 프레임에 속도선을 얹는다. 초승달 궤적은 게임이 조준 방향대로 그린다(FxLayer.SlashTrail).
아직 도착하지 않은 시트의 동작은 건너뛴다. 왼쪽은 오른쪽을 뒤집는다. 대각선 줄은 가까운 네 방향을 다시 쓴다.
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "pixelfactory"))
import dots  # noqa: E402
import hero_carry  # noqa: E402

SRC = os.path.join(dots.ROOT, "assets_src", "2d", "pixelfactory")
NAME = "hero35"
K = dots.DOT
Q = dots.Q                # 작업 그림에서 한 점이 차지하는 픽셀(점으로 옮기기 전)
CW, CH = 104, 108         # 칸(점). 원본 격자에서 인물의 키는 약 85점이다. 칼을 뻗을 자리를 둔다
PX, PY = 52, 102          # 발밑 가운데
ROWS = ["right", "down_right", "down", "down_left", "left", "up_left", "up", "up_right"]
VIEW_OF = {"right": "right", "down_right": "down", "down": "down", "down_left": "down", "left": "left",
           "up_left": "up", "up": "up", "up_right": "up"}
WHITE, PALE = (255, 255, 255), (245, 226, 160)

# 동작 → (키를 재는 법, 키에 곱하는 값). "max": 가장 큰 프레임, "med": 가운데, "low": 둘째로 작은 프레임.
MEASURE = {"idle": ("med", 1.0), "walk": ("max", 1.0), "slash": ("low", 1.0), "chop": ("low", 0.97), "roll": ("max", 0.86),
           "guard": ("med", 0.98), "hit": ("med", 0.97), "death": ("max", 0.98),
           # 2026-11-25 다시 뽑은 시트(h35b_*)는 "none": 크기를 건드리지 않는다. 같은 대화에서 참고 그림을 붙여 같은 점 크기로 왔다
           # (머리 너비가 같은 방향끼리 1점 안). 키로 재면 칼을 치켜든 장·무릎 굽힌 걷기 장을 작게 그린 것으로 잘못 읽어,
           # 걷기 앞 절반을 7% 키우고 베기 앞·뒤 절반을 서로 8% 다르게 맞췄다.
           "idle_carry": ("none", 1.0), "walk_carry": ("none", 1.0), "slash6": ("none", 1.0), "chop6": ("none", 1.0),
           "guard3": ("none", 1.0), "hit3": ("none", 1.0)}
# 휘두름의 각도(시작, 끝). 0 = 오른쪽, 90 = 위. 보는 쪽 앞을 쓸고 지나간다.
SWING = {
    "slash": {"right": (115, -55), "down": (185, 345), "up": (165, 15)},
    "chop": {"right": (105, -40), "down": (95, 275), "up": (265, 85)},
}


def exists(sheet):
    return os.path.exists(os.path.join(SRC, sheet + "-source.png"))


def base_x(frame):
    """발의 가운데(맨 아래 8% 줄에 있는 점들의 가운데)."""
    h = frame.shape[0]
    rows = frame[int(h * 0.92):, :, 3] > 0
    xs = np.nonzero(rows.any(axis=0))[0]
    return (xs.min() + xs.max()) / 2.0 if len(xs) else frame.shape[1] / 2.0


_stand = None


def stand_height():
    """서 있는 그림의 키(점). 모든 동작 시트의 키를 여기에 맞춘다."""
    global _stand
    if _stand is None:
        frames = dots.split_dots(dots.native(os.path.join(SRC, "q_hero_35h-source.png")))
        _stand = float(np.median([f.shape[0] for f in frames]))
    return _stand


def cells(sheet, move, center="feet", n=4):
    """시트의 n(기본 넷) 프레임을 원본 격자 그대로 옮겨 칸에 놓는다. 줄이지 않는다.
    동작 시트마다 인물이 조금 크거나 작게 그려지므로, 3% 넘게 어긋날 때만 가장 가까운 점 집기로 키를 맞춘다."""
    raw = dots.split_dots(dots.native(os.path.join(SRC, sheet + "-source.png")), n=n)
    heights = sorted(f.shape[0] for f in raw)
    how, mul = MEASURE[move]
    mid = len(heights) // 2
    ref = {"max": heights[-1], "med": (heights[mid - 1] + heights[mid]) / 2.0, "low": heights[1], "none": 1.0}[how]
    ratio = 1.0 if how == "none" else stand_height() * mul / float(ref)
    return [put(dots.resize_nearest(f, ratio) if abs(ratio - 1.0) > 0.03 else f, center) for f in raw]


def put(g, center="feet"):
    """점 그림 한 장을 칸에 놓는다: 발밑(또는 가운데)을 (PX, PY)에."""
    cell = np.zeros((CH, CW, 4), np.uint8)
    cx = base_x(g) if center == "feet" else g.shape[1] / 2.0
    x0 = int(round(PX - cx))
    y0 = PY - g.shape[0]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0, y0 = max(0, x0), max(0, y0)
    part = g[sy0:sy0 + CH - y0, sx0:sx0 + CW - x0]
    cell[y0:y0 + part.shape[0], x0:x0 + part.shape[1]] = part
    return cell


def trail(img, a0, a1, radius, age):
    """초승달 궤적(점 단위). a0→a1 로 휘두른다. 머리 쪽이 굵고, age 가 늘수록 꼬리부터 조각나며 사라진다."""
    cx, cy = PX, PY - 26
    span = a1 - a0
    for y in range(CH):
        for x in range(CW):
            dx, dy = x - cx, cy - y
            d = math.hypot(dx, dy)
            if d < radius - 16 or d > radius + 1:
                continue
            ang = math.degrees(math.atan2(dy, dx))
            t = ((ang - a0) % 360) / abs(span) if span > 0 else ((a0 - ang) % 360) / abs(span)
            if not 0.0 <= t <= 1.0 or t < (0.0, 0.35, 0.65)[age]:
                continue
            width = 13.0 * (math.sin(math.pi * min(1.0, t * 1.08)) ** 0.8) * (0.35 + 0.65 * t) * (1.0, 0.72, 0.45)[age]
            if width > 1.0 and radius - width <= d <= radius + 0.5:
                h = (x // 2 * 7 + y // 2 * 13) % 10
                if age == 2 and h < 5 or age == 1 and h < 2 and t < 0.6:
                    continue
                img[y, x] = (WHITE if d > radius - width * 0.55 else PALE) + (255,)
    return img


def speed_lines(img, view):
    back = {"right": (-1, 0), "down": (0, -1), "up": (0, 1)}[view]
    for k, off in enumerate((-14, 0, 14)):
        for j in range(13 + k % 2 * 7):
            for t in (0, 1):
                x = PX + back[0] * (34 + j) + (off + t if back[0] == 0 else 0)
                y = PY - 40 + back[1] * (48 + j) + (off + t if back[1] == 0 else 0)
                if 0 <= x < CW and 0 <= y < CH and img[y, x, 3] == 0:
                    img[y, x] = WHITE + (255,)
    return img


def main():
    # 1) 화면 픽셀 크기의 칸들을 모은다: {동작: {방향: [칸...]}}
    px = {}
    if exists("q_hero_35h"):
        d, l, r, u = cells("q_hero_35h", "idle", center="mid")
        px["idle"] = {"down": [d], "right": [r], "up": [u], "left": [l]}
    for move, clip in (("walk", "run"), ("slash", "slash"), ("chop", "chop"), ("roll", "dodge")):
        views = {v: cells(f"h35_{move}_{v}", move) for v in ("down", "right", "up") if exists(f"h35_{move}_{v}")}
        if len(views) == 3:
            px[clip] = views
    for sheet, clip in (("h35_guard", "block"), ("h35_hit", "hit")):
        if exists(sheet):
            d, l, r, u = cells(sheet, "guard" if clip == "block" else "hit", center="mid")
            px[clip] = {"down": [d], "right": [r], "up": [u], "left": [l]}
    if exists("h35_death"):
        f = cells("h35_death", "death", center="mid")
        px["death"] = {"down": f, "right": f, "up": f}
    # 불을 받쳐 든 동작들 — 2026-11-25 다시 뽑은 그림(make_batch_hero35b.py). 있으면 옛 동작을 바꾼다.
    six = hero_carry.collect(px, cells, exists, put)
    # 2) 모두 같은 색 목록으로 점 격자에 옮긴다.
    flat = [(clip, v, i, f) for clip, views in px.items() for v, fr in views.items() for i, f in enumerate(fr)]
    snapped = dots.polish([f for *_x, f in flat], colors=32, pad=False)
    dot = {}
    for (clip, v, i, _f), s in zip(flat, snapped):
        dot.setdefault(clip, {}).setdefault(v, []).append(s)
    for clip, views in dot.items():
        if "left" not in views:
            views["left"] = [f[:, ::-1] for f in views["right"]]
    # 손바닥 자리: 불 든 동작의 프레임마다. 게임이 불꽃을 거기에 앉힌다(FighterView.TryHand).
    # 왼손바닥은 맨살, 칼 든 오른손은 장갑이라 살갗 색 덩어리로 찾는다(hero_carry.skin_palm) — 손이 크게 움직이는
    # 베기·막기·맞음에도 맞는다(본 맞추기는 몸통·얼굴로 빗나갔다). 구르기·쓰러짐은 적지 않는다.
    # 손자리는 속도선을 얹기 전에 잰다(흰 줄을 그림 맨 위로 읽어 머리 높이를 틀렸다).
    hand = hero_carry.hands(dot, ("idle_carry", "run_carry", "slash", "chop", "block", "hit"), CW)
    # 3) 궤적은 그림에 굽지 않는다: 조준이 360도라, 게임(FxLayer.SlashTrail)이 조준한 방향대로 그린다.
    for clip in ("slash", "chop"):
        if clip not in dot:
            continue
        # 속도선(치는 프레임의 흰 줄 셋)은 뺐다(2026-12-03 사용자: "캐릭터 뒤의 흰 줄 3개는 빼라"). 휘두름은 게임이 그리는 궤적이 말한다.
        dot[clip]["left"] = [f[:, ::-1] for f in dot[clip]["right"]]
    # 4) 숨 쉬는 대기: 서 있는 한 장에 몸 위쪽을 한 점 내린 장을 더한다(dots.breathe).
    if "idle" in dot:
        dot["idle"] = {v: [fr[0], dots.breathe(fr[0])] for v, fr in dot["idle"].items()}
    # 5) 쓴다.
    info = {"idle": {"loop": True, "fps": dots.BREATH_FPS}, "run": {"loop": True, "fps": 8},
            "slash": {"phases": {"startup": [0], "active": [1], "recovery": [2, 3]}},
            "chop": {"phases": {"startup": [0], "active": [1], "recovery": [2, 3]}},
            "block": {"loop": True}, "dodge": {}, "hit": {}, "death": {},
            # 걷기 20fps: 옆모습 두 발 사이(뒤꿈치~뒤꿈치) 약 33점 = 66픽셀, 걸음 빠르기 330픽셀/초 → 한 걸음 0.2초 = 4장.
            # 16fps 로 두었더니 발이 땅보다 빨리 미끄러졌다(2026-11-25 "걷는 모습이 너무 어색하다").
            "idle_carry": {"loop": True, "fps": 2}, "run_carry": {"loop": True, "fps": 20}}
    for clip in six:
        info[clip] = {"phases": {"startup": [0, 1, 2], "active": [3], "recovery": [4, 5]}}
    if "block" in dot and len(dot["block"]["down"]) == 3:
        info["block"] = {}          # 석 장: 올리기·버티기·받아 냄(FighterView 가 고른다)
    out_dir = os.path.join(dots.ROOT, "assets", "sprites", NAME)
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, f))
    meta = {"cell": [CW, CH], "pivot": [PX, PY], "display_scale": K, "directions": 8,
            "source": "Pixel Factory(Codex) 생성 → tools/dots/build_hero.py. assets_src/LEDGER.md 참고", "clips": {}}
    for clip, views in dot.items():
        n = max(len(f) for f in views.values())
        sheet = np.zeros((CH * len(ROWS), CW * n, 4), np.uint8)
        for r, row in enumerate(ROWS):
            fr = views[VIEW_OF[row]]
            for i in range(n):
                sheet[r * CH:(r + 1) * CH, i * CW:(i + 1) * CW] = fr[min(i, len(fr) - 1)]
        dots.save(sheet, os.path.join(out_dir, f"{NAME}_{clip}.png"))
        c = {"frames": n, "loop": info[clip].get("loop", False), "fps": info[clip].get("fps", 0)}
        if "phases" in info[clip]:
            c["phases"] = info[clip]["phases"]
        if clip in hand and len(hand[clip]) == 4:
            c["hand"] = hero_carry.rows(hand[clip], ROWS, VIEW_OF)
        meta["clips"][clip] = c
        print(clip, n)
    io.open(os.path.join(out_dir, NAME + ".json"), "w", encoding="utf-8", newline="\n").write(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")

    def on_green(f, k):
        bg = Image.new("RGBA", (f.shape[1] * k, f.shape[0] * k), (104, 156, 80, 255))
        bg.alpha_composite(Image.fromarray(f, "RGBA").resize((f.shape[1] * k, f.shape[0] * k), Image.NEAREST))
        return bg

    if "--preview" in sys.argv:
        rows = []
        for clip, views in dot.items():
            for v in ("down", "right", "up"):
                rows.append(np.concatenate(views[v], axis=1))
        w = max(r.shape[1] for r in rows)
        rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
        on_green(np.concatenate(rows, axis=0), 1).save(sys.argv[sys.argv.index("--preview") + 1])
    if "--hands" in sys.argv:
        # 손바닥 자리 확인: 불 든 동작의 프레임마다 붉은 십자를 찍어 세 배로 키운다.
        rows = []
        for clip, views in hand.items():
            for v in ("down", "right", "up", "left"):
                if v in views:
                    rows.append(np.concatenate([hero_carry.mark(f, [p]) for f, p in zip(dot[clip][v], views[v])], axis=1))
        if rows:
            w = max(r.shape[1] for r in rows)
            rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
            on_green(np.concatenate(rows, axis=0), 3).save(sys.argv[sys.argv.index("--hands") + 1])
    if "--gif" in sys.argv:
        seq = []
        for v in ("down", "right", "up"):
            for clip, rep, hold in (("idle", 6, 1), ("run", 3, 2), ("idle_carry", 2, 6), ("run_carry", 3, 1), ("slash", 1, 2),
                                    ("chop", 1, 2), ("dodge", 1, 2)):
                if clip in dot:
                    for f in dot[clip][v] * rep:
                        seq += [f] * hold
        ims = [on_green(f[10:, 6:-6], 4).convert("P", palette=Image.ADAPTIVE) for f in seq]
        if ims:
            ims[0].save(sys.argv[sys.argv.index("--gif") + 1], save_all=True, append_images=ims[1:], duration=70, loop=0)


if __name__ == "__main__":
    main()
