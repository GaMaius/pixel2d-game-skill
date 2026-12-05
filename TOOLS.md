# 도구 모음

Arcana 에서 만들어 실제로 쓴 도구의 복제본이다(공개본: 웹 서비스 자동 조작 도구는 뺐다).

## 쓰는 법

- **파이썬 도구는 새 프로젝트의 `tools/` 아래에 묶음 폴더째 복사해 쓴다**(`tools/python/art` → `<프로젝트>/tools/art`).
  - 스크립트들은 자기가 `<프로젝트>/tools/<묶음>/` 에 있다고 보고, 두 단계 위를 프로젝트 루트(`ROOT`)로 잡는다.
  - 이 폴더 안에서 바로 돌리면 경로가 맞지 않는다.
- **Arcana 전용인 곳을 고친다.** 아래 표의 '고칠 곳'을 본다. 바뀌는 것은 주로 경로(`ArcanaUnity`, `data/world/first_light.json`), 다운로드 폴더 이름(`Downloads/arcana`), 실행 인자 이름(`-arcanaTour` 등)이다.
- 이름이 `example_` 로 시작하는 것은 그대로 쓰는 도구가 아니라 **본보기**다(맵 저작 스크립트, 요청 목록).
- 파이썬은 numpy·Pillow 가 있는 것을 쓴다(이 PC: `Python311`, RULEBOOK 9.1).

## 파이썬 (`tools/python`)

| 도구 | 하는 일 | 명령(프로젝트 안에서) | 고칠 곳 |
| --- | --- | --- | --- |
| `dots/dots.py` | 도트 가공 묶음: 생성 그림을 격자 그대로 옮기기(`native`), 정한 점 수로 옮기기(`snap`), 색 목록 맞추기·테 긋기(`polish`), 셀아웃 테(`selout`), 땅의 색 사다리(`ramp_of`, `ground_tone`) | 다른 도구가 불러 쓴다 | `LINE` 색, 팔레트 경로 |
| `dots/make_palette.py` | 바닥의 공통 팔레트를 한 번 만든다 | `python tools/dots/make_palette.py` | 원본 그림 목록 |
| `dots/build_cast.py`, `build_hero.py` | 인물·짐승 시트 만들기: 네 방향(옆 + `_down` + `_up`), 키·발밑 맞추기 | `python tools/dots/build_cast.py` | 인물 목록, 셀 크기 |
| `tiles/build_tiles.py` | 지형 타일셋(모서리 방식 16칸 × 4위상)과 배치물(높이, 그림자, 막힘, 셀아웃, 땅 색)을 만든다 → `data/tiles.json` | `python tools/tiles/build_tiles.py` | `PROP_LIST`, `TONE`, `CALM` |
| `tiles/measure_pitch.py` | 생성 그림의 도트 한 점이 몇 픽셀인지 잰다 | `python tools/tiles/measure_pitch.py terrain_<이름>` | — |
| `tiles/structured.py` | 결이 있는 무늬(벽 들보, 돌 줄, 기와, 마루)를 한 주기 그대로 떼어 타일로 | build_tiles 가 부른다 | `PITCH` |
| `art/harmony_check.py` | 한 화면으로 녹는가: 바닥의 결, 테, 그림자, 밝기, 초록 색상 | `python tools/art/harmony_check.py out.png --strict` | 땅 종류 |
| `art/placement_check.py` | 자리: 제 땅, 키 큰 것끼리 겹침, 막힘 파고듦, 사람이 선 칸 | `python tools/art/placement_check.py [지역]` | 자료 경로, `WALL_PARTS`, `GROUND` |
| `audio/sfxr.py` | jsfxr(The Unlicense)의 합성 코드를 파이썬으로 옮긴 것 | build_sfx 가 부른다 | — |
| `audio/build_sfx.py` | 효과음 목록(변수·겹·목표 RMS) → wav × 변형 3 | `python tools/audio/build_sfx.py [--report]` | `SOUNDS` |
| `audio/ambient.py` | 이음매 없는 반복 환경음(바람·비·불·방 울림)과 지형별 발소리 | build_sfx 가 끝에 부른다 | `LOOPS`, `step()` |
| `ui/build_ui.py` | 도트 UI 재료: 9칸 창틀(먹빛·종이), 게이지, 키 모자, 이름표, 장식 | `python tools/ui/build_ui.py [--preview out.png]` | 색 |
| `world/preview_map.py` | 타일 맵 한 장을 게임 없이 그림으로 | `python tools/world/preview_map.py <지역> out.png 0.25` | 자료 경로 |
| `world/example_make_first_light.py` | **본보기.** 지역·대사·책·맵 저작 스크립트: 글자 격자, 건물 조립(`building`), 흩기(`scatter`·밀도 `dens`), 좌표 변환(`X`·`A`) | — | 전부 |
| `imagegen/view.py` | 요청문 공통 문장: 보는 각도 `OBJECT_VIEW`, 장면의 빛 `SCENE_LIGHT` | 요청 목록이 불러 쓴다 | 세계의 빛·재료 |
| `imagegen/example_make_batch_*.py` | **본보기.** 요청 목록 만들기(크기 다시 뽑기, 네 방향, 고칠 그림) | — | — |
| `unity/export_to_unity.py` | 엔진 밖 자료(`data/`, `assets/`)를 Unity 의 StreamingAssets·Resources 로 | `python tools/unity/export_to_unity.py` | `UNITY` 경로, 묶음 목록 |
| `unity/walk_check.py` | 실제 빌드를 여러 번 띄워 목표·문까지 걸어 보게 한다(게임 시간 6배) | `python tools/unity/walk_check.py` | exe 경로, 실행 인자, `CHECKS` |
| `world/discovery_table.py` | 큰길의 꺾은선에 길가의 것을 내려 걷는 시간(초)으로 펼친 발견 간격 표 | `python tools/world/discovery_table.py [걷는 속도]` | `SIDE`, `GROUP`, 맵 생성기가 쓰는 route json |
| `unity/demo_montage.py` | 찍은 화면을 모아 한 장으로 | — | — |

