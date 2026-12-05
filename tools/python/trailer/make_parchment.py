"""양피지 이야기 영상: docs/10-story-seasons.md 의 두 시즌 이야기를 양피지 그림(ChatGPT)과 자막으로 빠르게 훑는다.

사용: python tools/trailer/make_parchment.py <out> [--cards]
  그림: assets_src/2d/story_parchment/<이름>.jpg, 편집 표: parchment_edit.py
  --cards 는 토막마다 가운데 한 장씩만 그려 본다(out/peek_XX.jpg).
묶기: unity run ArcanaUnity -- -executeMethod Arcana.EditorTools.TrailerEncoder.Encode -trailerDir <out> -trailerOut <파일.mp4>
소리는 make_trailer.soundtrack(합성 음악 calm/tense/title/end)을 그대로 쓴다. 그림 토막은 녹화가 없는 clip 으로 넘겨 음악만 받는다.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_trailer import FPS, H, W, XF, soundtrack  # noqa: E402
from parchment_edit import EDIT, LABELS  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IMG = os.path.join(ROOT, "assets_src", "2d", "story_parchment")
SERIF_B = "C:/Windows/Fonts/HANBatangB.ttf"
SERIF = "C:/Windows/Fonts/HANBatang.ttf"
INK = (54, 36, 22)
INK_SOFT = (104, 72, 44)
CREAM = (246, 234, 206)
AMBER = (232, 200, 140)
LEAD, FADE_CAP = 0.9, 0.35


def font(path, size):
    return ImageFont.truetype(path, size)


def caption_time(text, sub):
    return max(4.2, 1.8 + (len(text) + len(sub)) / 14.0)


def seg_dur(seg):
    if seg[0] == "card":
        return seg[3]
    return LEAD + sum(caption_time(t, s) for t, s in seg[2]) + 0.6


def timeline():
    out, t = [], 0.0
    for seg in EDIT:
        out.append((t, seg))
        t += seg_dur(seg) - XF
    return out, t + XF


def parchment(seed=7):
    """글 판의 바탕: 얼룩진 양피지, 가장자리는 그을린 갈색."""
    rng = np.random.default_rng(seed)
    base = np.array([222, 202, 160], np.float32)
    img = np.ones((H, W, 3), np.float32) * base
    for scale, amp in ((240, 22), (60, 10), (8, 6)):
        n = rng.standard_normal((H // scale + 2, W // scale + 2)).astype(np.float32)
        n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
        img += n[..., None] * amp * np.array([1.0, 0.95, 0.8], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy])
    edge = rng.standard_normal((H // 40 + 2, W // 40 + 2)).astype(np.float32)
    edge = cv2.resize(edge, (W, H), interpolation=cv2.INTER_CUBIC) * 30
    burn = np.clip(1.0 - (d + edge) / 150.0, 0, 1) ** 1.6
    img = img * (1 - burn[..., None] * 0.78) + np.array([60, 34, 16], np.float32) * burn[..., None] * 0.78
    cx, cy = W / 2, H / 2
    vig = ((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2
    img *= (1 - 0.16 * np.clip(vig, 0, 1.4))[..., None]
    return np.clip(img, 0, 255)


def centered(draw, y, text, fnt, fill):
    w = draw.textbbox((0, 0), text, font=fnt)[2]
    draw.text(((W - w) / 2, y), text, font=fnt, fill=fill)


def paper_bg(seed):
    """글 판 바탕: 빈 양피지 그림(p00_paper)이 있으면 그것, 없으면 만든 양피지."""
    path = os.path.join(IMG, "p00_paper.jpg")
    if not os.path.exists(path):
        return parchment(seed).astype(np.uint8)
    src = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]
    return cv2.resize(src, (W, H), interpolation=cv2.INTER_AREA)


def card_image(big, small, style):
    img = Image.fromarray(np.ascontiguousarray(paper_bg(len(big) * 31 + len(small))))
    d = ImageDraw.Draw(img)
    if style in ("title", "end"):
        centered(d, 400, big, font(SERIF_B, 118), INK)
        d.line([(W / 2 - 260, 560), (W / 2 + 260, 560)], fill=INK_SOFT, width=2)
        centered(d, 590, small, font(SERIF, 38), INK_SOFT)
    else:
        if small:
            centered(d, 390, big, font(SERIF, 50), INK_SOFT)
            centered(d, 470, small, font(SERIF_B, 130), INK)
        else:
            centered(d, 460, big, font(SERIF_B, 110), INK)
    return np.asarray(img, np.float32)


def caption_layer(text, sub):
    """아래쪽 어둠 띠 위의 크림색 글(RGBA)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = np.zeros((H, W, 4), np.uint8)
    top = H - 330
    a = np.clip((np.arange(H) - top) / 330.0, 0, 1) ** 1.2 * 225
    band[..., 3] = a[:, None].astype(np.uint8)
    band[..., :3] = (20, 12, 6)
    layer = Image.alpha_composite(layer, Image.fromarray(band, "RGBA"))
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    fb, fs = font(SERIF_B, 50), font(SERIF, 32)
    y = H - 190 if sub else H - 150
    for line, f, col, dy in ((text, fb, CREAM, 0), (sub, fs, AMBER, 74)):
        if not line:
            continue
        w = d.textbbox((0, 0), line, font=f)[2]
        d.text(((W - w) / 2, y + dy), line, font=f, fill=col + (255,), stroke_width=2, stroke_fill=(28, 16, 8, 255))
    shadow = txt.split()[3].filter(ImageFilter.GaussianBlur(4))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(shadow.point(lambda v: min(255, int(v * 1.3))))
    layer = Image.alpha_composite(layer, sh)
    layer = Image.alpha_composite(layer, txt)
    return np.asarray(layer, np.float32)


