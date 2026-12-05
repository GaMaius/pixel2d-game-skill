"""덧그림: 한 장짜리 건물의 밤 창, 땅의 자국(발자국·밀알), 쑥 덤불, 방의 벽 윗면과 그늘."""
import os

import numpy as np
from PIL import Image

from .common import T, TILES, dots


# 밤의 창(2026-11-23): 한 장짜리 건물 그림은 창이 늘 어둡다. 저녁·밤에는 창유리만 따뜻하게 칠한 덧그림을 건물 바로 앞에 놓는다
# (emissive: 밤빛에 어두워지지 않는다). 창 자리(점, 그림 왼쪽 위 기준)는 받은 그림에서 쟀다. 창틀·창살은 나무색(채도가 높다)이라
# 그대로 두고, 그 안의 유리·커튼(잿빛·푸른빛)만 밝기에 따라 불빛의 네 단계로 바꾼다.
# 덧그림은 건물보다 한 점 아래에 세워 늘 건물 앞에 그려지게 하고, 그만큼 맨 아래에 빈 줄을 하나 더 둔다.
# (잰 그림의 높이(점), 창 자리들). 건물을 다른 크기로 만들면 그 비율만큼 창 자리도 옮긴다.
WINDOWS = {
    "bld_inn": (401, [(57, 193, 88, 217), (123, 193, 155, 217), (190, 193, 222, 217), (45, 302, 70, 330), (208, 302, 235, 330)]),
    "bld_house_clay": (397, [(119, 157, 154, 192), (181, 280, 212, 317)]),
    "bld_cottage_a": (351, [(45, 272, 77, 299)]),       # 왼쪽 덧창 사이의 창 하나(house_a 는 저녁·밤에 불이 켜진 집)
}
WINDOW_RAMP = [(70, (150, 78, 34)), (125, (222, 146, 58)), (185, (250, 202, 104)), (256, (255, 236, 172))]


def night_windows(props):
    out = []
    built = {d["id"]: (d, img) for d, img in props}
    for name, (ref_h, ref_rects) in WINDOWS.items():
        if name not in built:
            continue
        d, img = built[name]
        h, w = img.shape[:2]
        k = h / float(ref_h)
        rects = [tuple(int(round(v * k)) for v in r) for r in ref_rects]
        over = np.zeros((h + 1, w, 4), np.uint8)
        rgb = img[..., :3].astype(np.int32)
        sat = rgb.max(axis=2) - rgb.min(axis=2)
        lum = rgb.mean(axis=2)
        pane = (img[..., 3] > 0) & ((sat < 45) | (rgb[..., 2] > rgb[..., 0]))
        n = 0
        for x0, y0, x1, y1 in rects:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if pane[y, x]:
                        col = next(c for lim, c in WINDOW_RAMP if lum[y, x] < lim)
                        over[y, x] = col + (255,)
                        n += 1
        meta = {"id": "win_" + name[4:], "sheet": "Props/win_" + name[4:], "frames": 1, "fps": 0, "w": w, "h": h + 1,
                "sink": d.get("sink", 0), "block": [], "glow": 0, "emissive": True, "flat": False, "shadow": [0, 0]}
        out.append((meta, over))
        print(f"밤의 창 {name}: 창 {len(rects)}개, 유리 {n}점")
    return out


# 땅에 남은 자국(2026-11-23): 살피기 글이 "잿빛 발자국", "쏟아진 밀알"을 말하는데 그림에 없었다(말과 그림, 규정집 5.10).
# 효과처럼 작은 것이라 점으로 찍는다. 반투명은 쓰지 않는다(그림자만 반투명, docs/08 3.6절). 모두 땅에 깔린 것(flat).
ASH = [(82, 78, 78), (112, 106, 102), (146, 140, 134)]
GRAIN = [(150, 112, 46), (196, 154, 70), (226, 190, 102), (244, 218, 140)]
# 발자국 한 짝(발가락이 위를 본다): 발바닥 7×5, 발가락 셋 2×2, 그 끝의 긴 발톱(2점). 발톱이 긴 짐승이다(01 문서의 재먹이).
PAW = ["..##.##.##..",
       "..##.##.##..",
       "............",
       "...######...",
       "..########..",
       "..########..",
       "...######...",
       "....####...."]
