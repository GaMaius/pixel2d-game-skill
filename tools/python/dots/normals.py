"""인물 그림 묶음에서 법선 그림(normal map)을 만든다: 점마다 "이 면이 어느 쪽을 보는가".
게임이 빛이 오는 쪽의 면을 밝게, 반대쪽을 어둡게 한다(명암이 빛을 따라 움직인다 — docs/11 7절).

사용: python tools/dots/normals.py hero35 [묶음 ...] [--preview out.png]
만드는 것: assets/sprites/<묶음>/<묶음>_<동작>_n.png (본 그림과 같은 크기·같은 칸)

만드는 법(공개 도구 Laigter 가 하는 일과 같은 원리를 도트 그림에 맞춰 줄였다):
  높이 = 가장자리에서 안으로 들어갈수록 솟는 둥근 덩어리(실루엣까지의 거리, 7점에서 멈춤) + 밝기의 잔 굴곡(조금)
  법선 = 그 높이의 기울기. 도트 그림에서는 큰 덩어리의 꼴만 믿을 수 있어(잔 무늬의 법선은 지저분하다) 밝기의 몫은 작게 둔다.
칸과 칸 사이는 투명이라 서로 번지지 않는다. 법선은 색이 아니라 수이므로 게임이 sRGB 로 읽지 않게 한다(SpriteImportRules: *_n.png).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RADIUS = 7.0        # 가장자리에서 이만큼 들어가면 평평해진다(점)
DETAIL = 0.9        # 밝기의 잔 굴곡이 높이에 보태는 몫(점)
STRENGTH = 1.5      # 기울기를 법선으로 바꿀 때의 세기


def normal_map(rgba):
    a = rgba[..., 3] > 0
    if not a.any():
        return np.zeros(rgba.shape[:2] + (4,), np.uint8)
    dist = np.minimum(ndimage.distance_transform_edt(a), RADIUS) / RADIUS            # 0 가장자리 ~ 1 안쪽
    bulge = np.sqrt(np.clip(1.0 - (1.0 - dist) ** 2, 0.0, 1.0)) * RADIUS             # 둥근 단면
    lum = (rgba[..., 0] * 0.3 + rgba[..., 1] * 0.59 + rgba[..., 2] * 0.11) / 255.0
    lum = ndimage.gaussian_filter(np.where(a, lum, 0.0), 1.0)
    height = ndimage.gaussian_filter(bulge + lum * DETAIL, 0.8)
    gy, gx = np.gradient(height)                 # gy: 아래로 갈수록 +
    nx, ny, nz = -gx * STRENGTH, gy * STRENGTH, np.ones_like(height)       # 그림의 위쪽이 +y
    n = np.sqrt(nx * nx + ny * ny + nz * nz)
    out = np.zeros(rgba.shape[:2] + (4,), np.uint8)
    out[..., 0] = np.clip((nx / n * 0.5 + 0.5) * 255.0 + 0.5, 0, 255)
    out[..., 1] = np.clip((ny / n * 0.5 + 0.5) * 255.0 + 0.5, 0, 255)
    out[..., 2] = np.clip((nz / n * 0.5 + 0.5) * 255.0 + 0.5, 0, 255)
    out[..., 3] = np.where(a, 255, 0)
    out[~a, :3] = (128, 128, 255)
    return out


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    preview = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    if preview in args:
        args.remove(preview)
    made = 0
    for name in args:
        folder = os.path.join(ROOT, "assets", "sprites", name)
        for f in sorted(os.listdir(folder)):
            if not f.endswith(".png") or f.endswith("_n.png"):
                continue
            rgba = np.array(Image.open(os.path.join(folder, f)).convert("RGBA"))
            Image.fromarray(normal_map(rgba)).save(os.path.join(folder, f[:-4] + "_n.png"))
            made += 1
    print("법선 그림", made, "장")
    if preview and args:
        folder = os.path.join(ROOT, "assets", "sprites", args[0])
        f = [x for x in sorted(os.listdir(folder)) if "idle_carry.png" in x or x.endswith("_idle.png")][0]
        a = Image.open(os.path.join(folder, f)).convert("RGBA")
        b = Image.open(os.path.join(folder, f[:-4] + "_n.png")).convert("RGBA")
        w, h = min(a.width, 416), min(a.height, 216)
        sheet = Image.new("RGBA", (w, h * 2), (70, 110, 60, 255))
        sheet.alpha_composite(a.crop((0, 0, w, h)), (0, 0))
        sheet.alpha_composite(b.crop((0, 0, w, h)), (0, h))
        sheet.convert("RGB").resize((w * 3, h * 6), Image.NEAREST).save(preview)


if __name__ == "__main__":
    main()
