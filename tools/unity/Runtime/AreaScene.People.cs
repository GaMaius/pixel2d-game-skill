using System.Collections.Generic;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    // 떠나는 사람(2026-12-02): 장면을 다시 지을 때 조건이 끝난 사람을 잠깐 세워 옅어지며 물러나게 한다(GameRoot.ReloadArea 가 부른다).
    public partial class AreaScene
    {
        /// <summary>지금 서 있는 사람들(그림이 있고 물건이 아닌 것). 장면을 다시 짓기 전에 물어 두었다가, 사라진 사람을 떠나는 모습으로 잇는다.</summary>
        public List<ActorData> People()
        {
            var list = new List<ActorData>();
            foreach (ActorView a in _actors)
                if (!string.IsNullOrEmpty(a.Data.sprite) && string.IsNullOrEmpty(a.Data.prop) && string.IsNullOrEmpty(a.Data.ignite)) list.Add(a.Data);
            return list;
        }

        /// <summary>
        /// 다시 지은 장면에서 조건이 끝나 빠진 사람을 잠깐 세워 떠나보낸다. 같은 사람이 같은 자리에 다른 이름으로 서 있으면(대사만 바뀐 것) 하지 않는다.
        /// 떠나는 쪽은 가장 가까운 나가는 문이다.
        /// </summary>
        public void ShowLeavers(List<ActorData> before)
        {
            foreach (ActorData was in before)
            {
                bool still = false;
                foreach (ActorView a in _actors)
                    if (a.Data.id == was.id || (a.Data.sprite == was.sprite && !string.IsNullOrEmpty(a.Data.sprite))) { still = true; break; }
                if (still) continue;
                Vector2 pos = Sim(was.x, was.y), door = pos + Vector2.down * 100f;
                float best = float.MaxValue;
                foreach (ExitData ex in Data.exits)
                {
                    Vector2 c = ex.rect.ToRect().center * _unit;
                    if ((c - pos).sqrMagnitude < best) { best = (c - pos).sqrMagnitude; door = c; }
                }
                var view = new GameObject("Leaver_" + was.id).AddComponent<ActorView>();
                view.transform.SetParent(transform, false);
                view.Init(was, pos, _unit);
                view.Refresh(false, false);
                view.Leave(door);
            }
        }
    }
}
