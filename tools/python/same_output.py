"""리팩터링 확인: 만드는 도구들을 돌린 결과가 바꾸기 전과 한 바이트도 다르지 않은가(docs/09-code-structure.md 4절).

사용:
  python tools/same_output.py save    <지문 파일>   바꾸기 전에 한 번: 도구를 돌리고 결과의 지문(해시)을 적는다
  python tools/same_output.py compare <지문 파일>   바꾼 뒤: 다시 돌려 견주고, 다른 파일을 늘어놓는다(다르면 종료 코드 1)

돌리는 도구(만들기 차례 그대로): tools/tiles/build_tiles.py → 지역 데이터(tools/world/make_*.py 모두) → tools/ui/build_ui.py.
지문을 적는 곳: data/, assets/props, assets/tiles, assets/ui, tools/world/out.
게임 코드(C#)는 이것으로 잴 수 없다. 테스트·빌드·걷기 확인·자동 진행으로 잰다(같은 문서 4절).
"""
import glob
import hashlib
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WATCH = ["data", "assets/props", "assets/tiles", "assets/ui", "tools/world/out"]


def steps():
    yield "tools/tiles/build_tiles.py"
    for p in sorted(glob.glob(os.path.join(ROOT, "tools", "world", "make_*.py"))):
        yield os.path.relpath(p, ROOT).replace("\\", "/")
    yield "tools/ui/build_ui.py"


def run_tools():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    for rel in steps():
        r = subprocess.run([sys.executable, rel], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.stderr.write(r.stdout[-2000:] + r.stderr[-2000:])
            raise SystemExit(f"{rel} 실패(종료 코드 {r.returncode})")
        print(f"  돌림  {rel}")


def fingerprint():
    out = {}
    for top in WATCH:
        for dirpath, _, files in os.walk(os.path.join(ROOT, top)):
            for f in files:
                p = os.path.join(dirpath, f)
                with open(p, "rb") as fh:
                    out[os.path.relpath(p, ROOT).replace("\\", "/")] = hashlib.md5(fh.read()).hexdigest()
    return out


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("save", "compare"):
        raise SystemExit(__doc__)
    mode, path = sys.argv[1], sys.argv[2]
    run_tools()
    now = fingerprint()
    if mode == "save":
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            for k in sorted(now):
                fh.write(f"{now[k]}  {k}\n")
        print(f"지문 {len(now)}개를 {path} 에 적었다")
        return
    before = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            h, k = line.rstrip("\n").split(None, 1)
            before[k.lstrip("*")] = h          # md5sum 의 꼴(이진 표시 '*')도 읽는다
    changed = sorted(k for k in now if k in before and now[k] != before[k])
    added = sorted(set(now) - set(before))
    gone = sorted(set(before) - set(now))
    for label, items in (("바뀜", changed), ("새로 생김", added), ("사라짐", gone)):
        for k in items:
            print(f"  {label}  {k}")
    if changed or added or gone:
        raise SystemExit(f"다르다: 바뀜 {len(changed)}, 새로 생김 {len(added)}, 사라짐 {len(gone)}")
    print(f"같다: {len(now)}개 모두")


if __name__ == "__main__":
    main()
