"""트레일러 편집: 게임에서 녹화한 장면(-arcanaTrailer)을 잘라 잇고, 자막·제목을 얹고, 소리 길을 만든다.

사용:
  1) 녹화   builds/unity/Arcana.exe -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 -arcanaTrailer <녹화 폴더>
  2) 편집   python tools/trailer/make_trailer.py <녹화 폴더> <결과 폴더>      → <결과>/frames/*.jpg, soundtrack.wav, edl.txt
  3) 묶기   unity run ArcanaUnity -executeMethod Arcana.EditorTools.TrailerEncoder.Encode -trailerDir <결과 폴더>
           → <결과>/arcana_trailer.mp4 (H.264 + AAC. 이 PC 에 ffmpeg 가 없어 유니티 편집기의 MediaEncoder 를 쓴다)
  --contact: 장면마다 1초 간격 낱장을 한 장에 모아 <결과>/contact_<장면>.jpg 로(잘라 쓸 자리를 고를 때).

편집 표(EDIT)의 한 줄 = 한 토막: 녹화 장면에서 몇 초부터 몇 초 동안, 자막 두 줄. 토막 사이는 XF 초 겹쳐 녹아든다.
소리: 토막의 녹화 구간 안에서 게임이 낸 효과음(cues.txt)을 같은 때에, 그 지역의 환경음 겹을 그 크기로, 그 밑에 합성한 잔잔한 음악(score.py).
"""
import glob
import io
import math
import os
import sys
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import score  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SFX = os.path.join(ROOT, "ArcanaUnity", "Assets", "Resources", "Sfx")
FONT_B = os.path.join(ROOT, "assets", "fonts", "NotoSansKR-Bold.ttf")
FONT_M = os.path.join(ROOT, "assets", "fonts", "NotoSansKR-Medium.ttf")
W, H, FPS, SR = 1920, 1080, 30, 48000
XF = 0.5                     # 토막 사이 녹아드는 시간(초)
GOLD = (232, 196, 120)
PAPER = (240, 228, 200)

# (종류, …): clip = (장면, 시작 초, 길이 초, 자막, 작은 자막, 음악[, "top" 자막을 위에])   card = (글, 작은 글, 길이 초, 모양)
EDIT = [
    ("card", "", "", 1.0, "black"),
    ("card", "ARCANA", "아르카나", 4.2, "title"),
    ("clip", "01_village", 0.5, 4.6, "바람골 분지, 바람결 마을", "", "calm"),
    ("clip", "02_lamps", 0.6, 4.0, "길등이 하나씩 꺼져 가는 땅", "", "calm"),
    ("clip", "03_bench", 1.6, 7.2, "불은 외우는 것이 아니라 다루는 것", "공급과 배출 — 실습대에서 손으로 배운다", "calm"),
    ("clip", "04_lab_fire", 0.8, 3.8, "", "", "calm"),
    ("clip", "05_eater", 0.8, 6.0, "불을 먹는 짐승", "", "tense"),
    ("card", "걸어서 닿는 세계", "", 2.4, "line"),
    ("clip", "06_road", 0.6, 4.2, "하루 네 때, 걷는 동안만 흐르는 시간", "", "calm"),
    ("clip", "07_rats", 0.6, 4.4, "", "", "tense"),
    ("clip", "08_rain", 0.4, 4.0, "비가 오면 바깥의 불도 젖는다", "", "calm"),
    ("clip", "09_market", 3.2, 5.4, "강 나루터 장터, 물목 나루", "", "calm"),
    ("clip", "10_talk", 1.8, 6.6, "", "", "calm"),
    ("clip", "11_bank", 0.6, 5.0, "찾은 사람만 아는 지름길", "물이 낮은 날만 열리는 강둑 모래톱", "calm"),
    ("clip", "12_wolves", 0.8, 7.5, "고개를 넘어오는 재늑대 무리", "수락 버튼 없이 다가오는 위협 — 곁에서 함께 싸우는 동료", "tense"),
    ("clip", "13_solje", 0.0, 4.0, "고갯마을 솔재", "", "calm"),
    ("clip", "14_camp", 0.3, 2.8, "", "", "calm"),
    ("clip", "14_camp", 4.2, 5.0, "길 위의 밤, 같은 불가의 사람들", "", "calm", "top"),
    ("clip", "14_camp", 14.8, 5.4, "", "", "calm"),
    ("clip", "15_journal", 1.0, 4.2, "가 본 곳만 그려지는 수첩", "", "calm"),
    ("card", "저 너머가 궁금한가.", "", 3.4, "line"),
    ("card", "ARCANA", "아르카나  ·  개발 중인 2D 픽셀 RPG", 5.0, "end"),
]


