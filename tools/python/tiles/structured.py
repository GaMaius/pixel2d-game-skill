"""결이 있는 무늬(들보가 선 벽, 줄 맞춘 돌, 기와, 이엉, 마루)를 64×64점 무늬 한 장으로 만든다.
규칙: docs/08-art-rules.md 4절. build_tiles.py 가 부른다.

왜 따로 있는가:
 - 풀·흙 같은 무늬는 "가운데는 그대로, 가장자리는 반 바퀴 민 그림으로 갈아 끼우기"로 이어 붙여도 티가 나지 않는다.
   들보·돌의 줄·기와는 그렇게 하면 줄이 어긋난다. 무늬가 되풀이되는 한 주기를 그대로 떼어야 한다.
 - 생성 그림은 그림마다 도트 한 점의 크기가 다르다(8픽셀이 아니다. 가로와 세로가 다른 것도 있다).
   8픽셀로 가정하고 뜨면 점이 겹치거나 빠져 굵기가 섞인다. 그림마다 재서(measure_pitch.py) 그 격자의 가운데를 하나씩 집는다.
 - 한 주기가 64점이 아니면, 가장 덜 눈에 띄는 줄(옆줄과 거의 같은 줄)을 겹치거나 빼서 맞춘다. 고르게 늘이지 않는다 —
   고르게 늘이면 한 점짜리 선이 군데군데 두 점이 된다.
"""
import os

import numpy as np
from PIL import Image

P = 64

# 원본에서 잰 점의 크기(가로, 세로 픽셀). python tools/tiles/measure_pitch.py terrain_<이름> 으로 잰다.
PITCH = {
    "wall_timber": (9.795, 9.35),
    "wall_stone": (13.065, 12.53),
    "roof_tile": (10.435, 8.155),
    "roof_thatch": (10.815, 11.415),
    "woodfloor": (6.145, 6.145),
    "flagstone": (8.045, 8.045),
    "drygrass": (6.085, 6.025),
    "sand": (6.25, 6.06),
}


def edge_profile(im, axis):
    """그 방향으로 줄마다 색이 바뀌는 양. 도트의 금에서 높다."""
    e = np.abs(np.diff(im, axis=axis)).sum(axis=2).sum(axis=1 - axis)
    return np.clip(e - np.median(e), 0, None)


def phase(im, axis, d):
    """점 격자의 금이 놓인 자리(0 이상 d 미만)."""
    e = edge_profile(im, axis)
    x = np.arange(len(e)) + 1.0
    z = (e * np.exp(2j * np.pi * x / d)).sum()
    return (np.angle(z) / (2 * np.pi) * d) % d


