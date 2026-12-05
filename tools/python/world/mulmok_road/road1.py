"""물목 나루 길 1구간 "밭머리 내리막"(docs/story/M3-mulmok-road.md 2·3절).

바람결의 밀밭이 끝나고 보리밭과 바람막이 나무 줄 사이로 길이 크게 굽이치며 내려간다. 끝에 개울과 돌다리, 그 앞의 쉼터.
걷기 약 2분 반(760칸). 발견은 걷는 시간(초)으로 놓는다(worldkit.roads).
"""
from worldkit.dsl import clock_tints, enemy, exit_, talk, thing, tint
from worldkit.roads import RoadSegment
import math

from worldkit.tilemap import put, smooth, spaced, tile_area

LEG = {",": "grass", "=": "dirt", "w": "wheat", ".": "drygrass", "~": "water", "f": "flagstone"}
W, H = 280, 190
# 손으로 적은 꺾임점. 실제 길은 모서리를 깎은 굽이다(RoadSegment 의 rounds).
ROAD = [(140, 0), (140, 12), (112, 24), (44, 32), (20, 50), (42, 66), (130, 72), (226, 76), (258, 92), (250, 110),
        (170, 118), (74, 122), (34, 136), (46, 152), (120, 160), (140, 176), (140, 189)]
CREEK = smooth([(0, 175), (36, 181), (84, 176), (140, 180), (188, 185), (236, 178), (279, 182)], 3)   # 굽이치는 개울


def edge(c):
    """밀밭과 풀밭의 경계 줄(바람막이 나무 줄이 이것을 따른다). 자로 그은 줄이 아니게 두 물결을 겹친다."""
    return 67 + 3.0 * math.sin(c / 17.0) + 1.6 * math.sin(c / 6.3 + 1.0)


def ground(g):
    # 위쪽(바람결 쪽)은 밀밭, 물결진 경계 아래는 풀밭. 풀밭 군데군데 보리밭 뙈기와 마른 풀.
    for c in range(W):
        g.rect(",", c, int(round(edge(c))) + 2, c, H - 1)
    for i, (cc, cr, rc, rr) in enumerate([(94, 94, 26, 11), (186, 139, 34, 11), (30, 106, 20, 10), (220, 168, 30, 8), (150, 98, 14, 6)]):
        g.blob("w", cc, cr, rc, rr, seed=100 + i)
    g.blob(".", 236, 140, 16, 9, seed=7, only=",")
    g.blob(".", 22, 166, 14, 7, seed=8, only=",")
    g.path("~", CREEK, 2.2)                              # 개울


seg = RoadSegment("mulmok_road_1", W, H, ROAD, LEG, base="w")
seg.paint(ground).lay_road(bridge="f")                   # 길이 개울을 건너는 칸은 돌다리(판석)
ROWS, F, at = seg.rows, seg.frame, seg.at

# --- 이음목과 발견: (걸은 시간 초, 걷는 사람의 오른쪽 +칸) ---
T_END = seg.walk_seconds
SPOTS = {
    "sign": (3, 3.2),            # 바람결 남쪽 문의 이정표(구간의 들머리)
    "ruts": (26, 2.2),           # 깊게 팬 바퀴 자국과 길섶에 터진 곡식 자루
    "view": (62, -3.6),          # 내리막 어깨: 강과 잠긴 등탑이 내려다보인다(큰 것의 예고)
    "rats": (90, 5.0),           # 일반전: 보리밭의 잿쥐
    "stake": (114, 2.6),         # 측량 말뚝 "ㄹ.ㅎ."
    "rest": (T_END - 9, 3.4),    # 돌다리 앞 쉼터
}
P = {k: seg.cell_at(t, s) for k, (t, s) in SPOTS.items()}


def near(key, dc=0.0, dr=0.0):
    return F.at(P[key][0] + dc, P[key][1] + dr)


objs = [put("signpost", *near("sign")),
        put("boulder", *near("view", -0.6, 0.3)), put("rock_flat", *near("view", 0.8, 0.5)),
        put("fence_post", *near("stake")), put("sacks", *near("ruts")), put("grain_spill", *near("ruts", 0.7, 0.4)),
        put("bench", *near("rest")), put("well", *near("rest", 2.4, -0.4)), put("signpost", *near("rest", -1.8, -0.6))]

# 바람막이 나무 줄: 밀밭과 풀밭의 물결진 경계를 따라, 조금씩 어긋나고 군데군데 빈다.
line = spaced(seg.tree_line(edge, 6, W - 6, 4, seed=1), gap=3.4)
trees = line + [t for t in seg.verge_trees(46, seed=11, min_dist=4.0, max_dist=26)
                if all(math.hypot(t["x"] - o["x"], t["y"] - o["y"]) > 5 * 64 for o in line)]