def font(path, size):
    return ImageFont.truetype(path, size)


def spaced_text(draw, xy, text, fnt, fill, spacing, anchor_center=True):
    """글자 사이를 벌려 쓴다(제목). xy 는 가운데 기준."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = xy[0] - total / 2 if anchor_center else xy[0]
    for ch, w in zip(text, widths):
        draw.text((x, xy[1]), ch, font=fnt, fill=fill, anchor="lm")
        x += w + spacing


def card_image(text, sub, style):
    img = Image.new("RGB", (W, H), (8, 7, 10))
    if style == "black" or not text:
        return np.array(img)
    if style in ("title", "end"):
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        gd = ImageDraw.Draw(glow)
        spaced_text(gd, (W / 2, H / 2 - 30), text, font(FONT_B, 150), (255, 140, 40), 38)
        glow = glow.filter(ImageFilter.GaussianBlur(28))
        img = Image.fromarray(np.clip(np.array(img).astype(np.int32) + (np.array(glow) * 0.55).astype(np.int32), 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        spaced_text(d, (W / 2, H / 2 - 30), text, font(FONT_B, 150), PAPER, 38)
        d.line([(W / 2 - 220, H / 2 + 70), (W / 2 + 220, H / 2 + 70)], fill=GOLD, width=2)
        d.text((W / 2, H / 2 + 120), sub, font=font(FONT_M, 40 if style == "title" else 32), fill=GOLD, anchor="mm")
    else:
        d = ImageDraw.Draw(img)
        d.text((W / 2, H / 2), text, font=font(FONT_M, 64), fill=PAPER, anchor="mm")
    return np.array(img)


def caption_layer(text, sub, at_top=False):
    """자막(RGBA). 화면 가장자리로 갈수록 짙어지는 어둠 띠 위에 흰 글, 그 밑에 금빛 작은 글.
    at_top: 게임의 대화 상자가 아래에 뜨는 토막은 자막을 위에(지역 이름 띠 아래) 둔다."""
    band = np.zeros((H, W, 4), np.uint8)
    edge = 320
    for y in range(edge):
        k = int(170 * ((edge - y) / edge) ** 1.4) if at_top else int(170 * (y / edge) ** 1.4)
        band[y if at_top else H - edge + y, :, 3] = k
    layer = Image.fromarray(band, "RGBA")
    d = ImageDraw.Draw(layer)
    y_main = (150 if sub else 170) if at_top else (950 if sub else 985)
    y_sub = 214 if at_top else 1020
    for dx, dy in ((2, 3), (0, 2)):
        d.text((W / 2 + dx, y_main + dy), text, font=font(FONT_B, 52), fill=(0, 0, 0, 160), anchor="mm")
    d.text((W / 2, y_main), text, font=font(FONT_B, 52), fill=(250, 244, 230, 255), anchor="mm")
    if sub:
        d.text((W / 2 + 1, y_sub + 2), sub, font=font(FONT_M, 30), fill=(0, 0, 0, 160), anchor="mm")
        d.text((W / 2, y_sub), sub, font=font(FONT_M, 30), fill=GOLD + (255,), anchor="mm")
    a = np.array(layer).astype(np.float32)
    return a[..., :3], a[..., 3:] / 255.0


def timeline():
    """토막마다 (시작 초, 토막)."""
    out, t = [], 0.0
    for seg in EDIT:
        out.append((t, seg))
        t += seg_dur(seg) - XF
    return out, t + XF


def seg_dur(seg):
    """토막의 길이(초): card 와 clip 모두 넷째 자리."""
    return seg[3]


def frame_files(rec, shot):
    return sorted(glob.glob(os.path.join(rec, shot, "*.jpg")))


def fade(t, start, dur):
    """토막 안의 시간 t 에서의 보임(앞뒤 XF 초에 녹아든다)."""
    a = min(1.0, (t - start) / XF) if t - start < XF else 1.0
    b = min(1.0, (start + dur - t) / XF) if start + dur - t < XF else 1.0
    return max(0.0, min(a, b))


def render(rec, out):
    tl, total = timeline()
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    for f in glob.glob(os.path.join(out, "frames", "*.jpg")):
        os.remove(f)
    cards, caps, files = {}, {}, {}
    for i, (start, seg) in enumerate(tl):
        if seg[0] == "card":
            cards[i] = card_image(seg[1], seg[2], seg[4]).astype(np.float32)
        else:
            files[i] = frame_files(rec, seg[1])
            if not files[i]:
                sys.exit(f"녹화가 없다: {seg[1]}")
            if seg[4]:
                caps[i] = caption_layer(seg[4], seg[5], at_top=len(seg) > 7 and seg[7] == "top")
    n = int(round(total * FPS))
    edl = []
    for f in range(n):
        t = f / FPS
        acc = np.zeros((H, W, 3), np.float32)
        weight = 0.0
        for i, (start, seg) in enumerate(tl):
            dur = seg_dur(seg)
            if not (start <= t < start + dur):
                continue
            a = fade(t, start, dur)
            if a <= 0:
                continue
            if seg[0] == "card":
                img = cards[i]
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
        if weight < 1.0:                       # 남는 몫은 어둠(토막 사이가 아니라 맨 앞·맨 뒤)
            acc += 8.0 * (1.0 - weight)
        elif weight > 1.0:
            acc /= weight
        cv2.imwrite(os.path.join(out, "frames", f"{f:05d}.jpg"), np.clip(acc, 0, 255).astype(np.uint8)[..., ::-1],
                    [cv2.IMWRITE_JPEG_QUALITY, 94])
        if f % 150 == 0:
            print(f"  프레임 {f}/{n}")
    for start, seg in tl:
        edl.append(f"{start:6.2f}  {seg_dur(seg):4.1f}  {seg[0]}  {seg[1]}")
    io.open(os.path.join(out, "edl.txt"), "w", encoding="utf-8").write("\n".join(edl) + f"\n총 {total:.1f}초 {n}프레임\n")
    return tl, total, n


# ─── 소리 ───

_wav_cache = {}


def load_wav(name):
    if name not in _wav_cache:
        path = os.path.join(SFX, name + ".wav")
        if not os.path.exists(path):
            _wav_cache[name] = None
        else:
            w = wave.open(path)
            raw = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
            if w.getnchannels() == 2:
                raw = raw.reshape(-1, 2).mean(axis=1)
            _wav_cache[name] = (raw, w.getframerate())
    return _wav_cache[name]


def resampled(name, pitch=1.0):
    got = load_wav(name)
    if got is None:
        return None
    x, sr = got
    step = sr * pitch / SR
    idx = np.arange(0, len(x) - 1, step)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def read_cues(rec, shot):
    plays, loops = [], []
    path = os.path.join(rec, shot, "cues.txt")
    if not os.path.exists(path):
        return plays, loops
    for line in io.open(path, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 3:
            continue
        f = int(p[0])
        if p[1] == "play":
            plays.append((f, p[2], float(p[3]), float(p[4])))
        elif p[1] == "loops":
            vols = {}
            for kv in p[2].split(","):
                if "=" in kv:
                    k, v = kv.split("=")
                    vols[k] = float(v)
            loops.append((f, vols))
    return plays, loops


def soundtrack(rec, tl, total, out):
    n = int(total * SR) + SR
    mix_sfx = np.zeros(n, np.float32)
    mix_amb = np.zeros(n, np.float32)
    sections = []
    for start, seg in tl:
        dur = seg_dur(seg)
        s0, s1 = int(start * SR), min(n, int((start + dur) * SR))
        env = np.ones(s1 - s0, np.float32)
        ramp = int(XF * SR)
        env[:ramp] = np.linspace(0, 1, min(ramp, len(env)))[:len(env[:ramp])]
        env[-ramp:] = np.minimum(env[-ramp:], np.linspace(1, 0, ramp)[-len(env[-ramp:]):])
        if seg[0] != "clip":                       # 글 판(card)과, 이야기 영상(make_story.py)의 낱장·글 판
            style = seg[4] if seg[0] == "card" else "calm"
            sections.append((start, start + dur, {"title": "title", "end": "end"}.get(style, "calm")))
            wind = resampled("amb_wind")
            if wind is not None and style != "black":
                w = np.resize(wind, s1 - s0) * 0.10
                mix_amb[s0:s1] += w * env
            continue
        sections.append((start, start + dur, seg[6]))
        plays, loops = read_cues(rec, seg[1])
        f_in = int(round(seg[2] * FPS))
        f_out = f_in + int(round(dur * FPS))
        # 환경음: 구간이 시작할 때의 겹(그 앞의 마지막 'loops'), 구간 안에서 바뀌면 그때부터
        current = {}
        for f, vols in loops:
            if f <= f_in:
                current = vols
        changes = [(f_in, current)] + [(f, v) for f, v in loops if f_in < f < f_out]
        for ci, (f, vols) in enumerate(changes):
            a0 = s0 + int((f - f_in) / FPS * SR)
            a1 = s0 + int((changes[ci + 1][0] - f_in) / FPS * SR) if ci + 1 < len(changes) else s1
            for key, vol in vols.items():
                loop = resampled(key)
                if loop is None:
                    continue
                offset = int(start * SR) % len(loop)
                piece = np.resize(np.roll(loop, -offset), a1 - a0) * vol * 0.8
                mix_amb[a0:a1] += piece * env[a0 - s0:a1 - s0]
        for f, clip, vol, pitch in plays:
            if not (f_in <= f < f_out):
                continue
            x = resampled(clip, pitch)
            if x is None:
                continue
            a0 = s0 + int((f - f_in) / FPS * SR)
            a1 = min(n, a0 + len(x))
            mix_sfx[a0:a1] += x[:a1 - a0] * vol * 0.6 * env[min(a0 - s0, len(env) - 1)]
    music = score(n / SR, SR, sections)
    if len(music) < n:  # n / SR 을 다시 샘플로 돌리면 한 샘플 모자랄 때가 있다
        music = np.pad(music, ((0, n - len(music)), (0, 0)))
    left = mix_sfx + mix_amb + music[:n, 0] * 0.9
    right = mix_sfx + mix_amb + music[:n, 1] * 0.9
    st = np.stack([left, right], axis=1)
    # 전체 크기: 소리가 있는 데의 RMS 를 -18dB 로 맞추고, 넘치는 봉우리는 tanh 로 부드럽게 누른다(효과음 하나가 전체를 작게 만들지 않게)
    live = st[np.abs(st).max(axis=1) > 1e-4]
    rms = float(np.sqrt((live ** 2).mean())) if len(live) else 1.0
    st = st * (10 ** (-18 / 20.0) / max(rms, 1e-6))
    st = np.tanh(st * 1.2) / 1.2 * 0.95
    end = int(total * SR)
    tail = int(1.5 * SR)
    st[end - tail:end] *= np.linspace(1, 0, tail)[:, None]
    st = st[:end]
    pcm = (st * 32767).astype(np.int16)
    w = wave.open(os.path.join(out, "soundtrack.wav"), "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
    w.close()
    print(f"  소리 {len(pcm) / SR:.1f}초")


def contact(rec, out):
    """장면마다 1초 간격 낱장(작게)을 한 장에."""
    os.makedirs(out, exist_ok=True)
    for shot in sorted(os.listdir(rec)):
        fl = frame_files(rec, shot)
        if not fl:
            continue
        picks = fl[::FPS]
        thumbs = []
        for i, p in enumerate(picks):
            im = cv2.resize(cv2.imread(p), (384, 216), interpolation=cv2.INTER_AREA)
            cv2.putText(im, f"{i}s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            thumbs.append(im)
        cols = 5
        rows = math.ceil(len(thumbs) / cols)
        sheet = np.zeros((rows * 216, cols * 384, 3), np.uint8)
        for i, im in enumerate(thumbs):
            sheet[(i // cols) * 216:(i // cols + 1) * 216, (i % cols) * 384:(i % cols + 1) * 384] = im
        cv2.imwrite(os.path.join(out, f"contact_{shot}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(f"  {shot}: {len(fl)}프레임({len(fl) / FPS:.1f}초)")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    rec, out = sys.argv[1], sys.argv[2]
    if "--contact" in sys.argv:
        contact(rec, out)
        return
    tl, total, n = render(rec, out)
    soundtrack(rec, tl, total, out)
    print(f"편집: {total:.1f}초, {n}프레임 → {out}")


if __name__ == "__main__":
    main()
