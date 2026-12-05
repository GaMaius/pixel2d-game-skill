"""첫 등불 장면들이 함께 쓰는 것: 자리 없는 actor·thing·enemy, 리아의 그림, 돌아오는 저녁 비(scenes.py 에서 떼어 냄, 2026-12-03)."""
from worldkit.dsl import actor as _actor, choice, enemy as _enemy, exit_, rule, talk, thing as _thing, tint  # noqa: F401


# 자리(x, y)는 분지(basin.PLACE)와 실내(interiors 의 furnish)가 준다. 여기서는 0 으로 둔다.
LIA = "npc_lia"     # 리아의 그림 묶음(tools/dots/build_cast.py 의 PEOPLE["lia"], 원본 n35_lia)


def actor(id_, name, talks=None, **kw):
    return _actor(id_, name, 0, 0, talks, **kw)


def thing(id_, name, talks, **kw):
    return _thing(id_, name, 0, 0, talks, **kw)


def enemy(kind, flag="", if_="", den=False):
    return _enemy(kind, 0, 0, flag=flag, if_=if_, den=(0, 0) if den else None)


RAIN = [0.52, 0.56, 0.74]   # 돌아오는 저녁 비: 등불과 손끝의 불이 보일 만큼 어둑하게(예전 0.62·0.66·0.80 은 낮처럼 보였다, 2026-11-23)
