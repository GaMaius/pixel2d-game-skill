"""지형 타일셋: 무늬 한 장(64×64점)을 이음매 없이 맞추고, 네 귀퉁이 조합(16칸) × 위상(4줄)의 시트를 만든다."""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

from .common import P, SRC, T, TILES, dots, structured


# 지형: (이름, 겹치는 차례, 걸을 수 있나, 테의 어둡기)
TERRAINS = [
    ("dirt", 0, True, 0.80),
    ("woodfloor", 1, True, 0.70),
    ("flagstone", 2, True, 0.72),
    ("darkfloor", 2, True, 0.72),
    ("cobble", 3, True, 0.72),
    ("sand", 3, True, 0.78),            # 강둑 지름길의 모래톱(2026-11-23). 풀·마른 풀 아래, 물 위
    ("drygrass", 4, True, 0.76),
    ("grass", 5, True, 0.74),
    ("wheat", 6, False, 0.70),
    ("water", 7, False, 0.74),
    ("cliff", 8, False, 0.62),
    ("void", 9, False, 0.50),
    ("wall_timber", 10, False, 0.55),
    ("wall_stone", 11, False, 0.55),
    ("roof_tile", 12, False, 0.55),
    ("roof_thatch", 13, False, 0.55),
]
# 원본 그림을 다른 지형의 것으로 다시 쓰는 지형(새 그림을 뽑지 않는다): 벼랑은 돌바닥 무늬를 어둡게, 온실 바닥은 판석을 어둡게.
SOURCE = {"cliff": "cobble", "darkfloor": "flagstone"}
# 공통 팔레트 대신 제 색을 쓰는 지형(사람이 만든 바닥과 벽).
# 벼랑 위는 앞면(갈색 바위)과 같은 빛깔이어야 해서 제 색을 쓴다(공통 팔레트에는 그만큼 짙은 갈색이 없어 보랏빛 회색으로 눌렸다).
OWN_COLORS = {"woodfloor", "flagstone", "cobble", "darkfloor", "wall_timber", "wall_stone", "void", "roof_tile", "roof_thatch", "cliff"}
# 경계가 반듯한 지형(방의 벽, 방 밖의 어둠): 칸의 금 그대로 곧게 자른다.
STRAIGHT = {"void", "wall_timber", "wall_stone", "roof_tile", "roof_thatch"}
# 그림 없이 한 가지 색으로 만드는 지형.
FLAT = {"void": (20, 17, 24)}
# 색 맞춤: 이름 → (채도, (빨강, 초록, 파랑) 곱). tools/dots/make_palette.py 와 같은 값을 쓴다.
TONE = {
    "grass": (0.80, (1.22, 1.16, 0.84)),
    "dirt": (0.80, (1.18, 1.12, 1.02)),
    # 돌바닥만 푸른 회색이라 따뜻한 화면에서 혼자 차갑게 떴다(2026-11-19 진단): 흙빛 쪽으로 데운다.
    "cobble": (0.70, (1.10, 1.03, 0.88)),
    "wheat": (0.82, (0.98, 0.95, 0.86)),
    # 벼랑 위: 앞면(갈색 바위, 2026-11-22)을 세우니 보랏빛 회색 돌바닥이 포장길처럼 떴다. 앞면보다 조금 어두운 같은 갈색으로.
    "cliff": (0.55, (0.66, 0.55, 0.45)),
    "darkfloor": (0.55, (0.66, 0.66, 0.74)),
    "woodfloor": (0.90, (1.0, 0.98, 0.94)),
    "wall_timber": (0.90, (1.0, 1.0, 1.0)),
    "wall_stone": (0.80, (0.95, 0.95, 1.0)),
    "drygrass": (0.80, (1.04, 1.0, 0.88)),
    "sand": (0.75, (1.05, 1.01, 0.90)),
    "roof_tile": (0.80, (0.90, 0.88, 0.90)),
    "roof_thatch": (0.85, (0.94, 0.92, 0.90)),
}
# 지붕은 아랫변 밑에 처마 그림자를 드리운다(벽 위에 반투명한 어두운 띠). 지붕이 벽보다 앞으로 나와 보인다.
EAVE = {"roof_tile": 7, "roof_thatch": 7}
EAVE_ALPHA = 104
# 무늬를 얼마나 잔잔하게 할 것인가(0 = 원본 그대로, 1 = 한 가지 색). 바닥은 조용하고, 볼거리는 그 위에 놓인 것이 맡는다.
# 다만 너무 누르면(풀 0.55: 한 색이 바닥의 67%) 세밀한 물건만 떠 보인다. 사용자가 좋다고 한 밀밭(0.30)에 맞춘다(2026-11-19).
CALM = {"grass": 0.0, "dirt": -0.3, "wheat": 0.30, "cobble": 0.15, "water": 0.30, "cliff": 0.10, "drygrass": 0.35, "sand": 0.35,
        "woodfloor": 0.10, "flagstone": 0.15, "darkfloor": 0.20, "wall_timber": 0.0, "wall_stone": 0.05,
        "roof_tile": 0.0, "roof_thatch": 0.05}


