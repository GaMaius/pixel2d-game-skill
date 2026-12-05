"""적과 대련 상대의 앞·뒤 모습, 그리고 재먹이의 네 방향 다시 그리기.
사용: python tools/pixelfactory/batches/make_batch_dirs35.py  →  tools/pixelfactory/batches/batch_dirs35.json
규칙: docs/08-art-rules.md 3절 "보는 각도" — 사람·짐승은 네 방향(앞·뒤·옆, 왼쪽은 오른쪽을 뒤집는다).

왜: 주인공과 마을 사람은 네 방향인데 잿쥐·등까치·재먹이·대련하는 단우는 옆모습뿐이었다. 위아래로 마주 서도 옆을 보고 싸웠다.
 - 잿쥐·등까치: 옆모습(b35_*_move, b35_*_act)은 그대로 쓰고, 같은 프레임 구성의 앞(_down)·뒤(_up) 모습을 더 뽑는다.
 - 대련하는 단우: 옆모습(d35_spar)은 그대로, 앞·뒤를 더 뽑는다.
 - 재먹이: 예전 그림(eater_*)은 작게 그린 것을 키워 써서 점이 굵다. 옆·앞·뒤를 모두 새로 뽑는다(e35_*).
   옆모습은 길어서 한 장에 두 프레임만 담는다(한 프레임 135×90점). 앞·뒤는 폭이 좁아 한 장에 네 프레임.
이름: <묶음>_<동작>[_a|_b][_down|_up]. 가공은 tools/dots/build_cast.py.
"""
import io
import json
import os

QUALITY = ("High-quality detailed pixel art in the style of the best late 16-bit / 32-bit era 2D JRPG overworld sprites. "
           "Careful shading with 4 to 5 tones per color, soft light from the upper left, clean dark colored outline (not "
           "pure black). Crisp square pixels on a consistent grid, NO anti-aliasing, NO blur, NO gradients, NO ground "
           "shadow. Classic top-down JRPG camera looking slightly down from above. Transparent background.")
PEOPLE = ("Stylized proportions: about 3.5 heads tall with a slightly large head and expressive face, compact body. Rich but "
          "readable detail: layered clothing folds, trim, straps and buckles clearly drawn. " + QUALITY)
ANIM4 = ("Animation sprite sheet: FOUR frames of the SAME creature in a single horizontal row, evenly spaced in equal-width "
         "cells, identical scale, feet on the same baseline. Same colors and proportions in all frames.")
ANIM2 = ("Animation sprite sheet: exactly TWO frames of the SAME creature side by side in a single horizontal row, each "
         "centered in its own equal-width half of the image, identical scale, feet on the same baseline, each drawn as "
         "LARGE as its half allows. Same colors and proportions in both frames.")
ANIM_CHAR = ("Animation sprite sheet: FOUR frames of the SAME character in a single horizontal row, evenly spaced in "
             "equal-width cells, identical scale and proportions in every frame, feet on the same baseline. Same outfit "
             "and colors in all frames.")
# 방향: 옆(오른쪽 보기), 앞(아래 = 보는 사람 쪽), 뒤(위 = 보는 사람 반대쪽)
FACE = {
    "side": "DIRECTION: strict side view, facing RIGHT, in every frame.",
    "down": ("DIRECTION: in every frame it is seen from the FRONT, facing DOWN toward the viewer: we see its face, chest "
             "and front limbs, and its body extends away behind it. It is NOT a side view. 'Forward' means toward the "
             "viewer (the bottom of the image)."),
    "up": ("DIRECTION: in every frame it is seen from BEHIND, facing UP away from the viewer: we see its back and tail, "
           "its head is toward the top of the image and its face is hidden. It is NOT a side view. 'Forward' means away "
           "from the viewer (the top of the image)."),
}
# 재먹이의 뒷모습: 처음 뽑은 것(e35_*_upA, 쓰지 않는다)은 위에서 내려다본 것처럼 길고 좁게 나왔다(너비가 앞모습의 0.75배).
# 앞모습과 같은 낮은 각도에서, 엉덩이가 화면 가까이 넓게 보이도록 문장을 더 못박아 다시 뽑는다.
FACE_EATER_UP = ("DIRECTION: in every frame it is seen from BEHIND, facing UP away from the viewer, from the SAME low camera "
                 "angle as a front view (NOT from above, NOT a top-down view): its broad heavy rump and hind legs are nearest "
                 "to the viewer and fill the lower part of the frame, the back rises behind them up to the shoulders, the head "
                 "is far away at the top and mostly hidden. Its body looks as WIDE and bulky as in a front view, not long and "
                 "narrow. A short stubby tail. It is NOT a side view. 'Forward' means away from the viewer (the top of the "
                 "image).")
FACE_MAN = {
    "down": ("DIRECTION: in every frame he is seen from the FRONT, facing DOWN toward the viewer: we see his face and "
             "chest. It is NOT a side view. 'Forward' means toward the viewer, so the sword points down toward the bottom "
             "of the image."),
    "up": ("DIRECTION: in every frame he is seen from BEHIND, facing UP away from the viewer: we see his back and the knot "
           "of his hair, his face is hidden. It is NOT a side view. 'Forward' means away from the viewer, so the sword "
           "points up toward the top of the image."),
}
RAT = ("an oversized ash-grey field rat the size of a small dog, soot-dusted fur, pale ash smudges on its muzzle and paws, "
       "long bare tail, small ember-orange eyes.")
