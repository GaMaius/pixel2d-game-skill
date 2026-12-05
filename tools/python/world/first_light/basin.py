"""첫 등불: 바람골 분지. 바깥은 이어진 한 장의 맵이다(docs/08-art-rules.md 4절의 6).
마을 광장 → 밭두렁 → 울타리 전망 → 꺼진 등·양치기 오두막 → 어두운 골짜기 → 방앗간·뒤꼍 → 갈림길 쉼터 → 돌계단 → 실습터 앞마당.
실내(여관, 오두막, 실습실, 온실)만 문을 열고 들어가는 따로 된 공간이다(interiors.py).
사람·살필 것·들짐승과 그 대사는 scenes.py 에 장면별로 적은 것을 가져와 자리만 새로 준다.
"지역에 들어설 때"의 일은 "이 자리에 들어설 때"(zones)로 바뀐다.
"""
import random

from worldkit.buildings import Town
from worldkit.catalog import Catalog
from worldkit.cliffs import place_faces, tidy_cliffs
from worldkit.dsl import clock_tints, enemy, exit_, rule, talk, thing, tint
from worldkit.tilemap import TILE, Frame, Grid, along, crown_ok, near_any, put, scatter, spaced, tile_area

from .scenes import RAIN, mill_back, road_a, road_b, road_c, road_climb, road_dark, road_vista, ruin_yard, village

CAT = Catalog()
_have = CAT.terrains
_PROP_META = CAT.props


# --- 길을 늘인다(2026-11-22) ---
# 처음 지은 길은 마을에서 앞마당까지 걸어서 80초였다(설계는 5~7분, 01 문서 10.3절). 장면은 다 있었고 장면 사이가 10초 남짓이었다.
# 그래서 장면의 차례와 생김새는 그대로 두고, 마을 문(84칸)과 갈림길(352칸) 사이의 가로만 편다. 아래의 좌표는 처음 지은 자리를
# 그대로 적고 이 함수들로 옮긴다.
#   X(c)      길가에 선 것(길 자체, 길등, 길 위의 들짐승): 길과 함께 펴진다.
#   A(c, a)   건물·넓은 자리에 딸린 것: 그 자리의 기준 칸 a 가 옮겨 간 만큼 통째로 옮긴다(서로의 간격이 그대로다).
#             옮기는 양은 짝수 칸이다(나무 벽의 무늬가 두 칸마다 되풀이되어, 홀수로 옮기면 건물의 생김새가 바뀐다).
# 갈림길 너머(쉼터 오른쪽, 돌계단, 앞마당)는 ROAD_ADD 칸 통째로 옮긴다.
ROAD_X0, ROAD_X1, ROAD_ADD = 84, 352, 376
STRETCH = 1.0 + ROAD_ADD / float(ROAD_X1 - ROAD_X0)      # 약 2.4배


def X(c):
    if c <= ROAD_X0:
        return c
    if c <= ROAD_X1:
        return ROAD_X0 + (c - ROAD_X0) * STRETCH
    return c + ROAD_ADD


def SH(a):
    return 2 * round((X(a) - a) / 2.0)


def A(c, a):
    return c + SH(a)


def XP(points):
    return [(X(c), r) for c, r in points]


def AP(points, a):
    return [(A(c, a), r) for c, r in points]


HUT_C, MILL_C, FORK_C, VISTA_C, POND_C = 200, 304, 352, 150, 104     # 기준 칸
YD = 4      # 앞마당을 내린 줄 수(2026-11-22: 본채의 지붕을 네 줄로 하느라 2, 2026-11-23: 본채를 한 장의 그림(8.8줄)으로 하느라 4).
            # 앞마당의 것은 모두 이만큼 아래로
MB = 6      # 방앗간 뒤꼍을 올린 줄 수(2026-11-23): 한 장짜리 방앗간(13줄)이 예전 뒤꼍(지붕 바로 위)을 덮는다
BW, BH = 400 + ROAD_ADD, 128
BLEG = {"w": "wheat", ",": "grass", "=": "dirt", "~": "water", "#": "cobble", "c": "cliff" if "cliff" in _have else "wheat",
        ".": "drygrass" if "drygrass" in _have else "grass", "f": "flagstone" if "flagstone" in _have else "cobble",
        # 건물: 지붕(붉은 기와, 짚)과 벽(나무 뼈대, 돌). 그림이 아직 없으면 어두운 벼랑 무늬로 대신한다.
        "R": "roof_tile" if "roof_tile" in _have else "cliff", "T": "roof_thatch" if "roof_thatch" in _have else "cliff",
        "H": "wall_timber" if "wall_timber" in _have else "cliff", "S": "wall_stone" if "wall_stone" in _have else "cliff"}

# 어두운 골짜기의 곧은 길(240→276)은 늘이면 17초 동안 자로 그은 줄이 되어, 가운데를 살짝 굽혔다.
MAIN = XP([(74, 104), (110, 104), (130, 92), (168, 92), (186, 78), (222, 78), (240, 66), (252, 64.6), (264, 67.4), (276, 66),
           (292, 54), (326, 54)]) + AP([(340, 46), (352, 46)], FORK_C)
CLIMB = XP([(352, 46), (356, 34), (366, 26), (372, 18), (372, 13 + YD)])
SPUR_VISTA = AP([(150, 92), (150, 85)], VISTA_C)
SPUR_HUT = AP([(200, 78), (200, 69)], HUT_C)
SPUR_MILL = AP([(296, 54), (294, 44), (294, 40 - MB), (300, 40 - MB)], MILL_C)
SPUR_EAST = XP([(352, 46), (372, 50)])
LOW = [MAIN[:6], SPUR_VISTA, SPUR_HUT]                 # 받은 불이 닿는 아래쪽(풀밭)
HIGH = [MAIN[5:], CLIMB, SPUR_MILL, SPUR_EAST]         # 꺼진 등 위쪽(마른 풀, 벼랑)
ALL_PATHS = LOW + HIGH


