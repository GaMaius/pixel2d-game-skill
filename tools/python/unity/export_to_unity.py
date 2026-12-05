"""저장소의 엔진 독립 자료를 Unity 프로젝트로 내보낸다.

사용: python tools/unity/export_to_unity.py
- data/**                      → ArcanaUnity/Assets/StreamingAssets/data/**  (그대로 복사)
- assets/sprites/<묶음>/*.png  → ArcanaUnity/Assets/Resources/Sprites/<묶음>/
- assets/backgrounds/*.png     → ArcanaUnity/Assets/Resources/Backgrounds/
- assets/sprites/<묶음>/<묶음>.json → 같은 곳에 Unity JsonUtility 가 읽는 형태로 변환
  (clips 를 사전에서 배열로, cell 을 항상 [가로, 세로]로, phases 를 startup/active/recovery 배열로)
"""
import io
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UNITY = os.path.join(ROOT, "ArcanaUnity", "Assets")


def export_data():
    src = os.path.join(ROOT, "data")
    dst = os.path.join(UNITY, "StreamingAssets", "data")
    have = set()
    for base, _dirs, files in os.walk(src):
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), src)
            have.add(os.path.normcase(rel))
            out = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copyfile(os.path.join(base, f), out)
            print("data", rel)
    # 거울: data/ 에서 사라진 파일은 사본에서도 지운다(게임이 폴더의 파일을 모두 읽으므로 옛 파일이 남으면 두 번 읽힌다).
    for base, _dirs, files in os.walk(dst):
        for f in files:
            if f.endswith(".meta"):
                continue
            rel = os.path.relpath(os.path.join(base, f), dst)
            if os.path.normcase(rel) not in have:
                for p in (os.path.join(base, f), os.path.join(base, f) + ".meta"):
                    if os.path.exists(p):
                        os.remove(p)
                print("data 지움", rel)


def pair(v):
    return [int(v), int(v)] if isinstance(v, (int, float)) else [int(v[0]), int(v[1])]


# 아직 고전 굵기로 다시 그리지 않은 묶음: 내보낼 때 기계로 점 격자에 옮긴다(docs/08-art-rules.md 2절).
# 덩어리가 큰 것은 버티지만 작은 것은 거칠다. 제대로 다시 그리면 이 목록에서 뺀다.
DOTIFY = {"eater", "dummy", "props"}
DOT_K = 2          # tools/dots/dots.py 의 DOT 과 같다


