using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Arcana.EditorTools
{
    /// <summary>명령줄 빌드용. 결과물: 저장소의 builds/unity/Arcana.exe</summary>
    public static class BuildScript
    {
        [MenuItem("Arcana/Build Windows")]
        public static void BuildWindows()
        {
            string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "../../builds/unity"));
            Directory.CreateDirectory(outDir);
            PlayerSettings.productName = "Arcana";
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            var options = new BuildPlayerOptions
            {
                scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
                locationPathName = Path.Combine(outDir, "Arcana.exe"),
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None,
            };
            if (options.scenes.Length == 0) options.scenes = new[] { "Assets/Scenes/SampleScene.unity" };
            BuildReport report = BuildPipeline.BuildPlayer(options);
            Debug.Log($"BUILD {report.summary.result} size={report.summary.totalSize} errors={report.summary.totalErrors} -> {options.locationPathName}");
            if (report.summary.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(1);
        }
    }
}
