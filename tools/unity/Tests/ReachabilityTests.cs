using System.Collections.Generic;
using System.IO;
using Arcana.Combat;
using Arcana.World;
using NUnit.Framework;
using UnityEngine;

namespace Arcana.Tests
{
    /// <summary>
    /// 걸어서 닿을 수 있는가를 저작 데이터 위에서 본다. 물건마다 막힘이 생기면서 "문 앞을 가구가 막았다",
    /// "말을 걸 사람이 선반 뒤에 갇혔다", "길 한가운데에 나무가 섰다" 같은 일이 생길 수 있다. 사람이 걸어 보기 전에 잡는다.
    ///
    /// 지역마다 16픽셀 격자를 깔고, 발 디딜 수 있는 칸(걷는 곳 안, 막힌 길목 밖, 물건의 네모와 둥근 막힘 밖)을 표시한 뒤
    /// 들머리에서 번져 나간다. 그리고 확인한다:
    ///   - 모든 들머리와 출구에 닿는다.
    ///   - 말을 걸거나 살필 수 있는 모든 것에 손이 닿는 자리(게임과 같은 거리 규칙)가 있다.
    ///   - 불을 붙일 수 있는 모든 것에 점화가 닿는 자리가 있다.
    /// 화면 쪽(AreaScene)의 규칙을 같은 숫자로 흉내 낸다. 전투와 조작감은 보지 않는다.
    /// </summary>
    public class ReachabilityTests
    {
        private const int Cell = 16;
        private const float BodyRadius = 30f;          // 주인공의 몸 반지름(GameRoot 가 정한 값)
        private const float TalkReach = 110f;          // AreaScene.PickTarget
        private const float BoxReach = 78f;
        private const float IgniteReach = 300f;        // AreaScene.TryIgnite

        private Dictionary<string, AreaData> _areas;
        private TileCatalog _tiles;

        [OneTimeSetUp]
        public void Load()
        {
            _areas = new Dictionary<string, AreaData>();
            string root = Path.Combine(Application.streamingAssetsPath, "data");
            foreach (AreaData a in DataFiles.Areas(Path.Combine(root, "world"))) _areas[a.id] = a;     // 덧붙이는 조각까지 합친 지역
            _tiles = TileCatalog.Parse(File.ReadAllText(Path.Combine(root, "tiles.json")));
        }

        private class Grid
        {
            public int W, H;
            public bool[] Free, Seen;
            public bool At(Vector2 p)
            {
                int x = (int)(p.x / Cell), y = (int)(p.y / Cell);
                return x >= 0 && y >= 0 && x < W && y < H && Seen[y * W + x];
            }
        }

        private static Rect BoxOf(PropDef pd, Vector2 at, bool flip, int k)
        {
            float s = flip ? -1f : 1f, w = pd.box[k + 2], h = pd.box[k + 3];
            return new Rect(at.x + pd.box[k] * s - w * 0.5f, at.y + pd.box[k + 1], w, h);
        }

