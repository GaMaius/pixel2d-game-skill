"""타일 맵. 맵을 그림 한 장으로 뽑지 않는다: 바닥은 지형 타일(글자 한 칸 = 64픽셀 한 칸)로 깔고,
그 위의 것(등·울타리·바위·나무·풀)은 배치물 에셋을 하나씩 놓는다. 재료 목록은 data/tiles.json(tools/tiles/build_tiles.py).
사람·살필 것(actors)은 "무엇을 할 수 있나"만 맡고, 보이는 모습은 배치물이 맡는다.

칸 좌표: (열, 줄), 줄 0 이 맵의 맨 위. 맵 좌표: 화면 픽셀 단위, 맵의 왼쪽 아래가 원점이고 y 는 위로 간다.
둘 사이는 맵마다 Frame(줄 수)으로 옮긴다(예전에는 전역 MAP_H 를 맵마다 바꿔 끼웠다)."""
import hashlib
import math
import random

TILE = 64
BODY_PAD = 30        # 주인공 몸 반지름(FighterState.Radius): 걷는 줄 토막의 옆 끝을 이만큼 줄인다
# 걸을 수 있는 지형
WALKABLE = {"dirt", "grass", "cobble", "drygrass", "flagstone", "woodfloor", "darkfloor", "sand"}
# 나무의 우듬지(186점 = 5.8칸 높이, 4칸 너비)가 길·돌바닥·물·벽을 덮지 않게, 나무끼리 한 덩어리로 뭉치지 않게.
# (2026-11-19: 나무를 사람 키에 맞춰 키우자 예전 간격으로는 수관이 겹치고 흙길을 덮었다.)
CROWN_UP, CROWN_HALF, TREE_GAP = 6, 2, 4.6       # 칸


def put(kind, x, y, flip=False, if_=""):
    """배치물 하나."""
    return {"kind": kind, "x": round(x), "y": round(y), "flip": flip, "if": if_}


class Frame:
    """한 맵(줄 수 map_h)의 칸 좌표 ↔ 맵 좌표."""

    def __init__(self, map_h):
        self.map_h = map_h

    def cell(self, col, row, dx=0, dy=0):
        """칸의 가운데(맵 좌표). 정수 칸이면 정수로 돌려준다."""
        return col * TILE + TILE // 2 + dx, self.map_h * TILE - (row * TILE + TILE // 2) + dy

    def at(self, c, r, dx=0, dy=0):
        """칸 좌표(소수 가능) → 맵 좌표(반올림)."""
        return round(c * TILE + TILE / 2 + dx), round(self.map_h * TILE - (r * TILE + TILE / 2) + dy)

    def y_line(self, r):
        """줄 r 의 위쪽 금(맵 좌표 y)."""
        return self.map_h * TILE - r * TILE

    def rect(self, c0, r0, c1, r1):
        """칸 c0..c1, 줄 r0..r1 을 덮는 네모(맵 좌표)."""
        x0, y1 = c0 * TILE, self.map_h * TILE - r0 * TILE
        x1, y0 = (c1 + 1) * TILE, self.map_h * TILE - (r1 + 1) * TILE
        return {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}

    def zone(self, c0, r0, c1, r1, if_="", set_="", notice="", label="", block=False, checkpoint="", refresh=False):
        """들어서면 일이 일어나는 자리(이름·되돌아올 자리·알림·막힘)."""
        return {"rect": self.rect(c0, r0, c1, r1), "if": if_, "set": set_, "notice": notice,
                "label": label, "block": block, "checkpoint": checkpoint, "refresh": refresh}

    def door_rect(self, c, r):
        """문 앞 한 칸 반 너비의 출구 네모."""
        x, y = self.at(c, r)
        return {"x": x - 44, "y": y - 20, "w": 88, "h": 40}

    def row_rect(self, c0, c1, r, top=False):
        """r 줄의 c0~c1 칸: 아래쪽 문턱(아래 6할)이나 위쪽 문 앞(위 4할)의 출구 자리."""
        y_top = self.map_h * TILE - r * TILE
        if top:
            return {"x": c0 * TILE, "y": y_top - TILE * 0.4, "w": (c1 - c0 + 1) * TILE, "h": TILE * 0.4}
        return {"x": c0 * TILE, "y": y_top - TILE, "w": (c1 - c0 + 1) * TILE, "h": TILE * 0.6}


