using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

namespace Arcana.World
{
    public enum SaveReadStatus
    {
        /// <summary>저장이 없다. 새 게임으로 가도 된다.</summary>
        None,
        /// <summary>온전한 판을 읽었다.</summary>
        Ok,
        /// <summary>가장 새 파일이 깨져 있어 이전 판(또는 임시 파일)으로 읽었다. 깨진 파일은 옆에 따로 두었다.</summary>
        Recovered,
        /// <summary>파일은 있는데 온전한 판이 하나도 없다. 깨진 파일은 옆에 따로 두었다.</summary>
        Lost,
        /// <summary>저장 폴더를 읽지 못했다. 저장이 없는 것과 다르다 — 새 게임으로 덮어쓰면 안 된다.</summary>
        Unreadable,
    }

    public struct SaveRead
    {
        public SaveReadStatus Status;
        public string Body;
        public long Serial;
        /// <summary>읽은 칸의 경로(여러 칸 가운데 골랐을 때).</summary>
        public string Path;
    }

    /// <summary>
    /// 저장 파일을 쓰고 읽는 규칙(docs/02-systems.md 12.2절의 위험 목록). 내용이 무엇인지는 모른다 — 글자 뭉치를 받아 온전하게 남긴다.
    ///  - 파일 첫 줄에 일련번호와 내용 검사값을 적는다. 읽을 때 검사를 통과한 것 가운데 번호가 가장 큰 것을 고른다.
    ///  - 임시 파일에 다 쓰고 → 다시 읽어 검사하고 → 그 뒤에 바꿔 넣는다. 바꾸기 전의 판은 .bak 으로 한 벌 남긴다.
    ///  - 깨진 파일은 지우지 않고 .corrupt 로 옮겨 둔다.
    ///  - 폴더를 못 읽는 것과 저장이 없는 것을 구분한다.
    /// </summary>
    public static class SaveStore
    {
        private const string Magic = "ARCANA-SAVE";
        private const int Format = 1;

        public static string Checksum(string body)
        {
            // FNV-1a 32비트. 암호가 아니라 "쓰다 만 파일"을 가려내는 용도다.
            uint h = 2166136261;
            foreach (byte b in Encoding.UTF8.GetBytes(body))
            {
                h ^= b;
                h *= 16777619;
            }
            return h.ToString("x8", CultureInfo.InvariantCulture);
        }

        public static string Pack(string body, long serial) => $"{Magic} {Format} {serial} {Checksum(body)}\n{body}";

        /// <summary>파일 내용을 풀어 본다. 검사를 통과하지 못하면 false.</summary>
        public static bool Unpack(string text, out string body, out long serial)
        {
            body = "";
            serial = 0;
            if (string.IsNullOrEmpty(text)) return false;
            if (text.StartsWith(Magic + " ", StringComparison.Ordinal))
            {
                int nl = text.IndexOf('\n');
                if (nl < 0) return false;
                string[] head = text.Substring(0, nl).Trim().Split(' ');
                if (head.Length != 4 || head[1] != Format.ToString(CultureInfo.InvariantCulture)) return false;
                if (!long.TryParse(head[2], NumberStyles.Integer, CultureInfo.InvariantCulture, out serial)) return false;
                body = text.Substring(nl + 1);
                return head[3] == Checksum(body) && body.Length > 0;
            }
            // 머리줄이 생기기 전의 저장(통째로 JSON 하나). 번호 0 으로 치고 읽는다. 쓰다 만 것만 걸러 낸다.
            string t = text.Trim();
            if (t.Length < 2 || t[0] != '{' || t[t.Length - 1] != '}') return false;
            body = text;
            return true;
        }

        private static bool TryFile(string path, out string body, out long serial, out bool exists)
        {
            body = "";
            serial = 0;
            exists = File.Exists(path);
            if (!exists) return false;
            string text;
            try { text = File.ReadAllText(path, Encoding.UTF8); }
            catch (IOException) { return false; }
            return Unpack(text, out body, out serial);
        }

