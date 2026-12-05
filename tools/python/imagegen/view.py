"""물건을 뽑는 요청문에 넣는 "보는 각도" 문장. 규칙: docs/08-art-rules.md 3절.

물건(배치물)은 모두 같은 각도로 그린다: 정면에서, 조금 위에서. 앞면과 윗면만 보이고, 돌려 그리지 않는다.
벽·문·창·사람이 정면을 보는데 물건만 비스듬히 돌아가 있으면 한 화면에서 어긋나 보인다.
"three-quarter view" 라는 말은 쓰지 않는다 — 그림 생성기가 "비스듬히 돌려 옆면까지"로 읽는다.

새 요청문은 이 문장을 쓴다. 예전 묶음(make_batch_interiors35.py, _world35.py, _parts35.py)의 물건을 다시 뽑을 때도
그 묶음의 "Slightly elevated three-quarter top-down view." 를 이 문장으로 바꿔서 뽑는다.
(그 스크립트들은 이미 뽑은 그림의 요청문 기록이라 고치지 않고 둔다.)
"""
# 빛과 색: 한 화면의 모든 것이 같은 빛 아래 있어야 녹아든다(docs/08-art-rules.md 3.6절). 그림자는 게임이 그린다.
SCENE_LIGHT = ("LIGHT AND COLOR (same for every object): warm daylight from the upper left, earthy natural colors (warm "
               "browns, yellow-green grass, warm grey stone), NOT neon and NOT cold blue-grey. No pure black: dark parts "
               "are dark shades of their own color. NO shadow on the ground under the object (the game adds it). ")

# 보는 각도: 고전 탑다운 RPG 의 물건. 정면에서, 조금 위에서. 앞면과 윗면만 보인다. 돌리지 않는다.
OBJECT_VIEW = ("VIEW ANGLE (very important, same for every object): classic top-down 16-bit JRPG object view. The camera faces "
        "the FRONT of the object head-on and looks slightly down from above (about 35 degrees). Only the FRONT face and "
        "the TOP face are visible. The object is NOT rotated or turned: its left and right SIDE faces are NOT visible, "
        "its width runs perfectly horizontal across the image, vertical edges are perfectly vertical, horizontal edges are "
        "perfectly horizontal. Orthographic projection: NO perspective, NO isometric angle, NO diagonal placement, NO "
        "three-quarter turn. A symmetric object looks left-right symmetric. ")

# 지붕 있는 것(쉼터, 좌판의 차양, 우물의 지붕, 집의 지붕): 가파르게 내려다본다. 35도로 뽑으니 지붕의 윗면이 거의 안 보여
# 앞에서 본 입면도처럼 왔다(쉼터, 2026-11-22 사용자 지적). 돌리지 않는 것은 OBJECT_VIEW 와 같다.
ROOF_VIEW = ("VIEW ANGLE for a ROOFED structure (very important): classic top-down 16-bit JRPG town map. The camera faces "
             "the front head-on and looks STEEPLY DOWN from above (about 55 degrees), so the TOP SURFACE of the roof is "
             "clearly visible as a LARGE sloped area that takes up the upper half or more of the object, with the ridge near "
             "the top; the posts or walls under the eave look short. It is NOT a front elevation and NOT a side view. The "
             "object is NOT rotated: NO side faces, NO isometric angle, horizontal edges are perfectly horizontal, vertical "
             "edges perfectly vertical, left-right symmetric. Orthographic projection, NO perspective. ")
