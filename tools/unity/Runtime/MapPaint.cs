using System;
using System.Collections.Generic;
using Arcana.World;
using UnityEngine;

namespace Arcana.Game
{
    /// <summary>
    /// 수첩의 지도를 "손으로 그린 지도"처럼 칠한다(2026-12-02, 사용자: "지도 퀄리티를 올려야").
    /// 전에는 타일마다 지형 색을 한 칸씩 칠한 색 덩어리였다. 이제:
    ///  - 색은 양피지 쪽으로 눌러(세피아) 종이 위의 물감처럼, 종이결(잔 얼룩)을 얹는다.
    ///  - 길·풀·물·벼랑·건물의 경계에 잉크 선을 긋는다. 벼랑은 빗금으로 메운다.
    ///  - 들은 얘기로만 아는 곳은 옅게, 빗금으로. 모르는 곳은 빈 종이.
    ///  - 건물·나무·길등·우물을 작은 그림 기호로 찍는다(가 본 데만).
    ///  - 지금 선 자리는 잉크 테를 두른 붉은 마름모.
    /// 그림은 타일 한 칸 = k 픽셀로 그린다(왼쪽 아래가 원점).
    /// </summary>
    public static class MapPaint
    {
        public static readonly Color Paper = new Color(0.93f, 0.89f, 0.78f);
        private static readonly Color Ink = new Color(0.27f, 0.19f, 0.13f);

        private static int Group(string t)
        {
            switch (t)
            {
                case "grass": case "drygrass": return 1;
                case "wheat": return 2;
                case "dirt": case "sand": case "cobble": case "flagstone": return 3;
                case "water": return 4;
                case "roof_tile": case "roof_thatch": case "wall_timber": case "wall_stone": return 5;
                default: return 0;      // 벼랑과 그 밖
            }
        }

