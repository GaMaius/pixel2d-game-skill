using System.Collections.Generic;
using Arcana.Combat;
using Arcana.Magic;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 자동 진행(-arcanaPlay, GameRoot.Autoplay.cs)이 장면을 읽고 움직이는 곳. 게임 규칙은 그대로 쓴다:
    /// 걷기는 실제 충돌 속에서, 불은 같은 점화 판정(TryIgnite)으로, 싸움은 같은 입력(공격·방어·구르기)으로.
    /// 자리는 데이터 좌표(지역 그림의 픽셀, Player.Pos × scale)다.
    /// </summary>
    public partial class AreaScene
    {
        public struct BotFoe
        {
            public Vector2 Pos;
            public float Hp, MaxHp, Radius;
            public bool Eater, Attacking;
            /// <summary>막을 수 없는 공격(붉은 예고)을 준비 중이거나 내고 있다.</summary>
            public bool Unblockable;
            /// <summary>자세가 무너져 있다(큰 빈틈).</summary>
            public bool Broken;
            /// <summary>공격이 닿기까지 남은 프레임(준비 중일 때만, 아니면 큰 수).</summary>
            public int ToActive;
            /// <summary>그 공격이 닿는 거리(사거리 + 내딛기, 데이터 좌표).</summary>
            public float AttackReach;
            /// <summary>지금 쓰는(또는 마지막에 쓴) 기술 이름.</summary>
            public string MoveId;
            public EaterMode Mode;
            public string Name;
        }

        public Vector2 BotHere => Player.Pos * Data.scale;

        /// <summary>확인·녹화용: 주인공을 데이터 좌표 at 에 세운다. 곁의 동료도 함께 옮긴다(들머리에서 먼 자리의 장면).</summary>
        public void BotPlaceAt(Vector2 at)
        {
            Player.Pos = Sim(at.x, at.y);
            foreach (Enemy e in _enemies) if (e.Ally != null) e.State.Pos = Player.Pos + new Vector2(-40f, -24f);
        }
        public float BotScale => Data.scale;

        public ActorView BotActor(string id) => _actors.Find(a => a.Data.id == id);

        public SpellEnv BotEnv(ActorData a) => EnvOf(a);

        /// <summary>그 물건 쪽을 겨누고 점화를 쓴다(Q 를 짧게 눌렀다 뗀 것과 같다). 붙었으면 참.</summary>
        public bool BotIgnite(string id)
        {
            ActorView a = BotActor(id);
            if (a == null) return false;
            Vector2 to = a.Pos - Player.Pos;
            if (to.sqrMagnitude > 1f) _aim = to.normalized;
            TryIgnite(ChargeStage.Blue);
            return _game.World.Has("lit_" + id);
        }

        /// <summary>살아 있는 들짐승들(대련 상대는 빼고).</summary>
        public List<BotFoe> BotFoes()
        {
            var list = new List<BotFoe>();
            foreach (Enemy e in _enemies)
            {
                if (e.Gone || e.Spar != null || e.Ally != null || e.State.State == FighterStateKind.Dead) continue;
                list.Add(new BotFoe
                {
                    Pos = e.State.Pos * Data.scale, Hp = e.State.Hp, MaxHp = e.State.MaxHp, Radius = e.State.Radius * Data.scale,
                    Eater = e.Eater != null, Mode = e.Eater != null ? e.Eater.Mode : EaterMode.Fight,
                    Attacking = e.State.State == FighterStateKind.Attack, Name = e.Def != null ? e.Def.id : "",
                    Unblockable = e.State.State == FighterStateKind.Attack && e.State.Move != null && !e.State.Move.blockable,
                    ToActive = e.State.State == FighterStateKind.Attack && e.State.Move != null && e.State.Phase == MovePhase.Startup
                        ? e.State.Move.startup - e.State.Frame : 999,
                    AttackReach = e.State.Move != null ? (e.State.Move.reach + e.State.Move.lunge) * Data.scale : 0f,
                    MoveId = e.State.Move != null ? e.State.Move.id : "",
                    Broken = e.State.PoiseBroken,
                });
            }
            return list;
        }

        /// <summary>확인·녹화용: 자세가 있는 상대의 자세를 최대치의 frac 로 깎아 둔다(무너지는 순간을 찍으려고).</summary>
        public void BotWeakenPoise(float frac)
        {
            // 맞은 것처럼 깎는다(바로 다시 차지 않게 — 그냥 값을 바꾸면 첫 칼 전에 다시 찼다).
            foreach (Enemy e in _enemies) if (e.State.MaxPoise > 0f) e.State.DamagePoise(e.State.Poise - e.State.MaxPoise * frac);
        }

        public float BotHp => Player.Hp;
        public float BotMaxHp => Player.MaxHp;
        public bool BotDead => Player.State == FighterStateKind.Dead;
    }
}
