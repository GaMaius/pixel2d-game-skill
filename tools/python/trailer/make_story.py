"""이야기 영상: 아르카나의 이야기를 처음부터 엔딩까지 몇 분 안에 훑는다.

세계의 바탕과 1막~엔딩(아직 기획)은 글 판, 서막·첫 지역(만들어져 있다)은 게임 안 녹화와 화면에 자막. 편집 표는 story_edit.py.

트레일러(make_trailer.py)와 같은 길을 쓴다:
  1) 녹화   builds/unity/Arcana.exe -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 -arcanaTrailer <녹화 폴더>
           (트레일러 장면 01~15 와 이야기 장면 s01~s11. GameRoot.Trailer.cs 의 StoryShots)
  2) 편집   python tools/trailer/make_story.py <녹화 폴더> <화면 폴더> <결과 폴더> [--cards]
           화면 폴더: 확인 스크립트의 결과 폴더(play/*.png, tour0/*.png). --cards 는 글 판만 낱장으로(글자 배치 보기)
  3) 묶기   unity run ArcanaUnity -- -executeMethod Arcana.EditorTools.TrailerEncoder.Encode -trailerDir <결과> -trailerOut <결과>/arcana_story.mp4
장면은 기계가 미리 정한 대로 움직인 것이다(사람의 플레이가 아니다).
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_trailer import (FONT_B, FONT_M, FPS, GOLD, H, PAPER, W, XF, card_image, fade, font,  # noqa: E402
                          frame_files, soundtrack, spaced_text)
from story_edit import EDIT as RAW, ENDINGS, ENDINGS_NOTE, ISLAND, LANDS, VILLAGE  # noqa: E402

SOFT = (222, 212, 190)
MAXW = 1640                     # 글 판 한 줄의 가장 넓은 폭(픽셀)


def reading_time(seg):
    """글의 양으로 정한 길이: 1초에 16자 남짓 + 1.4초, 적어도 5초."""
    chars = sum(len(s.lstrip("#")) for s in seg[1]) + len(seg[4])
    return round(max(5.0, 1.4 + chars / 16.0), 1)


EDIT = [s if s[3] is not None else s[:3] + (reading_time(s),) + s[4:] for s in RAW]


def imread(path):
    """한글이 든 경로도 읽는다(cv2.imread 는 윈도우에서 한글 경로를 못 연다). 없으면 멈춘다."""
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR) if os.path.exists(path) else None
    if img is None:
        sys.exit(f"화면이 없다: {path}")
    return img


def dim_backdrop(path, k=0.24):
    """게임 화면을 흐리고 어둡게(글 판의 배경). 가장자리의 체력 막대·조작 안내는 잘라 내고, 가장자리를 더 어둡게."""
    img = imread(path)
    h, w = img.shape[:2]
    img = img[int(h * 0.12):int(h * 0.92), int(w * 0.1):int(w * 0.9)]
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32)
    img = cv2.GaussianBlur(img, (0, 0), 7)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vig = np.clip(1.15 - 0.55 * r, 0.25, 1.0)[..., None]
    return img * k * vig + 6.0


def fitted(draw, text, face, size, width=MAXW):
    """폭에 맞게 글자 크기를 줄인 글꼴."""
    while size > 20 and draw.textlength(text, font=font(face, size)) > width:
        size -= 2
    return font(face, size), size


def shadowed(draw, xy, text, fnt, fill, anchor="mm"):
    draw.text((xy[0] + 2, xy[1] + 3), text, font=fnt, fill=(0, 0, 0), anchor=anchor)
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)


def head(draw, heading, y, tag):
    """금빛 머리글과 밑줄, 오른쪽 위의 꼬리표("기획")."""
    draw.text((W / 2, y), heading, font=font(FONT_M, 32), fill=GOLD, anchor="mm")
    draw.line([(W / 2 - 60, y + 34), (W / 2 + 60, y + 34)], fill=GOLD, width=2)
    if tag:
        f = font(FONT_M, 24)
        tw = draw.textlength(tag, font=f)
        draw.rounded_rectangle([W - 96 - tw, 52, W - 64, 92], radius=8, outline=GOLD, width=2)
        draw.text((W - 80 - tw / 2, 72), tag, font=f, fill=GOLD, anchor="mm")


def text_card(lines, backdrop, heading, tag):
    """머리글 아래 줄들. "#" 로 시작하는 줄은 굵고 크게, 나머지는 보통 크기. 굵은 줄 앞은 조금 더 띄운다."""
    base = Image.fromarray(np.clip(backdrop, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    rows = []
    for i, line in enumerate(lines):
        big = line.startswith("#")
        text = line.lstrip("#")
        fnt, size = fitted(d, text, FONT_B if big else FONT_M, 48 if big else 34)
        gap = 0 if i == 0 else (40 if big else 24)
        rows.append((text, fnt, size, gap, PAPER if big else SOFT))
    block = sum(r[2] + r[3] for r in rows)
    y = H / 2 - block / 2 + 36
    head(d, heading, y - 96, tag)
    for text, fnt, size, gap, col in rows:
        y += gap
        shadowed(d, (W / 2, y + size / 2), text, fnt, col)
        y += size
    return np.array(base).astype(np.float32)


def chapter_card(title, sub, backdrop):
    base = Image.fromarray(np.clip(backdrop, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    spaced_text(d, (W / 2, H / 2 - 20), title, font(FONT_B, 76), PAPER, 6)
    d.line([(W / 2 - 180, H / 2 + 42), (W / 2 + 180, H / 2 + 42)], fill=GOLD, width=2)
    d.text((W / 2, H / 2 + 84), sub, font=font(FONT_M, 32), fill=GOLD, anchor="mm")
    return np.array(base).astype(np.float32)


def panel(base, box, alpha=150):
    """어두운 반투명 판(둥근 네모)."""
    over = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(over).rounded_rectangle(box, radius=14, fill=(10, 9, 12, alpha), outline=GOLD + (120,), width=2)
    return Image.alpha_composite(base.convert("RGBA"), over).convert("RGB")


def map_card(backdrop, heading, tag):
    """세 대륙과 가운데 섬. 엘리안–노르하임·엘리안–사하르 항로와, 셋에서 귀환도로 가는 뱃길."""
    base = Image.fromarray(np.clip(backdrop, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    pts = {name: (x, y) for name, x, y, _, _ in LANDS}
    ix, iy = ISLAND[1], ISLAND[2]
    names = [n for n, *_ in LANDS]
    for a, b in ((names[1], names[0]), (names[1], names[2])):
        d.line([pts[a], pts[b]], fill=(150, 125, 80), width=3)
    for n in names:
        x, y = pts[n]
        for t in np.linspace(0.08, 0.92, 12):                     # 점선: 귀환도로 가는 뱃길
            d.ellipse([x + (ix - x) * t - 3, y + (iy - y) * t - 3, x + (ix - x) * t + 3, y + (iy - y) * t + 3], fill=GOLD)
    for name, x, y, answer, line in LANDS:
        base = panel(base, [x - 330, y - 78, x + 330, y + 78], 255)     # 뱃길 선이 글 밑으로 지나가지 않게 불투명
        d = ImageDraw.Draw(base)
        d.text((x, y - 42), name, font=font(FONT_B, 36), fill=PAPER, anchor="mm")
        d.text((x, y + 4), f"\"{answer}\"", font=font(FONT_M, 30), fill=GOLD, anchor="mm")
        f, _ = fitted(d, line, FONT_M, 22, 620)
        d.text((x, y + 46), line, font=f, fill=SOFT, anchor="mm")
    base = panel(base, [ix - 120, iy - 44, ix + 120, iy + 44], 200)
    d = ImageDraw.Draw(base)
    d.text((ix, iy - 14), ISLAND[0], font=font(FONT_B, 30), fill=PAPER, anchor="mm")
    d.text((ix, iy + 22), ISLAND[3], font=font(FONT_M, 22), fill=GOLD, anchor="mm")
    head(d, heading, 120, tag)
    d.text((W / 2, 190), "빌린 불이 꺼져 간다. 어떻게 할 것인가.", font=font(FONT_M, 30), fill=SOFT, anchor="mm")
    return np.array(base).astype(np.float32)


def wrap(draw, text, fnt, width):
    """띄어쓰기 자리에서 줄을 나눈다."""
    out, cur = [], ""
    for word in text.split(" "):
        test = (cur + " " + word).strip()
        if cur and draw.textlength(test, font=fnt) > width:
            out.append(cur)
            cur = word
        else:
            cur = test
    return out + ([cur] if cur else [])


def endings_card(backdrop, heading, tag):
    """세 갈래를 나란히: 이름, 누구의 길, 하는 일·얻는 것·잃는 것."""
    base = Image.fromarray(np.clip(backdrop, 0, 255).astype(np.uint8))
    cols = [W / 2 - 600, W / 2, W / 2 + 600]
    for cx in cols:
        base = panel(base, [cx - 280, 230, cx + 280, 900])
    d = ImageDraw.Draw(base)
    body = font(FONT_M, 26)
    for cx, (name, whose, does, gain, loss) in zip(cols, ENDINGS):
        d.text((cx, 290), name, font=font(FONT_B, 54), fill=PAPER, anchor="mm")
        d.text((cx, 348), whose, font=font(FONT_M, 28), fill=GOLD, anchor="mm")
        y = 400
        for label, text in (("하는 일", does), ("얻는 것", gain), ("잃는 것", loss)):
            d.text((cx - 240, y), label, font=font(FONT_B, 24), fill=GOLD, anchor="lm")
            y += 38
            for ln in wrap(d, text, body, 490):
                d.text((cx - 240, y), ln, font=body, fill=SOFT, anchor="lm")
                y += 38
            y += 26
    head(d, heading, 130, tag)
    f, _ = fitted(d, ENDINGS_NOTE, FONT_M, 28)
    shadowed(d, (W / 2, 960), ENDINGS_NOTE, f, SOFT)
    return np.array(base).astype(np.float32)


def caption_plate(text, sub, at_top=False):
    """자막(RGBA): 글 뒤에 어두운 받침판을 깐다. 트레일러의 어둠 띠(make_trailer.caption_layer)는 밝은 풀밭·책장 위에서
    금빛 작은 글이 읽히지 않았다(2026-11-24 이야기 영상). at_top: 게임의 대화 상자가 아래에 뜨는 토막은 위에."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fm, _ = fitted(d, text, FONT_B, 46, 1700)
    fs, _ = fitted(d, sub, FONT_M, 28, 1700) if sub else (None, 0)
    width = max(d.textlength(text, font=fm), d.textlength(sub, font=fs) if sub else 0) + 90
    height = 112 if sub else 76
    top = 34 if at_top else H - 34 - height
    d.rounded_rectangle([W / 2 - width / 2, top, W / 2 + width / 2, top + height], radius=14, fill=(12, 10, 14, 190))
    y_main = top + (36 if sub else height / 2)
    d.text((W / 2 + 2, y_main + 2), text, font=fm, fill=(0, 0, 0, 200), anchor="mm")
    d.text((W / 2, y_main), text, font=fm, fill=(250, 244, 230, 255), anchor="mm")
    if sub:
        d.text((W / 2, top + 82), sub, font=fs, fill=GOLD + (255,), anchor="mm")
    a = np.array(layer).astype(np.float32)
    return a[..., :3], a[..., 3:] / 255.0


