"""타일 맵 한 장을 게임을 띄우지 않고 그림으로 본다(저작 확인용). 게임과 같은 타일셋·배치물·잇는 규칙을 쓴다.

사용: python tools/world/preview_map.py <지역 id> <out.png> [배율] [--boxes] [--collide] [--crop c0,r0,c1,r1]
  data/world/*.json(모든 지역), data/tiles.json, assets/tiles, assets/props 를 읽는다.
  움직이는 배치물은 첫 프레임만 그린다. 사람·들짐승은 자리만 점으로 찍는다(초록 = 살필 것, 빨강 = 들짐승, 흰색 = 들머리).
  --collide(2026-11-23, 충돌 범위 검토): 걸을 수 없는 곳을 붉게 덮고, 둥근 막힘(빨강 = 막힘 반지름, 주황 = 주인공 발의
    중심이 들어갈 수 없는 범위 = 막힘 + 주인공 반지름 30)과 네모난 막힘을 그린다. 게임은 주인공 발의 '중심점'만 걷는 곳·막힘과
    견준다(CombatSim). 그림의 밑동과 주황 테가 어긋나면 사람이 그림 속으로 들어가거나 빈 땅에 막힌다.
  --crop: 칸 단위로 잘라 본다(왼쪽 위 기준).
"""
import json
import os
import sys

from PIL import Image, ImageDraw

