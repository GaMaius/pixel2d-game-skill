"""타일 맵의 재료를 만든다: 지형 타일셋과 배치물 그림, 그리고 그 목록(data/tiles.json). 그림 생성은 하지 않는다.
규칙: docs/08-art-rules.md (도트 한 점 = 화면 2픽셀, 타일 32점).

사용: python tools/tiles/build_tiles.py [--preview out.png]
  assets_src/2d/pixelfactory/terrain_<이름>-source.png  →  assets/tiles/terrain_<이름>.png   (가로 16칸 × 세로 4줄, 한 칸 32점)
  assets_src/2d/pixelfactory/obj_*.png, anim_*.png      →  assets/props/<이름>.png          (프레임이 가로로 늘어선 띠, 점 단위)
  → data/tiles.json

지형 타일셋의 짜임(ArcanaUnity 의 TileGround 가 그대로 읽는다):
 - 지형 하나에 무늬 한 장(64×64점, 두 칸)만 둔다. 이음매가 보이지 않게 가장자리를 맞춘다. 이 한 장을 계속 다시 쓴다.
 - 그리는 타일은 맵의 칸에서 반 칸 어긋나 있다. 네 귀퉁이(왼위=1, 오른위=2, 왼아래=4, 오른아래=8) 가운데
   이 지형인 쪽의 합이 가로 칸 번호(0~15)다. 경계선은 들쭉날쭉하고 안쪽에 어두운 테를 두른다.
 - 세로 4줄은 무늬의 위상이다: 줄 번호 = (가로 짝홀) + 2×(세로 짝홀).
배치물: 생성 그림에서 하나씩 떼어, 정한 높이(점)로 맞추고, 제 색을 지키며 점 격자로 옮긴다.
움직이는 것은 네 프레임의 밑동을 한자리에 맞춘다.

모듈은 tools/tiles/tilekit/(새 배치물은 tilekit/prop_list.py 에 한 줄). 늘 이것 다음에 tools/world/make_first_light.py 를 돌린다.
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

from tilekit.cliff_faces import cliff_faces
from tilekit.common import K, PROPS, ROOT, SRC, T, TILES, dots, split, split_cells, whole
from tilekit.overlays import ground_marks, mugwort, night_windows, wall_caps
from tilekit.prop_list import PROP_LIST
from tilekit.props import prop
from tilekit.roofs import roof_images
from tilekit.terrain import FLAT, SOURCE, TERRAINS, terrain_sheet

def main():
    os.makedirs(TILES, exist_ok=True)
    os.makedirs(PROPS, exist_ok=True)
    for f in os.listdir(PROPS):
        if f.endswith(".png"):
            os.remove(os.path.join(PROPS, f))
    terrains, swatches = [], []
    for name, order, walk, rim in TERRAINS:
        if name not in FLAT and not os.path.exists(os.path.join(SRC, f"terrain_{SOURCE.get(name, name)}-source.png")):
            print("없음(건너뜀): terrain_" + name)
            continue
        swatches.append(terrain_sheet(name, rim))
        terrains.append({"id": name, "order": order, "walk": walk, "sheet": "Tiles/terrain_" + name})
        print("terrain", name)
    props, cache = [], {}
    for name, sheet, index, height, extra in PROP_LIST:
        if not os.path.exists(os.path.join(SRC, sheet + "-source.png")):
            print("없음(건너뜀):", name, "←", sheet)
            continue
        if sheet not in cache:
            cells = extra.get("cells", 4)
            cache[sheet] = whole(sheet) if index == "one" else split(sheet) if cells == 4 else split_cells(sheet, cells)
        props.append(prop(name, cache[sheet], index, height, {k: v for k, v in extra.items() if k != "cells"}))
    props += cliff_faces()
    chimney_img = next((img for d, img in props if d["id"] == "chimney"), None)
    props += roof_images(chimney_img)
    props += wall_caps()
    props += ground_marks()
    props += mugwort(props)
    props += night_windows(props)
    defs = []
    for d, img in props:
        dots.save(img, os.path.join(PROPS, d["id"] + ".png"))
        defs.append(d)
        print("prop", d["id"], f'{d["w"]}x{d["h"]}점', d["frames"])
    catalog = {"tile": T * K, "dot": K, "terrains": terrains, "props": defs}
    path = os.path.join(ROOT, "data", "tiles.json")
    io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n")
    print("wrote data/tiles.json")
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        row = np.concatenate([np.tile(s, (2, 2, 1)) for s in swatches], axis=1)
        strip_w = sum(img.shape[1] + 4 for _, img in props)
        strip_h = max(img.shape[0] for _, img in props)
        canvas = np.zeros((row.shape[0] + strip_h + 8, max(row.shape[1], strip_w), 4), np.uint8)
        canvas[...] = (104, 156, 80, 255)
        canvas[:row.shape[0], :row.shape[1], :3] = row
        x = 0
        for _, img in props:
            y = canvas.shape[0] - img.shape[0]
            a = img[..., 3:4] / 255.0
            canvas[y:y + img.shape[0], x:x + img.shape[1], :3] = (img[..., :3] * a + canvas[y:y + img.shape[0], x:x + img.shape[1], :3] * (1 - a)).astype(np.uint8)
            x += img.shape[1] + 4
        Image.fromarray(canvas, "RGBA").resize((canvas.shape[1] * 2, canvas.shape[0] * 2), Image.NEAREST).save(out)
        print("preview", out)


if __name__ == "__main__":
    main()