        private static float Hash(int x, int y)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263);
                h = (h ^ (h >> 13)) * 1274126177u;
                return ((h ^ (h >> 16)) & 0xffff) / 65535f;
            }
        }

        private static Color Sepia(Color c)
        {
            float lum = c.r * 0.3f + c.g * 0.59f + c.b * 0.11f;
            var s = new Color(0.90f * lum * 1.25f, 0.80f * lum * 1.25f, 0.62f * lum * 1.25f);
            return Color.Lerp(c, s, 0.42f);
        }

        /// <summary>state(c): 0 모름, 1 들은 얘기, 2 걸어 본 곳.</summary>
        public static Color[] Basin(TileMapData map, int k, Func<int, int> state, Func<string, Color> terrainColor,
            IEnumerable<PlacedData> objects, float tile, Vector2? player)
        {
            int w = map.Width, h = map.Height, W = w * k, H = h * k;
            var px = new Color[W * H];
            var grp = new int[w * h];
            for (int r = 0; r < h; r++) for (int c = 0; c < w; c++) grp[r * w + c] = Group(map.TerrainAt(c, r));
            for (int r = 0; r < h; r++)
            for (int c = 0; c < w; c++)
            {
                int st = state(c), g = grp[r * w + c];
                Color baseCol = Paper;
                if (st > 0)
                {
                    Color t = Sepia(terrainColor(map.TerrainAt(c, r)));
                    if (g == 0) t = new Color(0.70f, 0.62f, 0.50f);           // 벼랑: 종이보다 짙은 흙빛(빗금은 아래에서)
                    baseCol = Color.Lerp(t, Paper, st == 2 ? 0.10f : 0.68f);
                }
                bool edgeR = st > 0 && c + 1 < w && state(c + 1) > 0 && grp[r * w + c + 1] != g;
                bool edgeD = st > 0 && r + 1 < h && grp[(r + 1) * w + c] != g;
                float inkA = st == 2 ? 0.55f : 0.22f;
                for (int dy = 0; dy < k; dy++)
                for (int dx = 0; dx < k; dx++)
                {
                    int x = c * k + dx, y = (h - 1 - r) * k + dy;
                    Color col = baseCol;
                    // 종이결
                    float n = Hash(x, y);
                    col *= 0.975f + n * 0.05f;
                    // 빗금: 벼랑(짙게), 들은 얘기로만 아는 곳(옅게)
                    if (st > 0 && g == 0 && (x + y) % 9 == 0) col = Color.Lerp(col, Ink, st == 2 ? 0.22f : 0.10f);       // 성기게: 촘촘하면 줄여 볼 때 바둑판이 된다
                    else if (st == 1 && (x - y + 4096) % 7 == 0) col = Color.Lerp(col, Ink, 0.10f);
                    // 물결
                    if (st == 2 && g == 4 && (y % 5 == 0) && ((x + (y / 5) * 3) % 9 < 5)) col = Color.Lerp(col, Color.white, 0.25f);
                    // 잉크 경계: 칸의 오른쪽 끝·아래 끝 픽셀
                    if ((edgeR && dx == k - 1) || (edgeD && dy == 0)) col = Color.Lerp(col, Ink, inkA);
                    col.a = 1f;
                    px[y * W + x] = col;
                }
            }
            // 기호: 가 본 데만.
            if (objects != null)
            {
                foreach (PlacedData o in objects)
                {
                    int c = Mathf.FloorToInt(o.x / tile);
                    if (c < 0 || c >= w || state(c) < 2) continue;
                    int x = Mathf.RoundToInt(o.x / tile * k), y = Mathf.RoundToInt(o.y / tile * k);
                    string kd = o.kind ?? "";
                    if (kd.StartsWith("bld_") || kd == "inn" || kd == "house" || kd == "shelter") Stamp(px, W, H, x, y, House);
                    else if (kd == "tree") Stamp(px, W, H, x, y, Tree);
                    else if (kd.StartsWith("lamp_")) Stamp(px, W, H, x, y, kd == "lamp_lit" ? LampLit : Lamp);
                    else if (kd == "well" || kd == "shrine" || kd == "signpost") Stamp(px, W, H, x, y, Mark);
                }
            }
            if (player.HasValue) Stamp(px, W, H, Mathf.RoundToInt(player.Value.x), Mathf.RoundToInt(player.Value.y) - 5, Here);
            return px;
        }

        // 기호: 맨 아랫줄의 가운데가 그 물건의 밑동. '#' 잉크, 'r' 지붕(붉은 흙빛), 'w' 벽(밝은 종이), 'g' 잎, 'y' 불빛, 'R' 붉은 점, '.' 비움.
        private static readonly string[] House =
        {
            "....#....",
            "...#r#...",
            "..#rrr#..",
            ".#rrrrr#.",
            "#########",
            ".#wwwww#.",
            ".#ww#ww#.",
            ".#######.",
        };
        private static readonly string[] Tree =
        {
            ".#g#.",
            "#ggg#",
            "#ggg#",
            ".###.",
            "..#..",
        };
        private static readonly string[] Lamp = { ".#.", "###", ".#.", ".#." };
        private static readonly string[] LampLit = { ".y.", "y#y", ".y.", ".#." };
        private static readonly string[] Mark = { "###", "#w#", "###" };
        private static readonly string[] Here =
        {
            "....#....",
            "...#R#...",
            "..#RRR#..",
            ".#RRRRR#.",
            "#RRRRRRR#",
            ".#RRRRR#.",
            "..#RRR#..",
            "...#R#...",
            "....#....",
        };

        // 리오의 표시 — 반쯤 잠긴 해(리오: "그건 제 표시예요. 해 지는 데까지 그릴 거니까요", 2026-12-03).
        // 위는 둥근 반쪽 해, 가운데 줄은 물낯, 밑은 물에 비친 해(줄마다 짧아지는 가로 금). 색은 있는 'y' 와 잉크뿐(팔레트 하나).
        // 2026-12-03 둘러보기 화면: 밑을 잉크 톱니로 그렸더니 빗처럼, 세로로 이은 금은 버섯 대처럼 읽혀서 띄운 가로 금으로.
        private static readonly string[] RioSunRows =
        {
            "....###....",
            "..##yyy##..",
            ".#yyyyyyy#.",
            "#yyyyyyyyy#",
            "###########",
            "..yyyyyyy..",
            "...........",
            "....yyy....",
        };

        /// <summary>
        /// 리오가 그린 종이의 오른쪽 아래 귀퉁이(edgeCol = 그 종이가 끝나는 칸)에 종이 바탕과 잉크 테를 깔고 해를 찍는다.
        /// 한 글자를 s×s 픽셀로 — 수첩에서 0.3~0.5배로 줄어도 선이 남게. 바탕을 먼저 깔아 빗금·밭에 묻히지 않게.
        /// </summary>
        public static void RioSun(Color[] px, int W, int H, int k, int edgeCol, int s)
        {
            int rw = RioSunRows[0].Length * s, rh = RioSunRows.Length * s, pad = s, edge = Mathf.Max(2, s / 3);
            int x1 = Mathf.Min(edgeCol * k, W) - 2 * k, x0 = x1 - rw - 2 * pad;
            int y0 = 5 * k, y1 = Mathf.Min(H, y0 + rh + 2 * pad);   // 지도 창이 종이 밑 몇 줄을 가려 2k 에서는 테의 아래가 잘렸다(2026-12-03)
            for (int y = y0; y < y1; y++)
                for (int x = Mathf.Max(0, x0); x < x1; x++)
                    px[y * W + x] = x - x0 < edge || x1 - 1 - x < edge || y - y0 < edge || y1 - 1 - y < edge ? Ink : Paper;
            Stamp(px, W, H, x0 + pad + rw / 2, y0 + pad, RioSunRows, s);
        }

        /// <summary>기호를 찍는다. s = 한 글자의 픽셀 수(1 이면 예전과 픽셀이 같다).</summary>
        private static void Stamp(Color[] px, int W, int H, int cx, int by, string[] rows, int s = 1)
        {
            int rh = rows.Length, rw = rows[0].Length;
            for (int j = 0; j < rh; j++)
            for (int i = 0; i < rw; i++)
            {
                char ch = rows[j][i];
                if (ch == '.') continue;
                Color col;
                switch (ch)
                {
                    case 'r': col = new Color(0.66f, 0.33f, 0.24f); break;
                    case 'w': col = new Color(0.95f, 0.91f, 0.80f); break;
                    case 'g': col = new Color(0.42f, 0.52f, 0.30f); break;
                    case 'y': col = new Color(0.96f, 0.78f, 0.34f); break;
                    case 'R': col = new Color(0.80f, 0.20f, 0.15f); break;
                    default: col = Ink; break;
                }
                for (int dy = 0; dy < s; dy++)
                for (int dx = 0; dx < s; dx++)
                {
                    int x = cx - rw * s / 2 + i * s + dx, y = by + (rh - 1 - j) * s + dy;
                    if (x < 0 || y < 0 || x >= W || y >= H) continue;
                    px[y * W + x] = col;
                }
            }
        }
    }
}
