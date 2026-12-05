"""배치물 목록: 이름 → (원본 시트, 칸 번호·"one"·"anim", 높이(점), 그 밖의 값). 새 물건은 여기에 한 줄 더한다."""
# 배치물: 이름 → (원본 시트, 칸 번호 또는 "anim", 높이(점), 그 밖의 값)
# 보는 각도: 정면에서 조금 위에서, 돌리지 않는다(docs/08-art-rules.md 3절). 비스듬히 그려져 온 열여섯 개는
# 각도를 못박아 다시 뽑은 obj_a_* 시트의 것을 쓴다(예전 시트의 것은 쓰지 않는다).
# 높이는 원본에 그려진 크기(원본 픽셀 ÷ 8)를 넘기지 않는다 — 넘기면 키우는 것이라 점이 굵어진다. 한 칸이 67×90점이라
# 그보다 커야 하는 것(문, 큰 건물)은 한 장에 둘만 담아 다시 뽑거나(make_batch_doors35.py) 타일로 조립한다.
# block 은 지나갈 수 없는 둥근 자리 [dx, dy, 반지름]…(화면 픽셀), sink 는 밑동이 땅에 묻히는 깊이(점).
# boxf = [너비 비율, 높이 비율]: 밑변 가운데에서 위로 올라가는 네모난 막힘. 그림의 아래쪽이 물건이 바닥을 차지하는 자리다.
PROP_LIST = [
    ("rock_flat", "obj_road_props", 1, 25, {"boxf": [0.8, 0.5], "sink": 2}),
    ("signpost", "obj_c_sign_pillar", 0, 75, {"block": [0, 8, 12], "sink": 2, "cells": 2}),
    ("stone_wall", "obj_road_props", 3, 24, {"boxf": [1.0, 0.5], "sink": 2}),
    ("fence_h", "obj_fence", 0, 30, {"boxf": [1.0, 0.35], "sink": 2}),
    ("fence_post", "obj_fence", 2, 28, {"block": [0, 8, 10], "sink": 2}),
    ("bush", "obj_fence", 3, 29, {"box": [0, 0, 64, 24], "sink": 2, "tone": ("grass", 0.18, 0.71, True)}),
    # 마른 풀밭의 덤불: 같은 그림을 풀빛의 어두운 쪽(0.12~0.46)만으로. 밝은 초록은 갈색 땅에서 튀었고,
    # 마른 풀빛으로 칠하니 흙더미·바위처럼 보였다(2026-11-21).
    ("bush_dry", "obj_fence", 3, 29, {"box": [0, 0, 64, 24], "sink": 2, "tone": ("grass", 0.12, 0.46, True)}),
    # 길등·나무·화덕·선반·계산대·좌판·우물·수레: 키워 쓰거나 각도가 어긋나 ChatGPT 웹으로 다시 뽑은 obj_b_* (batch_fix36).
    # 한 장으로 온 것은 움직임을 가공에서 붙인다: 켜진 등·화덕은 불꽃 색 돌리기(flicker), 나무는 수관 흔들기(sway).
    ("lamp_dark", "obj_c_lamps", 1, 135, {"block": [0, 8, 12], "sink": 2, "cells": 2}),
    ("lamp_lit", "obj_c_lamps", 0, 135, {"fps": 5, "flicker": True, "block": [0, 8, 12], "sink": 2, "glow": 420, "emissive": True, "cells": 2}),
    # 등을 떼어 낸 빈 등 받침(물목 나루 길 2구간 돌다리 끝 — 등은 개울로 떠내려갔다): 꺼진 등에서 매달린 등만 지운다.
    # 꺼진 등 그림을 쓰면 손끝의 불로 켜는 길등 여덟과 똑같이 보여 "왜 이건 안 켜지나"가 된다(2026-11-24).
    # 색 20 이면 등에 쓰던 색 몫이 기둥으로 가 이끼 같은 올리브 점이 생겼다 → 14.
    ("lamp_empty", "obj_c_lamps", 1, 135, {"erase": [[0.48, 0.185, 1.0, 0.37]], "colors": 14, "block": [0, 8, 12], "sink": 2, "cells": 2}),
    ("pinwheel", "anim_pinwheel", "anim", 42, {"fps": 10, "sink": 2}),
    # tone = (지형, 가장 어두운 밝기, 가장 밝은 밝기, 초록만): 풀밭에 서는 것은 풀밭의 색 사다리로 칠한다(3.6절).
    # 사람 키(85점)에 맞춘 크기(2026-11-19, make_batch_scale37.py): 나무 185, 문 120~125, 좌판·우물·선반·수납장 ~100.
    # 원본은 한 점이 6~7픽셀쯤이지만 8로 보고(÷8) 그 안에서 정한다 — 키우지 않는다.
    # 막힘(2026-11-23, 충돌 범위 검토): 가로로 넓고 앞뒤로 얕은 밑동(나무 뿌리·덤불·받침·건물)은 둥근 막힘이 아니라 네모 막힘으로 잰다.
    # 둥근 막힘은 주인공 반지름 30만큼 사방으로 부풀어 옆은 모자라고(줄기 속으로 들어감) 앞뒤는 남는다(빈 땅에서 막힘).
    # 네모 막힘은 발 반지름 18만큼만 부푼다. 값은 그림의 땅 닿는 부분을 재서 정했다(review/collision).
    ("tree", "obj_c_tree", "one", 185, {"fps": 2.5, "sway": True, "box": [0, 0, 150, 44], "sink": 3,
                                     "tone": ("grass", 0.16, 0.58, True)}),
    ("grass_tuft", "anim_grass_tuft", "anim", 20, {"fps": 4, "sink": 2, "tone": ("grass", 0.40, 0.80, False)}),
    # 마른 풀밭의 풀포기: 같은 그림을 마른 풀빛 사다리로(초록 풀포기가 갈색 땅에서 형광처럼 떴다, 2026-11-21).
    ("dry_tuft", "anim_grass_tuft", "anim", 20, {"fps": 4, "sink": 2, "tone": ("drygrass", 0.30, 0.72, False)}),
    ("wheat_clump", "anim_wheat_clump", "anim", 36, {"fps": 4, "sink": 2}),
    # 강둑 지름길의 갈대(2026-11-23, make_batch_bank46.py): 사람 허리보다 조금 높게. 지나갈 수 있다(막힘 없음).
    ("reeds", "anim_reeds", "anim", 48, {"fps": 4, "sink": 2}),
    # 물가의 물건(make_batch_bank46.py): 거룻배는 사람 둘 길이, 나무 더미·통발·말뚝은 무릎~허리 높이.
    ("rowboat", "obj_bank46", 0, 80, {"boxf": [0.85, 0.45], "sink": 2}),
    ("driftwood", "obj_bank46", 1, 48, {"boxf": [0.90, 0.40], "sink": 2}),
    ("fish_trap", "obj_bank46", 2, 46, {"boxf": [0.80, 0.40], "sink": 2}),
    ("mooring_post", "obj_bank46", 3, 52, {"boxf": [0.50, 0.30], "sink": 2}),
    # 건물은 조립한다: 벽과 지붕은 타일(wall_*, roof_*), 문·창·굴뚝은 아래의 부품.
    # (한 장으로 뽑은 bld_inn·bld_house·bld_mill·bld_hut 은 키우면 도트가 굵어져 쓰지 않는다.)
    ("inn", "bld_inn", "one", 300, {"boxf": [0.90, 0.40], "sink": 2}),          # 타일이 없을 때의 대신
    ("house", "bld_house", "one", 168, {"boxf": [0.86, 0.42], "sink": 2}),      # 타일이 없을 때의 대신
    ("door_house", "obj_c_doors", 0, 120, {"sink": 2, "cells": 2}),
    ("window_lit", "obj_build", 1, 44, {"sink": 0}),
    ("window_dark", "obj_build", 2, 44, {"sink": 0}),
    ("chimney", "obj_build", 3, 56, {"sink": 0}),
    ("hall_door", "obj_c_doors", 1, 125, {"sink": 2, "cells": 2}),
    ("hall_window", "obj_hall", 1, 80, {"sink": 0}),
    ("pillar", "obj_c_sign_pillar", 1, 123, {"boxf": [0.70, 0.20], "sink": 2, "cells": 2}),
    ("banner", "obj_hall", 3, 72, {"sink": 0}),
    # 쉼터·좌판·우물: 지붕 윗면이 보이게 가파르게 내려다본 그림(2026-11-22, make_batch_roofs40.py). 옛 것은 입면도처럼 보였다.
    ("shelter", "obj_d_shelter", "one", 125, {"boxf": [0.90, 0.25], "sink": 2}),
    ("ruin_gate", "obj_c_ruin_gate", "one", 123, {"sink": 2, "box": [-130, 0, 110, 36, 124, 0, 116, 36]}),
    ("campfire", "anim_campfire", "anim", 44, {"fps": 7, "sink": 2, "glow": 460, "emissive": True}),
    # 마을·길·밭의 물건
    ("well", "obj_d_stall_well", 1, 100, {"boxf": [0.80, 0.40], "sink": 2, "cells": 2}),
    ("shrine", "obj_a_village", 2, 78, {"boxf": [0.80, 0.40], "sink": 2}),
    ("stall", "obj_d_stall_well", 0, 104, {"boxf": [0.90, 0.35], "sink": 2, "cells": 2}),
    ("bench", "obj_a_village", 1, 32, {"boxf": [0.94, 0.55], "sink": 2}),
    ("camp_ring", "obj_road2", 0, 30, {"box": [7, 0, 80, 34], "sink": 2}),
    ("barricade", "obj_a_cart_barricade", 1, 60, {"boxf": [1.00, 0.40], "sink": 2, "cells": 2}),
    ("cart", "obj_b_cart_well", 0, 64, {"box": [-22, 0, 188, 52], "sink": 2, "cells": 2}),
    ("boulder", "obj_road2", 3, 34, {"boxf": [0.80, 0.50], "sink": 2}),
    ("sacks", "obj_farm", 0, 40, {"boxf": [0.85, 0.50], "sink": 2}),
    ("barrel", "obj_farm", 1, 38, {"boxf": [0.80, 0.45], "sink": 2}),
    ("sheaf", "obj_farm", 2, 40, {"block": [0, 10, 14], "sink": 2}),
    ("ladder", "obj_c_door_ladder", 1, 115, {"sink": 2, "cells": 2, "box": [0, 0, 80, 40]}),
    # 여관
    ("table", "obj_inn1", 0, 46, {"boxf": [0.94, 0.48], "sink": 2}),
    ("bench_in", "obj_inn1", 1, 30, {"boxf": [0.94, 0.50], "sink": 2}),
    ("counter", "obj_b_stall_counter", 1, 53, {"boxf": [0.94, 0.50], "sink": 2, "cells": 2}),
    # 계단(2026-11-23, 사용자 지적: "계단이 위로 올라가는 게 아니라 아래로 내려가는 것처럼 보인다"): 앞에서 본 좁아지는 계단 끝이
    # 어두워 바닥에 뚫린 지하 계단으로 읽혔다(요청문에 "the top of the stairs ends in darkness" 가 있었다). 뒷벽을 따라 왼쪽 아래에서
    # 오른쪽 위로 오르고 꼭대기의 층계참에 위층의 불 켜진 문틀이 있는 계단으로 다시 뽑았다(Claude in Chrome → ChatGPT).
    ("stairs", "obj_stairs_up", "one", 132, {"boxf": [0.92, 0.34], "sink": 2, "colors": 40}),
    ("round_table", "obj_inn2", 0, 56, {"boxf": [0.90, 0.50], "sink": 2}),
    ("fern", "obj_inn2", 1, 52, {"boxf": [0.42, 0.25], "sink": 2}),
    ("door_wood", "obj_c_door_ladder", 0, 110, {"sink": 2, "cells": 2}),
    ("firewood", "obj_a_hut", 2, 44, {"boxf": [0.90, 0.50], "sink": 2}),
    ("hearth", "obj_b_hearth_shelf_alt", 0, 112, {"fps": 6, "flicker": True, "boxf": [0.92, 0.30], "sink": 2, "glow": 520, "emissive": True, "cells": 2}),
    # 양치기 오두막
    ("hearth_cold", "obj_a_hut", 0, 56, {"boxf": [0.92, 0.40], "sink": 2}),
    ("bed", "obj_a_bed_stairs", 0, 62, {"boxf": [0.96, 0.62], "sink": 2, "cells": 2}),
    ("shelf", "obj_c_shelf_cabinet", 0, 100, {"boxf": [0.90, 0.20], "sink": 2, "cells": 2}),
    # 책 빠진 책장(분교 본관 서고의 빈 칸, 2026-11-24): 셋째 칸의 책 자리를 뒤판 그늘로 덮는다. 다른 책장과 똑같으면 '빈 칸'이 안 읽혔다.
    ("shelf_gap", "obj_c_shelf_cabinet", 0, 100, {"fill": [[0.11, 0.485, 0.58, 0.625]], "boxf": [0.90, 0.20], "sink": 2, "cells": 2}),
    ("chest", "obj_a_hut", 1, 38, {"boxf": [0.90, 0.50], "sink": 2}),
    # 실습실
    ("desk_book", "obj_a_lab", 0, 58, {"boxf": [0.92, 0.48], "sink": 2}),
    ("workbench", "obj_a_lab", 1, 58, {"boxf": [0.92, 0.55], "sink": 2}),
    ("cabinet", "obj_c_shelf_cabinet", 1, 98, {"boxf": [0.80, 0.22], "sink": 2, "cells": 2}),
    ("chart", "obj_lab1", 3, 78, {"boxf": [0.80, 0.18], "sink": 2}),
    # 건물 한 채씩(2026-11-23, make_batch_buildings42.py): 앞을 보고 45도쯤 위에서 본 박공지붕 집 한 장. 원본은 한 점 약 3.4~3.9픽셀.
    # 높이(점)는 원본 격자를 넘지 않게(키우지 않게) 정했다. 문이 약 100~120점(사람 85점의 1.2~1.4배)이 되게.
    ("bld_house_clay", "bld_house_clay", "one", 360, {"sink": 2, "colors": 40, "box": [0, 0, 456, 256]}),     # 396 → 360(2026-11-23): 두 층 여관(400)보다 작아 보이게. 문은 약 91점
    ("bld_inn", "bld_inn", "one", 400, {"sink": 2, "colors": 40, "box": [0, 0, 484, 256]}),
    ("bld_hut", "bld_hut", "one", 340, {"sink": 2, "colors": 40, "box": [0, 0, 424, 256]}),
    ("bld_mill", "bld_mill", "one", 420, {"sink": 2, "colors": 40, "box": [0, 0, 536, 256]}),
    ("bld_hall", "bld_hall", "one", 282, {"sink": 2, "colors": 40}),
    # 초가 두 채(2026-11-23, make_batch_buildings42 로 촘촘하게 다시 뽑음, 한 점 3.2픽셀 · 원본 약 470점 → 줄여 쓴다)
    # 370점: 문이 약 92점(사람 85점). 350점이면 문이 사람 키와 같았다.
    ("bld_cottage_a", "bld_cottage_a", "one", 370, {"sink": 2, "colors": 40, "box": [0, 0, 448, 256]}),
    ("bld_cottage_b", "bld_cottage_b", "one", 370, {"sink": 2, "colors": 40, "box": [0, 0, 446, 256]}),
    # 물목 나루(강가 장터: 돌·슬레이트)와 솔재(고갯마을: 돌 밑동·널지붕에 돌)의 제 건물(2026-11-23, make_batch_buildings46.py).
    # 원본 한 점 약 3픽셀(세로 약 500점) — 높이는 그보다 작게 정해 키우지 않는다. 문이 사람(85점)보다 조금 크게:
    # 주막은 두 짝 문이 낮게 그려져 440(문 약 84점). 그림이 가져온 반투명 구멍은 fill_holes.py 로 메웠다.
    ("bld_office", "bld_office", "one", 400, {"sink": 2, "colors": 40, "box": [0, 0, 490, 256]}),
    ("bld_post", "bld_post", "one", 390, {"sink": 2, "colors": 40, "box": [0, 0, 478, 256]}),
    ("bld_tavern", "bld_tavern", "one", 440, {"sink": 2, "colors": 40, "box": [0, 0, 540, 256]}),
    ("bld_river_house", "bld_river_house", "one", 370, {"sink": 2, "colors": 40, "box": [0, 0, 424, 256]}),
    ("bld_pass_house", "bld_pass_house", "one", 420, {"sink": 2, "colors": 40, "box": [0, 0, 516, 256]}),
    ("bld_cheese_house", "bld_cheese_house", "one", 400, {"sink": 2, "colors": 40, "box": [0, 0, 490, 256]}),
    # 앞마당의 부러진 바람개비 탑(make_batch_tower43.py). 그림이 오기 전에는 건너뛴다.
    ("tower_yard", "obj_e_tower", "one", 220, {"box": [0, 0, 164, 56], "sink": 3, "colors": 40}),
    # 돌문은 한 장에 둘만 담아 다시 뽑은 것을 쓴다(넷씩 담은 obj_lab2 의 문은 64점이라 주인공보다 작다).
    # 2026-11-22: 88점은 사람 키(85점)와 같아 크기 표의 문(120~125)에 맞춰 크게 다시 뽑았다(make_batch_fix38.py, 원본 약 121점).
    ("stone_door", "obj_lab_doors", 0, 120, {"sink": 2, "cells": 2, "colors": 32}),   # 문짝의 불꽃 무늬·이끼의 초록이 20색에서 묻혔다
    ("stone_door_open", "obj_lab_doors", 1, 120, {"sink": 2, "cells": 2, "colors": 32, "despeckle": True}),
    ("blackboard", "obj_a_lab", 3, 68, {"boxf": [0.85, 0.20], "sink": 2}),
    ("herb_rack", "obj_lab2", 3, 62, {"boxf": [0.85, 0.20], "sink": 2}),
    # 온실
    ("burrow", "obj_greenhouse", 0, 58, {"boxf": [0.90, 0.45], "sink": 2}),
    ("planter", "obj_a_hut", 3, 38, {"boxf": [0.94, 0.50], "sink": 2}),
    ("glass_pile", "obj_greenhouse", 2, 22, {"sink": 2}),
    ("frame", "obj_a_village", 3, 84, {"boxf": [0.90, 0.16], "sink": 2}),
    # 화로와 문등(예전에 뽑은 것): 꺼짐·작은 불·큰 불, 등
    ("brazier_cold", "props_fire", 0, 44, {"boxf": [0.80, 0.40], "sink": 2}),
    ("brazier_small", "props_fire", 1, 60, {"sink": 2, "glow": 480, "emissive": True}),
    ("brazier_big", "props_fire", 2, 80, {"sink": 2, "glow": 760, "emissive": True}),
    ("door_lantern", "props_fire", 3, 40, {"sink": 0, "fps": 5, "flicker": True, "glow": 260, "emissive": True}),   # 여관 벽등(2026-11-23)
]