CLAW = [(2, -2), (2, -1), (5, -2), (5, -1), (8, -2), (8, -1)]


def _paw(img, x, y, rng, flip_y=False, side=False):
    """재먹이의 발자국 한 짝. (x, y) 는 발바닥의 왼쪽 위. side: 발가락이 오른쪽을 본다."""
    cells = [(cx, cy) for cy, row in enumerate(PAW) for cx, ch in enumerate(row) if ch == "#"]
    for cx, cy in cells:
        col = ASH[1] if rng.random() < 0.7 else ASH[0]
        if side:
            _dot(img, x + (len(PAW) - 1 - cy), y + cx, col)
        else:
            _dot(img, x + cx, y + cy, col)
    for cx, cy in CLAW:
        if side:
            _dot(img, x + (len(PAW) - 1 - cy), y + cx, ASH[0])
        else:
            _dot(img, x + cx, y + cy, ASH[0])


def _dot(img, x, y, col):
    if 0 <= y < img.shape[0] and 0 <= x < img.shape[1]:
        img[y, x] = col + (255,)


def ground_marks():
    out = []
    rng = np.random.default_rng(23)

    def meta(name, w, h):
        return {"id": name, "sheet": f"Props/{name}", "frames": 1, "fps": 0, "w": int(w), "h": int(h), "sink": 0,
                "block": [], "glow": 0, "emissive": False, "flat": True, "shadow": [0, 0]}

    # 가로로 걷는 발자국(오른쪽으로): 두 칸 길이에 네 걸음, 왼발·오른발이 엇갈린다. 왼쪽으로 가는 것은 뒤집어 놓는다.
    w, h = 2 * T, 30
    img = np.zeros((h, w, 4), np.uint8)
    for k in range(4):
        _paw_side(img, 2 + k * 16, 2 if k % 2 else 15, rng)
    out.append((meta("ash_prints", w, h), img))
    # 세로로 걷는 발자국(위로): 화덕으로 곧장 간 것
    w, h = 30, 2 * T
    img = np.zeros((h, w, 4), np.uint8)
    for k in range(4):
        _paw(img, 2 if k % 2 else 16, h - 10 - k * 16, rng)
    out.append((meta("ash_prints_v", w, h), img))
    # 쏟아진 밀알: 납작한 타원 안에 낟알을 흩고, 잿가루를 조금 섞는다.
    w, h = 64, 22
    img = np.zeros((h, w, 4), np.uint8)
    for _ in range(420):
        x, y = rng.normal(w / 2, w / 5), rng.normal(h / 2, h / 5)
        if ((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2 <= 1:
            _dot(img, int(x), int(y), GRAIN[rng.integers(0, 4)])
    for _ in range(14):
        _dot(img, int(rng.uniform(6, w - 6)), int(rng.uniform(3, h - 3)), ASH[rng.integers(0, 3)])
    out.append((meta("grain_spill", w, h), img))
    # 바닥의 금(2026-11-23): 실습실·온실의 판석은 무늬 한 장이 되풀이되는 것이 보였다(docs/08 9절). 버려진 지 육십 년이라
    # 돌이 갈라졌다. 1점 굵기의 짙은 금이 갈래를 치며 뻗고, 금의 아래 가장자리에 밝은 점을 붙여 파인 것처럼 보인다.
    for k in range(3):
        w, h = 56, 22
        img = np.zeros((h, w, 4), np.uint8)
        x, y = 2.0, h / 2 + rng.uniform(-4, 4)
        branches = [(x, y, rng.uniform(-0.4, 0.4), 52)]
        while branches:
            x, y, ang, n = branches.pop()
            for _ in range(int(n)):
                xi, yi = int(round(x)), int(round(y))
                _dot(img, xi, yi, (58, 54, 60))
                if 0 <= yi + 1 < h and img[yi + 1, xi, 3] == 0:
                    _dot(img, xi, yi + 1, (150, 146, 150))
                ang += rng.uniform(-0.35, 0.35)
                x, y = x + np.cos(ang), y + np.sin(ang) * 0.8
                if not (1 <= x < w - 1 and 1 <= y < h - 2):
                    break
                if rng.random() < 0.05 and n > 12:
                    branches.append((x, y, ang + rng.choice([-0.9, 0.9]), n * 0.35))
        out.append((meta(f"floor_crack_{k}", w, h), img))
    print("땅의 자국: 잿빛 발자국 둘(가로·세로), 쏟아진 밀알, 바닥의 금 셋")
    return out


def mugwort(props):
    """길가의 쑥 덤불(2026-11-23, 02 문서 8.2절 0:40 '채집 — 줍기 입력을 처음 쓴다'). 풀포기 둘을 잇대어 잎을 쑥빛(잿빛 도는
    초록)으로 바꾸고, 꼭대기에 옅은 꽃눈 몇 점을 찍는다. 새 그림 없이 풀포기의 점을 그대로 쓴다."""
    built = {d["id"]: (d, img) for d, img in props}
    if "grass_tuft" not in built:
        return []
    gd, sheet = built["grass_tuft"]
    tuft = sheet[:, :gd["w"]]                  # 풀포기는 흔들리는 프레임 여럿이 가로로 붙어 있다: 첫 장만
    h, w = tuft.shape[:2]
    # 풀포기 다섯을 두 줄로(뒤 둘, 앞 셋) 모아 무릎께 오는 덤불 하나로
    offs = [(w // 2 - 4, 0), (w + w // 2 - 12, 1), (0, 8), (w - 8, 10), (2 * w - 16, 8)]
    img = np.zeros((h + 10, 3 * w - 16, 4), np.uint8)
    for k, (ox, oy) in enumerate(offs):
        part = tuft[:, ::-1] if k % 2 else tuft
        a = part[..., 3] > 0
        region = img[oy:oy + h, ox:ox + w]
        region[a] = part[a]
    rgb = img[..., :3].astype(np.float32)
    lum = rgb.mean(axis=2, keepdims=True)
    sage = np.array([0.80, 0.98, 0.78], np.float32)          # 잿빛 도는 초록: 밝기는 지키고 빛깔만
    leaf = (img[..., 3] > 0) & (rgb[..., 1] > rgb[..., 0])
    rgb[leaf] = np.clip(lum[leaf] * sage * 1.05 + 10, 0, 255)
    img[..., :3] = rgb.astype(np.uint8)
    rng = np.random.default_rng(7)
    tops = [(x, int(np.nonzero(img[:, x, 3])[0].min())) for x in range(img.shape[1]) if img[:, x, 3].any()]
    for x, y in [tops[i] for i in rng.choice(len(tops), 10, replace=False)]:
        img[max(0, y), x] = (232, 228, 200, 255)
        if y + 1 < img.shape[0] and img[y + 1, x, 3]:
            img[y + 1, x] = (196, 190, 160, 255)
    d = {"id": "mugwort", "sheet": "Props/mugwort", "frames": 1, "fps": 0, "w": img.shape[1], "h": img.shape[0], "sink": 2,
         "block": [], "glow": 0, "emissive": False, "flat": False, "shadow": [0, 0]}
    print("쑥 덤불", img.shape[1], "x", img.shape[0])
    return [(d, img)]


def _paw_side(img, x, y, rng):
    _paw(img, x, y, rng, side=True)


# 방의 벽 윗면(2026-11-23): 실내는 뒷벽의 얼굴만 있고 양옆·아래가 어둠에 잘려, 바닥이 허공에 뜬 판자처럼 보였다.
# 위에서 내려다보면 옆벽·아랫벽은 윗면(두께)만 보인다. 이미 쓰는 뒷벽 타일에서 나무 가로대(나무 방)나 돌 한 켜(돌 방)를
# 떼어 그 윗면으로 쓴다(새 그림 없이, 같은 점·같은 색). 맵은 방 둘레에 칸마다 한 조각씩 깐다(tools/world/worldkit/rooms.py).
# 빛은 왼쪽 위에서 오므로 뒷벽과 왼쪽 벽이 바닥에 그늘을 드리운다(반투명은 그림자뿐, docs/08 3.6절).
CAP_SRC = {"wood": "wall_timber", "stone": "wall_stone"}
CAP_SHADE = [92, 70, 50, 34, 20, 10]      # 벽에서 멀어지는 쪽으로 점마다의 알파


def wall_caps():
    out = []

    def meta(name, w, h):
        return {"id": name, "sheet": f"Props/{name}", "frames": 1, "fps": 0, "w": int(w), "h": int(h), "sink": 0,
                "block": [], "glow": 0, "emissive": False, "flat": True, "shadow": [0, 0]}

    for kind, terr in CAP_SRC.items():
        p = os.path.join(TILES, f"terrain_{terr}.png")
        if not os.path.exists(p):
            print("없음(건너뜀): 벽 윗면 ←", terr)
            continue
        im = np.array(Image.open(p).convert("RGBA"))
        t = np.zeros((2 * T, 2 * T, 4), np.uint8)
        for ph in range(4):                                  # 칸 하나를 꽉 채운 무늬(마스크 15)의 2×2 위상
            t[(ph >> 1) * T:(ph >> 1) * T + T, (ph & 1) * T:(ph & 1) * T + T] = im[ph * T:(ph + 1) * T, 15 * T:16 * T]
        bright = t[..., :3].astype(np.float32).mean(axis=2).max(axis=1)      # 줄마다 가장 밝은 점
        if kind == "wood":
            dark = np.nonzero(bright < 100)[0]               # 가로대: 줄 전체가 짙은 나무인 줄들
            y0, y1 = dark.min(), dark.max()
        else:
            mortar = np.nonzero(bright < 90)[0]              # 돌 사이 줄눈: 두 줄눈 사이의 한 켜
            y0, y1 = mortar[0], mortar[1]
        strip = t[y0:y1 + 1].copy()
        strip[..., 3] = 255
        W = strip.shape[0]
        vert = np.ascontiguousarray(np.rot90(strip, k=-1))  # 세로로 세운 것(2T × W)
        for i in range(2):
            out.append((meta(f"cap_{kind}_h{i}", T, W), strip[:, i * T:(i + 1) * T].copy()))
            out.append((meta(f"cap_{kind}_v{i}", W, T), vert[i * T:(i + 1) * T].copy()))
        corner = strip[:, :W].copy()
        corner[0, :, :3] = dots.LINE                               # 모서리 기둥 머리: 테를 둘러 구분한다
        corner[-1, :, :3] = dots.LINE
        corner[:, 0, :3] = dots.LINE
        corner[:, -1, :3] = dots.LINE
        out.append((meta(f"cap_{kind}_c", W, W), corner))
        print(f"벽 윗면 {kind}: 두께 {W}점(뒷벽 타일의 {y0}~{y1}줄)")
    n = len(CAP_SHADE)
    sh = np.zeros((n, T, 4), np.uint8)
    for k, a in enumerate(CAP_SHADE):
        sh[k] = (20, 14, 30, a)
    out.append((meta("cap_shade_h", T, n), sh))
    out.append((meta("cap_shade_v", n, T), np.ascontiguousarray(np.transpose(sh, (1, 0, 2)))))
    return out