        /// <summary>그 사실들 아래에서 지역의 발 디딜 수 있는 칸을 구하고, 들머리 start 에서 번져 나간 결과를 돌려준다.</summary>
        private Grid Flood(AreaData area, WorldState w, out List<Rect> boxes)
        {
            Assert.IsFalse(area.map.Empty, $"{area.id}: 타일 맵이어야 한다");
            int mapW = area.map.Width * _tiles.tile, mapH = area.map.Height * _tiles.tile;
            var g = new Grid { W = mapW / Cell, H = mapH / Cell };
            g.Free = new bool[g.W * g.H];
            g.Seen = new bool[g.W * g.H];
            foreach (RectData r in area.walk)
                for (int y = Mathf.Max(0, (int)(r.y / Cell)); y < Mathf.Min(g.H, Mathf.CeilToInt((r.y + r.h) / Cell)); y++)
                for (int x = Mathf.Max(0, (int)(r.x / Cell)); x < Mathf.Min(g.W, Mathf.CeilToInt((r.x + r.w) / Cell)); x++)
                    g.Free[y * g.W + x] = true;

            void Carve(Rect r)
            {
                for (int y = Mathf.Max(0, (int)(r.yMin / Cell)); y <= Mathf.Min(g.H - 1, (int)(r.yMax / Cell)); y++)
                for (int x = Mathf.Max(0, (int)(r.xMin / Cell)); x <= Mathf.Min(g.W - 1, (int)(r.xMax / Cell)); x++)
                {
                    var c = new Vector2((x + 0.5f) * Cell, (y + 0.5f) * Cell);
                    if (r.Contains(c)) g.Free[y * g.W + x] = false;
                }
            }

            void CarveCircle(Vector2 at, float radius)
            {
                for (int y = Mathf.Max(0, (int)((at.y - radius) / Cell)); y <= Mathf.Min(g.H - 1, (int)((at.y + radius) / Cell)); y++)
                for (int x = Mathf.Max(0, (int)((at.x - radius) / Cell)); x <= Mathf.Min(g.W - 1, (int)((at.x + radius) / Cell)); x++)
                    if (Vector2.Distance(new Vector2((x + 0.5f) * Cell, (y + 0.5f) * Cell), at) < radius) g.Free[y * g.W + x] = false;
            }

            var found = new List<Rect>();
            boxes = found;
            void Prop(PropDef pd, Vector2 at, bool flip)
            {
                if (pd == null) return;
                if (pd.block != null)
                    for (int k = 0; k + 2 < pd.block.Length; k += 3)
                        CarveCircle(at + new Vector2(pd.block[k] * (flip ? -1f : 1f), pd.block[k + 1]), pd.block[k + 2] + BodyRadius);
                if (pd.box != null)
                    for (int k = 0; k + 3 < pd.box.Length; k += 4) found.Add(BoxOf(pd, at, flip, k));
            }

            foreach (PlacedData o in area.objects)
                if (w.Check(o.@if)) Prop(_tiles.Prop(o.kind), new Vector2(o.x, o.y), o.flip);
            foreach (ActorData a in area.actors)
            {
                if (!w.Check(a.@if)) continue;
                if (!string.IsNullOrEmpty(a.prop)) Prop(_tiles.Prop(a.prop), new Vector2(a.x, a.y), a.flip);
                if (a.radius > 0f) CarveCircle(new Vector2(a.x, a.y), a.radius + BodyRadius);
            }
            foreach (Rect b in found)
                Carve(new Rect(b.x - CombatSim.FootRadius, b.y - CombatSim.FootRadius, b.width + 2 * CombatSim.FootRadius, b.height + 2 * CombatSim.FootRadius));
            foreach (ZoneData z in area.zones)
                if (z.block && w.Check(z.@if)) Carve(z.rect.ToRect());

            Vector2 start = area.Spawn("start");
            var queue = new Queue<int>();
            int sx = (int)(start.x / Cell), sy = (int)(start.y / Cell);
            Assert.IsTrue(g.Free[sy * g.W + sx], $"{area.id}: 시작 들머리가 발 디딜 수 있는 자리여야 한다");
            g.Seen[sy * g.W + sx] = true;
            queue.Enqueue(sy * g.W + sx);
            while (queue.Count > 0)
            {
                int i = queue.Dequeue(), x = i % g.W, y = i / g.W;
                if (x > 0) Visit(i - 1);
                if (x < g.W - 1) Visit(i + 1);
                if (y > 0) Visit(i - g.W);
                if (y < g.H - 1) Visit(i + g.W);
            }
            return g;

            void Visit(int j)
            {
                if (!g.Free[j] || g.Seen[j]) return;
                g.Seen[j] = true;
                queue.Enqueue(j);
            }
        }

        /// <summary>at 에서 reach 안에 닿은 칸이 있는가.</summary>
        private static bool Near(Grid g, Vector2 at, float reach)
        {
            for (int y = Mathf.Max(0, (int)((at.y - reach) / Cell)); y <= Mathf.Min(g.H - 1, (int)((at.y + reach) / Cell)); y++)
            for (int x = Mathf.Max(0, (int)((at.x - reach) / Cell)); x <= Mathf.Min(g.W - 1, (int)((at.x + reach) / Cell)); x++)
                if (g.Seen[y * g.W + x] && Vector2.Distance(new Vector2((x + 0.5f) * Cell, (y + 0.5f) * Cell), at) <= reach) return true;
            return false;
        }

        private static bool NearRect(Grid g, Rect r, float reach)
        {
            for (int y = Mathf.Max(0, (int)((r.yMin - reach) / Cell)); y <= Mathf.Min(g.H - 1, (int)((r.yMax + reach) / Cell)); y++)
            for (int x = Mathf.Max(0, (int)((r.xMin - reach) / Cell)); x <= Mathf.Min(g.W - 1, (int)((r.xMax + reach) / Cell)); x++)
            {
                if (!g.Seen[y * g.W + x]) continue;
                var c = new Vector2((x + 0.5f) * Cell, (y + 0.5f) * Cell);
                var n = new Vector2(Mathf.Clamp(c.x, r.xMin, r.xMax), Mathf.Clamp(c.y, r.yMin, r.yMax));
                if (Vector2.Distance(c, n) <= reach) return true;
            }
            return false;
        }

