using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Arcana.Combat;
using Arcana.Magic;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 자동 진행: -arcanaPlay &lt;폴더&gt; 로 띄우면 새 게임을 처음부터 "첫 등불" 끝까지 스스로 진행한다(통합 확인).
    /// 이야기 흐름 검사(StoryFlowTests)가 규칙으로 밟는 길을 실제 게임 안에서 밟는다:
    ///  - 걷기는 실제 충돌 속에서(막히면 실패), 지역 바꾸기는 출구로 걸어 들어가서,
    ///  - 말 걸기는 그 사람 곁까지 걸어간 뒤 E 와 같은 길로, 대화는 넘기고 고른다,
    ///  - 실습대는 화면에서 구성을 고르고 해 본다, 불은 Q 와 같은 판정으로,
    ///  - 들짐승·재먹이와는 같은 입력(공격·방어·구르기)으로 싸운다.
    /// 장면마다 화면을 찍고(번호_이름.png), 진행을 play.txt 에 적는다. 저장은 확인용 폴더에만 쓴다.
    /// 이것은 "끝까지 이어지는가"를 보는 기계의 플레이다. 재미·손맛은 사람이 봐야 한다.
    /// </summary>
    public partial class GameRoot
    {
        private string _playDir;
        private readonly StringBuilder _playLog = new StringBuilder();
        private int _playShots;
        private float _playStart;
        private string _playFail;
        private int _playDowns;
        private void PLog(string line)
        {
            string s = $"[{Time.time - _playStart,6:0.0}초] {line}";
            _playLog.AppendLine(s);
            Debug.Log("자동 진행: " + s);
            File.WriteAllText(Path.Combine(_playDir, "play.txt"), _playLog.ToString());
        }

        private IEnumerator PShot(string name)
        {
            if (_playFail != null && name != "걸림" && name != "재먹이_실패") yield break;
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(_playDir, $"{_playShots++:00}_{name}.png"));
            yield return null;
        }

        private void PFail(string why)
        {
            if (_playFail == null)
            {
                _playFail = why;
                ScreenCapture.CaptureScreenshot(Path.Combine(_playDir, $"{_playShots++:00}_실패.png"));
            }
            PLog("실패: " + why);
        }

        private ActorData PActor(string id)
        {
            if (_scene == null) return null;
            foreach (ActorData a in _scene.Data.actors) if (a.id == id && World.Check(a.@if)) return a;
            return null;
        }

        private IEnumerator PlayRun()
        {
            Directory.CreateDirectory(_playDir);
            _playStart = Time.time;
            yield return new WaitForSeconds(1.5f);
            Time.timeScale = 2.5f;
            StartCoroutine(PerfSample());
            PLog($"시작: {_areaId}, 사실 {World.ToJson()}");
            yield return PShot("도착");

            // 다른 갈래(-arcanaAlt, 2026-11-23): 사다리를 잡아 주지 않고(마레에게 은전 둘을 낸다), 리오의 물음에 다르게 답하고,
            // 리오의 지도 없이 길을 간다. 큰길의 갈래마다 끝까지 이어지는지 본다.
            bool alt = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-arcanaAlt") >= 0;
            if (alt) PLog("다른 갈래로 간다(사다리를 잡지 않음, 값을 냄, 지도 없이)");
            // 저녁 — 마레를 따라 여관으로, 먹고, 잔다.
            yield return PTalk("mare_out", alt ? "지켜본다" : "사다리");
            yield return PExit("inn");
            if (alt)
            {
                int before = World.Get("coins");
                yield return PTalk("mare_inn");
                PLog($"여관 값: 은전 {before} → {World.Get("coins")}");
                if (World.Get("coins") != before - 2) PFail("여관 값을 내지 않았다");
            }
            yield return PTalk("stairs");
            yield return PTalk("table", alt ? "마레에게 진 밥값" : "쪽지를 준 사람");
            yield return new WaitForSeconds(0.5f);      // 나그네가 쪽지를 놓고 물러나는 중간(옅어지는 모습)을 찍는다
            yield return PShot("저녁_식탁");
            yield return PTalk("stairs", "올라가 잔다");
            yield return PExit("basin");
            yield return PShot("아침_마을");
            // 아침 — 등지기와 리오.
            yield return PTalk("hanel_day");
            if (!alt) yield return PTalk("rio_day");
            // 길 — 실습터 앞마당까지(들짐승을 만나면 싸운다).
            yield return PWalkSpawn("cp_yard", "실습터 앞마당");
            yield return PShot("앞마당");
            yield return PTalk("danu");
            // 실습실 — 교본, 실습대, 문.
            yield return PExit("ruin_lab");
            yield return PTalk("primer");
            yield return PBench();
            yield return PIgnite("lab_door1");
            yield return PIgnite("lab_door2");
            yield return PShot("문_열림");
            // 온실 — 재먹이.
            yield return PExit("ruin_greenhouse");
            yield return PShot("온실");
            yield return PIgnite("gh_w");
            yield return PFightEater();
            yield return PExit("ruin_lab");
            yield return PExit("basin");
            yield return PTalk("danu");
            // 돌아오는 길 — 비, 쉼터의 젖은 장작.
            yield return PIgnite("camp", true);
            yield return PShot("젖은_장작");
            yield return PWalkSpawn("cp_village", "마을");
            // 밤의 마을 — 문등.
            yield return PTalk("mare_night");
            yield return PIgnite("door_lamp", true);
            yield return new WaitForSeconds(6f);
            yield return PShot("첫_등불");
            yield return PTalk("mare_light");
            yield return PTalk("rio_light");
            yield return PTalk("rio_light", "화로와");     // 쌍둥이를 가르치는 장면(docs/10 10.3절)
            yield return PTalk("lia_light");
            yield return PTalk("lia_light", "막대기");
            yield return PTalk("hanel_light");
            yield return PExit("inn");
            yield return PTalk("table");
            yield return new WaitForSecondsRealtime(0.6f);   // 끝 알림의 글자가 그려진 뒤에 찍는다
            yield return PShot("끝");
            // 서막의 맺음(tools/world/prologue_end): 쉼터의 나그네에게 배우고, 길손등을 주고, 마레에게 다녀오겠다고 한다.
            yield return PExit("basin");
            yield return PTalk("wanderer_camp", "배운다");
            yield return PTalk("wanderer_camp", "'세'는 이름이오?");
            yield return PTalk("wanderer_camp");
            if (World.Get("vessel") < 2 || !World.Has("se_promise")) PFail("나그네에게 배우지 못했다(vessel " + World.Get("vessel") + ")");
            yield return PTalk("rio_light", "길손등을 준다");
            yield return PExit("inn");
            yield return PTalk("mare_inn2", "다녀오겠다");
            for (float w = 0f; w < 6f && !(_menu.IsOpen && _menu.Now == MenuUi.Page.Ending); w += Time.unscaledDeltaTime) yield return null;
            if (!(_menu.IsOpen && _menu.Now == MenuUi.Page.Ending)) PFail("맺음 화면이 뜨지 않았다");
            yield return new WaitForSecondsRealtime(0.5f);
            yield return PShot("맺음");
            PFinish();
        }

        private void PFinish()
        {
            PerfReport();
            bool done = World.Has("slice_done");
            PLog(done ? $"끝까지 왔다(slice_done). 쓰러진 횟수 {_playDowns}." : "끝에 닿지 못했다.");
            PLog($"마지막 사실: {World.ToJson()}");
            File.WriteAllText(Path.Combine(_playDir, "result.txt"), (done && _playFail == null ? "OK" : "FAIL " + (_playFail ?? "끝에 닿지 못함")) + "\n");
            Time.timeScale = 1f;
            _input.BotMove = null;
            Application.Quit();
        }

        // ─── 걷기 ───

        private const int PCell = 16;

        /// <summary>데이터 좌표의 goal 까지 실제 충돌 속을 걷는다. near 안에 들면 끝. 길에서 들짐승이 덤비면 먼저 싸운다.</summary>
        private IEnumerator PWalk(Vector2 goal, float near, string what, float limit = 480f)
        {
            if (_playFail != null) yield break;
            string area = _areaId;
            bool[] free = _scene.StandGrid(PCell, out int w, out int h);
            int[] dist = new int[free.Length];
            for (int i = 0; i < dist.Length; i++) dist[i] = -1;
            // 목표 둘레(near 안)의 걸을 수 있는 칸 모두에서 번져 나간다. 사람·물건은 막힌 칸 위에 서 있는 일이 많아
            // 목표 한 칸에서만 번지면 길이 시작되지 않는다(첫 돌림에서 마레에게 가는 길을 못 찾았다).
            var queue = new Queue<int>();
            int r = Mathf.Max(1, Mathf.CeilToInt(near / PCell));
            int gx = Mathf.Clamp((int)(goal.x / PCell), 0, w - 1), gy = Mathf.Clamp((int)(goal.y / PCell), 0, h - 1);
            for (int dy = -r; dy <= r; dy++)
            for (int dx = -r; dx <= r; dx++)
            {
                int x = gx + dx, y = gy + dy;
                if (x < 0 || y < 0 || x >= w || y >= h || !free[y * w + x]) continue;
                if (Vector2.Distance(new Vector2((x + 0.5f) * PCell, (y + 0.5f) * PCell), goal) > Mathf.Max(near, PCell)) continue;
                dist[y * w + x] = 0;
                queue.Enqueue(y * w + x);
            }
            if (queue.Count == 0) { dist[gy * w + gx] = 0; queue.Enqueue(gy * w + gx); }
            while (queue.Count > 0)
            {
                int i = queue.Dequeue(), x = i % w, y = i / w;
                foreach (int j in new[] { x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, y > 0 ? i - w : -1, y < h - 1 ? i + w : -1 })
                {
                    if (j < 0 || !free[j] || dist[j] >= 0) continue;
                    dist[j] = dist[i] + 1;
                    queue.Enqueue(j);
                }
            }
            float t = 0f, stuck = 0f;
            Vector2 anchor = _scene.BotHere;
            while (true)
            {
                if (_areaId != area || _scene == null) { _input.BotMove = null; yield break; }   // 지역이 바뀌었다(출구)
                if (Busy) { _input.BotMove = null; yield return null; continue; }
                if (_scene.InCombat) { _input.BotMove = null; yield return PFightNearby(); if (_playFail != null) yield break; continue; }
                Vector2 here = _scene.BotHere;
                if (Vector2.Distance(here, goal) <= near) { _input.BotMove = null; yield break; }
                int cx = Mathf.Clamp((int)(here.x / PCell), 0, w - 1), cy = Mathf.Clamp((int)(here.y / PCell), 0, h - 1);
                if (dist[cy * w + cx] < 0)
                {
                    int best = -1, bd = int.MaxValue;
                    for (int dy = -5; dy <= 5; dy++)
                    for (int dx = -5; dx <= 5; dx++)
                    {
                        int x = cx + dx, y = cy + dy;
                        if (x < 0 || y < 0 || x >= w || y >= h || dist[y * w + x] < 0) continue;
                        if (Mathf.Abs(dx) + Mathf.Abs(dy) < bd) { bd = Mathf.Abs(dx) + Mathf.Abs(dy); best = y * w + x; }
                    }
                    if (best < 0) { _input.BotMove = null; PFail($"{what}: 길을 찾지 못했다 ({here.x:0},{here.y:0})"); yield break; }
                    cx = best % w; cy = best / w;
                }
                int tx = cx, ty = cy;
                for (int s = 0; s < 4; s++)
                {
                    int cur = dist[ty * w + tx], nx = tx, ny = ty;
                    foreach ((int ox, int oy) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                    {
                        int x = tx + ox, y = ty + oy;
                        if (x < 0 || y < 0 || x >= w || y >= h) continue;
                        int v = dist[y * w + x];
                        if (v >= 0 && v < cur) { cur = v; nx = x; ny = y; }
                    }
                    tx = nx; ty = ny;
                }
                Vector2 to = (dist[ty * w + tx] == 0 ? goal : new Vector2((tx + 0.5f) * PCell, (ty + 0.5f) * PCell)) - here;
                _input.BotMove = to.sqrMagnitude > 1f ? to.normalized : Vector2.zero;
                t += Time.deltaTime;
                if (Vector2.Distance(here, anchor) > 24f) { anchor = here; stuck = 0f; }
                else if ((stuck += Time.deltaTime) > 3f)
                {
                    _input.BotMove = null;
                    PFail($"{what}: 걸렸다 ({here.x:0},{here.y:0}), 목표까지 {Vector2.Distance(here, goal):0}");
                    yield return PShot("걸림");
                    yield break;
                }
                if (t > limit) { _input.BotMove = null; PFail($"{what}: 너무 오래 걸린다({limit:0}초)"); yield break; }
                yield return null;
            }
        }

        private IEnumerator PWalkSpawn(string spawn, string what)
        {
            if (_playFail != null) yield break;
            float t0 = Time.time;
            yield return PWalk(_scene.Data.Spawn(spawn), 48f, what, 400f);
            if (_playFail == null) PLog($"걸어서 닿았다: {what}({spawn}), 게임 시간 {Time.time - t0:0}초");
        }

        private IEnumerator PExit(string to)
        {
            if (_playFail != null) yield break;
            ExitData exit = null;
            foreach (ExitData e in _scene.Data.exits) if (e.to == to && World.Check(e.@if)) { exit = e; break; }
            if (exit == null) { PFail($"{_areaId} 에서 {to} 로 가는 열린 출구가 없다"); yield break; }
            string from = _areaId;
            yield return PWalk(exit.rect.ToRect().center, 4f, $"{to} 출구", 300f);
            float wait = 0f;
            while (_areaId == from && (wait += Time.deltaTime) < 4f)
            {
                _input.BotMove = (exit.rect.ToRect().center - _scene.BotHere).normalized;
                yield return null;
            }
            _input.BotMove = null;
            if (_areaId == from) { PFail($"{to} 출구 앞까지 갔지만 들어가지지 않는다"); yield break; }
            while (_transition) yield return null;
            yield return new WaitForSeconds(0.6f);
            PLog($"들어갔다: {from} → {_areaId}");
        }

        // ─── 말 걸기 ───

        private IEnumerator PTalk(string id, params string[] choices)
        {
            if (_playFail != null) yield break;
            ActorData a = PActor(id);
            if (a == null) { PFail($"{_areaId} 에 {id} 가 없다(조건이 맞지 않는다)"); yield break; }
            // 사람에게는 124 까지만 다가간다(손 닿는 거리 136 안): 90 까지 걸어 들어가면 대화 장면에서 주인공이 상대 몸을 60~75% 가렸다
            // (3차 검토 collision-14). 계단·식탁·교본 같은 물건은 90 그대로.
            float near = string.IsNullOrEmpty(a.prop) && !string.IsNullOrEmpty(a.sprite) ? 124f : 90f;
            yield return PWalk(new Vector2(a.x, a.y), near, id);
            if (_playFail != null) yield break;
            Interact(a);
            if (!_dialogue.IsOpen && !_book.IsOpen && !_bench.IsOpen) { PFail($"{id}: 말을 걸어도 아무 대사가 없다"); yield break; }
            var picks = new Queue<string>(choices);
            float t = 0f;
            bool shot = false;
            while (Busy && (t += Time.unscaledDeltaTime) < 40f)
            {
                yield return new WaitForSecondsRealtime(0.12f);
                if (_menu.IsOpen) break;           // 맺음 화면이 떴다(서막의 끝)
                if (_dialogue.IsOpen)
                {
                    if (!shot && _dialogue.BotLine.Length > 0) { shot = true; yield return PShot("대화_" + id); }
                    List<string> opts = _dialogue.BotChoices;
                    if (opts != null)
                    {
                        string want = picks.Count > 0 ? picks.Dequeue() : null;
                        int k = want == null ? 0 : opts.FindIndex(o => o.StartsWith(want));
                        if (k < 0) { PFail($"{id}: 선택지 \"{want}\" 가 없다 ({string.Join(" / ", opts)})"); _dialogue.Hide(); yield break; }
                        PLog($"{id}: 고름 \"{opts[k]}\"");
                        _dialogue.BotPick(k);
                    }
                    else _dialogue.BotNext();
                }
                else if (_book.IsOpen) _book.BotNext();
                else if (_journalUi.IsOpen) { yield return PShot("수첩_" + id); _journalUi.Hide(); }   // 대화 끝에 열린 수첩(첫 식탁)
                else if (_bench.IsOpen) yield break;          // 실습대는 PBench 가 맡는다
            }
            if (Busy && !_bench.IsOpen && !_menu.IsOpen) { PFail($"{id}: 대화가 끝나지 않는다"); yield break; }
            while (_transition) yield return null;
            PLog($"말했다: {id}");
        }

        private IEnumerator PBench()
        {
            if (_playFail != null) yield break;
            yield return PTalk("workbench");
            if (!_bench.IsOpen) { PFail("실습대가 열리지 않는다"); yield break; }
            // 먼저 틀린 구성 하나(공급 9·배출 0: 막혀 터진다), 그다음 마른 화로에서 안정된 구성.
            _bench.BotTry(9, 0);
            while (_bench.BotRunning) yield return null;
            PLog("실습대: 공급 9·배출 0 → " + _bench.BotResult.Replace("\n", " "));
            yield return PShot("실습대_실패");
            int s = 0, v = 0;
            for (int supply = 1; supply <= 10 && s == 0; supply++)
            for (int vent = 0; vent <= 3; vent++)
                if (SpellSim.Ignite(supply, vent, SpellEnv.Dry).Outcome == SpellOutcome.Stable) { s = supply; v = vent; break; }
            _bench.BotTry(s, v);
            while (_bench.BotRunning) yield return null;
            PLog($"실습대: 공급 {s}·배출 {v} → " + _bench.BotResult.Replace("\n", " "));
            yield return PShot("실습대_성공");
            _bench.BotClose();
            yield return new WaitForSeconds(0.3f);
            if (!World.Has("knows_ignite")) PFail("실습대에서 점화를 배우지 못했다");
        }

        // ─── 불 ───

        private IEnumerator PIgnite(string id, bool walkFar = false)
        {
            if (_playFail != null) yield break;
            ActorData a = PActor(id);
            if (a == null) { PFail($"{_areaId} 에 불 붙일 {id} 가 없다"); yield break; }
            yield return PWalk(new Vector2(a.x, a.y), 120f, id, walkFar ? 400f : 240f);
            if (_playFail != null) yield break;
            // 그 자리의 환경에서 붙는 구성으로 맞춘다(수첩 수련 면에서 고르는 것과 같다).
            SpellEnv env = _scene.BotEnv(a);
            for (int supply = 1; supply <= 10; supply++)
            for (int vent = 0; vent <= 3; vent++)
                if (SpellSim.Ignite(supply, vent, env).Outcome == SpellOutcome.Stable) { Stats.Supply = supply; Stats.Vent = vent; supply = 99; break; }
            for (int tries = 0; tries < 6 && !World.Has("lit_" + id); tries++)
            {
                if (Stats.Mana < SpellSim.ManaCost(Stats.Supply)) { yield return new WaitForSeconds(2f); continue; }
                while (Busy || _scene.Player.State != FighterStateKind.Idle) yield return null;
                _scene.BotIgnite(id);
                yield return new WaitForSeconds(0.4f);
            }
            if (!World.Has("lit_" + id)) { PFail($"{id}: 불이 붙지 않는다({env}, 공급 {Stats.Supply}·배출 {Stats.Vent})"); yield break; }
            PLog($"불을 붙였다: {id} ({env}, 공급 {Stats.Supply}·배출 {Stats.Vent})");
            while (Busy || _transition) yield return null;
        }
    }
}
