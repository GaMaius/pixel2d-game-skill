"""한 화면으로 녹는가 — 물건·인물을 제 땅 위에 놓고 재 보는 검사(docs/08-art-rules.md 3.6절).

사용: python tools/art/harmony_check.py [out.png] [--strict]
  data/tiles.json, assets/tiles, assets/props, assets/sprites 를 읽는다. 새 그림을 넣거나 가공을 바꾼 뒤에 돌린다.
  out.png 를 주면 땅 네 가지(풀·밀·흙·돌바닥) 위에 물건과 주인공을 게임처럼(발밑 그림자까지) 놓은 시험 화면을 그린다.
  --strict 이면 어긋난 것이 하나라도 있을 때 1 로 끝난다.

왜 있나(2026-11-19): 그림을 하나씩 따로 보고 넣다 보니, 저마다는 괜찮은데 화면에 모으면 물건이 땅 위에 오려 붙인
스티커처럼 떴다. 원인 넷을 숫자로 잰다.
  1. 테: 모든 물건이 같은 검은 테(LINE)를 두르고 바닥에는 테가 없다 → 물건의 바깥 테 가운데 LINE 이 20% 이하여야 한다.
  2. 그림자: 서 있는 물건은 발밑 그림자가 있어야 한다(tiles.json 의 shadow).
  3. 밝기: 물건 안쪽의 가운데 밝기가 제 땅의 가운데 밝기의 0.45~1.6배.
  4. 초록: 풀밭에 서는 풀·덤불·나무의 초록은 풀밭의 초록과 색상이 25도 안쪽.
  5. 바닥의 결: 자연 지형(풀·흙·밀·마른 풀)에서 가장 흔한 한 색이 바닥의 55% 이하가 목표다(너무 누르면 물건만 뜬다).
     72%를 넘으면 어긋남, 그 사이는 주의.
"""
import colorsys
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "dots"))
import dots  # noqa: E402

# 물건이 주로 놓이는 땅. 시험 화면에도 이 땅 위에 놓는다.
HOME = {
    "grass": ["tree", "bush", "grass_tuft", "grass_tuft", "grass_tuft", "lamp_lit", "signpost", "stone_wall", "fence_h", "boulder"],
    "wheat": ["wheat_clump", "wheat_clump", "wheat_clump", "sheaf", "pinwheel"],
    "dirt": ["cart", "sacks", "barrel", "campfire", "rock_flat"],
    "cobble": ["well", "stall", "bench", "barricade"],
}
GREEN = {"tree", "bush", "grass_tuft"}
NATURAL = ["grass", "dirt", "wheat", "drygrass"]
SHADOW_RGBA = (20, 14, 30, 115)     # 게임과 같은 색(Draw.ShadowColor, 45%)
SHADOW_DROP = 0.3                    # 타원의 가운데를 밑동보다 높이의 30% 아래에(Draw.ShadowDrop)


def load(path):
    return np.array(Image.open(path).convert("RGBA"))


def hue_deg(cols):
    hs = [colorsys.rgb_to_hsv(*(c / 255.0)) for c in cols]
    return np.array([h * 360 for h, s, v in hs if s > 0.15 and v > 0.12])


def rim_mask(a):
    hole = np.ones((a.shape[0] + 2, a.shape[1] + 2), bool)
    hole[1:-1, 1:-1] = ~a
    return a & (hole[:-2, 1:-1] | hole[2:, 1:-1] | hole[1:-1, :-2] | hole[1:-1, 2:])


def ground_px(name):
    im = load(os.path.join(ROOT, "assets", "tiles", f"terrain_{name}.png"))
    tp = im.shape[0] // 4
    return im[:tp * 4, 15 * tp:16 * tp]       # 네 귀퉁이가 다 찬 칸(모서리 조합 15)의 네 위상


