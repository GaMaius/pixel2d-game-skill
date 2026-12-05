"""큰길을 걸을 때 무엇을 몇 초에 만나는가(발견 간격 표). docs/02-systems.md 8.2절의 표와 견준다.

사용: python tools/world/discovery_table.py [지역 id, 기본 basin] [걷는 속도 px/s, 기본 327] [> 표.md]
  data/world/*.json 의 그 지역과 tools/world/out/<지역>_route.json(지역을 짓는 스크립트가 쓴다: 분지는 make_first_light,
  길 구간은 worldkit.roads.RoadSegment.write_route)을 읽는다.
  큰길 곁 SIDE 칸 안의 것을 길 위의 자리로 옮기고, 걷는 속도로 나눠 시간으로 적는다.
  - 싸움: 들짐승(가까운 것끼리 한 무리), 사람: 그림이 있는 사람, 살필 것: 그 밖의 사람·물건, 알림: 들어서면 뜨는 글
  걷는 속도 327 은 걷기 확인(walk_check)에서 잰 값이다(마을 → 앞마당 56,384픽셀을 172.5초).
  들러야 하는 곁길(오두막·방앗간 뒤꼍)은 길에서 갈라지는 자리에 적는다. 싸움·대화에 쓰는 시간은 넣지 않는다.
"""
import io
import json
import math
import os
import sys

from worldkit.catalog import all_areas

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SIDE = 9.0          # 칸. 길에서 이만큼 안쪽의 것만 '길에서 만나는 것'으로 친다
GROUP = 6.0         # 칸. 이만큼 가까운 들짐승은 한 무리


def project(pts, x, y):
    """꺾은선 위로 내린 자리까지의 길이와 거리."""
    best, acc = (1e18, 0.0), 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (L * L))) if L else 0.0
        px, py = x0 + dx * t, y0 + dy * t
        d = math.hypot(x - px, y - py)
        if d < best[0]:
            best = (d, acc + L * t)
        acc += L
    return best[1], best[0], acc


def main():
    args = sys.argv[1:]
    area_id = args.pop(0) if args and not args[0].replace(".", "").isdigit() else "basin"
    speed = float(args[0]) if args else 327.0
    route = json.load(io.open(os.path.join(ROOT, "tools", "world", "out", f"{area_id}_route.json"), encoding="utf-8"))
    tile, pts = route["tile"], route["route"]
    basin = next(a for a in all_areas() if a["id"] == area_id)
    found = []

    def add(kind, name, x, y, cond=""):
        s, d, total = project(pts, x, y)
        if d <= SIDE * tile:
            found.append((s / speed, kind, name, cond, d / tile))

    for a in basin["actors"]:
        kind = "사람" if a.get("sprite") else "살필 것"
        add(kind, a.get("name", a["id"]) + f" ({a['id']})", a["x"], a["y"], a.get("if", ""))
    groups = []
    for e in basin["enemies"]:
        if e.get("kind") == "dummy":
            continue
        for g in groups:
            if math.hypot(g[0] - e["x"], g[1] - e["y"]) < GROUP * tile:
                g[2].append(e["kind"])
                break
        else:
            groups.append([e["x"], e["y"], [e["kind"]]])
    for x, y, kinds in groups:
        add("싸움", "·".join(kinds), x, y)
    for z in basin["zones"]:
        if z.get("notice") and not z.get("block"):
            r = z["rect"]
            add("알림", z["notice"][:28], r["x"] + r["w"] / 2, r["y"] + r["h"] / 2, z.get("if", ""))
    total = project(pts, *pts[-1])[2]
    found.sort()
    print(f"큰길 {total / tile:.0f}칸, 걷는 속도 {speed:.0f}px/s → 걷기 {total / speed / 60:.1f}분 (싸움·대화 빼고)\n")
    print("| 시간 | 간격 | 종류 | 무엇 | 조건 | 길에서 |")
    print("| --- | --- | --- | --- | --- | --- |")
    last, gaps = 0.0, []
    for t, kind, name, cond, d in found:
        gaps.append((t - last, t))
        print(f"| {int(t // 60)}:{int(t % 60):02d} | {t - last:4.0f}초 | {kind} | {name} | {cond or '-'} | {d:.1f}칸 |")
        last = t
    gaps.append((total / speed - last, total / speed))
    long = [(g, t) for g, t in gaps if g > 90]
    print(f"\n90초를 넘는 빈 데: {len(long)}곳 " + ", ".join(f"{int(t // 60)}:{int(t % 60):02d} 앞 {g:.0f}초" for g, t in long))


if __name__ == "__main__":
    main()
