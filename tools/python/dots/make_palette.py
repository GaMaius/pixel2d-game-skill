"""게임 전체가 쓰는 하나의 팔레트를 정한다. 한 번 만들고 고정한다(다시 만들려면 --force).

사용: python tools/dots/make_palette.py [--force]
  → assets/palette/arcana.json, assets/palette/arcana.png

이미 있는 그림(주인공, 마을 사람, 들짐승, 지형)에서 색을 모아 56색으로 줄이고, 테의 색과 흰색을 더한다.
팔레트를 바꾸면 모든 그림의 색이 함께 바뀌므로, 정한 뒤에는 함부로 다시 만들지 않는다.
"""
import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "palette")


def main():
    path = os.path.join(OUT, "arcana.json")
    if os.path.exists(path) and "--force" not in sys.argv:
        print("이미 있다(고정). 다시 만들려면 --force:", path)
        return
    rng = np.random.default_rng(1)
    px = []
    # 인물·짐승: 그림마다 같은 수만큼 뽑아 큰 그림이 색을 독차지하지 않게 한다.
    for f in sorted(glob.glob(os.path.join(ROOT, "assets", "sprites", "*", "*.png"))):
        a = np.array(Image.open(f).convert("RGBA"))
        p = a[a[..., 3] > 200][:, :3]
        if len(p):
            px.append(p[rng.choice(len(p), min(4000, len(p)), replace=False)])
    # 지형: 색 맞춤을 거친 뒤의 색을 쓴다(build_tiles.py 의 TONE 과 같은 값).
    tone = {"grass": (0.72, (1.02, 0.94, 0.86)), "dirt": (0.85, (0.98, 0.96, 0.92)), "wheat": (0.82, (0.98, 0.95, 0.86))}
    for f in sorted(glob.glob(os.path.join(ROOT, "assets_src", "2d", "pixelfactory", "terrain_*-source.png"))):
        name = os.path.basename(f)[len("terrain_"):-len("-source.png")]
        a = np.array(Image.open(f).convert("RGB")).reshape(-1, 3).astype(np.float32)
        a = a[rng.choice(len(a), 30000, replace=False)]
        sat, mul = tone.get(name, (0.85, (1, 1, 1)))
        g = a.mean(axis=1, keepdims=True)
        px.append(((g + (a - g) * sat) * np.array(mul)).clip(0, 255).astype(np.uint8))
    allpx = np.concatenate(px)
    q = Image.fromarray(allpx.reshape(1, -1, 3), "RGB").quantize(colors=56, method=Image.MEDIANCUT, kmeans=4)
    pal = np.array(q.getpalette()[:56 * 3]).reshape(-1, 3)
    cols = {tuple(int(v) for v in c) for c in pal}
    cols |= {(23, 19, 28), (255, 255, 255), (245, 226, 160), (255, 190, 90)}      # 테, 흰색, 불빛 둘
    # 손으로 보탠 색: 줄여 놓은 팔레트에 빠져 있던 살빛 셋, 남색 외투 셋, 잎의 초록 둘.
    cols |= {(246, 208, 172), (224, 166, 128), (176, 116, 88), (74, 90, 130), (52, 64, 98), (36, 44, 70),
             (104, 150, 70), (62, 110, 56)}
    # 참고 스타일에 맞춘 밝은 풀빛 셋과 길의 밝은 흙빛 둘(2026-11-17).
    cols |= {(158, 196, 98), (132, 176, 84), (110, 156, 74), (214, 178, 128), (190, 150, 104)}
    cols = sorted(cols, key=lambda c: (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]))
    os.makedirs(OUT, exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(
        {"name": "arcana", "note": "게임 전체가 쓰는 색. 고정한다. docs/08-art-rules.md", "colors": ["#%02x%02x%02x" % c for c in cols]},
        ensure_ascii=False, indent=1) + "\n")
    sw = np.zeros((32, 32 * len(cols), 3), np.uint8)
    for i, c in enumerate(cols):
        sw[:, i * 32:(i + 1) * 32] = c
    Image.fromarray(sw, "RGB").save(os.path.join(OUT, "arcana.png"))
    print(len(cols), "colors →", path)


if __name__ == "__main__":
    main()
