"""걷기 8장을 한 그림(2줄 × 4칸)으로 뽑은 시트 읽기(2026-11-26). build_hero.py(hero_carry.collect)가 쓴다.

걷기를 앞 절반·뒤 절반 두 그림으로 나눠 뽑았더니 두 그림의 옷차림·크기가 조금씩 달라(정면: 장화·바지 색, 가방 자리, 몸 4~8%),
20fps 로 넘기면 0.2초마다 인물이 깜박였다(사용자 "주인공 걷는 게 아직도 어색해 보인다"). 한 그림에 여덟을 그리게 하면
같은 붓으로 그려져 깜박이지 않는다. 다만 칸이 작아져 한 점의 픽셀 수가 달라지므로(약 5~6픽셀), 머리 너비로 간격을 잰다.
"""
import os

import numpy as np

import dots


def head_w(f):
    """머리 너비: 그림 맨 위에서 4~20점 줄의, 따뜻한 색(머리칼·살갗)이 가장 길게 이어진 길이. 칼·장식에 흔들리지 않는다."""
    a = f[..., 3] > 0
    top = np.nonzero(a.any(axis=1))[0].min()
    warm = a & (f[..., 0].astype(int) - f[..., 2].astype(int) > 30)
    best = 0
    for y in range(top + 4, min(top + 20, f.shape[0])):
        run = 0
        for v in warm[y]:
            run = run + 1 if v else 0
            best = max(best, run)
    return best


def _rows(arr):
    """두 줄 시트를 위·아래로 가른다: 가운데 언저리에서 가장 비어 있는 가로줄."""
    h = arr.shape[0]
    fill = (arr[..., 3] > 0).sum(axis=1)
    lo, hi = h * 3 // 8, h * 5 // 8
    cut = lo + int(np.argmin(fill[lo:hi]))
    return arr[:cut], arr[cut:]


def body_h(f):
    """키(점): 머리칼 끝에서 발끝까지. 선 자세·걷는 자세에서 거의 같다(걷는 가운데 장들의 가운값으로 쓴다)."""
    ys = np.nonzero((f[..., 3] > 0).any(axis=1))[0]
    return int(ys.max() - ys.min() + 1)


def grid(path, want, cols=4, ref=None):
    """2줄 × cols 칸 시트 → 프레임들(위 줄, 아래 줄 순). want = 같은 방향 대기 그림의 키(점).
    기본 간격으로 한 번 집어 기준 장(ref, 없으면 모두)의 키를 재고, 그 비율로 간격을 고쳐 다시 집는다.
    (머리 너비로 맞췄더니, 새 그림이 머리를 작게·몸을 길게 그려 와 몸이 대기보다 10% 컸다. 키로 맞춘다.)
    구르기처럼 몸을 마는 동작은 첫 장을 "서 있는 자세"로 그리게 해 그 장(ref=[0])으로 잰다."""
    def read(pitch):
        top, bottom = _rows(dots.native(path, pitch))
        return dots.split_dots(top, n=cols) + dots.split_dots(bottom, n=cols)

    def height(frames):
        return float(np.median([body_h(frames[k]) for k in (ref or range(len(frames)))]))
    pitch = dots.NATIVE
    for _ in range(2):
        pitch *= height(read(pitch)) / float(want)
    frames = read(pitch)
    print(f"   {os.path.basename(path)}: 간격 {pitch:.2f}픽셀, 키 {height(frames):.0f}점(바라는 값 {want:.0f})")
    return frames


def sheet8(path, want):
    """걷기 8장(2줄 × 4칸)."""
    return grid(path, want, cols=4)


def flip_legs(f, frac=0.82):
    """다리(장화) 부분만 좌우로 뒤집은 장: 그림 높이의 frac 아래를, 그 부분의 가로 범위 안에서 뒤집는다.
    앞·뒤 모습에서 반대 발 걸음을 만든다. 0.82 는 외투 자락 아래 장화만 드는 높이(0.70·0.76 은 바지·자락에 이음매가 보였다)."""
    g = f.copy()
    y0 = int(f.shape[0] * frac)
    part = f[y0:]
    xs = np.nonzero((part[..., 3] > 0).any(axis=0))[0]
    x0, x1 = xs.min(), xs.max()
    g[y0:, x0:x1 + 1] = part[:, x0:x1 + 1][:, ::-1]
    return g


def cycle8(frames, view):
    """한 그림에서 읽은 여덟 장을 걷기 한 바퀴로. 앞·뒤 모습은 "5~8번은 다리를 바꿔라"고 해도 1~4번과 같은 발로 온다
    (2026-11-26 정면): 1~4번의 장화만 뒤집어 5~8번을 만든다. 옆모습은 다리를 바꿔도 실루엣이 같아 그린 대로 쓴다."""
    if view == "right":
        return frames
    return frames[:4] + [flip_legs(f) for f in frames[:4]]
