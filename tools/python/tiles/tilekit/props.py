"""배치물 하나를 만든다: 생성 그림에서 떼어 정한 높이로 맞추고, 제 색을 지키며 점 격자로 옮기고, 그림자·막힘을 정한다."""
import numpy as np

from .common import K, Q, base_x, despeckle, dots, flicker, ground_ramp, shrink, sway


# 땅에 그림자를 드리우지 않는 것: 벽에 붙은 것(sink 0 인 창·굴뚝·깃발 등은 따로 걸러진다), 땅에 깔린 것, 벽 속의 문.
NO_SHADOW = {"bld_house_clay", "bld_inn", "bld_hut", "bld_mill", "bld_hall", "bld_cottage_a", "bld_cottage_b", "grass_tuft", "dry_tuft", "wheat_clump", "glass_pile", "rock_flat", "camp_ring", "door_house", "hall_door", "door_wood",
             "stone_door", "stone_door_open", "stairs", "inn", "house", "frame", "chart", "blackboard", "herb_rack"}


def shadow_size(name, img, d):
    """발밑 그림자의 크기 [너비, 높이](점). 게임(PropView)이 밑동 아래에 납작한 타원으로 그린다.
    너비는 그림의 아래쪽 4분의 1에서 찬 너비(+4점). 키 큰 것(나무)은 수관 너비의 0.6배까지 넓힌다."""
    if name in NO_SHADOW or d.get("flat") or d.get("sink", 1) <= 0:
        return [0, 0]
    a = img[..., 3] > 0
    rows = np.nonzero(a.any(axis=1))[0]
    top, bot = rows.min(), rows.max()
    low = a[bot - max(2, (bot - top) // 4):bot + 1]
    cols = np.nonzero(low.any(axis=0))[0]
    w = cols.max() - cols.min() + 1 + 4
    if bot - top > 100:
        allc = np.nonzero(a.any(axis=0))[0]
        w = max(w, int((allc.max() - allc.min() + 1) * 0.6))
    w = int(w) // 2 * 2
    return [w, max(4, int(round(w * 0.30)))]


def prop(name, raw, index, height, extra):
    """생성 그림에서 떼어 높이(점)를 맞추고, 밑동을 한자리에 놓은 뒤 점 격자로 옮긴다."""
    picked = raw if index in ("anim", "one") else [raw[index]]
    extra = dict(extra)
    # erase = [[x0, y0, x1, y1], ...]: 원본 그림의 비율 자리를 지운다. 이미 있는 그림에서 한 부분을 뺀 물건을 새로 뽑지 않고 만든다
    # (등을 떼어 낸 빈 등 받침 lamp_empty). 원본은 다른 물건과 나눠 쓰므로 복사본을 지운다.
    boxes = extra.pop("erase", [])
    # fill = [[x0, y0, x1, y1], ...]: 그 자리를 그 안의 가장 어두운 색(뒤판의 그늘)으로 덮고, 위 4분의 1 은 한 단 더 어둡게
    # (선반 판자 밑 그늘). 책 빠진 책장 칸(shelf_gap)에 쓴다. 밝은 데서 색을 집으면 베이지 네모가 되었다.
    fills = extra.pop("fill", [])
    if boxes or fills:
        picked = [f.copy() for f in picked]
        for f in picked:
            h, w = f.shape[:2]
            for x0, y0, x1, y1 in boxes:
                f[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w), 3] = 0
            for x0, y0, x1, y1 in fills:
                ya, yb, xa, xb = int(y0 * h), int(y1 * h), int(x0 * w), int(x1 * w)
                box = f[ya:yb, xa:xb].reshape(-1, 4)
                box = box[box[:, 3] > 200]
                dark = box[np.argsort(box[:, :3].astype(int).sum(axis=1))[:max(1, len(box) // 5)]]
                back = np.median(dark, axis=0).astype(np.uint8)
                back[3] = 255
                f[ya:yb, xa:xb] = back
                shade = back.copy()
                shade[:3] = (back[:3] * 0.72).astype(np.uint8)
                f[ya:ya + max(1, (yb - ya) // 4), xa:xb] = shade
    scale = height * Q / float(max(f.shape[0] for f in picked))
    frames = [shrink(f, scale) for f in picked]
    half = (max(int(np.ceil(max(base_x(f), f.shape[1] - base_x(f)))) for f in frames) + 2 * Q) // Q * Q
    h = (max(f.shape[0] for f in frames) + Q - 1) // Q * Q + Q
    cells = []
    for f in frames:
        cell = np.zeros((h, half * 2, 4), np.uint8)
        x0 = int(round(half - base_x(f)))
        cell[h - f.shape[0]:, x0:x0 + f.shape[1]] = f
        cells.append(cell)
    out = dots.snap(cells, colors=extra.get("colors", 20))
    if extra.pop("despeckle", False):
        out = despeckle(out)
    # 한 화면으로 녹이기(docs/08-art-rules.md 3.6절): 바닥의 색 사다리로 옮기고, 테를 제 색의 짙은 색으로.
    tone = extra.pop("tone", None)
    if tone:
        ground, lo, hi, only_green = tone
        out = dots.ground_tone(out, ground_ramp(ground), lo, hi, only_green)
    out = dots.selout(out)
    if extra.pop("sway", False):
        out = sway(out[0])
    if extra.pop("flicker", False):
        out = flicker(out[0])
    d = {"id": name, "sheet": "Props/" + name, "frames": len(out), "fps": 0, "w": out[0].shape[1], "h": out[0].shape[0],
         "sink": 1, "block": [], "glow": 0, "emissive": False, "flat": False}
    d.update(extra)
    if "shadow" not in d:
        d["shadow"] = shadow_size(name, out[0], d)
    if "boxf" in d:
        # 그림에서 실제로 찬 너비를 기준으로 네모난 막힘을 정한다(화면 픽셀, 밑변 가운데에서 위로).
        wf, hf = d.pop("boxf")
        cols = np.nonzero((out[0][..., 3] > 0).any(axis=0))[0]
        d["box"] = [0, 0, int(round((cols.max() - cols.min() + 1) * K * wf)), int(round(d["h"] * K * hf))]
    return d, np.concatenate(out, axis=1)
