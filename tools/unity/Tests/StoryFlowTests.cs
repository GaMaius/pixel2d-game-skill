using System.Collections.Generic;
using System.IO;
using Arcana.Magic;
using Arcana.World;
using NUnit.Framework;
using UnityEngine;

namespace Arcana.Tests
{
    /// <summary>
    /// "첫 등불" 구간이 처음부터 끝까지 이어지는지를 저작 데이터 위에서 걸어 본다.
    /// 사람이 하는 일(말 걸기, 선택지 고르기, 출구로 나가기, 불 붙이기)을 차례로 흉내 내고,
    /// 그때마다 "지금 그 일을 할 수 있는가"(조건이 참인가, 출구가 열려 있는가)를 확인한다.
    /// 화면·전투·실습대의 손맛은 보지 않는다. 여기서 보는 것은 막다른 길이 없는가뿐이다.
    /// 화면 쪽(GameRoot)이 하는 일 몇 가지는 같은 규칙으로 흉내 낸다: 잠, 책, 실습대, 불 붙이기의 뒷일, 재먹이의 끝.
    /// </summary>
    public class StoryFlowTests
    {
        private Dictionary<string, AreaData> _areas;
        private WorldState _w;
        private string _here;

        [SetUp]
        public void Load()
        {
            _areas = new Dictionary<string, AreaData>();
            string dir = Path.Combine(Application.streamingAssetsPath, "data/world");
            foreach (AreaData a in DataFiles.Areas(dir)) _areas[a.id] = a;      // 덧붙이는 조각(extend)까지 합친 지역
            _w = new WorldState();
            Enter("basin");
        }

        // --- 사람이 하는 일 ---

        /// <summary>첫날 저녁에 마을 문을 막는 길목이 지금 막혀 있는가.</summary>
        private bool GateBlocked()
        {
            foreach (ZoneData z in _areas["basin"].zones)
                if (z.block && z.notice.Contains("여관") && _w.Check(z.@if)) return true;
            return false;
        }

        /// <summary>
        /// 분지의 큰길을 끝에서 끝까지 걷는다(마을 ↔ 실습터 앞마당). 지나는 구역마다 조건이 맞으면 그 일이 일어난다.
        /// 막힌 길목이 열려 있어야 한다. down 이면 실습터에서 내려오는 길이다(비가 오기 시작하는 구역을 먼저 지난다).
        /// </summary>
        private void WalkRoad(bool down)
        {
            Assert.AreEqual("basin", _here, "분지에 있어야 길을 걷는다");
            Assert.IsFalse(GateBlocked(), "마을 문이 열려 있어야 길로 나갈 수 있다");
            var zones = new List<ZoneData>(_areas["basin"].zones);
            if (down) zones.Sort((a, b) => b.refresh.CompareTo(a.refresh));
            foreach (ZoneData z in zones)
                if (!z.block && _w.Check(z.@if)) _w.Apply(z.set);
        }

        private void Enter(string id)
        {
            _here = id;
            AreaData a = _areas[id];
            _w.Apply(a.enter);
            foreach (RuleData r in a.rules) if (_w.Check(r.@if)) _w.Apply(r.set);
        }

        /// <summary>지금 있는 곳에서 to 로 가는 출구로 나간다. 열린 출구가 없으면 실패.</summary>
        private void Go(string to)
        {
            foreach (ExitData e in _areas[_here].exits)
            {
                if (e.to != to || !_w.Check(e.@if)) continue;
                _w.Apply(e.set);
                Enter(to);
                return;
            }
            Assert.Fail($"{_here} 에서 {to} 로 가는 열린 출구가 없다 (사실: {_w.ToJson()})");
        }

        private void Walk(params string[] path)
        {
            foreach (string to in path) Go(to);
        }

        private ActorData Actor(string id)
        {
            foreach (ActorData a in _areas[_here].actors)
                if (a.id == id && _w.Check(a.@if)) return a;
            Assert.Fail($"{_here} 에 지금 {id} 가 없다 (사실: {_w.ToJson()})");
            return null;
        }

