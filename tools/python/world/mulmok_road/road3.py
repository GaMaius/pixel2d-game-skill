"""물목 나루 길 3구간 "물목 둑길"(docs/story/M3-mulmok-road.md 2·3절).

넓은 강이 동쪽을 따라 흐르고, 아래로 갈수록 넓어져 나루가 된다. 바람이 세고 마른 풀이 많다. 길은 강가의 둑을 오르내린다.
갈림길에서 물가로 내려가면 강에 잠긴 등탑(큰 것, 1구간의 어깨에서 먼저 보였다)이 건너다보인다. 끝은 물목 나루의 문.
걷기 약 2분 20초(713칸).
"""
import math

from worldkit.dsl import clock_tints, enemy, exit_, talk, thing, tint
from worldkit.roads import RoadSegment, dist_field
from worldkit.tilemap import put, scatter, spaced, tile_area

LEG = {",": "grass", "=": "dirt", "~": "water", ".": "drygrass", "f": "flagstone"}
W, H = 250, 280
# 길은 강둑을 따라 두 번 내려가고(강에서 6~14칸), 그 사이에 들로 크게 돈다.
ROAD = [(120, 0), (120, 12), (150, 24), (176, 42), (178, 78), (140, 94), (60, 98), (24, 120), (36, 150), (116, 158),
        (170, 152), (174, 180), (146, 198), (76, 206), (40, 228), (76, 252), (128, 262), (140, 279)]
TOWER = (194, 172)                                    # 강에 잠긴 등탑(작은 섬)


def river_x(r):
    """강의 서쪽 기슭(칸). 아래로 갈수록 넓어진다(나루)."""
    return 184 - max(0, r - 120) * 0.12 + 2.0 * math.sin(r / 9.0)


SPUR = [(170, 154), (173, 159), (round(river_x(164)) - 2, 164)]     # 갈림길: 둑 아래 물가로 내려가는 샛길(물가 두 칸 앞에서 끝난다)


def ground(g):
    for r in range(H):
        bank = int(round(river_x(r)))
        g.rect("~", bank, r, W - 1, r)
        g.rect(".", bank - 5, r, bank - 1, r)                            # 둑: 물가 다섯 칸은 바람에 마른 풀
    g.blob("f", TOWER[0], TOWER[1], 3.2, 2.4, seed=300)                 # 등탑의 섬(돌 바닥)
    for i, (cc, cr, rc, rr) in enumerate([(110, 60, 30, 10), (110, 222, 24, 8), (60, 130, 12, 18)]):
        g.blob(".", cc, cr, rc, rr, seed=310 + i, only=",")


seg = RoadSegment("mulmok_road_3", W, H, ROAD, LEG, base=",")
seg.paint(ground).lay_road()
# 샛길은 길 끝까지 물을 건너지 않는다(등탑은 건너다보기만 한다)
spur = dist_field(W, H, SPUR)
for c, r in [(c, r) for r in range(H) for c in range(W)]:
    if spur[r, c] <= 1.2 and seg.grid.g[r][c] != "~":
        seg.grid.g[r][c] = "="
seg.rows = seg.grid.rows()
ROWS, F, at = seg.rows, seg.frame, seg.at

T_END = seg.walk_seconds
SPOTS = {
    "coach": (30, 3.2),          # 역마차 정류장 말뚝(솔재를 넘는 것들의 전조가 쓰는 자리)
    "fisher": (60, -3.0),        # 둑 아래 통발과 망태
    "fight": (112, 4.0),         # 둑 위의 등까치 무리
    "gate": (T_END - 6, 3.0),    # 물목 나루의 문
}
P = {k: seg.cell_at(t, s) for k, (t, s) in SPOTS.items()}
P["tower_view"] = SPUR[-1]


def near(key, dc=0.0, dr=0.0):
    return F.at(P[key][0] + dc, P[key][1] + dr)


objs = [put("signpost", *near("coach")), put("fence_post", *near("coach", 1.2, 0.2)),
        put("barrel", *near("fisher")), put("sacks", *near("fisher", 1.0, 0.3)),
        put("pillar", *F.at(TOWER[0] - 1.2, TOWER[1])), put("pillar", *F.at(TOWER[0] + 1.2, TOWER[1] - 0.2)),
        put("stone_wall", *F.at(TOWER[0], TOWER[1] + 0.6)),
        put("rock_flat", *near("tower_view", -1.2, 0.5)),
        put("lamp_lit", *near("gate")), put("lamp_lit", *near("gate", -5.0, 0.0)), put("signpost", *near("gate", -2.4, 0.6))]
