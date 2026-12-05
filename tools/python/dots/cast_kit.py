"""build_cast 의 공용 도우미: 원본 시트 읽기·크기 맞추기·묶음 쓰기와, 시트마다의 격자(PITCH)·키(HEIGHT) 표.

마을 사람·짐승(build_cast.py)과 재먹이(cast_eater.py)가 함께 쓴다. 2026-11-24 build_cast.py(567줄)에서 나눔(docs/09 1절).
"""
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "pixelfactory"))
sys.path.insert(0, os.path.join(HERE, "..", "tiles"))
import dots  # noqa: E402
from build_world_sprites import shrink  # noqa: E402
from build_tiles import split_cells  # noqa: E402

SRC = os.path.join(dots.ROOT, "assets_src", "2d", "pixelfactory")
K = dots.DOT
Q = dots.Q                # 작업 그림에서 한 점이 차지하는 픽셀(점으로 옮기기 전)
ROWS = ["right", "down_right", "down", "down_left", "left", "up_left", "up", "up_right"]
VIEW_OF = {"right": "right", "down_right": "down", "down": "down", "down_left": "down", "left": "left",
           "up_left": "up", "up": "up", "up_right": "up"}
LEFT = {"left", "down_left", "up_left"}
NOTE = "Pixel Factory(Codex) 생성 → tools/dots/build_cast.py. assets_src/LEDGER.md 참고"


def exists(sheet):
    return os.path.exists(os.path.join(SRC, sheet + "-source.png"))


def place(frame, cw, ch, px, py):
    """점 그림의 밑변 가운데를 (px, py)점에 놓은 칸."""
    cell = np.zeros((ch, cw, 4), np.uint8)
    x0 = int(round(px - frame.shape[1] / 2.0))
    y0 = py - frame.shape[0]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0, y0 = max(0, x0), max(0, y0)
    part = frame[sy0:sy0 + ch - y0, sx0:sx0 + cw - x0]
    cell[y0:y0 + part.shape[0], x0:x0 + part.shape[1]] = part
    return cell


