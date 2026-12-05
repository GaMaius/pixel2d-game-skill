"""건물을 격자에 앉힌다. 한 장의 그림(bld_*)이 있으면 그것을, 없으면 지붕·벽 타일과 떼어 낸 문·창·굴뚝으로 조립한다.
앉힌 뒤 지역 스크립트는 town.footprints(나무·덤불을 심지 않을 칸), town.sprite_built(놓을 그림), town.built(문·창·굴뚝),
town.roofs(지붕 한 장)를 읽어 배치물로 놓는다."""
import os

from PIL import Image

from .catalog import PROPS_DIR
from .tilemap import TILE, put

BLD_LIFT = 2        # 화면 픽셀. 건물 그림을 한 점 아래에 세워, 같은 금에 선 벼랑 앞면보다 늘 앞에 그려지게 한다


class Town:
    def __init__(self, grid, catalog):
        self.b = grid
        self.props = catalog.props
        self.roof_props = catalog.roof_props()
        # 벽·지붕 타일이 다 있어야 조립한다. 아직 없으면 예전의 한 장짜리 건물 그림을 놓는다(그림이 오면 다시 만든다).
        self.tiled = all(t in catalog.terrains for t in ("roof_tile", "roof_thatch", "wall_timber", "wall_stone"))
        self.built = []          # 건물의 부품(문·창·굴뚝): (종류, 칸, 줄)
        self.roofs = []          # 지붕(재료, 왼쪽 칸, 오른쪽 칸, 지붕 아래 끝의 줄): 위에서 내려다본 지붕 조각을 얹는다
        self.footprints = []     # 건물이 차지한 칸(왼쪽, 오른쪽, 위, 아래): 나무·덤불을 그 곁에 심지 않는다
        self.sprite_built = []   # 한 장짜리 건물(그림, 가운데의 칸 좌표, 밑변 줄)

    def _sprite_building(self, kind, foot, door, door_dx, roof, wall, flip=False):
        """건물 한 채를 한 장의 그림으로 놓는다(2026-11-23, make_batch_buildings42 로 촘촘하게 받은 그림).
        타일로 조립한 집은 지붕이 "길쭉한 네모"였다가 깎아도 "더 이상해졌다"(사용자 지적). 한 장의 그림은 가파른 박공지붕을
        위에서 내려다본 입체가 그대로 산다. 그림의 점 굵기는 인물과 같다(받은 격자보다 키우지 않는다).
        - 문의 가운데가 door 칸의 가운데에 오게 그림을 옆으로 민다(door_dx: 그림 가운데에서 문 가운데까지, 점).
        - 그림의 밑변(문턱)은 foot 줄의 아래 금이다.
        - 그림이 거의 다(85%) 덮는 칸만 막는다(벽·지붕 글자로 칠한다. 그 지형은 그림에 가려 보이지 않는다).
          가장자리의 반쯤 덮인 칸은 둘레의 땅으로 남아, 처마·지붕 꼭대기 옆의 틈으로 땅이 보인다.
        - flip: 좌우로 뒤집어 놓는다(한 마을에 같은 그림이 둘일 때). 문의 자리(door_dx)와 막는 칸도 뒤집는다."""
        m = self.props[kind]
        w, h, sink = m["w"], m["h"], m.get("sink", 0) + BLD_LIFT / 2.0
        al = Image.open(os.path.join(PROPS_DIR, f"{kind}.png")).convert("RGBA").crop((0, 0, w, h)).getchannel("A").load()
        if flip:
            door_dx = -door_dx
            src = al
            al = {(x, y): src[w - 1 - x, y] for y in range(h) for x in range(w)}
        line = foot + 0.5                         # 문턱의 금(줄 좌표, 아래로 는다)
        cx = door + 0.5 - door_dx / 32.0          # 그림 가운데(칸 좌표)
        left, top = cx - w / 64.0, line + sink / 32.0 - h / 32.0
        for rr in range(int(top), int(line) + 1):
            for cc in range(int(left), int(left + w / 32.0) + 1):
                x0, y0 = round((cc - left) * 32), round((rr - top) * 32)
                if x0 < 0 or y0 < 0 or x0 + 32 > w or y0 + 32 > h:
                    continue
                # 거의 다(85%) 덮인 칸을 막는다. 온전히 덮인 칸만 막으면 둥근 주춧돌 사이의 작은 틈 때문에 맨 아랫줄(문턱 줄)이
                # 비어, 사람이 건물 밑동 안으로 걸어 들어갔다(2026-11-23, 다시 뽑은 방앗간).
                if sum(al[x, y] >= 128 for y in range(y0, y0 + 32) for x in range(x0, x0 + 32)) >= 0.85 * 32 * 32:
                    self.b.g[rr][cc] = wall if rr >= line - 4 else roof
        self.footprints.append((int(left), int(left + w / 32.0), int(top), int(line) - 1))
        self.sprite_built.append((kind, cx, foot, flip))
        return foot

    def sprite_objects(self, frame, night_if=()):
        """한 장짜리 건물들을 배치물로: 건물 그림(한 점 아래에 세운다, BLD_LIFT)과, 밤 창 덧그림(build_tiles 의 win_*)을
        night_if 의 조건마다 하나씩(건물 바로 앞에 그린다). 조건은 지역이 정한다(첫 등불: 이야기의 저녁, 시계가 흐르는 곳: period>=2)."""
        out = []
        for kind, cx, foot, flip in self.sprite_built:
            x, y = frame.at(cx - 0.5, foot)
            out.append(put(kind, x, y - BLD_LIFT, flip=flip))
            if "win_" + kind[4:] in self.props:
                for cond in night_if:
                    out.append(put("win_" + kind[4:], x, y - BLD_LIFT - 2, flip=flip, if_=cond))
        return out

    def building(self, c0, c1, r_top, roof_rows, wall_rows, roof, wall, door=None, door_kind="door_house", windows=(), chimney=None,
                 window_kind="window_lit", rid=None, sprite=None, door_dx=0, flip=False):
        """건물 하나를 짓는다: 위에 지붕 몇 줄, 아래에 벽 몇 줄. 문·창·굴뚝은 떼어 낸 물건으로 벽에 붙인다.
        벽은 네 줄(128점 = 사람 키 85점의 1.5배)이다. 세 줄이던 때는 벽이 사람 키와 거의 같아 사람이 모형 집 앞의
        인형처럼 보였다(2026-11-19, docs/08-art-rules.md 2절의 크기 표). 벽을 늘릴 때는 밑변(문턱)을 그대로 두고 위로 올린다.
        벽의 밑변(문턱)의 줄 좌표를 돌려준다. 도트의 굵기가 인물·땅과 같다(한 장짜리 건물 그림을 키우지 않는다)."""
        b = self.b
        foot = r_top + roof_rows + wall_rows - 0.5
        if sprite in self.props:            # 한 장의 그림이 있으면 그것을 놓는다(문·창·굴뚝·지붕이 그림에 들어 있다)
            return self._sprite_building(sprite, foot, door, door_dx, roof, wall, flip)
        self.footprints.append((c0, c1, r_top, r_top + roof_rows + wall_rows - 1))
        # 나무 뼈대 벽의 가로대는 짝수 줄의 금에 걸쳐 있다(무늬가 두 칸마다 되풀이된다). 벽의 밑변이 그 금에 와야 밑도리가 땅에 놓인다.
        assert wall != "H" or (r_top + roof_rows + wall_rows) % 2 == 0, ("나무 벽의 밑변은 짝수 줄에", c0, r_top)
        if not self.tiled:
            if roof != "R" or wall != "S" or door_kind != "hall_door":      # 본채는 대신할 그림이 없다: 비워 둔다
                self.built.append(("inn" if c1 - c0 > 10 else "house", (c0 + c1) / 2.0, foot))
            return foot
        rp = self.roof_props.get(f"roof_{rid}")
        if rp is None:
            b.rect(roof, c0, r_top, c1, r_top + roof_rows - 1)
        else:
            # 지붕 한 장(build_tiles.roof_images)은 위 모서리가 깎인 사다리꼴이다. 사다리꼴 안에 온전히 드는 칸만 지붕(못 걷는 집 안)으로
            # 칠하고, 깎인 데에 걸친 칸은 둘레의 땅으로 둔다. 걸친 칸을 지붕으로 칠하면 깎인 모서리로 지붕 무늬가 계단처럼 비쳤다.
            # 그 칸은 집 뒤쪽 땅이라 걸어 들어가도 지붕이 사람을 가린다(지붕은 밑동이 남쪽이라 그 뒤의 것보다 앞에 그려진다).
            n = c1 - c0 + 1
            assert rp["w"] == n * TILE // 2 + 2 * rp["roof_over"], ("지붕 너비가 건물과 다르다", rid)
            hb, inset, ov = rp["roof_band_h"], rp["roof_inset"], rp["roof_over"]
            for k in range(roof_rows):
                e = inset * (1.0 - (k * 32) / float(hb - 1))                 # 이 줄의 위에서 깎인 너비(점): 줄 안에서 가장 넓다
                for j in range(n):
                    if ov + j * 32 >= e and ov + (j + 1) * 32 <= n * 32 + 2 * ov - e:
                        b.g[r_top + k][c0 + j] = roof
            self.roofs.append((rid, c0, c1, r_top + roof_rows))
        b.rect(wall, c0, r_top + roof_rows, c1, r_top + roof_rows + wall_rows - 1)
        if door is not None:
            self.built.append((door_kind, door, foot))
        for wc in windows:
            self.built.append((window_kind, wc, foot - 1.25))
        if chimney is not None and rp is None:          # 지붕 한 장에는 굴뚝이 박혀 있다
            self.built.append(("chimney", chimney, r_top + 0.4))
        return foot
