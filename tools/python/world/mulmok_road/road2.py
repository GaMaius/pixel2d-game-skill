"""물목 나루 길 2구간 "버들 개울"(docs/story/M3-mulmok-road.md 2·3절).

물기. 개울이 길을 따라 굽이치고 두 번 길을 건넌다(여울). 버드나무와 갈대, 물웅덩이. 바람 대신 물소리.
들머리는 1구간 끝의 돌다리, 끝은 버드나무 야영지. 걷기 약 2분 반(743칸).
"""
import math

from worldkit.dsl import actor, choice, clock_tints, enemy, exit_, talk, thing, tint
from worldkit.roads import RoadSegment, dist_field
from worldkit.tilemap import put, scatter, smooth, spaced, tile_area

LEG = {",": "grass", "=": "dirt", "~": "water", ".": "drygrass"}
W, H = 250, 210
ROAD = [(120, 0), (120, 10), (150, 22), (220, 28), (238, 48), (196, 66), (100, 68), (30, 78), (14, 102), (64, 118),
        (176, 118), (226, 134), (214, 158), (130, 164), (92, 180), (110, 198), (120, 209)]
CREEK = smooth([(249, 6), (204, 40), (150, 54), (112, 90), (132, 130), (90, 152), (40, 172), (0, 188)], 3)
PONDS = [(60, 40, 12, 6), (190, 92, 14, 7), (30, 136, 9, 5), (170, 186, 16, 6)]


def ground(g):
    g.path("~", CREEK, 2.4)
    for i, (cc, cr, rc, rr) in enumerate(PONDS):
        g.blob("~", cc, cr, rc, rr, seed=200 + i)
    g.blob(".", 214, 196, 20, 8, seed=210, only=",")


seg = RoadSegment("mulmok_road_2", W, H, ROAD, LEG, base=",")
seg.paint(ground).lay_road()                 # 길이 개울을 건너는 데는 여울(흙)
ROWS, F, at = seg.rows, seg.frame, seg.at


CREEK_DIST = dist_field(W, H, CREEK)


def wet(c, r):
    """물(개울·웅덩이)에서 몇 칸인가."""
    best = float(CREEK_DIST[r, c]) - 2.4
    for cc, cr, rc, rr in PONDS:
        best = min(best, (math.hypot((c - cc) / rc, (r - cr) / rr) - 1.0) * min(rc, rr))
    return best


T_END = seg.walk_seconds
SPOTS = {
    "bridge": (2, 3.0),          # 돌다리 끝의 빈 등 받침(꺼진 길등)
    "lantern": (33, -3.4),       # 개울가에 걸린 수여의 유리 등
    "fight": (70, 4.6),          # 버드나무의 등까치 둘과 잿쥐
    "pira": (100, -2.4),         # 지나가는 행상(낮에만)
    "hut": (124, 4.2),           # 갈대 속 쓰러진 원두막
    "camp": (T_END - 9, 3.6),    # 버드나무 야영지
}
P = {k: seg.cell_at(t, s) for k, (t, s) in SPOTS.items()}


def near(key, dc=0.0, dr=0.0):
    return F.at(P[key][0] + dc, P[key][1] + dr)


objs = [put("lamp_empty", *near("bridge")),          # 등이 떠내려간 빈 받침(켜는 길등과 다르게 보이게)
        put("door_lantern", *near("lantern")),
        put("shelter", *near("hut")), put("firewood", *near("hut", 2.6, 0.8)),
        put("firewood", *near("camp", 1.8, -0.4)), put("bench", *near("camp", -2.0, 0.2)),
        put("rock_flat", *near("camp", -3.2, -1.6))]                    # 어둠 너머를 보는 자리(r2_far_lights)      # 불 자리는 살필 것(r2_camp)이 그린다
# 버드나무: 물가(물에서 1~4칸)에 몰리고, 들에는 드문드문.
trees = spaced(scatter(F, ROWS, LEG, "grass", "tree", 70, seed=21, margin=12,
                       keep=lambda c, r: 1.0 < wet(c, r) < 4.0 and seg.near_road(c, r) > 3.5), gap=4.6)
