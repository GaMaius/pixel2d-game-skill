"""-arcanaDemo 가 저장한 화면들에서 주인공 주변만 잘라 방향별로 모은 검수용 그림을 만든다.
사용: python tools/unity/demo_montage.py <demo 폴더> <out 접두어>
결과: <접두어>_a.png (방향 0~3), <접두어>_b.png (방향 4~7). 줄 = 방향(0=오른쪽, 반시계), 칸 = 동작 순서.
파일 이름: dir<k>_<순번>_<동작>_<x>_<y>.png (x, y 는 1920×1080 기준 주인공 발밑의 화면 좌표)
"""
import glob
import os
import re
import sys

from PIL import Image

src, prefix = sys.argv[1], sys.argv[2]
HALF_W, UP, DOWN = 130, 190, 50
files = {}
for p in glob.glob(os.path.join(src, "dir*.png")):
    m = re.match(r"dir(\d)_(\d)_(.+)_(-?\d+)_(-?\d+)\.png", os.path.basename(p))
    if m:
        files[(int(m.group(1)), int(m.group(2)))] = (p, int(m.group(4)), int(m.group(5)))
steps = sorted({k[1] for k in files})
cw, ch = HALF_W * 2, UP + DOWN
for part, dirs in (("a", range(0, 4)), ("b", range(4, 8))):
    sheet = Image.new("RGB", (cw * len(steps), ch * 4), (0, 0, 0))
    for r, k in enumerate(dirs):
        for c, st in enumerate(steps):
            if (k, st) not in files:
                continue
            p, x, y = files[(k, st)]
            im = Image.open(p).convert("RGB")
            sx, sy = im.width / 1920.0, im.height / 1080.0
            box = (int((x - HALF_W) * sx), int((y - UP) * sy), int((x + HALF_W) * sx), int((y + DOWN) * sy))
            sheet.paste(im.crop(box).resize((cw, ch), Image.NEAREST), (c * cw, r * ch))
    sheet.save(f"{prefix}_{part}.png")
    print("wrote", f"{prefix}_{part}.png", sheet.size)