def timeline():
    out, t = [], 0.0
    for seg in EDIT:
        out.append((t, seg))
        t += seg[3] - XF
    return out, t + XF


def board(seg, shots):
    """글 판·지도·결말·장 판 한 장."""
    kind = seg[0]
    if kind == "card":
        if seg[4] == "chapter":
            return chapter_card(seg[1], seg[2], dim_backdrop(os.path.join(shots, seg[5] if len(seg) > 5 else VILLAGE), 0.17))
        return card_image(seg[1], seg[2], seg[4]).astype(np.float32)
    back = dim_backdrop(os.path.join(shots, seg[2]), 0.30 if kind == "text" and seg[4] == "마지막 식탁" else 0.24)
    if kind == "text":
        return text_card(seg[1], back, seg[4], seg[5])
    if kind == "map":
        return map_card(back, seg[4], seg[5])
    return endings_card(back, seg[4], seg[5])


def prepare(rec, shots, cards_only=False):
    """토막마다 미리 그려 둘 것: 판 그림, 낱장, 자막 겹, 녹화 프레임 목록."""
    still, caps, files = {}, {}, {}
    for i, seg in enumerate(EDIT):
        kind = seg[0]
        if kind in ("card", "text", "map", "endings"):
            still[i] = board(seg, shots)
            continue
        if cards_only:
            continue
        if kind == "still":
            img = imread(os.path.join(shots, seg[1]))
            still[i] = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32)
            if seg[4]:
                caps[i] = caption_plate(seg[4], seg[5], at_top=seg[2] == "top")
            continue
        files[i] = frame_files(rec, seg[1])
        if not files[i]:
            sys.exit(f"녹화가 없다: {seg[1]}")
        if len(files[i]) < int(round((seg[2] + seg[3]) * FPS)):
            print(f"  주의: {seg[1]} 녹화가 {len(files[i]) / FPS:.1f}초뿐이다(쓰려는 끝 {seg[2] + seg[3]:.1f}초) — 마지막 장에 머문다")
        if seg[4]:
            caps[i] = caption_plate(seg[4], seg[5], at_top=len(seg) > 7 and seg[7] == "top")
    return still, caps, files