        /// <summary>깨진 파일을 지우지 않고 옆에 따로 둔다(.corrupt, 이미 있으면 .corrupt2, .corrupt3 …).</summary>
        private static void SetAside(string path)
        {
            string to = path + ".corrupt";
            for (int i = 2; File.Exists(to) && i < 100; i++) to = path + ".corrupt" + i.ToString(CultureInfo.InvariantCulture);
            try { File.Move(path, to); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        /// <summary>
        /// 한 칸을 읽는다. 본 파일·이전 판(.bak)·임시 파일(.tmp) 가운데 검사를 통과하고 번호가 가장 큰 것을 고른다.
        /// 임시 파일이 가장 새 온전한 판이면(바꿔 넣기 직전에 꺼진 경우) 그것을 본 파일로 올린다. 온전한 판이 있으면 임시 파일은 지운다.
        /// </summary>
        public static SaveRead Read(string path)
        {
            var result = new SaveRead { Status = SaveReadStatus.None, Body = "", Path = path };
            try
            {
                string dir = Path.GetDirectoryName(path);
                if (!string.IsNullOrEmpty(dir))
                {
                    if (!Directory.Exists(dir)) return result;
                    Directory.GetFiles(dir, "*.json");      // 폴더를 읽을 수 없으면 여기서 던진다
                }
                string bak = path + ".bak", tmp = path + ".tmp";
                bool okMain = TryFile(path, out string bMain, out long sMain, out bool hasMain);
                bool okBak = TryFile(bak, out string bBak, out long sBak, out bool hasBak);
                bool okTmp = TryFile(tmp, out string bTmp, out long sTmp, out bool hasTmp);
                if (!hasMain && !hasBak && !hasTmp) return result;

                // 번호가 같으면 본 파일 > 이전 판 > 임시 파일 순으로 믿는다.
                int pick = -1;
                long best = long.MinValue;
                if (okTmp && sTmp > best) { best = sTmp; pick = 2; }
                if (okBak && sBak >= best) { best = sBak; pick = 1; }
                if (okMain && sMain >= best) { best = sMain; pick = 0; }

                if (hasMain && !okMain) SetAside(path);
                if (pick < 0)
                {
                    if (hasBak) SetAside(bak);
                    if (hasTmp) SetAside(tmp);
                    result.Status = SaveReadStatus.Lost;
                    return result;
                }
                result.Serial = best;
                result.Body = pick == 0 ? bMain : pick == 1 ? bBak : bTmp;
                // 본 파일이 깨져 있었을 때만 "이전 판으로 읽었다"고 알린다. 바꿔 넣기 직전에 꺼진 것(임시 파일이 가장 새 판)은 탓하지 않는다.
                result.Status = hasMain && !okMain ? SaveReadStatus.Recovered : SaveReadStatus.Ok;
                if (pick == 2)
                {
                    // 다 쓰고 검사까지 마친 임시 파일이다: 지금 판을 이전 판으로 남기고 본 파일로 올린다.
                    if (okMain) File.Copy(path, bak, true);
                    File.Copy(tmp, path, true);
                }
                if (hasTmp && File.Exists(tmp)) File.Delete(tmp);
                return result;
            }
            catch (UnauthorizedAccessException) { result.Status = SaveReadStatus.Unreadable; return result; }
            catch (IOException) { result.Status = SaveReadStatus.Unreadable; return result; }
        }

        /// <summary>여러 칸 가운데 번호가 가장 큰 온전한 판을 읽는다(자동 저장 두 칸, 손으로 한 기록 세 칸).</summary>
        public static SaveRead ReadNewest(IEnumerable<string> paths)
        {
            var best = new SaveRead { Status = SaveReadStatus.None, Body = "" };
            bool lost = false, recovered = false;
            foreach (string p in paths)
            {
                SaveRead r = Read(p);
                if (r.Status == SaveReadStatus.Unreadable) return r;
                if (r.Status == SaveReadStatus.Lost) { lost = true; continue; }
                if (r.Status == SaveReadStatus.None) continue;
                recovered |= r.Status == SaveReadStatus.Recovered;
                if (best.Status == SaveReadStatus.None || r.Serial > best.Serial) best = r;
            }
            if (best.Status == SaveReadStatus.None) { best.Status = lost ? SaveReadStatus.Lost : SaveReadStatus.None; return best; }
            if (lost || recovered) best.Status = SaveReadStatus.Recovered;
            return best;
        }

        /// <summary>그 칸에 적힌 번호(온전한 판이 없으면 −1). 파일을 옮기거나 고치지 않는다.</summary>
        public static long SerialOf(string path)
        {
            try
            {
                long best = -1;
                foreach (string p in new[] { path, path + ".bak", path + ".tmp" })
                    if (TryFile(p, out _, out long s, out _) && s > best) best = s;
                return best;
            }
            catch (UnauthorizedAccessException) { return -1; }
            catch (IOException) { return -1; }
        }

        /// <summary>여러 칸 가운데 다음에 덮어쓸 칸: 빈 칸이 있으면 그 칸, 없으면 번호가 가장 작은(가장 오래된) 칸.</summary>
        public static string OldestSlot(IList<string> paths)
        {
            string pick = paths[0];
            long low = long.MaxValue;
            foreach (string p in paths)
            {
                long s = SerialOf(p);
                if (s < 0) return p;
                if (s < low) { low = s; pick = p; }
            }
            return pick;
        }

        /// <summary>
        /// 쓴다: 임시 파일에 쓰고 → 다시 읽어 검사하고 → 지금의 온전한 판을 .bak 으로 남기고 → 바꿔 넣는다.
        /// 지금 있는 파일이 깨져 있으면 .bak 을 덮지 않고(온전한 이전 판을 지키려고) 깨진 파일을 옆에 둔다.
        /// </summary>
        public static bool Write(string path, string body, long serial, out string error)
        {
            error = "";
            string tmp = path + ".tmp";
            try
            {
                string dir = Path.GetDirectoryName(path);
                if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
                File.WriteAllText(tmp, Pack(body, serial), new UTF8Encoding(false));
                if (!Unpack(File.ReadAllText(tmp, Encoding.UTF8), out string back, out long backSerial) || back != body || backSerial != serial)
                {
                    error = "쓴 것을 다시 읽어 보니 온전하지 않다";
                    File.Delete(tmp);
                    return false;
                }
                if (File.Exists(path))
                {
                    if (TryFile(path, out _, out _, out _)) File.Copy(path, path + ".bak", true);
                    else SetAside(path);
                }
                File.Copy(tmp, path, true);
                File.Delete(tmp);
                return true;
            }
            catch (UnauthorizedAccessException e) { error = e.Message; return false; }
            catch (IOException e) { error = e.Message; return false; }
        }
    }
}
