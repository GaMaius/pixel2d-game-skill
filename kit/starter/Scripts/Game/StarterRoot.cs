using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Arcana.Game
{
    /// <summary>
    /// 시작 뼈대(pixel2d-game 스킬의 킷). 새 프로젝트가 처음 띄우는 화면: 장면 파일에는 아무것도 없고, 여기서 다 짓는다.
    ///  - 1920×1080 기준 화면, 16:9 밖은 검은 띠. 도트 한 점 = 화면 2픽셀.
    ///  - 땅(코드로 찍은 풀밭 타일), 나무·등·모닥불, WASD 로 걷는 사람.
    ///  - 빛의 표준 그대로: 빛 지도(LightField) + 눕는 그림자(CastShadow) + 화면 마무리(PostLook) + 흐르는 하루(DayCycle).
    /// 그림은 모두 임시(코드로 찍은 것)다. 기준 화면을 정하면 생성 그림으로 바꾼다(스킬의 2단계).
    ///
    /// 확인용 실행: -kitShot &lt;폴더&gt; — 하루를 여섯 때로 돌려 화면을 찍고 끝낸다(result.txt 가 OK).
    /// 하루의 길이: 기본 90초에 한 바퀴(-kitDay &lt;초&gt;). 실제 게임에서는 시계를 Core 에 두고 그 값을 넘긴다.
    /// </summary>
    public class StarterRoot : MonoBehaviour
    {
        private const int Dot = 2;                      // 도트 한 점 = 화면 2픽셀
        private Camera _cam;
        private Transform _player;
        private SpriteRenderer _playerBody, _fireGlow;
        private float _phase = 0.6f, _daySeconds = 90f, _t;
        private string _shotDir;
        private Vector2 _pos = new Vector2(960, 520);

        private void Awake()
        {
            Time.fixedDeltaTime = 1f / 60f;
            Application.targetFrameRate = 60;
            string[] args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-kitShot");
            if (i >= 0 && i + 1 < args.Length) _shotDir = args[i + 1];
            i = Array.IndexOf(args, "-kitDay");
            if (i >= 0 && i + 1 < args.Length && float.TryParse(args[i + 1], out float sec)) _daySeconds = Mathf.Max(8f, sec);

            _cam = Camera.main;
            if (_cam == null)
            {
                _cam = new GameObject("Main Camera").AddComponent<Camera>();
                _cam.tag = "MainCamera";
                _cam.gameObject.AddComponent<AudioListener>();
            }
            _cam.orthographic = true;
            _cam.orthographicSize = 540f;
            _cam.transform.position = new Vector3(960f, 540f, -10f);
            _cam.clearFlags = CameraClearFlags.SolidColor;
            _cam.backgroundColor = new Color(0.05f, 0.05f, 0.07f);
            var bars = new GameObject("LetterboxCamera").AddComponent<Camera>();
            bars.transform.SetParent(transform, false);
            bars.depth = _cam.depth - 10;
            bars.clearFlags = CameraClearFlags.SolidColor;
            bars.backgroundColor = Color.black;
            bars.cullingMask = 0;

            LightField.Ensure(_cam);
            PostLook.Ensure(_cam);
            BuildGround();
            foreach (Vector2 p in new[] { new Vector2(420, 760), new Vector2(1500, 700), new Vector2(1180, 300), new Vector2(300, 260), new Vector2(1660, 240) })
                Prop("Tree", StarterArt.Tree(), p);
            foreach (Vector2 p in new[] { new Vector2(760, 640), new Vector2(1320, 560) })
                Lamp(p);
            Campfire(new Vector2(700, 360));
            _playerBody = Body("Player", StarterArt.Person(new Color32(46, 52, 96, 255)), _pos, true);
            _player = _playerBody.transform.parent;
            if (_shotDir != null) StartCoroutine(Shots());
        }

        private void BuildGround()
        {
            var g = new GameObject("Ground").AddComponent<SpriteRenderer>();
            g.transform.SetParent(transform, false);
            g.sprite = StarterArt.Grass(Dot);
            g.sharedMaterial = Draw.UnlitMaterial;
            g.drawMode = SpriteDrawMode.Tiled;
            g.size = new Vector2(1920 + 256, 1080 + 256);
            g.transform.position = new Vector3(960, 540, 0);
            g.sortingOrder = -32000;
        }

        /// <summary>서 있는 것 하나: 본체(발밑이 기준점) + 발밑 타원 그림자 + 눕는 그림자.</summary>
        private SpriteRenderer Body(string name, Sprite sprite, Vector2 pos, bool moving)
        {
            var root = new GameObject(name);
            root.transform.SetParent(transform, false);
            root.transform.position = pos;
            var sh = new GameObject("Shadow").AddComponent<SpriteRenderer>();
            sh.transform.SetParent(root.transform, false);
            sh.sprite = Draw.PixelEllipse(Mathf.RoundToInt(sprite.rect.width * 0.7f), 8, Dot);
            sh.sharedMaterial = Draw.UnlitMaterial;
            sh.color = Draw.ShadowColor;
            sh.sortingOrder = -16000;
            var body = new GameObject("Body").AddComponent<SpriteRenderer>();
            body.transform.SetParent(root.transform, false);
            body.sprite = sprite;
            body.sharedMaterial = Draw.UnlitMaterial;
            body.sortingOrder = 10000 - Mathf.RoundToInt(pos.y);
            CastShadow.Attach(body, moving);
            return body;
        }

        private void Prop(string name, Sprite sprite, Vector2 pos) => Body(name, sprite, pos, false);

        private SpriteRenderer Glow(Transform parent, Vector2 local, float size, Color color)
        {
            var g = new GameObject("Glow").AddComponent<SpriteRenderer>();
            g.transform.SetParent(parent, false);
            g.transform.localPosition = local;
            g.transform.localScale = new Vector3(size, size * 0.72f, 1f);
            g.sprite = Draw.Glow;
            g.sharedMaterial = Draw.UnlitMaterial;
            g.color = color;
            g.sortingOrder = -15000;
            LightField.Twin(g);          // 이 한 줄로 빛 지도의 빛이 된다
            return g;
        }

        private void Lamp(Vector2 pos)
        {
            SpriteRenderer body = Body("Lamp", StarterArt.Lamp(), pos, false);
            Glow(body.transform.parent, new Vector2(0, 110), 150f, new Color(1f, 0.78f, 0.42f, 0.5f));
        }

        private void Campfire(Vector2 pos)
        {
            SpriteRenderer body = Body("Campfire", StarterArt.Fire(), pos, false);
            _fireGlow = Glow(body.transform.parent, new Vector2(0, 16), 230f, new Color(1f, 0.70f, 0.34f, 0.55f));
        }

        private void Letterbox()
        {
            float target = 16f / 9f, cur = (float)Screen.width / Mathf.Max(1, Screen.height);
            if (cur < target) { float h = cur / target; _cam.rect = new Rect(0f, (1f - h) * 0.5f, 1f, h); }
            else { float w = target / cur; _cam.rect = new Rect((1f - w) * 0.5f, 0f, w, 1f); }
        }

        private void Update()
        {
            Letterbox();
            _t += Time.deltaTime;
            if (_shotDir == null) _phase = DayCycle.Wrap(_phase + Time.deltaTime * 4f / _daySeconds);
            // 걷기(임시: 규칙은 Core 에 60분의 1초 걸음으로 둔다. 여기는 보이는 것만).
            Vector2 move = Vector2.zero;
            Keyboard k = Keyboard.current;
            if (k != null)
            {
                if (k.wKey.isPressed) move.y += 1; if (k.sKey.isPressed) move.y -= 1;
                if (k.aKey.isPressed) move.x -= 1; if (k.dKey.isPressed) move.x += 1;
                if (k.escapeKey.wasPressedThisFrame) Application.Quit();
            }
            if (move.sqrMagnitude > 0f) _pos += move.normalized * 300f * Time.deltaTime;
            _pos = new Vector2(Mathf.Clamp(_pos.x, 40, 1880), Mathf.Clamp(_pos.y, 40, 1000));
            _player.position = new Vector3(Mathf.Round(_pos.x / Dot) * Dot, Mathf.Round(_pos.y / Dot) * Dot, 0);
            _playerBody.sortingOrder = 10000 - Mathf.RoundToInt(_pos.y);
            if (move.x != 0) _playerBody.flipX = move.x < 0;
            // 불의 깜박임: 빛 그림의 크기·짙기만 흔들면 빛 지도의 빛도 따라 흔들린다.
            float flick = Mathf.Sin(_t * 7f) * 0.04f + Mathf.Sin(_t * 13f) * 0.03f;
            _fireGlow.transform.localScale = new Vector3(230f * (1f + flick), 230f * 0.72f * (1f + flick), 1f);
            ApplyLight();
        }

        /// <summary>그때의 빛깔 → 둘레 빛, 해의 쪽. 실제 게임에서는 지역의 빛깔(날씨·방)을 곱해 넘긴다.</summary>
        private void ApplyLight()
        {
            Color amb = LightProfile.PressAmbient(DayCycle.Ambient(_phase));
            if (LightField.Main != null) LightField.Main.Ambient = amb;
            CastShadow.SetSun(amb, true, _phase);
            CastShadow.Touch();
        }

        private IEnumerator Shots()
        {
            Directory.CreateDirectory(_shotDir);
            yield return new WaitForSecondsRealtime(1f);
            float[] phases = { 0.15f, 0.6f, 1.5f, 2.4f, 2.9f, 3.5f };
            for (int i = 0; i < phases.Length; i++)
            {
                _phase = phases[i];
                yield return new WaitForSecondsRealtime(0.6f);
                ScreenCapture.CaptureScreenshot(Path.Combine(_shotDir, $"kit_{i}.png"));
                yield return new WaitForSecondsRealtime(0.3f);
            }
            File.WriteAllText(Path.Combine(_shotDir, "result.txt"),
                (LightField.Main != null ? "OK" : "FAIL 빛 지도가 없다(셰이더가 Resources/Shaders 에 있는가)") + "\n");
            Application.Quit();
        }
    }

    /// <summary>장면이 열리면 게임을 만든다. 장면 파일에는 아무것도 배치하지 않는다.</summary>
    public static class StarterBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Start()
        {
            if (UnityEngine.Object.FindFirstObjectByType<StarterRoot>() != null) return;
            new GameObject("Game").AddComponent<StarterRoot>();
        }
    }
}
