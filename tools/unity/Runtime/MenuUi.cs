using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Arcana.Game
{
    /// <summary>
    /// 제목 화면과 잠시 멈춤(2026-12-02). 한 창이 면을 바꿔 가며 쓴다: 제목 / 멈춤 / 설정 / 조작 / 새로 시작 확인.
    /// 세계는 뒤에 그대로 서 있고(멈춘 채), 그 위에 어두운 막과 차림을 올린다. 제목 화면의 그림은 작은 푸른 불 하나다.
    /// 설정(소리 크기·전체 화면)은 PlayerPrefs 에 둔다. 저장 기록과는 따로다.
    /// </summary>
    public class MenuUi : MonoBehaviour
    {
        public enum Page { Title, Pause, Settings, Controls, ConfirmNew, Ending }

        private class Item
        {
            public string Label;
            public Func<string> Value;      // 오른쪽에 보이는 값(설정)
            public Action Pick;             // 정하기
            public Action<int> Turn;        // 왼쪽(-1)·오른쪽(+1)
        }

        public bool IsOpen { get; private set; }
        public Page Now { get; private set; }

        /// <summary>처음부터 시작(제목 화면의 "새로 시작"을 확인한 뒤). GameRoot 가 세계를 비우고 다시 연다.</summary>
        public Action NewGame;
        /// <summary>멈춤에서 제목으로. GameRoot 가 기록을 남기고 제목 면을 다시 연다.</summary>
        public Action ToTitle;

        private const int MaxItems = 6;
        private const string VolumeKey = "arcana_volume", FullKey = "arcana_fullscreen";

        private GameObject _root;
        private Image _veil, _panel, _flame, _mark;
        private Text _title, _sub, _heading, _body, _hint, _foot, _ending;
        private readonly Text[] _labels = new Text[MaxItems], _values = new Text[MaxItems];
        private readonly List<Item> _items = new List<Item>();
        private Sprite[] _flameFrames;
        private int _sel;
        private float _t;
        private bool _hasSave;
        private Page _from = Page.Title;        // 설정·조작에서 돌아갈 면
        private int _fromSel;                   // 그 면에서 서 있던 줄

        public static int Volume => Mathf.Clamp(PlayerPrefs.GetInt(VolumeKey, 8), 0, 10);

        /// <summary>켤 때 한 번: 남겨 둔 설정을 입힌다. 확인용 실행에서는 화면 모드를 건드리지 않는다.</summary>
        public static void ApplySaved(bool screenToo)
        {
            AudioListener.volume = Volume / 10f;
            if (screenToo && PlayerPrefs.HasKey(FullKey)) SetFull(PlayerPrefs.GetInt(FullKey) != 0);
        }

        private static void SetFull(bool on)
        {
            if (on) Screen.SetResolution(Display.main.systemWidth, Display.main.systemHeight, FullScreenMode.FullScreenWindow);
            else Screen.SetResolution(1600, 900, FullScreenMode.Windowed);
        }

        private void Awake()
        {
            Canvas canvas = Ui.Canvas(transform, "MenuCanvas", 40);
            _root = canvas.gameObject;
            Transform t = canvas.transform;
            _veil = Ui.Panel(t, new Vector2(-600, -400), new Vector2(3120, 1880), new Color(0.03f, 0.03f, 0.05f, 0.8f), "Veil");
            _panel = Ui.Frame(t, new Vector2(620, 250), new Vector2(680, 580), "frame_dark", null, "MenuPanel");

            // 제목: 작은 푸른 불, 그 밑에 이름. 불은 손끝의 불과 같은 그림을 크게.
            _flameFrames = FireLook.Frames(new FxPaint.FlameSpec { W = 4.2f, H = 14f, Sway = 1.3f, Tongues = 1, Seed = 11, Coals = false }, 1, FxPaint.BlueFire, "blue");
            _flame = Ui.Panel(t, Vector2.zero, Vector2.one, Color.white, "TitleFlame");
            _flame.sprite = _flameFrames[0];
            float fw = _flameFrames[0].rect.width * 10f, fh = _flameFrames[0].rect.height * 10f;
            Ui.Place(_flame.rectTransform, new Vector2(960 - fw / 2, 318 - fh), new Vector2(fw, fh));
            _title = Ui.Shade(Ui.Bold(Ui.Label(t, new Vector2(360, 330), new Vector2(1200, 120), 92, Ui.Cream, "A R C A N A", TextAnchor.MiddleCenter)));
            Ui.Title(_title, 96);
            _sub = Ui.Shade(Ui.Label(t, new Vector2(360, 446), new Vector2(1200, 40), 28, Ui.Brass, "아 르 카 나", TextAnchor.MiddleCenter));

            _ending = Ui.Shade(Ui.Label(t, new Vector2(360, 540), new Vector2(1200, 120), 26, Ui.Cream, "문등은 켜져 있다.\n길은 중앙으로 이어진다.", TextAnchor.MiddleCenter));
            _ending.lineSpacing = 1.5f;
            _heading = Ui.Shade(Ui.Bold(Ui.Label(t, new Vector2(620, 286), new Vector2(680, 50), 34, Ui.Brass, "", TextAnchor.MiddleCenter)));
            _body = Ui.Label(t, new Vector2(680, 366), new Vector2(560, 380), 22, Ui.Cream, "", TextAnchor.UpperLeft, true);
            _body.lineSpacing = Ui.PixelFont ? 1.3f : 1.12f;
            for (int i = 0; i < MaxItems; i++)
            {
                _labels[i] = Ui.Shade(Ui.Label(t, Vector2.zero, new Vector2(560, 52), 30, Ui.Cream, "", TextAnchor.MiddleCenter));
                _values[i] = Ui.Shade(Ui.Label(t, Vector2.zero, new Vector2(300, 52), 28, Ui.Brass, "", TextAnchor.MiddleRight));
            }
            _mark = Ui.Panel(t, Vector2.zero, new Vector2(18, 14), Color.white, "Mark");
            _mark.sprite = Ui.Sprite("diamond");
            _hint = Ui.Shade(Ui.Label(t, new Vector2(360, 980), new Vector2(1200, 36), 22, Ui.Muted, "", TextAnchor.MiddleCenter));
            _foot = Ui.Shade(Ui.Label(t, new Vector2(1380, 1020), new Vector2(500, 32), 20, Ui.Muted, "서막 · 첫 등불", TextAnchor.MiddleRight));
            _root.SetActive(false);
        }

        public void OpenTitle(bool hasSave)
        {
            _hasSave = hasSave;
            Show(Page.Title);
        }

        public void OpenPause() => Show(Page.Pause);

        /// <summary>서막의 맺음 화면(2026-12-02): 검은 바탕에 작은 푸른 불과 두 줄. 정하면 제목으로 간다(이어서 다닐 수 있다).</summary>
        public void OpenEnding()
        {
            _hasSave = true;
            Show(Page.Ending);
        }

        /// <summary>확인용 둘러보기: 면 하나를 그대로 띄운다.</summary>
        public void TourShow(string step)
        {
            _hasSave = step != "ui_title_new";
            _from = Page.Pause;
            Show(step == "ui_ending" ? Page.Ending : step == "ui_pause" ? Page.Pause : step == "ui_settings" ? Page.Settings : step == "ui_controls" ? Page.Controls : Page.Title);
        }

        public void Hide()
        {
            IsOpen = false;
            _root.SetActive(false);
        }

        private void Show(Page page, int select = 0)
        {
            Now = page;
            IsOpen = true;
            _root.SetActive(true);
            _items.Clear();
            bool title = page == Page.Title;
            switch (page)
            {
                case Page.Title:
                    Add(_hasSave ? "이어서" : "시작", Hide);
                    if (_hasSave) Add("처음부터", () => Show(Page.ConfirmNew, 1));
                    Add("설정", () => Open(Page.Settings));
                    Add("조작", () => Open(Page.Controls));
                    Add("끝내기", Quit);
                    break;
                case Page.Pause:
                    Add("계속", Hide);
                    Add("설정", () => Open(Page.Settings));
                    Add("조작", () => Open(Page.Controls));
                    Add("제목으로", () => ToTitle?.Invoke());
                    Add("끝내기", Quit);
                    break;
                case Page.Settings:
                    Add("소리 크기", null, d => { PlayerPrefs.SetInt(VolumeKey, Mathf.Clamp(Volume + d, 0, 10)); AudioListener.volume = Volume / 10f; Sfx.Main?.Play("ui_select", 0.7f, 0f); },
                        () => new string('■', Volume) + new string('□', 10 - Volume));
                    Add("전체 화면", () => ToggleFull(), d => ToggleFull(), () => Screen.fullScreen ? "켬" : "끔");
                    Add("돌아가기", Back);
                    break;
                case Page.Controls:
                    Add("돌아가기", Back);
                    break;
                case Page.Ending:
                    Add("제목으로", () => Show(Page.Title));
                    break;
                case Page.ConfirmNew:
                    Add("처음부터 시작한다", () => { Hide(); NewGame?.Invoke(); });
                    Add("그만둔다", () => Show(Page.Title));
                    break;
            }
            _sel = Mathf.Clamp(select, 0, _items.Count - 1);
            bool ending = page == Page.Ending;
            _veil.color = ending ? new Color(0.02f, 0.02f, 0.03f, 1f) : new Color(0.03f, 0.03f, 0.05f, title || page == Page.ConfirmNew && _from == Page.Title ? 0.95f : 0.86f);      // 화면에서는 값보다 옅게 덮인다(0.62 로 두면 4분의 1만 어두워졌다)
            _title.enabled = _foot.enabled = title;
            _flame.enabled = _sub.enabled = title || ending;
            _sub.text = ending ? "서막  「첫 등불」  끝" : "아 르 카 나";
            _ending.enabled = ending;
            _panel.enabled = !title && !ending;
            _heading.text = page == Page.Pause ? "잠시 멈춤" : page == Page.Settings ? "설정" : page == Page.Controls ? "조작" : page == Page.ConfirmNew ? "처음부터" : "";
            _body.text = page == Page.Controls ? KeyNames.Swap(ControlsText)
                : page == Page.ConfirmNew ? "새 이야기를 시작한다.\n\n자동으로 남긴 기록은 새 이야기로 덮인다.\nF5 로 직접 남긴 기록은 그대로 있다." : "";
            Layout();
        }

        private const string ControlsText =
            "W A S D   걷기\n마우스   겨누기\n왼쪽 단추   베기 (길게 눌러 강하게)\n오른쪽 단추   막기 (맞는 순간이면 받아넘기기)\nSpace   구르기\n" +
            "E   말 걸기 · 살피기\nQ   점화\nTab   수첩\nF5 · F9   기록하기 · 불러오기\nEsc   잠시 멈춤";

        private void Open(Page page)
        {
            _from = Now;
            _fromSel = _sel;
            Show(page);
        }

        private void Back() => Show(_from == Page.Pause ? Page.Pause : Page.Title, _fromSel);

        private void ToggleFull()
        {
            bool on = !Screen.fullScreen;
            PlayerPrefs.SetInt(FullKey, on ? 1 : 0);
            SetFull(on);
            Sfx.Main?.Play("ui_select", 0.7f, 0f);
        }

        private static void Quit()
        {
            PlayerPrefs.Save();
            Application.Quit();
        }

        private void Add(string label, Action pick, Action<int> turn = null, Func<string> value = null) =>
            _items.Add(new Item { Label = label, Pick = pick, Turn = turn, Value = value });

        private void Layout()
        {
            bool title = Now == Page.Title;
            // 제목 면은 이름 밑 가운데에, 다른 면은 창 안 아래쪽에 차림을 놓는다(글이 있는 면은 글 밑에).
            float top = title ? 560f : Now == Page.Ending ? 760f : _body.text.Length > 0 ? 816f - _items.Count * 56f : 380f;
            for (int i = 0; i < MaxItems; i++)
            {
                bool on = i < _items.Count;
                _labels[i].enabled = on;
                _values[i].enabled = on && _items[i].Value != null;
                if (!on) continue;
                bool valued = _items[i].Value != null;
                _labels[i].alignment = valued ? TextAnchor.MiddleLeft : TextAnchor.MiddleCenter;
                Ui.Place(_labels[i].rectTransform, new Vector2(valued ? 710 : 680, top + i * 56f), new Vector2(560, 52));
                Ui.Place(_values[i].rectTransform, new Vector2(910, top + i * 56f), new Vector2(300, 52));
            }
            Refresh();
        }

        private void Refresh()
        {
            for (int i = 0; i < _items.Count; i++)
            {
                _labels[i].text = _items[i].Label;
                _labels[i].color = i == _sel ? Ui.Brass : Ui.Cream;
                if (_items[i].Value != null) _values[i].text = _items[i].Value();
            }
            Text cur = _labels[_sel];
            float w = cur.alignment == TextAnchor.MiddleLeft ? 0f : (560f - cur.preferredWidth) / 2f;
            Vector2 p = cur.rectTransform.anchoredPosition;
            Ui.Place(_mark.rectTransform, new Vector2(p.x + w - 34f, -p.y + 20f), new Vector2(18, 14));
            _hint.text = KeyNames.Swap(_items[_sel].Turn != null ? "W·S 고르기    A·D 바꾸기    Esc 돌아가기" : "W·S 고르기    E 정하기" + (Now == Page.Title ? "" : "    Esc 돌아가기"));
        }

        public void Tick(GameInput input)
        {
            if (!IsOpen) return;
            _t += Time.unscaledDeltaTime;
            if (_flame.enabled) _flame.sprite = _flameFrames[(int)(_t * FxPaint.FlameFps) % _flameFrames.Length];
            if (input.MenuUpPressed) Move(-1);
            else if (input.MenuDownPressed) Move(1);
            else if (input.MenuLeftPressed && _items[_sel].Turn != null) { _items[_sel].Turn(-1); Refresh(); }
            else if (input.MenuRightPressed && _items[_sel].Turn != null) { _items[_sel].Turn(1); Refresh(); }
            else if (input.MenuConfirmPressed && _items[_sel].Pick != null)
            {
                Sfx.Main?.Play("ui_confirm", 0.7f, 0f);
                _items[_sel].Pick();
                if (IsOpen) Refresh();
            }
            else if (input.PausePressed || input.BackPressed)
            {
                if (Now == Page.Pause) { Sfx.Main?.Play("ui_close", 0.7f, 0f); Hide(); }
                else if (Now == Page.Settings || Now == Page.Controls) { Sfx.Main?.Play("ui_close", 0.7f, 0f); PlayerPrefs.Save(); Back(); }
                else if (Now == Page.ConfirmNew) Show(Page.Title);
            }
        }

        /// <summary>확인용(-arcanaMenu): 지금 면에서 그 이름의 줄을 고른다(turn 이 0 이 아니면 좌우로 바꾼다). 없으면 거짓.</summary>
        public bool Bot(string label, int turn = 0)
        {
            int i = _items.FindIndex(it => it.Label == label);
            if (!IsOpen || i < 0) return false;
            _sel = i;
            if (turn != 0) { if (_items[i].Turn == null) return false; _items[i].Turn(turn); }
            else { if (_items[i].Pick == null) return false; _items[i].Pick(); }
            if (IsOpen) Refresh();
            return true;
        }

        private void Move(int d)
        {
            _sel = (_sel + d + _items.Count) % _items.Count;
            Sfx.Main?.Play("ui_select", 0.6f, 0f);
            Refresh();
        }
    }
}
