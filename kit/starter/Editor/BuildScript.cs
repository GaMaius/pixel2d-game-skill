using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Arcana.EditorTools
{
    /// <summary>
    /// 명령줄 빌드. 결과물: 프로젝트 폴더 곁의 builds/Arcana.exe
    /// 사용: unity build &lt;프로젝트&gt; --target StandaloneWindows64 --execute-method Arcana.EditorTools.BuildScript.BuildWindows
    /// </summary>
    public static class BuildScript
    {
        [MenuItem("Arcana/Build Windows")]
        public static void BuildWindows()
        {
            string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "../builds"));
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
            if (options.scenes.Length == 0)
                options.scenes = AssetDatabase.FindAssets("t:Scene", new[] { "Assets" }).Select(AssetDatabase.GUIDToAssetPath).Take(1).ToArray();
            BuildReport report = BuildPipeline.BuildPlayer(options);
            Debug.Log($"BUILD {report.summary.result} size={report.summary.totalSize} errors={report.summary.totalErrors} -> {options.locationPathName}");
            if (report.summary.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(1);
        }
    }
}
