using System.Collections.Generic;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 효과음. 소리는 tools/audio/build_sfx.py 가 sfxr(jsfxr) 방식으로 만든 WAV 다(Resources/Sfx/&lt;이름&gt;_&lt;번호&gt;.wav).
    /// 같은 소리의 변형 셋을 번갈아 쓰고(바로 앞에 낸 것은 피한다), 음높이를 조금씩 흔든다 — 같은 소리가 기계처럼 되풀이되지 않게.
    /// 파일이 없으면 예전의 임시 합성(잡음 + 사인파)으로 낸다.
    /// </summary>
    public class Sfx : MonoBehaviour
    {
        /// <summary>창(UI)처럼 GameRoot 를 모르는 곳에서도 소리를 내게 한다. 없으면 조용하다.</summary>
        public static Sfx Main { get; private set; }
        /// <summary>녹화용(트레일러): 낸 소리(파일 이름, 크기, 음높이)와 환경음 겹이 바뀔 때를 알린다. 평소에는 비어 있다.</summary>
        public static System.Action<string, float, float> Played;
        public static System.Action<Dictionary<string, float>> LoopsSet;
        public Dictionary<string, float> LoopTargets => _loopTarget;

        private const int Rate = 22050;
        private const int Voices = 12;

        private readonly Dictionary<string, List<AudioClip>> _clips = new Dictionary<string, List<AudioClip>>();
        private readonly Dictionary<string, int> _last = new Dictionary<string, int>();
        private readonly List<AudioSource> _sources = new List<AudioSource>();
        private int _next;
        private System.Random _rng = new System.Random(20261116);

        private void Awake()
        {
            Main = this;
            foreach (AudioClip c in Resources.LoadAll<AudioClip>("Sfx"))
            {
                int us = c.name.LastIndexOf('_');
                string key = us > 0 && int.TryParse(c.name.Substring(us + 1), out _) ? c.name.Substring(0, us) : c.name;
                if (!_clips.TryGetValue(key, out List<AudioClip> list)) _clips[key] = list = new List<AudioClip>();
                list.Add(c);
            }
            // 파일이 없을 때만 쓰는 임시 합성(예전 소리). 길이 잡음 흐림 음1 크기 음2 크기 감쇠
            Fallback("swing", 0.10f, 0.30f, 0.86f, 0f, 0f, 0f, 0f, 26f);
            Fallback("swing_heavy", 0.18f, 0.42f, 0.92f, 0f, 0f, 0f, 0f, 14f);
            Fallback("hit", 0.12f, 0.70f, 0.45f, 150f, 0.55f, 0f, 0f, 30f);
            Fallback("hit_heavy", 0.26f, 0.80f, 0.55f, 82f, 0.90f, 164f, 0.25f, 15f);
            Fallback("block", 0.09f, 0.45f, 0.30f, 520f, 0.40f, 0f, 0f, 42f);
            Fallback("parry", 0.34f, 0.18f, 0.10f, 1760f, 0.55f, 2637f, 0.40f, 11f);
            Fallback("dodge", 0.16f, 0.22f, 0.95f, 0f, 0f, 0f, 0f, 12f);
            Fallback("hurt", 0.20f, 0.60f, 0.70f, 110f, 0.70f, 0f, 0f, 18f);
            Fallback("guard_break", 0.30f, 0.70f, 0.50f, 240f, 0.50f, 180f, 0.40f, 10f);
            Fallback("dead", 0.45f, 0.50f, 0.80f, 70f, 0.80f, 0f, 0f, 7f);
            for (int i = 0; i < Voices; i++)
            {
                var src = gameObject.AddComponent<AudioSource>();
                src.playOnAwake = false;
                _sources.Add(src);
            }
        }

        // ── 환경음(2026-11-23): 반복하는 소리 몇 겹. 지역에 들어설 때 겹마다 목표 크기를 주면 1초에 걸쳐 바뀐다. ──
        private readonly Dictionary<string, AudioSource> _loops = new Dictionary<string, AudioSource>();
        private readonly Dictionary<string, float> _loopTarget = new Dictionary<string, float>();
        public const float LoopFade = 1.2f;       // 초

        /// <summary>환경음의 겹과 크기를 정한다. 주지 않은 겹은 소리를 줄여 끈다.</summary>
        public void SetLoops(Dictionary<string, float> targets)
        {
            foreach (string k in new List<string>(_loopTarget.Keys)) _loopTarget[k] = 0f;
            foreach (KeyValuePair<string, float> kv in targets)
            {
                if (!_clips.TryGetValue(kv.Key, out List<AudioClip> list) || list.Count == 0) continue;
                if (!_loops.TryGetValue(kv.Key, out AudioSource src))
                {
                    src = gameObject.AddComponent<AudioSource>();
                    src.clip = list[0];
                    src.loop = true;
                    src.volume = 0f;
                    src.playOnAwake = false;
                    _loops[kv.Key] = src;
                }
                if (!src.isPlaying) src.Play();
                _loopTarget[kv.Key] = kv.Value;
            }
            LoopsSet?.Invoke(_loopTarget);
        }

        private void Update()
        {
            float step = Time.unscaledDeltaTime / LoopFade;
            foreach (KeyValuePair<string, AudioSource> kv in _loops)
            {
                float want = _loopTarget.TryGetValue(kv.Key, out float v) ? v : 0f;
                AudioSource s = kv.Value;
                s.volume = Mathf.MoveTowards(s.volume, want, step);
                if (want <= 0f && s.volume <= 0f && s.isPlaying) s.Stop();
            }
        }

        public void Play(string sound, float volume = 1f, float jitter = 0.05f)
        {
            if (!_clips.TryGetValue(sound, out List<AudioClip> list) || list.Count == 0) return;
            // 변형 고르기: 바로 앞에 낸 것은 피한다.
            int pick = _rng.Next(list.Count);
            if (list.Count > 1 && _last.TryGetValue(sound, out int last) && pick == last) pick = (pick + 1) % list.Count;
            _last[sound] = pick;
            AudioSource src = _sources[_next];
            _next = (_next + 1) % _sources.Count;
            src.clip = list[pick];
            src.volume = volume;
            src.pitch = 1f + (float)(_rng.NextDouble() * 2.0 - 1.0) * jitter;
            src.Play();
            Played?.Invoke(src.clip.name, volume, src.pitch);
        }

        private void Fallback(string name, float dur, float noise, float blur, float f1, float a1, float f2, float a2, float decay)
        {
            if (_clips.ContainsKey(name)) return;
            int count = Mathf.Max(1, (int)(dur * Rate));
            var data = new float[count];
            float low = 0f;
            for (int i = 0; i < count; i++)
            {
                float t = i / (float)Rate;
                float env = Mathf.Exp(-decay * t) * Mathf.Min(1f, t / 0.003f);
                low = low * blur + ((float)_rng.NextDouble() * 2f - 1f) * (1f - blur);
                float s = low * noise * (1f + blur * 3f);
                if (a1 > 0f) s += Mathf.Sin(2f * Mathf.PI * f1 * t) * a1;
                if (a2 > 0f) s += Mathf.Sin(2f * Mathf.PI * f2 * t) * a2;
                data[i] = Mathf.Clamp(s * env * 0.6f, -1f, 1f);
            }
            AudioClip clip = AudioClip.Create(name, count, 1, Rate, false);
            clip.SetData(data, 0);
            _clips[name] = new List<AudioClip> { clip };
        }
    }
}