# --- 사람과 살필 것: 예전 지역에서 가져와 자리만 준다 ---
PLACE = {
    # 바람결
    "well": (49, 107), "lamp_post_w": (36.9, 101.3), "lamp_post_s": (59.2, 113.9), "lamp_post_e": (70, 102.6),
    "door_lamp": (51.3, 92.5), "ladder": (52.2, 92.1), "mare_out": (53.6, 93.5), "mare_night": (53.6, 93.5), "mare_light": (54.0, 94.7),
    "rio_eve": (50.2, 94.3), "rio_day": (67.3, 103.0), "rio_light": (50.2, 94.3), "lia_eve": (48.7, 95.4), "lia_day": (68.9, 103.9), "lia_light": (48.7, 95.4), "hanel_eve": (30.7, 112.9), "hanel_day": (30.7, 112.9),
    "hanel_light": (44.0, 99.6), "pira": (59.1, 101.2),
    # 길
    "rio_rock": (120, 100.6), "lamp_a": (124, 93), "pond": (104, 113), "vista": (150, 85), "pinwheels": (156, 84.3),
    "lamp_v": (146, 89), "lamp_lit4": (212, 75.4), "lamp_dark5": (228, 70), "prints_dark": (256, 65.9), "cart": (270.6, 62.4),
    "lamp_d1": (246, 63), "gon": (306, 51), "signpost": (349, 43.4), "camp": (345, 48.6), "grain": (300, 37.4 - MB),
    "lamp_mill": (312, 37 - MB), "lamp_last": (351, 37.5), "tower_far": (368, 22),   # 마지막 길등: 쉼터 지붕 뒤에서 솟아 보여 돌계단 왼쪽으로(2026-11-22)
    # 실습터 앞마당
    "danu": (364, 8.4 + YD), "bench": (360, 6.4 + YD), "rule_wall": (378.6, 4.9 + YD), "tower": (354.5, 9.2 + YD),     # 탑: 앞마당 왼쪽 가장자리(그림 tower_yard 의 밑동)
    "bench2": (384, 6.4 + YD), "bench3": (360, 10.8 + YD), "bench4": (384, 10.8 + YD),
}
# 길을 늘인 자리로 옮긴다: 건물·넓은 자리에 딸린 것은 그 자리와 함께(A), 길가에 선 것은 길과 함께(X).
_ANCHOR = {"vista": VISTA_C, "pinwheels": VISTA_C, "lamp_v": VISTA_C, "pond": POND_C,
           "gon": MILL_C, "grain": MILL_C, "lamp_mill": MILL_C, "signpost": FORK_C, "camp": FORK_C}
PLACE = {k: (A(c, _ANCHOR[k]) if k in _ANCHOR else X(c), r) for k, (c, r) in PLACE.items()}
# 늘인 길에 새로 둔 작은 것들(늘인 뒤의 칸 좌표). (id, 이름, 살필 자리, 말, 본 것의 사실)
ROADSIDE = [
    ("sheaves", "볏단", (125.2, 99.2),
     ["(볏단 셋이 밭머리에 서 있다. 밀은 베다 만 채 그대로 서 있다.)",
      "(요즘 이 길의 사람들은 해가 기울기 전에 마을로 내려간다.)"], "saw_sheaves"),
    ("load", "부려 둔 짐", (333.2, 75.4),
     ["(밀 자루 둘과 기름통 하나가 길가에 부려져 있다. 방앗간으로 올라가던 짐이다.)",
      "(짐꾼은 여기서 돌아섰다. 저 위부터 길등이 꺼져 있다.)"], "saw_load"),
    ("firewood", "내려놓은 장작 짐", (570, 63),
     ["(장작 한 짐이 길가에 내려져 있다. 지고 오르던 사람이 내려놓고 그대로 돌아갔다.)",
      "(짐 곁에 잿빛 발자국. 방앗간 쪽으로 이어진다.)"], "saw_firewood"),
    ("road_bench", "돌 의자", (655, 51),
     ["(길가의 돌 의자. 앉는 판에 칼끝으로 새긴 글씨가 있다. \"다 왔다. 조금만.\")",
      "(서툰 글씨가 여럿 겹쳐 있다. 오르내리던 학생들이 하나씩 보탠 모양이다.)"], "saw_road_bench"),
]
ROADSIDE_PROPS = [("sheaf", 123.6, 99.4), ("sheaf", 125.2, 99.0), ("sheaf", 126.6, 99.6),
                  ("sacks", 332.0, 74.8), ("sacks", 333.2, 75.2), ("barrel", 334.6, 74.6),
                  ("firewood", 570.0, 63.0), ("bench", 655.0, 50.8)]

b = Grid(BW, BH, "w")
town = Town(b, CAT)
FOOTPRINTS = town.footprints     # 건물이 차지한 칸(왼쪽, 오른쪽, 위, 아래): 나무·덤불을 그 곁에 심지 않는다
b.rect("c", round(X(228)), 0, BW - 1, BH - 1)          # 위쪽은 벼랑과 돌밭
b.rect("c", round(X(170)), 0, round(X(228)), 62)
b.rect("c", 0, 0, round(X(170)), 70)
for pts in HIGH:
    b.path(".", pts, 5.0)
# 마른 골짜기의 가장자리: 늘인 뒤에는 같은 너비의 띠가 길게 이어져 자로 그은 듯했다. 열여섯 칸마다 한쪽이
# 넓어지거나(마른 풀) 벼랑이 길 쪽으로 내밀어 좁아진다. 길(흙)은 나중에 덮이므로 막히지 않고, 벼랑은 길 가운데서 3.6칸 밖에 머문다.
# 방앗간과 갈림길 둘레는 그 자리의 모양을 그대로 둔다.
_edge = random.Random(57)
for k, (c, r) in enumerate(along(MAIN, 16, 0)):
    if c < X(230) or abs(c - A(304, MILL_C)) < 20 or c > A(334, FORK_C):
        continue
    side = 1 if k % 2 else -1
    cc = c + _edge.uniform(-3, 3)
    if k % 3 == 2:
        # 벼랑 혹은 밑변이 평평한 네모로(2026-11-23): 타원은 아랫변이 한 칸씩 꺾여 짧은 앞면 토막과 계단을 만들었다(절벽 검토 cliff-3).
        _hw = _edge.uniform(5, 8)
        _c0, _r0, _c1, _r1 = int(round(cc - _hw)), int(round(r + side * 6.2 - 2)), int(round(cc + _hw)), int(round(r + side * 6.2 + 2))
        for _x in range(_c0, _c1 + 1):
            # 길 남쪽의 혹은 아랫변 바로 아래가 이미 벼랑인 열만 칠한다: 덩어리 밖으로 튀어나가 밀밭 위에 외톨이 기둥을 세웠다(2차 검토 cliff-9).
            if side > 0 and not (0 <= _r1 + 1 < BH and 0 <= _x < BW and b.g[_r1 + 1][_x] == "c"):
                continue
            b.rect("c", _x, _r0, _x, _r1)
    else:
        b.ellipse(".", cc, r + side * 4.0, _edge.uniform(7, 11), _edge.uniform(2.5, 3.8))
for pts in LOW:
    b.path(",", pts, 6.0)