from worldkit.catalog import all_areas

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main():
    area_id, out = sys.argv[1], sys.argv[2]
    scale = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 0.5
    cat = json.load(open(os.path.join(ROOT, "data", "tiles.json"), encoding="utf-8"))
    found = [a for a in all_areas() if a["id"] == area_id]
    if not found:
        raise SystemExit(f"지역 {area_id} 이 data/world/ 에 없다: {[a['id'] for a in all_areas()]}")
    area = found[0]
    rows = area["map"]["rows"]
    legend = {l["ch"]: l["terrain"] for l in area["map"]["legend"]}
    order = {t["id"]: t["order"] for t in cat["terrains"]}
    dot, tile = cat["dot"], cat["tile"]
    tp = tile // dot                       # 타일 한 칸(점)
    h, w = len(rows), len(rows[0])
    img = Image.new("RGBA", (w * tp, h * tp), (0, 0, 0, 255))

    def at(c, r):
        return order[legend[rows[max(0, min(h - 1, r))][max(0, min(w - 1, c))]]]

    used = sorted({legend[ch] for line in rows for ch in line}, key=lambda t: order[t])
    for k, name in enumerate(used):
        sheet = Image.open(os.path.join(ROOT, "assets", "tiles", f"terrain_{name}.png")).convert("RGBA")
        for j in range(h + 1):
            for i in range(w + 1):
                if k == 0:
                    mask = 15
                else:
                    o = order[name]
                    mask = (at(i - 1, j - 1) >= o) | (at(i, j - 1) >= o) << 1 | (at(i - 1, j) >= o) << 2 | (at(i, j) >= o) << 3
                if not mask:
                    continue
                phase = (i & 1) + 2 * (j & 1)
                cell = sheet.crop((mask * tp, phase * tp, (mask + 1) * tp, (phase + 1) * tp))
                img.alpha_composite(cell, (i * tp - tp // 2, j * tp - tp // 2)) if 0 <= i * tp - tp // 2 and 0 <= j * tp - tp // 2 else \
                    img.alpha_composite(cell.crop((max(0, tp // 2 - i * tp), max(0, tp // 2 - j * tp), tp, tp)),
                                        (max(0, i * tp - tp // 2), max(0, j * tp - tp // 2)))
    props = {p["id"]: p for p in cat["props"]}
    cache = {}
    boxes = []
    # 살필 것이 가진 물건(prop)도 함께 그린다.
    placed = list(area.get("objects", [])) + [{"kind": a["prop"], "x": a["x"], "y": a["y"], "flip": a.get("flip", False)}
                                              for a in area.get("actors", []) if a.get("prop")]
    for o in sorted(placed, key=lambda o: -o["y"]):
        p = props.get(o["kind"])
        if not p:
            continue
        if o["kind"] not in cache:
            cache[o["kind"]] = Image.open(os.path.join(ROOT, "assets", "props", o["kind"] + ".png")).convert("RGBA").crop((0, 0, p["w"], p["h"]))
        im = cache[o["kind"]]
        if o.get("flip"):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        x = int(o["x"] / dot - p["w"] / 2)
        y = int(h * tp - o["y"] / dot - p["h"] + p["sink"])
        img.alpha_composite(im, (max(0, x), max(0, y))) if x >= 0 and y >= 0 else None
        box = p.get("box") or []
        for k in range(0, len(box) - 3, 4):            # 네모난 막힘(붉은 테)
            bx = (o["x"] + box[k] * (-1 if o.get("flip") else 1) - box[k + 2] / 2) / dot     # 뒤집어 놓으면 dx 도 뒤집힌다(PlaceProp)
            by = h * tp - (o["y"] + box[k + 1] + box[k + 3]) / dot
            boxes.append((bx, by, bx + box[k + 2] / dot, by + box[k + 3] / dot))
    d = ImageDraw.Draw(img)
    if "--collide" in sys.argv:
        walk = Image.new("L", img.size, 0)
        dw = ImageDraw.Draw(walk)
        for r in area.get("walk", []):
            dw.rectangle((r["x"] / dot, h * tp - (r["y"] + r["h"]) / dot, (r["x"] + r["w"]) / dot, h * tp - r["y"] / dot), fill=255)
        red = Image.new("RGBA", img.size, (200, 30, 30, 0))
        red.putalpha(Image.eval(walk, lambda v: 0 if v else 110))       # 반투명으로 겹쳐 그 아래 그림이 보이게
        img.alpha_composite(red)
        d = ImageDraw.Draw(img)
        PLAYER_R = 30.0
        circles = []
        for o in placed:
            p = props.get(o["kind"])
            blk = (p or {}).get("block") or []
            sgn = -1 if o.get("flip") else 1
            for k in range(0, len(blk) - 2, 3):
                circles.append((o["x"] + blk[k] * sgn, o["y"] + blk[k + 1], blk[k + 2]))
        for a in area.get("actors", []):
            if a.get("radius", 0) > 0:
                circles.append((a["x"], a["y"], a["radius"]))
        for cx, cy, rr in circles:
            px, py = cx / dot, h * tp - cy / dot
            for rad, col in ((rr, (255, 40, 40, 255)), (rr + PLAYER_R, (255, 170, 40, 255))):
                q = rad / dot
                d.ellipse((px - q, py - q, px + q, py + q), outline=col)
        FOOT_R = 18.0 / dot          # 네모 막힘은 발 반지름 18만큼 부풀려 민다(CombatSim.FootRadius): 주황 테가 발 중심이 멈추는 선
        for b in boxes:
            d.rectangle(b, outline=(255, 40, 40, 255))
            d.rectangle((b[0] - FOOT_R, b[1] - FOOT_R, b[2] + FOOT_R, b[3] + FOOT_R), outline=(255, 170, 40, 255))
    if "--boxes" in sys.argv:
        for b in boxes:
            d.rectangle(b, outline=(255, 60, 60, 255))

    def mark(x, y, color):
        px, py = x / dot, h * tp - y / dot
        d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=color, outline=(0, 0, 0, 255))

    for a in area.get("actors", []):
        mark(a["x"], a["y"], (80, 255, 120, 255))
    for e in area.get("enemies", []):
        mark(e["x"], e["y"], (255, 70, 70, 255))
    for s in area.get("spawns", []):
        mark(s["x"], s["y"], (255, 255, 255, 255))
    for ex in area.get("exits", []):
        r = ex["rect"]
        d.rectangle((r["x"] / dot, h * tp - (r["y"] + r["h"]) / dot, (r["x"] + r["w"]) / dot, h * tp - r["y"] / dot), outline=(255, 255, 0, 255), width=2)
    for a in sys.argv:
        if a.startswith("--crop"):
            c0, r0, c1, r1 = [int(v) for v in sys.argv[sys.argv.index(a) + 1].split(",")]
            img = img.crop((c0 * tp, r0 * tp, c1 * tp, r1 * tp))
    img = img.resize((int(img.width * dot * scale), int(img.height * dot * scale)), Image.NEAREST)
    img.convert("RGB").save(out)
    print(area_id, f"{w}x{h}칸", img.size, "→", out)


if __name__ == "__main__":
    main()
