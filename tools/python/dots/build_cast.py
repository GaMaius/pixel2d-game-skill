"""마을 사람과 작은 들짐승의 생성 그림을 게임용 스프라이트 묶음으로 만든다. 그림 생성은 하지 않는다.
규칙: docs/08-art-rules.md. 요청문: tools/pixelfactory/batches/make_batch_world35.py.

사용: python tools/dots/build_cast.py [--preview out.png]
  assets_src/2d/pixelfactory/n35_<이름>-source.png (서 있는 네 방향: 아래·왼쪽·오른쪽·위)
      → assets/sprites/npc_<이름>/   (칸 88×108점, 8줄, 한 점 = 화면 2픽셀. 원본 격자 그대로 옮긴다)
  b35_rat_move / b35_rat_act, b35_magpie_move / b35_magpie_act, b47_ashwolf_move / b47_ashwolf_act (옆모습 네 프레임씩)
      → assets/sprites/rat/, assets/sprites/magpie/, assets/sprites/ashwolf/   (왼쪽 줄은 뒤집은 것)
  같은 이름에 _down(앞모습), _up(뒷모습)이 붙은 시트가 있으면 네 방향이 된다. 없으면 옆모습으로 대신한다.
  d35_spar[_down|_up] → assets/sprites/danu_spar/   (대련하는 단우: 겨눔·당김·찌름·무릎)
  e35_<동작>_a, _b(옆모습, 두 프레임씩), e35_<동작>_down, _up(네 프레임씩) → assets/sprites/eater/   (재먹이)
아직 도착하지 않은 그림의 묶음은 건너뛴다(게임에는 예전 것이 남는다).

방향: 사람·짐승은 네 방향이다(docs/08-art-rules.md 3절 "보는 각도"). 8줄 가운데 오른쪽·왼쪽만 옆모습이고,
아래 계열 셋은 앞모습, 위 계열 셋은 뒷모습을 쓴다(주인공·마을 사람과 같다).
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "pixelfactory"))
sys.path.insert(0, os.path.join(HERE, "..", "tiles"))
import dots  # noqa: E402
from cast_kit import (PITCH, ROWS, SRC, VIEWS, VIEW_OF, exists, frames_of, native_size, place, ratio_for,  # noqa: E402
                      sheet_area, sheet_frames, view_rows, write)
from cast_eater import eater  # noqa: E402
from cast_walk import walk_of  # noqa: E402
from hero_carry import align_head, walk8  # noqa: E402

# 단우 걷기 8장의 넘김 빠르기: 걸음 빠르기 190픽셀/초(danu_companion.json), 옆모습 한 걸음(뒤꿈치~뒤꿈치)을 재어 정한다.
RUN8_FPS = 12
# 마을 사람 걷기 8장의 넘김 빠르기: 떠나는 걸음(ActorView.LeaveWalkSpeed 약 60픽셀/초)에 맞춰 느리게.
WALK_FPS = 8

# 사람: 이름 → 원본 격자에 대한 크기(1 = 그대로). 어른은 그대로 쓴다(키 약 83~86점, 주인공은 85점).
# 리오는 열두 살이라 줄인다(가장 가까운 점 집기라 선이 조금 거칠어진다. 아이 크기로 다시 뽑으면 1로 돌린다).
PEOPLE = {"mare": 1.0, "rio": 0.8, "lia": 0.8, "danu": 1.0, "hanel": 1.0, "gon": 1.0, "pira": 1.0,
          # 물목 나루(M3-3, make_batch_mulmok44): 키는 아래 HEIGHT 로 맞춘다
          "ryuhan": 1.0, "oban": 1.0, "chief": 1.0, "coachman": 1.0, "ferryman": 1.0, "cheese": 1.0, "keeper": 1.0,
          # 솔재(M3-6, make_batch_solje45)
          "passkeeper": 1.0, "sorae": 1.0,
          # 바람골 안쪽의 등 닦는 사람(2026-12-04, make_batch_edgekeeper50 — 아버지의 그림을 붙여 뽑음)
          "edgekeeper": 1.0,
          # 서막의 나그네(2026-12-02, 단우의 네 방향 그림을 붙여 뽑음)
          "wanderer": 1.0}



def person(name, ratio):
    cw, ch, px, py = 88, 108, 44, 102
    stand = [place(f, cw, ch, px, py) for f in frames_of("n35_" + name, ratio)]
    # 걷기 8장(cast_walk, 2026-12-03): 있으면 서 있는 그림과 함께 다듬어 같은 색으로 맞춘다. 없으면 지금까지와 한 바이트도 같다.
    walk = walk_of(name, stand, cw, ch, px, py)
    done = dots.polish(stand + [f for v in walk for f in walk[v]], colors=26, pad=False)
    d, l, r, u = done[:4]
    view = {"down": d, "left": l, "right": r, "up": u}
    rows = {row: [view[VIEW_OF[row]]] for row in ROWS}
    # 숨 쉬는 대기(dots.breathe): 마을 사람이 굳은 인형처럼 서 있었다. 사람마다 박자는 ActorView 가 어긋나게 한다.
    breath = {row: [f[0], dots.breathe(f[0])] for row, f in rows.items()}
    clips, info = {"idle": breath}, {"idle": {"loop": True, "fps": dots.BREATH_FPS}}
    if walk:
        steps = {v: done[4 + 8 * k:12 + 8 * k] for k, v in enumerate(walk)}
        clips["walk"], info["walk"] = view_rows(steps), {"loop": True, "fps": WALK_FPS}
    write("npc_" + name, (cw, ch), (px, py), clips, info)
    if name == "danu":
        spar(rows, (cw, ch), (px, py))
    return d


def lia_swing(ratio):
    """리아가 막대기를 휘두른다(n35_lia_swing, 왼쪽을 보는 네 장: 준비·올림·내려침·멈춤). 저녁의 여관 앞에서 쓴다.
    서 있는 그림(npc_lia)과 같은 크기 비율로 줄인다. 준비와 멈춤을 한 장씩 더 머물러 "두 번 베고 멈추는" 박자를 낸다."""
    cw, ch, px, py = 120, 124, 60, 118
    fr = dots.polish([place(f, cw, ch, px, py) for f in frames_of("n35_lia_swing", ratio)], colors=26, pad=False)
    seq = [fr[0], fr[0], fr[1], fr[2], fr[3], fr[3]]
    rows = {row: ([f[:, ::-1] for f in seq] if VIEW_OF[row] == "right" else seq) for row in ROWS}
    write("npc_lia_swing", (cw, ch), (px, py), {"idle": rows}, {"idle": {"loop": True, "fps": 5}})


def spar(stand_rows, cell, pivot):
    """대련하는 단우. 동작 그림(d35_spar: 겨눔·당김·찌름·무릎 꿇음)이 있으면 쓰고, 없으면 서 있는 그림으로 대신한다.
    앞모습(d35_spar_down)·뒷모습(d35_spar_up)이 있으면 네 방향이 된다."""
    info = {"idle": {"loop": True, "fps": dots.BREATH_FPS}, "run": {"loop": True, "fps": 7}, "kneel": {"loop": True}}
    if exists("d37_danu_idle_side"):
        info["idle"]["fps"] = 2
    if exists("d37_danu_walk_a_side"):
        info["run"]["fps"] = RUN8_FPS
    if not exists("d35_spar"):
        info["thrust"] = {"phases": {"startup": [0], "active": [0], "recovery": [0]}}
        write("danu_spar", cell, pivot, {c: stand_rows for c in ("idle", "run", "thrust", "hit", "kneel")}, info)
        return
    cw, ch, px, py = 104, 108, 52, 102
    # 세 방향 모두 원본 격자 그대로 쓴다(얼굴이 뭉개지지 않게). 앞·뒤의 겨눔 자세는 서 있는 단우(86점)와 같은 키로 그려져 온다.
    # 옆모습의 겨눔 자세(75점)는 무릎을 굽힌 것이라 더 낮다.
    raw = {"right": frames_of("d35_spar")}
    for view in ("down", "up"):
        if exists("d35_spar_" + view):
            raw[view] = frames_of("d35_spar_" + view)
    order = list(raw)
    # 걷기(d36_spar_walk_*, ChatGPT 웹으로 뽑음): 없으면 겨눔 자세 한 장으로 미끄러진다. 원본 격자 그대로 쓴다
    # (옆모습 77점, 앞 88점, 뒤 84점 — 옆모습이 조금 작게 그려져 왔지만 키우면 점이 굵어지므로 두고, 겨눔 옆모습 75점과는 맞는다).
    walk = {v: frames_of(f"d36_spar_walk_{'side' if v == 'right' else v}") for v in order
            if exists(f"d36_spar_walk_{'side' if v == 'right' else v}")}
    # 2026-11-26 다시 뽑은 걷기 8장(d37_danu_walk_a/b)·대기 4장(d37_danu_idle, make_batch_danu37.py): 있으면 바꾼다.
    # 주인공처럼 머리 가운데로 가로를 맞춘다(발로 맞추면 보폭이 벌어지는 장에서 몸이 튄다).
    side = lambda v: "side" if v == "right" else v                                  # noqa: E731
    idle4 = {}
    for v in order:
        if exists(f"d37_danu_walk_a_{side(v)}") and exists(f"d37_danu_walk_b_{side(v)}"):
            a, b = (frames_of(f"d37_danu_walk_{h}_{side(v)}") for h in "ab")
            a, b = [place(f, cw, ch, px, py) for f in a], [place(f, cw, ch, px, py) for f in b]
            walk[v] = align_head(walk8(a, b, v))
        if exists(f"d37_danu_idle_{side(v)}"):
            idle4[v] = align_head([place(f, cw, ch, px, py) for f in frames_of(f"d37_danu_idle_{side(v)}")])
    wv = [v for v in order if v in walk]
    iv = [v for v in order if v in idle4]
    flat = [f for v in order for f in raw[v]] + [f for v in wv for f in walk[v]] + [f for v in iv for f in idle4[v]]
    # 걷기·대기는 머리 맞춤을 위해 이미 칸에 놓았다(같은 칸 크기여야 머리 자리를 견줄 수 있다). 다시 놓지 않는다.
    done = dots.polish([f if f.shape[:2] == (ch, cw) else place(f, cw, ch, px, py) for f in flat], colors=26, pad=False)
    by = {v: done[i * 4:i * 4 + 4] for i, v in enumerate(order)}          # 겨눔, 당김, 찌름, 무릎
    base = len(order) * 4
    steps = {}
    for v in wv:
        steps[v] = done[base:base + len(walk[v])]
        base += len(walk[v])
    breath = {}
    for v in iv:
        breath[v] = done[base:base + 4]
        base += 4
    print("   단우 걷기:", wv or "없음(겨눔 자세 한 장)")

    def clip(pick):
        return view_rows({v: pick(by[v]) for v in order})

    info["thrust"] = {"phases": {"startup": [0], "active": [1], "recovery": [1, 2]}}
    write("danu_spar", (cw, ch), (px, py), {
        "idle": view_rows({v: breath.get(v, [by[v][0], dots.breathe(by[v][0])]) for v in order}),
        "run": view_rows({v: steps.get(v, [by[v][0]]) for v in order}),
        "thrust": clip(lambda f: [f[1], f[2], f[0]]),
        "hit": clip(lambda f: [f[3]]), "kneel": clip(lambda f: [f[3]]),
    }, info)
    print("   방향:", order)


def beast(name, move, act, cell, pivot, build, size, match=False):
    """옆모습 시트 둘(움직임, 행동)과, 있으면 앞(_down)·뒤(_up) 시트로 묶음을 만든다.
    size = {"right": (점, 기준 프레임들, 0=너비|1=키), "front": (…)}: 움직임 시트의 기준 프레임이 몇 점이 되게 할지.
    시트마다 그려진 크기가 다르기 때문에(앞·뒤는 칸을 세로로 채워 옆모습의 두 배쯤 크다) 방향마다 따로 맞춘다.
    match: 앞·뒤 시트의 깃털(채도 낮은 점) 색을 옆모습에 맞춘다(재먹이의 match_fur 와 같다). 따로 뽑은 시트가
    다른 색으로 오면 돌아설 때 색이 바뀐다(등까치: 옆은 푸른 검정, 2026-11-22 에 다시 뽑은 앞·뒤는 갈색 검정)."""
    raw, ratios = {}, {}
    idle, idles = move.replace("_move", "_idle"), set()
    for view, suffix in VIEWS:
        if exists(move + suffix) and exists(act + suffix):
            target, ref, kind = size["right" if view == "right" else "front"]
            if view == "up" and size.get("up_like_down") and "down" in ratios:
                r = ratios["down"]                  # 앞·뒤가 한 그림 방식으로 함께 그려져 왔으면 같은 배율이 같은 크기다
            else:
                r = ratio_for(move + suffix, target, ref, kind)
            ra = r
            if size.get("act_fit"):
                # 행동 시트가 걷기 시트와 다른 크기로 그려져 왔으면(2026-11-24 어미의 앞모습: 0.8배) 실루엣 넓이로 맞춘다.
                # 맞추려면 행동을 키워야 할 때는 키우지 않고(점이 굵어진다) 걷기를 그만큼 줄인다.
                k = float(np.sqrt(sheet_area(move + suffix, (0, 1, 2, 3)) / max(1.0, sheet_area(act + suffix, (0, 1, 2)))))
                ra = r * k
                if ra > 0.97:
                    r, ra = r * 0.97 / ra, 0.97
            ratios[view] = r
            raw[view] = sheet_frames(move + suffix, r) + sheet_frames(act + suffix, ra)
            print(f"   {name} {view}: 원본의 {r:.2f}배" + (f"(행동 {ra:.2f}배)" if ra != r else ""))
            # 대기(2026-11-26, make_batch_beast_idle.py): 숨쉬기 넷. 같은 방향의 달리기 시트를 붙여 그리게 했지만 점 크기가
            # 달리기와 다르게(더 촘촘하게) 온다. 크기는 실루엣 넓이로 달리기에 맞추고, 키워야 하면 키우지 않고 그 시트를
            # 더 촘촘한 간격으로 집는다(그림이 실제로 그만큼 촘촘하다 — 확대해 보면 외곽 계단이 3~5픽셀).
            if exists(idle + suffix):
                ki = float(np.sqrt(sheet_area(move + suffix, (0, 1, 2, 3)) / max(1.0, sheet_area(idle + suffix, (0, 1, 2, 3)))))
                want = r * ki
                if want > 0.97:
                    PITCH[idle + suffix] = (PITCH.get(idle + suffix) or dots.NATIVE) / want
                    want = 1.0
                raw[view] = raw[view] + sheet_frames(idle + suffix, want)
                idles.add(view)
                print(f"   {name} {view}: 대기 {r * ki:.2f}배" + (f"(간격 {PITCH[idle + suffix]:.2f}픽셀로 집음)" if idle + suffix in PITCH else ""))
    if match and "right" in raw:
        ref = dark_stats(raw["right"])
        for v in raw:
            if v != "right":
                raw[v] = match_dark(raw[v], ref)
    order = list(raw)
    cells = [place(f, cell[0], cell[1], pivot[0], pivot[1]) for v in order for f in raw[v]]
    done = dots.polish(cells, colors=20, pad=False)
    built, info = {}, {}
    o = 0
    for v in order:
        built[v], info = build(done[o:o + 4], done[o + 4:o + 8])
        if v in idles:
            built[v]["idle"] = done[o + 8:o + 12]
        o += len(raw[v])
    if idles:
        info["idle"] = {"loop": True, "fps": 3}
    write(name, cell, pivot, {c: view_rows({v: built[v][c] for v in order}) for c in built["right"]}, info)
    print("   방향:", order)
    return done[0]


def dark_mask(f, top=160):
    """짙은 깃털로 볼 점: 채도가 낮고 어두운 것(가장 밝은 채널 < top). 흰 깃털·눈·부리는 뺀다. 날개 끝의 갈색 도는 중간 톤까지 넣으려고 160(120 에서는 남았다)."""
    rgb = f[..., :3].astype(np.float32)
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    return (f[..., 3] > 0) & ((mx - mn) / np.maximum(mx, 1.0) < 0.45) & (mx < top)


def dark_stats(frames):
    px = np.concatenate([f[dark_mask(f)][:, :3] for f in frames]).astype(np.float32)
    return px.mean(axis=0), px.std(axis=0)


def match_dark(frames, ref):
    """짙은 깃털의 점만 기준 시트의 채널별 평균·표준편차에 맞춘다. match_fur 는 흰 깃털까지 털로 보아,
    가슴이 흰 앞모습이 통째로 회색으로 떴다(등까치, 2026-11-22)."""
    mean, std = dark_stats(frames)
    out = []
    for f in frames:
        g = f.copy()
        k = dark_mask(f)
        v = (f[..., :3].astype(np.float32) - mean) / np.maximum(std, 1.0) * ref[1] + ref[0]
        g[..., :3][k] = v[k].clip(0, 255).astype(np.uint8)
        out.append(g)
    return out


def rat_clips(m, a):
    wind, lunge, hit, dead = a
    return ({"idle": [m[0]], "run": m, "bite": [wind, lunge, m[0]], "hit": [hit], "death": [hit, dead]},
            {"idle": {"loop": True}, "run": {"loop": True, "fps": 12},
             "bite": {"phases": {"startup": [0], "active": [1], "recovery": [1, 2]}}})


def mother_clips(m, a):
    """재늑대 어미: 움직임 = 뛰기 넷, 행동 = 웅크림·덮침·포효(불티)·쓰러짐."""
    wind, pounce, roar, dead = a
    return ({"idle": [m[0]], "run": m, "bite": [wind, pounce, m[0]], "roar": [wind, roar, roar], "hit": [wind], "death": [roar, dead]},
            {"idle": {"loop": True}, "run": {"loop": True, "fps": 10},
             "bite": {"phases": {"startup": [0], "active": [1], "recovery": [1, 2]}},
             "roar": {"phases": {"startup": [0], "active": [1], "recovery": [2]}}})


def stitch_pairs(name, parts):
    """옆모습이 길어 한 장에 두 프레임씩 뽑은 시트(a·b)를 네 프레임 시트 한 장으로 잇는다(원본 자리에, 이어 붙인 것임을 이름으로).
    beast() 가 네 프레임 시트를 읽으므로. 반쪽마다 한 프레임이 가운데 있어, 이으면 네 칸에 한 프레임씩 온다."""
    srcs = [os.path.join(SRC, p + "-source.png") for p in parts]
    if not all(os.path.exists(s) for s in srcs):
        return False
    ims = [Image.open(s).convert("RGBA") for s in srcs]
    out = Image.new("RGBA", (sum(i.width for i in ims), max(i.height for i in ims)), (0, 0, 0, 0))
    x = 0
    for im in ims:
        out.paste(im, (x, 0))
        x += im.width
    out.save(os.path.join(SRC, name + "-source.png"))
    return True


def magpie_clips(m, a):
    perch, up, down, dive = m
    peck, stand, hit, dead = a
    return ({"idle": [stand], "run": [stand, peck], "perch": [perch], "fly": [up, down], "dive": [dive],
             "peck": [stand, peck, stand], "hit": [hit], "death": [hit, dead]},
            {"idle": {"loop": True}, "run": {"loop": True, "fps": 6}, "perch": {"loop": True},
             "fly": {"loop": True, "fps": 8}, "dive": {"loop": True},
             "peck": {"phases": {"startup": [0], "active": [1], "recovery": [1, 2]}}})


def main():
    shown = []
    for name, ratio in PEOPLE.items():
        if exists("n35_" + name):
            shown.append(person(name, ratio))
            if name == "lia" and exists("n35_lia_swing"):
                lia_swing(ratio * 1.1)      # 숙인 자세라 원본이 작게 왔다(몸 74점, 서 있는 그림 85점): 조금 키워 머리 크기를 맞춘다
        else:
            print("없음(건너뜀): n35_" + name)
    if exists("b35_rat_move") and exists("b35_rat_act"):
        # 잿쥐(작은 개만 하다): 옆에서 본 길이 49점(키 24점), 앞·뒤에서 본 몸통의 너비 24점.
        shown.append(beast("rat", "b35_rat_move", "b35_rat_act", (72, 64), (36, 58), rat_clips,
                           {"right": (49, (0, 1, 2, 3), 0), "front": (24, (0, 1, 2, 3), 0)}))
    else:
        print("없음(건너뜀): 잿쥐")
    if exists("b35_magpie_move") and exists("b35_magpie_act"):
        # 등까치(암탉만 하다): 옆에서 앉은 모습의 키 34점, 앞에서 앉은 모습의 키도 34점, 뒷모습은 앞모습과 같은 배율.
        # (2026-11-22 다시 뽑은 앞·뒤: 앞은 통통하고 뒤는 좁고 꼬리가 길어, 둘을 '몸의 너비 20점'으로 맞추면
        #  앞은 참새만 하고 뒤는 1.5배로 커졌다.)
        shown.append(beast("magpie", "b35_magpie_move", "b35_magpie_act", (88, 76), (44, 68), magpie_clips,
                           {"right": (34, (0,), 1), "front": (34, (0,), 1), "up_like_down": True}, match=True))
    else:
        print("없음(건너뜀): 등까치")
    if exists("b47_ashwolf_move") and exists("b47_ashwolf_act"):
        # 재늑대(큰 개만 하다, 소등 짐승 무리): 옆에서 본 길이 68점, 앞·뒤에서 본 몸통의 너비 32점. 프레임 구성은 잿쥐와 같다.
        # 앞모습이 옆모습보다 갈색으로 와서(2026-11-23) 어두운 털빛을 옆모습에 맞춘다(match).
        # 뒷모습은 위에서 내려다본 듯 길고 좁게 왔다: 너비로 맞추면 앞모습의 두 배 키가 된다. 앞모습과 같은 배율(up_like_down).
        shown.append(beast("ashwolf", "b47_ashwolf_move", "b47_ashwolf_act", (100, 84), (50, 78), rat_clips,
                           {"right": (68, (0, 1, 2, 3), 0), "front": (32, (0, 1, 2, 3), 0), "up_like_down": True}, match=True))
    else:
        print("없음(건너뜀): 재늑대")
    stitch_pairs("b48_mother_idle", ["b48_mother_idle_a", "b48_mother_idle_b"])      # 대기 옆모습(둘씩 두 장), 없으면 건너뜀
    if (stitch_pairs("b48_mother_move", ["b48_mother_move_a", "b48_mother_move_b"])
            and stitch_pairs("b48_mother_act", ["b48_mother_act_a", "b48_mother_act_b"])
            and exists("b48_mother_move_down") and exists("b48_mother_act_down")):
        # 재늑대 어미(곰만 하다, M3-10): 옆에서 본 길이 150점(재먹이 135점보다 조금 길다), 앞에서 본 몸통의 너비 60점. 털빛은 옆모습에 맞추고 뒤는 앞과 같은 배율.
        shown.append(beast("ash_mother", "b48_mother_move", "b48_mother_act", (220, 160), (110, 150), mother_clips,
                           {"right": (150, (0, 1, 2, 3), 0), "front": (60, (0, 1, 2, 3), 0), "up_like_down": True, "act_fit": True},
                           match=True))
    else:
        print("없음(건너뜀): 재늑대 어미")
    big = eater()
    if big is not None:
        shown.append(big)
    if "--preview" in sys.argv and shown:
        h = max(f.shape[0] for f in shown)
        row = np.concatenate([np.pad(f, ((h - f.shape[0], 0), (0, 0), (0, 0))) for f in shown], axis=1)
        bg = Image.new("RGBA", (row.shape[1] * 3, row.shape[0] * 3), (104, 156, 80, 255))
        bg.alpha_composite(Image.fromarray(row, "RGBA").resize(bg.size, Image.NEAREST))
        bg.save(sys.argv[sys.argv.index("--preview") + 1])


if __name__ == "__main__":
    main()
