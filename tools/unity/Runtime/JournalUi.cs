using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Arcana.Game
{
    /// <summary>수첩의 책 면에 놓이는 기록 하나. readable 이면 E 로 그 책(data/books.json)을 펼친다.</summary>
    public class JournalRecord
    {
        public string id = "";
        public string title = "";
        public string text = "";
        public bool readable;
    }

    /// <summary>수첩을 열 때마다 GameRoot 가 세계의 사실로 새로 채운다.</summary>
    public class JournalContent
    {
        public Texture2D map;
        public string where = "", places = "", mapNote = "";
        public List<JournalRecord> records = new List<JournalRecord>();
        public string learned = "", notes = "";
        public string now = "", leads = "";
        public List<string> diary = new List<string>();
        public string items = "", controls = "";
    }

    /// <summary>
    /// 여행 수첩: 지도·책·수련·여행기·소지품 다섯 면을 한 창의 탭으로(docs/03-art-ui.md 6.3·6.4절).
    /// Q·R(또는 A·D)로 면을 넘기고, W·S 로 고르고(책 면의 목록, 여행기의 앞 장), E 로 펼치고, Tab·Esc 로 덮는다.
    /// 마우스로 탭과 목록을 누를 수 있다. 마지막에 본 면으로 다시 연다.
    /// </summary>
    public class JournalUi : MonoBehaviour
    {
        public static readonly string[] TabNames = { "지도", "책", "수련", "여행기", "소지품" };
        private const float X0 = 400f, W = 1120f, TOP = 252f;
        private const float DiaryHeight = 540f;

        private static readonly Color TabOn = new Color32(238, 227, 200, 255);
        private static readonly Color TabOff = new Color32(186, 150, 110, 255);
        private static readonly Color TabOffInk = new Color32(92, 66, 46, 255);
        private static readonly Color RuleBrown = new Color32(150, 112, 78, 255);
        private static readonly Color Pick = new Color32(222, 202, 160, 255);

        private GameObject _root;
        private readonly Image[] _tabs = new Image[5];
        private readonly Text[] _tabLabels = new Text[5];
        private readonly GameObject[] _pages = new GameObject[5];
        private Text _foot;
        // 지도
        private RawImage _map;
        private Text _where, _places, _mapNote;
        // 책
        private readonly List<Image> _recordBars = new List<Image>();
        private readonly List<Text> _recordLabels = new List<Text>();
        private Text _recordTitle, _recordText, _recordEmpty;
        private RectTransform _readKey;
        private Text _readLabel;
        // 수련
        private Text _learned, _notes;
        // 여행기
        private Text _now, _leads, _diary, _diaryMore;
        // 소지품
        private Text _items, _controls;

        private JournalContent _c;
        private int _tab;                 // 마지막에 본 면(수첩을 닫아도 기억한다)
        private int _record, _diaryBack;      // _diaryBack: 맨 끝에서 몇 가지 거슬러 올라가 보는가
        private int _openFrame;
        private Action _onClose;
        private Action<string> _openBook;

        public bool IsOpen => _root != null && _root.activeSelf;
        public int CurrentTab => _tab;
        public void Hide() { if (_root != null) _root.SetActive(false); }

        private void Awake()
        {
            Canvas canvas = Ui.Canvas(transform, "JournalCanvas", 31);
            _root = new GameObject("Root", typeof(RectTransform));
            _root.transform.SetParent(canvas.transform, false);
            var rt = (RectTransform)_root.transform;
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one; rt.offsetMin = rt.offsetMax = Vector2.zero;
            Transform t = _root.transform;

            Ui.Panel(t, Vector2.zero, new Vector2(1920, 1080), new Color(Ui.Ink.r, Ui.Ink.g, Ui.Ink.b, 0.74f), "Dim");
            Ui.Frame(t, new Vector2(330, 100), new Vector2(1260, 880), "frame_paper", null, "Paper");
            Ui.Label(t, new Vector2(X0, 124), new Vector2(400, 32), 22, Ui.PaperMuted, "여행 수첩");
            RectTransform cap = Ui.KeyCap(t, new Vector2(1408, 122), "Tab");
            Ui.Label(t, new Vector2(1408 + cap.sizeDelta.x + 10, 120), new Vector2(80, 40), 22, Ui.PaperMuted, "덮기", TextAnchor.MiddleLeft);

            // 탭: 고른 면은 종이색으로 아래 줄을 덮어 종이와 이어지고, 나머지는 가죽색으로 물러난다.
            Ui.Panel(t, new Vector2(X0, 226), new Vector2(W, 3), RuleBrown, "TabRule");
            for (int i = 0; i < 5; i++)
            {
                _tabs[i] = Ui.Frame(t, new Vector2(X0 + i * 190, 168), new Vector2(178, 61), "tab", TabOff, "Tab_" + i);
                _tabLabels[i] = Ui.Bold(Ui.Label(_tabs[i].transform, new Vector2(0, 4), new Vector2(178, 54), 28, TabOffInk, TabNames[i], TextAnchor.MiddleCenter));
            }
            for (int i = 0; i < 5; i++)
            {
                _pages[i] = new GameObject("Page_" + TabNames[i], typeof(RectTransform));
                _pages[i].transform.SetParent(t, false);
                var prt = (RectTransform)_pages[i].transform;
                prt.anchorMin = Vector2.zero; prt.anchorMax = Vector2.one; prt.offsetMin = prt.offsetMax = Vector2.zero;
            }
            BuildMap(_pages[0].transform);
            BuildRecords(_pages[1].transform);
            BuildLearned(_pages[2].transform);
            BuildTravel(_pages[3].transform);
            BuildItems(_pages[4].transform);

            Ui.Panel(t, new Vector2(X0, 884), new Vector2(W, 2), new Color32(198, 178, 138, 255), "FootRule");
            _foot = Ui.Label(t, new Vector2(X0, 894), new Vector2(W, 36), 22, Ui.PaperMuted, "", TextAnchor.MiddleCenter);
            _root.SetActive(false);
        }

        // ─── 면 짓기 ───

        private static Text Head(Transform p, float x, float y, float w, string text)
            => Ui.Bold(Ui.Label(p, new Vector2(x, y), new Vector2(w, 34), 24, Ui.PaperMuted, text));

        private static Text Body(Transform p, float x, float y, float w, float h, int size, Color color)
        {
            Text t = Ui.Label(p, new Vector2(x, y), new Vector2(w, h), size, color, "", TextAnchor.UpperLeft, true);
            t.verticalOverflow = VerticalWrapMode.Truncate;
            t.lineSpacing = 1.3f;
            return t;
        }

        private void BuildMap(Transform p)
        {
            _map = new GameObject("Map", typeof(RectTransform)).AddComponent<RawImage>();
            _map.transform.SetParent(p, false);
            _map.raycastTarget = false;
            Ui.Panel(p, new Vector2(X0, 470), new Vector2(W, 2), new Color32(198, 178, 138, 255), "MapRule");
            Head(p, X0, 486, 640, "가 본 곳");
            _places = Body(p, X0, 522, 650, 360, 23, Ui.PaperInk);
            _places.lineSpacing = Ui.PixelFont ? 1.28f : 1.12f;
            Ui.Panel(p, new Vector2(1070, 486), new Vector2(2, 384), new Color32(198, 178, 138, 255), "MapSplit");
            Head(p, 1096, 486, 424, "지금 선 자리");
            _where = Body(p, 1096, 522, 424, 76, 26, Ui.PaperInk);
            Head(p, 1096, 604, 424, "지도 읽는 법");
            _mapNote = Body(p, 1096, 640, 424, 240, 22, Ui.PaperRed);
            _mapNote.lineSpacing = Ui.PixelFont ? 1.28f : 1.12f;
        }

        private void BuildRecords(Transform p)
        {
            Head(p, X0, TOP, 360, "얻은 기록");
            for (int i = 0; i < 7; i++)
            {
                Image bar = Ui.Panel(p, new Vector2(X0 - 8, TOP + 44 + i * 64), new Vector2(380, 56), Pick, "Pick_" + i);
                Text label = Body(p, X0 + 6, TOP + 52 + i * 64, 360, 48, 25, Ui.PaperInk);
                _recordBars.Add(bar);
                _recordLabels.Add(label);
            }
            _recordEmpty = Body(p, X0, TOP + 52, 360, 120, 25, Ui.PaperMuted);
            Ui.Panel(p, new Vector2(800, TOP), new Vector2(2, 610), new Color32(198, 178, 138, 255), "RecordRule");
            _recordTitle = Ui.Bold(Body(p, 830, TOP, 690, 80, 30, Ui.PaperInk));
            _recordText = Body(p, 830, TOP + 84, 690, 440, 26, Ui.PaperInk);
            _readKey = Ui.KeyCap(p, new Vector2(830, TOP + 556), "E");
            _readLabel = Ui.Label(p, new Vector2(830 + _readKey.sizeDelta.x + 10, TOP + 554), new Vector2(400, 40), 24, Ui.PaperMuted, "펼쳐 읽기", TextAnchor.MiddleLeft);
        }

        private void BuildLearned(Transform p)
        {
            Head(p, X0, TOP, 640, "배운 것");
            _learned = Body(p, X0, TOP + 42, 640, 570, 26, Ui.PaperInk);
            Ui.Panel(p, new Vector2(1070, TOP), new Vector2(2, 610), new Color32(198, 178, 138, 255), "NoteRule");
            Head(p, 1096, TOP, 424, "쪽지");
            _notes = Body(p, 1096, TOP + 42, 424, 570, 24, Ui.PaperRed);
        }

        private void BuildTravel(Transform p)
        {
            Head(p, X0, TOP, 640, "겪은 일");
            _diary = Body(p, X0, TOP + 42, 640, 540, 26, Ui.PaperInk);
            _diaryMore = Ui.Label(p, new Vector2(X0, TOP + 590), new Vector2(640, 30), 22, Ui.PaperMuted);
            Ui.Panel(p, new Vector2(1070, TOP), new Vector2(2, 610), new Color32(198, 178, 138, 255), "TravelRule");
            Head(p, 1096, TOP, 424, "지금 하려는 일");
            // 날짜 한 줄 + 할 일 두세 줄(2026-11-24: 27점·130 높이에서는 날짜를 붙인 할 일이 둘째 줄에서 잘렸다)
            _now = Body(p, 1096, TOP + 42, 424, 168, 24, Ui.PaperRed);
            _now.lineSpacing = 1.2f;
            Head(p, 1096, TOP + 222, 424, "마음에 걸리는 것");
            _leads = Body(p, 1096, TOP + 264, 424, 348, 24, Ui.PaperInk);
        }

        private void BuildItems(Transform p)
        {
            Head(p, X0, TOP, 640, "지닌 것");
            _items = Body(p, X0, TOP + 42, 640, 570, 27, Ui.PaperInk);
            Ui.Panel(p, new Vector2(1070, TOP), new Vector2(2, 610), new Color32(198, 178, 138, 255), "ItemRule");
            Head(p, 1096, TOP, 424, "몸에 익은 것 — 조작");
            _controls = Body(p, 1096, TOP + 42, 424, 570, 22, Ui.PaperInk);
        }

        // ─── 열고 닫기 ───

        /// <summary>수첩을 연다. 마지막에 본 면으로 연다(tab 을 주면 그 면으로). openBook: 책 면에서 E 로 책을 펼칠 때.</summary>
        public void Open(JournalContent content, Action onClose, Action<string> openBook, int tab = -1)
        {
            bool wasOpen = IsOpen;
            _c = content;
            _onClose = onClose;
            _openBook = openBook;
            if (tab >= 0) _tab = Mathf.Clamp(tab, 0, 4);
            _record = Mathf.Clamp(_record, 0, Mathf.Max(0, _c.records.Count - 1));
            _diaryBack = 0;
            _openFrame = Time.frameCount;
            _root.SetActive(true);
            if (!wasOpen) Sfx.Main?.Play("ui_open", 0.8f);
            Show();
        }

        /// <summary>확인용 둘러보기: 그 면을 보인다.</summary>
        public void ShowTab(int tab)
        {
            _tab = Mathf.Clamp(tab, 0, 4);
            if (IsOpen) Show();
        }

        private void Close()
        {
            Sfx.Main?.Play("ui_close", 0.8f);
            _root.SetActive(false);
            Action done = _onClose;
            _onClose = null;
            done?.Invoke();
        }

        private void Show()
        {
            for (int i = 0; i < 5; i++)
            {
                bool on = i == _tab;
                _pages[i].SetActive(on);
                _tabs[i].color = on ? TabOn : TabOff;
                _tabLabels[i].color = on ? Ui.PaperInk : TabOffInk;
                // 고른 탭은 세 픽셀 더 내려와 아래 줄을 덮는다(종이와 한 장으로 이어진다).
                Ui.Place(_tabs[i].rectTransform, new Vector2(X0 + i * 190, on ? 166 : 172), new Vector2(178, on ? 63 : 54));
            }
            string tabs = "Q·R 면 넘기기";
            switch (_tab)
            {
                case 0: ShowMap(); _foot.text = tabs + "      Tab 덮기"; break;
                case 1: ShowRecords(); _foot.text = tabs + "      W·S 고르기      E 펼쳐 읽기      Tab 덮기"; break;
                case 2: _learned.text = _c.learned; _notes.text = _c.notes; _foot.text = tabs + "      Tab 덮기"; break;
                case 3: ShowTravel(); _foot.text = tabs + (_diaryFirst > 0 || _diaryBack > 0 ? "      W·S 앞뒤의 일" : "") + "      Tab 덮기"; break;
                default: _items.text = _c.items; _controls.text = _c.controls; _foot.text = tabs + "      Tab 덮기"; break;
            }
            _foot.text = KeyNames.Swap(_foot.text);
        }

        private void ShowMap()
        {
            _map.enabled = _c.map != null;
            _map.texture = _c.map;
            if (_c.map != null)
            {
                // 지도는 6:1 쯤으로 길다. 가로를 다 쓰고 비율을 지킨다.
                float fit = Mathf.Min(W / _c.map.width, 200f / _c.map.height);
                var size = new Vector2(_c.map.width * fit, _c.map.height * fit);
                Ui.Place(_map.rectTransform, new Vector2(X0 + (W - size.x) * 0.5f, TOP + (200 - size.y) * 0.5f), size);
            }
            _where.text = _c.where;
            _places.text = _c.places;
            _mapNote.text = _c.mapNote;
        }

        private void ShowRecords()
        {
            int n = _c.records.Count;
            _recordEmpty.text = n == 0 ? "아직 읽은 것이 없다.\n책과 기록은 펼쳐 읽으면 여기에 모인다." : "";
            for (int i = 0; i < _recordBars.Count; i++)
            {
                bool has = i < n;
                _recordBars[i].enabled = has && i == _record;
                _recordLabels[i].text = has ? (i == _record ? "▸ " : "   ") + _c.records[i].title : "";
                _recordLabels[i].color = i == _record ? Ui.PaperInk : Ui.PaperMuted;
            }
            JournalRecord r = n > 0 ? _c.records[_record] : null;
            _recordTitle.text = r?.title ?? "";
            _recordText.text = r?.text ?? "";
            bool canRead = r != null && r.readable && _openBook != null;
            _readKey.gameObject.SetActive(canRead);
            _readLabel.enabled = canRead;
        }

        private int _diaryFirst;

        private void ShowTravel()
        {
            // 끝(end)에서부터 거꾸로, 글이 자리에 들어가는 만큼만 넣는다. 한 줄이 두 줄로 접히는 일이 있어 개수로 자르면 맨 끝이 잘렸다.
            int end = Mathf.Max(0, _c.diary.Count - _diaryBack);
            int first = end;
            string text = "";
            while (first > 0)
            {
                string tryText = "· " + _c.diary[first - 1] + "\n" + text;
                _diary.text = tryText;
                if (_diary.preferredHeight > DiaryHeight && text.Length > 0) break;
                text = tryText;
                first--;
            }
            _diaryFirst = first;
            _diary.text = _c.diary.Count == 0 ? "아직 적은 것이 없다." : text;
            string more = "";
            if (first > 0) more += $"▲ 앞의 일 {first}가지 (W)";
            if (end < _c.diary.Count) more += (more.Length > 0 ? "      " : "") + $"▼ 뒤의 일 {_c.diary.Count - end}가지 (S)";
            _diaryMore.text = more;
            _now.text = string.IsNullOrEmpty(_c.now) ? "지금은 딱히 없다." : _c.now;
            _leads.text = string.IsNullOrEmpty(_c.leads) ? "지금은 없다." : _c.leads + "\n\n하지 않아도 되는 일들이다. 가지 않은 길도 길이다.";
        }

        // ─── 입력 ───

        public void Tick(GameInput input)
        {
            if (!IsOpen || Time.frameCount == _openFrame) return;
            if (input.JournalPressed || input.BackPressed) { Close(); return; }
            int dir = input.TabPrevPressed || input.MenuLeftPressed ? -1 : input.TabNextPressed || input.MenuRightPressed ? 1 : 0;
            if (dir != 0) { Turn((_tab + dir + 5) % 5); return; }
            if (ClickedTab(out int clicked)) { if (clicked != _tab) Turn(clicked); return; }
            if (_tab == 1 && _c.records.Count > 0)
            {
                int pick = _record;
                if (input.MenuUpPressed) pick = Mathf.Max(0, _record - 1);
                else if (input.MenuDownPressed) pick = Mathf.Min(_c.records.Count - 1, _record + 1);
                else if (ClickedRecord(out int r)) { if (r == _record) { Read(); return; } pick = r; }
                if (pick != _record) { _record = pick; Sfx.Main?.Play("ui_select", 0.7f); Show(); return; }
                if (input.InteractPressed) Read();
            }
            else if (_tab == 3)
            {
                int back = _diaryBack;
                if (input.MenuUpPressed && _diaryFirst > 0) back++;
                else if (input.MenuDownPressed && _diaryBack > 0) back--;
                if (back != _diaryBack) { _diaryBack = back; Sfx.Main?.Play("ui_select", 0.6f); Show(); }
            }
        }

        private void Turn(int tab)
        {
            _tab = tab;
            Sfx.Main?.Play("ui_page", 0.8f);
            Show();
        }

        private void Read()
        {
            JournalRecord r = _c.records[_record];
            if (!r.readable || _openBook == null) return;
            Sfx.Main?.Play("ui_confirm", 0.7f);
            _root.SetActive(false);              // 책을 덮으면 GameRoot 가 수첩을 같은 면으로 다시 연다
            _openBook(r.id);
        }

        private static bool Clicked(out Vector2 at)
        {
            at = default;
            Mouse m = Mouse.current;
            if (m == null || !m.leftButton.wasPressedThisFrame) return false;
            at = m.position.ReadValue();
            return true;
        }

        private bool ClickedTab(out int tab)
        {
            tab = -1;
            if (!Clicked(out Vector2 at)) return false;
            for (int i = 0; i < 5; i++)
                if (RectTransformUtility.RectangleContainsScreenPoint(_tabs[i].rectTransform, at, null)) { tab = i; return true; }
            return false;
        }

        private bool ClickedRecord(out int record)
        {
            record = -1;
            if (!Clicked(out Vector2 at)) return false;
            for (int i = 0; i < Mathf.Min(_recordBars.Count, _c.records.Count); i++)
                if (RectTransformUtility.RectangleContainsScreenPoint(_recordBars[i].rectTransform, at, null)) { record = i; return true; }
            return false;
        }
    }
}
