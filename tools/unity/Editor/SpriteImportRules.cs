using UnityEditor;
using UnityEngine;

namespace Arcana.EditorTools
{
    /// <summary>
    /// Resources/Sprites 아래의 그림은 도트 그림으로 임포트한다:
    /// 점 필터, 압축 없음, 밉맵 없음, 2의 거듭제곱으로 늘리지 않음.
    /// </summary>
    public class SpriteImportRules : AssetPostprocessor
    {
        private void OnPreprocessTexture()
        {
            string path = assetPath.Replace('\\', '/');
            if (path.Contains("/Resources/Backgrounds/"))
            {
                // 배경: 화면 한 장짜리 그림. 크기를 바꾸지 않고 그대로 쓴다.
                var bg = (TextureImporter)assetImporter;
                bg.textureType = TextureImporterType.Default;
                bg.filterMode = FilterMode.Bilinear;
                bg.mipmapEnabled = false;
                bg.textureCompression = TextureImporterCompression.Uncompressed;
                bg.npotScale = TextureImporterNPOTScale.None;
                bg.wrapMode = TextureWrapMode.Clamp;
                bg.maxTextureSize = 4096;
                return;
            }
            if (!path.Contains("/Resources/Sprites/") && !path.Contains("/Resources/Tiles/") && !path.Contains("/Resources/Props/") && !path.Contains("/Resources/UI/")) return;
            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Default;
            importer.filterMode = FilterMode.Point;
            importer.mipmapEnabled = false;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.alphaIsTransparency = true;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.maxTextureSize = 4096;
            // 법선 그림(*_n.png)은 색이 아니라 수다: sRGB 로 읽으면 기울기가 틀어진다.
            if (path.EndsWith("_n.png")) { importer.sRGBTexture = false; importer.alphaIsTransparency = false; }
        }
    }
}
