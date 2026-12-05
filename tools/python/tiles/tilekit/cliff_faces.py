"""벼랑 앞면 조각(가로로 이어지는 벽 띠를 한 칸 너비로 자른 것)과 끝 조각."""
import os

import numpy as np
from PIL import Image

from .common import Q, SRC, T, dots, shrink


# 벼랑 앞면(2026-11-22): 가로로 이어지는 벽 띠 한 장을 높이 FACE_H 점으로 옮기고 한 칸(32점) 너비 조각으로 자른다.
# 맵은 벼랑의 아랫변을 따라 칸마다 조각 하나를 세운다(tools/world/worldkit/cliffs.py). 이웃 칸은 이웃 조각이라 이음매 없이 이어진다.
# 2026-11-23(사용자 지적: "절벽과 플레이어의 키가 비슷해서 이상하다"): 88점(금 위 80, 사람 85점보다 낮아 '턱'으로 보였다) →
# 138점. 원본 띠의 한 점(약 6px)이 우리 한 점과 1:1 이 되는 높이라 키우지도 줄이지도 않는다(08 문서 11절). 금 위 128점 = 4칸 = 사람의 1.5배,
# 집 벽(네 줄)과 같다. 더 높이려면 원본을 키우지 말고 한 층을 이어 쌓는다.
FACE_H = 138         # 점
FACE_SINK = 10       # 점. 밑동을 벼랑 칸의 아랫변보다 조금 아래로(벼랑 지형의 들쭉날쭉한 가장자리를 덮는다)
# 벽 밑의 그늘: 빛이 왼쪽 위(북서)에서 오므로 남쪽을 향한 벽은 제 앞 땅에 그늘을 드리운다. 밑동과 벽 사이가 떨어져 보이게 한다.
# 반투명은 그림자뿐이라는 규칙(docs/08 3.6절)의 그림자다. 두 단계: 벽 가까이 짙게, 바깥쪽 옅게.
FACE_SHADE = [(8, 92), (5, 46)]     # (점, 알파)


def _face_end(wall, wall_h, sides, seed):
    """앞면 조각의 왼쪽(l)·오른쪽(r) 끝을 1~5점 들쭉날쭉하게 비우고, 새 가장자리에 바깥 테 색을 긋는다(그늘 띠도 같은 너비로 자른다)."""
    out = wall.copy()
    rng = np.random.RandomState(seed)
    w = out.shape[1]
    for side in sides:
        cut = 2
        for y in range(out.shape[0]):
            if y < wall_h:
                cut = int(np.clip(cut + rng.choice([-1, 0, 0, 0, 1]), 1, 5))
            xs = range(0, cut) if side == "l" else range(w - cut, w)
            for x in xs:
                out[y, x, 3] = 0
            if y < wall_h:
                ex = cut if side == "l" else w - cut - 1
                if 0 <= ex < w and out[y, ex, 3] > 0:
                    out[y, ex, :3] = dots.deep(tuple(int(v) for v in out[y, ex, :3]))
    return out