def tile_area(area, rows, legend, objects):
    """지역을 타일 맵으로 바꾼다. 걸을 수 있는 곳은 지형에서 나온다(줄마다 이어진 칸을 사각형 하나로)."""
    assert all(len(r) == len(rows[0]) for r in rows), area["id"]
    area["background"] = ""
    area["map"] = {"rows": rows, "legend": [{"ch": k, "terrain": v} for k, v in legend.items()]}
    area["objects"] = objects
    walk = []
    for r, line in enumerate(rows):
        c = 0
        while c < len(line):
            if legend[line[c]] in WALKABLE:
                c0 = c
                while c < len(line) and legend[line[c]] in WALKABLE:
                    c += 1
                # 줄 토막의 양 끝 이웃이 걷지 못하는 칸이면 그 끝을 몸 반지름(30)만큼 안으로 줄인다(2026-11-23, 절벽 검토 cliff-1).
                # 걷기 검사는 발 중심점 하나만 보므로, 줄이지 않으면 몸 절반이 벼랑·벽 칸 위로 들어가 앞면 뒤로 사라지거나 돌 윗면에
                # 얹혀 보였다. 남북은 그대로: 남쪽 면 앞에서는 사람이 앞에 그려지고, 북쪽 변에서는 그림이 발보다 북쪽으로 솟는다.
                lpad = BODY_PAD if c0 > 0 else 0
                rpad = BODY_PAD if c < len(line) else 0
                walk.append({"x": c0 * TILE + lpad, "y": len(rows) * TILE - (r + 1) * TILE, "w": (c - c0) * TILE - lpad - rpad, "h": TILE})
            else:
                c += 1
    area["walk"] = walk


class Grid:
    """글자 격자를 붓질하듯 채운다: 사각형, 타원, 굵은 길."""

    def __init__(self, w, h, fill):
        self.w, self.h = w, h
        self.g = [[fill] * w for _ in range(h)]

    def rect(self, ch, c0, r0, c1, r1):
        for r in range(max(0, r0), min(self.h, r1 + 1)):
            for c in range(max(0, c0), min(self.w, c1 + 1)):
                self.g[r][c] = ch

    def ellipse(self, ch, cc, cr, rc, rr):
        for r in range(self.h):
            for c in range(self.w):
                if ((c - cc) / rc) ** 2 + ((r - cr) / rr) ** 2 <= 1.0:
                    self.g[r][c] = ch

    def blob(self, ch, cc, cr, rc, rr, seed, wobble=0.22, only=None):
        """둘레가 울퉁불퉁한 타원(밭 뙈기·풀밭·물웅덩이). 반지름이 각도에 따라 ±wobble 만큼 출렁인다(씨앗이 같으면 같은 모양).
        자로 잰 네모 밭은 '직사각형으로 딱딱 끊어진다'(사용자, 2026-11-23). only: 이 글자 위에만 칠한다."""
        rng = random.Random(f"blob:{seed}")
        waves = [(k, rng.uniform(0, 2 * math.pi), wobble / k ** 0.8) for k in (2, 3, 5, 7)]
        norm = sum(a for _, _, a in waves) / wobble
        for r in range(max(0, int(cr - rr * 1.4)), min(self.h, int(cr + rr * 1.4) + 1)):
            for c in range(max(0, int(cc - rc * 1.4)), min(self.w, int(cc + rc * 1.4) + 1)):
                dx, dy = (c - cc) / rc, (r - cr) / rr
                th = math.atan2(dy, dx)
                edge = 1.0 + sum(a * math.sin(k * th + ph) for k, ph, a in waves) / norm
                if dx * dx + dy * dy <= edge * edge and (only is None or self.g[r][c] in only):
                    self.g[r][c] = ch

    def path(self, ch, points, half):
        """꺾은선을 따라 굵기 half(칸) 의 길을 낸다."""
        for r in range(self.h):
            for c in range(self.w):
                if dist_to_path(c, r, points) <= half:
                    self.g[r][c] = ch

    def rows(self):
        return ["".join(line) for line in self.g]