        /// <summary>말을 건다(살핀다). 지금 나오는 대사를 돌려준다. 선택지를 고르려면 choice 에 그 글의 앞머리를 준다.</summary>
        private TalkData Talk(string actorId, string choice = null)
        {
            ActorData actor = Actor(actorId);
            TalkData talk = null;
            foreach (TalkData t in actor.talks) if (_w.Check(t.@if)) { talk = t; break; }
            Assert.IsNotNull(talk, $"{_here}/{actorId}: 지금 나올 대사가 없다");
            _w.Apply(talk.set);
            string open = talk.open;
            if (choice != null)
            {
                ChoiceData picked = null;
                foreach (ChoiceData c in talk.choices)
                    if (c.text.StartsWith(choice) && _w.Check(c.@if)) { picked = c; break; }
                Assert.IsNotNull(picked, $"{_here}/{actorId}: 선택지 \"{choice}\" 를 지금 고를 수 없다");
                _w.Apply(picked.set);
                if (!string.IsNullOrEmpty(picked.open)) open = picked.open;
            }
            foreach (string one in (open ?? "").Split('|'))
            {
                string o = one.Trim();
                if (o == "sleep") { _w.Apply("day+=1;slept=1"); Enter(_here); }      // GameRoot.Sleep
                else if (o == "book:primer") _w.Apply("read_primer=1");               // books.json 의 set
                else if (o == "book:report") _w.Apply("saw_report=1");
                else if (o == "bench") Bench();
            }
            return talk;
        }

        // 실습대: 마른 화로에 붙는 구성이 하나라도 있으면 배운 것으로 친다(BenchUi 가 첫 성공 때 knows_ignite 를 건다).
        private void Bench()
        {
            Assert.IsTrue(Solvable(SpellEnv.Dry), "마른 화로에 붙는 구성이 있어야 실습대에서 배울 수 있다");
            _w.Apply("knows_ignite=1");
        }

        private static bool Solvable(SpellEnv env)
        {
            for (int supply = 1; supply <= 10; supply++)
            for (int vent = 0; vent <= 3; vent++)
                if (SpellSim.Ignite(supply, vent, env).Outcome == SpellOutcome.Stable) return true;
            return false;
        }

        /// <summary>불을 붙인다(Q). AreaScene.TryIgnite 와 GameRoot.OnIgnited 의 규칙을 따른다.</summary>
        private void Ignite(string actorId)
        {
            ActorData a = Actor(actorId);
            Assert.IsFalse(string.IsNullOrEmpty(a.ignite), $"{actorId} 는 불을 붙일 수 있는 것이어야 한다");
            Assert.IsTrue(_w.Has("knows_ignite"), "점화를 배운 뒤여야 한다");
            Assert.IsTrue(_w.Check(a.ignite_if), $"{actorId}: 지금 불을 붙일 수 있어야 한다");
            SpellEnv env = !_w.Check(a.env_if) ? SpellEnv.Dry : a.env == "wet" ? SpellEnv.Wet : a.env == "wind" ? SpellEnv.Wind : SpellEnv.Dry;
            Assert.IsTrue(Solvable(env), $"{actorId}: 이 환경({env})에서 붙는 구성이 있어야 한다");
            _w.Set("lit_" + a.id, 1);
            if (env == SpellEnv.Wet && !a.id.StartsWith("lab_")) _w.Apply("proof_wet=1");
            if (env == SpellEnv.Wind) _w.Apply("proof_wind=1");
            if (_w.Has("lit_lab_door1") && _w.Has("lit_lab_door2")) _w.Apply("door_open=1");
            if (a.id == "door_lamp") _w.Apply("first_light=1");
        }

        private void Has(string facts, string why) => Assert.IsTrue(_w.Check(facts), $"{why} — {facts} (사실: {_w.ToJson()})");

        // 수첩 여행기의 '지금 하려는 일': 이야기의 큰길(main) 가운데 조건이 맞는 첫 줄. 큰길의 어느 때에도 비면 안 된다.
        [System.Serializable] private class Lead { public string @if = ""; public string text = ""; public bool main; }
        [System.Serializable] private class LeadFile { public List<Lead> leads = new List<Lead>(); }

        private string Now()
        {
            foreach (string json in DataFiles.ReadAll(Path.Combine(Application.streamingAssetsPath, "data/journal")))
            {
                var f = JsonUtility.FromJson<LeadFile>(json);
                foreach (Lead l in f.leads) if (l.main && _w.Check(l.@if)) return l.text;
            }
            return "";
        }

        private void HasNow(string when) => Assert.IsNotEmpty(Now(), $"수첩의 '지금 하려는 일'이 비었다: {when} (사실: {_w.ToJson()})");

        // --- 걸어 보기 ---

