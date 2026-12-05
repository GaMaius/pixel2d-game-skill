"""벼랑. 이 게임의 벼랑(cliff)은 늘 '높은 땅'이다: 벼랑 칸이 걷는 땅 바로 위(북쪽)에 있으면 그 아랫변을 따라 앞면(벽)을 세운다.
땅의 남쪽 끝에서 아래로 떨어지는 낭떠러지 면은 그리지 않는다(docs/08-art-rules.md 4절 10).

    tidy_cliffs   가장자리 고르기: 이빨 깎기, 홈·주머니 메우기, 대각선 계단 고르기, 외톨이 턱 메우기, 얇은 띠 허물기
    place_faces   앞면 조각(끝 조각 포함)과 어깨(cliff_ramp)를 놓는다

앞면은 금 위 네 칸(128점 = 사람의 1.5배)이라 벼랑이 네 칸보다 얇으면 앞면을 세우지 않고, 토막은 세 칸 이상이 되게 고른다.
(2026-11-23, 사용자 지적: 절벽과 겹쳐 보임·절벽이 낮음·직사각형으로 끊어짐 → 절벽 검토 cliff-3·5·7·8·9·11·12)
"""
import io
import json
import os
import sys

from .catalog import PROPS_DIR, ROOT, TILES_PATH, load
from .tilemap import TILE, put


