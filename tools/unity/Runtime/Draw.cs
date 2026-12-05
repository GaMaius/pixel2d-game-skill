using UnityEngine;

namespace Arcana.Game
{
    /// <summary>코드로 만드는 단순한 그림 조각들(흰 사각형, 원, 선). 임시 화면 요소에 쓴다.</summary>
    public static class Draw
    {
        /// <summary>지금 지역의 빛깔(저녁·밤·어두운 방). 사람과 물건 그림에 곱한다.</summary>
        public static Color SceneTint = Color.white;

        /// <summary>지금 지역의 참 둘레 빛(저녁·밤·어두운 방). 빛 연산(LightField)이 켜져 있으면 그림에는 곱하지 않고(SceneTint 는 흰색) 빛 지도의 바탕이 된다.</summary>
        public static Color Ambient = Color.white;

        private static Material _material;
        private static Sprite _white;
        private static Sprite _circle;

        /// <summary>조명과 무관하게 그대로 그리는 재질. 선과 임시 도형에 쓴다.</summary>
        public static Material UnlitMaterial
        {
            get
            {
                if (_material == null)
                {
                    Shader sh = Shader.Find("Sprites/Default");
                    if (sh == null) sh = Shader.Find("Universal Render Pipeline/2D/Sprite-Unlit-Default");
                    _material = new Material(sh);
                }
                return _material;
            }
        }

        public static Sprite White
        {
            get
            {
                if (_white == null)
                {
                    var t = new Texture2D(4, 4, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point };
                    var px = new Color32[16];
                    for (int i = 0; i < px.Length; i++) px[i] = new Color32(255, 255, 255, 255);
                    t.SetPixels32(px);
                    t.Apply();
                    _white = Sprite.Create(t, new Rect(0, 0, 4, 4), new Vector2(0.5f, 0.5f), 4f);
                }
                return _white;
            }
        }

        public static Sprite Circle
        {
            get
            {
                if (_circle == null)
                {
                    const int n = 64;
                    var t = new Texture2D(n, n, TextureFormat.RGBA32, false) { filterMode = FilterMode.Bilinear };
                    var px = new Color32[n * n];
                    for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(n / 2f, n / 2f));
                        px[y * n + x] = new Color32(255, 255, 255, (byte)(d <= n / 2f - 1 ? 255 : 0));
                    }
                    t.SetPixels32(px);
                    t.Apply();
                    _circle = Sprite.Create(t, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f), n);
                }
                return _circle;
            }
        }

        private static Sprite _glow;

        /// <summary>가운데가 밝고 가장자리로 스러지는 둥근 빛. 불빛에 쓴다.</summary>
        /// <summary>발밑 그림자의 색(docs/08-art-rules.md 3.6절). 배치물·사람·짐승이 같은 색을 쓴다.</summary>
        public static readonly Color ShadowColor = new Color(20 / 255f, 14 / 255f, 30 / 255f, 0.45f);

        /// <summary>
        /// 그림자 타원의 가운데를 밑동보다 얼마나 아래에 두나(타원 높이에 대한 비율). 0이면 밑동에 가운데가 걸려
        /// 위쪽 절반이 물건에 가려 거의 안 보였다(2026-11-19 둘러보기 화면). 0.3이면 타원의 80%가 밑동 아래에 나온다.
        /// </summary>
        public const float ShadowDrop = 0.3f;

        private static readonly System.Collections.Generic.Dictionary<long, Sprite> _ellipses = new System.Collections.Generic.Dictionary<long, Sprite>();

        /// <summary>
        /// 도트 격자에 맞춘 납작한 타원(가장자리가 흐리지 않다). w×h 점, 한 점 = dot 픽셀. 가운데가 기준점이다.
        /// 발밑 그림자에 쓴다: 그림자가 없으면 물건이 땅에 닿지 않고 떠 보인다.
        /// </summary>
        public static Sprite PixelEllipse(int w, int h, int dot)
        {
            w = Mathf.Max(2, w); h = Mathf.Max(2, h); dot = Mathf.Max(1, dot);
            long key = ((long)w << 32) | ((long)h << 16) | (long)dot;
            if (_ellipses.TryGetValue(key, out Sprite s) && s != null) return s;
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            var px = new Color32[w * h];
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                float dx = (x + 0.5f - w / 2f) / (w / 2f), dy = (y + 0.5f - h / 2f) / (h / 2f);
                px[y * w + x] = new Color32(255, 255, 255, (byte)(dx * dx + dy * dy <= 1f ? 255 : 0));
            }
            t.SetPixels32(px);
            t.Apply();
            s = Sprite.Create(t, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), 1f / dot, 0, SpriteMeshType.FullRect);
            _ellipses[key] = s;
            return s;
        }

        public static Sprite Glow
        {
            get
            {
                if (_glow == null)
                {
                    const int n = 128;
                    var t = new Texture2D(n, n, TextureFormat.RGBA32, false) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
                    var px = new Color32[n * n];
                    for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(n / 2f, n / 2f)) / (n / 2f);
                        float a = Mathf.Clamp01(1f - d);
                        px[y * n + x] = new Color32(255, 255, 255, (byte)(a * a * 255f));
                    }
                    t.SetPixels32(px);
                    t.Apply();
                    _glow = Sprite.Create(t, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f), n);
                }
                return _glow;
            }
        }

        /// <summary>크기 1×1(월드 단위)짜리 흰 사각형. localScale 로 크기를 정한다.</summary>
        public static SpriteRenderer Rect(Transform parent, string name, Color color, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = White;
            sr.sharedMaterial = UnlitMaterial;
            sr.color = color;
            sr.sortingOrder = order;
            return sr;
        }

        public static LineRenderer Line(Transform parent, string name, float width, int order, bool loop = false)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var lr = go.AddComponent<LineRenderer>();
            lr.useWorldSpace = false;
            lr.sharedMaterial = UnlitMaterial;
            lr.widthMultiplier = width;
            lr.loop = loop;
            lr.numCapVertices = 0;
            lr.sortingOrder = order;
            lr.positionCount = 0;
            return lr;
        }

        public static void SetColor(LineRenderer lr, Color c)
        {
            lr.startColor = c;
            lr.endColor = c;
        }

        /// <summary>중심이 원점인 호(각도는 도 단위, 0=오른쪽, 반시계).</summary>
        public static void SetArc(LineRenderer lr, float radius, float fromDeg, float toDeg, int segments, bool pie = false)
        {
            int extra = pie ? 2 : 0;
            lr.positionCount = segments + 1 + extra;
            int k = 0;
            if (pie) lr.SetPosition(k++, Vector3.zero);
            for (int i = 0; i <= segments; i++)
            {
                float a = Mathf.Lerp(fromDeg, toDeg, i / (float)segments) * Mathf.Deg2Rad;
                lr.SetPosition(k++, new Vector3(Mathf.Cos(a) * radius, Mathf.Sin(a) * radius, 0f));
            }
            if (pie) lr.SetPosition(k, Vector3.zero);
        }
    }
}
