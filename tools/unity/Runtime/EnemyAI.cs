using Arcana.World;
using UnityEngine;

namespace Arcana.Combat
{
    /// <summary>
    /// 들짐승의 판단. 가까이 오면 알아채고, 다가와서, 예고하고, 문다.
    /// 수치는 data/combat/enemies.json 의 EnemyDef 에서 온다.
    /// </summary>
    public class EnemyAI
    {
        private readonly EnemyDef _def;
        private readonly System.Random _rng;
        private int _cooldown;
        private float _strafe = 1f;
        private int _strafeTimer;
        public bool Aggro;
        private Vector2 _home;
        private bool _homeSet;
        /// <summary>
        /// 멀어지면 쫓기를 그만두고 제자리로 돌아간다(2026-11-23). 전에는 한 번 알아채면 끝까지 쫓아,
        /// 사람(330)보다 느린 잿쥐(260)가 늘인 길 내내 따라오며 "싸우는 중"이라 여관·오두막 문이 잠겼다.
        /// 재먹이·대련처럼 방 안에서 끝까지 붙는 것은 false.
        /// </summary>
        public bool Leash = true;
        /// <summary>알아챈 거리의 이 배보다 멀어진 채 LoseFrames 가 지나면 놓친다.</summary>
        public const float LoseRangeScale = 2f;
        /// <summary>제자리에서 알아챈 거리의 이 배보다 끌려 나오면 그만 돌아간다(사람이 곁에 있어도).</summary>
        public const float HomeRangeScale = 3f;
        public const int LoseFrames = 120;
        private int _lostFrames;
        private float _lastHp = -1f;
        /// <summary>쫓기를 그만두고 제자리로 돌아가는 중(그동안은 보아도 덤비지 않고, 맞으면 다시 덤빈다).</summary>
        public bool Returning { get; private set; }
        /// <summary>공격 사이 쉬는 시간에 곱한다(달아오른 재먹이는 0.5).</summary>
        public float CooldownScale = 1f;

        public EnemyAI(EnemyDef def, int seed)
        {
            _def = def;
            _rng = new System.Random(seed);
            _cooldown = Range(20, 70);
        }

        private int Range(int lo, int hi) => _rng.Next(lo, hi + 1);

        public FighterInput Decide(FighterState me, FighterState target)
        {
            var inp = new FighterInput();
            if (_def.passive)
            {
                // 허수아비: 제자리에 서서 맞기만 한다.
                if (!_homeSet) { _home = me.Pos; _homeSet = true; }
                me.Hp = me.MaxHp;
                me.Pos = _home;
                return inp;
            }
            if (!_homeSet) { _home = me.Pos; _homeSet = true; }
            bool hurt = _lastHp >= 0f && me.Hp < _lastHp;
            _lastHp = me.Hp;
            if (target == null || target.State == FighterStateKind.Dead) return inp;
            Vector2 to = target.Pos - me.Pos;
            float dist = to.magnitude;
            Vector2 dir = dist > 0.001f ? to / dist : Vector2.right;
            // 맞으면 멀리 있어도 알아챈다. 돌아가는 중에는 보아도 덤비지 않는다(맞으면 덤빈다).
            if (!Aggro && (hurt || (!Returning && dist <= _def.aggro))) { Aggro = true; Returning = false; _lostFrames = 0; }
            if (Aggro && Leash)
            {
                bool far = dist > _def.aggro * LoseRangeScale;
                bool dragged = (me.Pos - _home).magnitude > _def.aggro * HomeRangeScale;
                _lostFrames = far || dragged ? _lostFrames + 1 : 0;
                if (_lostFrames >= LoseFrames || (dragged && far)) { Aggro = false; Returning = true; _lostFrames = 0; }
            }
            if (!Aggro)
            {
                if (!Returning || me.State != FighterStateKind.Idle) return inp;
                Vector2 back = _home - me.Pos;
                if (back.magnitude < 16f) { Returning = false; return inp; }
                inp.Move = back.normalized;
                inp.Aim = back.normalized;
                return inp;
            }
            inp.Aim = dir;
            if (me.State != FighterStateKind.Idle) return inp;
            if (_cooldown > 0) _cooldown--;
            _strafeTimer--;
            if (_strafeTimer <= 0)
            {
                _strafe = _rng.NextDouble() < 0.5 ? -1f : 1f;
                _strafeTimer = Range(30, 90);
            }

            float near = _def.attack_range * 0.55f;
            if (dist > _def.attack_range) inp.Move = dir;
            else if (dist < near) inp.Move = -dir * 0.6f;
            else inp.Move = new Vector2(-dir.y, dir.x) * _strafe * 0.5f;

            if (_cooldown == 0 && _def.moves.Count > 0)
            {
                // 지금 거리에서 닿는 공격 가운데 하나를 고른다.
                int start = _rng.Next(_def.moves.Count);
                for (int i = 0; i < _def.moves.Count; i++)
                {
                    string id = _def.moves[(start + i) % _def.moves.Count];
                    if (!me.Moves.TryGetValue(id, out MoveData m)) continue;
                    float reach = m.reach + m.lunge + target.Radius;
                    if (dist <= reach && dist >= m.reach * 0.3f)
                    {
                        inp.MoveRequest = id;
                        _cooldown = Mathf.Max(8, Mathf.RoundToInt(Range(_def.cooldown_min, _def.cooldown_max) * CooldownScale));
                        break;
                    }
                }
            }
            return inp;
        }
    }
}
