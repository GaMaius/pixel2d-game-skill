using System;
using System.Collections.Generic;
using Arcana.Combat;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 8방향 스프라이트 시트 묶음. 시트 한 장 = 동작 하나. 가로는 프레임, 세로는 방향 8줄
    /// (위에서부터 0=오른쪽 1=오른쪽아래 2=아래 3=왼쪽아래 4=왼쪽 5=왼쪽위 6=위 7=오른쪽위).
    /// 파일은 tools/unity/export_to_unity.py 가 Resources/Sprites/&lt;묶음&gt;/ 에 넣는다.
    /// </summary>
    public class SpriteSet
    {
        [Serializable]
        private class ClipMeta
        {
            public string name = "";
            public int frames = 1;
            public bool loop;
            public float fps;
            public float hit = 0.5f;
            public int[] cell;
            public float[] pivot;
            public int[] startup;
            public int[] active;
            public int[] recovery;
            /// <summary>손바닥 자리(불을 받쳐 든 동작): 줄마다 프레임마다 x, y. 칸 좌표, y 는 위에서 센다. 없으면 비어 있다.</summary>
            public float[] hand;
        }

        [Serializable]
        private class SetMeta
        {
            public int[] cell;
            public float[] pivot;
            public float display_scale = 2f;
            public List<ClipMeta> clips = new List<ClipMeta>();
        }

        public float DisplayScale = 2f;
        private Vector2Int _cell = new Vector2Int(64, 64);
        private Vector2 _pivot = new Vector2(32, 32);
        private readonly Dictionary<string, ClipMeta> _clips = new Dictionary<string, ClipMeta>();
        private readonly Dictionary<string, Texture2D> _textures = new Dictionary<string, Texture2D>();
        private readonly Dictionary<string, Texture2D> _normals = new Dictionary<string, Texture2D>();

        /// <summary>그 동작의 법선 그림(본 그림과 같은 칸). 없으면 null — 그 묶음은 명암이 빛을 따르지 않는다.</summary>
        public Texture2D Normal(string clip) => _normals.TryGetValue(clip, out Texture2D t) ? t : null;
        private readonly Dictionary<long, Sprite> _cache = new Dictionary<long, Sprite>();
        private readonly Dictionary<string, int> _clipIndex = new Dictionary<string, int>();

        public static SpriteSet Load(string setName)
        {
            var json = Resources.Load<TextAsset>($"Sprites/{setName}/{setName}");
            if (json == null) return null;
            var meta = JsonUtility.FromJson<SetMeta>(json.text);
            if (meta == null) return null;
            var s = new SpriteSet { DisplayScale = meta.display_scale };
            if (Has(meta.cell, 2)) s._cell = new Vector2Int(meta.cell[0], meta.cell[1]);
            if (meta.pivot != null && meta.pivot.Length >= 2) s._pivot = new Vector2(meta.pivot[0], meta.pivot[1]);
            foreach (ClipMeta c in meta.clips)
            {
                var tex = Resources.Load<Texture2D>($"Sprites/{setName}/{setName}_{c.name}");
                var ntex = Resources.Load<Texture2D>($"Sprites/{setName}/{setName}_{c.name}_n");
                if (ntex != null) { ntex.filterMode = FilterMode.Point; s._normals[c.name] = ntex; }
                if (tex == null) continue;
                s._clipIndex[c.name] = s._clips.Count;
                s._clips[c.name] = c;
                s._textures[c.name] = tex;
            }
            return s;
        }

        private static bool Has(int[] a, int n) => a != null && a.Length >= n;

        public bool HasClip(string clip) => _clips.ContainsKey(clip);
        public int Frames(string clip) => _clips.TryGetValue(clip, out ClipMeta c) ? Mathf.Max(1, c.frames) : 1;
        public float Fps(string clip, float fallback) => _clips.TryGetValue(clip, out ClipMeta c) && c.fps > 0f ? c.fps : fallback;

        /// <summary>방향 벡터(y 위쪽이 +)를 시트의 줄 번호로 바꾼다.</summary>
        public static int DirectionRow(Vector2 dir)
        {
            if (dir.sqrMagnitude < 0.0001f) return 2;
            int idx = Mathf.RoundToInt(Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg / 45f);
            idx = ((idx % 8) + 8) % 8;
            return (8 - idx) % 8;
        }

        public Sprite Get(string clip, int frame, int row)
        {
            if (!_clips.TryGetValue(clip, out ClipMeta c)) return null;
            frame = Mathf.Clamp(frame, 0, Mathf.Max(1, c.frames) - 1);
            long key = ((long)_clipIndex[clip] << 32) | ((long)row << 16) | (uint)frame;
            if (_cache.TryGetValue(key, out Sprite sp)) return sp;
            Vector2Int cell = Has(c.cell, 2) ? new Vector2Int(c.cell[0], c.cell[1]) : _cell;
            Vector2 pivot = (c.pivot != null && c.pivot.Length >= 2) ? new Vector2(c.pivot[0], c.pivot[1]) : _pivot;
            Texture2D tex = _textures[clip];
            // 텍스처 좌표는 아래가 0이므로 위에서 센 줄 번호를 뒤집는다.
            var rect = new Rect(frame * cell.x, tex.height - (row + 1) * cell.y, cell.x, cell.y);
            var normPivot = new Vector2(pivot.x / cell.x, 1f - pivot.y / cell.y);
            sp = Sprite.Create(tex, rect, normPivot, 1f, 0, SpriteMeshType.FullRect);
            _cache[key] = sp;
            return sp;
        }

        /// <summary>
        /// 그 프레임의 손바닥 자리를 발밑(pivot)에서 잰 거리로 준다(그림 픽셀, y 위쪽이 +). 적어 둔 게 없으면 false.
        /// 불을 받쳐 든 주인공의 손끝 불이 손바닥 위에 앉게 쓴다(AreaScene.UpdateHandLight).
        /// </summary>
        public bool TryHand(string clip, int frame, int row, out Vector2 offset)
        {
            offset = Vector2.zero;
            if (clip == null || !_clips.TryGetValue(clip, out ClipMeta c) || c.hand == null) return false;
            int n = Mathf.Max(1, c.frames);
            int i = (row * n + Mathf.Clamp(frame, 0, n - 1)) * 2;
            if (i + 1 >= c.hand.Length) return false;
            Vector2 pivot = (c.pivot != null && c.pivot.Length >= 2) ? new Vector2(c.pivot[0], c.pivot[1]) : _pivot;
            offset = new Vector2(c.hand[i] + 0.5f - pivot.x, pivot.y - (c.hand[i + 1] + 0.5f));
            return true;
        }

        /// <summary>
        /// 공격 동작의 진행(단계, 단계 안 진행 0~1)을 시트 프레임으로 바꾼다.
        /// 단계별 프레임 지정이 있으면 그것을, 없으면 "가장 빠른 순간(hit)"을 타격 단계에 맞춘다.
        /// </summary>
        public int AttackFrame(string clip, MovePhase phase, float progress)
        {
            if (!_clips.TryGetValue(clip, out ClipMeta c)) return 0;
            int count = Mathf.Max(1, c.frames);
            int[] list = phase == MovePhase.Active ? c.active : phase == MovePhase.Recovery ? c.recovery : c.startup;
            if (Has(c.startup, 1) || Has(c.active, 1) || Has(c.recovery, 1))
            {
                if (!Has(list, 1)) return 0;
                int idx = Mathf.Clamp((int)(Mathf.Clamp(progress, 0f, 0.999f) * list.Length), 0, list.Length - 1);
                return Mathf.Clamp(list[idx], 0, count - 1);
            }
            float h = c.hit, w = 0.08f, u = 0f;
            switch (phase)
            {
                case MovePhase.Startup: u = (h - w) * progress; break;
                case MovePhase.Active: u = (h - w) + 2f * w * progress; break;
                case MovePhase.Recovery: u = (h + w) + (1f - h - w) * progress; break;
            }
            return Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(u) * (count - 1)), 0, count - 1);
        }
    }
}