def tidy_cliffs(g, legend, footprints, places):
    """벼랑 가장자리를 고른다(남쪽을 향한 가장자리만). 바뀐 칸 수를 종류별로 돌려준다.
    footprints: 건물 그림 밑(건드리지 않는다), places: 사람·살필 것의 칸 자리(메우지 않는다)."""
    _GROUND_CH = {ch for ch, t in legend.items() if t in ("drygrass", "wheat", "grass", "dirt", "flagstone", "cobble")}
    _PATH_CH = {ch for ch, t in legend.items() if t in ("dirt", "flagstone", "cobble")}
    _FLAT_CH = {ch for ch, t in legend.items() if t in ("flagstone", "cobble")}

    def _in_foot(c, r):
        return any(c0 - 1 <= c <= c1 + 1 and r0 - 1 <= r <= r1 + 1 for c0, c1, r0, r1 in footprints)

    def _near_place(c, r):
        return any(abs(c - pc) < 1.6 and abs(r - pr) < 1.6 for pc, pr in places.values())

    H, W = len(g), len(g[0])
    cl = lambda c, r: 0 <= r < H and 0 <= c < W and g[r][c] == "c"
    gr = lambda c, r: 0 <= r < H and 0 <= c < W and g[r][c] in _GROUND_CH
    changed = {"teeth": 0, "notch": 0, "thin": 0}
    # ① 이빨
    for r in range(H - 2, 0, -1):
        c = 0
        while c < W:
            if not cl(c, r):
                c += 1
                continue
            c0 = c
            while cl(c, r):
                c += 1
            c1 = c - 1
            if c1 - c0 > 1 or not all(gr(x, r + 1) for x in range(c0, c1 + 1)) or any(_in_foot(x, r) for x in range(c0, c1 + 1)):
                continue
            for d in (1, 2):
                rows_ok = all(all(cl(x, r - k) for x in range(c0, c1 + 1)) and gr(c0 - 1, r - k) and gr(c1 + 1, r - k) for k in range(d))
                if not rows_ok:
                    break
                if cl(c0 - 1, r - d) and cl(c1 + 1, r - d):
                    for k in range(d):
                        for x in range(c0, c1 + 1):
                            g[r - k][x] = g[r + 1][x]
                            changed["teeth"] += 1
                    break
    # ② 홈
    for _ in range(3):
        for r in range(1, H - 1):
            c = 0
            while c < W:
                if not gr(c, r):
                    c += 1
                    continue
                c0 = c
                while gr(c, r):
                    c += 1
                c1 = c - 1
                if c1 - c0 > 1 or not (cl(c0 - 1, r) and cl(c1 + 1, r)) or not all(cl(x, r - 1) for x in range(c0, c1 + 1)):
                    continue
                if any(g[r][x] in _PATH_CH or _in_foot(x, r) or _near_place(x, r) for x in range(c0, c1 + 1)):
                    continue
                for x in range(c0, c1 + 1):
                    g[r][x] = "c"
                    changed["notch"] += 1
    # ②b 주머니: 위(북쪽)만 열린 한 칸 폭의 땅(양옆과 아래가 벼랑) → 메운다(2차 검토 cliff-11, 몸 반지름을 빼면 4 만 남는 칸).
    for _ in range(3):
        for r in range(1, H - 1):
            for c in range(1, W - 1):
                if gr(c, r) and cl(c - 1, r) and cl(c + 1, r) and cl(c, r + 1) and g[r][c] not in _PATH_CH                         and not _in_foot(c, r) and not _near_place(c, r):
                    g[r][c] = "c"
                    changed["notch"] += 1
    # ④ 계단(2차 검토 cliff-7): 남쪽 면의 아랫줄이 열마다 한두 줄씩 꺾이는 대각선 벼랑은, 앞면이 네 칸으로 높아진 뒤 한두 칸 폭의
    # 돌기둥이 줄지어 선 울타리처럼 보였다. 짧은 토막(두 칸 이하)이 이어지는 구간을 여섯 열씩 묶어, 묶음 안의 가장 북쪽 아랫줄까지
    # 벼랑을 깎는다(아래 땅으로). 깎기만 하므로 길은 막히지 않는다. 깎은 뒤에도 벼랑이 네 칸은 남는 열만 깎는다.
    def bottoms():
        out = {}
        for r in range(H - 1):
            for c in range(W):
                if cl(c, r) and gr(c, r + 1):
                    out.setdefault(c, []).append(r)
        return out

    bot = bottoms()
    seen = set()
    chains = []
    for c0 in sorted(bot):
        for r0 in bot[c0]:
            if (c0, r0) in seen:
                continue
            chain, c, r = [], c0, r0
            while True:
                chain.append((c, r))
                seen.add((c, r))
                nxt = [rr for rr in bot.get(c + 1, []) if abs(rr - r) <= 2 and (c + 1, rr) not in seen]
                if not nxt:
                    break
                c, r = c + 1, min(nxt, key=lambda rr: abs(rr - r))
            chains.append(chain)
    for chain in chains:
        runs = []                                   # 같은 줄로 이어진 토막들 [(시작 위치, 길이)]
        i = 0
        while i < len(chain):
            j = i
            while j + 1 < len(chain) and chain[j + 1][1] == chain[i][1]:
                j += 1
            runs.append((i, j - i + 1))
            i = j + 1
        k = 0
        while k < len(runs):
            if runs[k][1] > 2:
                k += 1
                continue
            m = k
            while m + 1 < len(runs) and runs[m + 1][1] <= 2:
                m += 1
            a0, a1 = runs[k][0], runs[m][0] + runs[m][1]           # 짧은 토막이 이어진 구간 chain[a0:a1]
            if a1 - a0 >= 3:
                for gs in range(a0, a1, 6):
                    grp = chain[gs:min(gs + 6, a1)]
                    top = min(r for _, r in grp)
                    for c, r in grp:
                        if r == top:
                            continue
                        thick = 0
                        while cl(c, r - thick):
                            thick += 1
                        if thick - (r - top) < 4 or any(_in_foot(c, rr) for rr in range(top + 1, r + 1)):
                            continue
                        fill = g[r + 1][c]
                        for rr in range(top + 1, r + 1):
                            g[rr][c] = fill
                            changed["stairs"] = changed.get("stairs", 0) + 1
            k = m + 1
    # ⑤ 외톨이 짧은 토막(2차 검토 cliff-9): 두 칸 이하의 앞면 토막인데 한쪽 이웃 열의 아랫줄이 세 줄 넘게 더 남쪽이면(곧은 옆 변의
    # 꼭대기에 붙은 턱), 그 이웃의 아랫줄까지 땅을 벼랑으로 메워 옆 변을 곧게 한다. 메울 칸이 길·판석·건물 밑·사람 자리면 두지 않는다.
    bot = bottoms()
    for c in sorted(bot):
        for r in bot[c]:
            run = [c]
            while run[-1] + 1 in bot and r in bot[run[-1] + 1]:
                run.append(run[-1] + 1)
            if c - 1 in bot and r in bot[c - 1]:
                continue                            # 토막의 왼쪽 끝에서만 본다
            if len(run) > 2:
                continue
            for side in (run[0] - 1, run[-1] + 1):
                deep = [rr for rr in bot.get(side, []) if r + 2 < rr <= r + 16 and all(cl(side, x) for x in range(r, rr + 1))]
                if not deep:
                    continue
                rr = min(deep)
                cells = [(x, y) for x in run for y in range(r + 1, rr + 1)]
                if all(g[y][x] == "c" or (gr(x, y) and g[y][x] not in _PATH_CH and not _in_foot(x, y) and not _near_place(x, y)) for x, y in cells):
                    for x, y in cells:
                        g[y][x] = "c"
                        changed["lone"] = changed.get("lone", 0) + 1
                    break
    # ③ 얇은 띠
    for r in range(H - 1):
        for c in range(W):
            if cl(c, r) and gr(c, r + 1) and not _in_foot(c, r):
                n = 0
                while cl(c, r - n):
                    n += 1
                # 위가 판석·돌바닥이면 앞마당·광장의 가장자리 담이다: 허물면 문을 거치지 않는 들머리가 열리므로 둔다.
                # 위가 풀·흙이면 이미 이어진 땅 사이의 자투리라 허문다.
                if n < 4 and not (gr(c, r - n) and g[r - n][c] in _FLAT_CH) and not any(_in_foot(c, r - k) for k in range(n)):
                    for k in range(n):
                        g[r - k][c] = g[r + 1][c]
                        changed["thin"] += 1
    return changed


