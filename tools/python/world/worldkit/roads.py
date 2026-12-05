"""길 한 구간(02 문서 8.1절)을 짓는 공용 도구. 지역 꾸러미(mulmok_road 등)가 구간마다 하나씩 쓴다.

- 길은 꺾은선(칸 좌표)이다. 길섶(풀)과 길(흙)을 그 둘레에 칠한다.
- **걷는 시간으로 자리를 잡는다**: `seg.at(90, 3)` 은 길을 따라 90초 걸은 자리에서 오른쪽으로 3칸. 설계 문서의 발견 표
  (docs/story/M3-mulmok-road.md 3절: "1:40 중간 것")를 그대로 옮길 수 있다. 걷는 속도는 걷기 확인에서 잰 327px/s(discovery_table).
- 꺾은선은 tools/world/out/<지역>_route.json 으로도 쓴다(발견 간격 표가 읽는다).
"""
import math
import random

import numpy as np

from .output import write
from .tilemap import TILE, Frame, Grid, crown_ok, near_any, put, scatter, smooth, spaced

WALK_PX_S = 327.0      # 걷는 속도(px/s): 걷기 확인에서 잰 값(마을 → 앞마당 56,384픽셀을 172.5초)


def dist_field(w, h, points):
    """칸마다 꺾은선까지의 거리(h×w 배열). 칸마다 파이썬으로 재면 구간 하나에 몇 분이 걸려(250×280칸 × 꺾임 135) 한 번에 잰다."""
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    best = np.full((h, w), 1e9)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy
        if l2 == 0:
            continue
        t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / l2, 0.0, 1.0)
        best = np.minimum(best, np.hypot(xs - x0 - dx * t, ys - y0 - dy * t))
    return best


class RoadSegment:
    """w×h 칸의 구간 하나. road: 길의 꺾은선(칸), base: 바탕 글자. legend: 글자 → 지형."""

    def __init__(self, area_id, w, h, road, legend, base, verge=",", path="=", verge_half=4.0, path_half=1.3, rounds=3):
        # 꺾은선은 손으로 적은 꺾임점이고, 실제 길은 모서리를 깎은 굽이다(rounds 번). 끝점(출구 자리)은 그대로.
        self.id, self.w, self.h, self.road, self.legend = area_id, w, h, smooth(road, rounds), legend
        self.grid = Grid(w, h, base)
        self.verge, self.path_ch = verge, path
        self.verge_half, self.path_half = verge_half, path_half
        self.frame = Frame(h)
        self._lens = [math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(self.road, self.road[1:])]
        self.length_tiles = sum(self._lens)
        self.dist = dist_field(w, h, self.road)          # 칸마다 길까지의 거리

    # --- 땅 칠하기: 바탕 위에 덧칠한 뒤 lay_road() 로 길을 맨 위에 ---
    def paint(self, fn):
        fn(self.grid)
        return self

    def lay_road(self, bridge=None, water="~"):
        """길섶과 길을 칠한다. 길섶은 물을 덮지 않는다. 길이 물을 건너는 칸은 bridge 글자(돌다리 등)로, 없으면 여울(흙)."""
        g = self.grid.g
        for r in range(self.h):
            for c in range(self.w):
                d = self.dist[r, c]
                if d <= self.path_half:
                    g[r][c] = (bridge or self.path_ch) if g[r][c] == water else self.path_ch
                elif d <= self.verge_half and g[r][c] != water:
                    g[r][c] = self.verge
        self.rows = self.grid.rows()
        return self

    # --- 걷는 시간과 자리 ---
    @property
    def walk_seconds(self):
        return self.length_tiles * TILE / WALK_PX_S

    def cell_at(self, seconds, side=0.0):
        """길을 따라 seconds 초 걸은 자리(칸). side: 걷는 방향의 오른쪽(+)·왼쪽(-)으로 몇 칸."""
        d = max(0.0, min(self.length_tiles, seconds * WALK_PX_S / TILE))
        for ((x0, y0), (x1, y1)), L in zip(zip(self.road, self.road[1:]), self._lens):
            if L == 0:
                continue
            if d <= L + 1e-9:
                t = d / L
                ux, uy = (x1 - x0) / L, (y1 - y0) / L
                # 걷는 사람의 오른쪽: 진행 방향 (ux, uy) 를 화면에서 시계 방향으로 돌린 (-uy, ux). 칸의 줄은 아래로 는다.
                # 남쪽(아래)으로 걸으면 오른쪽은 서쪽(화면 왼쪽)이다.
                return x0 + (x1 - x0) * t - uy * side, y0 + (y1 - y0) * t + ux * side
            d -= L
        return self.road[-1]

    def at(self, seconds, side=0.0):
        """cell_at 의 맵 좌표."""
        return self.frame.at(*self.cell_at(seconds, side))

    def near_road(self, c, r):
        """길까지 몇 칸. 정수 칸이면 미리 잰 거리장에서 바로 읽는다."""
        if isinstance(c, int) and isinstance(r, int) and 0 <= r < self.h and 0 <= c < self.w:
            return float(self.dist[r, c])
        return near_any(c, r, [self.road])

    # --- 흔한 배치 ---
    def verge_trees(self, count, seed, min_dist=3.0, max_dist=None, gap=6.0, kind="tree", ground="grass"):
        """길섶·들의 나무(우듬지 아래가 모두 풀·밀밭인 칸에만)."""
        keep = lambda c, r: self.near_road(c, r) > min_dist and (max_dist is None or self.near_road(c, r) < max_dist) \
            and crown_ok(self.rows, self.legend, c, r)
        return spaced(scatter(self.frame, self.rows, self.legend, ground, kind, count, seed, margin=12, keep=keep), gap=gap)

    def sprinkle(self, terrain, kind, count, seed, max_dist=12.0, min_dist=0.0, margin=14):
        """길에서 보이는 데까지만 작은 것(풀포기·이삭)을 흩는다."""
        keep = lambda c, r: min_dist < self.near_road(c, r) < max_dist
        return scatter(self.frame, self.rows, self.legend, terrain, kind, count, seed, margin=margin, keep=keep)

    def tree_line(self, row, c0, c1, step, seed, jitter=0.9, gap_every=5, min_road=4.0, kind="tree"):
        """바람막이 나무 줄: row 줄(수, 또는 칸 c → 줄 의 함수)을 따라 step 칸마다, 줄에서 조금씩 어긋나게(jitter), gap_every 그루마다 한 그루 빠지게.
        자로 잰 듯 늘어선 줄은 기계로 심은 것처럼 보인다. 길에서 min_road 칸 안은 비운다."""
        rng = random.Random(f"line:{seed}")
        out = []
        for i, c in enumerate(range(c0, c1, step)):
            if gap_every and rng.random() < 1.0 / gap_every:
                continue
            base = row(c) if callable(row) else row
            cc, rr = c + rng.uniform(-jitter, jitter), base + rng.uniform(-jitter, jitter)
            if self.near_road(cc, rr) > min_road and crown_ok(self.rows, self.legend, int(round(cc)), int(round(rr))):
                out.append(put(kind, *self.frame.at(cc, rr), flip=rng.random() < 0.5))
        return out

    def put_at(self, kind, seconds, side, flip=False, if_=""):
        return put(kind, *self.at(seconds, side), flip=flip, if_=if_)

    def write_route(self):
        """발견 간격 표(tools/world/discovery_table.py)가 읽는 꺾은선(맵 좌표)."""
        write(f"tools/world/out/{self.id}_route.json",
              {"map_h": self.h, "tile": TILE, "route": [list(self.frame.at(c, r)) for c, r in self.road]})