# 그림마다 한 점의 크기가 다를 때(기본은 dots.NATIVE = 8.044픽셀). 재서 적는다: python tools/tiles/measure_pitch.py <이름>
PITCH = {"n35_danu": 6.15}          # 2026-11-22 ChatGPT 의 3:2 그림(1536×1024)
# 물목 나루 사람들(2026-11-23 ChatGPT, 1536×1024): 재어 보니 6.2 안팎(류한 6.20·6.22, 오반 6.15·6.24)
PITCH.update({f"n35_{n}": 6.2 for n in ("ryuhan", "oban", "chief", "coachman", "ferryman", "cheese", "keeper")})
PITCH["n35_chief"] = 6.36          # 3:1 그림(2172×724)으로 왔다. 재어 본 값 가운데 가로 6.36
PITCH["n35_coachman"] = 7.1        # 3:1. 가로 6.98·세로 7.28 사이(격자가 고르지 않아 신호가 약했다)
PITCH["n35_ferryman"] = 7.9        # 3:1. 가로 7.94·8.05, 세로 7.45·7.89
PITCH["n35_cheese"] = 7.36         # 3:1. 가로 7.35·세로 7.36이 맞았다
PITCH["n35_keeper"] = 8.045        # 3:1. 가로 8.05(기본 격자 dots.NATIVE 와 같다)
PITCH["n35_passkeeper"] = 6.67     # 3:2. 가로 6.67(신호가 약했다)
PITCH["n35_sorae"] = 6.6           # 3:2. 가로 6.30·세로 6.84 사이
# 바람골 안쪽의 등 닦는 사람(2026-12-04, 아버지 고개지기의 그림을 붙여 뽑음, 3:1): 점이 1~2픽셀로 촘촘해 격자 신호가 없다(R 0.07).
# 기본 격자로 집고 키로 맞춘다(주막 주인과 같은 길). 몸 높이 약 670픽셀 ÷ 8.04 ≈ 83점이라 거의 그대로다.
PITCH["n35_edgekeeper"] = 8.044
# 짐승 시트도 제 격자로(2026-11-23): 재늑대 옆모습은 한 점 약 5픽셀로 촘촘히 와서, 기본 격자(8)로 집으면 길이 43점이라
# 68점으로 1.58배 키워야 했다(점이 굵어진다). 확대해서 센 값(외곽선의 계단 4~5픽셀). 신호가 약해 measure_pitch 로는 못 쟀다.
PITCH.update({"b47_ashwolf_move": 5.1, "b47_ashwolf_act": 5.1})
# 재늑대 어미(두 장을 이은 옆모습 시트와 앞·뒤): 외곽선·이빨의 계단이 4~5픽셀(확대해 셈, 2026-11-24). 기본 격자로 집으면
# 앞모습이 25점으로 쪼그라들었다(행동 시트를 키우지 않으려 걷기를 줄였기 때문 — 원인은 격자였다).
PITCH.update({f"b48_mother_{c}{v}": 4.6 for c in ("move", "act") for v in ("", "_down", "_up")})
# 제 격자로 옮기면 다른 사람보다 커지는 그림: 서 있는 키(점)를 정한다. 제 격자에서 먼저 집은 뒤 가장 가까운 점 집기로 줄인다
# (틀린 격자로 바로 집으면 눈이 뭉개지고, 제 격자에서 집어 줄이면 눈의 흰자·눈동자·수염 자국이 남았다).
HEIGHT = {"n35_danu": 86}            # 예전 단우(86.8점)와 마을 사람들(83점쯤)에 맞춘다
# 물목 나루: 어른 남자 86점 안팎, 마른 서기·늙은 사공은 조금 작게, 덩치 큰 주막 주인은 조금 크게
HEIGHT.update({"n35_ryuhan": 86, "n35_oban": 82, "n35_chief": 85, "n35_coachman": 86, "n35_ferryman": 82,
               "n35_cheese": 80, "n35_keeper": 88, "n35_passkeeper": 84, "n35_sorae": 82,
               "n35_edgekeeper": 85})           # 아들: 아버지(84)보다 조금 크게


def frames_of(sheet, ratio=1.0):
    """시트를 원본 격자 그대로 옮겨 네 프레임으로. ratio 가 1이 아니면 가장 가까운 점 집기로 크기를 맞춘다."""
    raw = dots.split_dots(dots.native(os.path.join(SRC, sheet + "-source.png"), PITCH.get(sheet)))
    if sheet in HEIGHT:
        ratio *= HEIGHT[sheet] / float(max(bbox(f)[1] for f in raw))
    return [dots.resize_nearest(f, ratio) for f in raw] if abs(ratio - 1.0) > 0.03 else raw


VIEWS = (("right", ""), ("down", "_down"), ("up", "_up"))


def bbox(f):
    """찬 곳의 (너비, 높이)."""
    ys, xs = np.nonzero(f[..., 3] > 0)
    return (int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)) if len(xs) else (1, 1)


def area(f):
    return float((f[..., 3] > 0).sum())


def rescale(frames, ratio, what=""):
    """가장 가까운 점 집기로 크기를 맞춘다. 3% 안쪽이면 그대로 둔다. 키우는 것은 점이 굵어지므로 알린다."""
    if abs(ratio - 1.0) <= 0.03:
        return frames
    if ratio > 1.08:
        print(f"   주의: {what} 을(를) {ratio:.2f}배로 키운다(점이 굵어진다)")
    return [dots.resize_nearest(f, ratio) for f in frames]