def place_faces(rows, legend, frame):
    """앞면 조각과 어깨를 놓을 배치물 목록을 돌려준다(줄을 위에서 아래로, 칸을 왼쪽에서 오른쪽으로).
    어깨 그림은 그 자리에서 만들어 assets/props 와 data/tiles.json 에 덧붙인다(tools/tiles/cliff_ramp.py)."""
    # 벼랑 앞면(2026-11-22): 벼랑이 걸을 수 있는 땅(마른 풀·밀밭·풀밭·흙·판석) 바로 위에 있으면, 그 아랫변을 따라 칸마다
    # 앞면 조각(cliff_face_<칸 번호 % 조각 수>)을 세운다. 카메라는 북쪽을 보므로 남쪽을 향한 낯만 보인다. 건물(지붕·벽) 위는 뺀다.
    # 조각은 벼랑 칸(걸을 수 없는 곳) 위에 그려지므로 걷는 곳은 그대로다.
    BH, BW = len(rows), len(rows[0])
    BASIN_ROWS, BLEG, MAP_H = rows, legend, frame.map_h
    objs = []
    _faces = [p for p in load()["props"] if p["id"].startswith("cliff_face_") and p["id"][len("cliff_face_"):].isdigit()]
    if _faces:
        _below_ok = {"drygrass", "wheat", "grass", "dirt", "flagstone", "cobble"}

        def _cliff_run(c, r, step):
            n = 0
            while 0 <= r < BH and BLEG[BASIN_ROWS[r][c]] == "cliff":
                n, r = n + 1, r + step
            return n

        _face_at = {}
        for _r in range(BH - 1):
            for _c in range(BW):
                top, low = BLEG[BASIN_ROWS[_r][_c]], BLEG[BASIN_ROWS[_r + 1][_c]]
                y = MAP_H * TILE - (_r + 1) * TILE                 # 두 칸 사이의 금
                # 벽: 벼랑이 땅 위에 있다. 금에 밑동을 두고 위로 솟는다(앞면이 금 위 네 칸이라 벼랑이 네 칸은 두꺼워야 그 뒤로 비어 보이지 않는다).
                # 밑동은 금보다 한 점(2) 북쪽: 그리기 순서만 낮춰 금에 붙어 선 사람이 반올림 동점에서 벽 뒤로 사라지지 않게(그림 자리는 sink 로 그대로).
                # 옆 칸이 벼랑이 아니면(앞면 토막의 끝이 걷는 땅으로 드러나면) 끝 조각을 쓴다(2026-11-23, 절벽 검토).
                if top == "cliff" and low in _below_ok and _cliff_run(_c, _r, -1) >= 4:
                    # 옆 열이 벼랑이어도 그 앞면이 더 남쪽(아랫줄이 더 아래)이면 이 앞면의 위쪽 옆이 돌무늬 위로 드러난다(2차 검토 cliff-8).
                    _l = _c > 0 and (BLEG[BASIN_ROWS[_r][_c - 1]] != "cliff" or BLEG[BASIN_ROWS[_r + 1][_c - 1]] == "cliff")
                    _rr = _c + 1 < BW and (BLEG[BASIN_ROWS[_r][_c + 1]] != "cliff" or BLEG[BASIN_ROWS[_r + 1][_c + 1]] == "cliff")
                    _tag = "lr_" if _l and _rr else "l_" if _l else "r_" if _rr else ""
                    _face_at[(_c, _r)] = put(f"cliff_face_{_tag}{_c % len(_faces)}", _c * TILE + TILE // 2, y + 2)
                    objs.append(_face_at[(_c, _r)])
                # 낭떠러지 면(땅이 벼랑 위에 있을 때 아래로 내린 면)은 놓지 않는다(2026-11-23, 사용자 지적: "아래쪽에는 구도상 절벽이
                # 보이면 안 되는데 보인다"). 이 맵의 벼랑(cliff)은 벽 면을 세우는 '높은 땅'이다. 같은 벼랑을 땅의 남쪽에서는 '낮은 땅'으로
                # 그리면, 앞마당 아래처럼 위로는 벽이 솟고 아래로는 낭떠러지가 떨어지는 앞뒤가 안 맞는 그림이 된다. 높은 땅의 북쪽 끝은
                # 카메라(북쪽을 본다)에 등을 돌린 면이라 보이지 않는다.
        # 어깨(3차 검토 cliff-12, tools/tiles/cliff_ramp.py): 단으로 고른 대각선 벼랑은 앞면이 네 칸 높이라 단마다 떨어진 상자로 보였다.
        # 한 토막의 끝 쪽 이웃 열에 1~4줄 위(북쪽)의 앞면이 있으면, 그 끝 세 칸(토막이 짧으면 토막 전체)의 윗변을 이웃 앞면 꼭대기까지
        # 비스듬히 끌어올린다. 끌어올린 만큼 벼랑이 두꺼운 열에서만(얇으면 어깨가 북쪽 땅 위로 솟는다).
        if os.path.join(ROOT, "tools", "tiles") not in sys.path:
            sys.path.insert(0, os.path.join(ROOT, "tools", "tiles"))
        import cliff_ramp
        # 어깨는 여러 지역이 함께 쓰는 재료다(첫 등불·솔재 고갯길…). 여기서 지우지 않고 없는 것만 더한다(cliff_ramp.ensure).
        # 예전에는 부를 때마다 모든 어깨를 지우고 다시 만들어, 둘째 지역을 지으면 첫째 지역의 어깨 그림이 사라졌다(2026-11-23 M3-6).
        # 묵은 어깨는 만들기 차례의 처음(build_tiles)이 배치물 그림과 tiles.json 을 새로 쓸 때 함께 사라진다.
        _cat = load()
        _props_dir = PROPS_DIR
        _lift = {}
        for (_c0, _r) in sorted(_face_at):
            if (_c0 - 1, _r) in _face_at:
                continue
            _b = _c0
            while (_b + 1, _r) in _face_at:
                _b += 1
            _n = min(_b - _c0 + 1, 3)
            for _side in ("R", "L"):
                _nb = _b + 1 if _side == "R" else _c0 - 1
                _up = next((rr for rr in range(_r - 1, _r - 5, -1) if (_nb, rr) in _face_at), None)
                if _up is None:
                    continue
                _d = _r - _up
                _cols = list(range(_b - _n + 1, _b + 1)) if _side == "R" else list(range(_c0, _c0 + _n))
                if any(_cliff_run(x, _r, -1) < 4 + _d for x in _cols):
                    continue
                _E = 32.0 * _d
                for _j, x in enumerate(_cols):
                    el, er = (_E * _j / _n, _E * (_j + 1) / _n) if _side == "R" else (_E * (_n - _j) / _n, _E * (_n - _j - 1) / _n)
                    cur = _lift.setdefault((x, _r), [0.0, 0.0])
                    cur[0], cur[1] = max(cur[0], el), max(cur[1], er)
        for (x, _r), (el, er) in sorted(_lift.items()):
            _face_at[(x, _r)]["kind"] = cliff_ramp.ensure(_props_dir, _cat["props"], _face_at[(x, _r)]["kind"], el, er)
        io.open(TILES_PATH, "w", encoding="utf-8", newline=chr(10)).write(json.dumps(_cat, ensure_ascii=False, indent=1) + chr(10))
        print("cliff faces", len(_face_at), "ramps", len(_lift), "kinds", len({p["id"] for p in _cat["props"] if p["id"].startswith("cliff_ramp_")}))
    return objs


def fill_lone_faces(g, legend, places, reach=12):
    """이웃 낯이 없는 한두 칸 앞면 토막(둘러보기 사진에서 돌기둥처럼 선다)을 메운다 — 맵이 골라 부른다(2026-11-24, 바람골 안쪽).
    토막의 열을 아래로, 다시 벼랑이 되거나(한 칸 폭의 홈) 맵 끝에 닿을 때까지(reach 줄 안) 벼랑으로 메운다. 길·사람 자리는 메우지 않는다.
    tidy_cliffs 의 ⑤ 를 넓히면 큰 산 맵(솔재 고갯길)에서 번져 천 칸을 메웠다 — 그래서 공용 단계에 넣지 않고 따로 둔다."""
    path = {ch for ch, t in legend.items() if t in ("dirt", "flagstone", "cobble")}
    ground = {ch for ch, t in legend.items() if t in ("drygrass", "wheat", "grass", "dirt", "flagstone", "cobble")}
    H, W = len(g), len(g[0])
    cl = lambda c, r: 0 <= r < H and 0 <= c < W and g[r][c] == "c"
    face = lambda c, r: r + 1 < H and cl(c, r) and 0 <= c < W and g[r + 1][c] in ground
    near = lambda c, r: any(abs(c - pc) < 1.6 and abs(r - pr) < 1.6 for pc, pr in places.values())
    filled = 0
    for r in range(H - 1):
        c = 0
        while c < W:
            if not face(c, r):
                c += 1
                continue
            s = c
            while c < W and face(c, r):
                c += 1
            run = range(s, c)
            if len(run) > 2 or any(face(s - 1, rr) or face(c, rr) for rr in range(r - 4, r + 5)):
                continue
            end = next((y for y in range(r + 1, min(H, r + reach + 1)) if all(cl(x, y) for x in run)), None)
            end = (end - 1) if end is not None else (H - 1 if H - 1 <= r + reach else None)
            if end is None:
                continue
            cells = [(x, y) for x in run for y in range(r + 1, end + 1)]
            if all(g[y][x] == "c" or (g[y][x] in ground and g[y][x] not in path and not near(x, y)) for x, y in cells):
                for x, y in cells:
                    filled += g[y][x] != "c"
                    g[y][x] = "c"
    return filled
