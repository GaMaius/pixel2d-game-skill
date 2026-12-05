using System;
using System.Collections;
using System.IO;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 확인용 실행 -arcanaLights &lt;폴더&gt;: 마을 어귀에 서서 곁에 불빛을 하나, 둘 놓아 가며 찍는다(2026-12-03).
    /// 불빛마다 그림자가 따로 눕는지, 몸의 명암이 그 빛들을 따르는지, 낮에는 불 그림자가 스러지는지 눈으로 본다.
    /// light_0 밤·손의 불만 / light_1 밤·왼쪽 등 / light_2 밤·등 둘 / light_3 저녁·등 둘 / light_4 한낮·등 둘.
    /// 견줄 때는 -arcanaNoNormal, -arcanaNoBounce 를 붙여 한 번 더 돌린다.
    /// </summary>
    public partial class GameRoot
    {
        private string _lightDir;

        private void LightArgs(string[] args)
        {
            int i = Array.IndexOf(args, "-arcanaLights");
            if (i >= 0 && i + 1 < args.Length) _lightDir = args[i + 1];
        }

        private IEnumerator LightCheck()
        {
            Directory.CreateDirectory(_lightDir);
            yield return new WaitForSecondsRealtime(1f);
            World.Apply("clock_on=1;slept=1;returning=1;first_light=1;slice_done=1;eater_done=1;knows_ignite=1;lit_door_lamp=1;lit_camp=1");
            EnterArea("basin", "cp_village", false);       // 늘 같은 자리에서(앞 실행의 확인용 저장을 이어받으면 자리가 달라 견줄 수 없었다)
            var warm = new Color(1f, 0.72f, 0.36f, 0.85f);
            var cool = new Color(0.55f, 0.75f, 1f, 0.85f);
            float[] phases = { 3.5f, 3.5f, 3.5f, 2.6f, 1.5f };
            int[] lights = { 0, 1, 2, 2, 2 };
            for (int k = 0; k < phases.Length; k++)
            {
                float phase = phases[k];
                World.Set("period", Mathf.FloorToInt(phase));
                World.Set("clock_ms", Mathf.RoundToInt((phase - Mathf.Floor(phase)) * WorldClock.PeriodSeconds * 1000f));
                ReloadArea();
                Hud.Notice("", 0.01f);
                yield return new WaitForSecondsRealtime(0.5f);
                if (lights[k] >= 1) _scene.TestLight(new Vector2(-96f, 30f), warm, 120f);
                if (lights[k] >= 2) _scene.TestLight(new Vector2(110f, -24f), cool, 120f);
                yield return new WaitForSecondsRealtime(6.7f);
                ScreenCapture.CaptureScreenshot(Path.Combine(_lightDir, $"light_{k}.png"));
                File.AppendAllText(Path.Combine(_lightDir, "lights.txt"), $"== light_{k} phase {phase}\n" + _scene.PlayerShadowReport);
                yield return new WaitForSecondsRealtime(0.3f);
            }
            File.WriteAllText(Path.Combine(_lightDir, "result.txt"), "OK\n");
            Application.Quit();
        }
    }
}
