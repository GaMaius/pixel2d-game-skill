"""재먹이의 묶음: 옆모습 두 프레임씩(e35_<동작>_a, _b)·앞뒤 네 프레임 시트를 몸만 남기고, 크기와 털빛을 맞춘다.

2026-11-24 build_cast.py 에서 나눔(docs/09 1절). 공용 도우미는 cast_kit.
"""
import os

import numpy as np

import dots  # noqa: E402
from cast_kit import (SRC, area, bbox, exists, place, rescale, sheet_frames, view_rows,  # noqa: E402
                      write)


EATER_CLIPS = ("move", "swipe", "pounce", "feed")


def body_only(f):
    """몸에서 떨어져 떠 있는 것(입김, 튄 조각)을 지운다. 가장 큰 덩어리와, 그 5분의 1 넘는 덩어리만 남긴다.
    입김은 프레임마다 자리가 달라 깜박이고, 줄이면 회색 돌멩이처럼 보인다. 필요하면 엔진이 효과로 그린다."""
    from scipy import ndimage
    # 입김의 점: 밝고 푸르스름한 잿빛(파랑이 빨강보다 세다). 코끝에 붙어 있으면 덩어리로는 못 가려내므로 색으로 먼저 지운다.
    # 다만 얼굴의 흰 줄도 시트에 따라 푸르스름하다. 둘레의 절반 넘게가 빈 곳인 조각(몸 밖으로 삐져나온 것)만 지운다.
    rgb = f[..., :3].astype(np.int32)
    solid = f[..., 3] > 0
    changed = False
    cand, m = ndimage.label(solid & (rgb.max(axis=2) >= 140) & (rgb[..., 2] >= rgb[..., 0] + 6))
    for i in range(1, m + 1):
        part = cand == i
        ring = ndimage.binary_dilation(part, iterations=1) & ~part
        if ring.sum() and (ring & ~solid).sum() >= ring.sum() * 0.5:
            if not changed:
                f, changed = f.copy(), True
            f[part] = 0
    labels, n = ndimage.label(f[..., 3] > 0)
    if n == 0:
        return f
    sizes = np.atleast_1d(ndimage.sum(f[..., 3] > 0, labels, range(1, n + 1)))
    keep = np.isin(labels, [i + 1 for i, v in enumerate(sizes) if v >= sizes.max() * 0.2])
    g = f.copy()
    g[~keep] = 0
    ys, xs = np.nonzero(keep)
    return g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def fur_mask(f):
    """털로 볼 점: 채도가 낮고 아주 밝지는 않은 것. 갈비뼈 사이의 불빛, 발톱, 입김은 뺀다."""
    rgb = f[..., :3].astype(np.float32)
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    return (f[..., 3] > 0) & ((mx - mn) / np.maximum(mx, 1.0) < 0.38) & (mx < 190)


def fur_stats(frames):
    px = np.concatenate([f[fur_mask(f)][:, :3] for f in frames]).astype(np.float32)
    return px.mean(axis=0), px.std(axis=0)


def match_fur(frames, ref):
    """시트마다 털 색이 조금씩 다르게 그려져 온다(갈색 기, 잿빛). 섞어 쓰면 걸을 때 색이 깜박인다.
    털의 점만 기준 시트의 밝기·색 분포에 맞춘다(채널별 평균과 표준편차)."""
    mean, std = fur_stats(frames)
    out = []
    for f in frames:
        g = f.copy()
        k = fur_mask(f)
        v = (f[..., :3].astype(np.float32) - mean) / np.maximum(std, 1.0) * ref[1] + ref[0]
        g[..., :3][k] = v[k].clip(0, 255).astype(np.uint8)
        out.append(g)
    return out


