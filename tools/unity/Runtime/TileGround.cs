using System.Collections.Generic;
using Arcana.World;
using UnityEngine;
using UnityEngine.Tilemaps;

namespace Arcana.Game
{
    /// <summary>
    /// 지역의 바닥을 Unity 타일맵으로 깐다. 지형마다 타일맵 한 장을 쓰고, 차례가 큰 지형이 위를 덮는다.
    ///
    /// 가장자리는 "모서리 방식"으로 잇는다: 그리는 타일은 맵의 칸에서 반 칸씩 어긋나 있어서 네 귀퉁이가 각각
    /// 맵의 한 칸에 놓인다. 네 귀퉁이 가운데 어느 쪽이 그 지형(또는 그 위를 덮는 지형)인지가 0~15의 번호가 되고,
    /// 타일셋의 그 번호 칸을 쓴다. 타일셋은 무늬가 두 칸마다 되풀이되므로 자리(짝·홀)에 따라 네 줄 가운데 하나를 쓴다.
    /// </summary>
    public class TileGround : MonoBehaviour
    {
        private static readonly Dictionary<string, Tile[]> Cache = new Dictionary<string, Tile[]>();
        private readonly List<Tilemap> _maps = new List<Tilemap>();

        public static TileGround Build(Transform parent, TileMapData map, TileCatalog catalog, float unit)
        {
            var go = new GameObject("TileGround");
            go.transform.SetParent(parent, false);
            var ground = go.AddComponent<TileGround>();
            int size = catalog.tile;
            int w = map.Width, h = map.Height;
            var grid = go.AddComponent<Grid>();
            grid.cellSize = new Vector3(size, size, 0);
            // 그리는 타일 (i, j) 는 화면에서 x: i*size - size/2 부터, 위에서 아래로 j*size - size/2 부터 놓인다.
            go.transform.localScale = new Vector3(unit, unit, 1f);
            // 맵의 왼쪽 아래가 원점이다. 맵은 화면보다 클 수 있다(카메라가 주인공을 따라간다).
            go.transform.localPosition = new Vector3(-size * 0.5f, -size * 0.5f, 0f) * unit;

            // 이 맵에 쓰인 지형을 차례대로
            var used = new List<TerrainDef>();
            foreach (LegendData l in map.legend)
            {
                TerrainDef t = catalog.Terrain(l.terrain);
                if (t != null && !used.Contains(t)) used.Add(t);
            }
            used.Sort((a, b) => a.order.CompareTo(b.order));
            // 타일셋이 있는 지형만 덮는 것으로 친다(없는 지형 아래를 비우지 않게).
            var sheets = new Dictionary<TerrainDef, Tile[]>();
            foreach (TerrainDef t in used) sheets[t] = Tiles(t, size, Mathf.Max(1, catalog.dot));
            int[,] order = new int[w, h];
            for (int r = 0; r < h; r++)
            for (int c = 0; c < w; c++)
            {
                TerrainDef t = catalog.Terrain(map.TerrainAt(c, r));
                order[c, r] = t != null && sheets.TryGetValue(t, out Tile[] ts) && ts != null ? t.order : int.MinValue;
            }
            int At(int c, int r) => order[Mathf.Clamp(c, 0, w - 1), Mathf.Clamp(r, 0, h - 1)];

            for (int k = 0; k < used.Count; k++)
            {
                TerrainDef t = used[k];
                Tile[] tiles = sheets[t];
                if (tiles == null) continue;
                var mgo = new GameObject("Terrain_" + t.id);
                mgo.transform.SetParent(go.transform, false);
                var tm = mgo.AddComponent<Tilemap>();
                var tr = mgo.AddComponent<TilemapRenderer>();
                tr.sharedMaterial = Draw.UnlitMaterial;
                tr.sortingOrder = -32000 + k;
                tm.tileAnchor = Vector3.zero;
                // 한꺼번에 깐다(2026-11-23): 칸마다 SetTile 을 부르면 큰 분지(777×129칸, 지형 열 남짓)에서 장면을 짓는 데
                // 0.7초 넘게 걸렸다. 자리와 타일을 모아 SetTiles 한 번으로 넘긴다(결과는 같다).
                var cells = new List<Vector3Int>((w + 1) * (h + 1));
                var picks = new List<TileBase>((w + 1) * (h + 1));
                for (int j = 0; j <= h; j++)
                for (int i = 0; i <= w; i++)
                {
                    // 네 귀퉁이가 모두 이 지형보다 위의 것이면, 그 가운데 가장 낮은 지형이 이 자리를 통째(번호 15, 빈틈 없는 그림)로
                    // 덮는다. 보이지 않을 타일은 깔지 않는다(2026-11-23: 큰 분지에서 바닥을 짓는 시간의 대부분이 이것이었다).
                    int low = Mathf.Min(Mathf.Min(At(i - 1, j - 1), At(i, j - 1)), Mathf.Min(At(i - 1, j), At(i, j)));
                    if (low > t.order) continue;
                    int mask = 0;
                    // 맨 아래 지형은 빈틈이 없도록 어디에나 깐다.
                    if (k == 0) mask = 15;
                    else
                    {
                        if (At(i - 1, j - 1) >= t.order) mask |= 1;
                        if (At(i, j - 1) >= t.order) mask |= 2;
                        if (At(i - 1, j) >= t.order) mask |= 4;
                        if (At(i, j) >= t.order) mask |= 8;
                    }
                    if (mask == 0) continue;
                    int phase = (i & 1) + 2 * (j & 1);
                    cells.Add(new Vector3Int(i, h - j, 0));
                    picks.Add(tiles[phase * 16 + mask]);
                }
                tm.SetTiles(cells.ToArray(), picks.ToArray());
                ground._maps.Add(tm);
            }
            return ground;
        }

