using System;
using System.Collections.Generic;
using Arcana.World;
using UnityEngine;
using UnityEngine.UI;

namespace Arcana.Game
{
    [Serializable]
    public class BookPage
    {
        public string head = "";
        public string body = "";
        /// <summary>여백의 주석이나 그림 설명. 본문과 다른 빛깔로 보인다.</summary>
        public string note = "";
        /// <summary>면에 넣을 그림(지도). 있으면 본문 자리에 그림을 놓는다.</summary>
        [NonSerialized] public Texture2D image;
    }

    [Serializable]
    public class BookData
    {
        public string id = "";
        public string title = "";
        public List<BookPage> pages = new List<BookPage>();
        /// <summary>끝까지 읽고 덮을 때 적용할 효과.</summary>
        public string set = "";
    }

    [Serializable]
    public class BookFile
    {
        public List<BookData> books = new List<BookData>();
    }

    /// <summary>
    /// 책과 수첩을 펼쳐 보는 화면. 펼친 면을 A/D 로 넘기고 E 나 Esc 로 덮는다.
    /// 책의 글은 data/books.json 에 있다(docs/02-systems.md 3.3절: 한 권은 펼친 면 2~4장).
    /// </summary>
    public class BookUi : MonoBehaviour
    {
        private readonly Dictionary<string, BookData> _books = new Dictionary<string, BookData>();
        private GameObject _root;
        private Text _title, _head, _body, _note, _foot;
        private RawImage _image;
        private List<BookPage> _pages;
        private int _index;
        private Action _onClose;
        private WorldState _world;
        private string _set = "";
        private int _openFrame;

        public bool IsOpen => _root != null && _root.activeSelf;
        public string TitleOf(string id) => _books.TryGetValue(id, out BookData b) ? b.title : id;
        /// <summary>뒷일 없이 창만 닫는다(확인용 둘러보기).</summary>
        public void Hide() { if (_root != null) _root.SetActive(false); }

        private void Awake()
        {
            Canvas canvas = Ui.Canvas(transform, "BookCanvas", 30);
            _root = new GameObject("Root", typeof(RectTransform));
            _root.transform.SetParent(canvas.transform, false);
            var rt = (RectTransform)_root.transform;
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one; rt.offsetMin = rt.offsetMax = Vector2.zero;
            // 수첩·책: 월드를 어둡게 덮고, 가죽 표지 테를 두른 종이 한 장. 글자는 종이 위의 먹빛.
            Ui.Panel(_root.transform, Vector2.zero, new Vector2(1920, 1080), new Color(Ui.Ink.r, Ui.Ink.g, Ui.Ink.b, 0.74f), "Dim");
            Ui.Frame(_root.transform, new Vector2(330, 100), new Vector2(1260, 880), "frame_paper", null, "Paper");
            _title = Ui.Label(_root.transform, new Vector2(400, 146), new Vector2(1120, 34), 22, Ui.PaperMuted);
            _head = Ui.Bold(Ui.Label(_root.transform, new Vector2(400, 184), new Vector2(1120, 56), 38, Ui.PaperInk));
            Ui.Panel(_root.transform, new Vector2(400, 252), new Vector2(1120, 2), new Color32(198, 178, 138, 255), "HeadRule");
            _body = Ui.Label(_root.transform, new Vector2(400, 288), new Vector2(1120, 360), 30, Ui.PaperInk, "", TextAnchor.UpperLeft, true);
            _body.lineSpacing = 1.4f;
            var img = new GameObject("Image", typeof(RectTransform)).AddComponent<RawImage>();
            img.transform.SetParent(_root.transform, false);
            Ui.Place(img.rectTransform, new Vector2(400, 285), new Vector2(1120, 358));
            img.raycastTarget = false;
            _image = img;
            _note = Ui.Label(_root.transform, new Vector2(440, 680), new Vector2(1040, 200), 26, Ui.PaperRed, "", TextAnchor.UpperLeft, true);
            _note.lineSpacing = 1.35f;
            Ui.Panel(_root.transform, new Vector2(400, 898), new Vector2(1120, 2), new Color32(198, 178, 138, 255), "FootRule");
            _foot = Ui.Label(_root.transform, new Vector2(400, 908), new Vector2(1120, 36), 22, Ui.PaperMuted, "", TextAnchor.MiddleCenter);
            _root.SetActive(false);
        }

