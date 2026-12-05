using System;
using System.Collections;
using System.IO;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 확인용 실행 -arcanaDay &lt;폴더&gt; [-arcanaStart 지역,들머리]: 한 자리에 서서 하루를 열두 때로 돌려 가며 화면을 찍는다
    /// (day_00.png … day_11.png, 때 = 번호 / 3). 빛깔과 그림자가 끊기지 않고 흐르는지 눈으로 본다(2026-12-03).
    /// </summary>
    public partial class GameRoot
    {
        private string _dayDir;

        private void DayArgs(string[] args)
        {
            int i = Array.IndexOf(args, "-arcanaDay");
            if (i >= 0 && i + 1 < args.Length) _dayDir = args[i + 1];
        }

        private IEnumerator DayCheck()
        {
            Directory.CreateDirectory(_dayDir);
            yield return new WaitForSecondsRealtime(1f);
            World.Apply("clock_on=1;slept=1;returning=1;first_light=1;slice_done=1;eater_done=1;knows_ignite=1;lit_door_lamp=1;lit_camp=1");
            if (_areaId != "basin" || _spawn == "start") EnterArea("basin", "cp_village", false);
            for (int k = 0; k < 12; k++)
            {
                float phase = k / 3f;
                World.Set("period", Mathf.FloorToInt(phase));
                World.Set("clock_ms", Mathf.RoundToInt((phase - Mathf.Floor(phase)) * WorldClock.PeriodSeconds * 1000f));
                ReloadArea();
                Hud.Notice("", 0.01f);
                yield return new WaitForSecondsRealtime(7.2f);      // 빛깔이 다 옮겨 간 뒤(6초)에 찍는다
                ScreenCapture.CaptureScreenshot(Path.Combine(_dayDir, $"day_{k:00}.png"));
                yield return new WaitForSecondsRealtime(0.3f);
            }
            File.WriteAllText(Path.Combine(_dayDir, "result.txt"), "OK\n");
            Application.Quit();
        }
    }
}