def load_img(name):
    path = os.path.join(IMG, name + ".jpg")
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        sys.exit("그림이 없다: " + path)
    return with_labels(img[..., ::-1], LABELS.get(name, [])).astype(np.float32)


def with_labels(rgb, labels):
    """지도 같은 그림에 잉크 글씨로 이름을 얹는다(밝은 테두리)."""
    if not labels:
        return rgb
    img = Image.fromarray(np.ascontiguousarray(rgb))
    d = ImageDraw.Draw(img)
    f = font(SERIF_B, max(22, rgb.shape[1] // 46))
    for text, x, y in labels:
        d.text((x, y), text, font=f, fill=INK, anchor="mm", stroke_width=4, stroke_fill=(238, 222, 186))
    return np.asarray(img)


def ken_burns(src, u, motion):
    """그림을 화면을 덮게 놓고, u(0~1)에 따라 중심과 배율을 옮긴다."""
    x0, y0, x1, y1, s0, s1 = motion
    e = u * u * (3 - 2 * u)
    cx, cy, s = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e, s0 + (s1 - s0) * e
    h, w = src.shape[:2]
    cover = max(W / w, H / h) * s
    vw, vh = W / cover, H / cover
    cx = min(max(cx * w, vw / 2), w - vw / 2)
    cy = min(max(cy * h, vh / 2), h - vh / 2)
    m = np.float32([[cover, 0, W / 2 - cx * cover], [0, cover, H / 2 - cy * cover]])
    return cv2.warpAffine(src, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def prepare():
    cards, imgs, caps = {}, {}, {}
    for i, seg in enumerate(EDIT):
        if seg[0] == "card":
            cards[i] = card_image(seg[1], seg[2], seg[4])
        else:
            imgs[i] = load_img(seg[1])
            caps[i] = [caption_layer(t, s) for t, s in seg[2]]
    return cards, imgs, caps


def seg_frame(i, seg, local, cards, imgs, caps):
    dur = seg_dur(seg)
    if seg[0] == "card":
        return cards[i]
    img = ken_burns(imgs[i], local / dur, seg[4])
    t = local - LEAD
    for k, (text, sub) in enumerate(seg[2]):
        ct = caption_time(text, sub)
        if 0 <= t < ct:
            a = min(1.0, t / FADE_CAP, (ct - t) / FADE_CAP)
            lay = caps[i][k]
            al = lay[..., 3:4] / 255.0 * a
            img = img * (1 - al) + lay[..., :3] * al
            break
        t -= ct
    return img


def frame_at(t, tl, cards, imgs, caps):
    out = np.zeros((H, W, 3), np.float32)
    for i, (start, seg) in enumerate(tl):
        dur = seg_dur(seg)
        if not (start <= t < start + dur):
            continue
        a = min(1.0, (t - start) / XF, (start + dur - t) / XF)
        out = out * (1 - a) + seg_frame(i, seg, t - start, cards, imgs, caps) * a
    return out


def as_clip(seg):
    """소리 길(make_trailer.soundtrack)에 넘길 꼴: 그림은 녹화 없는 clip, 글 판은 card."""
    if seg[0] == "card":
        style = {"chapter": "line"}.get(seg[4], seg[4])
        return ("card", seg[1], seg[2], seg[3], style)
    return ("clip", "_none_" + seg[1], 0.0, seg_dur(seg), "", "", seg[3])


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    tl, total = timeline()
    cards, imgs, caps = prepare()
    if "--cards" in sys.argv:
        for i, (start, seg) in enumerate(tl):
            img = frame_at(start + seg_dur(seg) * 0.4, tl, cards, imgs, caps)
            cv2.imwrite(os.path.join(out, f"peek_{i:02d}.jpg"), np.clip(img, 0, 255).astype(np.uint8)[..., ::-1])
        print(f"토막 {len(tl)}개, 전체 {total:.1f}초 예정")
        return
    for f in os.listdir(os.path.join(out, "frames")):
        os.remove(os.path.join(out, "frames", f))
    n = int(round(total * FPS))
    for f in range(n):
        img = frame_at(f / FPS, tl, cards, imgs, caps)
        cv2.imwrite(os.path.join(out, "frames", f"{f:05d}.jpg"), np.clip(img, 0, 255).astype(np.uint8)[..., ::-1],
                    [cv2.IMWRITE_JPEG_QUALITY, 94])
        if f % 900 == 0:
            print(f"  프레임 {f}/{n}")
    soundtrack(out, [(s, as_clip(seg)) for s, seg in tl], total, out)
    print(f"양피지 이야기 영상: {total:.1f}초, {n}프레임 → {out}")


if __name__ == "__main__":
    main()
