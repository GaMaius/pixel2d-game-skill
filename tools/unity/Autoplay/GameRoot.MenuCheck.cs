using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 확인용 실행 -arcanaMenu &lt;폴더&gt;: 제목 화면·잠시 멈춤·설정의 동작을 스스로 눌러 보고 menu.txt 와 result.txt(OK / FAIL)를 남긴다.
    /// 화면만 띄워 찍는 둘러보기로는 "처음부터가 정말 세계를 비우는가", "제목으로가 기록을 남기는가"를 알 수 없어서 만들었다(2026-12-02).
    /// 설정(PlayerPrefs)은 끝날 때 처음 값으로 되돌린다. 저장은 확인용 폴더(check)에만 쓴다.
    /// </summary>
    public partial class GameRoot
    {
        private string _menuDir;

        private IEnumerator MenuCheck()
        {
            Directory.CreateDirectory(_menuDir);
            var log = new List<string>();
            int fails = 0;
            void Check(string what, bool ok) { log.Add((ok ? "OK    " : "FAIL  ") + what); if (!ok) fails++; }
            int vol0 = MenuUi.Volume;
            bool hadFull = PlayerPrefs.HasKey("arcana_fullscreen");
            int full0 = PlayerPrefs.GetInt("arcana_fullscreen", 0);
            yield return new WaitForSecondsRealtime(1f);

            // 1. 제목으로: 선 자리를 자동 기록에 남기고 제목 면이 열린다.
            World.Apply("coins=99;slept=1;met_rio=1");
            foreach (string p in AutoPaths) if (File.Exists(p)) File.Delete(p);
            _menu.OpenPause();
            Check("멈춤이 열린다", _menu.IsOpen && _menu.Now == MenuUi.Page.Pause && Busy);
            yield return null;
            yield return null;
            Check("멈춤 동안 HUD 가 꺼진다", !Hud.gameObject.activeSelf);
            Check("제목으로를 고른다", _menu.Bot("제목으로"));
            Check("제목 면이 열린다", _menu.IsOpen && _menu.Now == MenuUi.Page.Title);
            bool wrote = false;
            foreach (string p in AutoPaths) wrote |= File.Exists(p);
            Check("제목으로 갈 때 자동 기록을 남긴다", wrote);
            yield return new WaitForSecondsRealtime(0.5f);
            ScreenCapture.CaptureScreenshot(Path.Combine(_menuDir, "1_title.png"));
            yield return new WaitForSecondsRealtime(0.3f);

            // 2. 처음부터: 확인 면을 거쳐 세계를 비우고 첫 장면으로.
            Check("처음부터를 고른다", _menu.Bot("처음부터"));
            Check("확인 면이 열린다", _menu.Now == MenuUi.Page.ConfirmNew);
            Check("그만둔다 → 제목 면(세계는 그대로)", _menu.Bot("그만둔다") && _menu.Now == MenuUi.Page.Title && World.Get("coins") == 99);
            _menu.Bot("처음부터");
            Check("처음부터 시작한다를 고른다", _menu.Bot("처음부터 시작한다"));
            yield return new WaitForSecondsRealtime(1.5f);
            Check("차림이 닫힌다", !_menu.IsOpen);
            Check("세계 장부가 비워진다(은전 12, 잔 적 없음, 리오를 만난 적 없음)", World.Get("coins") == 12 && !World.Has("slept") && !World.Has("met_rio"));
            Check("첫 지역 들머리에 선다", _areaId == "basin" && _spawn == "start");
            Check("HUD 가 다시 켜진다", Hud.gameObject.activeSelf);
            ScreenCapture.CaptureScreenshot(Path.Combine(_menuDir, "2_new_game.png"));
            yield return new WaitForSecondsRealtime(0.3f);

            // 3. 설정: 소리 크기, 전체 화면.
            _menu.OpenPause();
            Check("설정을 고른다", _menu.Bot("설정") && _menu.Now == MenuUi.Page.Settings);
            int want = vol0 >= 2 ? vol0 - 2 : vol0 + 2;
            _menu.Bot("소리 크기", want > vol0 ? 1 : -1);
            _menu.Bot("소리 크기", want > vol0 ? 1 : -1);
            Check("소리 크기가 바뀐다(" + vol0 + " → " + MenuUi.Volume + ")", MenuUi.Volume == want && Mathf.Abs(AudioListener.volume - want / 10f) < 0.001f);
            for (int i = 0; i < 12; i++) _menu.Bot("소리 크기", -1);
            Check("소리 크기는 0 밑으로 내려가지 않는다", MenuUi.Volume == 0 && AudioListener.volume == 0f);
            for (int i = 0; i < 12; i++) _menu.Bot("소리 크기", 1);
            Check("소리 크기는 10 위로 올라가지 않는다", MenuUi.Volume == 10);
            bool wasFull = Screen.fullScreen;
            Check("전체 화면을 고른다", _menu.Bot("전체 화면"));
            yield return new WaitForSecondsRealtime(2f);
            Check("전체 화면이 바뀐다(" + wasFull + " → " + Screen.fullScreen + ", " + Screen.width + "×" + Screen.height + ")", Screen.fullScreen != wasFull);
            ScreenCapture.CaptureScreenshot(Path.Combine(_menuDir, "3_settings_full.png"));
            yield return new WaitForSecondsRealtime(0.5f);
            _menu.Bot("전체 화면");
            yield return new WaitForSecondsRealtime(2f);
            Check("전체 화면이 되돌아온다(" + Screen.fullScreen + ", " + Screen.width + "×" + Screen.height + ")", Screen.fullScreen == wasFull);
            Check("돌아가기 → 멈춤 면", _menu.Bot("돌아가기") && _menu.Now == MenuUi.Page.Pause);
            Check("조작 면이 열린다", _menu.Bot("조작") && _menu.Now == MenuUi.Page.Controls);
            Check("조작에서 돌아가기 → 멈춤 면", _menu.Bot("돌아가기") && _menu.Now == MenuUi.Page.Pause);
            Check("계속 → 닫힌다", _menu.Bot("계속") && !_menu.IsOpen && !Busy);

            // 4. 제목 면의 "이어서": 닫히고 그 자리에서 이어진다.
            _menu.OpenPause();
            _menu.Bot("제목으로");
            Check("이어서 → 닫힌다", _menu.Bot("이어서") && !_menu.IsOpen);

            // 설정을 처음 값으로.
            PlayerPrefs.SetInt("arcana_volume", vol0);
            if (hadFull) PlayerPrefs.SetInt("arcana_fullscreen", full0); else PlayerPrefs.DeleteKey("arcana_fullscreen");
            PlayerPrefs.Save();
            log.Add(fails == 0 ? "모두 통과" : "실패 " + fails + "건");
            File.WriteAllLines(Path.Combine(_menuDir, "menu.txt"), log);
            File.WriteAllText(Path.Combine(_menuDir, "result.txt"), (fails == 0 ? "OK" : "FAIL") + "\n");
            // 5. 끝내기: 프로그램이 스스로 끝나면(이 실행이 돌아오면) 된 것이다.
            _menu.OpenPause();
            _menu.Bot("끝내기");
        }
    }
}