def ellipse(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - w / 2) / (w / 2)) ** 2 + ((yy + 0.5 - h / 2) / (h / 2)) ** 2 <= 1.0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    strict = "--strict" in sys.argv
    cat = json.load(io.open(os.path.join(ROOT, "data", "tiles.json"), encoding="utf-8"))
    props = {p["id"]: p for p in cat["props"]}
    bad = []

    print("바닥의 결(가장 흔한 한 색의 몫: 목표 55% 이하, 72%를 넘으면 어긋남)")
    for name in NATURAL:
        if not os.path.exists(os.path.join(ROOT, "assets", "tiles", f"terrain_{name}.png")):
            continue
        g = ground_px(name)[..., :3].reshape(-1, 3)
        _, cnt = np.unique(g, axis=0, return_counts=True)
        share = cnt.max() / cnt.sum()
        # 풀밭은 원본 그림의 결이 약해 누르기를 풀어도 70% 안팎이다(더 풀면 점이 자글거린다). 결이 굵은 풀밭 그림을
        # 새로 뽑기 전까지는 주의로만 알린다. 고치기 전(76%)으로 돌아가면 어긋남이다.
        mark = "OK " if share <= 0.55 else "주의" if share <= 0.72 else "어긋남"
        print(f"  {mark} {name:9} {share * 100:4.0f}%  색 {len(cnt)}")
        if share > 0.72:
            bad.append(f"바닥 {name}: 한 색이 {share * 100:.0f}%")

    print("물건(테의 LINE 몫 ≤20% · 그림자 · 밝기 0.45~1.6배 · 초록 색상 차 ≤25도)")
    for ground, names in HOME.items():
        gp = ground_px(ground)[..., :3].reshape(-1, 3)
        g_l = float(np.median(dots.luma(gp)))
        g_h = float(np.median(hue_deg(gp))) if ground == "grass" else None
        for name in dict.fromkeys(names):
            p = props.get(name)
            if not p:
                continue
            im = load(os.path.join(ROOT, "assets", "props", name + ".png"))[:, :p["w"]]
            a = im[..., 3] > 0
            rim = rim_mask(a)
            line = (rim & np.all(im[..., :3] == np.array(dots.LINE), axis=2)).sum() / max(1, rim.sum())
            inner = im[a & ~rim][:, :3]
            ratio = float(np.median(dots.luma(inner))) / g_l
            sh = p.get("shadow") or [0, 0]
            notes = []
            if line > 0.20:
                notes.append(f"검은 테 {line * 100:.0f}%")
            if not (0.45 <= ratio <= 1.6):
                notes.append(f"밝기 {ratio:.2f}배")
            if name not in ("grass_tuft", "wheat_clump", "rock_flat") and sh[0] <= 0:
                notes.append("그림자 없음")
            dh = None
            if name in GREEN and g_h is not None:
                hs = hue_deg(inner)
                hs = hs[(hs > 50) & (hs < 180)]
                if len(hs):
                    dh = abs(float(np.median(hs)) - g_h)
                    if dh > 25:
                        notes.append(f"초록 색상 {dh:.0f}도 어긋남")
            print(f"  {'OK ' if not notes else '어긋남'} {ground:6} {name:12} 테 {line * 100:3.0f}%  밝기 {ratio:.2f}배  "
                  f"그림자 {sh[0]}×{sh[1]}" + (f"  초록 차 {dh:.0f}도" if dh is not None else "") + ("  ← " + ", ".join(notes) if notes else ""))
            if notes:
                bad.append(f"{name}: " + ", ".join(notes))

    if args:
        render(args[0], cat, props)
    print(f"어긋난 것 {len(bad)}개" + (": " + "; ".join(bad) if bad else ""))
    if strict and bad:
        sys.exit(1)


def render(out, cat, props):
    """땅 네 띠(각 240×110점) 위에 물건을 늘어놓고, 풀밭에는 주인공도 세운다. 화면 배율(한 점 = 2픽셀)로 저장."""
    bw, bh = 240, 110
    canvas = np.zeros((bh * len(HOME), bw, 4), np.uint8)
    rng = np.random.default_rng(3)
    for k, (ground, names) in enumerate(HOME.items()):
        tile = ground_px(ground)
        tp = tile.shape[1]
        for y in range(0, bh, tp):
            for x in range(0, bw, tp):
                ph = ((x // tp) & 1) + 2 * ((y // tp) & 1)
                cell = tile[ph * tp:(ph + 1) * tp][:min(tp, bh - y), :min(tp, bw - x)]
                canvas[k * bh + y:k * bh + y + cell.shape[0], x:x + cell.shape[1]] = cell
        items = list(names)
        if ground == "grass":
            items.append("@hero")
        base = k * bh + bh - 12
        xs = np.linspace(18, bw - 18, len(items))
        placed = []
        for i, name in enumerate(items):
            if name == "@hero":
                sheet = load(os.path.join(ROOT, "assets", "sprites", "hero35", "hero35_idle.png"))
                spr, pivot, sink, shadow = sheet[2 * 108:3 * 108], (52, 102), 0, [30, 13]
            else:
                p = props[name]
                spr = load(os.path.join(ROOT, "assets", "props", name + ".png"))[:, :p["w"]]
                pivot, sink, shadow = (p["w"] // 2, p["h"]), p["sink"], p.get("shadow") or [0, 0]
            by = base - (18 if i % 2 else 0) + int(rng.integers(-3, 4))
            placed.append((by, int(xs[i]), spr, pivot, sink, shadow))
        for by, cx, spr, pivot, sink, shadow in placed:          # 그림자를 먼저(땅 바로 위)
            if shadow[0] > 0:
                m = ellipse(int(shadow[0]), int(shadow[1]))
                y0, x0 = by + int(round(m.shape[0] * SHADOW_DROP)) - m.shape[0] // 2, cx + 2 - m.shape[1] // 2
                reg = canvas[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
                mm = m[:reg.shape[0], :reg.shape[1]]
                al = SHADOW_RGBA[3] / 255.0
                reg[mm, :3] = (reg[mm, :3] * (1 - al) + np.array(SHADOW_RGBA[:3]) * al).astype(np.uint8)
        for by, cx, spr, pivot, sink, shadow in sorted(placed, key=lambda t: t[0]):
            y0, x0 = by - pivot[1] + sink, cx - pivot[0]
            h, w = spr.shape[:2]
            ya, xa = max(0, -y0), max(0, -x0)
            reg = canvas[max(0, y0):y0 + h, max(0, x0):x0 + w]
            s = spr[ya:ya + reg.shape[0], xa:xa + reg.shape[1]]
            m = s[..., 3] > 0
            reg[m] = s[m]
    img = Image.fromarray(canvas, "RGBA").resize((bw * dots.DOT, bh * len(HOME) * dots.DOT), Image.NEAREST)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out)
    print("시험 화면 →", out)


if __name__ == "__main__":
    main()