        private void EveningToMorning()
        {
            Talk("mare_out", "사다리");
            Go("inn");
            Talk("stairs");                               // 먼저 먹으라는 말
            Assert.IsFalse(_w.Has("slept"), "먹기 전에는 잘 수 없다");
            Talk("table", "쪽지를 준 사람");
            Talk("stairs", "올라가 잔다");
            Has("slept&ate&reason==1", "저녁을 먹고 잤다");
            Go("basin");
        }


        private void LearnAndOpenDoor()
        {
            WalkRoad(false);
            Has("seen_road_b&seen_road_dark&seen_road_c&seen_yard&!returning", "길의 구역들을 지났다");
            Talk("danu");                                 // 첫 만남
            Go("ruin_lab");
            Talk("primer");
            Talk("workbench");
            Has("knows_ignite&read_primer", "교본을 읽고 실습대에서 점화를 배웠다");
            Ignite("lab_door1");
            Assert.IsFalse(_w.Has("door_open"), "화로 하나로는 문이 열리지 않는다");
            Ignite("lab_door2");
            Has("door_open", "화로 둘에 불을 붙이면 문이 열린다");
        }

        [Test]
        public void MainPath_FromArrivalToFirstLight()
        {
            // 저녁: 마을을 나설 수 없다.
            Assert.IsTrue(GateBlocked(), "첫날 저녁에는 길로 나갈 수 없다");
            HasNow("도착한 저녁");
            EveningToMorning();
            HasNow("아침");
            Talk("hanel_day");
            Talk("rio_day");
            Has("talked_hanel&has_map", "아침의 마을에서 등지기와 리오를 만났다");

            LearnAndOpenDoor();
            HasNow("문을 연 뒤");
            Go("ruin_greenhouse");
            Ignite("gh_w");                               // 온실에서도 불이 붙는다
            _w.Apply("eater_dead=1;eater_done=1;vessel+=1");      // GameRoot.OnEnemyDown
            Go("ruin_lab");
            Go("basin");
            HasNow("재먹이를 끝낸 뒤");
            Talk("danu");

            // 내려가는 길: 실습터를 나서면 비가 온다.
            WalkRoad(true);
            Has("returning&night_note", "점화를 배우고 실습터를 나서면 돌아오는 길이 된다");
            Ignite("camp");
            Has("proof_wet", "비에 젖은 장작에 붙이면 증명이 된다");
            HasNow("돌아오는 길");

            // 밤의 마을: 문등.
            Talk("mare_night");
            Ignite("door_lamp");
            Has("first_light&proof_wind", "바람받이의 문등에 불을 붙였다");
            HasNow("첫 등불 뒤");
            Talk("mare_light");
            Talk("rio_light");
            Talk("hanel_light");
            Has("map_fixed&hanel_asked", "리오가 지도를 고치고, 하넬이 묻는다");
            Go("inn");
            TalkData end = Talk("table");
            Has("slice_done", "식탁에 앉으면 구간이 끝난다");
            StringAssert.Contains("save", end.open, "끝에서 저장한다");
            // 첫 식탁의 대답(쪽지를 준 사람을 찾는다)이 끝의 식탁과 문등 밑에서 돌아온다(01 문서 7절의 첫 장면).
            StringAssert.Contains("찾는 사람", string.Join(" ", end.lines), "마지막 식탁에서 마레가 여행의 이유를 받는다");
        }

        [Test]
        public void SidePath_WalkingAwayFromTheEater_StillReachesFirstLight()
        {
            EveningToMorning();
            LearnAndOpenDoor();
            Go("ruin_greenhouse");
            _w.Apply("eater_retreated=1;eater_done=1");   // GameRoot.OnEaterGone: 불을 주지 않고 20초
            Walk("ruin_lab", "basin");
            WalkRoad(true);
            Ignite("door_lamp");
            Go("inn");
            Talk("table");
            Has("!slice_done", "마레가 아직 문밖에 있으면 식탁은 끝나지 않는다(마레의 한마디가 이 구간의 마음이다)");
            Go("basin");
            Talk("mare_light");
            Go("inn");
            Talk("table");
            Has("slice_done&!eater_dead", "재먹이를 죽이지 않고도 끝에 닿는다");
        }

