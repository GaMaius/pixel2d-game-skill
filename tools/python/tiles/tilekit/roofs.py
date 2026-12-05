"""지붕 한 장(위에서 내려다본 지붕 띠를 건물 너비로)."""
import os

import numpy as np
from PIL import Image

from .common import Q, SRC, T, dots


# 지붕(2026-11-22): 위에서 내려다본 지붕 띠(뒤쪽 비탈의 가는 띠 · 용마루 · 앞쪽 비탈 · 처마)를 한 칸 너비 조각으로 잘라
# 집의 지붕 자리 위에 얹는다(tools/world/worldkit/buildings.py). 지붕은 ROOF_ROWS 줄이고, 처마는 ROOF_EAVE 점만큼 벽 위로 내려온다.
# 조각은 땅에 깔린 것(flat)으로 그려 사람·문·창·굴뚝이 늘 그 위에 온다(사람은 지붕 칸에 들어갈 수 없다).
ROOF_ROWS = 4
ROOF_EAVE = 16                     # 점
ROOF_PITCH = {"roof_tile_top": 8.0, "roof_thatch_top": 6.1}      # 원본의 한 점(픽셀), measure_pitch.py 로 쟀다


def _resize(img, w, h):
    """알파를 곱한 채 크기를 바꾼다(shrink 와 같은 방법, 가로·세로 크기를 따로 준다)."""
    f = img.astype(np.float32)
    f[..., :3] *= f[..., 3:4] / 255.0
    small = np.array(Image.fromarray(f.clip(0, 255).astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)).astype(np.float32)
    a = small[..., 3:4]
    small[..., :3] = np.where(a > 0, small[..., :3] * 255.0 / np.maximum(a, 1), 0)
    small[..., 3] = np.where(small[..., 3] >= 128, 255, 0)
    small[small[..., 3] == 0] = 0
    return small.clip(0, 255).astype(np.uint8)


def _course_period(img, y0, y1):
    """띠의 가운데(비탈)에서 위아래로 되풀이되는 줄(기와·이엉의 한 켜)의 높이(점)."""
    best, period = None, None
    for p in range(6, 32):
        if y1 - p <= y0:
            break
        d = np.abs(img[y0:y1 - p, :, :3].astype(np.int32) - img[y0 + p:y1, :, :3].astype(np.int32)).mean()
        if best is None or d < best:
            best, period = d, p
    return period, best