def eater():
    """재먹이. 옆모습은 길어서 한 장에 두 프레임씩(e35_<동작>_a, _b), 앞·뒤는 한 장에 네 프레임(e35_<동작>_down, _up).
    시트마다 그려진 크기와 털 색이 다르다. 크기는: 한 방향 안에서는 실루엣의 넓이로 걷는 시트에 맞추고(자세에 따라 넓이가
    달라지므로 ±15% 안에서만), 방향끼리는 "앞에서 본 너비 = 옆에서 본 키"로 맞추고, 어느 시트도 키우지 않도록 전체를
    가장 작게 그려진 시트에 맞춘다. 털 색은 옆모습 걷기의 첫 시트에 맞춘다."""
    if not all(exists(f"e35_{c}_{h}") for c in EATER_CLIPS for h in "ab"):
        print("없음(건너뜀): 재먹이의 새 그림. 예전 그림(tools/pixelfactory/build_world_sprites.py)이 남는다")
        return None
    # 잿숨(e36_breath_*, ChatGPT 웹으로 뽑음): 앞발은 땅에 둔 채 머리를 젖히고 가슴이 붉게 부푼다. 예전에는 할퀴기의 준비
    # 자세(앞발 들기)를 빌려 써서, 받아넘길 수 없는 잿숨과 받아넘길 수 있는 할퀴기를 그림으로 가를 수 없었다.
    clips = EATER_CLIPS + (("breath",) if all(exists(f"e36_breath_{h}") for h in ("a", "b", "down", "up")) else ())
    # 대기(e37_idle_*, 2026-11-26 make_batch_eater_idle.py): 숨 쉬며 갈비뼈 불빛이 밝아졌다 어두워지는 넷. 없으면 걷기 첫 장.
    has_idle = all(exists(f"e37_idle_{h}") for h in ("a", "b", "down", "up"))
    clips = clips + (("idle",) if has_idle else ())
    pre = {c: "e36" if c == "breath" else "e37" if c == "idle" else "e35" for c in clips}
    sheets = {"right": [(c, f"{pre[c]}_{c}_{h}", 2) for c in clips for h in "ab"]}
    for view in ("down", "up"):
        if all(exists(f"{pre[c]}_{c}_{view}") for c in clips):
            sheets[view] = [(c, f"{pre[c]}_{c}_{view}", 4) for c in clips]
    nat = {name: [body_only(f) for f in dots.split_dots(dots.native(os.path.join(SRC, name + "-source.png")), n=n)]
           for items in sheets.values() for c, name, n in items}
    # 한 방향 안에서: 걷기 시트를 기준으로 삼는다. 걷기 시트가 두 장(옆모습)이면 더 작게 그려진 쪽이 기준이다 —
    # 걷는 동안, 또 걷다가 할퀼 때 몸이 커졌다 작아졌다 하면 안 된다. 기준보다 크게 그려진 시트를 기준에 맞춰 줄인다.
    # 조금(15% 안쪽) 줄일 때는 가장 가까운 점 집기를 쓴다: 열 줄에 한 줄쯤 빠질 뿐이라 털 덩어리에서는 티가 나지 않고,
    # 색을 다시 고르지 않으니 흐려지지 않는다. 많이 줄일 때만 배치물과 같은 방법(dots.snap)을 쓴다.
    # 웅크리거나 엎드린 자세는 넓이가 작게 나오는데, 그것은 작게 그려진 것이 아니므로 키우지 않는다.
    ratio = {}
    for view, items in sheets.items():
        walk = min(float(np.mean([area(f) for f in nat[name]])) for c, name, n in items if c == "move")
        walk_fur = min(float(np.mean([fur_mask(f).sum() for f in nat[name]])) for c, name, n in items if c == "move")
        for c, name, n in items:
            if c == "breath":
                # 잿숨은 뿜는 불길이 넓이에 들어가 크게 잡힌다: 털의 넓이로 견준다.
                r = float(np.sqrt(walk_fur / np.mean([fur_mask(f).sum() for f in nat[name]])))
            else:
                r = float(np.sqrt(walk / np.mean([area(f) for f in nat[name]])))
            if c == "idle" and r > 1.03:
                # 대기 시트는 걷기 시트를 붙여 뽑아도 더 촘촘한 점으로 온다: 키우지 않고 더 촘촘한 간격으로 다시 집는다(규칙집 4.13).
                nat[name] = [body_only(f) for f in dots.split_dots(
                    dots.native(os.path.join(SRC, name + "-source.png"), dots.NATIVE / r), n=n)]
                print(f"   재먹이 대기 {name}: 간격 {dots.NATIVE / r:.2f}픽셀로 집음")
                r = 1.0
            ratio[name] = r if r < 0.97 else 1.0
    # 방향끼리: 앞·뒤에서 본 몸통의 너비는 옆에서 본 키의 0.8배쯤이다(어깨가 넓고 낮은 짐승). 넓게 그려진 것만 줄인다.
    side_h = float(np.median([bbox(f)[1] * ratio[name] for c, name, n in sheets["right"] if c == "move" for f in nat[name]]))
    for view, items in sheets.items():
        if view == "right":
            continue
        w = float(np.median([bbox(f)[0] * ratio[name] for c, name, n in items if c == "move" for f in nat[name]]))
        k = 0.8 * side_h / w
        if k > 1.2:
            print(f"   주의: 재먹이 {view} 은(는) 좁게 그려져 왔다(너비 {w:.0f}점, 옆에서 본 키 {side_h:.0f}점). 키우면 점이 굵어지므로 그대로 쓴다")
        k = k if k < 0.92 else 1.0
        for c, name, n in items:
            ratio[name] *= k
    top = 1.0
    frames, ref = {}, None
    for view, items in sheets.items():
        by = {c: [] for c in clips}
        for c, name, n in items:
            r = ratio[name] / top
            fr = rescale(nat[name], r) if r >= 0.85 else [body_only(f) for f in sheet_frames(name, r, n)]
            if ref is None:
                ref = fur_stats(fr)             # 옆모습 걷기의 첫 시트
            by[c] += match_fur(fr, ref)
        frames[view] = by
        print(f"   재먹이 {view}: 원본의", [round(ratio[name] / top, 2) for c, name, n in items], "배")
    order = list(frames)
    flat = [f for v in order for c in clips for f in frames[v][c]]
    w = max(bbox(f)[0] for f in flat)
    h = max(bbox(f)[1] for f in flat)
    cw, ch = (w + 12) // 2 * 2, (h + 12) // 2 * 2
    px, py = cw // 2, ch - 6
    done = dots.polish([place(f, cw, ch, px, py) for f in flat], colors=28, pad=False)
    nc = len(clips)
    by = {v: {c: done[(i * nc + k) * 4:(i * nc + k) * 4 + 4] for k, c in enumerate(clips)} for i, v in enumerate(order)}
    has_breath = "breath" in clips

    def clip(pick):
        return view_rows({v: pick(by[v]) for v in order})

    write("eater", (cw, ch), (px, py), {
        "idle": clip(lambda f: f["idle"] if has_idle else [f["move"][0]]),
        "run": clip(lambda f: f["move"]),
        "swipe": clip(lambda f: f["swipe"]),
        "pounce": clip(lambda f: f["pounce"]),
        "breath": clip(lambda f: f["breath"] if has_breath else [f["swipe"][0], f["pounce"][3], f["move"][0]]),
        "feed": clip(lambda f: f["feed"][:2]),
        "choked": clip(lambda f: [f["feed"][2], f["feed"][3], f["feed"][3], f["feed"][3]]),
        "inhale": clip(lambda f: [f["breath"][0]] if has_breath else [f["pounce"][3], f["swipe"][0]]),
        "hit": clip(lambda f: [f["pounce"][3]]),
        "death": clip(lambda f: f["feed"][2:]),
    }, {
        "idle": {"loop": True, "fps": 3}, "run": {"loop": True, "fps": 7},
        "swipe": {"phases": {"startup": [0], "active": [1], "recovery": [2, 3]}},
        "pounce": {"phases": {"startup": [0], "active": [1], "recovery": [2, 3]}},
        "breath": {"phases": {"startup": [0], "active": [1], "recovery": [2, 3] if has_breath else [1, 2]}},
        "feed": {"loop": True, "fps": 3}, "choked": {"loop": True, "fps": 1.5}, "inhale": {"loop": True, "fps": 4},
    })
    print("   방향:", order, "칸", (cw, ch))
    return by["right"]["move"][0]
