using System.IO;
using Arcana.Game;
using Arcana.World;
using NUnit.Framework;
using UnityEngine;

namespace Arcana.Tests
{
    /// <summary>
    /// 한 화면으로 녹이기(docs/08-art-rules.md 3.6절): 서 있는 배치물은 발밑 그림자를 갖는다.
    /// 그림자가 없으면 물건이 땅에 닿지 않고 떠 보인다.
    /// </summary>
    public class HarmonyTests
    {
        private static TileCatalog Catalog() =>
            TileCatalog.Parse(File.ReadAllText(Path.Combine(Application.streamingAssetsPath, "data", "tiles.json")));

        [Test]
        public void StandingPropsHaveShadowData()
        {
            TileCatalog cat = Catalog();
            foreach (string id in new[] { "tree", "lamp_lit", "well", "cart", "barrel", "bench", "signpost" })
            {
                PropDef p = cat.Prop(id);
                Assert.IsNotNull(p, id);
                Assert.IsNotNull(p.shadow, id + ": shadow 가 없다");
                Assert.Greater(p.shadow[0], 0f, id);
            }
            Assert.IsTrue(cat.Prop("window_lit").shadow == null || cat.Prop("window_lit").shadow[0] <= 0f, "벽에 붙은 창은 그림자가 없다");
        }

        [Test]
        public void PropShadowIsDrawnUnderTheProp()
        {
            TileCatalog cat = Catalog();
            PropDef tree = cat.Prop("tree");
            var root = new GameObject("root");
            try
            {
                PropView v = PropView.Make(root.transform, tree, new Vector2(100f, 200f), false, 1, cat.dot);
                Assert.IsNotNull(v, "나무 그림을 읽지 못했다");
                Transform sh = v.transform.Find("Shadow");
                Assert.IsNotNull(sh, "그림자 오브젝트가 없다");
                var sr = sh.GetComponent<SpriteRenderer>();
                Assert.IsNotNull(sr.sprite, "그림자 그림이 없다");
                Assert.IsTrue(sr.enabled);
                Assert.Greater(sr.color.a, 0.15f);
                Debug.Log($"tree shadow: bounds {sr.bounds}, order {sr.sortingOrder}, color {sr.color}, body order {v.GetComponent<SpriteRenderer>().sortingOrder}");
                // 너비 = shadow[0] 점 × 한 점의 픽셀
                Assert.AreEqual(tree.shadow[0] * cat.dot, sr.bounds.size.x, 1.5f);
                Assert.Less(sr.sortingOrder, v.GetComponent<SpriteRenderer>().sortingOrder, "그림자는 물건보다 뒤");
                Assert.Greater(sr.sortingOrder, -32000 + 20, "그림자는 바닥 타일보다 앞");
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }
    }
}
