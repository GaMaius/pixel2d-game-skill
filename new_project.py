"""새 2D 도트 게임의 시작 뼈대를 Unity 프로젝트에 놓는다(pixel2d-game 스킬의 0~1단계).

먼저 빈 프로젝트를 만든다(2D URP):
    unity projects create <이름> --output-dir <부모 폴더> --editor-version <버전> --template 2d --no-cloud
그다음:
    python new_project.py <이름> <프로젝트 폴더>          예: python new_project.py Lumen ../Lumen
    python new_project.py <이름> <프로젝트 폴더> --check   놓지 않고 무엇을 놓을지만 보여 준다

놓는 것(<프로젝트>/Assets/<이름>/ 아래):
    Scripts/Game/          StarterRoot·StarterArt(시작 화면), Draw, asmdef
    Scripts/Game/Light/    빛의 표준 네 파일(LightProfile·LightField·CastShadow·PostLook)
    Editor/                BuildScript, asmdef
  <프로젝트>/Assets/Resources/Shaders/   LightMultiply·LightAdd
  <프로젝트>/CLAUDE.md, docs/00-direction.md(기획서 양식)

이름 바꾸기: 파일 안의 "Arcana" 를 <이름>으로 바꾼다(네임스페이스, 묶음 이름, 빌드 결과물).
빛의 코드와 Draw 는 tools/unity/Runtime 에서 가져온다.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "kit", "starter")
RUNTIME = os.path.join(HERE, "tools", "unity", "Runtime")

# (원본, 프로젝트 안의 자리). {N} = 게임 이름.
FILES = [
    (os.path.join(KIT, "Scripts", "Game", "StarterRoot.cs"), "Assets/{N}/Scripts/Game/StarterRoot.cs"),
    (os.path.join(KIT, "Scripts", "Game", "StarterArt.cs"), "Assets/{N}/Scripts/Game/StarterArt.cs"),
    (os.path.join(KIT, "Scripts", "Game", "Arcana.Game.asmdef"), "Assets/{N}/Scripts/Game/{N}.Game.asmdef"),
    (os.path.join(KIT, "Editor", "BuildScript.cs"), "Assets/{N}/Editor/BuildScript.cs"),
    (os.path.join(KIT, "Editor", "Arcana.Editor.asmdef"), "Assets/{N}/Editor/{N}.Editor.asmdef"),
    (os.path.join(RUNTIME, "Draw.cs"), "Assets/{N}/Scripts/Game/Draw.cs"),
    (os.path.join(RUNTIME, "Light", "LightProfile.cs"), "Assets/{N}/Scripts/Game/Light/LightProfile.cs"),
    (os.path.join(RUNTIME, "Light", "LightField.cs"), "Assets/{N}/Scripts/Game/Light/LightField.cs"),
    (os.path.join(RUNTIME, "Light", "CastShadow.cs"), "Assets/{N}/Scripts/Game/Light/CastShadow.cs"),
    (os.path.join(RUNTIME, "Light", "PostLook.cs"), "Assets/{N}/Scripts/Game/Light/PostLook.cs"),
    (os.path.join(RUNTIME, "Light", "LightMultiply.shader"), "Assets/Resources/Shaders/LightMultiply.shader"),
    (os.path.join(RUNTIME, "Light", "LightAdd.shader"), "Assets/Resources/Shaders/LightAdd.shader"),
    (os.path.join(KIT, "CLAUDE.md"), "CLAUDE.md"),
    (os.path.join(HERE, "skill", "pixel2d-game", "references", "planning-template.md"), "docs/00-direction.md"),
]


def rename(text, name):
    """파일 안의 Arcana 를 게임 이름으로. 셰이더 이름("Arcana/LightMultiply")도 함께 바뀌지만 코드는 Resources 경로로 읽으므로 괜찮다."""
    return re.sub(r"\bArcana\b", name, text)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    if len(args) != 2 or not re.fullmatch(r"[A-Z][A-Za-z0-9]*", args[0]):
        print(__doc__)
        print("이름은 영문 대문자로 시작하는 낱말 하나(예: Lumen).")
        sys.exit(2)
    name, project = args[0], os.path.abspath(args[1])
    if not os.path.isdir(os.path.join(project, "Assets")) or not os.path.isdir(os.path.join(project, "ProjectSettings")):
        print(f"Unity 프로젝트가 아니다(Assets·ProjectSettings 가 없다): {project}")
        sys.exit(1)
    manifest = os.path.join(project, "Packages", "manifest.json")
    packages = io.open(manifest, encoding="utf-8").read() if os.path.exists(manifest) else ""
    for need in ("com.unity.render-pipelines.universal", "com.unity.inputsystem"):
        if need not in packages:
            print(f"경고: Packages/manifest.json 에 {need} 가 없다. 2D URP 템플릿으로 만든 프로젝트인지 본다.")
    placed = 0
    for src, rel in FILES:
        dst = os.path.join(project, rel.replace("{N}", name))
        if not os.path.exists(src):
            print("없음(건너뜀):", src)
            continue
        text = rename(io.open(src, encoding="utf-8").read(), name)
        if os.path.exists(dst) and io.open(dst, encoding="utf-8").read() == text:
            continue
        placed += 1
        print(("놓을 것 " if check else "놓음 ") + os.path.relpath(dst, project))
        if not check:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            io.open(dst, "w", encoding="utf-8", newline="\n").write(text)
    print(f"{'놓을' if check else '놓은'} 파일 {placed}개 → {project}")
    if not check:
        print("다음: unity build", project, "--target StandaloneWindows64 --execute-method", f"{name}.EditorTools.BuildScript.BuildWindows")
        print(f"       {project}/builds/{name}.exe -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 -kitShot <폴더>")


if __name__ == "__main__":
    main()
