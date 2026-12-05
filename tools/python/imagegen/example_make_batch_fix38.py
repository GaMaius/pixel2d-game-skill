"""전체 아트 검증(2026-11-22)에서 새 그림이 있어야 고칠 수 있다고 본 것을 다시 뽑는다(이미지 생성 도구).
사용: python tools/pixelfactory/batches/make_batch_fix38.py  →  tools/pixelfactory/batches/batch_fix38.json
      (원본에서는 자동 입력 도구로 넘겼다) tools/pixelfactory/batches/batch_fix38.json
받은 뒤: chatgpt_queue.py collect → 이름과 그림이 맞는지 눈으로 본다 → build_tiles.py(돌문) · build_cast.py(단우·등까치)
         → harmony_check.py --strict · placement_check.py → export_to_unity.py.

무엇이 왜:
 - obj_lab_doors: 실습실 돌문(닫힌 것·열린 것)이 88점이라 사람 키(85점)와 같다. 크기 표(docs/08 2절)의 문은 120~125점.
   옛 그림은 88점이 제 격자라 키우면 점이 굵어진다(원본 격자를 넘기지 않는다). 크게 그린 그림을 새로 받는다(목표 120점).
 - n35_danu: 마을에서 보는 단우(서 있는 네 방향)가 앳된 얼굴이라, 대련하는 단우(d35_spar, 수염 자국이 있는 서른 줄)와
   다른 사람처럼 보인다. 대련 그림 쪽에 맞춘다.
 - b35_magpie_*_down / _up: 등까치의 앞·뒤 모습이 거의 위에서 내려다본 각도로 나왔다(앞모습은 꼬리가 머리 위로 서고,
   뒷모습은 날개를 편 새를 위에서 본 것). 옆모습·사람들과 같은 낮은 각도로 다시 뽑는다(재먹이의 뒷모습을 고친 문장과 같은 방식).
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
LAND = {"width": 192, "height": 128}      # 가로 그림(1536×1024): 반 칸이 96×128점

QUALITY = ("High-quality detailed pixel art in the style of the best late 16-bit / 32-bit era 2D JRPG overworld sprites. "
           "Careful shading with 4 to 5 tones per color, soft light from the upper left, clean dark colored outline (not "
           "pure black). Crisp square pixels on a consistent grid, NO anti-aliasing, NO blur, NO gradients, NO ground "
           "shadow. Slightly elevated three-quarter top-down view. Transparent background.")
PEOPLE = ("Stylized proportions: about 3.5 heads tall with a slightly large head and expressive face, compact body. Rich but "
          "readable detail: layered clothing folds, trim, straps and buckles clearly drawn. " + QUALITY)
ROW4 = ("Sprite sheet of ONE character standing idle shown in FOUR directions in a single horizontal row, evenly spaced in "
        "equal-width cells, identical size, feet on the same baseline: (1) facing down toward the viewer, (2) facing left, "
        "(3) facing right, (4) facing up away from the viewer. Same outfit, colors and proportions in all four.")
ANIM4 = ("Animation sprite sheet: FOUR frames of the SAME creature in a single horizontal row, evenly spaced in equal-width "
         "cells, identical scale, feet on the same baseline. Same colors and proportions in all frames.")
LOW = ("from the SAME low camera angle as a side view of a bird standing on the ground (the camera is only slightly above "
       "the bird, NOT looking down from above, NOT a top-down or bird's-eye view)")
FACE = {
    "down": (f"DIRECTION: in every frame it is seen from the FRONT, facing DOWN toward the viewer, {LOW}: we see its face, "
             "white chest and feet; its long tail is BEHIND its body and mostly hidden, only the tail tip shows low behind "
             "its legs (the tail does NOT stick up above its head). It is NOT a side view."),
    "up": (f"DIRECTION: in every frame it is seen from BEHIND, facing UP away from the viewer, {LOW}: we see its black back, "
           "folded wings with white patches and the long tail hanging down toward the ground in front of us; its head is at "
           "the top and its face is hidden. Its body is as tall and upright as in the front view, NOT long and flat. "
           "It is NOT a side view."),
}
MAGPIE = ("a large bold magpie the size of a hen: glossy black head and back, white belly and wing patches, a very long "
          "dark tail, a small ember-orange glint in its eye.")
MAG_MOVE = ("Frame 1: perched upright with wings folded. Frame 2: flying with wings raised. Frame 3: flying with wings "
            "pushed down. Frame 4: diving forward beak-first with wings swept back.")
MAG_ACT = ("Frame 1: on the ground pecking forward with beak down. Frame 2: standing on the ground with wings half open. "
           "Frame 3: recoiling when hit, feathers flying. Frame 4: lying on its side defeated.")

batch = [
    {"name": "obj_lab_doors",
     "prompt": f"{SHEET2} (1) the tall heavy double door of an old stone practice hall: thick oak planks in an arched "
               "fieldstone doorway, closed, each door leaf carved with one simple flame symbol, two iron ring handles, a "
               "worn stone threshold; the doorway is TALL (a grown man reaches only two thirds of its height) and fills "
               "its half from top to bottom; (2) exactly the same arched fieldstone doorway with both door leaves swung "
               f"open outward, pitch dark beyond. Both face the viewer squarely. {VIEW}{RURAL}{OBJ_QUALITY}", **LAND},
    {"name": "n35_danu",
     "prompt": f"{ROW4} The character: Danu, a lean swordsman in his early thirties, a former guard: clearly a grown man, "
               "NOT a youth: a weathered angular face with light dark stubble on the jaw, a faint scar on one cheek, calm "
               "tired eyes; short dark hair tied in a small knot; a weathered grey-blue guard coat with the insignia torn "
               f"off, a leather shoulder guard, a plain long sword at his hip. {PEOPLE}"},
]
for face in ("down", "up"):
    batch += [
        {"name": f"b35_magpie_move_{face}", "prompt": f"{ANIM4} {FACE[face]} {MAG_MOVE} The creature: {MAGPIE} {QUALITY}"},
        {"name": f"b35_magpie_act_{face}", "prompt": f"{ANIM4} {FACE[face]} {MAG_ACT} The creature: {MAGPIE} {QUALITY}"},
    ]

out = os.path.join(os.path.dirname(__file__), "batch_fix38.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(batch, ensure_ascii=False, indent=2) + "\n")
print(out, len(batch))