        // 이야기의 네 때. 길은 아침부터 열리므로 닿는 길은 늘 "문이 열린 뒤"의 세계에서 본다.
        private static readonly string[] Times =
        {
            "",                                                                   // 첫날 저녁
            "slept=1",                                                            // 아침
            "slept=1;knows_ignite=1;door_open=1;eater_done=1;returning=1",        // 돌아오는 길
            "slept=1;knows_ignite=1;door_open=1;eater_done=1;returning=1;first_light=1;mare_saw=1",   // 첫 등불 뒤
        };

        [Test]
        public void EverySpawnExitAndThingToTouch_CanBeReachedOnFoot()
        {
            var problems = new List<string>();
            foreach (AreaData area in _areas.Values)
            {
                foreach (string time in Times)
                {
                    var w = new WorldState();
                    w.Apply(time);
                    var open = new WorldState();
                    open.Apply(time);
                    open.Apply("slept=1");          // 마을 문이 열린 세계에서 길을 잰다
                    Grid g = Flood(area, open, out List<Rect> _);
                    string when = time == "" ? "저녁" : time.Contains("first_light") ? "첫 등불 뒤" : time.Contains("returning") ? "돌아오는 길" : "아침";

                    foreach (SpawnData s in area.spawns)
                        if (!g.At(new Vector2(s.x, s.y))) problems.Add($"{area.id}({when}): 들머리 {s.name} 에 닿을 수 없다");
                    foreach (ExitData e in area.exits)
                        if (e.@if != "never" && !NearRect(g, e.rect.ToRect(), 0f))
                            problems.Add($"{area.id}({when}): {e.to} 로 가는 출구에 닿을 수 없다");
                    foreach (ActorData a in area.actors)
                    {
                        if (!w.Check(a.@if)) continue;
                        var at = new Vector2(a.x, a.y);
                        PropDef pd = string.IsNullOrEmpty(a.prop) ? null : _tiles.Prop(a.prop);
                        if (a.talks.Count > 0)
                        {
                            bool ok;
                            if (pd != null && pd.box != null && pd.box.Length >= 4) ok = NearRect(g, BoxOf(pd, at, a.flip, 0), BoxReach);
                            else ok = Near(g, at, TalkReach + a.radius);
                            if (!ok) problems.Add($"{area.id}({when}): {a.id}({a.name}) 에 손이 닿지 않는다");
                        }
                        if (!string.IsNullOrEmpty(a.ignite) && !Near(g, at, IgniteReach))
                            problems.Add($"{area.id}({when}): {a.id}({a.name}) 에 불을 붙일 자리가 없다");
                    }
                }
            }
            Assert.IsEmpty(problems, "\n" + string.Join("\n", problems));
        }

        [Test]
        public void TheGateIsClosedOnTheFirstEvening_AndOpenInTheMorning()
        {
            AreaData basin = _areas["basin"];
            Vector2 road = basin.Spawn("cp_road");
            Grid evening = Flood(basin, new WorldState(), out List<Rect> _);
            Assert.IsFalse(evening.At(road), "첫날 저녁에는 마을 밖 길에 닿을 수 없다");
            Assert.IsTrue(evening.At(basin.Spawn("from_inn")), "저녁에도 여관 문 앞에는 닿는다");
            var morning = new WorldState();
            morning.Apply("slept=1");
            Grid day = Flood(basin, morning, out List<Rect> _);
            Assert.IsTrue(day.At(road), "아침에는 길이 열린다");
            Assert.IsTrue(day.At(basin.Spawn("cp_yard")), "길을 따라 실습터 앞마당까지 닿는다");
        }

        [Test]
        public void EveryEnemy_StartsWhereItCanStand()
        {
            var w = new WorldState();
            w.Apply("slept=1;door_open=1");
            foreach (AreaData area in _areas.Values)
            {
                if (area.enemies.Count == 0) continue;
                Grid g = Flood(area, w, out List<Rect> boxes);
                foreach (EnemySpawnData e in area.enemies)
                {
                    var at = new Vector2(e.x, e.y);
                    foreach (Rect b in boxes) Assert.IsFalse(b.Contains(at), $"{area.id}: {e.kind} 가 물건 속에서 시작한다");
                    // 등까치는 등 꼭대기에 앉아 있다(땅에 닿지 않아도 된다). 허수아비는 서 있기만 한다.
                    if (e.kind == "magpie" || e.kind == "dummy") continue;
                    Assert.IsTrue(Near(g, at, 48f), $"{area.id}: {e.kind} 의 자리가 주인공이 닿는 곳과 이어져 있어야 한다");
                }
            }
        }
    }
}
