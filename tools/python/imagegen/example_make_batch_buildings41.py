"""건물을 한 채씩 통째로 뽑는다(이미지 생성 도구, 2026-11-22).
사용: python tools/pixelfactory/batches/make_batch_buildings41.py  →  tools/pixelfactory/batches/batch_buildings41.json
      (원본에서는 자동 입력 도구로 넘겼다) tools/pixelfactory/batches/batch_buildings41.json --redo

왜(사용자 지적, 2026-11-22): 벽 타일 위에 지붕 띠를 얹고 모서리를 코드로 깎은 지붕은 "길쭉한 네모"였다가 "더 이상해졌다".
사용자가 준 참고 그림(농장 생활 게임풍 집 여섯 채)은 모두 집 한 채가 한 장의 그림이다:
 - 가파른 박공지붕이 앞을 보고, 두 비탈의 윗면이 위에서 내려다보여 그림 높이의 절반 이상을 차지한다.
 - 벽은 낮고, 나무 기둥·창틀·문·처마 그늘·덩굴·화분 같은 세부가 한 손으로 그려져 입체가 산다.
타일 조립으로는 이 입체가 나오지 않는다. 예전에 "건물은 조립한다"고 정한 까닭은 작게 뽑은 건물을 키워 점이 굵어진 것이었으므로,
크게 뽑아 줄여 쓰면(원본 격자보다 촘촘하게 만들지 않으면) 한 장짜리 건물도 점 굵기가 인물과 같다.
문은 그림의 가로 한가운데에 둔다(맵에서 문 칸에 맞춰 놓는다). 문등·사다리·간판처럼 이야기에 쓰는 것은 게임이 따로 놓는다.
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                   # 이웃 묶음(make_batch_*)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # view.py

VIEW = ("VIEW (very important): classic cozy farm-life pixel-art RPG building, seen from the FRONT and from ABOVE at about "
        "45 degrees. The building faces the viewer squarely and is NOT rotated (NOT isometric, NO diagonal placement): its "
        "front wall is a flat rectangle facing us, the vertical edges are vertical. The STEEP GABLE ROOF is the biggest "
        "part of the picture: we look down onto the two roof slopes so their top surfaces are clearly visible, the ridge "
        "runs from the front gable straight back, and the triangular front gable sits above the front wall. The front wall "
        "is fairly low (about one third of the total height). Thick roof overhang with a dark shadow under the eaves. ")
STYLE = ("Detailed pixel art in the style of the best cozy 16-bit / 32-bit era farm-life RPGs: chunky clean pixels on a "
         "consistent grid, a dark colored outline around the whole building, careful shading with 4 to 5 tones per color, "
         "warm light from the upper left (the left roof slope lighter, the right slope darker), NO anti-aliasing, NO blur, "
         "NO gradients, NO text, NO signs with letters. ")
RURAL = ("A handmade rural low-fantasy village: rough-hewn timber, whitewashed plaster, fieldstone, straw thatch or red "
         "clay roof tiles, iron hinges. NOT industrial, NOT modern, NO glass storefronts. ")
ONE = ("A SINGLE building centered in the image, drawn as LARGE as the canvas allows, filling it from top to bottom. The "
       "front door is placed EXACTLY at the horizontal center of the building. A small strip of the building's stone "
       "foundation at the bottom, NO ground, NO grass, NO path, NO fence, NO people, NO lamp post, NO cast shadow on the "
       "ground. Transparent background around the building. ")
PORT = {"width": 128, "height": 192}
LAND = {"width": 192, "height": 128}


def item(name, desc, canvas):
    d = {"name": name, "prompt": f"{ONE}The building: {desc} {VIEW}{RURAL}{STYLE}"}
    d.update(canvas)
    return d


batch = [
    item("bld_cottage_a", "a small one-story village cottage with half-timbered walls (dark oak beams, cream plaster), a "
         "steep golden straw THATCH gable roof with a thick rounded thatch edge, a plank front door with a small thatched "
         "porch hood, one small window with shutters and a flower box, a short stone chimney on the right roof slope.", PORT),
    item("bld_cottage_b", "a small one-story village cottage with a fieldstone lower wall and cream plaster above, a steep "
         "golden straw THATCH gable roof combed smooth, a round-topped plank front door, two small windows with green "
         "shutters on either side of the door, ivy climbing up the left corner, no chimney.", PORT),
    item("bld_house_clay", "a one-and-a-half-story village house with half-timbered walls (dark oak beams, cream plaster), "
         "a steep RED CLAY TILE gable roof with a small front dormer window in the gable, a plank front door under a little "
         "tiled hood, one window with a flower box, a stone chimney with a wisp of smoke on the left slope.", PORT),
    item("bld_inn", "the village INN, a TWO-story half-timbered building (dark oak beams, cream plaster) with a steep RED CLAY "
         "TILE gable roof, a wide double front door with a stone step, a row of three small windows with flower boxes on "
         "the upper floor, two windows on the ground floor, a wooden bracket for a hanging sign with NO sign on it, a big "
         "stone chimney on the right side. It is clearly bigger and taller than a cottage.", PORT),
    item("bld_hut", "a humble shepherd's HUT: one room, low fieldstone walls with timber corner posts, a steep shaggy "
         "weathered straw THATCH roof, a narrow plank door, one tiny shuttered window, a bundle of dried herbs hanging by "
         "the door, a little moss on the thatch. It is small and plain.", PORT),
    item("bld_mill", "the village MILL house: a sturdy fieldstone ground floor and a timber upper gable, a steep RED CLAY "
         "TILE gable roof, a wide plank double door at the center, a small loft door high in the front gable with a wooden "
         "hoist beam and rope sticking out above it, a few grain sacks leaning beside the door, one small window.", PORT),
    item("bld_hall", "an old ABANDONED stone school hall of a magic academy: a long two-story building of grey dressed "
         "stone, a steep RED CLAY TILE roof with a few missing tiles and moss, a tall ARCHED double oak door at the center "
         "in a carved stone frame, two tall arched windows with cracked leaded glass on each side of the door, two square "
         "stone pillars at the corners, a round window in the front gable, faded red banners hanging beside the door. It is "
         "wide and grand but neglected.", LAND),
]

out = os.path.join(os.path.dirname(__file__), "batch_buildings41.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(batch, ensure_ascii=False, indent=2) + "\n")
print(out, len(batch))
