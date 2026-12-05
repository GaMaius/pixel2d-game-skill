using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Arcana.Game
{
    /// <summary>
    /// 화면 마무리(2026-12-02, 빛 연산의 셋째 겹): 밝은 것(불꽃·번쩍임·켜진 창)이 둘레로 번지고(Bloom),
    /// 화면 가장자리가 조금 가라앉고(Vignette), 대비와 채도를 조금 올린다. 값은 일부러 약하게 둔다 — 도트가 뭉개지면 안 된다.
    /// UI 는 화면 위에 따로 그려져(Overlay) 영향받지 않는다. 끄기: -arcanaNoPost.
    /// </summary>
    public static class PostLook
    {
        public static bool On = true;

        public static void Ensure(Camera main)
        {
            if (!On || main == null) return;
            UniversalAdditionalCameraData data = main.GetUniversalAdditionalCameraData();
            if (data == null) return;
            data.renderPostProcessing = true;
            var go = new GameObject("PostVolume");
            go.transform.SetParent(main.transform, false);
            var vol = go.AddComponent<Volume>();
            vol.isGlobal = true;
            var prof = ScriptableObject.CreateInstance<VolumeProfile>();
            Bloom bloom = prof.Add<Bloom>(true);
            bloom.threshold.value = LightProfile.BloomThreshold;
            bloom.intensity.value = LightProfile.BloomIntensity;
            bloom.scatter.value = LightProfile.BloomScatter;
            bloom.tint.value = LightProfile.BloomTint;
            Vignette vig = prof.Add<Vignette>(true);
            vig.intensity.value = LightProfile.Vignette;
            vig.smoothness.value = LightProfile.VignetteSmooth;
            vig.color.value = LightProfile.VignetteColor;
            ColorAdjustments ca = prof.Add<ColorAdjustments>(true);
            ca.contrast.value = LightProfile.Contrast;
            ca.saturation.value = LightProfile.Saturation;
            vol.profile = prof;
        }
    }
}