def cliff_faces():
    """terrain_cliff_face-source.png → cliff_face_0..N-1 (가로 한 칸, 세로 약 FACE_H 점). 원본이 없으면 빈 목록.
    원본은 왼쪽 끝과 오른쪽 끝이 이어지게 그려 달라고 한 띠다. 그대로 점으로 옮기면 양 끝에 테가 그어져 이음매가 보인다.
    그래서 세 벌을 나란히 붙여 점으로 옮긴 뒤 가운데 한 벌만 쓴다(가운데의 양 끝은 이웃 벌과 이어져 테가 없다).
    너비가 칸(32점)의 배수가 되게 배율을 고른다. 처음에는 한 벌 안에서 비슷한 열을 찾아 잘랐는데 세 칸짜리 주기로 잘려
    긴 벼랑에서 되풀이가 보였다(2026-11-22)."""
    path = os.path.join(SRC, "terrain_cliff_face-source.png")
    if not os.path.exists(path):
        print("없음(건너뜀): 벼랑 앞면 ← terrain_cliff_face")
        return []
    im = np.array(Image.open(path).convert("RGBA"))
    ys = np.nonzero((im[..., 3] > 24).any(axis=1))[0]
    im = im[ys.min():ys.max() + 1]                        # 가로는 끝까지 둔다(이어지는 띠)
    n = max(1, int(round(im.shape[1] * FACE_H / float(im.shape[0]) / T)))
    scale = n * T * Q / float(im.shape[1])
    triple = shrink(np.concatenate([im, im, im], axis=1), scale)
    out = dots.snap([triple], colors=28)[0]
    band = out[:, n * T:2 * n * T]
    band = dots.selout([band])[0]
    seam = np.abs(band[:, :2, :3].astype(np.int32) - out[:, 2 * n * T:2 * n * T + 2, :3].astype(np.int32)).mean()
    print(f"벼랑 앞면: {band.shape[1]}×{band.shape[0]}점 → {n}조각(이음매 차이 {seam:.1f})")
    shade_h = sum(h for h, _ in FACE_SHADE)
    faces = []
    for i in range(n):
        piece = band[:, i * T:(i + 1) * T].copy()
        # 벽 조각: 아래에 그늘 띠를 붙인다. 밑동(금)은 조각의 아래에서 FACE_SINK + 그늘 높이만큼 위에 있다.
        wall = np.zeros((piece.shape[0] + shade_h, T, 4), np.uint8)
        wall[:piece.shape[0]] = piece
        y = piece.shape[0]
        for h, alpha in FACE_SHADE:
            hole = wall[y:y + h, :, 3] == 0
            wall[y:y + h][hole] = (20, 14, 30, alpha)
            y += h
        # 조각 아래쪽의 떨어진 돌 사이 빈틈에도 그늘을 깐다(돌 사이로 땅이 밝게 비치지 않게).
        low = wall[piece.shape[0] - FACE_SINK:piece.shape[0]]
        low[low[..., 3] == 0] = (20, 14, 30, FACE_SHADE[0][1])
        # sink 를 한 점 더: 맵은 밑동을 금보다 한 점(2) 북쪽에 세운다. 그림 자리는 그대로이고 그리기 순서만 낮아져, 금에 붙어 선 사람이
        # 반올림 동점에서 벽 뒤로 통째로 가려지지 않는다(2026-11-23, 절벽 검토 cliff-4).
        base = {"frames": 1, "fps": 0, "w": T, "h": wall.shape[0], "sink": FACE_SINK + shade_h + 1, "block": [], "glow": 0,
                "emissive": False, "flat": False, "shadow": [0, 0]}
        faces.append((dict(base, id=f"cliff_face_{i}", sheet=f"Props/cliff_face_{i}"), wall))
        # 끝 조각(2026-11-23, cliff-3): 계단처럼 꺾인 벼랑에서 앞면 토막의 옆 끝이 걷는 땅으로 드러나면, 띠를 32점으로 자른 칼금이 보였다.
        # 끝 쪽을 바위 결처럼 들쭉날쭉하게 비우고 그 가장자리에 테(바깥 테와 같은 짙은 색)를 긋는다. 같은 원본·격자·색 목록이다.
        for tag, sides in (("l", "l"), ("r", "r"), ("lr", "lr")):
            faces.append((dict(base, id=f"cliff_face_{tag}_{i}", sheet=f"Props/cliff_face_{tag}_{i}"),
                          _face_end(wall, piece.shape[0], sides, seed=17 * i + len(tag))))
    # (낭떠러지 조각 cliff_drop_* 은 2026-11-23 에 뺐다: 이 맵의 벼랑은 늘 높은 땅이라 아래로 떨어지는 면이 보일 자리가 없다.)
    return faces
