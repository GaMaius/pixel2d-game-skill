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
    /// <summary>성능 실측(-arcanaPerf &lt;폴더&gt;): 몇 자리에 서서 프레임·규칙 계산 시간·메모리를 잰다. 자동 진행(GameRoot.Autoplay.cs)의 걷기를 빌려 쓴다.</summary>
    public partial class GameRoot
    {
        // 성능 실측(2026-11-23, 07 문서 M2 산출 증거: 프레임, 구간 전환 시간, 메모리). 지역마다 프레임 시간(실제 시간)을 모은다.
        // 지역에 막 들어선 30프레임은 불러오기 몫이라 따로 센다(전환 시간).
        private readonly Dictionary<string, List<float>> _pfFrames = new Dictionary<string, List<float>>();
        private readonly List<string> _pfEnters = new List<string>();
        private int _pfSkip;
        private long _pfPeakSet;
        private string _perfDir;
        private long _pfStepTicks;
        private int _pfSteps;

        /// <summary>
        /// 성능 실측(-arcanaPerf). 자동 진행은 2.5배 빠르게 돌아 규칙 계산이 2.5배로 불어나므로, 여기서는 제 속도로
        /// 몇 자리에 가만히 서서 10초씩 잰다: 평균·최저 1% 프레임, 프레임마다의 규칙 계산(FixedUpdate) 시간, 장면을 짓는 시간, 메모리.
        /// </summary>
        private IEnumerator PerfRun()
        {
            Directory.CreateDirectory(_perfDir);
            World.Apply("intro=1;slept=1");
            yield return new WaitForSecondsRealtime(1.5f);
            var sb = new StringBuilder();
            sb.AppendLine($"화면 {Screen.width}×{Screen.height}, 수직 동기 {QualitySettings.vSyncCount}, 목표 {Application.targetFrameRate}, " +
                          $"그래픽 {SystemInfo.graphicsDeviceName}, 메모리 {SystemInfo.systemMemorySize}MB, 처리기 {SystemInfo.processorType}");
            string[][] spots = {
                new[] { "basin", "cp_village" }, new[] { "basin", "cp_road" }, new[] { "basin", "cp_lamps" }, new[] { "basin", "cp_dark" },
                new[] { "basin", "cp_mill" }, new[] { "basin", "cp_yard" }, new[] { "inn", "start" }, new[] { "ruin_greenhouse", "start" },
            };
            foreach (string[] s in spots)
            {
                var watch = System.Diagnostics.Stopwatch.StartNew();
                EnterArea(s[0], s[1], false);
                double build = watch.Elapsed.TotalMilliseconds;
                string buildParts = AreaScene.LastBuildTimes;
                for (int i = 0; i < 30; i++) yield return null;
                var dts = new List<float>();
                _pfStepTicks = 0;
                _pfSteps = 0;
                float until = Time.realtimeSinceStartup + 10f;
                while (Time.realtimeSinceStartup < until)
                {
                    yield return null;
                    dts.Add(Time.unscaledDeltaTime);
                }
                double stepMs = _pfSteps > 0 ? _pfStepTicks * 1000.0 / System.Diagnostics.Stopwatch.Frequency / _pfSteps : 0;
                int objects = _scene != null ? _scene.GetComponentsInChildren<SpriteRenderer>(false).Length : 0;
                sb.AppendLine(PerfLine($"{s[0]}@{s[1]}", dts) + $", 규칙 한 번 {stepMs:0.00}ms × {_pfSteps / 10f:0}번/초, 짓기 {build:0}ms({buildParts}), 그림 {objects}개");
            }
            // 수직 동기·목표 프레임을 풀고 한 번 더 잰다: 한 프레임의 일이 실제로 얼마나 걸리는지(화면 갱신을 기다리지 않고).
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            foreach (string[] s in new[] { new[] { "inn", "start" }, new[] { "basin", "cp_village" } })
            {
                EnterArea(s[0], s[1], false);
                for (int i = 0; i < 30; i++) yield return null;
                var dts = new List<float>();
                float until = Time.realtimeSinceStartup + 6f;
                while (Time.realtimeSinceStartup < until) { yield return null; dts.Add(Time.unscaledDeltaTime); }
                sb.AppendLine(PerfLine($"동기 없이 {s[0]}@{s[1]}", dts));
            }
            sb.AppendLine($"메모리: 쓰는 것 {UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576}MB, " +
                          $"잡아 둔 것 {UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong() / 1048576}MB, " +
                          $"그래픽 {UnityEngine.Profiling.Profiler.GetAllocatedMemoryForGraphicsDriver() / 1048576}MB");
            File.WriteAllText(Path.Combine(_perfDir, "perf.txt"), sb.ToString());
            Application.Quit();
        }

        private IEnumerator PerfSample()
        {
            string last = null;
            for (;;)
            {
                yield return null;
                if (_areaId != last) { last = _areaId; _pfSkip = 30; }
                if (_transition || _pfSkip-- > 0) continue;
                if (!_pfFrames.TryGetValue(_areaId, out List<float> list)) _pfFrames[_areaId] = list = new List<float>();
                list.Add(Time.unscaledDeltaTime);
                if (list.Count % 120 == 0) _pfPeakSet = System.Math.Max(_pfPeakSet, UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong());
            }
        }

        /// <summary>지역에 들어선 데 걸린 시간(장면을 짓는 몫, 밀리초). EnterArea 가 부른다.</summary>
        private void PerfEnter(string areaId, double ms)
        {
            if (_playDir == null) return;
            _pfEnters.Add($"{areaId} {ms:0}ms");
            _pfPeakSet = System.Math.Max(_pfPeakSet, UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong());
        }

        private static string PerfLine(string name, List<float> dts)
        {
            if (dts.Count == 0) return $"{name}: 프레임 없음";
            var sorted = new List<float>(dts);
            sorted.Sort();
            double sum = 0;
            foreach (float d in dts) sum += d;
            float p99 = sorted[Mathf.Min(sorted.Count - 1, (int)(sorted.Count * 0.99f))];
            return $"{name}: 평균 {dts.Count / sum:0.0}fps, 최저 1% {1f / Mathf.Max(1e-4f, p99):0.0}fps, 가장 긴 프레임 {sorted[sorted.Count - 1] * 1000f:0}ms ({dts.Count}프레임)";
        }

        private void PerfReport()
        {
            var all = new List<float>();
            var lines = new StringBuilder();
            lines.AppendLine($"화면 {Screen.width}×{Screen.height}, 수직 동기 {QualitySettings.vSyncCount}, 목표 {Application.targetFrameRate}, 창이 앞에 있었는가 {Application.isFocused}");
            foreach (KeyValuePair<string, List<float>> kv in _pfFrames)
            {
                lines.AppendLine(PerfLine(kv.Key, kv.Value));
                all.AddRange(kv.Value);
            }
            lines.AppendLine(PerfLine("전체", all));
            lines.AppendLine("지역에 들어선 시간: " + string.Join(", ", _pfEnters));
            lines.AppendLine($"메모리: 쓰는 것 {UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576}MB, " +
                             $"잡아 둔 것 {UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong() / 1048576}MB, " +
                             $"잡아 둔 것의 최대 {_pfPeakSet / 1048576}MB");
            File.WriteAllText(Path.Combine(_playDir, "perf.txt"), lines.ToString());
            foreach (string l in lines.ToString().Split('\n')) if (l.Trim().Length > 0) PLog("성능: " + l.Trim());
        }
    }
}