MAGPIE = ("a large bold magpie the size of a hen: glossy black head and back, white belly and wing patches, a very long "
          "dark tail, a small ember-orange glint in its eye.")
EATER = ("a huge badger-like beast the size of a bear, called the ash-eater: heavy low body, fur as dark as soot and ash, "
         "heavy digging claws, a pale ash-grey stripe running from its nose over its head, small ears, a faint ember-orange "
         "glow showing between its ribs as if it had swallowed fire, cold misty breath. It looks hungry and cold, not evil.")
DANU = ("Danu, a lean swordsman in his early thirties, a former guard: short dark hair tied in a small knot, a weathered "
        "grey-blue guard coat with the insignia torn off, a leather shoulder guard.")

RAT_MOVE = "Frames 1 to 4: a scurrying run cycle, running forward."
RAT_ACT = ("Frame 1: crouching wind-up before a lunge. Frame 2: lunging forward biting with open mouth. Frame 3: recoiling "
           "in pain when hit. Frame 4: lying on its side defeated.")
MAG_MOVE = ("Frame 1: perched upright with wings folded. Frame 2: flying with wings raised. Frame 3: flying with wings "
            "pushed down. Frame 4: diving forward beak-first with wings swept back.")
MAG_ACT = ("Frame 1: on the ground pecking forward with beak down. Frame 2: standing on the ground with wings half open. "
           "Frame 3: recoiling when hit, feathers flying. Frame 4: lying on its side defeated.")
SPAR = ("Frame 1: ready stance, a plain WOODEN practice sword held forward in both hands. Frame 2: wind-up, drawing the "
        "wooden sword back at hip level before a thrust. Frame 3: full lunge, thrusting the wooden sword straight forward. "
        "Frame 4: knocked off balance, dropped to one knee with the sword lowered.")
# 재먹이의 동작(네 프레임씩). 옆모습은 앞의 둘(_a)과 뒤의 둘(_b)로 나눠 뽑는다.
EATER_CLIPS = {
    "move": ["walking slowly and heavily with lowered head, left front paw forward",
             "walking, body low, legs gathered under it",
             "walking, right front paw forward",
             "walking, legs gathered again, head swaying"],
    "swipe": ["rearing up slightly and raising one front paw high, claws spread (wind-up)",
              "swiping that claw forward and down in a wide arc",
              "swiping again with the other front paw",
              "settling back down on all fours"],
    "pounce": ["crouching very low, body coiled like a spring, eyes glowing (long wind-up)",
               "leaping forward fully stretched out, claws reaching",
               "landing heavily with both front claws slammed down",
               "recovering, shaking its head"],
    "feed": ["lowering its head to the ground to lick up fire, the glow between its ribs getting brighter",
             "head all the way down eating, its back and shoulders exposed",
             "choking and collapsing forward after swallowing too much fire, chest glowing bright orange",
             "lying collapsed flat on its belly, panting, defeated"],
}


def frames_text(items, first=1):
    return " ".join(f"Frame {first + i}: {t}." for i, t in enumerate(items))


batch = []
for face in ("down", "up"):
    batch += [
        {"name": f"b35_rat_move_{face}", "prompt": f"{ANIM4} {FACE[face]} {RAT_MOVE} The creature: {RAT} {QUALITY}"},
        {"name": f"b35_rat_act_{face}", "prompt": f"{ANIM4} {FACE[face]} {RAT_ACT} The creature: {RAT} {QUALITY}"},
        {"name": f"b35_magpie_move_{face}", "prompt": f"{ANIM4} {FACE[face]} {MAG_MOVE} The creature: {MAGPIE} {QUALITY}"},
        {"name": f"b35_magpie_act_{face}", "prompt": f"{ANIM4} {FACE[face]} {MAG_ACT} The creature: {MAGPIE} {QUALITY}"},
        {"name": f"d35_spar_{face}", "prompt": f"{ANIM_CHAR} {FACE_MAN[face]} {SPAR} The character: {DANU} {PEOPLE}"},
    ]
# 재먹이: 먼저 걷기와 할퀴기(싸움에 늘 보이는 것), 그다음 덮치기와 먹기.
for clip in ("move", "swipe", "pounce", "feed"):
    f = EATER_CLIPS[clip]
    batch += [
        {"name": f"e35_{clip}_a", "prompt": f"{ANIM2} {FACE['side']} {frames_text(f[:2])} The creature: {EATER} {QUALITY}"},
        {"name": f"e35_{clip}_b", "prompt": f"{ANIM2} {FACE['side']} {frames_text(f[2:])} The creature: {EATER} {QUALITY}"},
        {"name": f"e35_{clip}_down", "prompt": f"{ANIM4} {FACE['down']} {frames_text(f)} The creature: {EATER} {QUALITY}"},
        {"name": f"e35_{clip}_up", "prompt": f"{ANIM4} {FACE_EATER_UP} {frames_text(f)} The creature: {EATER} {QUALITY}"},
    ]

out = os.path.join(os.path.dirname(__file__), "batch_dirs35.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(batch, ensure_ascii=False, indent=2) + "\n")
print(len(batch), "items ->", out)
