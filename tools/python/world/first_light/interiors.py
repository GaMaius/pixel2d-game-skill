"""첫 등불: 실내 네 곳(여관, 양치기 오두막, 실습실, 온실). 방 짓기는 worldkit.rooms 를 쓴다."""
from worldkit.rooms import FIRE, furnish, room
from worldkit.tilemap import put

from .basin import CAT
from .scenes import hut, inn, ruin_greenhouse, ruin_lab

terr = CAT.terr

# --- 바람결 여관: 가운데 긴 식탁, 위쪽 벽의 아궁이, 왼쪽의 술통 선반, 오른쪽 위의 계단, 오른쪽 아래의 구석 자리
F_INN = room(inn, CAT, (30, 17), (3, 26, 4, 14), (14, 15), terr("woodfloor", "cobble"), terr("wall_timber", "cliff"))
furnish(inn, F_INN, {
    "hearth": (15, 3.5, {"prop": "hearth"}),
    "table": (15, 9.4, {"prop": "table", "flip": True}),
    "stairs": (23.7, 4.9, {"prop": "stairs"}),      # 뒷벽을 따라 오르는 계단(오른쪽 위 층계참에 위층 문). 벽선 바로 밑에 붙인다(6.0 은 벽에서 떨어져 보였다)
    "mare_inn": (6.3, 7.3), "mare_inn2": (18.9, 9.5),
    "rio_inn": (14.2, 8.5), "danu_inn": (22.5, 11.9), "danu_inn2": (22.5, 11.9),
    "wanderer_inn": (8.6, 11.9),      # 왼쪽 아래 구석 자리 곁(서막의 나그네, 저녁을 먹기 전까지만)
}, [
    ("table", 13.1, 9.4, False), ("table", 16.9, 9.4, False),
    ("bench_in", 13.1, 8.62, False), ("bench_in", 15, 8.62, False), ("bench_in", 16.9, 8.62, False),
    ("bench_in", 13.1, 9.98, False), ("bench_in", 15, 9.98, False), ("bench_in", 16.9, 9.98, False),
    # 계산대는 하나(새 그림은 등과 천이 가운데 있어 둘을 잇대면 같은 것이 되풀이되어 보인다)
    ("counter", 6.3, 8.0, False),
    ("firewood", 12.4, 3.9, False), ("firewood", 17.7, 3.9, True),
    ("round_table", 22.4, 12.6, False),
    ("fern", 3.8, 13.9, False), ("fern", 3.8, 4.6, False),    # 네 모서리의 화분이 기계적인 대칭이라 하나 뺐고, 오른쪽 위는 새 계단 자리다
    # 2026-11-23: 넓은 마루가 비어 보였다(방 둘레의 벽과 함께 채움). 아궁이 양옆의 벽등, 계산대 뒤 선반과 술통,
    # 장작 곁의 자루, 왼쪽 아래 구석 자리, 계단 밑의 상자. 가운데 긴 식탁 둘레와 문에서 계산대로 가는 길은 비워 둔다.
    ("door_lantern", 10.6, 1.9, False), ("door_lantern", 19.4, 1.9, True),
    ("shelf", 5.7, 4.2, False), ("barrel", 8.3, 4.7, False), ("barrel", 9.2, 4.9, False), ("sacks", 10.9, 4.7, False),
    ("round_table", 7.0, 11.4, False), ("barrel", 8.1, 7.3, False), ("chest", 25.7, 8.4, True),
], {"from_door": (15, 13.9), "morning": (21.8, 5.8), "start": (15, 13.9)})
inn["exits"][0]["rect"] = F_INN.row_rect(14, 15, 15)

# --- 양치기 오두막: 식은 화덕, 말린 약초, 기름병이 놓인 선반, 짚 침대
F_HUT = room(hut, CAT, (30, 17), (10, 19, 6, 11), (14, 15), terr("woodfloor", "cobble"), terr("wall_timber", "cliff"))
furnish(hut, F_HUT, {
    "hut_hearth": (15.0, 5.5, {"prop": "hearth_cold"}),
    "hut_herbs": (11.2, 5.9, {"prop": "herb_rack"}),
    "hut_oil": (17.9, 5.7, {"prop": "shelf"}),
    "hut_bed": (17.8, 9.4, {"prop": "bed", "flip": True}),
}, [
    ("chest", 10.55, 10.6, False), ("firewood", 13.1, 5.8, False), ("barrel", 18.9, 11.0, False),
    ("sacks", 10.3, 8.3, False),
    # 문에서 화덕까지 곧장 난 재 묻은 발자국(살피기 글, 2026-11-23)
    ("ash_prints_v", 15.0, 11.3, False), ("ash_prints_v", 15.0, 9.3, False), ("ash_prints_v", 15.0, 7.3, False),
], {"from_door": (15, 10.9), "start": (15, 10.9)})
hut["exits"][0]["rect"] = F_HUT.row_rect(14, 15, 12)