trees = spaced(seg.verge_trees(40, seed=31, min_dist=4.0, max_dist=24), gap=6.0)
objs += trees
clear = lambda o: all(math.hypot(o["x"] - t["x"], o["y"] - t["y"]) > 2.2 * 64 for t in trees)
river = lambda c, r: river_x(r) - c                                      # 강까지 몇 칸
objs += [o for o in spaced(scatter(F, ROWS, LEG, "drygrass", "dry_tuft", 160, seed=32, keep=lambda c, r: 0 < river(c, r) < 5.0 and seg.near_road(c, r) > 1.6), gap=1.0) if clear(o)]
objs += seg.sprinkle("drygrass", "dry_tuft", 120, seed=33, min_dist=1.6)
objs += seg.sprinkle("grass", "grass_tuft", 120, seed=34, min_dist=1.6)
objs += [o for o in seg.sprinkle("drygrass", "bush_dry", 26, seed=35, min_dist=3.0, max_dist=16) if clear(o)]
objs += [o for o in seg.sprinkle("grass", "boulder", 8, seed=36, min_dist=4.0, max_dist=18) if clear(o)]

actors = [
    thing("r3_coach", "역마차 정류장", *near("coach"), [
        talk(["(역마차 정류장 말뚝. 날짜 판에 분필로: \"솔재행 — 짝수 날 아침\", \"바람결행 — 홀수 날 낮\".)",
              "(누가 \"바람결행\"에 줄을 긋고 \"등 꺼짐, 쉼\"이라고 고쳐 놓았다.)"], set_="saw_coach_board=1")], radius=16),
    thing("r3_fisher", "통발과 망태", *near("fisher"), [
        talk(["(물가에 통발 둘과 망태 하나. 주인은 보이지 않는다.)",
              "(망태에 매단 나무패: \"등탑 근처엔 고기가 안 든다. 저 탑은 밤에 운다.\")"], set_="heard_tower_cry=1")], radius=26),
    thing("r3_tower", "잠긴 등탑", *near("tower_view"), [
        talk(["(물가 끝. 강 한가운데 돌탑이 허리까지 잠겨 있다. 수여 시대에 강을 밝히던 등탑이다.)",
              "(문은 물 아래에 있다. 지금은 건너갈 길이 없다.)"], if_="period<=2", set_="saw_tower_near=1"),
        talk(["(물가 끝. 어둠 속 탑에서 바람이 우는 소리가 난다. 빈 등 받침 사이로 바람이 지나간다.)",
              "(문은 물 아래에 있다. 지금은 건너갈 길이 없다.)"], set_="saw_tower_near=1"),
    ], radius=30),
]

enemies = [enemy("magpie", *at(SPOTS["fight"][0] + dt, SPOTS["fight"][1] + ds)) for dt, ds in [(0, 0), (0.5, 1.6), (-0.4, 2.2)]]
enemies.append(enemy("rat", *at(45, -3.6), if_="period==3"))           # 밤의 길은 하나 더

road3 = {
    "id": "mulmok_road_3", "name": "물목 나루 길", "background": "", "scale": 1.0, "ambient": "wind",
    "tints": clock_tints() + [tint("", [1.0, 1.0, 1.0], "낮")],
    "spawns": [dict(name=n, x=at(t, s)[0], y=at(t, s)[1]) for n, (t, s) in {
        "from_road2": (1.2, 0.0), "start": (1.2, 0.0), "cp_r3": (6, 0.0), "cp_r3_gate": (T_END - 10, 0.0),
        "from_mulmok": (T_END - 2.4, 0.0),
    }.items()],
    "exits": [exit_(F.rect(118, 0, 122, 0), "mulmok_road_2", "from_road3"),
              exit_(F.rect(int(ROAD[-1][0]) - 2, H - 1, int(ROAD[-1][0]) + 2, H - 1), "mulmok", "from_road3")],
    "actors": actors, "enemies": enemies, "rules": [],
    "zones": [
        F.zone(110, 0, 130, 12, label="물목 나루 길 — 물목 둑길", checkpoint="cp_r3"),
        F.zone(int(SPUR[-1][0]) - 6, int(SPUR[-1][1]) - 6, W - 1, int(SPUR[-1][1]) + 6, label="물목 둑길 — 잠긴 등탑"),
        F.zone(int(P["gate"][0]) - 8, int(P["gate"][1]) - 6, int(P["gate"][0]) + 8, int(P["gate"][1]) + 6,
               label="물목 나루 — 문 앞", checkpoint="cp_r3_gate"),
    ],
}
seg.write_route()
tile_area(road3, ROWS, LEG, objs)
