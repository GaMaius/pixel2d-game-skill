"""배경을 지운 원본에서 바깥과 이어지지 않은 빈 구멍(창 너머로 비치던 배경)을 메운다.
사용: python tools/pixelfactory/fill_holes.py <이름> [<이름> ...]   (assets_src/2d/pixelfactory/<이름>-source.png 를 고쳐 쓴다)

chatgpt_queue.py collect --key 는 귀퉁이에서 이어지는 배경색을 지운다. 그런데 건물의 열린 다락·창 너머로 배경이 비치게
그려 오면 그 자리도 같은 색이라 함께 지워져, 게임에서 건물에 구멍이 나 뒤의 땅이 보인다(지서의 망루 다락, 2026-11-23).
건물에는 그런 구멍이 없어야 하므로, 바깥 투명과 이어지지 않은 투명 덩어리를 둘레의 가장 어두운 색으로 칠한다(그늘진 안쪽).
울타리·바퀴처럼 진짜 구멍이 있는 물건에는 쓰지 않는다.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets_src", "2d", "pixelfactory")


def fill(name):
    path = os.path.join(SRC, f"{name}-source.png")
    a = np.array(Image.open(path).convert("RGBA"))
    # 생성 그림은 제 투명을 가지고 온다: 건물 몸은 250 언저리, 구멍 가장자리는 반투명. 반 넘게 빈 칸을 덩어리로 묶는다.
    lab, n = ndimage.label(a[..., 3] < 128)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    filled = 0
    for k in range(1, n + 1):
        if k in border:
            continue
        # 구멍과 그 둘레의 반투명한 테(두 점)까지 메운다(테가 남으면 땅빛이 고리로 비친다).
        hole = ndimage.binary_dilation(lab == k, iterations=3) & (a[..., 3] < 240)
        ring = ndimage.binary_dilation(hole, iterations=2) & ~hole
        cols = a[ring][:, :3].astype(int)
        dark = cols[np.argsort(cols.sum(axis=1))[: max(1, len(cols) // 10)]].mean(axis=0)   # 둘레의 어두운 십분의 일
        al = a[hole, 3:4].astype(float) / 255.0
        a[hole, :3] = (a[hole, :3] * al + dark * (1 - al)).astype(np.uint8)   # 반투명한 가장자리는 그늘 위에 얹는다
        a[hole, 3] = 255
        filled += int(hole.sum())
    Image.fromarray(a).save(path)
    print(f"{name}: {filled} px filled")


if __name__ == "__main__":
    for n in sys.argv[1:]:
        fill(n)
