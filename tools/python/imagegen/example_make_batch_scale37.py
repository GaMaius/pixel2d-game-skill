"""사람 키(85점)에 맞춰 키 큰 물건을 크게 다시 뽑는다(이미지 생성 도구, 2026-11-19).
사용: python tools/pixelfactory/batches/make_batch_scale37.py  →  tools/pixelfactory/batches/batch_scale37.json
      (원본에서는 자동 입력 도구로 넘겼다) tools/pixelfactory/batches/batch_scale37.json

왜: 인물을 58점에서 85점으로 키울 때(2026-11-17) 세상의 물건은 58점짜리 사람에 맞춘 크기로 남았다.
문·길등·벽이 사람 키와 같고 나무가 사람의 1.6배라, 사람이 모형 세트 위의 인형처럼 겉돈다(docs/08-art-rules.md 2절).
키우면 점이 굵어지므로(원본 격자를 넘기지 않는다) 크게 그린 그림을 새로 받는다.

목표 높이(점): 나무 185, 길등 135, 집 문·본채 문 120, 안쪽 문 110, 사다리 115, 좌판 100, 우물 100,
선반 100, 수납장 100, 길잡이 말뚝 75, 돌기둥 125, 무너진 문 125, 쉼터 125.
ChatGPT 그림은 한 점이 8픽셀쯤이라 가로 그림(1536×1024)의 반 칸은 96×128점, 세로 그림(1024×1536)은 128×192점이다.
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                   # 이웃 묶음(make_batch_*)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # view.py

from view import OBJECT_VIEW as VIEW  # noqa: E402

OBJ_QUALITY = ("High-quality detailed pixel art in the style of the best late 16-bit / 32-bit era 2D JRPG object sprites. "
               "Careful shading with 4 to 5 tones per color. Rich fine detail at the same density as a detailed character "
               "sprite: wood grain lines, nail heads, small chips and cracks, moss in the joints, small 1-pixel highlights. "
               "Clean outline. Crisp square pixels on a consistent grid, NO anti-aliasing, NO blur, NO gradients, NO "
               "ground shadow, NO floor, NO wall behind the object. Transparent background.")
RURAL = ("Handmade rural low-fantasy craftsmanship: rough-hewn timber, fieldstone, hemp rope, clay pots, hammered iron "
         "bands only. NOT industrial, NO ornate metalwork. ")
SHEET2 = ("Sprite sheet of exactly TWO separate objects side by side in a single horizontal row, each centered in its own "
          "equal-width half of the image, bases on the same baseline, drawn at the SAME scale:")
ONE = "A single object centered in the image, drawn as LARGE as the canvas allows, filling the image from top to bottom:"
LAND = {"width": 192, "height": 128}      # 가로 그림(1536×1024)
PORT = {"width": 128, "height": 192}      # 세로 그림(1024×1536)


def item(name, text, canvas):
    d = {"name": name, "prompt": f"{text} {VIEW}{RURAL}{OBJ_QUALITY}"}
    d.update(canvas)
    return d


batch = [
    item("obj_c_tree", f"{ONE} a big old broadleaf oak tree: a thick gnarled trunk with spreading roots at the base, a wide "
         "rounded crown made of many dark-green leaf clusters, a few brownish autumn leaves, seen from the front and "
         "slightly above. The crown fills the upper two thirds of the image.", PORT),
    item("obj_c_lamps", f"{SHEET2} (1) a TALL wooden village lamp post: a single straight vertical log post on a small "
         "fieldstone footing, a short crossbar near the top holding a hanging iron-framed glass lantern with a warm lit "
         "flame; the post is very tall and thin and fills its half from top to bottom; (2) the SAME lamp post with the "
         "lantern UNLIT, dark cold glass. Both perfectly vertical, seen from the front.", PORT),
    item("obj_c_doors", f"{SHEET2} (1) a tall house front door set in a timber frame, as seen on a half-timbered cottage: "
         "a heavy plank door with iron hinges and a ring handle, a small thatched porch roof above it, a stone step below; "
         "(2) the main door of a large old stone hall: a tall arched double plank door with iron bands, in a heavy carved "
         "stone frame, two stone steps below. Both doors face the viewer squarely and fill their halves from top to "
         "bottom.", LAND),
    item("obj_c_door_ladder", f"{SHEET2} (1) a tall interior plank door in a simple wooden frame, iron hinges, a wooden "
         "latch, facing the viewer squarely, filling its half from top to bottom; (2) a tall wooden ladder leaning upright, "
         "two straight rails and eight rungs tied with rope, perfectly vertical, as tall as the door.", LAND),
    item("obj_c_stall_well", f"{SHEET2} (1) a village market stall facing the viewer squarely: a wooden table front, a "
         "striped red-and-cream cloth awning held HIGH on two tall front posts (a grown man could stand under it), baskets "
         "of turnips and apples on the table, perfectly symmetric, NO side faces visible; (2) a round fieldstone village "
         "well seen from the front: a low round stone wall (front curve and top rim visible), two TALL upright wooden posts "
         "on the left and right holding a crossbeam with a small gabled wooden roof high above, a rope and wooden bucket "
         "hanging in the middle, perfectly symmetric. Both are as tall as their halves.", LAND),
    item("obj_c_shelf_cabinet", f"{SHEET2} (1) a TALL wooden shelf facing the viewer squarely, taller than a man: five "
         "shelves with clay jars, folded cloth, bundles of herbs and a few books, plain plank sides; (2) a TALL wooden "
         "cupboard facing the viewer squarely: two plank doors with iron hinges, a drawer row below, a few jars on top. "
         "Both fill their halves from top to bottom.", LAND),
    item("obj_c_sign_pillar", f"{SHEET2} (1) a wooden road signpost: a single upright post with two rough plank arrow "
         "signs pointing left and right, about 60 percent as tall as the pillar beside it; (2) a tall square fieldstone "
         "pillar from the front of an old stone hall: stacked dressed stone blocks, a plain capital on top, a wider base "
         "block, moss in the joints, filling its half from top to bottom.", LAND),
    item("obj_c_ruin_gate", f"{ONE} the ruined stone gate of an old abandoned practice yard: two tall broken fieldstone "
         "gate pillars on the left and right with a fallen wooden lintel beam leaning between them, rubble at the base, "
         "creeping moss and grass, an open passage in the middle wide enough for two people, facing the viewer squarely. "
         "It fills the image from left to right.", LAND),
    item("obj_c_shelter", f"{ONE} a small roadside rest shelter facing the viewer squarely: four tall rough log posts "
         "holding a steep thatched roof high above head height, a plank bench under the roof, a wooden water bucket "
         "beside the bench, open on the front. It fills the image from left to right.", LAND),
]

out = os.path.join(os.path.dirname(__file__), "batch_scale37.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(batch, ensure_ascii=False, indent=2) + "\n")
print(len(batch), "items ->", out)