def roof_band(name):
    """terrain_<name>-source.png → 왼쪽과 오른쪽 끝이 이어지는 지붕 띠(점 그림, 높이 약 ROOF_ROWS 줄 + 처마).
    띠는 왼쪽과 오른쪽 끝이 이어지게 그려 달라고 한 것이다. 세 벌을 붙여 점으로 옮긴 뒤 가운데를 쓴다(벼랑 앞면과 같다).
    원본이 목표보다 낮으면 키우지 않고 비탈의 한 켜를 되풀이해 늘인다(키우면 점이 굵어진다)."""
    path = os.path.join(SRC, f"terrain_{name}-source.png")
    if not os.path.exists(path):
        print("없음(건너뜀): 지붕 ←", name)
        return None
    im = np.array(Image.open(path).convert("RGBA"))
    ys = np.nonzero((im[..., 3] > 24).any(axis=1))[0]
    im = im[ys.min():ys.max() + 1]
    pitch = ROOF_PITCH[name]
    target = ROOF_ROWS * T + ROOF_EAVE
    n = max(1, int(round(im.shape[1] / pitch / T)))
    nat_h = int(round(im.shape[0] / pitch))
    h = min(nat_h, target)
    triple = np.concatenate([im, im, im], axis=1)
    work = _resize(triple, 3 * n * T * Q, h * Q)
    out = dots.snap([work], colors=28)[0]
    band = out[:, n * T:2 * n * T]
    seam = np.abs(band[:, :1, :3].astype(np.int32) - out[:, 2 * n * T:2 * n * T + 1, :3].astype(np.int32)).mean()
    if band.shape[0] < target:
        p, d = _course_period(band, band.shape[0] // 4, band.shape[0] * 3 // 4)
        m = int(round((target - band.shape[0]) / float(p)))
        mid = band.shape[0] // 2
        block = band[mid:mid + p]
        band = np.concatenate([band[:mid]] + [block] * (m + 1) + [band[mid + p:]], axis=0)
        print(f"   {name}: 비탈의 한 켜({p}점, 차이 {d:.1f})를 {m}번 더 넣어 {band.shape[0]}점으로")
    band = dots.selout([band])[0]
    print(f"지붕 띠 {name}: {band.shape[1]}×{band.shape[0]}점(이음매 차이 {seam:.1f})")
    return band


# 건물마다 지붕 한 장(2026-11-22, 사용자 지적: "지붕이 길쭉한 무언가, 완전히 사각형 같다"; 참고: 스타듀 밸리와 고전 도트 마을).
# 칸 조각을 늘어놓은 지붕은 벽과 너비가 같은 긴 네모였다. 참고 그림의 지붕은 벽보다 삐져나오고(처마), 위 모서리가 깎여
# 용마루가 처마보다 짧고(모임지붕), 한쪽 비탈이 밝고 다른 쪽이 어둡고, 처마 밑에 그늘이 지고, 굴뚝이 지붕 위에 선다.
# 이름 → (지붕 띠, 너비(칸), 굴뚝 칸(왼쪽에서), 깎는 정도). worldkit.buildings.Town.building(rid=…) 의 너비와 같아야 한다(거기서 확인한다).
# 여관·기와집·오두막·방앗간·본채는 한 장짜리 그림(bld_*, 2026-11-23)이 되어 지붕을 따로 만들지 않는다.
# 초가 두 채도 그림(bld_cottage_a/b, 2026-11-23)이 와서 지붕을 따로 만드는 집이 없다. 만드는 법은 남겨 둔다(조립하는 집이 다시 생기면 적는다).
ROOF_SPECS = {}
ROOF_OVER = 10        # 점. 처마가 벽보다 양옆으로 나오는 너비
ROOF_SHADE = [(4, 104), (4, 56)]    # 처마 밑 그늘(점, 알파): 벽 위에 드리운다


def roof_images(chimney_img):
    bands = {}
    out = []
    for rid, (name, w, chim, inset_f) in ROOF_SPECS.items():
        if name not in bands:
            bands[name] = roof_band(name)
        band = bands[name]
        if band is None:
            continue
        hb = band.shape[0]
        wd = w * T + 2 * ROOF_OVER
        reps = -(-wd // band.shape[1]) + 1
        img = np.tile(band, (1, reps, 1))[:, (band.shape[1] // 3):(band.shape[1] // 3) + wd].copy()
        inset = hb * inset_f
        yy, xx = np.mgrid[0:hb, 0:wd]
        edge = inset * (1.0 - yy / float(hb - 1))            # 위로 갈수록 안으로 깎인다
        left = xx - edge                                       # 왼쪽 비탈 선에서 안으로 몇 점
        right = (wd - 1 - xx) - edge
        inside = (left >= 0) & (right >= 0)
        img[~inside] = 0
        rgb = img[..., :3].astype(np.float32)
        # 모서리 비탈(옆면): 비탈 선에서 안쪽 11점. 빛이 왼쪽 위에서 오므로 왼쪽은 조금, 오른쪽은 많이 어둡게.
        band_w = 11.0
        lf = np.where(inside & (left < band_w), 0.86, 1.0)
        rf = np.where(inside & (right < band_w), 0.64, 1.0)
        # 앞면과 옆면 사이의 마루선(모서리): 왼쪽은 밝게, 오른쪽은 짙게
        ridge_l = inside & (left >= band_w) & (left < band_w + 1.5) & (yy < hb - 6)
        ridge_r = inside & (right >= band_w) & (right < band_w + 1.5) & (yy < hb - 6)
        rgb *= (lf * rf)[..., None]
        rgb[ridge_l] = rgb[ridge_l] * 1.18 + 10
        rgb[ridge_r] = rgb[ridge_r] * 0.55
        img[..., :3] = rgb.clip(0, 255).astype(np.uint8)
        img = dots.selout([img])[0]
        # 굴뚝: 지붕 위(용마루 조금 아래)에 박아 넣는다(따로 놓으면 지붕에 가려진다)
        if chim is not None and chimney_img is not None:
            ch, cw = chimney_img.shape[:2]
            cx = ROOF_OVER + chim * T + T // 2 - cw // 2
            base = int(hb * 0.42)
            y0 = max(0, base - ch)
            src = chimney_img[ch - (base - y0):]
            region = img[y0:base, cx:cx + cw]
            a = src[..., 3:4] > 0
            region[:] = np.where(a, src, region)
        # 처마 밑 그늘
        shade_h = sum(h for h, _ in ROOF_SHADE)
        full = np.zeros((hb + shade_h, wd, 4), np.uint8)
        full[:hb] = img
        # 처마 끝(초가는 짚 끝이 들쭉날쭉하다)의 아래 몇 줄 가운데 하나라도 찬 열은 그늘을 받는다(한 줄만 보면 줄무늬가 졌다)
        last = (img[hb - 8:hb, :, 3] > 0).any(axis=0)
        y = hb
        for h, alpha in ROOF_SHADE:
            for k in range(h):
                full[y + k, last] = (20, 14, 30, alpha)
            y += h
        d = {"id": f"roof_{rid}", "sheet": f"Props/roof_{rid}", "frames": 1, "fps": 0, "w": wd, "h": full.shape[0],
             "sink": hb - ROOF_ROWS * T + shade_h, "block": [], "glow": 0, "emissive": False, "flat": False,
             "shadow": [0, 0], "roof_inset": round(inset, 2), "roof_band_h": hb, "roof_over": ROOF_OVER}
        print(f"지붕 roof_{rid}: {wd}×{full.shape[0]}점, 깎기 {inset:.0f}점")
        out.append((d, full))
    return out
