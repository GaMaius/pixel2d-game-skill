using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 지역의 공기를 움직이게 하는 작은 것들. 규칙과 무관한 눈요기다.
    ///  - "wind": 바람골의 바람. 옅은 바람결이 비스듬히 지나가고 잎이 몇 장 날린다.
    ///  - "dust": 방 안. 빛 속에 먼지가 천천히 떠다닌다.
    ///  - "ash": 온실. 재가 위에서 느리게 내려앉는다.
    /// 좌표는 규칙 좌표(지역 화면의 축척이 걸리기 전)다.
    /// </summary>
    public class AmbientLayer : MonoBehaviour
    {
        private struct Mote
        {
            public Transform T;
            public SpriteRenderer R;
            public Vector2 Vel;
            public float Phase, Wobble, Spin, Alpha;
        }

        private Mote[] _motes;
        private float _w = 1920f, _h = 1080f, _time;
        private string _kind = "";

        public static AmbientLayer Make(Transform parent, string kind, float unit)
        {
            if (string.IsNullOrEmpty(kind)) return null;
            var layer = new GameObject("Ambient_" + kind).AddComponent<AmbientLayer>();
            layer.transform.SetParent(parent, false);
            layer._kind = kind;
            layer._w = 1920f * unit;
            layer._h = 1080f * unit;
            layer.Build(unit);
            return layer;
        }

        private void Build(float unit)
        {
            var rng = new System.Random(31);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            int n = _kind == "wind" ? 26 : _kind == "dust" ? 34 : 40;
            _motes = new Mote[n];
            for (int i = 0; i < n; i++)
            {
                var m = new Mote { Phase = R(0f, 6.28f) };
                Color c;
                Vector2 size;
                if (_kind == "wind")
                {
                    bool leaf = i % 4 == 0;
                    // 잎은 가을빛 조각, 나머지는 길고 옅은 바람결
                    c = leaf ? new Color(R(0.80f, 0.95f), R(0.50f, 0.70f), 0.22f, 0.9f) : new Color(1f, 1f, 0.92f, R(0.10f, 0.20f));
                    size = leaf ? new Vector2(7f, 5f) : new Vector2(R(46f, 90f), 2f);
                    m.Vel = new Vector2(R(150f, 260f), R(-46f, -18f)) * (leaf ? 0.75f : 1.5f);
                    m.Wobble = leaf ? R(18f, 40f) : 4f;
                    m.Spin = leaf ? R(120f, 300f) : 0f;
                }
                else if (_kind == "dust")
                {
                    c = new Color(1f, 0.95f, 0.80f, R(0.18f, 0.40f));
                    size = Vector2.one * R(2f, 4f);
                    m.Vel = new Vector2(R(-8f, 8f), R(4f, 14f));
                    m.Wobble = R(6f, 16f);
                }
                else
                {
                    c = new Color(0.72f, 0.70f, 0.72f, R(0.25f, 0.55f));
                    size = Vector2.one * R(3f, 5f);
                    m.Vel = new Vector2(R(-14f, 6f), R(-34f, -14f));
                    m.Wobble = R(10f, 24f);
                }
                m.Alpha = c.a;
                m.R = Draw.Rect(transform, "Mote", c, _kind == "wind" ? 28000 : 27000);
                m.T = m.R.transform;
                m.T.localScale = new Vector3(size.x * unit, size.y * unit, 1f);
                m.T.localPosition = new Vector3(R(0f, _w), R(0f, _h), 0f);
                m.Vel *= unit;
                m.Wobble *= unit;
                _motes[i] = m;
            }
        }

        private void Update()
        {
            if (_motes == null) return;
            float dt = Time.deltaTime;
            _time += dt;
            // 바람은 세졌다 잦아들었다 한다.
            float gust = _kind == "wind" ? 0.75f + 0.45f * Mathf.Sin(_time * 0.6f) + 0.2f * Mathf.Sin(_time * 1.7f) : 1f;
            for (int i = 0; i < _motes.Length; i++)
            {
                Mote m = _motes[i];
                Vector3 p = m.T.localPosition;
                p.x += m.Vel.x * gust * dt;
                p.y += (m.Vel.y + Mathf.Cos(_time * 2.1f + m.Phase) * m.Wobble) * dt;
                if (p.x > _w + 60f) p.x -= _w + 120f;
                if (p.x < -60f) p.x += _w + 120f;
                if (p.y < -30f) p.y += _h + 60f;
                if (p.y > _h + 30f) p.y -= _h + 60f;
                m.T.localPosition = p;
                if (m.Spin != 0f) m.T.localRotation = Quaternion.Euler(0, 0, _time * m.Spin + m.Phase * 57f);
                else if (_kind == "wind") m.T.localRotation = Quaternion.Euler(0, 0, -9f);
                if (_kind == "dust")
                {
                    Color c = m.R.color;
                    c.a = m.Alpha * (0.55f + 0.45f * Mathf.Sin(_time * 0.9f + m.Phase));
                    m.R.color = c;
                }
            }
        }
    }
}