def dotified(png, cell):
    """시트의 칸마다 점 격자로 옮긴다(제 색을 지킨다). 칸의 크기는 점 크기의 배수로 맞춘다(오른쪽·아래를 비워 늘린다)."""
    import numpy as np
    from PIL import Image
    sys.path.insert(0, os.path.join(ROOT, "tools", "dots"))
    import dots
    k = dots.DOT
    im = np.array(Image.open(png).convert("RGBA"))
    cw, ch = cell
    nw, nh = (cw + k - 1) // k, (ch + k - 1) // k
    cols, rows = im.shape[1] // cw, im.shape[0] // ch
    pads = []
    for r in range(rows):
        for c in range(cols):
            pad = np.zeros((nh * k, nw * k, 4), np.uint8)
            pad[:ch, :cw] = im[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            pads.append(pad)
    snapped = dots.snap(pads, colors=24, k=k)
    out = np.zeros((rows * nh, cols * nw, 4), np.uint8)
    for i, d in enumerate(snapped):
        r, c = divmod(i, cols)
        out[r * nh:(r + 1) * nh, c * nw:(c + 1) * nw] = d
    return Image.fromarray(out, "RGBA"), [nw, nh], k


def export_sprites():
    src = os.path.join(ROOT, "assets", "sprites")
    for name in sorted(os.listdir(src)):
        meta_path = os.path.join(src, name, name + ".json")
        if not os.path.exists(meta_path):
            continue
        dst = os.path.join(UNITY, "Resources", "Sprites", name)
        os.makedirs(dst, exist_ok=True)
        meta = json.load(io.open(meta_path, encoding="utf-8"))
        out = {"cell": pair(meta.get("cell", 64)), "pivot": [float(x) for x in meta.get("pivot", [32, 32])],
               "display_scale": float(meta.get("display_scale", 2)), "clips": []}
        # 예전 그림(화면 픽셀 단위, display_scale 1)만 점 격자로 옮긴다. 새로 만든 묶음은 이미 점 단위다(display_scale 2).
        dot = name in DOTIFY and float(meta.get("display_scale", 2)) == 1
        if dot:
            out["pivot"] = [v / float(DOT_K) for v in out["pivot"]]
            out["display_scale"] *= DOT_K
        for clip, info in meta.get("clips", {}).items():
            png = os.path.join(src, name, f"{name}_{clip}.png")
            if not os.path.exists(png):
                continue
            if dot:
                img, ncell, _k = dotified(png, pair(info.get("cell", meta.get("cell", 64))))
                img.save(os.path.join(dst, f"{name}_{clip}.png"))
                if "cell" not in info:
                    out["cell"] = ncell
            else:
                shutil.copyfile(png, os.path.join(dst, f"{name}_{clip}.png"))
                # 법선 그림(tools/dots/normals.py)이 있으면 함께 보낸다. 없어진 것은 지운다.
                npng, ndst = png[:-4] + "_n.png", os.path.join(dst, f"{name}_{clip}_n.png")
                if os.path.exists(npng):
                    shutil.copyfile(npng, ndst)
                elif os.path.exists(ndst):
                    os.remove(ndst)
            c = {"name": clip, "frames": int(info.get("frames", 1)), "loop": bool(info.get("loop", False)),
                 "fps": float(info.get("fps", 0)), "hit": float(info.get("hit", 0.5))}
            if "cell" in info:
                c["cell"] = [(v + DOT_K - 1) // DOT_K for v in pair(info["cell"])] if dot else pair(info["cell"])
            if "pivot" in info:
                c["pivot"] = [float(x) / (DOT_K if dot else 1.0) for x in info["pivot"]]
            ph = info.get("phases")
            if ph:
                c["startup"] = ph.get("startup", [0])
                c["active"] = ph.get("active", [0])
                c["recovery"] = ph.get("recovery", [0])
            if "hand" in info and not dot:
                c["hand"] = [float(v) for v in info["hand"]]     # 손바닥 자리(줄마다 프레임마다 x, y — 칸 좌표, 위에서)
            out["clips"].append(c)
        io.open(os.path.join(dst, name + ".json"), "w", encoding="utf-8", newline="\n").write(
            json.dumps(out, ensure_ascii=False, indent=2) + "\n")
        print("sprites", name, [c["name"] for c in out["clips"]])


def export_backgrounds():
    src = os.path.join(ROOT, "assets", "backgrounds")
    if not os.path.isdir(src):
        return
    dst = os.path.join(UNITY, "Resources", "Backgrounds")
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith(".png"):
            shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
            print("background", f)


def export_flat(folder, target, exts=(".png",)):
    """assets/<folder>/*.png 을 Resources/<target>/ 로 그대로 복사한다(타일셋, 배치물, UI 재료)."""
    src = os.path.join(ROOT, "assets", folder)
    if not os.path.isdir(src):
        return
    dst = os.path.join(UNITY, "Resources", target)
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith(exts):
            shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
            print(folder, f)


export_flat("tiles", "Tiles")
export_flat("props", "Props")
export_flat("ui", "UI", (".png", ".json"))
export_flat("sfx", "Sfx", (".wav",))                # tools/audio/build_sfx.py: sfxr(jsfxr) 효과음       # tools/ui/build_ui.py: 창틀·게이지·키 모자
export_data()
export_sprites()
export_backgrounds()
