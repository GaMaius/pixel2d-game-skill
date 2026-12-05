"""실내 방: 바닥과 벽은 타일, 그 안의 것은 전부 떼어 낸 물건이다(배경 그림에 그려 넣지 않는다).
물건마다 제 네모난 막힘이 있고(data/tiles.json 의 box), 살필 것은 제 물건(prop)까지의 거리로 손이 닿는지 본다.
방은 위쪽 벽 네 줄(벽의 얼굴) + 바닥 + 아래쪽 문턱 한 칸으로 짓는다. 방 밖은 어둠(void)이다.

    frame = room(area, catalog, size, box, door_cols, floor, wall)   # 방을 짓고 그 방의 좌표 틀을 돌려준다
    furnish(area, frame, place, objects, spawns)                     # 사람·살필 것의 자리와 물건, 들머리
"""
from .tilemap import TILE, Frame, Grid, put, tile_area

FIRE = {"prop": "brazier_cold", "prop_lit": "brazier_small", "prop_big": "brazier_big"}     # 불 붙일 화로의 세 모습


def room(area, catalog, size, box, door_cols, floor, wall):
    """방의 바닥 격자를 짓는다. box = (왼쪽 칸, 오른쪽 칸, 바닥 첫 줄, 바닥 끝 줄)."""
    w, h = size
    c0, c1, r0, r1 = box
    g = Grid(w, h, "x")
    g.rect("W", c0, r0 - 4, c1, r0 - 1)                    # 뒷벽 네 줄(128점): 사람 키(85점)의 1.5배. 세 줄이면 사람과 키가 같았다
    g.rect("_", c0, r0, c1, r1)
    g.rect("_", door_cols[0], r1 + 1, door_cols[1], r1 + 1)
    rows = g.rows()
    frame = Frame(len(rows))
    area["_rows"] = rows
    area["_leg"] = {"x": "void", "W": wall, "_": floor}
    area["_ring"] = wall_ring(frame, catalog, c0, c1, r0 - 4, r0, r1, door_cols, "wood" if wall == "wall_timber" else "stone")
    area["scale"] = 1.0
    return frame


def wall_ring(frame, catalog, c0, c1, r_top, r0, r1, door_cols, kind):
    """방 둘레의 벽 윗면과 그늘(2026-11-23). 전에는 뒷벽의 얼굴만 있어 방이 어둠 속에 뜬 판자처럼 보였다.
    위에서 내려다본 옆벽·아랫벽·뒷벽의 윗면을 방 바깥(어둠 칸)에 두르고, 아랫벽은 문턱 자리를 비운 뒤 문턱 양옆에 문설주를 세운다.
    빛이 왼쪽 위에서 오므로 뒷벽 밑과 왼쪽 벽 곁의 바닥에 그늘 띠를 깐다. 모두 땅에 깔린 것(flat)이라 사람·물건이 늘 위에 온다.
    좌표는 점(맵의 위에서 아래로)으로 셈하고 화면 픽셀로 옮긴다."""
    meta = catalog.props
    if f"cap_{kind}_h0" not in meta:
        return []
    W = meta[f"cap_{kind}_h0"]["h"]
    S = meta["cap_shade_h"]["h"]
    H = frame.map_h * TILE
    objs = []

    def piece(name, x_left, y_top, w, h):           # 왼쪽 위 모서리(점) → 밑변 가운데(화면 픽셀)
        if y_top >= 0:
            objs.append(put(name, (x_left + w / 2.0) * 2, H - (y_top + h) * 2))

    top, bot = r_top * 32 - W, (r1 + 1) * 32
    left, right = c0 * 32 - W, (c1 + 1) * 32
    for c in range(c0, c1 + 1):
        piece(f"cap_{kind}_h{c % 2}", c * 32, top, 32, W)
        if not door_cols[0] <= c <= door_cols[1]:
            piece(f"cap_{kind}_h{c % 2}", c * 32, bot, 32, W)
        piece("cap_shade_h", c * 32, r0 * 32, 32, S)
    for r in range(r_top, r1 + 1):
        piece(f"cap_{kind}_v{r % 2}", left, r * 32, W, 32)
        piece(f"cap_{kind}_v{r % 2}", right, r * 32, W, 32)
    for r in range(r0, r1 + 1):
        piece("cap_shade_v", c0 * 32, r * 32, S, 32)
    for x in (left, right):
        piece(f"cap_{kind}_c", x, top, W, W)
        piece(f"cap_{kind}_c", x, bot, W, W)
    for x in (door_cols[0] * 32 - W, (door_cols[1] + 1) * 32):          # 문설주: 아랫벽에서 문턱 칸의 아래 끝까지
        piece(f"cap_{kind}_v0", x, bot, W, 32)
    return objs


def furnish(area, frame, place, objects, spawns):
    """사람·살필 것에 자리와 제 물건을 주고, 나머지 물건을 놓는다. place = {id: (칸, 줄[, 덮어쓸 값])}."""
    at = frame.at
    for a in area["actors"]:
        assert a["id"] in place, ("자리를 주지 않은 것", area["id"], a["id"])
        v = place[a["id"]]
        a["x"], a["y"] = at(v[0], v[1])
        a["radius"] = 26 if a.get("sprite") else 0
        a.pop("ox", None), a.pop("oy", None)
        if a.get("ignite"):
            a["painted"] = True
        if len(v) > 2:
            a.update(v[2])
    area["spawns"] = [dict(name=n, x=at(c, r)[0], y=at(c, r)[1]) for n, (c, r) in spawns.items()]
    rows, leg, ring = area.pop("_rows"), area.pop("_leg"), area.pop("_ring")
    tile_area(area, rows, leg, [put(k, *at(c, r), flip=f) for k, c, r, f in objects] + ring)