# 마을: 풀밭 가운데 돌 깐 광장
# 2026-11-23: 예전 광장(46×26칸의 네모)은 게임의 첫 화면을 돌바닥 한 장으로 채워 텅 비어 보였다. 우물 둘레의 둥근 광장만
# 돌을 깔고, 집·여관·사당·동쪽 길목으로 흙길을 낸다. 나머지는 풀밭이다(풀포기·덤불이 저절로 깔린다).
b.rect(",", 14, 84, 84, 126)
# 광장은 타원 셋(2026-11-23, 3차 검토): 23×18 네모와 문 앞 네모를 이은 T자는 첫 화면을 곧은 변과 직각 모서리로 갈랐다.
b.ellipse("#", 49, 104.6, 11.5, 8.4)                   # 우물 둘레의 둥근 광장
b.ellipse("#", 45.0, 111.2, 6.0, 2.8)                  # 남서쪽 자락(사당 길과 남쪽 어귀 길이 닿는 데). 43.5 는 서쪽 변을 10줄 곧게 이었다(4차 검토)
b.ellipse("#", 49, 95.5, 6.5, 3.0)                     # 여관 앞으로 좁아지는 목
for _lane in ([(31.2, 100.6), (31.2, 102.5), (37.5, 102.5)],          # 왼쪽 위 집(문 31.2)
              [(17, 110.6), (19, 112.5), (39.5, 112.3)],               # 왼쪽 풀밭의 집(문 17)
              [(68, 116.8), (64.5, 117.4), (57.5, 111.0)],             # 오른쪽 아래 집(문 68)
              [(60.5, 104.5), (75, 104.5)],                             # 동쪽 길목(큰길이 여기서 시작한다)
              [(42.5, 113.5), (41.0, 117.0), (40.0, 127.6)]):           # 남쪽 어귀에서 광장으로 오는 길(시작 자리가 길 위에 선다, 2026-11-23)
    b.path("=", _lane, 0.95)
# 길가의 넓은 자리들
b.ellipse(",", X(120), 100, 14, 9)                     # 리오의 돌이 있는 풀밭
b.ellipse("~", A(104, POND_C), 116, 6, 3)              # 작은 못
b.ellipse(",", A(104, POND_C), 115, 11, 7)
b.ellipse("~", A(104, POND_C), 116, 5, 2.4)
b.ellipse(",", A(150, VISTA_C), 88, 12, 5)             # 울타리 전망
b.ellipse(",", A(200, HUT_C), 70, 9, 5)                # 오두막 앞
b.ellipse(".", X(258), 66, 22, 7)                      # 어두운 골짜기의 넓은 데(길이 길어진 만큼 넓게)
b.ellipse(".", A(306, MILL_C), 50, 13, 6)              # 방앗간 앞마당
b.ellipse(".", A(304, MILL_C), 39 - MB, 12, 6)         # 방앗간 뒤꼍
# 한 장짜리 방앗간(13줄)의 둘레: 그림이 반쯤 덮는 칸이 벼랑으로 남으면 처마 옆으로 검은 바위 띠가 비쳤다. 마른 땅으로 깐다.
b.rect(".", A(300, MILL_C), 36, A(309, MILL_C), 47)
# (받은 방앗간 그림에는 시키지 않은 물레방아가 붙어 왔다. 바퀴 밑에 작은 못을 파 보았지만 마른 골짜기에 새파란 네모가 박힌 듯해
#  지웠다. 물레방아 없는 방앗간을 다시 뽑는다: make_batch_buildings42.py, 2026-11-23.)
b.ellipse(".", A(350, FORK_C), 45, 10, 6)              # 갈림길 쉼터
# 실습터 앞마당. 본채(한 장의 그림, 13칸 너비)의 밑변(YD + 6 줄의 금)부터 판석을 깐다. 본채 양옆은 벼랑으로 두어
# 그 금을 따라 벼랑 앞면이 선다(본채가 벼랑을 등지고 선다). 예전의 타일 본채는 33칸으로 앞마당의 위를 다 막았다.
b.rect("f", 352 + ROAD_ADD, YD + 6, 392 + ROAD_ADD, 12 + YD)
b.rect("f", 368 + ROAD_ADD, 12 + YD, 376 + ROAD_ADD, 14 + YD)
# 키 큰 것(길등·이정표·쉼터·수레·길가의 짐) 뒤(북쪽)의 벼랑을 두세 칸 물린다. 밑동과 벼랑 벽 사이에 땅이 보이지 않으면
# 물건이 벽에 붙어 있는 것처럼 보였다(2026-11-22 사용자 지적). 벼랑이 아닌 칸은 건드리지 않는다.
LAMP_GAP = 20


def _clear_behind(c, r, half=2.6, up=2.8):     # half 1.8 → 2.6(2026-11-23): 세 칸 폭의 홈은 높아진 앞면 사이에 좁은 틈으로 보였다
    cy = r - up / 2.0
    for rr in range(int(r - up) - 1, int(r) + 1):
        for cc in range(int(c - half) - 1, int(c + half) + 2):
            if 0 <= rr < BH and 0 <= cc < BW and b.g[rr][cc] == "c" and \
                    ((cc - c) / (half + 0.5)) ** 2 + ((rr - cy) / (up / 2.0 + 0.6)) ** 2 <= 1.0:
                b.g[rr][cc] = "."


TALL_SPOTS = [PLACE[k] for k in ("lamp_lit4", "lamp_dark5", "lamp_d1", "lamp_last", "signpost", "camp", "cart", "prints_dark")]
TALL_SPOTS += [(c, r) for c, r in along(MAIN, LAMP_GAP, -2.6)[1:]]
TALL_SPOTS += [(c, r) for _, c, r in ROADSIDE_PROPS]
for _c, _r in TALL_SPOTS:
    _clear_behind(_c, _r)
_clear_behind(X(357), 42.6, half=3.6, up=3.0)          # 갈림길 쉼터: 뒷벽에 등을 대고 섰다
for pts in ALL_PATHS:
    b.path("=", pts, 1.6)
b.rect("#", 44, 92, 54, 94)                            # 여관 문 앞의 돌바닥


# 한 장짜리 그림(sprite)과 그 문의 자리(door_dx, 그림 가운데에서 점)는 받은 그림에서 쟀다(2026-11-23).
INN_FOOT = town.building(42, 56, 84, 4, 4, "R", "H", door=49, windows=(44.5, 46.5, 51.5, 53.5), chimney=54, rid="inn",
                    sprite="bld_inn", door_dx=0)
town.building(27, 33, 92, 4, 4, "T", "H", door=31.2, windows=(28.8,), chimney=29, rid="house_a",
         sprite="bld_cottage_a", door_dx=5)      # 광장 왼쪽 위의 집(초가, 2026-11-23 한 장의 그림)
town.building(15, 21, 102, 4, 4, "T", "H", door=17, windows=(19.6,), window_kind="window_dark", rid="house_b",
         sprite="bld_cottage_b", door_dx=2)   # 왼쪽 풀밭의 집(초가, 덩굴, 2026-11-23 한 장의 그림)
town.building(64, 70, 108, 4, 4, "R", "H", door=68, windows=(65.6,), chimney=66, rid="house_c",
         sprite="bld_house_clay", door_dx=-28)        # 광장 오른쪽 아래의 집
_h, _m, _y = SH(HUT_C), SH(MILL_C), ROAD_ADD
HUT_FOOT = town.building(197 + _h, 203 + _h, 60, 4, 4, "T", "H", door=200 + _h, door_kind="door_house", windows=(198.2 + _h,),
                    window_kind="window_dark", rid="hut", sprite="bld_hut", door_dx=5)
