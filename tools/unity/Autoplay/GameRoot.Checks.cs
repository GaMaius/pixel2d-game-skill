using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Arcana.Combat;
using Arcana.Magic;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>확인용 실행: 실제 충돌 속을 스스로 걷기(-arcanaWalk), 모든 지역 화면 찍기(-arcanaTour).</summary>
    public partial class GameRoot
    {
        // --- 확인용 자동 걷기 ---
        private string _walkDir, _walkGoal = "cp_yard", _walkFrom;

        private int[] _walkDist;

        private int _walkW, _walkH, _walkShots;

        private float _walkTime, _walkStuck, _walkLength, _walkNextShot;

        private Vector2 _walkLast, _walkAnchor;

        private const int WalkCell = 16;

        private void WalkStep()
        {
            if (_scene == null || Busy) return;
            // "exit:<지역>" 을 목표로 주면 그 지역으로 가는 문으로 걸어 들어가 본다. 지역이 바뀌면 성공이다.
            if (_walkFrom != null && _areaId != _walkFrom) { WalkDone($"들어갔다: {_walkFrom} → {_areaId}, {_walkTime:0.0}초(게임 시간)"); return; }
            Vector2 here = Player.Pos * _scene.Data.scale;
            if (_walkDist == null)
            {
                // 목표에서 번져 나가며 칸마다 "목표까지 몇 칸"을 적어 둔다.
                bool[] free = _scene.StandGrid(WalkCell, out _walkW, out _walkH);
                Vector2 goal = _scene.Data.Spawn(_walkGoal);
                if (_walkGoal.StartsWith("exit:"))
                {
                    _walkFrom = _areaId;
                    foreach (ExitData e in _scene.Data.exits)
                        if (e.to == _walkGoal.Substring(5)) goal = e.rect.ToRect().center;
                }
                _walkDist = new int[free.Length];
                for (int i = 0; i < free.Length; i++) _walkDist[i] = -1;
                int g = (int)(goal.y / WalkCell) * _walkW + (int)(goal.x / WalkCell);
                var queue = new Queue<int>();
                _walkDist[g] = 0;
                queue.Enqueue(g);
                while (queue.Count > 0)
                {
                    int i = queue.Dequeue(), x = i % _walkW, y = i / _walkW;
                    foreach (int j in new[] { x > 0 ? i - 1 : -1, x < _walkW - 1 ? i + 1 : -1, y > 0 ? i - _walkW : -1, y < _walkH - 1 ? i + _walkW : -1 })
                    {
                        if (j < 0 || !free[j] || _walkDist[j] >= 0) continue;
                        _walkDist[j] = _walkDist[i] + 1;
                        queue.Enqueue(j);
                    }
                }
                _walkLast = _walkAnchor = here;
                Time.timeScale = 6f;
            }
            _walkTime += Time.deltaTime;
            _walkLength += Vector2.Distance(here, _walkLast);
            _walkLast = here;
            int cx = Mathf.Clamp((int)(here.x / WalkCell), 0, _walkW - 1), cy = Mathf.Clamp((int)(here.y / WalkCell), 0, _walkH - 1);
            int d = _walkDist[cy * _walkW + cx];
            if (d >= 0 && d <= 2 && _walkFrom == null) { WalkDone($"닿았다: {_walkGoal} 까지 {_walkTime:0.0}초(게임 시간), 걸은 길이 {_walkLength:0}픽셀"); return; }
            if (d >= 0 && d <= 1 && _walkFrom != null && _walkTime > 1f && (_walkStuck += Time.deltaTime) > 1.5f)
            { WalkDone($"문 앞까지 갔지만 들어가지지 않는다: {_walkGoal} ({here.x:0}, {here.y:0})"); return; }
            if (d < 0)
            {
                // 길 밖으로 밀려났다: 가장 가까운 길 위의 칸을 찾는다.
                int best = -1, bestD = int.MaxValue;
                for (int dy = -4; dy <= 4; dy++)
                for (int dx = -4; dx <= 4; dx++)
                {
                    int x = cx + dx, y = cy + dy;
                    if (x < 0 || y < 0 || x >= _walkW || y >= _walkH) continue;
                    int v = _walkDist[y * _walkW + x];
                    if (v >= 0 && Mathf.Abs(dx) + Mathf.Abs(dy) < bestD) { bestD = Mathf.Abs(dx) + Mathf.Abs(dy); best = y * _walkW + x; }
                }
                if (best < 0) { WalkDone($"길이 없다: ({here.x:0}, {here.y:0}) 에서 {_walkGoal} 로 가는 길을 찾지 못했다"); return; }
                cx = best % _walkW;
                cy = best / _walkW;
            }
            // 몇 칸 앞을 보고 걷는다(칸마다 꺾으면 비틀거린다).
            int tx = cx, ty = cy;
            for (int step = 0; step < 4; step++)
            {
                int cur = _walkDist[ty * _walkW + tx], nx = tx, ny = ty;
                foreach ((int ox, int oy) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                {
                    int x = tx + ox, y = ty + oy;
                    if (x < 0 || y < 0 || x >= _walkW || y >= _walkH) continue;
                    int v = _walkDist[y * _walkW + x];
                    if (v >= 0 && v < cur) { cur = v; nx = x; ny = y; }
                }
                tx = nx;
                ty = ny;
            }
            Vector2 to = new Vector2((tx + 0.5f) * WalkCell, (ty + 0.5f) * WalkCell) - here;
            _input.BotMove = to.sqrMagnitude > 1f ? to.normalized : Vector2.zero;
            // 2초 동안 제자리면 걸린 것이다.
            if (Vector2.Distance(here, _walkAnchor) > 24f) { _walkAnchor = here; _walkStuck = 0f; }
            else if ((_walkStuck += Time.deltaTime) > 2f) { WalkDone($"걸렸다: ({here.x:0}, {here.y:0}) 에서 2초 동안 나아가지 못했다. {_walkTime:0.0}초째"); return; }
            if (_walkTime > 600f) { WalkDone("너무 오래 걸린다(게임 시간 10분)"); return; }
            if (_walkTime >= _walkNextShot && _walkShots < 12)
            {
                _walkNextShot = _walkTime + 10f;
                ScreenCapture.CaptureScreenshot(Path.Combine(_walkDir, $"walk_{_walkShots++:00}.png"));
            }
        }

        private void WalkDone(string result)
        {
            File.WriteAllText(Path.Combine(_walkDir, "walk.txt"), result + "\n");
            Debug.Log("자동 걷기: " + result);
            _input.BotMove = null;
            _walkDir = null;
            Time.timeScale = 1f;
            Application.Quit();
        }

        private void TourStep()
        {
            _tourTimer -= Time.unscaledDeltaTime;
            // 박자 띠는 단우가 칼을 드는 동안에만 뜬다: 뜰 때까지 기다렸다가 찍는다.
            if (_tourTimer > 0f && _tourIndex >= 0 && _tourIndex < _tourOrder.Count && _tourOrder[_tourIndex] == "ui_band"
                && _scene != null && _scene.BandMidway) _tourTimer = 0f;
            if (_tourTimer > 0f || _transition) return;
            if (_tourIndex >= 0 && _tourIndex < _tourOrder.Count && _tourTimer > -100f)
            {
                ScreenCapture.CaptureScreenshot(Path.Combine(_shotDir, _tourOrder[_tourIndex] + ".png"));
                _tourTimer = -1000f;       // 저장을 한 프레임 기다린 뒤 다음 지역으로
                return;
            }
            _tourIndex++;
            if (_tourIndex >= _tourOrder.Count) { _shotDir = null; Application.Quit(); return; }
            string step = _tourOrder[_tourIndex];
            Hud.Notice("", 0.01f);
            _dialogue.Hide(); _book.Hide(); _bench.Hide(); _journalUi.Hide(); _menu.Hide();      // 화면마다 창 하나만(전에는 책·실습대·수첩이 겹쳐 찍혔다)
            if (step.StartsWith("ui_title") || step == "ui_pause" || step == "ui_settings" || step == "ui_controls" || step == "ui_ending")
            {
                EnterArea("basin", "cp_village", false);
                _menu.TourShow(step);
            }
            else if (step == "ui_book") { EnterArea("ruin_lab", "start", false); _book.Open("primer", World, () => { }); }
            else if (step == "ui_bench")
            {
                World.Apply("bench_9_0=5;bench_3_1=2;bench_4_0=4;bench_5_1=1;saw_brazier3=1;ignite_hints=1");
                _bench.Open(this, () => { });
            }
            else if (step == "ui_journal_route")
            {
                // 분지 밖의 지도 면(M3 후속): 강둑 지름길에 서서 연다. 곁길이 아랫줄에 나타나는지는 사실(found_bank)이 정한다.
                if (_areas.ContainsKey("river_bank")) EnterArea("river_bank", "cp_bank_s", false);
                OpenJournal(0);
            }
            else if (step.StartsWith("ui_journal_"))
            {
                // 수첩의 다섯 면: 실습터까지 와서 교본을 읽고 실습대를 몇 번 해 본 때의 모습으로 본다.
                World.Apply("intro=1;slept=1;has_map=1;read_primer=1;saw_report=1;saw_wall=1;saw_brazier3=1;seen_yard=1;seen_lab=1;" +
                            "saw_vista=1;saw_prints=1;talked_hanel=1;bench_9_0=5;bench_4_1=1;bench_3_1=2;got_herbs=1;coins=12");
                if (World.Get("map_x_basin") < 500) World.Set("map_x_basin", 500);
                // 여행기 면: 겪은 일이 자리보다 많을 때 맨 끝(최근)이 보이는지 본다.
                if (step == "ui_journal_3") World.Apply("held_ladder=1;reason=1;saw_hut=1;saw_oil=1;heard_gon=1;saw_camp=1;saw_rock=1;seen_road_c=1");
                EnterArea("basin", "cp_dark", false);
                OpenJournal(int.Parse(step.Substring("ui_journal_".Length)));
            }
            else if (step == "ui_talk")
            {
                EnterArea("basin", "cp_yard", false);
                foreach (ActorData a in _areas["basin"].actors) if (a.id == "danu") Interact(a);
                _dialogue.TourSkipToSpeech();
            }
            else if (step == "ui_spar")
            {
                _dialogue.Hide(); _book.Hide(); _bench.Hide();
                EnterArea("basin", "cp_yard", false);
                _scene.StartSpar("tip");
            }
            else if (step == "ui_band")
            {
                EnterArea("basin", "cp_yard", false);
                _scene.StartSpar("parry_guard");
            }
            else if (step == "ui_slash")
            {
                _dialogue.Hide(); _book.Hide(); _bench.Hide();
                Hud.SetObjective(null);
                EnterArea("basin", "cp_road", false);
                _scene.TourSlash();
            }
            else if (step.Contains("@")) EnterArea(step.Split('@')[0], step.Split('@')[1], false);
            else EnterArea(step, "start", false);
            _tourTimer = step == "ui_spar" ? 2.4f : step == "ui_band" ? 20f : step == "ui_slash" ? 0.02f : 1.5f;
        }
    }
}