def periodic_noise(size, cell, rng):
    """되풀이되는(이어 붙는) 덩어리 잡음."""
    n = max(1, size // cell)
    g = rng.random((n, n)).astype(np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32) / cell
    x0, y0 = np.floor(xs).astype(int) % n, np.floor(ys).astype(int) % n
    x1, y1 = (x0 + 1) % n, (y0 + 1) % n
    fx, fy = xs - np.floor(xs), ys - np.floor(ys)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (g[y0, x0] * (1 - fx) + g[y0, x1] * fx) * (1 - fy) + (g[y1, x0] * (1 - fx) + g[y1, x1] * fx) * fy


def seamless(name):
    """원본에서 64×64점 무늬를 떼어 이음매 없이 만들고 팔레트에 맞춘다."""
    if name in FLAT:
        return np.tile(np.array(FLAT[name], np.uint8), (P, P, 1))
    source = SOURCE.get(name, name)
    sat, mul = TONE.get(name, (0.85, (1.0, 1.0, 1.0)))
    calm = CALM.get(name, 0.3)

    def toned(a):
        grey = a.mean(axis=2, keepdims=True)
        a = ((grey + (a - grey) * sat) * np.array(mul, np.float32)).clip(0, 255)
        return a * (1 - calm) + a.reshape(-1, 3).mean(axis=0) * calm

    # 결이 있는 무늬(벽·지붕·마루·판석)는 한 주기를 그대로 뗀다. 이미 이어 붙는 그림이라 가장자리를 갈아 끼우지 않는다.
    tex = structured.texture(SRC, source)
    if tex is not None:
        q = Image.fromarray(toned(tex).astype(np.uint8), "RGB").quantize(colors=20, method=Image.MEDIANCUT, dither=Image.NONE)
        return np.array(q.convert("RGB"))
    im = np.array(Image.open(os.path.join(SRC, f"terrain_{source}-source.png")).convert("RGB"))
    # 점의 가운데를 하나씩 집는다: 원본의 한 점 = 우리의 한 점. 원본의 점 크기는 잰 값을 쓰고, 재지 않은 그림은 8픽셀쯤(1254픽셀에 156점)으로 본다.
    step = structured.PITCH[source][0] if source in structured.PITCH else im.shape[1] / 156.0
    idx = ((np.arange(P) + 40 + 0.5) * step).astype(int)
    a = toned(im[idx][:, idx].astype(np.float32))
    # 가운데는 그대로, 가장자리는 반 바퀴 민 그림(원래의 가운데)으로 갈아 끼운다. 섞지 않는다.
    rolled = np.roll(a, (P // 2, P // 2), axis=(0, 1))
    rng = np.random.default_rng(sum(map(ord, name)))
    ys, xs = np.mgrid[0:P, 0:P]
    edge = np.minimum(np.minimum(xs, P - 1 - xs), np.minimum(ys, P - 1 - ys)).astype(np.float32)
    keep = (edge + (periodic_noise(P, 8, rng) - 0.5) * 12.0) > 10.0
    out = np.where(keep[..., None], a, rolled)
    if name in OWN_COLORS:
        q = Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB").quantize(colors=20, method=Image.MEDIANCUT, dither=Image.NONE)
        return np.array(q.convert("RGB"))
    return dots.from_index(dots.to_palette(out))


def terrain_sheet(name, rim):
    tex = seamless(name)
    rng = np.random.default_rng(7 + len(name))
    noise = periodic_noise(P, 16, rng) * 0.55 + periodic_noise(P, 8, rng) * 0.45
    sheet = np.zeros((4 * T, 16 * T, 4), np.uint8)
    v, u = (np.mgrid[0:T, 0:T].astype(np.float32) + 0.5) / T
    for phase in range(4):
        # 그리는 타일 (i, j) 의 왼쪽 위는 맵의 (i*T - T/2, j*T - T/2)점. 짝이면 3T/2, 홀이면 T/2 에서 무늬를 읽는다.
        ox = T * 3 // 2 if phase % 2 == 0 else T // 2
        oy = T * 3 // 2 if phase // 2 == 0 else T // 2
        yy, xx = np.mgrid[0:T, 0:T]
        px, py = (xx + ox) % P, (yy + oy) % P
        tile = tex[py, px]
        nz = noise[py, px]
        for mask in range(16):
            tl, tr, bl, br = [(mask >> k) & 1 for k in range(4)]
            if name in STRAIGHT:
                # 가장 가까운 귀퉁이의 값 그대로: 칸의 금을 따라 곧게 잘린다.
                inside = np.where(v < 0.5, np.where(u < 0.5, tl, tr), np.where(u < 0.5, bl, br)).astype(bool)
                near = inside & ~ndimage.binary_erosion(inside, iterations=2, border_value=1)
            else:
                val = (tl * (1 - u) + tr * u) * (1 - v) + (bl * (1 - u) + br * u) * v
                field = val + (nz - 0.5) * 0.36
                inside = field > 0.5 if mask != 15 else np.ones((T, T), bool)
                near = (field > 0.5) & (field < 0.58) if mask != 15 else np.zeros((T, T), bool)
            rgb = tile.astype(np.float32)
            rgb[near] *= rim
            cell = np.zeros((T, T, 4), np.uint8)
            cell[..., :3] = rgb.clip(0, 255).astype(np.uint8) if name in OWN_COLORS else dots.from_index(dots.to_palette(rgb.clip(0, 255)))
            cell[..., 3] = 255
            cell[~inside] = 0
            if name in EAVE:
                # 바로 위 몇 점 안에 지붕이 있는 바깥 자리: 처마 그림자.
                above = np.zeros((T, T), bool)
                for k in range(1, EAVE[name] + 1):
                    above[k:] |= inside[:-k]
                shade = above & ~inside
                cell[shade] = (*dots.LINE, EAVE_ALPHA)
            sheet[phase * T:(phase + 1) * T, mask * T:(mask + 1) * T] = cell
    dots.save(sheet, os.path.join(TILES, f"terrain_{name}.png"))
    return tex
