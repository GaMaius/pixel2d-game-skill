using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 빛 연산(2026-12-02, 사용자: "빛 연산을 잘 한다면 더 실감나는 게임 — 약간 마크 쉐이더같이").
    /// 전에는 장면 빛깔(저녁·밤)을 모든 그림에 똑같이 곱하고, 불 둘레에 둥근 빛 그림을 얹었다 — 밤이 어두운 것이 아니라 푸르스름할 뿐이었고
    /// 불은 둘레를 밝히지 못했다. 이제 화면과 같은 크기의 "빛 지도"를 따로 그려 화면에 곱한다:
    ///   빛 지도 = 둘레 빛(시간대·방의 빛깔) + 빛마다 둥글게 스러지는 색(더하기)
    /// 불 가까이는 제 색으로 따뜻하게 밝고, 멀어지면 둘레 빛으로 가라앉는다. 그림의 재질은 건드리지 않는다(맞을 때 번쩍이는 재질도 그대로).
    /// 빛 지도는 작게(화면의 4분의 1) 그려 부드럽게 늘인다. 빛 그림은 따로 둔 층(Layer)에 있어 보통 화면에는 나오지 않는다.
    /// 끄기: 실행 인자 -arcanaNoLight (견주어 볼 때).
    /// </summary>
    public class LightField : MonoBehaviour
    {
        public const int Layer = 31;
        /// <summary>화면에 곱하는 판의 차례: 사람·물건(10000 안팎)보다 위, 베기·번쩍임(29000~)보다 아래. 효과는 제 빛으로 보인다.</summary>
        public const int OverlayOrder = 20000;

        public static bool On = true;
        public static LightField Main { get; private set; }

        /// <summary>둘레 빛. 흰색이면 한낮(곱해도 그대로).</summary>
        public Color Ambient = Color.white;

        private Camera _main, _cam;
        private RenderTexture _rt;
        private MeshRenderer _quad;
        private Material _mul;
        private static Material _add;

        public static Material AddMaterial
        {
            get
            {
                if (_add == null)
                {
                    Shader sh = Resources.Load<Shader>("Shaders/LightAdd");
                    _add = new Material(sh != null ? sh : Shader.Find("Sprites/Default"));
                }
                return _add;
            }
        }

        public static void Ensure(Camera main)
        {
            if (!On || Main != null || main == null) return;
            Shader mul = Resources.Load<Shader>("Shaders/LightMultiply");
            if (mul == null || !mul.isSupported || Resources.Load<Shader>("Shaders/LightAdd") == null) { On = false; return; }
            var go = new GameObject("LightField");
            go.transform.SetParent(main.transform, false);
            Main = go.AddComponent<LightField>();
            Main.Init(main, mul);
        }

        private void Init(Camera main, Shader mul)
        {
            _main = main;
            _main.cullingMask &= ~(1 << Layer);
            _rt = new RenderTexture(LightProfile.MapWidth, LightProfile.MapHeight, 0, RenderTextureFormat.ARGB32) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp, name = "LightMap" };
            var cgo = new GameObject("LightCamera");
            cgo.transform.SetParent(transform, false);
            _cam = cgo.AddComponent<Camera>();
            _cam.orthographic = true;
            _cam.cullingMask = 1 << Layer;
            _cam.clearFlags = CameraClearFlags.SolidColor;
            _cam.backgroundColor = Ambient;
            _cam.targetTexture = _rt;
            _cam.depth = _main.depth - 5;
            _cam.aspect = 16f / 9f;
            _cam.allowHDR = false;
            _cam.allowMSAA = false;

            var qgo = new GameObject("LightOverlay");
            qgo.transform.SetParent(transform, false);
            qgo.transform.localPosition = new Vector3(0, 0, 5f);
            var mf = qgo.AddComponent<MeshFilter>();
            var mesh = new Mesh { name = "LightQuad" };
            mesh.vertices = new[] { new Vector3(-0.5f, -0.5f), new Vector3(0.5f, -0.5f), new Vector3(0.5f, 0.5f), new Vector3(-0.5f, 0.5f) };
            mesh.uv = new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) };
            mesh.triangles = new[] { 0, 2, 1, 0, 3, 2 };
            mf.sharedMesh = mesh;
            _quad = qgo.AddComponent<MeshRenderer>();
            _mul = new Material(mul) { mainTexture = _rt };
            _quad.sharedMaterial = _mul;
            _quad.sortingOrder = OverlayOrder;
            _quad.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            _quad.receiveShadows = false;
        }

        private void LateUpdate()
        {
            if (_main == null) return;
            float h = _main.orthographicSize * 2f, w = h * 16f / 9f;
            _cam.orthographicSize = _main.orthographicSize;
            _cam.backgroundColor = new Color(Ambient.r, Ambient.g, Ambient.b, 1f);
            // 화면보다 한 점 크게 덮는다(가장자리에 밝은 줄이 서지 않게).
            _quad.transform.localScale = new Vector3(w + 4f, h + 4f, 1f);
        }

        private void OnDestroy()
        {
            if (_rt != null) _rt.Release();
            if (Main == this) Main = null;
        }

        /// <summary>
        /// 이미 있는 "둥근 빛 그림"에 빛 지도의 빛을 짝지어 붙인다. 그 그림이 켜지고 꺼지고 움직이고 깜박이는 대로 따른다.
        /// reach: 빛 그림보다 몇 배 멀리 닿나. gain: 세기.
        /// </summary>
        /// owner: 이 빛을 내는(든) 몸. 그 몸은 이 빛으로 제 그림자를 드리우지 않는다. 나중에 정하려면 Own.
        /// shadows: 그림자를 만드나. 베기·번쩍임처럼 잠깐 번쩍이는 빛은 false(휘두른 사람의 그림자가 하나 더 생기고 몸의 명암을 빼앗았다).
        public static void Twin(SpriteRenderer glow, float reach = LightProfile.Reach, float gain = LightProfile.Gain, SpriteRenderer owner = null, bool shadows = true)
        {
            if (!On || glow == null || glow.GetComponentInChildren<LightTwin>() != null) return;
            var go = new GameObject("Light");
            go.layer = Layer;
            go.transform.SetParent(glow.transform, false);
            go.transform.localScale = new Vector3(reach, reach, 1f);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Draw.Glow;
            sr.sharedMaterial = AddMaterial;
            var twin = go.AddComponent<LightTwin>();
            twin.Source = glow;
            twin.Self = sr;
            twin.Gain = gain;
            twin.Owner = owner;
            twin.Shadows = shadows;
        }

        /// <summary>그 빛 그림의 빛에 임자를 정한다(손에 든 불 → 든 사람).</summary>
        public static void Own(SpriteRenderer glow, SpriteRenderer owner)
        {
            if (glow == null) return;
            var twin = glow.GetComponentInChildren<LightTwin>();
            if (twin != null) twin.Owner = owner;
        }
    }

    /// <summary>빛 지도의 빛 하나. 짝인 빛 그림(Source)을 프레임마다 따른다.</summary>
    public class LightTwin : MonoBehaviour
    {
        public SpriteRenderer Source, Self;
        /// <summary>이 빛을 내는 몸(제 그림자를 만들지 않는다). 없으면 누구의 것도 아니다.</summary>
        public SpriteRenderer Owner;
        /// <summary>그림자를 만드나(눕는 그림자와 몸의 명암에 드나).</summary>
        public bool Shadows = true;
        public float Gain = 1f;

        private void OnEnable() => CastShadow.Register(this);
        private void OnDisable() => CastShadow.Unregister(this);

        private void LateUpdate()
        {
            if (Source == null) { Destroy(gameObject); return; }
            bool on = Source.enabled && Source.gameObject.activeInHierarchy;
            if (Self.enabled != on) Self.enabled = on;
            if (!on) return;
            Color c = Source.color;
            Self.color = new Color(c.r, c.g, c.b, Mathf.Clamp01(c.a * Gain));
        }
    }
}