def lattice(path, px, py):
    """원본의 점 하나에서 값 하나: 점 격자의 가운데 3×3 픽셀의 가운데값을 집는다."""
    im = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    h, w = im.shape[:2]
    fx, fy = phase(im, 1, px), phase(im, 0, py)
    cx = np.floor(fx + (np.arange(int((w - fx) / px)) + 0.5) * px).astype(int)
    cy = np.floor(fy + (np.arange(int((h - fy) / py)) + 0.5) * py).astype(int)
    cx, cy = cx[(cx >= 1) & (cx < w - 1)], cy[(cy >= 1) & (cy < h - 1)]
    stack = [im[cy + dy][:, cx + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    return np.median(np.stack(stack), axis=0)


def fit(a, target, axis):
    """길이를 target 줄로 맞춘다: 옆줄과 가장 비슷한 줄을 겹치거나(모자랄 때) 뺀다(남을 때). 손댄 줄 곁은 피한다."""
    a = np.moveaxis(a, axis, 0).copy()
    touched = np.zeros(a.shape[0], bool)
    while a.shape[0] != target:
        d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
        cost = np.minimum(np.concatenate([[np.inf], d]), np.concatenate([d, [np.inf]]))
        near = touched | np.roll(touched, 1) | np.roll(touched, -1) | np.roll(touched, 2) | np.roll(touched, -2)
        if not near.all():
            cost = np.where(near, np.inf, cost)
        i = int(np.argmin(cost))
        if a.shape[0] < target:
            a = np.insert(a, i, a[i], axis=0)
            touched = np.insert(touched, i, True)
            touched[i + 1] = True
        else:
            a = np.delete(a, i, axis=0)
            touched = np.delete(touched, i)
            touched[min(i, len(touched) - 1)] = True
    return np.moveaxis(a, 0, axis)


def bounds(a, axis, period, count, lo=0, hi=None):
    """어두운 금(돌 사이의 줄눈, 기와의 골, 판자의 틈)이 period 간격으로 count+1 개 놓인 자리를 찾는다."""
    dark = np.moveaxis(a, axis, 0).mean(axis=(1, 2))
    n = len(dark)
    hi = n - 1 if hi is None else hi
    best, pick = None, None
    for o in np.arange(lo, hi - period * count + 0.001, 0.25):
        idx = np.round(o + np.arange(count + 1) * period).astype(int)
        if idx[-1] > hi:
            break
        s = dark[idx].mean()
        if best is None or s < best:
            best, pick = s, idx
    assert pick is not None, "금을 찾을 자리가 모자라다"
    return [int(v) for v in pick]


def units(a, axis, cuts, each):
    """금에서 금까지를 한 토막으로 보고, 토막마다 each 줄로 맞춘다(돌의 줄·기와가 같은 크기가 되게)."""
    parts = [fit(np.take(a, range(cuts[k], cuts[k + 1]), axis=axis), each, axis) for k in range(len(cuts) - 1)]
    return np.concatenate(parts, axis=axis)


def cyclic_path(e):
    """e(줄, 너비) 를 위에서 아래로 가로지르는, 값의 합이 가장 작은 길(한 줄에 한 칸씩 옆으로). 처음과 끝이 같은 칸이다."""
    n, w = e.shape
    best, pick = None, None
    for start in range(w):
        cost = np.full(w, np.inf)
        cost[start] = e[0, start]
        back = np.zeros((n, w), int)
        for r in range(1, n):
            left = np.concatenate([[np.inf], cost[:-1]])
            right = np.concatenate([cost[1:], [np.inf]])
            stack = np.stack([left, cost, right])
            k = stack.argmin(axis=0)
            back[r] = np.arange(w) + k - 1
            cost = stack.min(axis=0) + e[r]
        if best is None or cost[start] < best:
            best = cost[start]
            path = [start]
            for r in range(n - 1, 0, -1):
                path.append(int(back[r, path[-1]]))
            pick = path[::-1]
    return pick


def quilt(a, ov=16):
    """모양이 제각각인 돌바닥: (64+ov)점을 떼어, 겹치는 띠에서 두 그림이 가장 비슷한 길을 따라 갈아 끼운다(돌이 잘리지 않게)."""
    a = a[:P + ov, :P + ov]
    # 가로: 왼쪽 띠 [0, ov) 와 오른쪽 바깥 띠 [P, P+ov) 는 같은 자리다. 길의 왼쪽은 오른쪽 바깥 것을 쓴다.
    path = cyclic_path(((a[:, :ov] - a[:, P:P + ov]) ** 2).sum(axis=2))
    out = a[:, :P].copy()
    for r, c in enumerate(path):
        out[r, :c] = a[r, P:P + c]
    # 세로: 같은 일을 돌려서 한다.
    path = cyclic_path(((out[:ov] - out[P:P + ov]) ** 2).sum(axis=2).T)
    res = out[:P].copy()
    for c, r in enumerate(path):
        res[:r, c] = out[P:P + r, c]
    return res


def wall_timber(a):
    """회벽에 들보: 들보를 한 칸(32점)에 하나씩 세우고, 가로대를 두 칸에 하나 둔다. 둘 다 칸의 금 위에 걸친다 —
    벽을 어느 칸에서 끊어도 모서리에 반쪽 들보가 선다."""
    lum = a.mean(axis=2)
    mid = (lum.max() + lum.min()) / 2
    wood_col = lum[20:90].mean(axis=0) < mid
    runs, start = [], None
    for x, v in enumerate(np.append(wood_col, False)):
        if v and start is None:
            start = x
        if not v and start is not None:
            runs.append((start, x))
            start = None
    inner = [r for r in runs if r[0] > 4 and r[1] < a.shape[1] - 36]
    assert len(inner) >= 2, f"들보를 찾지 못했다: {runs}"
    plaster_x = int(np.mean([(inner[0][1] + inner[1][0]) / 2]))
    wood_row = lum[:, plaster_x - 6:plaster_x + 6].mean(axis=1) < mid
    sill = a.shape[0]
    while not wood_row[sill - 1]:
        sill -= 1               # 그림 아래에 남는 여백이 있으면 건너뛴다
    top = sill
    while wood_row[top - 1]:
        top -= 1
    sh = sill - top             # 밑도리의 굵기
    body = a[top - (P - sh):top]
    cols = []
    for b0, b1 in inner[:2]:
        bw = b1 - b0
        cols += [body[:, b0:b1], body[:, b1 + 4:b1 + 4 + (P // 2 - bw)]]
    body = np.concatenate(cols, axis=1)
    bw = inner[0][1] - inner[0][0]
    tex = np.concatenate([body, a[top:sill, inner[0][0]:inner[0][0] + P]], axis=0)
    return np.roll(tex, (sh // 2, -(bw // 2)), axis=(0, 1))


def wall_stone(a):
    """줄 맞춘 돌: 돌 하나가 한 칸(32점), 한 줄이 반 칸(16점). 줄마다 제 줄눈에서 시작해 온전한 돌 둘을 떼고, 한 줄 걸러 반 돌씩 민다.
    이끼 낀 아래쪽 줄은 쓰지 않는다(벽 가운데에서 이끼가 되풀이되면 이상하다)."""
    rows = bounds(a, 0, 14.2, 4, hi=int(a.shape[0] * 0.66))
    out = []
    for k in range(4):
        block = a[rows[k]:rows[k + 1]]
        j = bounds(block[2:], 1, 32.0, 2)[0]
        course = fit(block[:, j:j + P], 16, 0)
        out.append(np.roll(course, 16 * (k % 2), axis=1))
    return np.concatenate(out, axis=0)


def roof_tile(a):
    """기와: 한 장이 반 칸(16×16점). 원본은 가로가 12.5점이라, 기와마다 덜 눈에 띄는 세로줄을 겹쳐 16점으로 맞춘다."""
    cols = bounds(a, 1, 12.507, 4)
    rows = bounds(a, 0, 16.0, 4)
    a = a[rows[0]:rows[-1], cols[0]:cols[-1]]
    a = units(a, 1, [c - cols[0] for c in cols], 16)
    return units(a, 0, [r - rows[0] for r in rows], 16)


def roof_thatch(a):
    """이엉: 한 켜가 반 칸(16점). 원본의 한 주기(58×55점)를 그대로 떼어 맞춘다."""
    rows = bounds(a, 0, 13.7, 4)
    a = a[rows[0]:rows[-1], 2:60]
    a = units(a, 0, [r - rows[0] for r in rows], 16)
    return fit(a, P, 1)


def woodfloor(a):
    """마루: 판자 한 장이 13점쯤이라 다섯 장이 두 칸에 든다. 판자마다 제 이음에서 시작해 떼고, 이음이 한 줄로 서지 않게 판자마다 다르게 민다."""
    rows = bounds(a, 0, 13.02, 5, lo=4)
    out = []
    for k in range(5):
        plank = a[rows[k]:rows[k + 1]]
        dark = plank[3:-2].mean(axis=(0, 2))
        limit = np.median(dark) * 0.72
        joints = [x for x in range(4, a.shape[1] - P - 1) if dark[x] < limit and dark[x] <= dark[x - 1] and dark[x] <= dark[x + 1]]
        x0 = joints[len(joints) // 2] if joints else 8
        out.append(np.roll(plank[:, x0:x0 + P], (k * 23 + 9) % P, axis=1))
    return fit(np.concatenate(out, axis=0), P, 0)


def flagstone(a):
    return quilt(a[12:, 12:])


BUILD = {"wall_timber": wall_timber, "wall_stone": wall_stone, "roof_tile": roof_tile, "roof_thatch": roof_thatch,
         "woodfloor": woodfloor, "flagstone": flagstone}


def texture(src_dir, name):
    """결이 있는 지형의 64×64점 무늬(색은 원본 그대로, float). 이 방법을 쓰지 않는 지형이면 None."""
    if name not in BUILD:
        return None
    px, py = PITCH[name]
    tex = BUILD[name](lattice(os.path.join(src_dir, f"terrain_{name}-source.png"), px, py))
    assert tex.shape[:2] == (P, P), (name, tex.shape)
    return tex