        [Test]
        public void SidePath_SkippingEveryoneAndTheBook_StillWorks()
        {
            // 아무에게도 말을 걸지 않고, 교본도 읽지 않고, 단우도 지나친다.
            Go("inn");
            Talk("table", "마레에게 진 밥값");
            Talk("stairs", "올라가 잔다");
            Go("basin");
            WalkRoad(false);
            Go("ruin_lab");
            Talk("workbench");
            Has("knows_ignite&!read_primer", "책 없이 실습대에서 손으로 찾았다");
            Ignite("lab_door1");
            Ignite("lab_door2");
            Go("ruin_greenhouse");
            _w.Apply("eater_dead=1;eater_done=1");
            Walk("ruin_lab", "basin");
            WalkRoad(true);
            Ignite("door_lamp");
            Talk("hanel_light");
            Has("reported&!hanel_asked", "아침에 말을 섞지 않은 하넬은 규정대로 보고한다");
            Talk("mare_light");
            Go("inn");
            Talk("table");
            Has("slice_done", "끝에 닿는다");
        }

        [Test]
        public void Danu_CorrectionAndDowncut_AreReachableAndOptional()
        {
            EveningToMorning();
            WalkRoad(false);
            Talk("danu");                                 // 첫 만남
            _w.Apply("habit_turtle=1");                   // GameRoot.Interact 가 기록에서 정한다
            TalkData named = Talk("danu", "목검을 든다");
            Has("danu_named", "버릇을 짚었다");
            StringAssert.StartsWith("spar:", named.choices[0].open);
            _w.Apply("danu_corrected=1;perk_parry=1");    // GameRoot.OnSparEnd
            Talk("danu", "배운다");
            Has("knows_downcut", "내려긋기를 배웠다");
            TalkData menu = Talk("danu");
            bool spar = false;
            foreach (ChoiceData c in menu.choices) spar |= c.open == "spar:downcut" && _w.Check(c.@if);
            Assert.IsTrue(spar, "배운 뒤에는 내려긋기 대련을 청할 수 있다");

            // 다 거절해도 막히지 않는다.
            _w = new WorldState();
            Enter("basin");
            EveningToMorning();
            WalkRoad(false);
            Talk("danu");
            _w.Apply("habit_roll=1");
            Talk("danu", "나중에");
            Talk("danu", "지금은 됐다");
            Talk("danu", "그만 간다");
            Go("ruin_lab");
        }

        [Test]
        public void EveryArea_IsReachableFromTheVillage_AndEveryIgniteTargetIsSolvable()
        {
            // 모든 조건이 풀린 뒤(끝난 뒤)의 세계에서, 출구를 따라 모든 지역에 닿을 수 있어야 한다.
            // 첫 등불을 마친 뒤(slice_done)에 열리는 M3 의 길까지 본다(지역마다 제 파일, docs/09 3절).
            // 곁길(강둑 지름길)은 출구가 아니라 살필 것의 말(goto:지역,들머리)로 든다: 찾은 뒤(found_bank)의 세계에서 그 말도 따라간다.
            _w.Apply("slept=1;knows_ignite=1;door_open=1;eater_done=1;first_light=1;slice_done=1;found_bank=1");
            var seen = new HashSet<string> { "basin" };
            var queue = new Queue<string>();
            queue.Enqueue("basin");
            while (queue.Count > 0)
            {
                AreaData a = _areas[queue.Dequeue()];
                foreach (ExitData e in a.exits)
                    if (_w.Check(e.@if) && seen.Add(e.to)) queue.Enqueue(e.to);
                foreach (ActorData act in a.actors)
                {
                    if (!_w.Check(act.@if)) continue;
                    foreach (TalkData t in act.talks)
                    {
                        var opens = new List<string> { t.open };
                        foreach (ChoiceData c in t.choices) opens.Add(c.open);
                        foreach (string o in opens)
                            foreach (string one in (o ?? "").Split('|'))
                            {
                                string s = one.Trim();
                                if (!s.StartsWith("goto:")) continue;
                                string to = s.Substring(5).Split(',')[0];
                                if (_areas.ContainsKey(to) && seen.Add(to)) queue.Enqueue(to);
                            }
                    }
                }
            }
            foreach (string id in _areas.Keys) Assert.IsTrue(seen.Contains(id), $"{id} 에 닿는 길이 있다");
            foreach (SpellEnv env in new[] { SpellEnv.Dry, SpellEnv.Wet, SpellEnv.Wind })
                Assert.IsTrue(Solvable(env), $"{env} 에서 붙는 구성이 있다");
        }
    }
}
