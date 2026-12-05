"""실제 빌드에서 스스로 걸어 보는 확인을 한 번에 돌린다. 맵이나 건물·물건의 막힘을 고친 뒤에 돌린다.

사용: python tools/unity/walk_check.py [결과 폴더]
  builds/unity/Arcana.exe 를 여러 번 띄워, 들짐승이 없는 때의 세계에서 실제 충돌 속을 걷게 한다(게임 시간을 6배로 돌린다).
   - 마을 광장에서 실습터 앞마당까지 걸어간다.
   - 여관·오두막·실습실의 문으로 걸어 들어간다. 실내에서 문으로 걸어 나온다. 실습실에서 온실로 들어간다.
   - 바로 앞의 실행이 남긴 기록에서 이어서(-arcanaContinue) 실습실에서 걸어 나온다 — 저장과 이어 하기가 되는지 본다.
   - 첫 등불을 마친 세계에서 바람결 남쪽 문 ↔ 물목 나루 길 1구간을 오가고(둘째 지역 파일, M3-0), 길의 세 구간을 끝까지 걷는다(M3-2).
   - 강둑 지름길을 양쪽 끝까지 걷는다(M3 후속). 바람골 안쪽과 분교 본관 서고를 걷는다(M3-10, 후속).
  이 실행들은 저장을 확인용 폴더(저장 폴더 아래 check)에만 쓴다. 사용자의 진짜 기록은 건드리지 않는다.
  하나라도 "닿았다"·"들어갔다"가 아니면 실패로 끝난다(종료 코드 1).

이 확인이 보는 것은 걷기와 충돌, 문의 자리뿐이다. 싸움·대화·불 붙이기는 사람이 해 봐야 한다.
규칙만 보는 검사는 따로 있다: StoryFlowTests(이야기의 흐름), ReachabilityTests(닿을 수 있는가).
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXE = os.path.join(ROOT, "builds", "unity", "Arcana.exe")
FACTS = "slept=1;returning=1;knows_ignite=1;door_open=1;eater_done=1"
AFTER = FACTS + ";first_light=1;slice_done=1;clock_on=1;day=2;period=1"   # 첫 등불을 마친 다음 날 낮(M3 의 길이 열린다)
CHECKS = [
    # name: 이름, goal: 목표(들머리 이름 또는 exit:<지역>), start: 시작 지역, resume: 바로 앞 실행의 기록에서 잇는가,
    # expect: 결과가 이 말로 시작해야 한다, facts: 세계의 사실
    dict(name="마을 → 앞마당", goal="cp_yard"),
    dict(name="분지 → 여관", goal="exit:inn"),
    dict(name="분지 → 오두막", goal="exit:hut"),
    dict(name="분지 → 실습실", goal="exit:ruin_lab"),
    dict(name="여관 → 분지", goal="exit:basin", start="inn"),
    dict(name="오두막 → 분지", goal="exit:basin", start="hut"),
    dict(name="실습실 → 분지", goal="exit:basin", start="ruin_lab"),
    dict(name="실습실 → 온실", goal="exit:ruin_greenhouse", start="ruin_lab"),
    dict(name="온실 → 실습실", goal="exit:ruin_lab", start="ruin_greenhouse"),
    # 바로 위의 실행이 실습실에 들어서며 남긴 기록에서 잇는다. 이어 하기가 안 되면 마을에서 시작하므로 "ruin_lab →" 이 나오지 않는다.
    dict(name="이어 하기: 실습실 → 분지", goal="exit:basin", resume=True, expect="들어갔다: ruin_lab → basin"),
    # M3: 둘째 지역 파일(data/world/mulmok_road.json)로 오간다(docs/07 M3-0).
    dict(name="분지 → 물목 나루 길", goal="exit:mulmok_road_1", facts=AFTER),
    dict(name="물목 나루 길 → 분지", goal="exit:basin", start="mulmok_road_1", facts=AFTER),
    # M3-2: 구간에서 구간으로(들머리에서 그 구간을 끝까지 걸어 다음 구간의 문으로)
    dict(name="길 1구간 → 2구간", goal="exit:mulmok_road_2", start="mulmok_road_1", facts=AFTER),
    dict(name="길 2구간 → 3구간", goal="exit:mulmok_road_3", start="mulmok_road_2", facts=AFTER),
    dict(name="길 3구간 → 2구간", goal="exit:mulmok_road_2", start="mulmok_road_3", facts=AFTER),
    dict(name="길 2구간 → 1구간", goal="exit:mulmok_road_1", start="mulmok_road_2", facts=AFTER),
    # M3-3: 물목 나루
    dict(name="길 3구간 → 물목 나루", goal="exit:mulmok", start="mulmok_road_3", facts=AFTER),
    dict(name="물목 나루 → 길 3구간", goal="exit:mulmok_road_3", start="mulmok", facts=AFTER),
    # M3-6: 솔재 고갯길과 솔재
    dict(name="물목 나루 → 고갯길 1구간", goal="exit:solje_road_1", start="mulmok", facts=AFTER),
    dict(name="고갯길 1구간 → 2구간", goal="exit:solje_road_2", start="solje_road_1", facts=AFTER),
    dict(name="고갯길 2구간 → 솔재", goal="exit:solje", start="solje_road_2", facts=AFTER),
    dict(name="솔재 → 고갯길 2구간", goal="exit:solje_road_2", start="solje", facts=AFTER),
    # 강둑 지름길(M3 후속): 모래톱을 끝까지 양쪽으로 걷는다(들머리는 말로 드는 goto 라 지름길 안에서, start 는 "지역,들머리").
    dict(name="강둑 지름길 → 바람결 남쪽 문", goal="exit:basin", start="river_bank", facts=AFTER + ";found_bank=1"),
    dict(name="강둑 지름길 → 둑길 3구간", goal="exit:mulmok_road_3", start="river_bank,from_basin", facts=AFTER + ";found_bank=1"),
    # M3-10 바람골 안쪽: 어미의 굴까지, 굴에서 온실로(어미가 쓰러진 세계 — 들짐승 없이 걷는다)
    dict(name="바람골 안쪽 → 어미의 굴", goal="cp_den", start="dark_edge", facts=AFTER + ";mother_dead=1"),
    dict(name="바람골 안쪽 → 온실", goal="exit:ruin_greenhouse", start="dark_edge,cp_den", facts=AFTER + ";mother_dead=1"),
    # 분교 본관 서고(M3 후속): 서고에서 문턱으로 나오고, 본관 문 앞(서고에서 나온 자리)에서 어미의 굴까지 걷는다(들어가는 것은 문의 말 goto)
    dict(name="서고 → 바람골 안쪽", goal="exit:dark_edge", start="main_archive", facts=AFTER + ";mother_dead=1;main_gate_open=1"),
    dict(name="본관 문 앞 → 어미의 굴", goal="cp_den", start="dark_edge,from_archive", facts=AFTER + ";mother_dead=1;main_gate_open=1"),
    # M3-7: 동료 단우가 곁에 있어도 걷는 데 걸리지 않는다
    dict(name="단우와 함께: 물목 나루 → 고갯길 1구간", goal="exit:solje_road_1", start="mulmok", facts=AFTER + ";danu_joined=1"),
]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="arcana_walk_")
    failed = 0
    for i, check in enumerate(CHECKS):
        name, goal, start = check["name"], check["goal"], check.get("start")
        expect = check.get("expect", ("닿았다", "들어갔다"))
        folder = os.path.join(out, f"{i:02d}")
        shutil.rmtree(folder, ignore_errors=True)
        cmd = [EXE, "-arcanaWalk", folder, "-arcanaGoal", goal]
        cmd += ["-arcanaContinue"] if check.get("resume") else ["-arcanaFacts", check.get("facts", FACTS)]
        if start:
            cmd += ["-arcanaStart", start]
        try:
            subprocess.run(cmd, timeout=300, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            pass
        path = os.path.join(folder, "walk.txt")
        result = io.open(path, encoding="utf-8").read().strip() if os.path.exists(path) else "결과가 없다(게임이 끝나지 않았다)"
        ok = result.startswith(expect)
        failed += 0 if ok else 1
        line = f"{'OK  ' if ok else 'FAIL'} {name}: {result}"
        sys.stdout.buffer.write((line + "\n").encode("utf-8"))
    sys.stdout.buffer.write((f"결과 폴더: {out}\n").encode("utf-8"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
