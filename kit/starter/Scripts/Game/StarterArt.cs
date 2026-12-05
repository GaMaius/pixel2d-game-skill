using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 시작 뼈대의 임시 그림: 코드로 찍은 풀밭·나무·등·모닥불·사람. 모두 밑변 가운데가 기준점(발밑)이다.
    /// 기준 화면을 정하면 생성 그림(스킬의 references/art-pipeline.md)으로 바꾸고 이 파일은 지운다.
    /// </summary>
    public static class StarterArt
    {
        private static float Hash(int x, int y)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263);
                h = (h ^ (h >> 13)) * 1274126177u;
                return ((h ^ (h >> 16)) & 0xffff) / 65535f;
            }
        }

        private static Sprite Make(Color32[] px, int w, int h, int dot, Vector2 pivot)
        {
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Repeat };
            t.SetPixels32(px);
            t.Apply();
            return Sprite.Create(t, new Rect(0, 0, w, h), pivot, 1f / dot, 0, SpriteMeshType.FullRect);
        }

        /// <summary>풀밭 타일(64×64점). 네 단의 초록에 잔 무늬.</summary>
        public static Sprite Grass(int dot)
        {
            const int n = 64;
            var px = new Color32[n * n];
            Color32[] ramp = { new Color32(58, 110, 52, 255), new Color32(70, 128, 58, 255), new Color32(84, 146, 66, 255), new Color32(104, 164, 78, 255) };
            for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++)
            {
                float v = Hash(x / 2, y / 2) * 0.6f + Hash(x, y) * 0.4f;
                px[y * n + x] = ramp[v < 0.25f ? 0 : v < 0.62f ? 1 : v < 0.9f ? 2 : 3];
            }
            return Make(px, n, n, dot, new Vector2(0.5f, 0.5f));
        }

        private static void Disc(Color32[] px, int w, int h, float cx, float cy, float rx, float ry, Color32 dark, Color32 mid, Color32 lite)
        {
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                float dx = (x + 0.5f - cx) / rx, dy = (y + 0.5f - cy) / ry, d = dx * dx + dy * dy;
                if (d > 1f) continue;
                // 빛은 왼쪽 위에서: 왼쪽 위가 밝고 오른쪽 아래가 어둡다. 가장자리 한 점은 짙은 테.
                float shade = (-dx + dy) * 0.5f + Hash(x, y) * 0.25f;
                px[y * w + x] = d > 0.86f ? dark : shade > 0.28f ? lite : shade > -0.2f ? mid : dark;
            }
        }

        private static void Box(Color32[] px, int w, int x0, int y0, int x1, int y1, Color32 c)
        {
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) px[y * w + x] = c;
        }

        public static Sprite Tree()
        {
            const int w = 64, h = 92;
            var px = new Color32[w * h];
            Box(px, w, 28, 0, 35, 34, new Color32(96, 66, 44, 255));
            Box(px, w, 28, 0, 29, 34, new Color32(124, 88, 58, 255));
            Box(px, w, 35, 0, 35, 34, new Color32(62, 42, 34, 255));
            Disc(px, w, h, 32, 58, 30, 32, new Color32(30, 62, 40, 255), new Color32(52, 104, 54, 255), new Color32(86, 142, 66, 255));
            return Make(px, w, h, 2, new Vector2(0.5f, 0f));
        }

        public static Sprite Lamp()
        {
            const int w = 20, h = 68;
            var px = new Color32[w * h];
            Box(px, w, 9, 0, 11, 52, new Color32(120, 84, 48, 255));
            Box(px, w, 9, 0, 9, 52, new Color32(160, 116, 66, 255));
            Box(px, w, 6, 52, 14, 64, new Color32(70, 52, 40, 255));
            Box(px, w, 8, 54, 12, 62, new Color32(255, 214, 120, 255));
            Box(px, w, 9, 56, 11, 60, new Color32(255, 244, 196, 255));
            return Make(px, w, h, 2, new Vector2(0.5f, 0f));
        }

        public static Sprite Fire()
        {
            const int w = 26, h = 24;
            var px = new Color32[w * h];
            Disc(px, w, h, 13, 5, 12, 5, new Color32(60, 56, 62, 255), new Color32(104, 100, 108, 255), new Color32(140, 136, 140, 255));
            Disc(px, w, h, 13, 12, 6, 10, new Color32(214, 96, 36, 255), new Color32(250, 160, 50, 255), new Color32(255, 226, 130, 255));
            return Make(px, w, h, 2, new Vector2(0.5f, 0f));
        }

        /// <summary>사람(약 22×44점): 머리·몸통·다리. 옷 색만 받는다.</summary>
        public static Sprite Person(Color32 coat)
        {
            const int w = 24, h = 46;
            var px = new Color32[w * h];
            var ink = new Color32(40, 30, 36, 255);
            var skin = new Color32(232, 190, 150, 255);
            var hair = new Color32(120, 74, 46, 255);
            var boot = new Color32(92, 60, 42, 255);
            Box(px, w, 7, 0, 10, 9, boot); Box(px, w, 13, 0, 16, 9, boot);                       // 다리
            Box(px, w, 5, 9, 18, 28, ink); Box(px, w, 6, 10, 17, 27, coat);                       // 몸통
            Box(px, w, 6, 10, 8, 27, new Color32((byte)(coat.r + 26), (byte)(coat.g + 26), (byte)(coat.b + 30), 255));   // 왼쪽이 밝다
            Box(px, w, 6, 28, 17, 43, ink); Box(px, w, 7, 29, 16, 41, skin);                      // 머리
            Box(px, w, 6, 37, 17, 44, hair); Box(px, w, 6, 33, 8, 37, hair);
            Box(px, w, 13, 33, 14, 34, ink);                                                       // 눈
            return Make(px, w, h, 2, new Vector2(0.5f, 0f));
        }
    }
}
