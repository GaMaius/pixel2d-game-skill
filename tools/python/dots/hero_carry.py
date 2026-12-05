"""주인공이 불을 받쳐 든 손바닥 자리(2026-11-25). build_hero.py 가 쓴다.

손끝의 불은 게임이 그린다(FxPaint.HandFlame). 그림에는 펴 든 빈 손바닥만 있다. 불이 손바닥 위에 앉게 하려면
프레임마다 손바닥이 어디 있는지 알아야 한다.
 - 방향마다 불 든 대기 첫 장에서 손바닥 자리를 한 번 사람이 집는다(SEED, 칸 안의 점 좌표, 위에서 센다).
 - 다른 프레임은 그 둘레(손 모양)를 본으로 삼아 가까운 데서 가장 닮은 자리를 찾는다(본 맞추기).
 - 왼쪽은 오른쪽을 뒤집는다. 대각선 줄은 가까운 네 방향을 다시 쓴다(build_hero.VIEW_OF).
그림을 새로 뽑으면 SEED 를 다시 집는다: python tools/dots/build_hero.py --hands out.png 로 찍힌 자리를 본다.
"""
import os

import numpy as np

import dots

# 손바닥 가운데(불꽃 밑동이 앉을 자리). 칸 좌표(점), x 는 왼쪽에서, y 는 위에서.
# 등을 보일 때(up)도 왼손이 몸 옆으로 비어져 나와 손바닥이 보인다(2026-11-25 그림).
# 옆모습은 처음 (67, 50)에 두었더니 불꽃이 손목 쪽에 앉아 입 앞을 가렸다(2026-11-25 녹화) — 손가락 쪽으로 2점.
SEED = {"down": (64, 56), "right": (69, 50), "up": (35, 46)}
HALF = (6, 5)        # 본의 반 너비·반 높이(점)
SEARCH = 8           # 둘레 몇 점까지 찾나


VIEWS3 = ("down", "right", "up")