        /// <summary>밤·비·불빛에 따른 덧칠.</summary>
        public void SetTint(Color c)
        {
            foreach (Tilemap m in _maps) m.color = c;
        }

        private static Tile[] Tiles(TerrainDef t, int size, int dot)
        {
            if (Cache.TryGetValue(t.id, out Tile[] cached) && cached != null && cached.Length > 0 && cached[15] != null) return cached;
            var tex = Resources.Load<Texture2D>(t.sheet);
            if (tex == null) { Debug.LogWarning("타일셋이 없다: " + t.sheet); return null; }
            var tiles = new Tile[64];
            for (int phase = 0; phase < 4; phase++)
            for (int mask = 0; mask < 16; mask++)
            {
                // 그림은 점 단위다: 한 칸이 size/dot 점이고, 한 점을 화면 dot 픽셀로 그린다.
                int px = size / dot;
                var rect = new Rect(mask * px, tex.height - (phase + 1) * px, px, px);
                var tile = ScriptableObject.CreateInstance<Tile>();
                tile.sprite = Sprite.Create(tex, rect, Vector2.zero, 1f / dot, 0, SpriteMeshType.FullRect);
                tile.colliderType = Tile.ColliderType.None;
                tiles[phase * 16 + mask] = tile;
            }
            Cache[t.id] = tiles;
            return tiles;
        }
    }

    /// <summary>
    /// 맵에 놓인 배치물 하나(등, 울타리, 나무, 풀포기…). 프레임이 여럿이면 되풀이해 움직인다.
    /// 같은 종류가 한꺼번에 똑같이 흔들리지 않도록 저마다 시작 시점이 다르다.
    /// </summary>
    public class PropView : MonoBehaviour
    {
        private static readonly Dictionary<string, Sprite[]> Cache = new Dictionary<string, Sprite[]>();
        private PropDef _def;
        private int _dot = 4;
        private SpriteRenderer _body, _glow, _flame;
        private Sprite[] _frames, _flameFrames;
        private FireEmbers _embers;
        private FireSmoke _smoke;
        private float _time;
        /// <summary>바탕 그림을 찾을 배치물 사전(불 붙은 화로 → 꺼진 화로 그림 + 코드 불꽃, FireLook). 장면이 놓기 전에 정한다.</summary>
        public static TileCatalog Catalog;