## Unity (`tools/unity`)

| 파일 | 하는 일 | 고칠 곳 |
| --- | --- | --- |
| `Editor/BuildScript.cs` | 명령줄 빌드(`-executeMethod`). 실패하면 배치 모드에서 종료 코드 1 | 네임스페이스, 출력 경로, 제품 이름 |
| `Editor/SpriteImportRules.cs` | 도트 그림 가져오기 규칙을 강제(점 필터, 압축 없음, 밉맵 없음, NPOT 그대로) | 폴더 목록 |
| `Runtime/TileGround.cs` | 모서리 방식 타일 바닥(지형마다 Tilemap 한 장, 차례로 겹침) + 배치물(`PropView`: 프레임, 그림자, 빛 번짐, 화면 밖이면 쉼) | `TileCatalog` 자료 형식 |
| `Runtime/Draw.cs` | 그림자 색·도트 타원·빛 번짐·단색 재질 같은 공통 그리기 | — |
| `Runtime/Ui.cs` | 16:9 안전 영역 캔버스, 두 굵기 글꼴, 9칸 창틀, 게이지, 키 모자 | 글꼴·색 |
| `Runtime/Sfx.cs` | `Resources/Sfx` 의 `<이름>_<번호>` 를 묶어 변형을 번갈아, 음높이 ±5%, 목소리 12 | — |
| `Runtime/AmbientLayer.cs` | 바람결·잎·먼지·재 같은 공기의 움직임(코드) | — |
| `Runtime/SpriteSet.cs` | 시트 + JSON(셀·피벗·방향·클립) 읽기 | — |
| `Runtime/JournalUi.cs` | 여러 면을 탭으로 넘기는 종이 창(수첩): 면 기억, 목록 고르기, 높이로 자르는 일기, 마우스 직접 재기, 다른 창(책)을 열고 돌아오기 | 면 이름, 내용 클래스 |
| `Runtime/BookUi.cs` | 책 펼쳐 읽기(쪽 넘기기, 그림 쪽의 비율 지키기, 끝까지 읽으면 사실 적용) | 자료 형식 |
| `Runtime/SaveStore.cs` | 단순 스냅샷 저장(자동 둘 + 손 셋), 확인용 폴더 분리 | 경로 |
| `Autoplay/GameRoot.Autoplay.cs`, `AreaScene.Bot.cs` | **본보기.** 게임 안의 자동 진행: 실제 충돌 속 BFS 걷기, 출구로 지역 바꾸기, 대화·책·고르기, 봇 입력으로 싸우기, 장면마다 화면, 실패를 정직하게 세기 | 이야기 대본 전체 |
| `Tests/*.cs` | **본보기.** EditMode 테스트: 닿을 수 있는가(걷는 곳 채우기), 이야기 흐름(사실 조건), 그림 자료(그림자) | — |

이 파일들은 Arcana 의 다른 클래스(`AreaData`, `WorldState`, `GameInput` …)를 쓴다. 그대로 끌어다 쓰기보다, 구조와 방법을 본떠 새 프로젝트에 맞게 다시 쓴다.

