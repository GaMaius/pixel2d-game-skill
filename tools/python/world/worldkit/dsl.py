"""지역 데이터 한 칸의 꼴. 게임(ArcanaUnity/Assets/Arcana/Scripts/Core/World/AreaData.cs)이 읽는 이름 그대로다.
좌표(x, y)는 맵 좌표(화면 픽셀 단위, 맵의 왼쪽 아래가 원점, y 는 위로)다. 칸 좌표에서 옮길 때는 tilemap.Frame.at 을 쓴다."""


def talk(lines, if_="", set_="", choices=None, open_="", speaker=""):
    return {"if": if_, "speaker": speaker, "lines": lines, "set": set_, "choices": choices or [], "open": open_}


def choice(text, lines=None, set_="", if_="", open_=""):
    return {"text": text, "if": if_, "set": set_, "lines": lines or [], "open": open_}


def actor(id_, name, x, y, talks=None, sprite="", face="down", if_="", verb="말 걸기", radius=26, **extra):
    d = {"id": id_, "name": name, "sprite": sprite, "x": x, "y": y, "face": face, "if": if_, "verb": verb,
         "radius": radius, "talks": talks or []}
    d.update(extra)
    return d


def thing(id_, name, x, y, talks, if_="", radius=0, verb="살피기", **extra):
    return actor(id_, name, x, y, talks, if_=if_, verb=verb, radius=radius, **extra)


def enemy(kind, x, y, flag="", if_="", den=None):
    """den: 굴(물러날 자리)의 맵 좌표."""
    d = {"kind": kind, "x": x, "y": y, "if": if_, "flag": flag}
    if den:
        d["dx"], d["dy"] = den
    return d


def spawn(name, x, y):
    return {"name": name, "x": x, "y": y}


def exit_(rect, to, spawn_name, if_="", blocked="", set_=""):
    return {"rect": rect, "to": to, "spawn": spawn_name, "if": if_, "blocked": blocked, "set": set_}


def rule(if_, set_="", notice=""):
    return {"if": if_, "set": set_, "notice": notice}


def tint(if_, rgb, label="", rain=False, background=""):
    return {"if": if_, "tint": rgb, "label": label, "rain": rain, "background": background}


# 흐르는 시계(M3-1, Core/World/WorldClock.cs)의 시간대 빛깔: 0 아침 · 1 낮 · 2 저녁 · 3 밤.
# 저녁·밤은 첫 등불(M2)의 해 질 녘·비 갠 밤과 같은 빛이라, 시계가 켜지는 순간(식탁, 밤) 빛이 튀지 않는다.
# 아침은 서늘하고 옅은 새벽빛(2026-11-23): 처음의 옅은 금빛 [0.97, 0.93, 0.86] 은 낮과 거의 같아 보였다(둘러보기).
# 저녁이 붉고 따뜻하니 아침은 푸르고 맑게 — 둘이 서로 다른 때로 읽힌다.
CLOCK_TINTS = [([0.88, 0.90, 0.98], "아침"), ([1.0, 1.0, 1.0], "낮"), ([0.86, 0.72, 0.68], "저녁"), ([0.50, 0.52, 0.72], "밤")]


def clock_tints():
    """바깥 지역의 tints 맨 앞에 둔다(먼저 맞는 것이 이긴다). 시계가 꺼져 있으면 아무것도 맞지 않아 뒤의 것이 쓰인다."""
    return [tint(f"clock_on&period=={p}", rgb, label) for p, (rgb, label) in enumerate(CLOCK_TINTS)]


def journal_line(if_, text, main=False):
    """수첩 여행기 한 줄. main: 이야기의 큰길(수첩의 '지금 하려는 일'에 맞는 것 하나만 보인다)."""
    d = {"if": if_, "text": text}
    if main:
        d["main"] = True
    return d