def collect(px, cells, exists, put=None):
    """2026-11-25 다시 뽑은 시트(h35b_*, make_batch_hero35b.py)로 동작을 채운다. 있으면 옛 동작을 바꾼다.
    불 든 대기 4장·걷기 8장(두 시트), 베기·강공격 6장(두 시트, 셋씩), 막기·맞음 3장. 모두 왼손바닥을 펴 들었다.
    돌려주는 것: 6장으로 바뀐 공격 동작 이름들."""
    if all(exists(f"h35b_idle_carry_{v}") for v in VIEWS3):
        px["idle_carry"] = {v: cells(f"h35b_idle_carry_{v}", "idle_carry") for v in VIEWS3}
        # 뒷모습 넷째 장은 한 발을 든 걸음 자세로 그려져 되풀이에서 튄다: 둘째 장을 다시 써 0-1-2-1 로 숨쉰다.
        px["idle_carry"]["up"][3] = px["idle_carry"]["up"][1]
        px["idle_carry"] = {v: align_head(fr) for v, fr in px["idle_carry"].items()}
    if all(exists(f"h35b_walk_carry_{h}_{v}") for v in VIEWS3 for h in "ab"):
        px["run_carry"] = {v: align_head(walk8(cells(f"h35b_walk_carry_a_{v}", "walk_carry"),
                                               cells(f"h35b_walk_carry_b_{v}", "walk_carry"), v)) for v in VIEWS3}
    # 걷기 8장을 한 그림(2줄 × 4칸)으로 다시 뽑은 것(h35c_walk8_*, hero_walk.py): 있으면 그 방향을 바꾼다.
    # 두 그림으로 나눠 뽑은 앞·뒤 절반은 옷차림·크기가 달라 0.2초마다 깜박였다(2026-11-26).
    import hero_walk
    for v in VIEWS3:
        if put is not None and "idle_carry" in px and exists(f"h35c_walk8_{v}"):
            want = float(np.median([hero_walk.body_h(f) for f in px["idle_carry"][v]]))
            raw = hero_walk.sheet8(os.path.join(dots.ROOT, "assets_src", "2d", "pixelfactory", f"h35c_walk8_{v}-source.png"), want)
            px.setdefault("run_carry", {})[v] = align_head([put(f) for f in hero_walk.cycle8(raw, v)])
    # 구르기 6장을 한 그림(2줄 × 3칸)으로 다시 뽑은 것(h35c_roll_*): 첫 장은 크기를 재려고 그리게 한 선 자세라 빼고 다섯 장을 쓴다
    # (웅크려 뛰어듦 → 공처럼 말림 둘 → 한쪽 무릎 → 일어섬). 옛 구르기는 4장이었다.
    if put is not None and "idle_carry" in px and all(exists(f"h35c_roll_{v}") for v in VIEWS3):
        px["dodge"] = {}
        for v in VIEWS3:
            want = float(np.median([hero_walk.body_h(f) for f in px["idle_carry"][v]]))
            raw = hero_walk.grid(os.path.join(dots.ROOT, "assets_src", "2d", "pixelfactory", f"h35c_roll_{v}-source.png"),
                                 want, cols=3, ref=[0])
            px["dodge"][v] = [put(f) for f in raw[1:]]
    six = []
    for move, clip, measure in (("slash", "slash", "slash6"), ("chop", "chop", "chop6")):
        if all(exists(f"h35b_{move}_{h}_{v}") for v in VIEWS3 for h in "ab"):
            px[clip] = {v: cells(f"h35b_{move}_a_{v}", measure, n=3) + cells(f"h35b_{move}_b_{v}", measure, n=3)
                        for v in VIEWS3}
            six.append(clip)
    # 공격 6장을 한 그림(2줄 × 3칸)으로, 대기 그림 세 방향을 붙여 다시 뽑은 것(h35d_slash6_*, h35d_chop6_*, 2026-12-02).
    # 두 그림(앞 셋·뒤 셋)으로 뽑은 h35b 는 대기·걷기와 다른 몸으로 그려져 왔다(더 크고 선이 굵다 — 사용자: "공격할 때 테두리가
    # 갑자기 진해지고 일관성이 무너진다"). 첫 장이 서 있는 준비 자세라 그 장(ref=[0])의 키를 대기 그림에 맞춘다.
    # 위·아래 공격은 한 번 더 뽑았다(h35e, 2026-12-03 사용자: "위 아래로 공격할 때 모션이 어색하다"): h35d 는 아래로 치는데 칼이
    # 화면 왼쪽으로, 위로 치는데 오른쪽으로 뻗었다(옆모습의 "보는 쪽으로 뻗는다"를 앞·뒤에도 그대로 시켜서다). 탑다운의 공개 스프라이트
    # (GreyFrogGames CC0)처럼 칼 든 쪽 옆에서 시작해 4분원을 그리며 **보는 쪽**(아래 공격은 화면 아래, 위 공격은 화면 위)을 가리키며 끝난다.
    # 있는 방향만 h35e 를 쓰고 없으면 h35d 를 쓴다.
    def sheet6(move, v):
        for tag in ("h35e", "h35d"):
            if exists(f"{tag}_{move}6_{v}"):
                return f"{tag}_{move}6_{v}"
        return None

    for move in ("slash", "chop"):
        if put is not None and "idle_carry" in px and all(sheet6(move, v) for v in VIEWS3):
            px[move] = {}
            for v in VIEWS3:
                want = float(np.median([hero_walk.body_h(fr) for fr in px["idle_carry"][v]]))
                raw = hero_walk.grid(os.path.join(dots.ROOT, "assets_src", "2d", "pixelfactory", sheet6(move, v) + "-source.png"),
                                     want, cols=3, ref=[0])
                px[move][v] = [put(fr) for fr in raw]
            if move not in six:
                six.append(move)
    for move, clip, measure in (("guard", "block", "guard3"), ("hit", "hit", "hit3")):
        if all(exists(f"h35b_{move}_{v}") for v in VIEWS3):
            px[clip] = {v: cells(f"h35b_{move}_{v}", measure, n=3) for v in VIEWS3}
    # 막기 셋·맞기 셋을 한 그림(2줄 × 3칸)으로 다시 뽑은 것(h35d_guardhit_*, 2026-12-02): 윗줄이 막기(준비·버팀·밀림),
    # 아랫줄이 맞기(맞음·휘청·돌아옴). 공격과 같은 채팅·같은 기준 그림이라 몸이 같다.
    if put is not None and "idle_carry" in px and all(exists(f"h35d_guardhit_{v}") for v in VIEWS3):
        px["block"], px["hit"] = {}, {}
        for v in VIEWS3:
            want = float(np.median([hero_walk.body_h(fr) for fr in px["idle_carry"][v]]))
            raw = hero_walk.grid(os.path.join(dots.ROOT, "assets_src", "2d", "pixelfactory", f"h35d_guardhit_{v}-source.png"),
                                 want, cols=3, ref=[0])
            px["block"][v] = [put(fr) for fr in raw[:3]]
            px["hit"][v] = [put(fr) for fr in raw[3:]]
    return six