def smooth(points, rounds=2):
    """꺾은선의 모서리를 깎아 둥글게(차이킨). 끝점은 그대로. 자로 그은 길의 꺾임을 굽이로 만든다."""
    pts = list(points)
    for _ in range(rounds):
        out = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        out.append(pts[-1])
        pts = out
    return pts


def dist_to_path(c, r, points):
    best = 1e9
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((c - x0) * dx + (r - y0) * dy) / float(dx * dx + dy * dy)))
        best = min(best, ((c - x0 - dx * t) ** 2 + (r - y0 - dy * t) ** 2) ** 0.5)
    return best


def near_any(c, r, paths):
    return min(dist_to_path(c, r, pts) for pts in paths)


def along(points, step, side):
    """꺾은선을 따라 step 칸마다, 진행 방향의 왼쪽(side<0)·오른쪽(side>0)으로 |side| 칸 떨어진 자리들."""
    out, carry = [], 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        d = carry
        while d < length:
            out.append((x0 + ux * d - uy * side, y0 + uy * d + ux * side))
            d += step
        carry = d - length
    return out


def scatter(frame, rows, legend, terrain, kind, count, seed, margin=14, keep=None):
    """지형이 terrain 인 칸에 kind 를 count 개 흩어 놓는다(씨앗이 같으면 늘 같은 자리). keep(c, r) 가 거짓인 칸은 뺀다."""
    # 칸마다 (씨앗, 칸) 의 해시로 순위를 매겨 앞의 count 칸을 고른다(2026-11-23). 예전에는 random.sample 로 골라, 땅 글자가
    # 한 칸만 바뀌어도 분지 전체의 나무·풀포기·밀 이삭이 다시 뽑혔다(벼랑 가장자리를 고르자 밀밭 그림까지 바뀌었다).
    # 이제 바뀐 칸 둘레만 달라진다.
    cells = [(c, r) for r, line in enumerate(rows) for c, ch in enumerate(line)
             if legend[ch] == terrain and (keep is None or keep(c, r))]

    def key(cr):
        return hashlib.md5(f"{seed}:{kind}:{cr[0]}:{cr[1]}".encode()).digest()

    out = []
    for c, r in sorted(cells, key=key)[:min(count, len(cells))]:
        rng = random.Random(key((c, r)))
        x, y = frame.cell(c, r, rng.randint(-TILE // 2 + margin, TILE // 2 - margin), rng.randint(-TILE // 2 + margin, TILE // 2 - margin))
        out.append(put(kind, x, y, flip=rng.random() < 0.5))
    return out


def crown_ok(rows, legend, c, r, ground=("grass", "wheat", "drygrass")):
    """밑동 (c, r) 에 선 나무의 우듬지 아래(위로 CROWN_UP 줄, 좌우 CROWN_HALF 칸)가 모두 풀·밀밭인가."""
    for rr in range(max(0, r - CROWN_UP), r + 1):
        for cc in range(c - CROWN_HALF, c + CROWN_HALF + 1):
            if 0 <= rr < len(rows) and 0 <= cc < len(rows[0]) and legend[rows[rr][cc]] not in ground:
                return False
    return True


def spaced(objs, gap=TREE_GAP):
    """앞의 것부터 두고, 이미 둔 것과 gap 칸보다 가까운 것은 뺀다."""
    kept = []
    for o in objs:
        if all(((o["x"] - k["x"]) ** 2 + (o["y"] - k["y"]) ** 2) ** 0.5 >= gap * TILE for k in kept):
            kept.append(o)
    return kept