def frame_at(t, tl, still, caps, files):
    acc = np.zeros((H, W, 3), np.float32)
    weight = 0.0
    for i, (start, seg) in enumerate(tl):
        dur = seg[3]
        if not (start <= t < start + dur):
            continue
        a = fade(t, start, dur)
        if a <= 0:
            continue
        if i in still:
            img = still[i]
        else:
            k = int(round((seg[2] + (t - start)) * FPS))
            fl = files[i]
            img = cv2.imread(fl[min(k, len(fl) - 1)])[..., ::-1].astype(np.float32)
            if img.shape[0] != H or img.shape[1] != W:
                img = cv2.resize(img, (W, H), interpolation=cv2.INTER_NEAREST)
        if i in caps:
            rgb, al = caps[i]
            ct = t - start
            ca = min(1.0, max(0.0, (ct - 0.35) / 0.45), max(0.0, (dur - 0.35 - ct) / 0.45))
            img = img * (1 - al * ca) + rgb * al * ca
        acc += img * a
        weight += a
    if weight < 1.0:
        acc += 8.0 * (1.0 - weight)
    elif weight > 1.0:
        acc /= weight
    return np.clip(acc, 0, 255).astype(np.uint8)


def render(rec, shots, out):
    tl, total = timeline()
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    for f in os.listdir(os.path.join(out, "frames")):
        os.remove(os.path.join(out, "frames", f))
    still, caps, files = prepare(rec, shots)
    n = int(round(total * FPS))
    for f in range(n):
        img = frame_at(f / FPS, tl, still, caps, files)
        cv2.imwrite(os.path.join(out, "frames", f"{f:05d}.jpg"), img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94])
        if f % 600 == 0:
            print(f"  프레임 {f}/{n}")
    lines = [f"{s:6.2f}  {seg[3]:4.1f}  {seg[0]:7s} {seg[1] if isinstance(seg[1], str) else seg[4]}" for s, seg in tl]
    with open(os.path.join(out, "edl.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + f"\n총 {total:.1f}초 {n}프레임\n")
    return tl, total, n


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    rec, shots, out = sys.argv[1:4]
    if "--cards" in sys.argv:
        os.makedirs(out, exist_ok=True)
        still, _, _ = prepare(rec, shots, cards_only=True)
        for i, img in still.items():
            cv2.imwrite(os.path.join(out, f"card_{i:02d}.jpg"), np.clip(img, 0, 255).astype(np.uint8)[..., ::-1])
        tl, total = timeline()
        print(f"글 판 {len(still)}장, 전체 {total:.1f}초 예정")
        return
    tl, total, n = render(rec, shots, out)
    soundtrack(rec, tl, total, out)
    print(f"이야기 영상 편집: {total:.1f}초, {n}프레임 → {out}")


if __name__ == "__main__":
    main()