# --- 실습실: 교본이 놓인 책상, 가운데 실습대, 벽의 도해, 수납장, 연습 화로 셋, 안쪽 문과 그 양옆의 화로
F_LAB = room(ruin_lab, CAT, (30, 17), (3, 26, 4, 14), (14, 15), terr("flagstone", "cobble"), terr("wall_stone", "cliff"))
furnish(ruin_lab, F_LAB, {
    "primer": (6.2, 8.4, {"prop": "desk_book"}),
    "workbench": (15, 9.6, {"prop": "workbench"}),
    "wall_chart": (9.4, 4.1, {"prop": "chart"}),
    "cabinet": (22.6, 4.3, {"prop": "cabinet"}),
    # 화로 줄 13.3 → 11.6(2026-11-23): 들머리 바로 앞이라 들어서자마자 주인공이 2번 화로를 가렸다.
    "brazier1": (8, 11.6, {"prop": "brazier_cold"}),
    "brazier2": (15, 11.6, {"prop": "brazier_cold"}),
    "brazier3": (22, 11.6, {"prop": "brazier_cold"}),
    "lab_door1": (12.3, 4.7, dict(FIRE)),
    "lab_door2": (17.7, 4.7, dict(FIRE)),
}, [
    ("blackboard", 25, 7.0, False), ("herb_rack", 4.6, 4.3, False),
    # 2026-11-23: 돌벽이 민짜라 넓은 방이 비어 보였다. 깨진 아치 창(본채 그림의 창과 같은 것), 책장, 구석의 상자·자루
    ("hall_window", 7.0, 2.8, False), ("hall_window", 20.0, 2.8, True), ("shelf", 25.0, 4.3, False),
    ("chest", 25.3, 12.8, False), ("sacks", 4.0, 11.6, False),
    # 판석의 금(2026-11-23): 무늬 한 장의 되풀이를 끊는다. 가구·화로·사람이 서는 자리는 비운다.
    ("floor_crack_0", 4.8, 6.6, False), ("floor_crack_1", 10.8, 11.6, True), ("floor_crack_2", 19.6, 10.6, False),
    ("floor_crack_0", 25.6, 10.0, True), ("floor_crack_1", 9.6, 7.4, False), ("floor_crack_2", 18.2, 6.4, True),
], {"from_yard": (15, 13.9), "from_greenhouse": (15, 5.6), "start": (15, 13.9)})
ruin_lab["objects"] += [put("stone_door", *F_LAB.at(15, 3.5), if_="!door_open"), put("stone_door_open", *F_LAB.at(15, 3.5), if_="door_open")]
ruin_lab["exits"][0]["rect"] = F_LAB.row_rect(14, 15, 15)
ruin_lab["exits"][1]["rect"] = F_LAB.row_rect(14, 15, 4, top=True)

# --- 온실: 넓은 싸움터. 화로 넷(북쪽이 가장 크다)과 무너진 벽의 굴
F_GH = room(ruin_greenhouse, CAT, (34, 21), (3, 30, 4, 17), (16, 17), terr("darkfloor", "cobble"), terr("wall_stone", "cliff"))
furnish(ruin_greenhouse, F_GH, {
    "gh_w": (5.5, 11, dict(FIRE)), "gh_e": (28.5, 11, dict(FIRE)), "gh_s": (22, 16.2, dict(FIRE)), "gh_n": (16.5, 5.4, dict(FIRE)),
    "den": (24.5, 3.7, {"prop": "burrow"}),
}, [
    ("planter", 7, 4.3, False), ("planter", 10.4, 4.3, False), ("planter", 27.5, 16.6, False), ("planter", 6, 16.6, True),
    ("frame", 12.6, 4.2, False), ("frame", 28.4, 4.2, True), ("frame", 20.6, 4.2, False), ("frame", 4.6, 4.2, True),
    ("planter", 4.6, 7.4, False), ("planter", 29.4, 7.4, True), ("planter", 4.6, 14.4, True), ("planter", 29.4, 14.4, False),
    ("glass_pile", 9, 8, False), ("glass_pile", 20, 12.5, True), ("glass_pile", 26, 7, False), ("glass_pile", 12, 15, False),
    ("floor_crack_1", 8.2, 12.6, False), ("floor_crack_0", 13.4, 7.2, True), ("floor_crack_2", 23.2, 14.2, False),
    ("floor_crack_1", 27.0, 10.2, True), ("floor_crack_0", 17.8, 15.4, False),
], {"from_lab": (16.5, 16.9), "start": (16.5, 16.9)})
ruin_greenhouse["exits"][0]["rect"] = F_GH.row_rect(16, 17, 18)
_e = ruin_greenhouse["enemies"][0]
_e["x"], _e["y"] = F_GH.at(16.5, 9.5)
_e["dx"], _e["dy"] = F_GH.at(24.5, 4.8)