def legs_swapped(a, b, y0=70, y1=102):
    """앞·뒤 모습 걷기의 뒤 절반(b)이 다리를 바꿔 그려졌나(칸 크기가 같은 장들). 바꿨으면 b 첫 장은 a 의 마지막 장(반대 발이
    앞)을 닮는다. "다리만 바꿔라"고 시켜도 앞 절반과 같게 오는 일이 있다(단우 정면·주인공 뒷모습, 2026-11-26) — 그러면 뒤 절반을
    거꾸로 이어 왼발 → 오른발 → 왼발로 오가게 한다(두 디딤 자세에서 한 장씩 머문다). 옆모습은 다리를 바꿔도 실루엣이 같아 재지 않는다."""
    def legs(f):
        return f[y0:y1].astype(int)
    return float(np.abs(legs(b[0]) - legs(a[-1])).mean()) < float(np.abs(legs(b[0]) - legs(a[0])).mean())


def walk8(a, b, view):
    """걷기 앞 절반 a 와 뒤 절반 b 를 8장으로 잇는다(앞·뒤 모습에서 다리가 안 바뀌었으면 b 를 거꾸로)."""
    return a + (b[::-1] if view != "right" and not legs_swapped(a, b) else b)


def head_x(f):
    """머리(그림 위에서 5~30%)의 가로 가운데."""
    ys, xs = np.nonzero(f[..., 3])
    top, h = ys.min(), ys.max() - ys.min()
    m = (ys >= top + h * 0.05) & (ys <= top + h * 0.30)
    return float(xs[m].mean())


def align_head(frames):
    """걷기·대기 장들을 머리 가운데가 한자리(가운값)에 오게 가로로 옮긴다.
    발 가운데로 맞추면 보폭이 벌어지는 장에서 몸이 좌우로 덜컥인다(2026-11-25 사용자 "걷는 모습이 너무 어색하다":
    옆모습 넷째·여덟째 장에서 머리가 10점 튀었다). 제자리 걷기에서는 머리가 고르게 가야 한다."""
    xs = [head_x(f) for f in frames]
    mid = float(np.median(xs))
    out = []
    for f, x in zip(frames, xs):
        d = int(round(mid - x))
        g = np.zeros_like(f)
        if d >= 0:
            g[:, d:] = f[:, :f.shape[1] - d]
        else:
            g[:, :d] = f[:, -d:]
        out.append(g)
    return out


def _patch(img, x, y):
    hx, hy = HALF
    h, w = img.shape[:2]
    out = np.zeros((hy * 2 + 1, hx * 2 + 1, 4), np.int32)
    y0, y1, x0, x1 = y - hy, y + hy + 1, x - hx, x + hx + 1
    sy0, sx0 = max(0, -y0), max(0, -x0)
    part = img[max(0, y0):min(h, y1), max(0, x0):min(w, x1)].astype(np.int32)
    out[sy0:sy0 + part.shape[0], sx0:sx0 + part.shape[1]] = part
    return out


def _diff(a, b):
    """색 차이 합. 비어 있음과 채워짐이 엇갈리면 크게 친다."""
    fa, fb = a[..., 3] > 0, b[..., 3] > 0
    both = fa & fb
    d = np.abs(a[..., :3] - b[..., :3]).sum(axis=2)
    return float(d[both].sum() + 300 * (fa ^ fb).sum())


def track(frames, seed_img, seed):
    """seed_img 의 seed 둘레를 본으로 삼아 각 프레임에서 손바닥 자리를 찾는다. [(x, y, 점수)...]"""
    tpl = _patch(seed_img, *seed)
    out = []
    for f in frames:
        best = None
        for dy in range(-SEARCH, SEARCH + 1):
            for dx in range(-SEARCH, SEARCH + 1):
                x, y = seed[0] + dx, seed[1] + dy
                s = _diff(_patch(f, x, y), tpl) + 40 * (abs(dx) + abs(dy))    # 같은 값이면 덜 움직인 쪽
                if best is None or s < best[2]:
                    best = (x, y, s)
        out.append(best)
    return out


