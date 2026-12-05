"""타일 재료 만들기의 공용: 경로, 점 크기, 생성 그림을 떼어 내고 점으로 옮기는 도우미."""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # tools/tiles
for _p in (HERE, os.path.join(HERE, "..", "pixelfactory"), os.path.join(HERE, "..", "dots")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from build_world_sprites import shrink, split  # noqa: E402,F401  (다른 모듈이 여기서 가져간다)
import dots  # noqa: E402
import structured  # noqa: E402,F401

ROOT = dots.ROOT
SRC = os.path.join(ROOT, "assets_src", "2d", "pixelfactory")
TILES = os.path.join(ROOT, "assets", "tiles")
PROPS = os.path.join(ROOT, "assets", "props")
K = dots.DOT
Q = dots.Q        # 작업 그림에서 한 점이 차지하는 픽셀(점으로 옮기기 전)
T = dots.TILE     # 타일 한 칸(점)
P = T * 2         # 무늬가 되풀이되는 크기(점)


def split_cells(sheet, n):
    """시트를 n 칸으로 나눈다(build_world_sprites.split 과 같은 방법: 이어진 덩어리를 그 중심이 놓인 칸에 넣는다)."""
    im = np.array(Image.open(os.path.join(SRC, sheet + "-source.png")).convert("RGBA"))
    mask = im[..., 3] > 24
    labels, count = ndimage.label(mask)
    cell_w = im.shape[1] / float(n)
    centers = ndimage.center_of_mass(mask, labels, range(1, count + 1))
    sizes = ndimage.sum(mask, labels, range(1, count + 1))
    frames = []
    for k in range(n):
        ids = [i + 1 for i, (cy, cx) in enumerate(centers) if min(n - 1, int(cx // cell_w)) == k and sizes[i] >= 12]
        keep = np.isin(labels, ids)
        ys, xs = np.nonzero(keep)
        crop = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        crop[~keep[ys.min():ys.max() + 1, xs.min():xs.max() + 1]] = 0
        frames.append(crop)
    return frames


def base_x(frame):
    h = frame.shape[0]
    rows = frame[int(h * 0.92):, :, 3] > 0
    xs = np.nonzero(rows.any(axis=0))[0]
    return (xs.min() + xs.max()) / 2.0 if len(xs) else frame.shape[1] / 2.0


def whole(sheet):
    """한 장에 하나만 그려진 그림(건물): 찬 곳만 잘라 낸다."""
    im = np.array(Image.open(os.path.join(SRC, sheet + "-source.png")).convert("RGBA"))
    ys, xs = np.nonzero(im[..., 3] > 24)
    return [im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]]


def despeckle(frames, tol=12, jump=40, dark=40):
    """어둠 속의 얼룩을 지운다. 생성 그림의 흐린 얼룩이 점 격자로 옮겨지면, 어둠이 거의 같은 짙은 색 여럿으로 갈리고
    그 가운데 밝은 점 하나가 남는다(열린 돌문의 안쪽, 2026-11-22).
     - 아주 짙은 점(가장 밝은 채널 < dark)은 그 그림에서 가장 흔한 짙은 색 하나로 맞춘다.
     - 둘레 여덟 칸이 거의 한 색(채널 차 tol 이하)인데 혼자 jump 넘게 다른 외톨이 점은 둘레의 색으로 메운다.
    한 점짜리 반짝임은 일부러 그리는 세부라 모든 물건에 걸지 않고, 필요한 것에만 건다(PROP_LIST 의 despeckle)."""
    out = []
    for f in frames:
        g = f.copy().astype(np.int16)
        h, w = g.shape[:2]
        # 안쪽에 뚫린 투명한 구멍(가장자리와 이어지지 않은 투명 점)은 메운다. 테 긋기(selout)가 구멍 둘레에 밝은 테를 그렸다.
        clear = g[..., 3] == 0
        outside = np.zeros_like(clear)
        stack = [(y, x) for y in range(h) for x in (0, w - 1) if clear[y, x]] +                 [(y, x) for x in range(w) for y in (0, h - 1) if clear[y, x]]
        for y, x in stack:
            outside[y, x] = True
        while stack:
            y, x = stack.pop()
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and clear[yy, xx] and not outside[yy, xx]:
                    outside[yy, xx] = True
                    stack.append((yy, xx))
        holes = clear & ~outside
        if holes.any():
            g[holes] = (0, 0, 0, 255)                     # 아래에서 가장 흔한 짙은 색으로 맞춰진다
        solid = g[..., 3] > 0
        darkm = solid & (g[..., :3].max(axis=2) < dark)
        if darkm.any():
            cols, counts = np.unique(g[darkm][:, :3], axis=0, return_counts=True)
            base = cols[counts.argmax()]
            g[darkm, :3] = base
            # 어둠에 둘러싸인 작은 밝은 덩어리(세 점 이하)도 어둠으로 메운다(외톨이 점이 둘 붙어 있으면 아래 검사로는 안 잡힌다).
            light = solid & ~darkm
            seen = np.zeros_like(light)
            for y0 in range(h):
                for x0 in range(w):
                    if not light[y0, x0] or seen[y0, x0]:
                        continue
                    comp, stack = [], [(y0, x0)]
                    seen[y0, x0] = True
                    while stack:
                        y, x = stack.pop()
                        comp.append((y, x))
                        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                            if 0 <= yy < h and 0 <= xx < w and light[yy, xx] and not seen[yy, xx]:
                                seen[yy, xx] = True
                                stack.append((yy, xx))
                    if len(comp) > 3:
                        continue
                    cs = set(comp)
                    ring = [(y + dy, x + dx) for y, x in comp for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                            if (y + dy, x + dx) not in cs]
                    if all(0 <= yy < h and 0 <= xx < w and darkm[yy, xx] for yy, xx in ring):
                        for y, x in comp:
                            g[y, x, :3] = base
        res = g.copy()
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if g[y, x, 3] == 0:
                    continue
                ring = np.delete(g[y - 1:y + 2, x - 1:x + 2].reshape(9, 4), 4, axis=0)
                if (ring[:, 3] == 0).any():
                    continue
                med = np.median(ring[:, :3], axis=0)
                if np.abs(ring[:, :3] - med).max() <= tol and np.abs(g[y, x, :3] - med).max() > jump:
                    res[y, x, :3] = ring[np.abs(ring[:, :3] - med).sum(axis=1).argmin(), :3]
        out.append(res.astype(np.uint8))
    return out


def sway(img):
    """한 장으로 뽑은 나무를 흔든다: 수관(위쪽 55%)만 한 점씩 좌우로 옮긴다. 0 → +1 → 0 → -1.
    점 그림 위에서 한 점 단위로 옮기므로 점이 뭉개지지 않는다(고전 게임의 흔들리는 나무와 같은 방법)."""
    ys = np.nonzero((img[..., 3] > 0).any(axis=1))[0]
    cut = ys.min() + int((ys.max() - ys.min()) * 0.55)
    frames = []
    for dx in (0, 1, 0, -1):
        f = img.copy()
        if dx:
            f[:cut] = np.roll(img[:cut], dx, axis=1)
        frames.append(f)
    return frames


def flicker(img):
    """한 장으로 뽑은 불(화덕, 켜진 길등)을 깜박이게 한다: 불꽃 색만 밝기 차례로 한 칸 올렸다 내린다(팔레트 돌리기).
    불꽃 = 밝고 붉은 점 가운데 가장 큰 덩어리(옆의 질그릇 같은 붉은 것은 따로 떨어져 있어 빠진다)."""
    rgb = img[..., :3].astype(np.int16)
    warm = (img[..., 3] > 0) & (rgb.max(axis=2) >= 200) & (rgb[..., 0] - rgb[..., 2] >= 110) & (rgb[..., 1] >= 80)
    labels, n = ndimage.label(ndimage.binary_dilation(warm, iterations=1))
    if not n:
        return [img]
    biggest = 1 + int(np.argmax(ndimage.sum(warm, labels, range(1, n + 1))))
    fire = warm & (labels == biggest)
    colors = sorted({tuple(c) for c in img[fire][:, :3]}, key=lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2])
    rank = {c: i for i, c in enumerate(colors)}
    ys, xs = np.nonzero(fire)
    frames = []
    for step in (0, 1, 0, -1):
        f = img.copy()
        for y, x in zip(ys, xs):
            i = min(len(colors) - 1, max(0, rank[tuple(img[y, x, :3])] + step))
            f[y, x, :3] = colors[i]
        frames.append(f)
    return frames


_RAMPS = {}


def ground_ramp(name):
    """지형 타일의 색 사다리(바닥에 없는 짙은 단계 셋, 밝은 단계 하나를 덧붙인 것). 지형을 먼저 만든 뒤에 부른다."""
    if name not in _RAMPS:
        _RAMPS[name] = dots.ramp_of(os.path.join(TILES, f"terrain_{name}.png"))
    return _RAMPS[name]