objs += trees
objs += seg.sprinkle("grass", "grass_tuft", 220, seed=12, min_dist=1.6)
objs += seg.sprinkle("drygrass", "dry_tuft", 40, seed=13)
objs += seg.sprinkle("wheat", "wheat_clump", 300, seed=14, max_dist=14)
# 덤불·바위는 나무 밑동과 두 칸 넘게 떨어뜨린다(막힘끼리 파고들지 않게).
clear = lambda o: all(math.hypot(o["x"] - t["x"], o["y"] - t["y"]) > 2.2 * 64 for t in trees)
objs += [o for o in seg.sprinkle("grass", "bush", 30, seed=15, min_dist=3.0, max_dist=18) if clear(o)]
objs += [o for o in seg.sprinkle("grass", "boulder", 8, seed=16, min_dist=5.0, max_dist=20) if clear(o)]

actors = [
    thing("r1_sign", "이정표", *near("sign"), [
        talk(["(이정표. 위쪽: \"바람결\". 아래쪽: \"물목 나루 — 반나절\". 그 밑에 누가 칼끝으로 새겨 놓았다: \"장날은 닷새마다\".)"])], radius=14),
    thing("r1_ruts", "터진 곡식 자루", *near("ruts"), [
        talk(["(길섶에 곡식 자루 하나가 터져 있다. 길에는 깊게 팬 바퀴 자국 두 줄. 짐을 가득 실은 수레가 바람결 쪽에서 내려갔다.)",
              "(자루에 찍힌 낙인: 은빛 저울. 수레는 떨어진 것을 줍지 않고 갔다.)"], set_="saw_scale_cart=1")], radius=30),
    thing("r1_view", "내리막 어깨", *near("view"), [
        talk(["(길이 크게 꺾이는 어깨. 아래로 분지가 열린다.)",
              "(멀리 강이 햇빛에 번쩍인다. 강 한가운데, 물에 잠긴 돌탑 하나가 허리까지 드러나 있다. 꼭대기에 빈 등 받침.)"],
             if_="period<=1", set_="saw_tower=1"),
        talk(["(길이 크게 꺾이는 어깨. 아래로 어둑한 분지.)",
              "(강 쪽에 나루의 불빛이 몇 점. 그 앞 물 위에 시커먼 탑 그림자가 서 있다. 불은 없다.)"], set_="saw_tower=1"),
    ], radius=30),
    thing("r1_stake", "측량 말뚝", *near("stake"), [
        talk(["(길섶에 박힌 측량 말뚝. 머리에 칼로 새긴 표식: \"ㄹ.ㅎ. 7-12\".)",
              "(리오의 아버지가 측량사라고 했다. 물목 나루에 있다고.)"], if_="reason==1", set_="saw_stake=1"),
        talk(["(길섶에 박힌 측량 말뚝. 머리에 칼로 새긴 표식: \"ㄹ.ㅎ. 7-12\". 누군가 이 길을 재며 내려갔다.)"], set_="saw_stake=1"),
    ], radius=14),
    thing("r1_rest", "쉼터의 돌 의자", *near("rest"), [
        talk(["(돌다리 앞 쉼터. 의자 옆 우물의 두레박줄이 새것이다. 누가 자주 쉬어 가는 자리다. 숨을 돌렸다.)"], open_="heal")], radius=30),
]

enemies = [enemy("rat", *at(SPOTS["rats"][0] + dt, SPOTS["rats"][1] + ds)) for dt, ds in [(0, 0), (0.4, 1.6), (-0.3, 2.6)]]   # 1초 ≈ 5칸
enemies.append(enemy("rat", *at(45, -4.0), if_="period==3"))      # 밤의 길은 하나 더(02 문서 8.5)

road1 = {
    "id": "mulmok_road_1", "name": "물목 나루 길", "background": "", "scale": 1.0, "ambient": "wind",
    "tints": clock_tints() + [tint("", [1.0, 1.0, 1.0], "낮")],
    "spawns": [dict(name=n, x=at(t, s)[0], y=at(t, s)[1]) for n, (t, s) in {
        "from_basin": (1.2, 0.0), "start": (1.2, 0.0), "cp_r1": (8, 0.0), "cp_r1_rest": (T_END - 11, 0.0),
        "from_road2": (T_END - 2.4, 0.0),
    }.items()],
    "exits": [exit_(F.rect(138, 0, 142, 0), "basin", "from_mulmok"),                 # 맨 윗줄 전체(몸이 맵 끝까지 붙지 못한다)
              exit_(F.rect(138, H - 1, 142, H - 1), "mulmok_road_2", "from_road1")],
    "actors": actors, "enemies": enemies, "rules": [],
    "zones": [
        F.zone(130, 0, 150, 14, label="물목 나루 길 — 밭머리 내리막", checkpoint="cp_r1"),
        F.zone(int(P["rest"][0]) - 8, int(P["rest"][1]) - 6, int(P["rest"][0]) + 8, int(P["rest"][1]) + 4,
               label="물목 나루 길 — 돌다리 앞 쉼터", checkpoint="cp_r1_rest"),
    ],
}
seg.write_route()
tile_area(road1, ROWS, LEG, objs)