trees += [t for t in seg.verge_trees(20, seed=22, min_dist=6.0, max_dist=24) if all(math.hypot(t["x"] - o["x"], t["y"] - o["y"]) > 4 * 64 for o in trees)]
objs += trees
clear = lambda o: all(math.hypot(o["x"] - t["x"], o["y"] - t["y"]) > 2.2 * 64 for t in trees)
# 갈대 자리: 물가의 쑥 덤불·풀포기(갈대 그림이 오면 바꾼다 — 그림 요청 목록). fern 은 화분 고사리라 들에 쓰지 않는다(2026-11-23 둘러보기).
objs += [o for o in spaced(scatter(F, ROWS, LEG, "grass", "mugwort", 140, seed=23, keep=lambda c, r: wet(c, r) < 1.8 and seg.near_road(c, r) > 1.6), gap=1.3) if clear(o)]
objs += [o for o in spaced(scatter(F, ROWS, LEG, "grass", "bush", 50, seed=24, keep=lambda c, r: 1.8 < wet(c, r) < 4.0 and seg.near_road(c, r) > 2.4), gap=1.6) if clear(o)]
# 젖은 들: 길에서 보이는 데의 풀포기·덤불을 1구간보다 짙게(물기가 많은 곳은 풀이 무성하다)
objs += seg.sprinkle("grass", "grass_tuft", 320, seed=25, min_dist=1.6)
objs += [o for o in spaced(seg.sprinkle("grass", "bush", 40, seed=26, min_dist=3.0, max_dist=16), gap=1.6) if clear(o)]
objs += [o for o in seg.sprinkle("grass", "mugwort", 50, seed=27, min_dist=2.5, max_dist=12) if clear(o)]

actors = [
    thing("r2_bridge", "빈 등 받침", *near("bridge"), [
        talk(["(돌다리 끝의 길등. 받침에 등이 없다. 받침 안쪽에 그을음만 남았다.)"])], radius=14),
    thing("r2_lantern", "개울가의 유리 등", *near("lantern"), [
        talk(["(개울가 돌 틈에 유리 등 하나가 걸려 있다. 꺼져 있다. 위쪽에서 떠내려왔다.)",
              "(바닥에 수호청의 인장. 바람골 쪽 길등에서 떨어진 것이다. 꺼진 등이 개울을 따라 내려오고 있다.)"], set_="saw_drift_lamp=1")],
        radius=16),
    actor("r2_pira", "피라", *near("pira"), [
        talk(["피라: 어머, 바람결 쪽에서 오는 길이야? 거기 등은 좀 켜졌어?",
              "피라: 물목 장은 닷새에 한 번. 솔재 치즈를 살 거면 아침 일찍 가. 늦으면 은저울 사람들이 다 쓸어 가니까.",
              "피라: 그리고 둑길에 잠긴 탑 있지? 밤에 운대. 난 안 들어 봤지만, 들은 사람한테 들었어."], if_="!met_pira_road", set_="met_pira_road=1"),
        talk(["피라: 은빛 저울 낙인 찍힌 수레? 은저울 상회 거야. 요즘 바람결 쪽으로 자주 올라가더라. 빚 받으러."], if_="saw_scale_cart"),
        talk(["피라: 길 조심해. 개울 둑에 등까치가 둥지를 틀었어. 반짝이는 건 다 물어 가."]),
    ], sprite="npc_pira", face="up", if_="period<=1"),
    thing("r2_hut", "쓰러진 원두막", *near("hut"), [
        talk(["(갈대 속에 기울어진 원두막. 안에 마른 부싯깃 한 줌이 남아 있다. 챙겼다.)"], if_="!got_tinder", set_="got_tinder=1"),
        talk(["(빈 원두막. 바람이 갈대를 쓸고 지나간다.)"])], radius=30),
    # 야영지(M3-5, docs/story/M3-camp-weather.md): 불을 피워야 쉴 수 있다. 비 오는 날은 젖은 장작(날씨가 환경을 정한다).
    thing("r2_camp", "버드나무 야영지", *near("camp"), [
        talk(["(버드나무 아래 불이 탄다. 손을 쬔다. 물소리.)"], if_="lit_r2_camp", choices=[
            choice("다음 때까지 쉰다", ["(불가에 앉아 숨을 돌렸다.)"], open_="rest"),
            choice("아침까지 쉰다", ["(불을 돋우고 누웠다. 물소리가 멀어진다.)"], if_="period>=2", open_="sleep"),
            choice("수첩을 편다", [], open_="journal"),
            choice("일어선다", []),
        ]),
        talk(["(버드나무 아래 불 자리. 둥글게 쌓은 돌 안에 식은 재와 장작. 길손들이 밤을 나는 자리다.)",
              "(불을 피우면 쉬어 갈 수 있겠다.)"]),
    ], ignite="brazier", env="dry", prop="camp_ring", prop_lit="campfire", prop_big="campfire", oy=10, radius=0,
       painted=True),       # 모습은 제 배치물(돌 테 → 모닥불)이 맡는다(첫 등불의 쉼터와 같다). 없으면 화로 그림이 나왔다
    # 밤의 불가(02 문서 8.4 "같은 불가의 사람"): 불이 타는 저녁·밤에 행상 피라가 짐을 풀고 앉는다. 길에서 들은 것을 나눈다.
    actor("r2_pira_camp", "피라", *near("camp", 2.2, 1.2), [
        talk(["피라: 어머, 불 좋네. 나도 좀 쬐자.", "(피라가 짐을 풀고 불가에 앉는다. 말린 사과를 한 조각 건넨다.)"],
             if_="!camp_pira_met", set_="camp_pira_met=1"),
        talk(["피라: 솔재 쪽 소식 들었어? 마차가 늦는대. 고개에 뭐가 내려왔다나.", "피라: 이런 밤엔 불 옆이 제일 안전해. 걔들은 불을 무서워하면서도 탐내거든."],
             if_="threat_sign&!camp_pira_threat", set_="camp_pira_threat=1"),
        talk(["피라: 곤 아저씨 얘기? 은저울은 웃으면서 빌려주고 웃으면서 가져가. 물목 사람이면 다 알아."],
             if_="knows_gon_debt&!camp_pira_gon", set_="camp_pira_gon=1"),
        talk(["피라: 잠긴 탑 얘기 하나 해 줄까? …아니다, 이건 내가 지어낸 거야. 그래도 들을래?", "(피라가 웃는다. 불티가 위로 날린다.)"]),
    ], sprite="npc_pira", face="left", if_="lit_r2_camp&period>=2"),
    # 밤의 일 — 멀리 불빛(02 문서 8.4 "밤의 일", 2026-11-24): 불가에 앉아 어둠 너머를 보면, 세계에서 진행 중인 일이 불빛으로 보인다.
    # 먼저 맞는 것 하나: 고개의 등이 꺼져 감(솔재 위협 임박) > 밤에 오르는 상회 수레(곤의 빚이 걸린 동안) > 잠긴 등탑의 깜박임 > 나루.
    thing("r2_far_lights", "어둠 너머의 불빛", *near("camp", -3.2, -1.6), [
        talk(["(고개 쪽 산등성이. 솔재로 오르는 길의 등불이 하나, 또 하나 꺼진다.)",
              "(꺼지는 자리가 조금씩 아래로 내려온다. 무언가 그 길을 따라 내려오고 있다.)"],
             if_="threat_near&!threat_hit&!threat_quiet&!threat_passed", set_="saw_far_dark=1"),
        talk(["(강 건너 둑길로 등불 셋이 줄지어 바람결 쪽으로 오른다. 삐걱이는 수레바퀴 소리.)",
              "(이 밤에 짐을 나르는 건 은저울 상회뿐이다. 무엇을 실으러 가는 걸까.)"],
             if_="knows_gon_debt&!gon_paid&!mill_lost&!gon_void", set_="saw_night_cart=1"),
    ] + [
        talk(["(강 하류, 잠긴 등탑 쪽. 빈 등 받침 근처에서 희미한 불빛이 한 번 깜박였다가 사라진다.)",
              "(다시 보니 아무것도 없다. 잘못 본 걸까.)"], if_=saw, set_="saw_tower_light=1") for saw in ("saw_tower", "saw_tower_near")
    ] + [
        talk(["(어둠 너머로 물목 나루의 불빛이 몇 점. 바람결 쪽은 깜깜하다.)"]),
    ], if_="lit_r2_camp&period>=2", radius=20),
]