town.building(300 + _m, 308 + _m, 40, 4, 4, "R", "S", door=304 + _m, windows=(301.6 + _m, 306.4 + _m), window_kind="window_dark",
         rid="mill", sprite="bld_mill", door_dx=6)   # 방앗간
HALL_FOOT = town.building(356 + _y, 388 + _y, YD - 2, 4, 4, "R", "S", door=372 + _y, door_kind="hall_door",
                     windows=(362 + _y, 367 + _y, 377 + _y, 382 + _y), window_kind="hall_window", rid="hall",
                     sprite="bld_hall", door_dx=0)   # 실습터의 본채
# 벼랑 가장자리 고르기(2026-11-23, 사용자 지적: 절벽과 겹쳐 보임·절벽이 낮음 → 절벽 검토 cliff-3·cliff-5).
# 앞면이 금 위 네 칸으로 높아지면 한두 칸짜리 이빨·홈·얇은 띠가 기둥과 틈으로 도드라진다. 남쪽을 향한 가장자리만 고른다.
#  ① 이빨: 아랫변에서 아래로 한두 줄 내민 두 칸 이하의 벼랑 → 아래 땅으로 깎는다(뿌리가 세 줄 넘게 이어진 가는 등줄기는 둔다).
#  ② 홈: 벼랑 속으로 파인 두 칸 이하의 땅(길·판석·돌바닥이 아닌 것) → 벼랑으로 메운다(세 번까지, 곧 세 줄 깊이까지).
#  ③ 얇은 띠: 땅 위의 벼랑이 네 칸보다 얇으면(앞면이 그 뒤로 비어 보인다) → 아래 땅으로. 건물 그림 밑은 그대로.
# 돌계단 길 서쪽 벽(2차 검토 cliff-7): 길을 따라 한 줄에 한 칸씩 꺾여 앞면이 높아진 뒤로는 1×4 돌기둥 열셋이 울타리처럼 늘어섰다.
# 큰 두 단(12칸·6칸, 옆 변 8줄)으로 바꾸니 이번엔 "직사각형으로 딱딱 끊어진다"(사용자 지적). 폭 3칸, 높이 2~3줄의 여섯 단으로
# 바꾸고, 단과 단 사이의 꺾임에는 어깨(cliff_ramp)를 얹어 윗변을 사선으로 잇는다(아래 '어깨'). 앞면은 네 칸 높이라 벼랑이 네 칸은 두꺼워야 하므로,
# 옆 변은 아래로 갈수록 서쪽으로만 물러난다(동쪽으로 내밀면 한 칸 두께가 되어 고르기가 지운다). 줄마다 벼랑의 동쪽 끝 열:
_CLIMB_WALL = {20: 737, 21: 737, 22: 737, 23: 734, 24: 734, 25: 731, 26: 731, 27: 731, 28: 728, 29: 728,
               30: 725, 31: 725, 32: 725, 33: 722, 34: 722, 35: 722, 36: 722}
for _r in range(20, 37):
    _row = b.g[_r]
    _path0 = next((x for x in range(715, BW) if _row[x] == "="), None)
    if _path0 is None:
        continue
    _edge_c = _CLIMB_WALL[_r]
    for _x in range(715, _path0):
        if _row[_x] in ("=", "f"):
            continue
        if _x <= _edge_c and _row[_x] != "c":
            _row[_x] = "c"
        elif _x > _edge_c and _row[_x] == "c":
            _row[_x] = "."
print("cliff tidy", tidy_cliffs(b.g, BLEG, FOOTPRINTS, PLACE), tidy_cliffs(b.g, BLEG, FOOTPRINTS, PLACE))
BASIN_ROWS = b.rows()
F = Frame(len(BASIN_ROWS))
at = F.at
zone = F.zone
MAP_H = F.map_h


def door(c, r, to, spawn_name, if_="", blocked=""):
    """문 앞 한 칸 반 너비의 출구."""
    return exit_(F.door_rect(c, r), to, spawn_name, if_=if_, blocked=blocked)


OUTDOOR =(village, road_a, road_vista, road_b, road_dark, road_c, mill_back, road_climb, ruin_yard)
b_actors = []
for old in OUTDOOR:
    for a in old["actors"]:
        assert a["id"] in PLACE, ("자리를 주지 않은 것", old["id"], a["id"])
        a = dict(a)
        a["x"], a["y"] = at(*PLACE[a["id"]])
        a["radius"] = 26 if a.get("sprite") else 0          # 사람만 막는다. 물건의 모습과 막힘은 배치물이 맡는다
        a.pop("ox", None), a.pop("oy", None)
        if a.get("ignite"):
            a["painted"] = True                              # 모습은 제 배치물이 맡는다
            a["radius"] = 0
            if a["ignite"] == "lamp":
                a.update(prop="lamp_dark", prop_lit="lamp_lit", prop_big="lamp_lit")
            else:
                a.update(prop="camp_ring", prop_lit="campfire", prop_big="campfire", oy=10)
        b_actors.append(a)
# 늘인 길의 작은 것들: 장면 사이의 걷기가 20초를 넘지 않게 하나씩 둔다. 이야기의 같은 줄기(사흘 전 등이 꺼진 뒤 사람들이
# 이 길을 피한다, 무언가 불을 찾아 방앗간으로 갔다, 실습터의 학생들)를 새 말 없이 눈으로 보탠다.
for id_, name, (c, r), lines, flag in ROADSIDE:
    a = thing(id_, name, *at(c, r), [talk(lines, set_=flag + "=1")])
    b_actors.append(a)
# 길가의 쑥(2026-11-23, 02 문서 8.2절 0:40 '채집 — 줍기 입력을 처음 쓴다'): 마을 문에서 걸어서 약 40초, 큰길 위쪽 풀밭.
MUGWORT = (287.0, 89.4)
_mw = thing("mugwort", "쑥", *at(*MUGWORT), [
    talk(["(길가에 쑥이 무성하다. 한 줌 뜯어 씹었다. 쓰고, 개운하다.)",
          "(남은 것은 접어 주머니에 넣었다.)"], if_="!got_mugwort", set_="got_mugwort=1", open_="heal"),
    talk(["(뜯고 남은 쑥 밑동. 며칠이면 다시 돋는다.)"]),
])
_mw["prop"] = "mugwort"
b_actors.append(_mw)
assert len({a["id"] for a in b_actors}) == len(b_actors), "id 가 겹친다"

