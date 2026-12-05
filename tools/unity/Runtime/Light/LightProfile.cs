using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 빛의 표준 설정(2026-12-03). 빛에 관한 숫자는 모두 여기 한곳에 둔다 — 빛 지도(LightField), 눕는 그림자(CastShadow),
    /// 화면 마무리(PostLook), 하루의 빛(DayCycle)이 이 값을 읽는다. 다른 게임에 옮길 때는 이 파일의 값만 바꾼다.
    /// 규약과 값의 까닭: docs/11-lighting-standard.md.
    ///
    /// 겹(아래에서 위로):
    ///   1. 바탕 그림 — 제 색 그대로(빛깔을 곱하지 않는다)
    ///   2. 눕는 그림자 — 땅 위, 사람·물건 밑
    ///   3. 빛 지도 — 둘레 빛 + 빛들. 화면에 곱한다
    ///   4. 제 빛을 내는 것 — 베기·번쩍임·불티(빛 지도 위)
    ///   5. 화면 마무리 — 번짐·가장자리·대비
    ///   6. UI — 아무 영향도 받지 않는다
    /// </summary>
    public static class LightProfile
    {
        // ── 3. 빛 지도 ───────────────────────────────────────────────────────────────
        /// <summary>빛 지도의 크기(화면 1920×1080 의 4분의 1). 작을수록 빛의 가장자리가 부드럽다.</summary>
        public const int MapWidth = 480, MapHeight = 270;
        /// <summary>둘레 빛을 누르는 세기: 밝기가 DarkLum 이하이면 PressDark 배, BrightLum 이상이면 그대로. 밤을 밤답게.</summary>
        public const float PressDark = 0.62f, DarkLum = 0.45f, BrightLum = 0.95f;
        /// <summary>누를 때 푸른빛은 덜 누른다(밤의 푸른 기운).</summary>
        public const float PressKeepBlue = 0.35f;
        /// <summary>둘레 빛의 바닥. 이보다 어두워지지 않는다(길은 보여야 한다).</summary>
        public const float AmbientFloor = 0.22f, AmbientFloorBlue = 1.3f;
        /// <summary>빛 하나의 기본: 빛 그림보다 몇 배 멀리 닿나, 세기.</summary>
        public const float Reach = 3.2f, Gain = 2.2f;
        /// <summary>어두운 방에서 켜진 불의 수만큼 온 방이 밝아지는 몫(나머지는 불 둘레의 빛이 한다).</summary>
        public const float RoomLift = 0.5f;
        public static readonly Color RoomLit = new Color(1f, 0.93f, 0.82f);

        // ── 2. 눕는 그림자 ──────────────────────────────────────────────────────────
        /// <summary>해 그림자의 가장 짙을 때(한낮~오후)와 달 그림자의 짙기.</summary>
        public const float SunShadow = 0.30f, MoonShadow = 0.13f;
        /// <summary>한낮의 길이와 해 뜰 녘·질 녘의 길이(몸 높이에 대한 비율).</summary>
        public const float ShadowNoon = 0.50f, ShadowLow = 1.50f;
        /// <summary>
        /// 불 그림자: 짙기 = FireShadow × 그 불의 몫 / 모든 빛의 합, 많아야 FireShadowMax. 불 가까이의 길이, 빛이 닿는 끝의 길이.
        /// FireShadow 가 1 에 가까울수록 빛의 더하기 그대로다(0.46 으로 두었더니 등 셋 사이에서 그림자가 0.11 로 안 보였다, 2026-12-03 -arcanaLights).
        /// </summary>
        public const float FireShadow = 0.9f, FireShadowMax = 0.42f, FireNear = 0.55f, FireFar = 1.5f;
        /// <summary>한 몸이 불 그림자를 몇까지 드리우나(센 차례로. 나머지 불은 합에만 든다).</summary>
        public const int ShadowLights = 3;
        /// <summary>한낮의 둘레 빛은 불빛 하나의 몇 배인가(낮의 모닥불 그림자가 거의 안 보이는 까닭), 둘레가 이만큼 어두워져야 불 그림자를 센다.</summary>
        public const float SunOverFire = 4f, FireShadowFrom = 0.12f;
        /// <summary>그림자의 너비(본체에 대한 비율). 조금 좁아야 실루엣이 겹쳐 보이지 않는다.</summary>
        public const float ShadowWidth = 0.92f;

        // ── 1-1. 법선 명암(법선 그림이 있는 인물만) ──────────────────────────────────
        /// <summary>가장 센 빛(해·불)이 온전히 들 때 면의 명암이 벌어지는 세기, 빛의 높이(0 = 옆에서, 1 = 위에서).</summary>
        public const float NormalShade = 0.55f, NormalLightHeight = 0.75f;
        /// <summary>불빛의 몫을 명암의 세기로 바꿀 때의 곱(불은 가까워서 해보다 면을 더 가른다), 빛의 색이 밝은 면에 묻는 몫(0 = 밝기만, 1 = 빛깔 그대로).</summary>
        public const float FireBeam = 1.3f, LightTint = 0.6f;
        /// <summary>등진 면이 어두워지는 바닥(밝기가 이 몫보다 더 줄지 않는다). 없으면 빛을 정면으로 등진 가장자리가 0 이 되어 검은 띠가 섰다.</summary>
        public const float NormalDarkMax = 0.45f;
        /// <summary>
        /// 반사광(2026-12-03): 가장 센 빛이 땅에 닿아 되비친 빛. 그 빛을 등진 아래쪽 면이 죽지 않게 한다.
        /// 세기(가장 센 빛의 명암에 대한 비율), 땅의 빛깔(풀·흙), 그 빛깔이 섞이는 몫(나머지는 빛 자신의 색).
        /// </summary>
        public const float Bounce = 0.42f, BounceGround = 0.5f;
        public static readonly Color GroundTint = new Color(0.80f, 0.86f, 0.62f);

        // ── 5. 화면 마무리 ──────────────────────────────────────────────────────────
        public const float BloomThreshold = 0.92f, BloomIntensity = 0.55f, BloomScatter = 0.62f;
        public static readonly Color BloomTint = new Color(1f, 0.93f, 0.84f);
        public const float Vignette = 0.20f, VignetteSmooth = 0.55f;
        public static readonly Color VignetteColor = new Color(0.07f, 0.05f, 0.10f);
        public const float Contrast = 7f, Saturation = 5f;

        /// <summary>
        /// 지역의 빛깔(시간대·날씨·방)에서 빛 지도의 둘레 빛을 낸다: 어두울수록 더 누르고(푸른빛은 덜), 바닥 밑으로는 내리지 않는다.
        /// 게임마다 장면 코드가 달라도 이 한 함수로 같은 둘레 빛이 나온다.
        /// </summary>
        public static Color PressAmbient(Color tint)
        {
            float lum = tint.r * 0.3f + tint.g * 0.59f + tint.b * 0.11f;
            float press = Mathf.Lerp(PressDark, 1f, Mathf.InverseLerp(DarkLum, BrightLum, lum));
            var amb = new Color(tint.r * press, tint.g * press, tint.b * Mathf.Lerp(press, 1f, PressKeepBlue), 1f);
            return new Color(Mathf.Max(amb.r, AmbientFloor), Mathf.Max(amb.g, AmbientFloor), Mathf.Max(amb.b, AmbientFloor * AmbientFloorBlue), 1f);
        }
    }

    /// <summary>
    /// 하루의 빛. 때(phase)는 0~4 로 센다: 0 아침의 처음(해 뜸) · 1 낮의 처음 · 2 저녁의 처음 · 3 밤의 처음(해 짐) · 4 = 0.
    /// 시계가 한 시간대 안에서도 흐르므로(WorldClock 의 clock_ms) 빛깔과 그림자도 끊기지 않고 흐른다.
    /// 그림에 그려진 빛이 왼쪽 위에서 오므로(docs/08), 해는 "화면 위쪽 뒤"를 오른쪽(동)에서 왼쪽(서)으로 지난다고 본다:
    /// 그림자는 아침에 왼쪽 아래로 길게, 한낮에 바로 아래로 짧게, 저녁에 오른쪽 아래로 길게 눕는다. 밤에는 달이 같은 길을 간다.
    /// </summary>
    public static class DayCycle
    {
        /// <summary>시간대 한가운데의 빛깔(자료의 시계 빛깔과 같다: worldkit.dsl.CLOCK_TINTS).</summary>
        public static readonly Color[] PeriodTint =
        {
            new Color(0.88f, 0.90f, 0.98f), new Color(1f, 1f, 1f), new Color(0.86f, 0.72f, 0.68f), new Color(0.50f, 0.52f, 0.72f),
        };

        // (때, 빛깔): 시간대 한가운데(0.5·1.5·2.5·3.5)에서는 PeriodTint 와 같다. 그 사이에 새벽·금빛 오후·땅거미를 넣는다.
        private static readonly float[] KeyT = { 0.0f, 0.5f, 1.0f, 1.5f, 2.1f, 2.5f, 2.95f, 3.5f, 4.0f };
        private static readonly Color[] KeyC =
        {
            new Color(0.70f, 0.66f, 0.80f),     // 0.0  해 뜰 녘: 서늘한 보랏빛
            new Color(0.88f, 0.90f, 0.98f),     // 0.5  아침
            new Color(0.97f, 0.97f, 0.99f),     // 1.0
            new Color(1.00f, 1.00f, 1.00f),     // 1.5  한낮
            new Color(0.99f, 0.91f, 0.80f),     // 2.1  금빛 오후
            new Color(0.86f, 0.72f, 0.68f),     // 2.5  저녁
            new Color(0.62f, 0.55f, 0.70f),     // 2.95 땅거미
            new Color(0.50f, 0.52f, 0.72f),     // 3.5  밤
            new Color(0.70f, 0.66f, 0.80f),     // 4.0 = 0.0
        };

        public static float Wrap(float phase) => phase - 4f * Mathf.Floor(phase / 4f);

        /// <summary>그때의 둘레 빛깔(날씨의 덧칠은 따로 곱한다).</summary>
        public static Color Ambient(float phase)
        {
            phase = Wrap(phase);
            for (int i = 0; i < KeyT.Length - 1; i++)
                if (phase <= KeyT[i + 1])
                    return Color.Lerp(KeyC[i], KeyC[i + 1], Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(KeyT[i], KeyT[i + 1], phase)));
            return KeyC[0];
        }

        /// <summary>그때의 그림자: 눕는 쪽(단위 벡터), 길이(몸 높이에 대한 비율), 짙기.</summary>
        public static void Shadow(float phase, out Vector2 dir, out float length, out float alpha)
        {
            phase = Wrap(phase);
            bool night = phase >= 3f;
            // 해(달)가 뜨고 지는 사이의 몫: 0 뜸 · 0.5 가장 높음 · 1 짐. 낮은 세 시간대(0~3), 밤은 한 시간대(3~4).
            float d = night ? phase - 3f : phase / 3f;
            float ang = Mathf.Lerp(205f, 335f, d) * Mathf.Deg2Rad;       // 왼쪽 아래 → 바로 아래 → 오른쪽 아래
            dir = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang));
            float low = Mathf.Pow(Mathf.Abs(Mathf.Cos(Mathf.PI * d)), 1.6f);      // 0 높을 때 ~ 1 뜨고 질 때
            length = Mathf.Lerp(LightProfile.ShadowNoon, LightProfile.ShadowLow, low);
            // 뜨고 지는 바로 그때는 그림자가 스러진다(해가 지평선에 걸리면 빛이 약하다).
            float edge = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0f, 0.07f, d)) * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1f, 0.93f, d));
            alpha = (night ? LightProfile.MoonShadow : LightProfile.SunShadow) * edge;
        }
    }
}