def sheet_frames(sheet, ratio=1.0, n=4):
    """시트를 n 프레임의 점 그림으로. ratio 는 원본 격자에 대한 크기다.
     - 1 에 가까우면 원본 격자 그대로(dots.native): 원본의 한 점 = 우리의 한 점.
     - 줄일 때는 배치물과 같은 방법(dots.snap)을 쓴다: 칸마다 가장 많이 나온 색을 고르고, 어두운 선을 지키고, 테를 다시 긋는다.
       점 그림을 가장 가까운 점 집기로 줄이면 선이 끊긴다. 앞·뒤 모습은 옆모습보다 두 배쯤 크게 그려져 오므로 이 길로 간다.
     - 키우는 것은 가장 가까운 점 집기(점이 굵어진다. 피한다)."""
    if ratio >= 0.97:
        return rescale(dots.split_dots(dots.native(os.path.join(SRC, sheet + "-source.png"), PITCH.get(sheet)), n=n), ratio, sheet)
    scale = ratio * Q / (PITCH.get(sheet) or dots.NATIVE)      # ratio 는 그 시트의 격자(PITCH)에 대한 크기다
    small = [shrink(f, scale) for f in split_cells(sheet, n)]
    h = (max(f.shape[0] for f in small) + Q - 1) // Q * Q + 2 * Q
    w = (max(f.shape[1] for f in small) + Q - 1) // Q * Q + 2 * Q
    cells = []
    for f in small:
        cell = np.zeros((h, w, 4), np.uint8)
        x0 = (w - f.shape[1]) // 2 // Q * Q
        cell[h - Q - f.shape[0]:h - Q, x0:x0 + f.shape[1]] = f
        cells.append(cell)
    out = []
    for f in dots.snap(cells, colors=24):
        ys, xs = np.nonzero(f[..., 3] > 0)
        out.append(f[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    return out


def native_size(sheet, n=4):
    """원본 격자에서의 프레임 크기들 [(너비, 높이)…]. 크기를 맞출 비율을 정할 때 쓴다."""
    return [bbox(f) for f in dots.split_dots(dots.native(os.path.join(SRC, sheet + "-source.png"), PITCH.get(sheet)), n=n)]


def view_rows(by_view):
    """방향별 프레임 {"right": [...], "down": [...], "up": [...]} 을 8줄로 편다.
    앞·뒤 그림이 없으면 옆모습으로 대신한다. 왼쪽은 오른쪽을 뒤집는다."""
    rows = {}
    for row in ROWS:
        v = VIEW_OF[row]
        if v in ("down", "up") and v in by_view:
            rows[row] = by_view[v]
        else:
            rows[row] = [f[:, ::-1] for f in by_view["right"]] if row in LEFT else by_view["right"]
    return rows


def sheet_area(sheet, frames, n=4):
    """원본 격자에서 그 프레임들의 실루엣 넓이 평균(점의 수)."""
    fr = dots.split_dots(dots.native(os.path.join(SRC, sheet + "-source.png"), PITCH.get(sheet)), n=n)
    return float(np.mean([area(fr[i]) for i in frames]))


def ratio_for(sheet, target, ref, kind, n=4):
    """그 시트의 기준 프레임(ref)들의 너비(kind=0) 또는 키(kind=1)가 target 점이 되게 하는 비율."""
    sizes = native_size(sheet, n)
    return target / float(np.median([sizes[i][kind] for i in ref]))


def write(name, cell, pivot, clips, info):
    """clips: {동작: {방향 줄 이름: [점 그림...]}}"""
    out_dir = os.path.join(dots.ROOT, "assets", "sprites", name)
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, f))
    meta = {"cell": list(cell), "pivot": list(pivot), "display_scale": K, "directions": 8, "source": NOTE, "clips": {}}
    for clip, rows in clips.items():
        n = max(len(v) for v in rows.values())
        sheet = np.zeros((cell[1] * len(ROWS), cell[0] * n, 4), np.uint8)
        for r, row in enumerate(ROWS):
            fr = rows[row]
            for i in range(n):
                sheet[r * cell[1]:(r + 1) * cell[1], i * cell[0]:(i + 1) * cell[0]] = fr[min(i, len(fr) - 1)]
        dots.save(sheet, os.path.join(out_dir, f"{name}_{clip}.png"))
        c = {"frames": n, "loop": info.get(clip, {}).get("loop", False), "fps": info.get(clip, {}).get("fps", 0)}
        if "phases" in info.get(clip, {}):
            c["phases"] = info[clip]["phases"]
        meta["clips"][clip] = c
    io.open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8", newline="\n").write(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    print(name, {c: max(len(v) for v in rows.values()) for c, rows in clips.items()})