        public void Load(string json)
        {
            var file = JsonUtility.FromJson<BookFile>(json);
            if (file?.books == null) return;
            foreach (BookData b in file.books) _books[b.id] = b;
        }

        public void Open(string id, WorldState world, Action onClose)
        {
            if (!_books.TryGetValue(id, out BookData b)) { onClose?.Invoke(); return; }
            _world = world;
            _set = b.set;
            OpenPages(b.title, b.pages, onClose);
        }

        public void OpenPages(string title, List<BookPage> pages, Action onClose)
        {
            if (pages == null || pages.Count == 0) { onClose?.Invoke(); return; }
            _pages = pages;
            _index = 0;
            _onClose = onClose;
            _title.text = title;
            _openFrame = Time.frameCount;
            _root.SetActive(true);
            Sfx.Main?.Play("ui_open", 0.8f);
            Show();
        }

        private void Show()
        {
            BookPage p = _pages[_index];
            _head.text = p.head;
            _body.text = p.image != null ? "" : p.body;
            _image.enabled = p.image != null;
            _image.texture = p.image;
            if (p.image != null)
            {
                // 그림의 가로세로 비를 지킨다(길을 늘인 뒤 분지의 지도는 6:1 쯤이다). 자리의 가운데에 둔다.
                float fit = Mathf.Min(1120f / p.image.width, 358f / p.image.height);
                var size = new Vector2(p.image.width * fit, p.image.height * fit);
                Ui.Place(_image.rectTransform, new Vector2(400 + (1120 - size.x) * 0.5f, 285 + (358 - size.y) * 0.5f), size);
            }
            _note.text = p.note;
            string turn = _pages.Count > 1 ? $"{_index + 1} / {_pages.Count}    A·D 넘기기    " : "";
            _foot.text = KeyNames.Swap(turn + "E 덮기");
        }

        /// <summary>자동 진행: E 를 누른 것과 같다(마지막 장이 아니면 넘기고, 마지막 장이면 덮는다).</summary>
        public void BotNext()
        {
            if (!IsOpen) return;
            if (_index < _pages.Count - 1) { _index++; Sfx.Main?.Play("ui_page", 0.8f); Show(); return; }
            Sfx.Main?.Play("ui_close", 0.8f);
            _root.SetActive(false);
            if (_world != null) _world.Apply(_set);
            _world = null;
            _set = "";
            Action done = _onClose;
            _onClose = null;
            done?.Invoke();
        }

        public void Tick(GameInput input)
        {
            if (!IsOpen || Time.frameCount == _openFrame) return;
            if (input.MenuRightPressed && _index < _pages.Count - 1) { _index++; Sfx.Main?.Play("ui_page", 0.8f); Show(); }
            else if (input.MenuLeftPressed && _index > 0) { _index--; Sfx.Main?.Play("ui_page", 0.8f); Show(); }
            else if (input.InteractPressed || input.BackPressed || input.JournalPressed)
            {
                // E 는 마지막 장이 아니면 다음 장으로 넘긴다.
                if (input.InteractPressed && _index < _pages.Count - 1) { _index++; Sfx.Main?.Play("ui_page", 0.8f); Show(); return; }
                Sfx.Main?.Play("ui_close", 0.8f);
                _root.SetActive(false);
                if (_world != null && _index >= _pages.Count - 1) _world.Apply(_set);
                _world = null;
                _set = "";
                Action done = _onClose;
                _onClose = null;
                done?.Invoke();
            }
        }
    }
}