# --- 들짐승 ---
b_enemies = []
# 무리(2026-11-23, 발견 간격 표 tools/world/discovery_table.py): 길을 2.4배로 펴면서 한 무리의 쥐들이 19~48칸씩 벌어져
# 하나씩 따로 덤볐고, 무리 셋이 걸어서 1분 안에 몰려 싸움이 일곱 번 이어졌다(02 문서 8.2절: 큰길의 싸움은 둘 — 둘째 것은 셋이
# 섞인 무리 —, 싸움 뒤에 싸움을 두지 않는다). 무리마다 서너 칸 안에 모으고(함께 알아챈다), 가운데 무리(b)는 큰길에서
# 양치기 오두막 앞뜰(곁길)로 옮겼다. 큰길: a(쥐 둘, 걸어서 약 0:30) → 오두막 곁길 → d(쥐 둘 + 까치, 약 1:20).
ROAD_FOES = (
    ("rat", "rat_a1", X(140), 92), ("rat", "rat_a2", X(141.6), 93.0),
    # 오두막 양옆 벽 곁(벽을 갉는 쥐): 큰길(78줄)에서 10줄, 오두막에서 나오는 자리에서 7칸 밖이라 지나가거나 나오기만 하면
    # 알아채지 않고, 문 앞까지 올라가면 덤빈다. (처음에 문 앞 양옆에 두니 오두막에서 나오자마자 붙었다.)
    ("rat", "rat_b1", A(193.5, HUT_C), 67.5), ("rat", "rat_b2", A(206.8, HUT_C), 67.8),
    ("rat", "rat_d1", X(249), 65.6), ("rat", "rat_d2", X(251), 66.4), ("magpie", "mag_d", X(246), 63.4),
    ("rat", "rat_c1", A(302, MILL_C), 38 - MB), ("rat", "rat_c2", A(308, MILL_C), 38.4 - MB), ("magpie", "mag_c", A(312, MILL_C), 37.4 - MB),
)
for kind, flag, c, r in ROAD_FOES:
    b_enemies.append(enemy(kind, *at(c, r), flag=flag, if_="!returning"))
for c, r in ((380 + ROAD_ADD, 8 + YD), (384 + ROAD_ADD, 8.6 + YD)):   # 둘째는 돌 의자 위에 겹쳐 서 있었다(2026-11-23)
    b_enemies.append(enemy("dummy", *at(c, r)))

# --- 배치물 ---
bo = []
# 건물과 큰 것(그림이 아직 없는 것은 게임이 건너뛴다)
for kind, c, r in (
    ("well", 49, 107), ("shrine", 29.0, 111.3),
    ("stall", 57.0, 100.6), ("ladder", 52.2, 92.1), ("bench", 45.0, 104.6),
    # 2026-11-23: 광장을 줄이며 빈 데를 채운다
    ("sacks", 55.1, 101.0), ("barrel", 54.3, 100.4), ("bench", 46.2, 111.8), ("fern", 33.0, 100.3), ("fern", 18.7, 110.3),
    ("fern", 66.0, 116.3), ("barrel", 21.6, 109.8), ("sacks", 71.6, 116.4),
    ("shelter", X(357), 42.6), ("barricade", X(371), 50),
    ("cart", X(270.6), 62.4), ("ruin_gate", X(372), 13 + YD),
    ("sacks", A(300, MILL_C), 37 - MB), ("barrel", A(311, MILL_C), 49), ("sheaf", A(298, MILL_C), 37.6 - MB),
    ("rock_flat", X(120), 100.6), ("signpost", 80, 102), ("signpost", A(349, FORK_C), 43.4),
    ("bench", X(360), 6.4 + YD), ("bench", X(384), 6.4 + YD), ("bench", X(360), 10.8 + YD), ("bench", X(384), 10.8 + YD),
):
    bo.append(put(kind, *at(c, r)))
# 늘인 길의 작은 것들(장면 사이를 20초 안쪽으로): 물건과 그 살필 자리(아래 ROADSIDE)가 짝이다.
for kind, c, r in ROADSIDE_PROPS:
    bo.append(put(kind, *at(c, r)))
for kind, c, r in town.built:
    if kind == "window_lit":
        # 불 켠 창은 저녁·밤에만(첫날 저녁 !slept, 돌아온 저녁 returning). 낮에는 어두운 창(2026-11-23, 한 장짜리 건물의 밤 창과 같게).
        for cond in ("!slept", "returning"):
            bo.append(put("window_lit", *at(c, r), if_=cond))
        bo.append(put("window_dark", *at(c, r), if_="slept&!returning"))
        continue
    bo.append(put(kind, *at(c, r)))
# 앞마당의 부러진 바람개비 탑(그림이 왔을 때만): 살필 것 "tower" 의 자리에 선다.
if "tower_yard" in _PROP_META:
    bo.append(put("tower_yard", *at(*PLACE["tower"])))
    FOOTPRINTS.append((PLACE["tower"][0] - 2, PLACE["tower"][0] + 2, PLACE["tower"][1] - 6, PLACE["tower"][1]))
# 살피기 글이 말하는 땅의 자국(2026-11-23): 꺼진 길등 곁의 잿빛 발자국은 길을 따라 마을 쪽(왼쪽)으로, 뒤꼍의 쏟아진 밀알.
for k in range(3):      # 길 한가운데(65.4줄 안팎)를 따라 두 칸씩
    bo.append(put("ash_prints", *at(PLACE["prints_dark"][0] + 1.0 - 2.0 * k, 65.4 + 0.1 * k), flip=True))
bo.append(put("grain_spill", *at(PLACE["grain"][0] + 0.9, PLACE["grain"][1] + 0.7)))      # 자루 더미 앞(오른쪽 아래)으로 쏟아졌다
# 한 장짜리 건물과 밤의 창(build_tiles.night_windows): 창은 첫날 저녁(!slept)과 돌아온 저녁·밤(returning)에만.
bo += town.sprite_objects(F, night_if=("!slept", "returning"))
# 지붕: 건물마다 한 장. 밑동은 지붕 아래 끝의 금(벽의 위 끝)이고, 사람·나무보다 뒤(북쪽)에 있는 것은 지붕에 가려진다.
for _rid, _c0, _c1, _rb in town.roofs:
    bo.append(put(f"roof_{_rid}", (_c0 + _c1 + 1) * TILE / 2.0, MAP_H * TILE - _rb * TILE))
# 마을의 길등 셋(켜져 있다)
for c, r in ((36.9, 101.3), (59.2, 113.9), (70, 102.6)):
    bo.append(put("lamp_lit", *at(c, r)))
# 길등: 큰길의 위쪽에 LAMP_GAP 칸마다(걸어서 4초쯤). 늘인 길에서 등이 하나씩 지나가는 것이 걷는 박자가 된다.
# 받은 불이 닿는 데(켜진 마지막 등 lamp_lit4)까지만 켜져 있다. 이름 붙은 등과 가까운 자리는 건너뛴다.
for k, (c, r) in enumerate(along(MAIN, LAMP_GAP, -2.6)[1:]):
    lit = c < X(216)
    # 켜진 마지막 등과 꺼진 첫 등 사이에는 다른 등을 세우지 않는다(이름대로 '첫' 꺼진 등이어야 한다).
    if PLACE["lamp_lit4"][0] < c < PLACE["lamp_dark5"][0]:
        continue
    if any(abs(c - pc) < 12 and abs(r - pr) < 6 for pc, pr in (PLACE["lamp_d1"], PLACE["lamp_dark5"], PLACE["lamp_lit4"],
                                                               PLACE["lamp_a"], PLACE["lamp_v"], PLACE["signpost"],
                                                               PLACE["lamp_last"])):
        continue
    bo.append(put("lamp_lit" if lit else "lamp_dark", *at(c, r)))
