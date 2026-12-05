using System;
using System.IO;
using Unity.Collections;
using UnityEditor;
using UnityEditor.Media;
using UnityEngine;

namespace Arcana.EditorTools
{
    /// <summary>
    /// 트레일러 영상 묶기: tools/trailer/make_trailer.py 가 만든 프레임(frames/00000.jpg …, 30fps)과 소리(soundtrack.wav, 48kHz 두 채널)를
    /// H.264 + AAC 의 MP4 하나로 묶는다. 이 PC 에는 ffmpeg 가 없어서 유니티 편집기에 든 MediaEncoder(윈도우 미디어 파운데이션)를 쓴다.
    /// 사용: unity run ArcanaUnity -executeMethod Arcana.EditorTools.TrailerEncoder.Encode -trailerDir &lt;폴더&gt; [-trailerOut &lt;파일&gt;] [-trailerMbps 40]
    /// 목표 비트레이트를 정해 준다(기본 40Mbps, H.264 High). VideoBitrateMode.High 에만 맡기면 4.5Mbps 남짓이라, 화면 전체가 흐르는
    /// 걷는 장면에서 풀밭의 잔무늬가 뭉개져 허옇게 씻겼다(원본 프레임과 평균 차 18). 16Mbps 로도 같았고 40Mbps 에서 6 아래로 내려왔다
    /// (2026-11-24). 멈춘 글 판에서는 인코더가 덜 써서 파일이 목표만큼 커지지 않는다.
    /// </summary>
    public static class TrailerEncoder
    {
        private const int Fps = 30;
        private const int Rate = 48000;

        public static void Encode()
        {
            string[] args = Environment.GetCommandLineArgs();
            string dir = Arg(args, "-trailerDir");
            if (dir == null) throw new ArgumentException("-trailerDir <폴더> 가 없다");
            string output = Arg(args, "-trailerOut") ?? Path.Combine(dir, "arcana_trailer.mp4");
            string framesDir = Path.Combine(dir, "frames");
            string[] frames = Directory.GetFiles(framesDir, "*.jpg");
            Array.Sort(frames, StringComparer.Ordinal);
            if (frames.Length == 0) throw new InvalidOperationException("프레임이 없다: " + framesDir);
            float[] audio = ReadWav(Path.Combine(dir, "soundtrack.wav"), out int channels, out int rate);
            if (rate != Rate || channels != 2) throw new InvalidOperationException($"소리는 {Rate}Hz 두 채널이어야 한다({rate}Hz {channels}채널)");

            var probe = new Texture2D(2, 2);
            probe.LoadImage(File.ReadAllBytes(frames[0]));
            int w = probe.width, h = probe.height;
            uint mbps = uint.TryParse(Arg(args, "-trailerMbps"), out uint m) && m > 0 ? m : 40u;
            var h264 = new H264EncoderAttributes { gopSize = 30, numConsecutiveBFrames = 2, profile = VideoEncodingProfile.H264High };
            var video = new VideoTrackEncoderAttributes(h264)
            {
                frameRate = new MediaRational(Fps), width = (uint)w, height = (uint)h, includeAlpha = false,
                bitRateMode = VideoBitrateMode.High, targetBitRate = mbps * 1000000u,
            };
            var sound = new AudioTrackAttributes { sampleRate = new MediaRational(Rate), channelCount = 2, language = "ko" };
            int perFrame = Rate / Fps;                         // 한 프레임의 소리(채널마다)
            var frame = new Texture2D(w, h, TextureFormat.RGBA32, false);
            if (File.Exists(output)) File.Delete(output);
            using (var encoder = new MediaEncoder(output, video, sound))
            using (var buffer = new NativeArray<float>(perFrame * 2, Allocator.Persistent))
            {
                var chunk = new float[perFrame * 2];
                for (int i = 0; i < frames.Length; i++)
                {
                    probe.LoadImage(File.ReadAllBytes(frames[i]));
                    frame.SetPixels32(probe.GetPixels32());
                    frame.Apply(false);
                    encoder.AddFrame(frame);
                    int start = i * perFrame * 2;
                    for (int k = 0; k < chunk.Length; k++) chunk[k] = start + k < audio.Length ? audio[start + k] : 0f;
                    buffer.CopyFrom(chunk);
                    encoder.AddSamples(buffer);
                    if (i % 300 == 0) Debug.Log($"트레일러 묶기: {i}/{frames.Length}");
                }
            }
            Debug.Log($"트레일러를 썼다: {output} ({frames.Length}프레임, {frames.Length / (float)Fps:0.0}초, {w}×{h})");
        }

        private static string Arg(string[] args, string name)
        {
            int i = Array.IndexOf(args, name);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
        }

        /// <summary>16비트 PCM WAV 를 -1~1 의 엇갈린(채널 번갈아) 표본으로.</summary>
        private static float[] ReadWav(string path, out int channels, out int rate)
        {
            byte[] b = File.ReadAllBytes(path);
            channels = 0; rate = 0;
            int pos = 12, bits = 16;
            while (pos + 8 <= b.Length)
            {
                string id = System.Text.Encoding.ASCII.GetString(b, pos, 4);
                int size = BitConverter.ToInt32(b, pos + 4);
                if (id == "fmt ")
                {
                    channels = BitConverter.ToInt16(b, pos + 10);
                    rate = BitConverter.ToInt32(b, pos + 12);
                    bits = BitConverter.ToInt16(b, pos + 22);
                }
                else if (id == "data")
                {
                    if (bits != 16) throw new InvalidOperationException("16비트 WAV 만 읽는다");
                    int n = size / 2;
                    var s = new float[n];
                    for (int i = 0; i < n; i++) s[i] = BitConverter.ToInt16(b, pos + 8 + i * 2) / 32768f;
                    return s;
                }
                pos += 8 + size + (size & 1);
            }
            throw new InvalidOperationException("WAV 의 data 가 없다: " + path);
        }
    }
}
