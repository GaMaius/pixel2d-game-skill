"""도트 규칙의 공통 도구. 규칙의 글은 docs/08-art-rules.md 에 있다. 여기 숫자가 그 규칙의 원본이다.

 - 도트 한 점 = 화면 2픽셀(DOT). 화면은 960×540점. 타일 한 칸 = 32점(= 화면 64픽셀).
 - 바닥(지형 타일)의 색은 assets/palette/arcana.json 의 색만 쓴다(이 파일은 한 번 정하고 고정한다).
 - 인물·짐승·배치물은 생성 그림의 제 색을 지킨다(묶음마다 16~28색). 공통 팔레트로 누르면 명암이 죽는다.
 - 생성한 그림은 그대로 쓰지 않는다. 점 격자로 옮긴다(snap): 칸마다 가장 많이 나온 색을 고르고, 섞지 않는다.
   바깥 테와 안쪽 선은 한 색(LINE)으로 다시 긋고, 외톨이 점을 메운다. 흐린 선과 얼룩이 "생성 그림 티"의 원인이다.
"""
import io
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOT = 2                 # 도트 한 점이 화면에서 차지하는 픽셀
TILE = 32               # 타일 한 칸(점) = 화면 64픽셀
PALETTE_PATH = os.path.join(ROOT, "assets", "palette", "arcana.json")
OUTLINE = (23, 19, 28)  # 바깥 테의 색(팔레트에 반드시 들어 있다)

_pal = None


def palette():
    """(N, 3) 배열."""
    global _pal
    if _pal is None:
        cols = json.load(io.open(PALETTE_PATH, encoding="utf-8"))["colors"]
        _pal = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cols], np.int32)
    return _pal


def to_palette(rgb):
    """(…, 3) 색을 팔레트의 가장 가까운 색으로. 밝기 차이를 조금 더 무겁게 본다."""
    pal = palette()
    flat = rgb.reshape(-1, 3).astype(np.int32)
    w = np.array([3, 4, 2], np.int32)
    idx = np.empty(len(flat), np.int32)
    for s in range(0, len(flat), 65536):
        d = ((flat[s:s + 65536, None, :] - pal[None, :, :]) ** 2 * w).sum(axis=2)
        idx[s:s + 65536] = d.argmin(axis=1)
    return idx.reshape(rgb.shape[:-1])


def from_index(idx):
    return palette()[idx].astype(np.uint8)


def outline(img):
    """빈 점 가운데 위아래좌우에 찬 점이 있는 곳에 테를 두른다. 그림의 가장자리를 넘지는 않는다."""
    filled = img[..., 3] > 0
    edge = np.zeros_like(filled)
    edge[1:, :] |= filled[:-1, :]
    edge[:-1, :] |= filled[1:, :]
    edge[:, 1:] |= filled[:, :-1]
    edge[:, :-1] |= filled[:, 1:]
    out = img.copy()
    out[edge & ~filled] = OUTLINE + (255,)
    return out


def dotify(img, factor=DOT, edge=True):
    """화면 픽셀로 그려진 RGBA 그림(가로·세로가 factor 의 배수)을 점 격자로 줄인다.
    칸마다: 찬 픽셀이 절반을 넘으면 찬 점이고, 색은 그 칸에서 가장 많이 나온 팔레트 색이다(섞지 않는다)."""
    h, w = img.shape[0] // factor, img.shape[1] // factor
    img = img[:h * factor, :w * factor]
    idx = to_palette(img[..., :3])
    a = img[..., 3] >= 128
    idx_b = idx.reshape(h, factor, w, factor).transpose(0, 2, 1, 3).reshape(h, w, -1)
    a_b = a.reshape(h, factor, w, factor).transpose(0, 2, 1, 3).reshape(h, w, -1)
    out = np.zeros((h, w, 4), np.uint8)
    n = len(palette())
    solid = a_b.sum(axis=2) * 2 > factor * factor
    ys, xs = np.nonzero(solid)
    for y, x in zip(ys, xs):
        votes = np.bincount(idx_b[y, x][a_b[y, x]], minlength=n)
        # 테의 색은 어디에나 조금씩 섞여 있어 표를 깎는다: 안쪽 색이 이기게 한다.
        dark = to_palette(np.array([OUTLINE]))[0]
        if votes.sum() - votes[dark] > 0:
            votes[dark] //= 3
        out[y, x, :3] = palette()[votes.argmax()]
        out[y, x, 3] = 255
    return outline(out) if edge else out