for name in ("lamp_a", "lamp_v", "lamp_lit4"):
    bo.append(put("lamp_lit", *at(*PLACE[name])))
for name in ("lamp_dark5", "lamp_d1", "lamp_mill", "lamp_last"):
    bo.append(put("lamp_dark", *at(*PLACE[name])))
# 울타리 전망: 벼랑 끝의 바람개비 울타리
for k, x in enumerate(range(A(140, VISTA_C) * TILE, A(161, VISTA_C) * TILE, 92)):
    bo.append(put("fence_h", x, MAP_H * TILE - 84 * TILE + 6))
    bo.append(put("pinwheel", x + 46, MAP_H * TILE - 84 * TILE + 26))
# 마을 둘레의 울타리와 바람개비(동쪽 문 자리는 비운다)
for x in range(14 * TILE + 46, 85 * TILE, 92):
    if BASIN_ROWS[83][x // TILE] in "RTHS":        # 여관(한 장의 그림) 뒤로 지나가는 울타리는 그림에 가려 놓지 않는다
        continue
    bo.append(put("fence_h", x, MAP_H * TILE - 84 * TILE + 6))
    if (x // 92) % 3 == 0:
        bo.append(put("pinwheel", x + 46, MAP_H * TILE - 84 * TILE + 26))
# 밭두렁의 낮은 돌담
# 못으로 내려가는 자리는 터 둔다. (전에는 담의 동쪽 끝과 밀밭 사이의 한두 픽셀 틈으로만 못에 닿았다 —
# 닿을 수 있는지 검사가 배치물이 조금 바뀌자마자 잡았다.)
for x in range(round(X(88)) * TILE, round(X(112)) * TILE, 98):
    if A(102.4, POND_C) * TILE < x < A(106.2, POND_C) * TILE:
        continue
    bo.append(put("stone_wall", x, MAP_H * TILE - 110 * TILE - 20))
pond_way = lambda c, r: A(100, POND_C) <= c <= A(109, POND_C) and 106 <= r <= 113.6
near = lambda c, r: near_any(c, r, ALL_PATHS)
FOOTPRINTS += [(354 + ROAD_ADD, 360 + ROAD_ADD, 40, 43), (368 + ROAD_ADD, 376 + ROAD_ADD, 11 + YD, 14 + YD)]   # 쉼터, 무너진 문: 그 앞에 바위·덤불이 놓이지 않게
FOOTPRINTS += [(c - 1.5, c + 1.5, r - 1.5, r + 0.5) for _, c, r in ROADSIDE_PROPS]                   # 길가의 작은 것들
FOOTPRINTS += [(A(140, VISTA_C), A(161, VISTA_C), 82, 85)]       # 울타리 전망: 내려다보는 자리를 나무가 가리지 않게
FOOTPRINTS += [(23, 25, 115, 116)]       # 사당: 앞(남쪽)에 선 나무의 우듬지가 사당을 가렸다(2026-11-22)
FOOTPRINTS += [(38.5, 41.5, 114.5, 117.5)]   # 새 게임의 시작 자리(40, 116): 흩은 덤불이 그 위에 떨어져 시작 자리가 막혔다(2026-11-23)
# 건물에서 m 칸 안쪽이 아닌가(나무의 우듬지가 벽과 문을 가리지 않게). 건물 앞(아래쪽)은 더 넉넉히 비운다.
clear = lambda c, r, m: not any(c0 - m <= c <= c1 + m and r0 - 1 <= r <= r1 + m + 1 for c0, c1, r0, r1 in FOOTPRINTS)
in_village = lambda c, r: 14 <= c <= 84 and 84 <= r <= 126
in_yard = lambda c, r: 352 + ROAD_ADD <= c <= 392 + ROAD_ADD and r <= 14 + YD
DRY_C = X(222)      # 이 칸부터 위쪽은 마른 풀밭
# 처음 지은(400칸) 맵에서 잰 칸 수: 풀밭 전체, 마른 풀밭(DRY_C 너머), 길에서 22칸 안쪽이거나 마을 곁의 밀밭.
_OLD_CELLS = {"grass": 3350, "dry": 1692, "wheat": 4576}
_cells = {"grass": 0, "dry": 0, "wheat": 0}
for _r, _line in enumerate(BASIN_ROWS):
    for _c, _ch in enumerate(_line):
        _t = BLEG[_ch]
        if _t == "grass":
            _cells["grass"] += 1
        elif _t == "drygrass" and _c > DRY_C:
            _cells["dry"] += 1
        elif _t == "wheat" and (near(_c, _r) < 22 or (8 <= _c <= 90 and 78 <= _r)):
            _cells["wheat"] += 1


def dens(kind, old_count):
    """처음 맵에서 old_count 개였던 것을 같은 밀도로(늘어난 칸 수만큼) 늘린다."""
    key = {"bush": "grass"}.get(kind, kind)
    return round(old_count * _cells[key] / float(_OLD_CELLS[key]))


print("basin cells", _cells)
_trees = spaced(scatter(F, BASIN_ROWS, BLEG, "grass", "tree", 140, seed=3, keep=lambda c, r: near(c, r) > 3.4 and not (24 <= c <= 74 and 92 <= r <= 122) and clear(c, r, 3) and not pond_way(c, r) and crown_ok(BASIN_ROWS, BLEG, c, r)))
# 길등·말뚝 둘레 세 칸에는 나무를 두지 않는다(커진 나무의 뿌리에 길등이 꽂힌 것처럼 보였다, 2026-11-21).
_posts = [(o["x"], o["y"]) for o in bo if o["kind"] in ("lamp_lit", "lamp_dark", "signpost", "shrine")] +          [(a["x"], a["y"]) for a in b_actors if a.get("prop") == "lamp_dark"]
_trees = [t for t in _trees if all(((t["x"] - x) ** 2 + (t["y"] - y) ** 2) ** 0.5 >= 3.0 * TILE for x, y in _posts)]
# 기둥 바로 뒤(위쪽 다섯 칸, 좌우 두 칸 반 안)의 나무도 뺀다. 거리가 세 칸을 넘어도 길등 머리가 밑동·뿌리에 겹쳐 보였다(2026-11-22).
_trees = [t for t in _trees if not any(abs(t["x"] - x) < 2.6 * TILE and 0 < t["y"] - y < 5.0 * TILE for x, y in _posts)]
# 울타리·돌담 곁(가로 1.8칸, 세로 1칸 안)의 나무도 뺀다: 뿌리 막힘(네모 150)이 울타리 막힘에 파고들었다(2026-11-23).
_walls = [(o["x"], o["y"]) for o in bo if o["kind"] in ("fence_h", "fence_v", "stone_wall")]
_trees = [t for t in _trees if not any(abs(t["x"] - x) < 1.8 * TILE and abs(t["y"] - y) < 1.0 * TILE for x, y in _walls)]
print("basin trees", len(_trees))
bo += _trees
bo += place_faces(BASIN_ROWS, BLEG, F)

# 흩어 놓는 수는 처음 지은 맵의 밀도를 따른다(SCALE: 길을 늘인 만큼 늘어난 칸 수의 비, 아래에서 잰다).
# 덤불은 나무 뒤(밑동에서 좌우 2.5칸, 뒤로 5칸 — 우듬지에 가려 보이지 않는 막힘이 된다)와 놓인 것 곁(1.5칸)을 피한다(2026-11-23, 충돌 범위 검토).
_tree_xy = [(o["x"], o["y"]) for o in bo if o["kind"] == "tree"]
_keep_set = [(o["x"], o["y"]) for o in bo if o["kind"] in ("cart", "sacks", "barrel", "sheaf", "firewood", "bench", "shelter", "barricade",
                                                          "well", "stall", "shrine", "lamp_lit", "lamp_dark", "signpost",
                                                          "fence_h", "fence_v", "stone_wall")]


def _bush_ok(o, rocks=()):
    if any(abs(o["x"] - x) < 2.5 * TILE and -0.5 * TILE < o["y"] - y < 5.0 * TILE for x, y in _tree_xy):
        return False
    return all(((o["x"] - x) ** 2 + (o["y"] - y) ** 2) ** 0.5 >= 1.5 * TILE for x, y in list(_keep_set) + list(rocks))


# 덤불끼리도 1.3칸 띄운다(네모 막힘 64 가 옆 칸의 덤불과 파고들었다).
bo += spaced([o for o in scatter(F, BASIN_ROWS, BLEG, "grass", "bush", dens("bush", 70), seed=4,
                                 keep=lambda c, r: near(c, r) > 2.6 and clear(c, r, 1) and not pond_way(c, r)) if _bush_ok(o)], gap=1.3)
bo += scatter(F, BASIN_ROWS, BLEG, "grass", "grass_tuft", dens("grass", 520), seed=11)
# 벼랑 옆 칸(동서 이웃이 벼랑)에는 서 있는 것을 두지 않는다: 앞면이 네 칸으로 높아진 뒤 그 옆에 선 바위·덤불이 앞면 뒤로 반쯤 묻혔다(2차 검토 cliff-10).
_beside_cliff = lambda c, r: (c > 0 and BASIN_ROWS[r][c - 1] == "c") or (c + 1 < BW and BASIN_ROWS[r][c + 1] == "c")
bo += scatter(F, BASIN_ROWS, BLEG, BLEG["."], "dry_tuft" if BLEG["."] == "drygrass" else "grass_tuft", dens("dry", 260), seed=12, keep=lambda c, r: c > DRY_C and near(c, r) > 1.8 and not _beside_cliff(c, r))
# 바위는 놓인 것(수레·자루·장작 짐…)에서 두 칸, 서로 한 칸 반 떨어진다(막힘이 파고들던 것을 placement_check 가 잡았다).
_placed = [(o["x"], o["y"]) for o in bo if o["kind"] in ("cart", "sacks", "barrel", "sheaf", "firewood", "bench", "shelter", "barricade")]
bo += spaced([o for o in scatter(F, BASIN_ROWS, BLEG, BLEG["."], "boulder", dens("dry", 60), seed=13,
                                 keep=lambda c, r: c > DRY_C and near(c, r) > 2.6 and clear(c, r, 1) and not _beside_cliff(c, r))
              if all(abs(o["x"] - x) > 2 * TILE or abs(o["y"] - y) > 1.5 * TILE for x, y in _placed)], gap=1.5)
_rocks = [(o["x"], o["y"]) for o in bo if o["kind"] == "boulder"]
bo += spaced([o for o in scatter(F, BASIN_ROWS, BLEG, BLEG["."], "bush_dry" if BLEG["."] == "drygrass" else "bush", dens("dry", 30), seed=14,
                                 keep=lambda c, r: c > DRY_C and near(c, r) > 3.0 and clear(c, r, 1) and not _beside_cliff(c, r)) if _bush_ok(o, _rocks)], gap=1.3)
# 앞마당의 판석 사이에 난 마른 풀(2026-11-23): 버려진 실습터의 넓은 판석은 무늬 한 장이 되풀이되는 것이 보였다(08 문서 9절).
# 판석 틈의 풀포기가 되풀이를 끊고 오래 비워 둔 곳임을 보탠다. 사람이 덜 밟는 가장자리(벼랑·본채 밑, 앞쪽 벼랑 위)에만
# 초록 풀을 조금. 마른 풀포기를 고루 흩으니 잿빛 돌 위의 갈색 덩어리로 보였다.
bo += scatter(F, BASIN_ROWS, BLEG, "flagstone", "grass_tuft", 14, seed=31, margin=6,
              keep=lambda c, r: in_yard(c, r) and abs(c - X(372)) > 2.5 and (r <= YD + 6 or r >= YD + 12))
# 밀 이삭: 길에서 보이는 데까지만(멀리 있는 밭에는 놓지 않는다)
bo += scatter(F, BASIN_ROWS, BLEG, "wheat", "wheat_clump", dens("wheat", 900), seed=23, margin=6,
              keep=lambda c, r: near(c, r) < 22 or (8 <= c <= 90 and 78 <= r))

basin = {
    "id": "basin", "name": "바람골 분지", "background": "", "scale": 1.0, "ambient": "wind",
    "tints": clock_tints() + [                         # 첫 등불을 마치면 시계가 흐른다(M3-1). 그 전은 이야기가 시간을 넘긴다
        tint("first_light", [0.50, 0.52, 0.72], "밤"),   # 비 갠 밤. 저녁보다 어둡게 — 문등이 이 장면의 빛이다
        tint("returning", RAIN, "저녁, 비", rain=True),
        tint("slept", [1.0, 1.0, 1.0], "아침"),
        tint("", [0.86, 0.72, 0.68], "저녁"),       # 해 질 녘: 따뜻하고 어둑하게(예전 0.90·0.84·0.86 은 한낮처럼 보였다, 2026-11-21 자동 진행)
    ],
    "spawns": [dict(name=n, x=at(c, r)[0], y=at(c, r)[1]) for n, (c, r) in {
        "start": (41.5, 116.3), "from_mulmok": (40.9, 124.8), "from_inn": (49, 93.6), "light_view": (47.8, 96.8), "from_hut": (A(200, HUT_C), HUT_FOOT + 1.9), "from_lab": (X(372), 6.4 + YD),
        "cp_village": (72, 104), "cp_road": (X(92), 104), "cp_vista": (A(150, VISTA_C), 92), "cp_lamps": (X(190), 78),
        "cp_dark": (X(244), 66), "cp_mill": (A(296, MILL_C), 52), "cp_fork": (A(346, FORK_C), 46), "cp_climb": (X(357), 34),
        "cp_yard": (X(372), 8.8 + YD),         # 무너진 문의 아치에 걸쳐 서지 않게 안쪽으로(2026-11-22)
    }.items()],
    "exits": [
        door(49, INN_FOOT + 0.36, "inn", "from_door"),
        door(A(200, HUT_C), HUT_FOOT + 0.36, "hut", "from_door"),
        door(X(372), HALL_FOOT + 0.36, "ruin_lab", "from_yard"),
        # 남쪽 길: 물목 나루로 내려간다(M3). 첫 등불을 마칠 때까지는 열지 않는다.
        exit_(F.row_rect(40, 41, 127), "mulmok_road_1", "from_basin", if_="slice_done",
              blocked="남쪽 길은 물목 나루로 내려간다. 바람결의 일을 먼저 마치자."),
    ],
    "rules": [rule("!intro", "intro=1", "W A S D 걷기 · E 말 걸기와 살피기 · Tab 수첩")],
    "zones": [
        # 첫날 저녁에는 마을을 나설 수 없다.
        # 마을의 풀밭(84칸까지) 바로 밖, 길이 지나는 목 전체를 막는다(풀밭으로 돌아 나갈 수 없게).
        zone(85, 96, 87, 112, if_="!slept", block=True,
             notice="날이 저문다. 불 꺼진 길을 밤에 오를 일은 아니다. 오늘은 여관에 묵자."),
        # 물목 나루로 가는 남쪽 길: 첫 등불을 마친 밤에는 나서지 않는다("내일 아침이면 … 길이 열린다").
        zone(38, 122, 43, 127, if_="slice_done&day<2", block=True,
             notice="밤이 깊었다. 물목 나루까지는 반나절 길이다. 여관에서 자고 아침에 나서자."),
        # 막힌 길(수호청).
        zone(X(370), 47, X(376), 53, block=True, notice="\"바람골 안쪽 — 출입 금함. 수호청.\" 나무 울타리가 길을 막고 있다."),
        # 곳의 이름과 되돌아올 자리.
        zone(60, 96, 76, 112, label="바람결", checkpoint="cp_village"),
        zone(60, 96, 76, 112, if_="returning&!first_light&!night_note", set_="night_note=1",
             notice="비가 긋고 날이 저물었다. 여관의 문등은 아직 꺼져 있다."),
        zone(84, 98, round(X(100)), 110, label="방앗간 길 — 밭두렁", checkpoint="cp_road"),
        zone(84, 98, round(X(100)), 110, if_="!combat_tip", set_="combat_tip=1",
             notice="마우스 왼쪽 베기(누르고 있으면 강하게) · 오른쪽 막기 · Space 구르기"),
        zone(A(142, VISTA_C), 86, A(158, VISTA_C), 96, label="방앗간 길 — 울타리 전망", checkpoint="cp_vista"),
        zone(round(X(184)), 72, round(X(200)), 84, label="방앗간 길 — 꺼진 등", checkpoint="cp_lamps"),
        zone(round(X(214)), 70, round(X(230)), 84, if_="!seen_road_b", set_="seen_road_b=1",
             notice="여기서부터 길등이 꺼져 있다. 손끝의 등불이 가늘게 떨린다."),
        zone(round(X(236)), 60, round(X(250)), 72, label="방앗간 길 — 어두운 골짜기", checkpoint="cp_dark"),
        zone(round(X(236)), 60, round(X(250)), 72, if_="!seen_road_dark", set_="seen_road_dark=1",
             notice="길등이 하나도 켜져 있지 않다. 받은 불은 여기서 버티지 못한다."),
        zone(A(292, MILL_C), 48, A(300, MILL_C), 58, label="방앗간", checkpoint="cp_mill"),
        zone(A(296, MILL_C), 34 - MB, A(314, MILL_C), 43 - MB, if_="!seen_mill_back", set_="seen_mill_back=1", label="방앗간 뒤꼍",
             notice="방앗간 뒤꼍. 창 안쪽에서 누군가 내다본다."),
        zone(A(340, FORK_C), 40, A(354, FORK_C), 52, label="방앗간 길 — 갈림길", checkpoint="cp_fork"),
        zone(A(340, FORK_C), 40, A(354, FORK_C), 52, if_="!seen_road_c", set_="seen_road_c=1"),
        zone(A(350, FORK_C), 28, A(364, FORK_C), 38, label="방앗간 길 — 돌계단", checkpoint="cp_climb"),
        zone(A(350, FORK_C), 28, A(364, FORK_C), 38, if_="!seen_climb", set_="seen_climb=1",
             notice="돌계단이 시작된다. 위에서 바람개비가 삐걱이는 소리가 내려온다."),
        # 실습터를 나서면 날이 기울고 비가 온다(세계를 다시 짓는다).
        zone(X(364), 15 + YD, X(380), 22 + YD, if_="knows_ignite&!returning", set_="returning=1", refresh=True,
             notice="실습터를 나서자 날이 기울고, 비가 내리기 시작한다."),
        zone(X(366), 6 + YD, X(378), 12 + YD, label="바람골 실습터 — 앞마당", checkpoint="cp_yard"),
        zone(X(366), 6 + YD, X(378), 12 + YD, if_="!seen_yard", set_="seen_yard=1"),
    ],
    "actors": b_actors,
    "enemies": b_enemies,
    "map_rio": round(X(216)),
    # 수첩 지도 면의 '가 본 곳'(그 칸까지 걸어 봤거나 if 가 서면). 한 줄은 그 자리에서 보고 들은 것에서만 따온다.
    "places": [
        # 수첩의 한 줄에 들어가게 짧게(두 줄로 접히면 아홉 곳이 다 안 보였다).
        {"name": "바람결", "line": "마을. 여관, 사당, 우물.", "col": 0, "if": ""},
        {"name": "밭두렁", "line": "밀밭 사이 흙길. 리오의 그림 자리.", "col": round(X(92)), "if": ""},
        {"name": "울타리 전망", "line": "멀리 물목 나루의 불빛.", "col": A(150, VISTA_C), "if": "saw_vista"},
        {"name": "양치기 오두막", "line": "화덕까지 재 묻은 발자국.", "col": A(200, HUT_C), "if": "saw_hut"},
        {"name": "꺼진 등", "line": "여기서부터 길등이 꺼져 있다.", "col": round(X(216)), "if": "seen_road_b"},
        {"name": "어두운 골짜기", "line": "켜진 길등이 하나도 없다.", "col": round(X(240)), "if": "seen_road_dark"},
        {"name": "방앗간", "line": "방앗간지기 곤.", "col": A(296, MILL_C), "if": "heard_gon"},
        {"name": "갈림길 쉼터", "line": "오른쪽 길은 수호청이 막았다.", "col": A(340, FORK_C), "if": "seen_road_c"},
        {"name": "바람골 실습터", "line": "앞마당, 실습실, 온실.", "col": round(X(364)), "if": "seen_yard"},
    ],          # 리오의 지도는 받은 불이 닿는 데(켜진 마지막 등과 꺼진 첫 등 사이)까지만 그렸다
}
tile_area(basin, BASIN_ROWS, BLEG, bo)
