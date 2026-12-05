"""배치물의 자리를 검사한다: 제 땅 위에 섰는가, 큰 것끼리 그림이 겹치는가, 막힘끼리 파고드는가, 사람이 걸을 수 없는 데 섰는가.

사용: python tools/art/placement_check.py [지역 id ...]
  data/world/*.json(모든 지역)과 data/tiles.json 을 읽는다. 문제마다 한 줄, 끝에 개수. 문제가 있으면 종료 코드 1.
  그림을 새로 넣거나 맵을 고친 뒤 harmony_check(색·테·그림자)와 함께 돌린다(docs/08-art-rules.md 3.6절).
  보는 것(2026-11-22, 사용자 요청: 각도·자리·형태 검증):
   - 땅: 나무·덤불·풀포기는 풀밭(마른 것은 마른 풀밭), 밀 이삭은 밀밭, 그 밖의 서 있는 것은 물·벼랑·지붕·벽·허공 위에 서지 않는다.
   - 겹침: 키 큰 것(길등·이정표·나무·건물 같은 것)의 그림이 다른 키 큰 것의 그림을 크게 가리는가.
     길등이 나무 밑동 앞에 서서 나무에 꽂혀 보이던 일(2026-11-21), 길등이 쉼터 지붕 뒤로 솟아 지붕에서 자란 것처럼 보이던 일.
   - 막힘: 막힘 상자가 있는 것끼리 파고드는가.
   - 사람: 그림이 있는 사람이 걸을 수 없는 칸에 서 있는가.
   - 말과 그림(2026-11-23, 규정집 5.10): 살필 것(말이 있는 것)의 자리에 그 모습이 있는가. 제 배치물(prop)이 있거나,
     어떤 배치물의 그림 안(둘레 한 칸)에 있거나, 물가(물 칸에서 두 칸 안)여야 한다. 빈 땅을 살피면 무언가 있다고 말하던 일
     (앞마당의 바람개비 탑)을 잡는다. 일부러 그림이 없는 것은 NO_PICTURE 에 까닭과 함께 적는다.
   - 벼랑(2026-11-24, 규정집 5장 벼랑 항): 이웃 낯이 없는 한두 칸 앞면 토막(외톨이 낯). 앞면이 사람 키의 1.5배라 돌기둥처럼 선다.
     맵에서 worldkit.cliffs.fill_lone_faces 를 불러 메운다.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
from worldkit.catalog import all_areas  # noqa: E402
# 벽에 붙는 것(벽 타일 위에 서는 것이 맞다). 본채의 기둥·깃발은 벽면에 붙은 장식이다.
WALL_PARTS = {"door_house", "window_lit", "window_dark", "chimney", "hall_door", "hall_window", "door_wood", "stone_door",
              "stone_door_open", "door_lantern", "ladder", "pillar", "banner"}
SMALL = {"floor_crack_0", "floor_crack_1", "floor_crack_2", "ash_prints", "ash_prints_v", "grain_spill", "grass_tuft", "dry_tuft", "wheat_clump", "reeds", "bush", "bush_dry", "glass_pile", "boulder", "rock_flat", "camp_ring", "sheaf",
         "fern", "planter", "sacks", "barrel", "fence_post", "firewood", "chest"}
GROUND = {"tree": {"grass", "wheat"}, "bush": {"grass"}, "grass_tuft": {"grass", "flagstone"}, "dry_tuft": {"drygrass"},
          "bush_dry": {"drygrass"}, "wheat_clump": {"wheat"}, "reeds": {"sand", "drygrass"}}
NEVER = {"water", "cliff", "void", "roof_tile", "roof_thatch", "wall_timber", "wall_stone"}
WALKABLE = {"dirt", "grass", "cobble", "drygrass", "flagstone", "woodfloor", "darkfloor", "sand"}
# 일부러 제 그림이 없는 살필 것과 그 까닭
NO_PICTURE = {
    "vista": "울타리 너머의 풍경을 내려다보는 자리(울타리가 그림이다)",
    "tower_far": "돌계단에서 올려다보는 앞마당의 탑(그림을 기다린다)",
}


def lone_faces(rows, cliff):
    """이웃 낯(위아래 네 줄 안의 옆 열)이 없는 한두 칸 앞면 토막의 (칸, 줄, 길이)."""
    H, W = len(rows), len(rows[0])
    face = lambda c, r: 0 <= r < H - 1 and 0 <= c < W and rows[r][c] in cliff and rows[r + 1][c] not in cliff
    out = []
    for r in range(H - 1):
        c = 0
        while c < W:
            if not face(c, r):
                c += 1
                continue
            s = c
            while c < W and face(c, r):
                c += 1
            if c - s <= 2 and not any(face(s - 1, rr) or face(c, rr) for rr in range(r - 4, r + 5)):
                out.append((s, r, c - s))
    return out


def apart(a, b):
    """조건이 서로 반대라 함께 나오지 않는 둘인가(예: 켜진 등 if "!threat_hit", 꺼진 등 if "threat_hit"). 둘은 겹쳐도 된다."""
    ia, ib = a.get("if", "") or "", b.get("if", "") or ""
    return bool(ia) and bool(ib) and (ia == "!" + ib or ib == "!" + ia)


def main():
    want = set(sys.argv[1:])
    cat = json.load(open(os.path.join(ROOT, "data", "tiles.json"), encoding="utf-8"))
    props = {p["id"]: p for p in cat["props"]}
    dot, tile = cat["dot"], cat["tile"]
    issues = []
    for area in all_areas():
        if want and area["id"] not in want or not area.get("map", {}).get("rows"):
            continue
        rows = area["map"]["rows"]
        leg = {l["ch"]: l["terrain"] for l in area["map"]["legend"]}
        H, W = len(rows), len(rows[0])

        def terrain(x, y):
            c, r = int(x // tile), H - 1 - int(y // tile)
            if 0 <= c < W and 0 <= r < H:
                return leg[rows[r][c]]
            return "void"

        objs = []
        for o in area["objects"]:
            p = props.get(o["kind"])
            if p is None:
                continue
            w, h = p["w"] * dot, p["h"] * dot
            base_y = o["y"]
            top = base_y - p.get("sink", 0) * dot + h          # 그림의 위 끝(맵 좌표, y 는 위로)
            objs.append(dict(o, p=p, rect=(o["x"] - w / 2, base_y - p.get("sink", 0) * dot, o["x"] + w / 2, top)))
        # 땅
        for o in objs:
            k, t = o["kind"], terrain(o["x"], o["y"] + 2)
            if k.startswith(("cap_", "win_")):        # 방의 벽 윗면·그늘, 건물 그림 위에 겹치는 밤의 창
                continue
            if k.startswith("bld_"):                  # 한 장짜리 건물은 제 그림이 덮은 칸(벽) 위에 선다
                if not terrain(o["x"], o["y"] + 4).startswith(("wall", "roof")):
                    issues.append((area["id"], "땅", f"{k} 가 벽이 아닌 {t} 에 있다", o["x"], o["y"]))
                continue
            if k.startswith("roof_"):                 # 건물의 지붕 한 장은 지붕 칸 위에 선다
                if not terrain(o["x"], o["y"] + 2).startswith("roof"):
                    issues.append((area["id"], "땅", f"{k} 가 지붕이 아닌 {t} 에 있다", o["x"], o["y"]))
                continue
            if k.startswith("cliff_drop_"):          # 낭떠러지 면은 땅 아래 벼랑 칸에 깔린다
                if terrain(o["x"], o["y"] + 2) != "cliff":
                    issues.append((area["id"], "땅", f"{k} 가 벼랑이 아닌 {t} 에 있다", o["x"], o["y"]))
                continue
            if k.startswith(("cliff_face_", "cliff_ramp_")):          # 벼랑 앞면(어깨 판 포함)은 벼랑 칸 위에 그린다(그 아랫변에 선다)
                if terrain(o["x"], o["y"] + 2) != "cliff":
                    issues.append((area["id"], "땅", f"{k} 가 벼랑의 아랫변이 아닌 {t} 에 있다", o["x"], o["y"]))
                continue
            if k in GROUND and t not in GROUND[k]:
                issues.append((area["id"], "땅", f"{k} 가 {t} 위에 있다", o["x"], o["y"]))
            elif k not in WALL_PARTS and t in NEVER:
                issues.append((area["id"], "땅", f"{k} 가 {t} 위에 있다", o["x"], o["y"]))
        # 겹침: 키 큰 것끼리. 뒤(밑동이 위쪽)에 선 것의 그림을 앞의 것이 얼마나 가리는가
        # 벼랑 앞면은 벽처럼 뒤에 서는 것이라 겹침을 재지 않는다(길등이 벼랑 벽 앞에 서는 것은 자연스럽다).
        # 낭떠러지 면(cliff_drop_)은 땅에 깔린 것(늘 맨 뒤)이라 건물이 덮어도 된다.
        tall = [o for o in objs if o["kind"] not in SMALL and o["kind"] not in WALL_PARTS and not o["kind"].startswith(("cliff_face_", "cliff_ramp_", "cliff_drop_", "roof_", "win_"))
                and o["p"]["h"] * dot >= 90]
        for i, a in enumerate(tall):
            for b in tall[i + 1:]:
                if apart(a, b):
                    continue
                ax0, ay0, ax1, ay1 = a["rect"]
                bx0, by0, bx1, by1 = b["rect"]
                ix = min(ax1, bx1) - max(ax0, bx0)
                iy = min(ay1, by1) - max(ay0, by0)
                if ix <= 0 or iy <= 0:
                    continue
                back, front = (a, b) if a["y"] > b["y"] else (b, a)
                bx0, by0, bx1, by1 = back["rect"]
                share = ix * iy / float((bx1 - bx0) * (by1 - by0))
                # 나무의 우듬지는 넓어서 조금 겹치는 일이 흔하다. 길등·이정표처럼 가는 것이 넓은 것 앞뒤로 겹치면 작은 몫도 눈에 띈다.
                thin = {"lamp_lit", "lamp_dark", "lamp_empty", "signpost", "pillar", "banner"}
                limit = 0.06 if back["kind"] in thin or front["kind"] in thin else 0.22
                if share > limit and abs(a["y"] - b["y"]) > 4:
                    issues.append((area["id"], "겹침", f"{front['kind']} 가 {back['kind']} 를 {share:.0%} 가린다",
                                   front["x"], front["y"]))
        # 막힘(2026-11-23 고침): 게임(AreaScene.PlaceProp)과 같게 잡는다. 네모는 [dx,dy,w,h] 여러 개이고 밑동+dy 에서 위로 h,
        # 둥근 막힘 [dx,dy,r] 도 본다(예전에는 네모 하나만, 그것도 밑동 가운데에서 위아래로 반씩 잡아 덤불·나무의 겹침을 놓쳤다).
        def shapes(o):
            p, s_ = o["p"], (-1 if o.get("flip") else 1)
            out = []
            box = p.get("box") or []
            for k in range(0, len(box) - 3, 4):
                dx, dy, w, h = box[k:k + 4]
                out.append((o["x"] + dx * s_ - w / 2, o["y"] + dy, o["x"] + dx * s_ + w / 2, o["y"] + dy + h))
            blk = p.get("block") or []
            for k in range(0, len(blk) - 2, 3):
                dx, dy, r = blk[k:k + 3]
                out.append((o["x"] + dx * s_ - r, o["y"] + dy - r, o["x"] + dx * s_ + r, o["y"] + dy + r))
            return out
        solid = [(o, shapes(o)) for o in objs]
        solid = [(o, sh) for o, sh in solid if sh]
        for i, (a, sa) in enumerate(solid):
            for b, sb in solid[i + 1:]:
                if abs(a["x"] - b["x"]) > 1200 or abs(a["y"] - b["y"]) > 1200 or apart(a, b):
                    continue
                if any(min(r1[2], r2[2]) - max(r1[0], r2[0]) > 6 and min(r1[3], r2[3]) - max(r1[1], r2[1]) > 6 for r1 in sa for r2 in sb):
                    issues.append((area["id"], "막힘", f"{a['kind']} 와 {b['kind']} 의 막힘이 파고든다", a["x"], a["y"]))
        # 말과 그림
        for a in area.get("actors", []):
            if a.get("sprite") or a.get("prop") or not a.get("talks") or a["id"] in NO_PICTURE:
                continue
            x, y = a["x"], a["y"]
            seen = any(o["rect"][0] - tile <= x <= o["rect"][2] + tile and o["rect"][1] - tile <= y <= o["rect"][3] + tile
                       for o in objs if not o["kind"].startswith(("cliff_", "cap_", "win_")) and o["kind"] not in ("grass_tuft", "dry_tuft", "wheat_clump"))
            wet = any(terrain(x + dx * tile, y + dy * tile) == "water" for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2))
            if not seen and not wet:
                issues.append((area["id"], "말", f"살필 것 {a['id']}({a.get('name', '')}) 의 자리에 그림이 없다", x, y))
        # 벼랑: 외톨이 낯
        cliff = {ch for ch, t in leg.items() if t == "cliff"}
        if cliff:
            for c, r, n in lone_faces(rows, cliff):
                issues.append((area["id"], "벼랑", f"이웃 없는 {n}칸 앞면 토막(돌기둥처럼 선다) 줄 {r}", c * tile + tile / 2, (H - 1 - r) * tile))
        # 사람
        for a in area.get("actors", []):
            if a.get("sprite") and terrain(a["x"], a["y"]) not in WALKABLE:
                issues.append((area["id"], "사람", f"{a['id']} 가 {terrain(a['x'], a['y'])} 위에 서 있다", a["x"], a["y"]))
    for area_id, kind, text, x, y in issues:
        print(f"{area_id:16s} {kind:3s} {text}  (x={x:.0f} y={y:.0f}, 칸 {x / tile:.1f})")
    print(f"문제 {len(issues)}개")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
