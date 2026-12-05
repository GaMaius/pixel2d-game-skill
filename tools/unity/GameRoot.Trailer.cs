using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 트레일러 장면 녹화: -arcanaTrailer &lt;폴더&gt; [-arcanaShots 이름,이름] 로 띄우면 정해 둔 장면을 차례로 찍고 끝낸다.
    /// 장면마다 세계의 사실을 처음부터 놓고 그 지역의 들머리(또는 싸움 자리 곁)에 선 뒤 한 가지를 한다
    /// (걷기·불 붙이기·싸움·말·수첩) — 자동 진행(GameRoot.Autoplay)의 걷기·싸움·불 도우미를 그대로 쓴다.
    /// 녹화: Time.captureFramerate = 30. 한 프레임에 게임 시간이 1/30초씩 흐르므로 찍는 데 실제 시간이 얼마나 걸려도 영상은 제 속도다.
    /// 프레임마다 JPG(&lt;폴더&gt;/&lt;장면&gt;/00000.jpg …). 낸 소리와 환경음의 겹은 프레임 번호와 함께 cues.txt 에 적는다 —
    /// tools/trailer/make_trailer.py 가 같은 때에 게임의 소리를 겹쳐 소리 길을 만든다.
    /// 장면은 기계가 미리 정한 대로 움직인 것이다(사람의 플레이가 아니다).
    /// </summary>
    public partial class GameRoot
    {
        private const int TrailerFps = 30;
        private string _trailerDir;
        private string[] _trailerOnly;
        private string _trailerRoutes;          // 길의 꺾은선(tools/world/out/<지역>_route.json)이 있는 폴더
        private bool _recOn;
        private int _recFrame;
        private string _recDir;
        private readonly StringBuilder _recCues = new StringBuilder();

        private void TrailerArgs(string[] args)
        {
            int i = Array.IndexOf(args, "-arcanaTrailer");
            if (i < 0 || i + 1 >= args.Length) return;
            _trailerDir = args[i + 1];
            int only = Array.IndexOf(args, "-arcanaShots");
            if (only >= 0 && only + 1 < args.Length) _trailerOnly = args[only + 1].Split(',');
            int routes = Array.IndexOf(args, "-arcanaRoutes");
            if (routes >= 0 && routes + 1 < args.Length) _trailerRoutes = args[routes + 1];
        }

        private struct TrailerShot
        {
            public string Name, Area, Spawn, Facts;
            public float Seconds;
            public Func<IEnumerator> Act;
        }

        private IEnumerator TrailerRun()
        {
            Directory.CreateDirectory(_trailerDir);
            _playDir = _trailerDir;                       // 도우미(PWalk·PIgnite)의 기록과 실패 사진이 여기로
            _playStart = Time.time;
            Time.captureFramerate = TrailerFps;
            Sfx.Played = (clip, vol, pitch) =>
            {
                if (_recOn) _recCues.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0}\tplay\t{1}\t{2:0.###}\t{3:0.###}", _recFrame, clip, vol, pitch));
            };
            Sfx.LoopsSet = targets => { if (_recOn) _recCues.AppendLine($"{_recFrame}\tloops\t{Loops(targets)}"); };
            StartCoroutine(RecordFrames());
            Hud.NoticesMuted = true;
            yield return null;

            const string m2 = "intro=1;slept=1";
            const string m3 = "intro=1;slept=1;returning=1;knows_ignite=1;door_open=1;eater_done=1;eater_dead=1;first_light=1;mare_saw=1;" +
                              "slice_done=1;clock_on=1;reason=1;reached_mulmok=1;heard_coach=1;has_map=1;read_primer=1";
            const string been = ";been_mulmok_road_1=1;been_mulmok_road_2=1;been_mulmok_road_3=1;been_mulmok=1;been_river_bank=1;" +
                                "been_solje_road_1=1;been_solje_road_2=1;been_solje=1;found_bank=1";
            var shots = new List<TrailerShot>
            {
                Shot("01_village", "basin", "cp_village", m2, 9f, () => TWalkTo("cp_road")),
                Shot("02_lamps", "basin", "cp_lamps", m2 + ";knows_ignite=1", 8f, () => TWalkTo("cp_dark")),
                Shot("03_bench", "ruin_lab", "start", m2 + ";knows_ignite=0;read_primer=1;door_open=0", 12f, TBench),
                Shot("04_lab_fire", "ruin_lab", "start", m2 + ";knows_ignite=1;read_primer=1", 8f, () => PIgnite("lab_door1")),
                Shot("05_eater", "ruin_greenhouse", "start", m2 + ";knows_ignite=1;door_open=1;read_primer=1", 13f, () => TFight(0)),
                // 확인용: 자세가 거의 깎인 재먹이 — 첫 칼에 무너지는 순간(번쩍임·흔들림·자세 띠 깜빡임)을 본다. 트레일러 편집에는 쓰지 않는다.
                Shot("05b_poise_break", "ruin_greenhouse", "start", m2 + ";knows_ignite=1;door_open=1;read_primer=1", 6f, () => { _scene.BotWeakenPoise(0.08f); return TFight(0); }),
                // 확인용: 들머리에 선 채 서쪽 화로에 불이 들면 재먹이가 처음 먹을 불을 고르며 손끝의 불 쪽으로 한 번 돌아본다(끌림 — cues.txt 의 mark).
                // 불은 녹화가 시작된 뒤에 든다(자리 잡는 프레임 동안 고르면 녹화에 남지 않는다).
                Shot("05c_drawn", "ruin_greenhouse", "start", m2 + ";knows_ignite=1;door_open=1;read_primer=1", 7f, () => TLightLater("gh_w")),
                Shot("06_road", "mulmok_road_1", "cp_r1", m3 + ";day=3;period=0", 9f, () => TWalkRoute()),
                Shot("07_rats", "mulmok_road_1", "cp_r1", m3 + ";day=3;period=1", 10f, () => TFight(0)),
                Shot("08_rain", "mulmok_road_2", "cp_r2", m3 + ";day=8;period=1", 8f, () => TWalkRoute()),
                Shot("09_market", "mulmok", "start", m3 + ";day=5;period=1", 10f, () => TWalkTo("cp_mulmok")),
                Shot("10_talk", "mulmok", "cp_mulmok", m3 + ";day=5;period=1;saw_scale_cart=1", 10f, () => TTalk("oban", 2.6f)),
                Shot("11_bank", "river_bank", "cp_bank_s", m3 + been + ";day=6;period=1", 10f, () => TWalkRoute()),
                Shot("12_wolves", "solje_road_2", "cp_s2", m3 + ";threat_sign=1;threat_near=1;danu_joined=1;day=7;period=2", 15f, () => TFight(0)),
                Shot("13_solje", "solje", "start", m3 + ";day=7;period=1", 8f, () => TWalkTo("cp_solje")),
                Shot("14_camp", "mulmok_road_2", "cp_r2_camp", m3 + ";danu_joined=1;day=6;period=3", 28f, TCamp),
                Shot("15_journal", "river_bank", "cp_bank_s", m3 + been + ";day=6;period=1", 6f, TJournal),
            };
            shots.AddRange(StoryShots(m2, m3));
            foreach (TrailerShot s in shots)
            {
                if (_trailerOnly != null && Array.IndexOf(_trailerOnly, s.Name) < 0) continue;
                yield return TrailerShotRun(s);
            }
            Time.captureFramerate = 0;
            Sfx.Played = null;
            Sfx.LoopsSet = null;
            File.WriteAllText(Path.Combine(_trailerDir, "done.txt"), "OK\n");
            Application.Quit();
        }

        private static TrailerShot Shot(string name, string area, string spawn, string facts, float seconds, Func<IEnumerator> act) =>
            new TrailerShot { Name = name, Area = area, Spawn = spawn, Facts = facts, Seconds = seconds, Act = act };

        private static string Loops(Dictionary<string, float> targets)
        {
            var parts = new List<string>();
            foreach (KeyValuePair<string, float> kv in targets)
                if (kv.Value > 0f) parts.Add(string.Format(CultureInfo.InvariantCulture, "{0}={1:0.###}", kv.Key, kv.Value));
            return string.Join(",", parts);
        }

        private IEnumerator TrailerShotRun(TrailerShot s)
        {
            if (!_areas.ContainsKey(s.Area)) { PLog($"트레일러: {s.Name} — 지역 {s.Area} 이 없다"); yield break; }
            _input.BotMove = null; _input.BotAim = null; _input.BotGuardHeld = false;
            _dialogue.Hide(); _book.Hide(); _bench.Hide(); _journalUi.Hide();
            Hud.Notice("", 0.01f);                   // 앞 장면(또는 시작 화면)의 알림을 지운다
            _playFail = null;
            World.Clear();
            World.Apply("coins=12;" + s.Facts);
            Player.Reset(Vector2.zero);
            Stats.Mana = Stats.MaxMana;
            ApplyPerks();
            EnterArea(s.Area, s.Spawn, false);
            for (int i = 0; i < 24; i++) yield return null;      // 빛깔·환경음이 자리 잡게(녹화하지 않는다)

            _recDir = Path.Combine(_trailerDir, s.Name);
            if (Directory.Exists(_recDir)) Directory.Delete(_recDir, true);
            Directory.CreateDirectory(_recDir);
            _recFrame = 0;
            _recCues.Clear();
            _recCues.AppendLine($"0\tshot\t{s.Name}\t{s.Area}\t{TrailerFps}");
            _recCues.AppendLine($"0\tloops\t{Loops(Sfx.LoopTargets)}");
            _recOn = true;
            float until = Time.time + s.Seconds;
            Coroutine act = StartCoroutine(s.Act());
            while (Time.time < until) yield return null;
            if (act != null) StopCoroutine(act);    // 곧바로 끝난 몸짓(할 것이 없었다)은 null 이다
            _recOn = false;
            yield return null;                                       // 마지막 프레임이 써지게
            _input.BotMove = null; _input.BotAim = null; _input.BotGuardHeld = false;
            File.WriteAllText(Path.Combine(_recDir, "cues.txt"), _recCues.ToString());
            PLog($"트레일러: {s.Name} {_recFrame}프레임{(_playFail != null ? " (도우미 실패: " + _playFail + ")" : "")}");
        }

        /// <summary>프레임이 다 그려진 뒤 화면을 JPG 로(녹화 중일 때만).</summary>
        private IEnumerator RecordFrames()
        {
            var end = new WaitForEndOfFrame();
            while (_trailerDir != null)
            {
                yield return end;
                if (!_recOn) continue;
                Texture2D tex = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(_recDir, $"{_recFrame:00000}.jpg"), tex.EncodeToJPG(92));
                Destroy(tex);
                _recFrame++;
            }
        }

        // ─── 장면의 몸짓 ───

        /// <summary>길 구간의 꺾은선을 따라 앞으로 걷는다(목표로 곧장 걸으면 길을 벗어나 풀밭을 가로질렀다). 서 있는 자리에서 가장 가까운 점부터.</summary>
        private IEnumerator TWalkRoute()
        {
            List<Vector2> pts = RoutePoints(_areaId);
            if (pts == null || pts.Count == 0) yield break;
            Vector2 here = _scene.BotHere;
            int i = 0;
            for (int k = 1; k < pts.Count; k++) if (Vector2.Distance(pts[k], here) < Vector2.Distance(pts[i], here)) i = k;
            while (i < pts.Count)
            {
                if (_scene.InCombat) { _input.BotMove = null; yield return PFightNearby(); continue; }
                Vector2 to = pts[i] - _scene.BotHere;
                if (to.magnitude < 56f) { i++; continue; }
                _input.BotMove = to.normalized;
                yield return null;
            }
            _input.BotMove = null;
        }

        /// <summary>그 지역의 길 꺾은선(데이터 좌표). 파일이 없으면 null.</summary>
        private List<Vector2> RoutePoints(string area)
        {
            if (_trailerRoutes == null) return null;
            string path = Path.Combine(_trailerRoutes, area + "_route.json");
            if (!File.Exists(path)) return null;
            string json = File.ReadAllText(path);
            int at = json.IndexOf("\"route\"", StringComparison.Ordinal);
            if (at < 0) return null;
            var nums = new List<float>();
            foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(json.Substring(at), @"-?\d+(\.\d+)?"))
                nums.Add(float.Parse(m.Value, CultureInfo.InvariantCulture));
            var pts = new List<Vector2>();
            for (int k = 0; k + 1 < nums.Count; k += 2) pts.Add(new Vector2(nums[k], nums[k + 1]));
            return pts;
        }

        private IEnumerator TWalkTo(string spawn)
        {
            yield return PWalk(_scene.Data.Spawn(spawn), 48f, spawn, 600f);
        }

        /// <summary>그 지역의 n 번째 들짐승(조건이 맞는 것) 곁, 들머리 쪽으로 몇 걸음 떨어진 데에 서서 싸운다. 동료가 있으면 함께 옮긴다.</summary>
        private IEnumerator TFight(int n)
        {
            var live = new List<EnemySpawnData>();
            foreach (EnemySpawnData e in _scene.Data.enemies) if (World.Check(e.@if)) live.Add(e);
            if (live.Count <= n) yield break;
            var foe = new Vector2(live[n].x, live[n].y);
            Vector2 from = _scene.BotHere;
            Vector2 stand = FreeNear(foe, from, 420f);
            _scene.BotPlaceAt(stand);
            yield return null;
            float t = 0f;
            while ((t += Time.deltaTime) < 60f)
            {
                if (_scene.InCombat) { yield return PFightNearby(); continue; }
                Vector2 to = foe - _scene.BotHere;
                if (to.magnitude < 60f) break;
                _input.BotMove = to.normalized;
                yield return null;
            }
            _input.BotMove = null;
        }

        /// <summary>목표에서 dist 쯤 떨어진, 설 수 있는 칸 가운데 from 쪽에 가장 가까운 것(데이터 좌표).</summary>
        private Vector2 FreeNear(Vector2 target, Vector2 from, float dist)
        {
            bool[] free = _scene.StandGrid(PCell, out int w, out int h);
            Vector2 best = target;
            float bestScore = float.MaxValue;
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                if (!free[y * w + x]) continue;
                var p = new Vector2((x + 0.5f) * PCell, (y + 0.5f) * PCell);
                float d = Vector2.Distance(p, target);
                if (d < dist - 60f || d > dist + 60f) continue;
                float score = Vector2.Distance(p, from);
                if (score < bestScore) { bestScore = score; best = p; }
            }
            return best;
        }

        /// <summary>말을 건다: 줄마다 perLine 초(게임 시간) 머문다. 고르기가 나오면 첫째(또는 picks 의 것)를 고른다.</summary>
        private IEnumerator TTalk(string id, float perLine, params string[] picks)
        {
            ActorData a = PActor(id);
            if (a == null) yield break;
            float near = string.IsNullOrEmpty(a.prop) && !string.IsNullOrEmpty(a.sprite) ? 124f : 90f;
            yield return PWalk(new Vector2(a.x, a.y), near, id, 120f);
            if (_playFail != null) yield break;
            _input.BotMove = null;
            Interact(a);
            var q = new Queue<string>(picks);
            while (Busy)
            {
                yield return new WaitForSeconds(perLine);
                if (_dialogue.IsOpen)
                {
                    List<string> opts = _dialogue.BotChoices;
                    if (opts == null) { _dialogue.BotNext(); continue; }
                    string want = q.Count > 0 ? q.Dequeue() : null;
                    int k = want == null ? 0 : Mathf.Max(0, opts.FindIndex(o => o.StartsWith(want)));
                    _dialogue.BotPick(k);
                }
                else if (_journalUi.IsOpen) _journalUi.Hide();
                else if (_book.IsOpen) _book.BotNext();
                else break;
            }
        }

        /// <summary>실습대: 막혀 터지는 구성 하나, 그다음 마른 화로에서 안정된 구성.</summary>
        private IEnumerator TBench()
        {
            ActorData a = PActor("workbench");
            if (a == null) yield break;
            yield return PWalk(new Vector2(a.x, a.y), 90f, "workbench", 120f);
            _input.BotMove = null;
            Interact(a);
            float t = 0f;
            while (!_bench.IsOpen && (t += Time.deltaTime) < 6f)
            {
                yield return new WaitForSeconds(1.2f);
                if (_dialogue.IsOpen) { if (_dialogue.BotChoices != null) _dialogue.BotPick(0); else _dialogue.BotNext(); }
                else if (_book.IsOpen) _book.BotNext();
            }
            if (!_bench.IsOpen) yield break;
            yield return new WaitForSeconds(0.8f);
            _bench.BotTry(9, 0);
            while (_bench.BotRunning) yield return null;
            yield return new WaitForSeconds(1.2f);
            _bench.BotTry(4, 1);
            while (_bench.BotRunning) yield return null;
        }

        /// <summary>밤의 야영지: 불을 붙이고, 불가에 와 앉는 피라에게 말을 건다.</summary>
        private IEnumerator TCamp()
        {
            yield return PIgnite("r2_camp");
            yield return new WaitForSeconds(0.6f);
            ReloadArea();                            // 불이 붙자 불가에 앉는 피라가 선다(조건이 바뀐 사람은 지역을 다시 지어야 세워진다)
            yield return new WaitForSeconds(1.0f);
            if (PActor("r2_pira_camp") != null) yield return TTalk("r2_pira_camp", 2.4f);
            yield return new WaitForSeconds(0.6f);
            yield return TTalk("r2_camp", 2.4f, "단우와 검");     // 불가의 고르기와 단우의 검 이야기
        }

        private IEnumerator TJournal()
        {
            yield return new WaitForSeconds(0.6f);
            OpenJournal(0);
        }

        /// <summary>
        /// 이야기 영상(tools/trailer/make_story.py)의 장면: 사람의 말과 이야기의 고비. 트레일러 장면 뒤에 찍는다(-arcanaShots 로 골라 찍을 수 있다).
        /// </summary>
        private IEnumerable<TrailerShot> StoryShots(string m2, string m3)
        {
            const string back = ";returning=1;knows_ignite=1;door_open=1;eater_done=1;eater_dead=1;read_primer=1";
            yield return Shot("s01_hanel", "basin", "cp_village", m2, 26f, () => TTalk("hanel_day", 2.8f));
            yield return Shot("s02_first_light", "basin", "cp_village", m2 + back, 30f, TFirstLight);
            yield return Shot("s03_table", "inn", "start", m2 + back + ";first_light=1;mare_saw=1;reason=1", 16f, () => TTalk("table", 2.8f));
            yield return Shot("s04_gon", "basin", "cp_mill", m3 + ";day=3;period=1", 22f, () => TTalk("gon_loan", 2.8f));
            yield return Shot("s05_lamp", "mulmok_road_1", "cp_r1_rest", m3 + ";day=3;period=2", 14f, () => PIgnite("rl1c"));
            yield return Shot("s06_chief", "mulmok", "cp_mulmok", m3 + ";heard_oil_money=1;reported=1;road_relit=1;day=5;period=1", 30f,
                () => TTalk("chief", 2.8f, "길이 어두워서"));
            yield return Shot("s07_danu", "inn", "start", m3 + ";zone_grew=1;threat_sign=1;day=4;period=2", 20f, () => TTalk("danu_inn2", 2.8f, "같이 간다"));
            yield return Shot("s08_edge", "dark_edge", "start", m3 + ";zone_grew=1;day=4;period=1", 18f, TEdge);
            yield return Shot("s09_mother", "dark_edge", "cp_den", m3 + ";zone_grew=1;day=4;period=1", 20f, () => TFight(2));
            yield return Shot("s10_gate", "dark_edge", "cp_main_gate", m3 + ";zone_grew=1;day=4;period=1;weather=0", 32f, TGate);
            yield return Shot("s11_archive", "main_archive", "start", m3 + ";zone_grew=1;main_gate_open=1;day=4;period=1", 34f, TArchive);
            // 확인용: 조건이 끝난 사람이 걸어서 물러나는 모습(걷기 8장). 이야기 영상에는 쓰지 않는다.
            yield return Shot("s12_leave", "basin", "cp_village", m2 + back + ";first_light=1", 8f, () => TLeave("mare_saw=1", "mare_light"));
            yield return Shot("s12b_leave", "basin", "cp_village", m2, 9f, () => TLeave("returning=1", "rio_day"));
        }

        /// <summary>녹화 기록(cues.txt)에 이 프레임의 일을 적는다. 화면에 글이 없는 규칙(재먹이의 끌림 등)을 녹화에서 찾으려고.</summary>
        public void Mark(string what)
        {
            if (_recOn) _recCues.AppendLine($"{_recFrame}\tmark\t{what}");
        }

        /// <summary>제자리에 선 채 1초 뒤 불 하나를 사실로 붙인다(걸어가 붙이면 손끝의 불이 화로 곁에 가 버린다).</summary>
        private IEnumerator TLightLater(string id)
        {
            yield return new WaitForSeconds(1f);
            World.Set("lit_" + id, 1);
            yield return new WaitForSeconds(5f);
        }

        /// <summary>near 곁에 서서 잠깐 본 뒤, 사실 하나를 얹고 장면을 제자리에서 다시 짓는다(빠진 사람이 가까운 문으로 걸어 나간다).</summary>
        private IEnumerator TLeave(string fact, string near)
        {
            ActorData a = PActor(near);
            if (a != null) _scene.BotPlaceAt(FreeNear(new Vector2(a.x, a.y), _scene.BotHere, 220f));
            yield return new WaitForSeconds(1.5f);
            World.Apply(fact);
            ReloadArea();
            yield return new WaitForSeconds(5f);
        }

        private IEnumerator TFirstLight()
        {
            yield return TTalk("mare_night", 2.6f);
            yield return PIgnite("door_lamp", true);
        }

        private IEnumerator TEdge()
        {
            yield return PIgnite("de_edge_lamp");
            yield return TWalkTo("cp_dark_edge");
        }

        private IEnumerator TGate()
        {
            yield return PIgnite("mg1");
            yield return PIgnite("mg2");
            yield return PIgnite("mg3");
        }

        private IEnumerator TArchive()
        {
            yield return TTalk("exam_book", 2.8f);
            yield return TTalk("order_62", 2.8f);
        }
    }
}