## 확인용 실행 인자(Arcana 빌드)

실제 빌드를 사람 없이 돌려 보는 길이다. 모두 저장을 확인용 폴더에만 쓴다(사용자의 기록을 건드리지 않는다).

| 인자 | 하는 일 | 남기는 것 |
| --- | --- | --- |
| `-arcanaTour <폴더> [-arcanaFacts "사실=값;…"]` | 모든 지역·되돌아올 자리·창(책·실습대·수첩·대화·대련)을 한 장씩 찍는다 | 지역마다 png |
| `-arcanaWalk <폴더> -arcanaGoal <들머리>` | 실제 충돌 속을 목표까지 걷는다(`walk_check.py` 가 묶어 부른다) | walk.txt |
| `-arcanaPlay <폴더> [-arcanaAlt]` | 이야기를 처음부터 끝까지 스스로 진행한다. `-arcanaAlt` 는 다른 갈래(돕지 않기·값 내기·지도 없이) | play.txt, result.txt, perf.txt, 장면 png |
| `-arcanaPerf <폴더>` | 몇 자리에 제 속도로 서서 프레임·규칙 계산·장면 짓기·메모리를 잰다. 끝에 수직 동기 없이 한 번 더 | perf.txt |
| `-arcanaContinue` | 확인용 폴더의 마지막 기록에서 잇는다(저장·이어 하기 확인) | — |

빌드 안의 지역 자료(`StreamingAssets/data/world/*.json`)를 잠깐 바꿔 아무 자리나 찍을 수 있다: 되돌아올 자리(`cp_*`)를 임시 자리로 바꾸고 `-arcanaTour` 를 돌린 뒤 원본으로 되돌리고 `cmp` 로 같은지 본다.

## 아직 이 모음에 없는 것

- Aseprite Lua(`clean_sheets.lua`, `remove_bg.lua`), Blender 렌더(3D → 스프라이트)는 Arcana 에서 시험하고 쓰지 않게 되어 넣지 않았다. 원본은 Arcana 의 `tools/aseprite`, `tools/blender` 에 있다.
- Pixel Factory(Codex 로 그림 생성, `generate_batch.py`)는 사용 한도 때문에 기본 길에서 빠졌다.

## 빛의 표준 (`tools/unity/Runtime/Light`, 2026-12-03)

| 파일 | 하는 일 | 고칠 곳 |
| --- | --- | --- |
| `LightProfile.cs` | 빛의 모든 숫자와 하루의 빛(`DayCycle`: 때 → 빛깔, 그림자의 쪽·길이·짙기) | 값, 하루의 빛깔 열쇠 |
| `LightField.cs` | 빛 지도: 둘째 카메라가 빛 그림만 작은 그림에 그리고, 화면에 곱한다. `Twin(빛 그림)` 으로 빛을 붙인다 | 층 번호, 차례 |
| `CastShadow.cs` | 눕는 그림자: 해·달·가장 센 불의 반대쪽 | 빼는 배치물의 이름 앞머리 |
| `PostLook.cs` | 화면 마무리(URP Volume 을 코드로): Bloom·Vignette·대비 | — (값은 프로파일) |
| `LightMultiply.shader`, `LightAdd.shader` | 곱하기·더하기. `Resources/Shaders/` 에 둔다 | — |

- 게임 코드의 asmdef 에 `Unity.RenderPipelines.Core.Runtime`, `Unity.RenderPipelines.Universal.Runtime` 참조가 있어야 한다(`PostLook`).
- 규약과 까닭: `skill/pixel2d-game/references/lighting.md`. 확인: `tools/unity/Autoplay/GameRoot.DayCheck.cs`(하루 돌려 보기), `tools/unity/Tests/DayCycleTests.cs`.

## 바깥 틀과 확인 (2026-12-02)

| 파일 | 하는 일 |
| --- | --- |
| `Runtime/MenuUi.cs` | 제목·잠시 멈춤·설정(소리·전체 화면)·조작·맺음을 한 창으로. `Bot(이름)` 으로 스스로 누를 수 있다 |
| `Runtime/MapPaint.cs` | 타일 자료를 손으로 그린 지도처럼 칠한다(양피지 색, 잉크 경계, 빗금, 기호) |
| `Runtime/AreaScene.People.cs` | 장면에서 빠진 사람이 옅어지며 물러난다 |
| `Autoplay/GameRoot.MenuCheck.cs` | 차림의 동작을 스스로 눌러 OK/FAIL 로 적는다 |
| `Autoplay/GameRoot.Checks.cs`, `GameRoot.Perf.cs` | 걷기 확인·둘러보기, 성능 실측 |
