"""벼랑 앞면의 어깨(2026-11-23, 3차 검토 cliff-12).

한 줄에 한 칸씩 꺾이는 대각선 벼랑을 세 칸 폭의 단으로 고르자, 앞면이 네 칸 높이라 단마다 따로 떨어진 3×4 상자로 보였다
(사용자: "직사각형으로 딱딱 끊어진다"). 낮은 단의 앞면 윗변을, 이웃한 높은 단의 앞면 꼭대기까지 비스듬히 끌어올린다.
그러면 단들이 하나로 이어진 대각선 바위벽으로 읽힌다.

- 원본은 키우지 않는다. 같은 조각의 벽 줄(윗테 아래)을 위로 한 층 이어 쌓는다(08 문서 4절 10: 더 높이려면 한 층을 이어 쌓는다).
  위로 쌓는 줄은 열에 상관없이 같은 줄을 쓴다. 그래야 이웃 열 조각과 무늬가 가로로 이어진다.
- 윗테(맨 위 RIM 점: 짙은 테·밝은 테·풀)는 그 열의 새 윗변으로 옮겨 붙인다. 테가 사선을 따라 계단처럼 내려간다.
- 아래쪽(앞면 본래 그림과 그늘 띠)은 그대로라 밑동(sink)이 같다.

tools/world/worldkit/cliffs.py(place_faces)가 맵을 만든 뒤 쓰이는 조합만 만든다(assets/props/cliff_ramp_*.png, data/tiles.json 에 정의를 덧붙인다).
build_tiles.py 를 다시 돌리면 지워지므로 늘 build_tiles → make_first_light 차례로 돌린다(원래 차례와 같다).
"""
import os

import numpy as np
from PIL import Image

RIM = 7          # 점. 앞면 조각 맨 위의 윗테(짙은 테·밝은 테·풀)
BODY = 96        # 점. 위로 이어 쌓을 때 되풀이하는 벽 줄의 길이(윗테 바로 아래부터)


def ramp(face, el, er):
    """앞면 그림 face(RGBA 배열)의 윗변을 왼쪽 끝 el 점, 오른쪽 끝 er 점만큼 올린 그림."""
    h0, w = face.shape[:2]
    emax = int(np.ceil(max(el, er)))
    if emax <= 0:
        return face.copy()
    out = np.zeros((h0 + emax, w, 4), np.uint8)
    out[emax:] = face
    for y in range(emax + RIM):
        src = RIM + (y - emax - RIM) % BODY                    # 열에 상관없이 같은 줄: 가로로 이어진다
        out[y] = face[src]
    for x in range(w):
        e = el + (er - el) * (x + 0.5) / w
        top = int(round(emax - e))
        out[:top, x] = 0
        out[top:top + RIM, x] = face[0:RIM, x]
    return out


def ensure(props_dir, catalog, kind, el, er):
    """kind(앞면 조각 id)의 어깨 판(el, er 점)을 만들어 두고 그 id 를 돌려준다. catalog 는 tiles.json 의 props 목록(덧붙인다)."""
    el, er = int(round(el)), int(round(er))
    rid = f"cliff_ramp_{kind[len('cliff_face_'):]}_{el}_{er}"
    if any(p["id"] == rid for p in catalog):
        return rid
    base = next(p for p in catalog if p["id"] == kind)
    face = np.array(Image.open(os.path.join(props_dir, kind + ".png")).convert("RGBA"))
    img = ramp(face, el, er)
    Image.fromarray(img, "RGBA").save(os.path.join(props_dir, rid + ".png"))
    catalog.append(dict(base, id=rid, sheet=f"Props/{rid}", h=int(img.shape[0])))
    return rid
