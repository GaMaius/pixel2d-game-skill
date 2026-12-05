using Arcana.Game;
using NUnit.Framework;
using UnityEngine;

namespace Arcana.Tests
{
    /// <summary>하루의 빛(DayCycle): 빛깔과 그림자가 때를 따라 끊기지 않고 흐르는가(2026-12-03).</summary>
    public class DayCycleTests
    {
        [Test]
        public void 시간대_한가운데의_빛깔은_자료의_시계_빛깔과_같다()
        {
            for (int p = 0; p < 4; p++)
            {
                Color a = DayCycle.Ambient(p + 0.5f), want = DayCycle.PeriodTint[p];
                Assert.Less(Mathf.Abs(a.r - want.r) + Mathf.Abs(a.g - want.g) + Mathf.Abs(a.b - want.b), 0.001f, $"시간대 {p}");
            }
        }

        [Test]
        public void 빛깔은_하루_내내_끊기지_않는다()
        {
            // 한 시간대(540초)를 200으로 나눈 걸음(2.7초)마다 빛깔이 0.02 넘게 뛰지 않는다. 밤에서 아침으로 넘어갈 때도.
            Color prev = DayCycle.Ambient(0f);
            for (int i = 1; i <= 800; i++)
            {
                Color c = DayCycle.Ambient(i / 200f);
                float step = Mathf.Max(Mathf.Abs(c.r - prev.r), Mathf.Max(Mathf.Abs(c.g - prev.g), Mathf.Abs(c.b - prev.b)));
                Assert.Less(step, 0.02f, $"때 {i / 200f:0.000}");
                prev = c;
            }
        }

        [Test]
        public void 그림자는_아침에_왼쪽_한낮에_아래_저녁에_오른쪽으로_눕는다()
        {
            DayCycle.Shadow(0.3f, out Vector2 morning, out float lenMorning, out float aMorning);
            DayCycle.Shadow(1.5f, out Vector2 noon, out float lenNoon, out float aNoon);
            DayCycle.Shadow(2.7f, out Vector2 evening, out float lenEvening, out float _);
            Assert.Less(morning.x, -0.3f, "아침: 왼쪽으로");
            Assert.Less(Mathf.Abs(noon.x), 0.05f, "한낮: 바로 아래로");
            Assert.Greater(evening.x, 0.3f, "저녁: 오른쪽으로");
            Assert.Less(morning.y, 0f); Assert.Less(noon.y, 0f); Assert.Less(evening.y, 0f);
            Assert.Greater(lenMorning, lenNoon * 1.5f, "아침 그림자는 한낮보다 길다");
            Assert.Greater(lenEvening, lenNoon * 1.5f, "저녁 그림자는 한낮보다 길다");
            Assert.Greater(aNoon, 0.2f);
            Assert.Greater(aMorning, 0.1f);
        }

        [Test]
        public void 그림자의_쪽은_낮_동안_끊기지_않고_해가_뜨고_질_때_스러진다()
        {
            DayCycle.Shadow(0.01f, out Vector2 prev, out float _, out float aRise);
            Assert.Less(aRise, 0.05f, "해 뜨는 바로 그때는 그림자가 거의 없다");
            for (int i = 2; i <= 299; i++)
            {
                DayCycle.Shadow(i / 100f, out Vector2 d, out float len, out float a);
                Assert.Less(Vector2.Angle(prev, d), 2f, $"때 {i / 100f:0.00}");
                Assert.AreEqual(1f, d.magnitude, 0.001f);
                Assert.GreaterOrEqual(len, LightProfile.ShadowNoon - 0.001f);
                Assert.LessOrEqual(len, LightProfile.ShadowLow + 0.001f);
                prev = d;
            }
            DayCycle.Shadow(2.995f, out Vector2 _, out float _, out float aSet);
            Assert.Less(aSet, 0.05f, "해 지는 바로 그때도");
            DayCycle.Shadow(3.5f, out Vector2 _, out float _, out float aMoon);
            Assert.AreEqual(LightProfile.MoonShadow, aMoon, 0.001f, "한밤의 달 그림자");
        }
    }
}