        public static PropView Make(Transform parent, PropDef def, Vector2 pos, bool flip, int seed, int dot = 4)
        {
            Sprite[] frames = Frames(def, dot);
            if (frames == null) return null;
            var go = new GameObject("Prop_" + def.id);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(pos.x, pos.y, 0);
            var view = go.AddComponent<PropView>();
            view._def = def;
            view._dot = dot;
            view._frames = frames;
            view._body = go.AddComponent<SpriteRenderer>();
            view._body.sharedMaterial = Draw.UnlitMaterial;
            view._body.sprite = frames[0];
            view._body.flipX = flip;
            view._body.sortingOrder = def.flat ? -20500 : 10000 - Mathf.RoundToInt(pos.y);
            // 발밑 그림자: 땅 바로 위, 빛이 왼쪽 위에서 오므로 두 점 오른쪽으로(docs/08-art-rules.md 3.6절).
            if (def.shadow != null && def.shadow.Length >= 2 && def.shadow[0] > 0 && def.shadow[1] > 0)
            {
                var sh = new GameObject("Shadow").AddComponent<SpriteRenderer>();
                sh.transform.SetParent(go.transform, false);
                sh.transform.localPosition = new Vector3(2 * dot, -Mathf.Round(def.shadow[1] * Draw.ShadowDrop) * dot, 0);
                sh.sprite = Draw.PixelEllipse(Mathf.RoundToInt(def.shadow[0]), Mathf.RoundToInt(def.shadow[1]), dot);
                sh.sharedMaterial = Draw.UnlitMaterial;
                sh.color = Draw.ShadowColor;
                sh.sortingOrder = -16000;
            }
            // 눕는 그림자: 서 있는 것만. 납작한 것·빛나는 것·건물·벼랑은 뺀다(건물의 실루엣을 눕히면 지붕 모양의 얼룩이 된다).
            if (!def.flat && !def.emissive && def.h >= 24 && CastShadow.Casts(def.id)) CastShadow.Attach(view._body, false);
            // 저마다 다른 시작 시점(자리에서 정해지므로 다시 들어와도 같다)
            view._time = (seed * 0.6180339f % 1f) * 10f;
            view.ApplyFire();
            view.SetGlow();
            view.Refresh();
            return view;
        }

        /// <summary>다른 그림으로 바꾼다(꺼진 화로 → 불 붙은 화로). 자리와 막힘은 그대로다.</summary>
        public void Swap(PropDef def)
        {
            if (def == null || def == _def) return;
            Sprite[] frames = Frames(def, _dot);
            if (frames == null) return;
            _def = def;
            _frames = frames;
            _body.sprite = frames[0];
            ApplyFire();
            SetGlow();
            Refresh();
        }

        /// <summary>
        /// 불 붙은 화로·모닥불이면 꺼진 바탕 그림을 깔고 그 위에 코드로 그린 불꽃과 불티를 얹는다(FireLook). 아니면 불꽃을 걷는다.
        /// </summary>
        private void ApplyFire()
        {
            PropDef baseDef = null;
            bool fire = FireLook.TryGet(_def.id, out FireLook.Look look) && Catalog != null && (baseDef = Catalog.Prop(look.Base)) != null;
            Sprite[] baseFrames = fire ? Frames(baseDef, _dot) : null;
            if (fire && baseFrames != null)
            {
                _frames = baseFrames;
                _body.sprite = baseFrames[0];
                if (_flame == null)
                {
                    _flame = new GameObject("Flame").AddComponent<SpriteRenderer>();
                    _flame.transform.SetParent(transform, false);
                    _flame.sharedMaterial = Draw.UnlitMaterial;
                    _embers = _flame.gameObject.AddComponent<FireEmbers>();
                    _smoke = _flame.gameObject.AddComponent<FireSmoke>();
                }
                _flameFrames = FireLook.Frames(look.Spec, _dot, FxPaint.Ember);
                float ax = look.Anchor.x * (_body.flipX ? -1f : 1f);
                // 바탕 그림의 기준점은 밑동(sink) — 불꽃 자리는 거기서 잰 점 수다.
                _flame.transform.localPosition = new Vector3(ax * _dot, look.Anchor.y * _dot, 0f);
                _flame.sortingOrder = _body.sortingOrder + 2;   // 연기(+1) 위, 불티(+3) 밑
                _flame.enabled = true;
                _embers.enabled = true;
                _embers.Rate = look.Embers;
                _embers.Dot = _dot;
                _embers.Width = look.Spec.W * _dot * 1.2f;
                _embers.Height = look.Spec.H * _dot;
                _embers.Visible = _body;
                _smoke.enabled = true;
                _smoke.Rate = look.Smoke;
                _smoke.Dot = _dot;
                _smoke.Width = look.Spec.W * _dot;
                _smoke.Height = look.Spec.H * _dot;
                _smoke.Visible = _body;
                return;
            }
            if (_flame != null) { _flame.enabled = false; _embers.enabled = false; _smoke.enabled = false; }
        }