def skin_palm(f, near, reach=22):
    """살갗 색 덩어리 가운데 얼굴이 아닌 것을 왼손바닥으로 본다(칼 든 오른손은 장갑 색이다).
    얼굴 = 그림 맨 위에서 30점 안에 가장 많이 든 덩어리. 나머지 가운데 near 에 가장 가까운 것(reach 점 안)의
    윗면 가운데를 돌려준다 — 불꽃 밑동이 앉을 자리. 못 찾으면 None."""
    from scipy import ndimage
    r, g, b = (f[..., i].astype(int) for i in range(3))
    skin = (f[..., 3] > 0) & (r > 165) & (r - g > 30) & (r - g < 110) & (g - b > 8) & (g - b < 60)
    lab, n = ndimage.label(skin)
    if n == 0:
        return None
    ys = np.nonzero(f[..., 3].any(axis=1))[0]
    top = ys.min()
    # 머리 네모: 위 30점, 가로는 머리칼·얼굴 줄(위 4~22점)의 폭. 그 안의 살갗(볼·이마·귀)은 손이 아니다.
    hx = np.nonzero(f[top + 4:top + 22, :, 3].any(axis=0))[0]
    hx0, hx1 = (hx.min(), hx.max()) if len(hx) else (0, -1)
    face, best = 0, 0
    for i in range(1, n + 1):
        cy = np.nonzero(lab == i)[0]
        k = int((cy < top + 30).sum())
        if k > best:
            face, best = i, k
    pick = None
    for i in range(1, n + 1):
        if i == face:
            continue
        yy, xx = np.nonzero(lab == i)
        if len(yy) < 4:
            continue
        cx, cy = xx.mean(), yy.mean()
        if cy < top + 28:               # 머리 언저리(귀·이마·뒷목)는 손이 아니다
            continue
        if cy < top + 34 and hx0 + 2 <= cx <= hx1 - 2:      # 웅크려 머리가 낮아진 장의 볼·턱
            continue
        if cy < top + 46 and abs(cx - (hx0 + hx1) / 2.0) < 5:  # 목·옷깃 사이 살갗(머리 가운데 바로 아래)
            continue
        d = ((cx - near[0]) ** 2 + (cy - near[1]) ** 2) ** 0.5
        if d <= reach and (pick is None or d < pick[0]):
            pick = (d, int(round(cx)), int(yy.min()) + 1)
    return None if pick is None else (pick[1], pick[2])


def hands(dot, clips, cw):
    """{동작: {방향: [(x, y)...]}} — clips 에 든 동작마다, SEED 가 있는 방향만. 왼쪽은 오른쪽을 뒤집는다."""
    if "idle_carry" not in dot:
        return {}
    table = {}
    for clip in clips:
        if clip not in dot:
            continue
        views = {}
        for v in ("down", "right", "up"):
            seed = SEED.get(v)
            if seed is None:
                continue
            # 살갗 색 덩어리로 찾고(손이 크게 움직이는 베기·막기·맞음에도 맞는다), 못 찾은 장은 본 맞추기로 메운다.
            found = [skin_palm(f, seed) for f in dot[clip][v]]
            if sum(p is None for p in found) > len(found) // 2:
                found = [(x, y) for x, y, _s in track(dot[clip][v], dot["idle_carry"][v][0], seed)]
            last = seed
            for i, p in enumerate(found):
                if p is None:
                    found[i] = last
                last = found[i]
            views[v] = found
        if "right" in views:
            views["left"] = [(cw - 1 - x, y) for x, y in views["right"]]
        table[clip] = views
    return table


def rows(views, row_names, view_of):
    """방향별 손자리 → 시트 줄 순서의 납작한 목록 [x, y, x, y, ...](줄마다 프레임 수만큼)."""
    flat = []
    for row in row_names:
        for x, y in views[view_of[row]]:
            flat += [int(x), int(y)]
    return flat


def mark(img, pts):
    """미리보기에 손자리를 붉은 십자로 찍는다(확인용)."""
    img = img.copy()
    for x, y in pts:
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= y + dy < img.shape[0] and 0 <= x + dx < img.shape[1]:
                img[y + dy, x + dx] = (255, 0, 0, 255)
    return img
