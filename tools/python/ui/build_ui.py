"""UI 재료를 도트로 그린다: 창틀(어두운 창, 수첩 종이), 게이지 틀과 채움, 키 모자, 장식 마름모.
사용: python tools/ui/build_ui.py [--preview out.png]   →  assets/ui/*.png  (export_to_unity.py 가 Resources/UI 로 옮긴다)

규칙(docs/08-art-rules.md 3.7절, docs/03-art-ui.md 6절):
 - 한 점 = 화면 2픽셀. 그림 한 픽셀이 한 점이다(게임이 pixelsPerUnit 50 으로 읽어 2배로 그린다).
 - 색은 세계와 같은 따뜻한 쪽: 먹빛(검정 아님), 놋쇠, 가죽, 종이. 테는 순검정이 아니라 제 색의 짙은 색.
 - 모서리는 한 점씩 깎는다(둥근 느낌). 반투명은 어두운 창의 바탕뿐(월드가 비쳐 보이게).
 - 9칸 늘이기(가장자리는 그대로, 가운데만 늘인다). 종이는 가운데를 되풀이(Tiled)해 결이 늘어나지 않게.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui")

EDGE = (16, 11, 14)          # 바깥 테(먹빛의 가장 짙은 색)
INK = (30, 23, 27)           # 어두운 창 바탕
INK_L = (52, 40, 42)         # 어두운 창 안쪽 밝은 띠
BRASS = (200, 156, 88)       # 놋쇠 선
BRASS_D = (120, 86, 50)
BRASS_L = (236, 202, 134)
LEATHER = (112, 68, 44)      # 수첩 표지
LEATHER_L = (146, 94, 60)
LEATHER_D = (74, 44, 30)
PAPER = (238, 227, 200)
PAPER_D = (226, 212, 180)
PAPER_DD = (198, 178, 138)
BROWN = (64, 40, 28)         # 종이 쪽 테

SPECS = {}                   # 이름 → {"border": [왼, 아래, 오른, 위], "tiled": bool}


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def ring(img, k, color, alpha=255, cut=0):
    """바깥에서 k 번째 테두리 한 줄을 칠한다. cut 이면 네 귀퉁이에서 cut 점을 비운다(모서리 깎기)."""
    h, w = img.shape[:2]
    c = list(color) + [alpha]
    img[k, k:w - k] = c
    img[h - 1 - k, k:w - k] = c
    img[k:h - k, k] = c
    img[k:h - k, w - 1 - k] = c
    for y, x in ((k, k), (k, w - 1 - k), (h - 1 - k, k), (h - 1 - k, w - 1 - k)):
        for d in range(cut):
            for yy, xx in ((y, x + (d if x == k else -d)), (y + (d if y == k else -d), x)):
                img[yy, xx] = 0


def fill(img, k, color, alpha=255):
    h, w = img.shape[:2]
    img[k:h - k, k:w - k] = list(color) + [alpha]


def frame_dark():
    """어두운 창(대화, 안내, 알림, 실습대): 먹빛 바탕(반투명) + 바깥 테 + 안쪽에 놋쇠 한 줄(모서리는 끊김)."""
    n = 24
    img = canvas(n, n)
    fill(img, 1, INK, 250)
    ring(img, 0, EDGE, cut=1)
    ring(img, 1, INK_L, 240)
    # 놋쇠 선: 안쪽 세 번째 줄. 귀퉁이 근처는 바탕색으로 끊고(장식 테의 느낌), 귀퉁이에 놋쇠 점 하나(못 머리).
    ring(img, 3, BRASS)
    ink = list(INK) + [250]
    for a, b in ((3, 6), (n - 6, n - 3)):
        img[3, a:b] = img[n - 4, a:b] = ink
        img[a:b, 3] = img[a:b, n - 4] = ink
    for y, x in ((3, 3), (3, n - 4), (n - 4, 3), (n - 4, n - 4)):
        img[y, x] = list(BRASS_L) + [255]
    SPECS["frame_dark"] = {"border": [6, 6, 6, 6], "tiled": False}
    return img


def frame_paper():
    """수첩·책: 가죽 표지 테(세 점, 위쪽이 밝다) 안에 종이. 종이에는 아주 옅은 결(되풀이해서 늘어나지 않게)."""
    # 가운데(종이)는 되풀이된다. 작은 무늬를 되풀이하면 점이 줄지어 모눈처럼 보였다: 넓게(88점) 그리고 드물게 찍는다.
    n = 104
    img = canvas(n, n)
    ring(img, 0, EDGE, cut=1)
    for k in (1, 2, 3):
        ring(img, k, LEATHER)
    img[1, 2:n - 2] = list(LEATHER_L) + [255]         # 위쪽 빛
    img[1:n - 2, 1] = list(LEATHER_L) + [255]         # 왼쪽 빛(빛은 왼쪽 위에서)
    img[n - 2, 2:n - 1] = list(LEATHER_D) + [255]
    img[2:n - 1, n - 2] = list(LEATHER_D) + [255]
    ring(img, 4, BROWN)
    fill(img, 5, PAPER)
    rng = np.random.default_rng(5)
    inner = img[5:n - 5, 5:n - 5]
    spots = rng.random(inner.shape[:2])
    inner[spots < 0.012] = list(PAPER_D) + [255]
    img[5, 5:n - 5] = list(PAPER_DD) + [255]          # 종이 위쪽 안 그늘(표지가 종이 위로 조금 올라와 있다)
    img[5:n - 5, 5] = list(PAPER_D) + [255]
    SPECS["frame_paper"] = {"border": [8, 8, 8, 8], "tiled": True}
    return img


def bar_frame():
    """게이지 틀: 바깥 테 + 안쪽 짙은 홈(빈 게이지가 보이는 곳)."""
    w, h = 12, 9
    img = canvas(w, h)
    ring(img, 0, EDGE, cut=1)
    fill(img, 1, (44, 34, 36))
    img[1, 1:w - 1] = list((24, 18, 20)) + [255]       # 홈의 위쪽 그늘
    SPECS["bar_frame"] = {"border": [3, 3, 3, 3], "tiled": False}
    return img


def bar_fill():
    """게이지 채움(흰색, 게임이 색을 입힌다): 위 한 줄은 밝고, 아래 한 줄은 어둡다 — 세 단계 명암."""
    w, h = 4, 7
    img = canvas(w, h)
    img[:, :] = [222, 222, 222, 255]
    img[0, :] = [255, 255, 255, 255]
    img[1, :] = [242, 242, 242, 255]
    img[h - 1, :] = [150, 150, 150, 255]
    img[h - 2, :] = [190, 190, 190, 255]
    SPECS["bar_fill"] = {"border": [0, 2, 0, 2], "tiled": False}
    return img


def keycap():
    """키 모자(E, Tab 같은 키 안내): 밝은 종이색 윗면, 아래쪽에 두 점 두께의 옆면."""
    w, h = 14, 14
    img = canvas(w, h)
    ring(img, 0, EDGE, cut=1)
    fill(img, 1, PAPER_DD)
    img[1:h - 3, 1:w - 1] = list(PAPER) + [255]
    img[1, 2:w - 2] = [255, 250, 236, 255]
    img[h - 3, 1:w - 1] = list(PAPER_DD) + [255]
    SPECS["keycap"] = {"border": [4, 5, 4, 4], "tiled": False}
    return img


def diamond():
    """제목 장식의 마름모(놋쇠). 9×7."""
    img = canvas(9, 7)
    for y in range(7):
        r = 3 - abs(3 - y)
        for x in range(4 - r, 5 + r):
            img[y, x] = list(BRASS) + [255]
    img[3, 4] = list(BRASS_L) + [255]
    for y in range(7):
        r = 3 - abs(3 - y)
        img[y, 4 - r] = list(BRASS_D) + [255] if y > 3 else img[y, 4 - r]
        img[y, 4 + r] = list(BRASS_D) + [255]
    SPECS["diamond"] = {"border": [0, 0, 0, 0], "tiled": False}
    return img


def plate():
    """이름표(대화의 말하는 사람): 놋쇠 띠."""
    w, h = 16, 12
    img = canvas(w, h)
    ring(img, 0, EDGE, cut=1)
    fill(img, 1, BRASS)
    img[1, 2:w - 2] = list(BRASS_L) + [255]
    img[h - 2, 1:w - 1] = list(BRASS_D) + [255]
    img[1:h - 1, 1] = list(BRASS_L) + [255]
    SPECS["plate"] = {"border": [4, 4, 4, 4], "tiled": False}
    return img


def tab():
    """수첩의 탭(고른 탭은 종이색, 나머지는 가죽색 — 게임이 색을 입힌다): 위쪽 모서리만 깎은 흰 탭."""
    w, h = 16, 12
    img = canvas(w, h)
    img[:, :] = [255, 255, 255, 255]
    img[0, :] = list(EDGE) + [255]
    img[:, 0] = img[:, w - 1] = list(EDGE) + [255]
    img[0, 0] = img[0, w - 1] = img[1, 0] = img[1, w - 1] = img[0, 1] = img[0, w - 2] = [0, 0, 0, 0]
    img[1, 1] = img[1, w - 2] = list(EDGE) + [255]
    img[1, 2:w - 2] = [255, 255, 255, 255]
    img[2:, 1] = [236, 236, 236, 255]
    SPECS["tab"] = {"border": [4, 0, 4, 4], "tiled": False}
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    made = {"frame_dark": frame_dark(), "frame_paper": frame_paper(), "bar_frame": bar_frame(), "bar_fill": bar_fill(),
            "keycap": keycap(), "diamond": diamond(), "plate": plate(), "tab": tab()}
    for name, img in made.items():
        Image.fromarray(img, "RGBA").save(os.path.join(OUT, name + ".png"))
    with open(os.path.join(OUT, "ui.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"sprites": [dict(name=k, **v) for k, v in SPECS.items()]}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(len(made), "ui sprites ->", OUT)
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        row = Image.new("RGBA", (sum(i.shape[1] + 4 for i in made.values()), max(i.shape[0] for i in made.values())), (90, 110, 80, 255))
        x = 0
        for img in made.values():
            row.alpha_composite(Image.fromarray(img, "RGBA"), (x, 0))
            x += img.shape[1] + 4
        row.resize((row.width * 8, row.height * 8), Image.NEAREST).save(out)


if __name__ == "__main__":
    main()
