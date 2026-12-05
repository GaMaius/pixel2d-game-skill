"""스킬(pixel2d-game)을 Claude 의 스킬 폴더에 놓는다. 다시 돌리면 덮어쓴다(원본은 이 저장소의 skill/ 이다).

사용: python install_skill.py            → ~/.claude/skills/pixel2d-game/
      python install_skill.py --check    놓지 않고, 놓인 것과 다른 파일만 보여 준다
"""
import filecmp
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "skill", "pixel2d-game")
DST = os.path.join(os.path.expanduser("~"), ".claude", "skills", "pixel2d-game")


def main():
    check = "--check" in sys.argv
    changed = 0
    for root, _dirs, files in os.walk(SRC):
        for name in files:
            src = os.path.join(root, name)
            dst = os.path.join(DST, os.path.relpath(src, SRC))
            changed += 1
            print("바뀜" if os.path.exists(dst) else "새로", os.path.relpath(src, SRC))
            if not check:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if name.endswith(".md"):
                    text = open(src, encoding="utf-8").read().replace("{{RULEBOOK}}", HERE.replace(os.sep, "/"))
                    open(dst, "w", encoding="utf-8").write(text)
                else:
                    shutil.copyfile(src, dst)
    print(("다른 파일" if check else "놓은 파일"), changed, "→", DST)


if __name__ == "__main__":
    main()