enemies = [enemy("magpie", *at(SPOTS["fight"][0], SPOTS["fight"][1])), enemy("magpie", *at(SPOTS["fight"][0] + 0.5, SPOTS["fight"][1] + 1.8)),
           enemy("rat", *at(SPOTS["fight"][0] - 0.4, SPOTS["fight"][1] - 1.2))]
enemies.append(enemy("magpie", *at(18, -4.0), if_="period==3"))       # 밤의 길은 하나 더

road2 = {
    "id": "mulmok_road_2", "name": "물목 나루 길", "background": "", "scale": 1.0, "ambient": "wind",
    "tints": clock_tints() + [tint("", [1.0, 1.0, 1.0], "낮")],
    "spawns": [dict(name=n, x=at(t, s)[0], y=at(t, s)[1]) for n, (t, s) in {
        "from_road1": (1.2, 0.0), "start": (1.2, 0.0), "cp_r2": (6, 0.0), "cp_r2_camp": (T_END - 11, 0.0),
        "from_road3": (T_END - 2.4, 0.0), "morning": (T_END - 9, 1.4),      # 야영지에서 자고 일어난 자리
    }.items()],
    "exits": [exit_(F.rect(118, 0, 122, 0), "mulmok_road_1", "from_road2"),
              exit_(F.rect(118, H - 1, 122, H - 1), "mulmok_road_3", "from_road2")],
    "actors": actors, "enemies": enemies, "rules": [],
    "zones": [
        F.zone(110, 0, 130, 10, label="물목 나루 길 — 버들 개울", checkpoint="cp_r2"),
        F.zone(int(P["camp"][0]) - 8, int(P["camp"][1]) - 6, int(P["camp"][0]) + 8, int(P["camp"][1]) + 4,
               label="물목 나루 길 — 버드나무 야영지", checkpoint="cp_r2_camp"),
    ],
}
seg.write_route()
tile_area(road2, ROWS, LEG, objs)
