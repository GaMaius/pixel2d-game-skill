using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Arcana.Game
{
    /// <summary>
    /// 코드로 만드는 uGUI 조각. 기준 해상도 1920×1080, 위치는 왼쪽 위에서 잰다(y는 아래로 +).
    ///
    /// 화면의 짜임(docs/03-art-ui.md 6절, docs/08-art-rules.md 3.7절):
    ///  - 모든 UI는 16:9 안전 영역(1920×1080) 안에 놓인다. 창이 16:9가 아니면 월드처럼 검은 띠 안쪽에만 그린다
    ///    (전에는 4:3 창에서 수첩·책이 화면 오른쪽 밖으로 잘렸다).
    ///  - 창틀·게이지·키 모자는 도트 그림(tools/ui/build_ui.py)을 9칸으로 늘여 쓴다. 한 점 = 화면 2픽셀.
    ///  - 글자는 윤곽선 글꼴(NotoSansKR). 월드 위의 글자에는 두 픽셀 아래로 짙은 그림자를 준다.
    /// </summary>
    public static class Ui
    {
        // 글꼴은 가변 글꼴(NotoSansKR.ttf)의 기본값이 가장 가는 Thin(100)이라, 모든 글자가 흐리게 보였다(2026-11-21).
        // 보통 굵기(500)와 굵은 굵기(700)를 따로 뽑아 쓴다(fontTools 로 뽑음, docs/08-art-rules.md 3.7절).
        // 2026-12-02(사용자: "폰트 퀄리티를 올려야"): 도트 그림 위에 매끈한 고딕이 따로 놀았다. 본문은 픽셀 한글 글꼴(Neo둥근모 Pro, OFL),
        // 제목은 Diphylleia(OFL)로 바꾼다. 픽셀 글꼴은 16점 격자라 크기를 16의 배수·반배수(16·24·32·48…)로 맞춰야 획이 고르다(Snap).
        // 굵은 글꼴이 따로 없어, 굵게(Bold)는 색으로 구별하고 글꼴은 그대로 둔다. 끄기: -arcanaOldFont.
        public static bool PixelFont = true;
        private static Font _font, _bold, _title;
        public static Font Font => _font != null ? _font : (_font = (PixelFont ? Resources.Load<Font>("Fonts/NeoDunggeunmoPro-Regular") : null)
            ?? Resources.Load<Font>("Fonts/NotoSansKR-Medium") ?? Resources.Load<Font>("Fonts/NotoSansKR"));
        public static Font BoldFont => _bold != null ? _bold : (_bold = PixelFont ? Font : Resources.Load<Font>("Fonts/NotoSansKR-Bold") ?? Font);
        /// <summary>제목(게임 이름, 지역 이름, 맺음 화면)의 글꼴.</summary>
        public static Font TitleFont => _title != null ? _title : (_title = Resources.Load<Font>("Fonts/Diphylleia-Regular") ?? Font);

        /// <summary>픽셀 글꼴의 크기를 획이 고르게 나오는 값으로: 16의 반배수.</summary>
        public static int Snap(int size)
        {
            if (!PixelFont) return size;
            return size <= 18 ? 16 : size <= 27 ? 24 : size <= 39 ? 32 : size <= 56 ? 48 : size <= 80 ? 64 : 96;
        }

        /// <summary>제목 글꼴로 바꾼다(크기는 그대로 — 부드러운 글꼴이라 맞출 격자가 없다).</summary>
        public static Text Title(Text t, int size)
        {
            t.font = TitleFont;
            t.fontSize = size;
            t.fontStyle = FontStyle.Normal;
            return t;
        }

        // 색(세계와 같은 따뜻한 쪽). 창틀 그림의 색과 맞춘다.
        public static readonly Color Ink = new Color32(30, 23, 27, 255);
        public static readonly Color Cream = new Color32(244, 236, 214, 255);      // 어두운 창 위의 본문
        public static readonly Color Muted = new Color32(178, 168, 150, 255);      // 어두운 창 위의 보조
        public static readonly Color Brass = new Color32(226, 186, 112, 255);      // 제목·이름·강조
        public static readonly Color PaperInk = new Color32(46, 34, 26, 255);      // 종이 위의 본문
        public static readonly Color PaperMuted = new Color32(118, 96, 72, 255);   // 종이 위의 보조
        public static readonly Color PaperRed = new Color32(128, 46, 36, 255);     // 종이 위의 붉은 메모
        public static readonly Color TextShadow = new Color32(16, 11, 14, 200);

        /// <summary>
        /// 화면 하나의 바탕. 바깥 캔버스는 화면 전체(16:9를 넘치는 쪽으로 늘어남), 그 안의 1920×1080 안전 영역 캔버스를 돌려준다.
        /// </summary>
        public static Canvas Canvas(Transform parent, string name, int order)
        {
            var go = new GameObject(name, typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            go.transform.SetParent(parent, false);
            var canvas = go.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = order;
            var scaler = go.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;   // 1920×1080 이 화면 안에 다 들어오게
            scaler.referencePixelsPerUnit = 100f;
            var safe = new GameObject("Safe", typeof(RectTransform), typeof(Canvas), typeof(GraphicRaycaster));
            safe.transform.SetParent(go.transform, false);
            var rt = (RectTransform)safe.transform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = Vector2.zero;
            rt.sizeDelta = new Vector2(1920, 1080);
            return safe.GetComponent<Canvas>();
        }

        public static RectTransform Place(RectTransform rt, Vector2 pos, Vector2 size)
        {
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0, 1);
            rt.anchoredPosition = new Vector2(pos.x, -pos.y);
            rt.sizeDelta = size;
            return rt;
        }

        public static Image Panel(Transform parent, Vector2 pos, Vector2 size, Color color, string name = "Panel")
        {
            var go = new GameObject(name, typeof(Image));
            go.transform.SetParent(parent, false);
            var img = go.GetComponent<Image>();
            img.color = color;
            img.raycastTarget = false;
            Place(img.rectTransform, pos, size);
            return img;
        }

        public static Text Label(Transform parent, Vector2 pos, Vector2 size, int fontSize, Color color, string text = "",
            TextAnchor anchor = TextAnchor.UpperLeft, bool wrap = false)
        {
            var go = new GameObject("Label", typeof(Text));
            go.transform.SetParent(parent, false);
            var t = go.GetComponent<Text>();
            t.font = Font;
            t.fontSize = Snap(fontSize);
            t.color = color;
            t.text = text;
            t.alignment = anchor;
            t.horizontalOverflow = wrap ? HorizontalWrapMode.Wrap : HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            t.lineSpacing = PixelFont ? 1.32f : 1.15f;      // 픽셀 글꼴은 줄 사이가 좁게 잡혀 있다
            t.raycastTarget = false;
            Place(t.rectTransform, pos, size);
            return t;
        }

        /// <summary>글자에 두 픽셀(한 점) 아래·오른쪽으로 짙은 그림자. 월드 위나 어두운 창 위의 글자에 쓴다.</summary>
        public static Text Shade(Text t, float alpha = 0.8f)
        {
            var s = t.gameObject.AddComponent<Shadow>();
            s.effectColor = new Color(TextShadow.r, TextShadow.g, TextShadow.b, alpha);
            s.effectDistance = new Vector2(2f, -2f);
            return t;
        }

        public static Text Bold(Text t)
        {
            t.font = BoldFont;
            if (t.font == Font && !PixelFont) t.fontStyle = FontStyle.Bold;     // 굵은 글꼴이 없을 때만 흉내(픽셀 글꼴은 흉내 내면 뭉개진다)
            return t;
        }

        // ─── 도트 창틀(Resources/UI, tools/ui/build_ui.py) ───────────────────────────────

        [Serializable] private class SpriteSpec { public string name = ""; public int[] border = new int[4]; public bool tiled; }
        [Serializable] private class SpriteFile { public List<SpriteSpec> sprites = new List<SpriteSpec>(); }

        private static Dictionary<string, SpriteSpec> _specs;
        private static readonly Dictionary<string, Sprite> _sprites = new Dictionary<string, Sprite>();

        private static SpriteSpec Spec(string name)
        {
            if (_specs == null)
            {
                _specs = new Dictionary<string, SpriteSpec>();
                var json = Resources.Load<TextAsset>("UI/ui");
                if (json != null)
                    foreach (SpriteSpec s in JsonUtility.FromJson<SpriteFile>(json.text).sprites) _specs[s.name] = s;
            }
            return _specs.TryGetValue(name, out SpriteSpec spec) ? spec : null;
        }

        /// <summary>도트 그림 하나. 한 점 = 캔버스 2단위(pixelsPerUnit 50, 캔버스 기준 100). 없으면 null.</summary>
        public static Sprite Sprite(string name)
        {
            if (_sprites.TryGetValue(name, out Sprite cached) && cached != null) return cached;
            var tex = Resources.Load<Texture2D>("UI/" + name);
            if (tex == null) return null;
            tex.filterMode = FilterMode.Point;
            SpriteSpec spec = Spec(name);
            // build_ui 의 border 는 [왼, 아래, 오른, 위]: Unity 의 Vector4(왼, 아래, 오른, 위)와 같다.
            Vector4 border = spec != null && spec.border.Length == 4 ? new Vector4(spec.border[0], spec.border[1], spec.border[2], spec.border[3]) : Vector4.zero;
            var sp = UnityEngine.Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 50f, 0,
                SpriteMeshType.FullRect, border);
            _sprites[name] = sp;
            return sp;
        }

        /// <summary>
        /// 도트 창틀. style: "frame_dark"(대화·안내·알림), "frame_paper"(수첩·책), "plate"(이름표), "keycap", "tab", "bar_frame".
        /// 그림이 없으면 예전처럼 단색 판으로 그린다(fallback 색).
        /// </summary>
        public static Image Frame(Transform parent, Vector2 pos, Vector2 size, string style, Color? tint = null, string name = null)
        {
            Sprite sp = Sprite(style);
            Image img = Panel(parent, pos, size, tint ?? Color.white, name ?? style);
            if (sp == null)
            {
                img.color = style == "frame_paper" ? new Color(0.93f, 0.89f, 0.78f) : new Color(0.08f, 0.07f, 0.08f, 0.9f);
                return img;
            }
            img.sprite = sp;
            SpriteSpec spec = Spec(style);
            img.type = spec != null && spec.tiled ? Image.Type.Tiled : Image.Type.Sliced;
            img.fillCenter = true;
            img.pixelsPerUnitMultiplier = 1f;
            return img;
        }

        /// <summary>게이지: 도트 틀 안에 채움 막대(위는 밝고 아래는 어두운 세 단계). 채움의 RectTransform 을 돌려준다(너비로 양을 나타낸다).</summary>
        public static RectTransform Bar(Transform parent, Vector2 pos, Vector2 size, Color color, out Image back, string name = "Bar")
        {
            back = Frame(parent, pos, size, "bar_frame", null, name);
            Image fill;
            Sprite sp = Sprite("bar_fill");
            fill = Panel(parent, pos + new Vector2(4, 4), size - new Vector2(8, 8), color, name + "Fill");
            if (sp != null)
            {
                fill.sprite = sp;
                fill.type = Image.Type.Sliced;
            }
            return fill.rectTransform;
        }

        /// <summary>키 안내 모자("E", "Tab"): 종이색 키 위에 짙은 글자. 너비는 글자 수에 맞춘다.</summary>
        public static RectTransform KeyCap(Transform parent, Vector2 pos, string key, int fontSize = 22)
        {
            float w = Mathf.Max(36f, 14f + key.Length * fontSize * 0.62f);
            Image cap = Frame(parent, pos, new Vector2(w, 36), "keycap", null, "Key_" + key);
            Bold(Label(cap.transform, new Vector2(0, -3), new Vector2(w, 36), fontSize, PaperInk, key, TextAnchor.MiddleCenter));
            return cap.rectTransform;
        }

        /// <summary>제목 아래의 장식 줄: 가는 놋쇠 선 둘 사이에 마름모.</summary>
        public static void Rule(Transform parent, Vector2 center, float width, Color? color = null)
        {
            Color c = color ?? Brass;
            Panel(parent, new Vector2(center.x - width / 2, center.y - 1), new Vector2(width / 2 - 14, 2), c, "RuleL");
            Panel(parent, new Vector2(center.x + 14, center.y - 1), new Vector2(width / 2 - 14, 2), c, "RuleR");
            Sprite sp = Sprite("diamond");
            if (sp != null)
            {
                Image d = Panel(parent, new Vector2(center.x - 9, center.y - 7), new Vector2(18, 14), Color.white, "RuleDiamond");
                d.sprite = sp;
            }
        }
    }
}