SS = 3                  # 점으로 옮기기 전에 한 점을 SS×SS 로 넉넉히 떠 둔다(원본의 선이 뭉개지지 않게)
Q = DOT * SS            # 작업 그림에서 한 점이 차지하는 픽셀
LINE = (34, 26, 32)     # 바깥 테와 안쪽 선의 색. 모든 인물·짐승·물건이 같은 색을 쓴다


def snap(frames, colors=24, k=Q, clean=True):
    """작업 그림(한 점 = k×k 픽셀)의 RGBA 프레임들을 점 격자로 옮긴다. 생성 그림 특유의 흐린 선을 걷어 낸다.

    한 묶음의 프레임은 같은 색 목록(colors 색)을 쓴다. 칸마다:
      - 찬 픽셀이 절반 이상이면 찬 점이다.
      - 어두운 선의 픽셀이 칸의 절반 가까이(46%)면 그 점은 선이다(가는 선이 밝은 색에 묻혀 사라지지 않게).
      - 아니면 선이 아닌 색 가운데 가장 많이 나온 색이다. 평균 내어 섞지 않는다.
    그다음(clean):
      - 혼자 떨어진 점과 한 점짜리 구멍을 지운다.
      - 바깥 테를 한 색(LINE)으로 다시 긋는다. 가장자리의 점이 이미 어두우면 그 점을 테로 삼고,
        밝으면(칼날, 살빛) 그 바깥쪽 빈 점에 테를 놓는다. 끊긴 데 없이 한 점 굵기로 이어진다.
      - 안쪽 선은 제 어두운 색을 지킨다(전부 한 색으로 칠하면 눈·입이 뭉쳐 얼굴이 무거워진다).
      - 둘레와 색이 다른 외톨이 점은 둘레의 색으로 메운다.
    """
    px = np.concatenate([f[f[..., 3] >= 128][:, :3] for f in frames])
    if len(px) == 0:
        return [np.zeros((f.shape[0] // k, f.shape[1] // k, 4), np.uint8) for f in frames]
    pal_img = Image.fromarray(px.reshape(1, -1, 3), "RGB").quantize(colors=colors, method=Image.MEDIANCUT, kmeans=4)
    pal = np.array(pal_img.getpalette()[:colors * 3]).reshape(-1, 3)
    lum = pal @ np.array([0.299, 0.587, 0.114])
    plum = px @ np.array([0.299, 0.587, 0.114])
    # 선으로 볼 만큼 어두운 색: 그림에서 가장 어두운 축(아래 16%)이면서 가운데 밝기의 절반 아래.
    dark_thr = min(np.percentile(plum, 16) + 6.0, np.median(plum) * 0.55)
    is_dark = lum <= dark_thr
    out = []
    for f in frames:
        h, w = f.shape[0] // k, f.shape[1] // k
        f = f[:h * k, :w * k]
        idx = np.array(Image.fromarray(f[..., :3], "RGB").quantize(palette=pal_img, dither=Image.NONE))
        ib = idx.reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, -1)
        ab = (f[..., 3] >= 128).reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, -1)
        counts = np.stack([((ib == c) & ab).sum(axis=2) for c in range(len(pal))], axis=2)      # (h, w, 색)
        total = ab.sum(axis=2)
        solid = total * 2 >= k * k
        dark_n = counts[..., is_dark].sum(axis=2)
        light = counts.copy()
        light[..., is_dark] = 0
        pick_light = light.argmax(axis=2)
        dark_only = counts.copy()
        dark_only[..., ~is_dark] = 0
        pick_dark = dark_only.argmax(axis=2)
        line = solid & (dark_n >= np.maximum(1, total) * 0.46) if is_dark.any() else np.zeros_like(solid)
        line |= solid & (light.sum(axis=2) == 0)
        pick = np.where(line, pick_dark, pick_light)
        rim = np.zeros_like(solid)
        if clean:
            solid, pick, line, rim = _clean(solid, pick, line)
        d = np.zeros((h, w, 4), np.uint8)
        d[solid, :3] = pal[pick[solid]]
        d[rim, :3] = LINE                      # 바깥 테만 한 색으로. 안쪽 선은 제 어두운 색을 지킨다(얼굴이 무거워지지 않게)
        d[solid, 3] = 255
        out.append(d)
    return out


def _nb4(m):
    """위·아래·왼쪽·오른쪽 이웃의 값(가장자리 밖은 False)."""
    up = np.zeros_like(m); up[1:] = m[:-1]
    dn = np.zeros_like(m); dn[:-1] = m[1:]
    lf = np.zeros_like(m); lf[:, 1:] = m[:, :-1]
    rt = np.zeros_like(m); rt[:, :-1] = m[:, 1:]
    return up, dn, lf, rt


def _clean(solid, pick, line, fill_lone=True):
    # 1) 혼자 떨어진 점은 지우고, 사방이 막힌 한 점짜리 구멍은 메운다.
    n = sum(x.astype(int) for x in _nb4(solid))
    solid = solid & (n >= 1)
    hole = ~solid & (sum(x.astype(int) for x in _nb4(solid)) == 4)
    if hole.any():
        up = np.roll(pick, 1, axis=0)
        pick = np.where(hole, up, pick)
        line = line & ~hole
        solid = solid | hole
    # 2) 바깥 테: 가장자리의 점이 어두우면 그 점이 테, 밝으면 바깥쪽 빈 점에 테를 놓는다.
    empty_near = np.zeros_like(solid)
    for x in _nb4(~solid):
        empty_near |= x
    # 그림의 테두리에 닿은 점도 가장자리다.
    edge = solid & empty_near
    edge[0, :] |= solid[0, :]; edge[-1, :] |= solid[-1, :]; edge[:, 0] |= solid[:, 0]; edge[:, -1] |= solid[:, -1]
    bright_edge = edge & ~line
    grow = np.zeros_like(solid)
    for x in _nb4(bright_edge):
        grow |= x
    grow &= ~solid
    solid = solid | grow
    line = line | grow
    rim = (edge & ~bright_edge) | grow
    # 3) 외톨이 점(사방 어느 이웃과도 색이 다른 안쪽 점)은 가장 흔한 이웃 색으로 메운다.
    inner = solid & ~line
    same = np.zeros_like(solid)
    nbs = []
    for sh in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        q = np.roll(pick, sh[0], axis=sh[1])
        ok = np.roll(inner, sh[0], axis=sh[1])
        same |= ok & (q == pick)
        nbs.append((q, ok))
    lone = inner & ~same
    if fill_lone and lone.any():
        q0, ok0 = nbs[0]
        fill = pick.copy()
        for q, ok in nbs:                         # 이웃 가운데 안쪽 점인 것의 색(뒤의 것이 덮는다 — 왼쪽·위가 남는다)
            fill = np.where(lone & ok, q, fill)
        pick = fill
    return solid, pick, line, rim


NATIVE = 8.044          # 생성 그림에서 도트 한 점이 차지하는 픽셀(2172×724 시트 = 270×90점)


def native(path, pitch=None):
    """생성 그림을 그 그림의 도트 격자 그대로 옮긴다: 원본의 한 점 = 우리의 한 점. 줄이지도 늘리지도 않는다.

    생성 그림은 도트 한 점이 약 8픽셀인 큰 그림이다. 이것을 다른 크기로 줄이면 눈·입·단추 같은 작은 것이
    이웃과 섞여 뭉개진다(2026-11-17 에 겪은 일). 그래서 인물과 짐승은 줄이지 않고, 점마다 그 가운데의 색을 집는다.
    """
    im = np.array(Image.open(path).convert("RGBA"))
    h, w = im.shape[:2]
    # pitch: 그 그림의 한 점이 몇 픽셀인지(잰 값). ChatGPT 의 3:2 그림(1536×1024)은 약 6.15픽셀로 와서, 8.044 로 집으면
    # 점 넷 가운데 하나를 건너뛰어 눈·입이 뭉개졌다(단우, 2026-11-22). 재는 법: tools/tiles/measure_pitch.py
    step = pitch or NATIVE
    rows, cols = int(round(h / step)), int(round(w / step))
    ys = ((np.arange(rows) + 0.5) * h / rows).astype(int)
    xs = ((np.arange(cols) + 0.5) * w / cols).astype(int)
    # 가운데 3×3 픽셀의 가운뎃값: 점의 가장자리에 낀 흐린 픽셀을 피한다.
    acc = [im[(ys + dy).clip(0, h - 1)][:, (xs + dx).clip(0, w - 1)] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    out = np.median(np.stack(acc, 0), axis=0).astype(np.uint8)
    out[..., 3] = np.where(out[..., 3] >= 128, 255, 0)
    out[out[..., 3] == 0] = 0
    return out


def split_dots(arr, n=4, min_size=3):
    """점 그림 시트를 n 프레임으로 나눈다. 이어진 덩어리를 그 중심이 놓인 칸에 넣는다(칼끝·꼬리가 옆 칸으로 새지 않게)."""
    from scipy import ndimage
    mask = arr[..., 3] > 0
    labels, cnt = ndimage.label(mask)
    cell_w = arr.shape[1] / float(n)
    owner = np.zeros(cnt + 1, int)
    for i, (_cy, cx) in enumerate(ndimage.center_of_mass(mask, labels, range(1, cnt + 1)), start=1):
        owner[i] = min(n - 1, int(cx // cell_w))
    sizes = ndimage.sum(mask, labels, range(1, cnt + 1))
    frames = []
    for k in range(n):
        keep = np.isin(labels, [i for i in range(1, cnt + 1) if owner[i] == k and sizes[i - 1] >= min_size])
        ys, xs = np.nonzero(keep)
        crop = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        crop[~keep[ys.min():ys.max() + 1, xs.min():xs.max() + 1]] = 0
        frames.append(crop)
    return frames


def resize_nearest(frame, ratio):
    """점 그림의 크기를 조금 맞출 때만 쓴다(같은 인물의 동작 시트끼리 키를 맞추기). 섞지 않고 가장 가까운 점을 집는다."""
    h, w = frame.shape[:2]
    size = (max(1, int(round(w * ratio))), max(1, int(round(h * ratio))))
    return np.array(Image.fromarray(frame, "RGBA").resize(size, Image.NEAREST))


def polish(frames, colors=26, pad=True):
    """점 그림들을 한 색 목록으로 맞추고 바깥 테를 한 색(LINE)으로 긋는다. 안쪽은 건드리지 않는다.
    pad 가 참이면 테가 놓일 자리로 사방에 한 점씩 여유를 둔다(그림이 가장자리까지 차 있을 때)."""
    px = np.concatenate([f[f[..., 3] > 0][:, :3] for f in frames])
    pal_img = Image.fromarray(px.reshape(1, -1, 3), "RGB").quantize(colors=colors, method=Image.MEDIANCUT, kmeans=4)
    pal = np.array(pal_img.getpalette()[:colors * 3]).reshape(-1, 3)
    wgt = np.array([0.299, 0.587, 0.114])
    lum, plum = pal @ wgt, px @ wgt
    dark_thr = min(np.percentile(plum, 16) + 6.0, np.median(plum) * 0.55)
    out = []
    for f in frames:
        g = np.pad(f, ((1, 1), (1, 1), (0, 0))) if pad else f
        idx = np.array(Image.fromarray(np.ascontiguousarray(g[..., :3]), "RGB").quantize(palette=pal_img, dither=Image.NONE)).astype(int)
        solid = g[..., 3] > 0
        line = solid & (lum[idx] <= dark_thr)
        solid, idx, line, rim = _clean(solid, idx, line, fill_lone=False)
        d = np.zeros(g.shape, np.uint8)
        d[solid, :3] = pal[idx[solid]]
        d[rim, :3] = LINE
        d[solid, 3] = 255
        out.append(d)
    return out


# 한 화면으로 녹이기(셀아웃·바닥의 색 사다리)는 tone.py 로 나눴다(2026-12-04). 쓰는 쪽은 그대로 dots.selout … 으로 부른다.
from tone import _hsv, _rgb, luma, deep, selout, ramp_of, ground_tone  # noqa: E402,F401


# 숨 쉬는 대기(2026-11-23): 서 있는 사람이 한 장짜리 그림이라 굳은 인형처럼 보였다. 새로 그리지 않고, 몸의 위쪽
# (머리·어깨·가슴)을 한 점 내린 둘째 장을 만든다. 그 아래(허리·다리)는 그대로라 발은 땅에 붙어 있다.
BREATH_LIFT = 0.42        # 그림 높이에서 내려 앉는 위쪽의 몫
BREATH_FPS = 0.8          # 한 장에 1.25초, 한 번 숨 쉬는 데 2.5초


def breathe(img, lift=BREATH_LIFT):
    """숨을 내쉰 대기 프레임: 그려진 몸의 위 lift 몫을 한 점 아래로 옮긴다(가장 아랫줄을 덮어쓴다)."""
    a = img[..., 3] > 0
    ys = np.nonzero(a.any(axis=1))[0]
    out = img.copy()
    if len(ys) < 8:
        return out
    y0, y1 = int(ys.min()), int(ys.max())
    cut = y0 + int((y1 - y0) * lift)
    out[y0 + 1:cut + 1] = img[y0:cut]
    out[y0] = 0
    return out


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img, "RGBA" if img.shape[2] == 4 else "RGB").save(path)