        private void SetGlow()
        {
            if (_def.glow <= 0f)
            {
                if (_glow != null) _glow.enabled = false;
                return;
            }
            if (_glow == null)
            {
                _glow = new GameObject("Glow").AddComponent<SpriteRenderer>();
                _glow.transform.SetParent(transform, false);
                _glow.sprite = Draw.Glow;
                _glow.sharedMaterial = Draw.UnlitMaterial;
                _glow.sortingOrder = -15000;
                LightField.Twin(_glow, LightProfile.Reach, LightProfile.Gain, _body);
            }
            _glow.enabled = true;
            _glow.transform.localPosition = new Vector3(0, _def.h * _dot * 0.6f, 0);
        }

        private void Update()
        {
            _time += Time.deltaTime;
            // 화면 밖의 것은 그림을 바꾸지 않는다(길을 늘인 분지에는 배치물이 삼천 개가 넘는다). 다시 보이면 다음 프레임에 맞춘다.
            if (!_body.isVisible && (_glow == null || !_glow.isVisible)) return;
            Refresh();
        }

        private void Refresh()
        {
            if (_flame != null && _flame.enabled)
            {
                _flame.sprite = _flameFrames[(int)(_time * FxPaint.FlameFps) % _flameFrames.Length];
                _flame.color = Color.white;
            }
            else if (_frames.Length > 1 && _def.fps > 0f) _body.sprite = _frames[(int)(_time * _def.fps) % _frames.Length];
            _body.color = _def.emissive ? Color.white : Draw.SceneTint;
            if (_glow != null && _glow.enabled)
            {
                // 흔들림: 사인 둘에 느린 잡음을 더해 되풀이가 드러나지 않게(불꽃이 있으면 조금 더 크게 흔들린다).
                float flick = Mathf.Sin(_time * 7f) * 0.04f + Mathf.Sin(_time * 13f) * 0.03f + (Mathf.PerlinNoise(_time * 2.3f, _def.h) - 0.5f) * (_flame != null && _flame.enabled ? 0.12f : 0.04f);
                float size = _def.glow * (1f + flick);
                _glow.transform.localScale = new Vector3(size, size * 0.8f, 1f);
                _glow.color = new Color(1f, 0.76f, 0.40f, 0.42f);
            }
        }

        private static Sprite[] Frames(PropDef def, int dot)
        {
            if (Cache.TryGetValue(def.id, out Sprite[] cached) && cached != null && cached.Length > 0 && cached[0] != null) return cached;
            var tex = Resources.Load<Texture2D>(def.sheet);
            if (tex == null) { Debug.LogWarning("배치물 그림이 없다: " + def.sheet); return null; }
            int n = Mathf.Max(1, def.frames);
            var frames = new Sprite[n];
            for (int i = 0; i < n; i++)
                frames[i] = Sprite.Create(tex, new Rect(i * def.w, 0, def.w, def.h), new Vector2(0.5f, def.sink / Mathf.Max(1, def.h)), 1f / Mathf.Max(1, dot), 0, SpriteMeshType.FullRect);
            Cache[def.id] = frames;
            return frames;
        }
    }
}
