using System.Collections.Generic;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 눕는 그림자(2026-12-02, 빛 연산의 둘째 겹). 발밑의 타원 그림자는 "땅에 닿아 있다"만 말했다. 이것은 "빛이 어디서 오는가"를 말한다:
    /// 그림의 실루엣을 발밑을 축으로 눕혀(돌리고 납작하게) 땅에 깐다.
    ///
    /// 빛마다 그림자 하나(2026-12-03, 사용자: "주변 광원에도 그림자가 영향을 받아야 해. 그러면 그림자가 여러 개가 될 거야"):
    ///  - 해·달: 바깥에서만. 아침엔 길게 왼쪽 아래로, 한낮엔 짧게, 저녁엔 길게 오른쪽 아래로(DayCycle).
    ///  - 가까운 불빛 가운데 센 것 몇(LightProfile.ShadowLights): 저마다 제 반대쪽으로, 불에서 멀수록 길게.
    ///  - 짙기는 "그 빛이 가려지면 그 자리가 얼마나 어두워지나" = 그 빛의 몫 / 모든 빛의 합(docs/11 8절).
    ///    한낮의 모닥불 그림자는 거의 안 보이고, 밤의 등 둘 사이에 서면 그림자가 둘로 갈리며, 겹친 곳은 더 짙다.
    ///  - 제가 내는 빛(손에 든 불, 제 머리의 등)은 제 그림자를 만들지 않는다(LightTwin.Owner).
    /// 그림은 본체의 그림을 그대로 쓴다(프레임이 바뀌면 그림자도 바뀐다). 색은 발밑 그림자와 같은 짙은 보라.
    /// </summary>
    public class CastShadow : MonoBehaviour
    {
        /// <summary>해 그림자: 눕는 쪽(단위 벡터), 길이(몸 높이에 대한 비율), 짙기. 짙기 0 이면 없다(실내).</summary>
        public static Vector2 SunDir = new Vector2(0.5f, -0.86f);
        public static float SunLength = 0.6f, SunAlpha = 0.26f;
        /// <summary>둘레가 어두운 정도(0 한낮 ~ 1 캄캄)와 둘레 빛의 세기(불빛 하나를 1 안팎으로 볼 때).</summary>
        public static float Darkness, AmbientPower = 4f;
        /// <summary>둘레 빛의 빛깔(해·달의 빛깔로 쓴다).</summary>
        public static Color AmbientColor = Color.white;

        private static readonly List<LightTwin> Lights = new List<LightTwin>();

        private static readonly string[] NoCast = { "bld_", "cliff_", "win_", "inn", "house", "shelter", "ruin_gate", "stairs", "hall_", "door", "stone_door",
                                                    "tower", "counter", "shelf", "cabinet", "chart", "bed", "blackboard", "frame", "hearth", "banner" };

        /// <summary>그 배치물이 눕는 그림자를 드리우나(건물·벼랑·벽에 붙은 것은 아니다).</summary>
        public static bool Casts(string id)
        {
            foreach (string p in NoCast) if (id.StartsWith(p)) return false;
            return true;
        }

        public static void Register(LightTwin t) { if (!Lights.Contains(t)) Lights.Add(t); }
        public static void Unregister(LightTwin t) => Lights.Remove(t);

        /// <summary>
        /// 그때(phase 0~4, DayCycle)의 해·달에서 그림자의 쪽·길이·짙기를 정한다. outdoor 가 아니면 해 그림자는 없다(불 그림자만).
        /// 둘레가 어두운 정도와 둘레 빛의 세기는 둘레 빛에서 잰다.
        /// </summary>
        public static void SetSun(Color ambient, bool outdoor, float phase)
        {
            float lum = ambient.r * 0.3f + ambient.g * 0.59f + ambient.b * 0.11f;
            Darkness = Mathf.Clamp01((0.95f - lum) / 0.5f);
            AmbientPower = lum * Mathf.Lerp(LightProfile.SunOverFire, 1f, Darkness);
            AmbientColor = ambient;
            if (!outdoor) { SunAlpha = 0f; return; }
            DayCycle.Shadow(phase, out SunDir, out SunLength, out SunAlpha);
        }

        /// <summary>이 몸에 드는 빛 하나: 오는 쪽(화면 평면), 몫(0~1), 빛깔. 법선 명암이 쓴다.</summary>
        public struct Beam { public Vector2 From; public float Amount; public Color Color; }
        /// <summary>가장 센 빛과 둘째 빛(없으면 Amount 0).</summary>
        public Beam Key { get; private set; } = new Beam { From = new Vector2(-0.5f, 0.86f), Color = Color.white };
        public Beam Second { get; private set; }

        private struct Lit { public Vector2 Away; public float Near, Power; public Color Color; }
        /// <summary>이 프레임의 켜진 빛(그림자를 만드는 것만). 몸마다 빛 목록을 돌며 엔진에 묻지 않게 프레임에 한 번 떠 둔다.</summary>
        private struct Snap { public Vector2 Pos; public float Reach, Coef; public Color Color; public SpriteRenderer Owner; }
        private static Snap[] _snap = new Snap[32];
        private static int _snapN, _snapFrame = -1;

        private static void TakeSnap()
        {
            if (_snapFrame == Time.frameCount) return;
            _snapFrame = Time.frameCount;
            _snapN = 0;
            for (int i = Lights.Count - 1; i >= 0; i--)
            {
                LightTwin t = Lights[i];
                if (t == null) { Lights.RemoveAt(i); continue; }
                if (!t.Shadows || !t.Self.enabled) continue;
                float reach = t.transform.lossyScale.x * 0.5f;
                if (reach < 1f) continue;
                if (_snapN == _snap.Length) System.Array.Resize(ref _snap, _snap.Length * 2);
                Color c = t.Self.color;
                _snap[_snapN++] = new Snap { Pos = t.transform.position, Reach = reach, Coef = c.a * (t.Gain / LightProfile.Gain), Color = c, Owner = t.Owner };
            }
        }

        /// <summary>me 가 어느 빛이든 닿는 곳 안에 있나(제 빛은 빼고).</summary>
        private static bool InAnyReach(Vector2 me, SpriteRenderer self)
        {
            for (int i = 0; i < _snapN; i++)
                if (_snap[i].Owner != self && (me - _snap[i].Pos).sqrMagnitude < _snap[i].Reach * _snap[i].Reach) return true;
            return false;
        }
        private static readonly Lit[] Top = new Lit[LightProfile.ShadowLights];

        private SpriteRenderer _src, _sun;
        private readonly SpriteRenderer[] _fire = new SpriteRenderer[LightProfile.ShadowLights];
        private bool _moving, _hadFire;
        private Sprite _lastSprite;
        private float _lastStamp = -1f;
        private int _slot;
        private static float _stamp;
        private static int _made;

        /// <summary>해나 둘레 빛이 바뀌면 부른다(서 있는 것들이 그림자를 다시 놓는다).</summary>
        public static void Touch() => _stamp += 1f;

        /// <summary>body 에 눕는 그림자를 붙인다. moving: 움직이는 것(프레임마다 다시 놓는다). 서 있는 것은 보일 때, 해·그림이 바뀌었을 때, 그리고 어두울 때 불이 닿는 것만 세 프레임에 한 번.</summary>
        public static CastShadow Attach(SpriteRenderer body, bool moving)
        {
            if (!LightField.On || body == null) return null;
            var go = new GameObject("CastShadow");
            go.transform.SetParent(body.transform.parent, false);
            var cs = go.AddComponent<CastShadow>();
            cs._src = body;
            cs._moving = moving;
            cs._slot = _made++;
            cs._sun = Make(go.transform);
            return cs;
        }

        private static SpriteRenderer Make(Transform self)
        {
            var sr = self.gameObject.GetComponent<SpriteRenderer>();
            if (sr == null) sr = self.gameObject.AddComponent<SpriteRenderer>();
            sr.sharedMaterial = Draw.UnlitMaterial;
            sr.sortingOrder = -15990;       // 발밑 타원(-16000) 바로 위, 땅의 빛 그림(-15000) 밑
            sr.enabled = false;
            return sr;
        }

        private SpriteRenderer Fire(int i)
        {
            if (_fire[i] == null)
            {
                var go = new GameObject("FireShadow");
                go.transform.SetParent(transform.parent, false);
                _fire[i] = Make(go.transform);
            }
            return _fire[i];
        }

        private void Hide()
        {
            if (_sun.enabled) _sun.enabled = false;
            foreach (SpriteRenderer f in _fire) if (f != null && f.enabled) f.enabled = false;
        }

        private void OnDestroy()
        {
            foreach (SpriteRenderer f in _fire) if (f != null) Destroy(f.gameObject);
        }

        private void LateUpdate()
        {
            if (_src == null) { Destroy(gameObject); return; }
            bool show = _src.enabled && _src.sprite != null && _src.color.a > 0.5f;
            if (!show) { Hide(); _lastStamp = -1f; return; }
            bool fires = Darkness > LightProfile.FireShadowFrom && Lights.Count > 0;
            if (fires) TakeSnap();
            // 서 있는 것은 화면에 보일 때, 그리고 해·그림이 바뀌었을 때만 다시 놓는다(배치물이 수천 개다).
            // 어두운 때 불이 닿는 것(또는 막 벗어난 것)은 세 프레임에 한 번(불이 흔들리고, 손에 든 불이 지나가면 그림자가 돈다).
            if (!_moving)
            {
                bool placed = _lastStamp >= 0f;
                if (!_src.isVisible && placed) return;
                bool same = placed && _lastStamp == _stamp && _lastSprite == _src.sprite;
                bool due = (Time.frameCount + _slot) % 3 == 0 && (_hadFire || (fires && InAnyReach(_src.transform.position, _src)));
                if (same && !due) return;
            }
            _lastStamp = _stamp;
            _lastSprite = _src.sprite;

            // 1) 가까운 불빛을 모은다: 센 것 몇은 그림자를 만들고, 나머지는 합에만 든다.
            int n = 0;
            float sum = 0f;
            if (fires)
            {
                Vector2 me = _src.transform.position;
                for (int i = 0; i < _snapN; i++)
                {
                    if (_snap[i].Owner == _src) continue;
                    Vector2 d = me - _snap[i].Pos;
                    float reach = _snap[i].Reach;
                    if (d.sqrMagnitude >= reach * reach) continue;
                    float near = 1f - d.magnitude / reach;
                    if (near <= 0.02f || d.sqrMagnitude < 9f) continue;        // 바로 그 자리의 빛은 쪽이 없다
                    Color lc = _snap[i].Color;
                    float power = near * _snap[i].Coef;
                    sum += power;
                    int at = n;
                    while (at > 0 && Top[at - 1].Power < power) at--;
                    if (at >= Top.Length) continue;
                    for (int j = Mathf.Min(n, Top.Length - 1); j > at; j--) Top[j] = Top[j - 1];
                    Top[at] = new Lit { Away = d, Near = near, Power = power, Color = lc };
                    if (n < Top.Length) n++;
                }
            }
            _hadFire = n > 0;
            float total = AmbientPower + sum;

            // 2) 해·달의 그림자: 불빛이 세면 그만큼 옅어진다.
            float sunShare = AmbientPower / total;
            float sunAlpha = SunAlpha * sunShare;
            Place(_sun, SunDir, SunLength, sunAlpha);

            // 3) 불빛마다 하나씩.
            for (int i = 0; i < _fire.Length; i++)
            {
                if (i >= n) { if (_fire[i] != null && _fire[i].enabled) _fire[i].enabled = false; continue; }
                float alpha = Mathf.Min(LightProfile.FireShadowMax, LightProfile.FireShadow * Top[i].Power / total);
                float len = Mathf.Lerp(LightProfile.FireFar, LightProfile.FireNear, Top[i].Near);
                if (alpha <= 0.012f) { if (_fire[i] != null && _fire[i].enabled) _fire[i].enabled = false; continue; }
                Place(Fire(i), Top[i].Away.normalized, len, alpha);
            }

            // 4) 법선 명암에 넘길 빛 둘: 해(바깥일 때)와 불빛들 가운데 몫이 큰 차례로.
            if (_moving)
            {
                var sunBeam = new Beam { From = -SunDir, Amount = SunAlpha > 0f ? sunShare * Mathf.Clamp01(SunAlpha / LightProfile.SunShadow) : 0f, Color = AmbientColor };
                Beam a = sunBeam, b = default;
                for (int i = 0; i < n && i < 2; i++)
                {
                    var f = new Beam { From = -Top[i].Away.normalized, Amount = Mathf.Clamp01(Top[i].Power / total * LightProfile.FireBeam), Color = Top[i].Color };
                    if (f.Amount > a.Amount) { b = a; a = f; }
                    else if (f.Amount > b.Amount) b = f;
                }
                Key = a;
                Second = b;
            }
        }

        /// <summary>확인용: 이 몸에 드는 빛들과 그림자들을 글로(-arcanaLights 의 lights.txt).</summary>
        public string Describe()
        {
            var sb = new System.Text.StringBuilder();
            Vector2 me = _src.transform.position;
            sb.Append($"me={me} dark={Darkness:F2} ambPow={AmbientPower:F2} sunA={SunAlpha:F2} lights={Lights.Count}\n");
            foreach (LightTwin t in Lights)
            {
                if (t == null) continue;
                Vector2 d = me - (Vector2)t.transform.position;
                float reach = t.transform.lossyScale.x * 0.5f;
                sb.Append($"  light {t.Source.name} on={t.Self.enabled} owner={(t.Owner == _src ? "me" : t.Owner == null ? "-" : t.Owner.name)} d={d.magnitude:F1} reach={reach:F1} a={t.Self.color.a:F2}\n");
            }
            sb.Append($"  sun on={_sun.enabled} a={(_sun.enabled ? _sun.color.a : 0f):F2}\n");
            for (int i = 0; i < _fire.Length; i++)
                if (_fire[i] != null) sb.Append($"  fire{i} on={_fire[i].enabled} a={_fire[i].color.a:F2} rot={_fire[i].transform.localEulerAngles.z:F0} scale={_fire[i].transform.localScale}\n");
            sb.Append($"  key from={Key.From} amt={Key.Amount:F2} second amt={Second.Amount:F2}\n");
            return sb.ToString();
        }

        private void Place(SpriteRenderer sr, Vector2 dir, float len, float alpha)
        {
            if (alpha <= 0.01f) { if (sr.enabled) sr.enabled = false; return; }
            sr.enabled = true;
            sr.sprite = _src.sprite;
            sr.flipX = _src.flipX;
            Transform st = _src.transform, tr = sr.transform;
            tr.localPosition = st.localPosition;
            // 그림의 위쪽이 dir 을 보게 돌리고, 길이만큼 납작하게.
            float ang = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg - 90f;
            tr.localRotation = Quaternion.Euler(0, 0, ang);
            Vector3 s = st.localScale;
            tr.localScale = new Vector3(s.x * LightProfile.ShadowWidth, s.y * len, 1f);
            Color c = Draw.ShadowColor;
            c.a = alpha;
            sr.color = c;
        }
    }
}
