# Arcana 작업지침

이 프로젝트에서 일하는 사람과 에이전트가 **먼저 읽는 한 장**이다. `pixel2d-game` 스킬의 시작 뼈대에서 만들어졌다. 지침이 바뀌면 이 문서를 먼저 고친다.

## 1. 지금 어디인가

- 게임: (기획서의 한 줄 — `docs/00-direction.md`)
- 단계: 1. 뼈대 (시작 뼈대가 뜬다: 풀밭, 나무, 등, 모닥불, 걷는 사람, 흐르는 하루의 빛)
- 다음: 2. 한 화면 — 기준이 될 화면 하나를 끝까지. 그림 규칙 문서(`docs/08-art-rules.md`)를 이때 쓴다.

## 2. 사용자와 일하는 법

1. 기획에 관한 것만 묻는다. 기술은 스킬의 표준(`references/standards.md`)대로 한다.
2. 묻지 말고 이어서 한다. 사람만 정할 수 있는 것(이름, 결말, 돈, 푸시)은 판단 재료를 남기고 되돌리기 쉬운 쪽으로 먼저 해 둔다.
3. 정직하게 보고한다. 기계가 돌려 본 것과 사람이 해 본 것을 가른다.
4. 사용자가 정한 것은 문서에 날짜와 함께. 에이전트가 낸 것은 [제안], 안 정한 것은 [미정].

## 3. 끝났다고 말하기 전에

| 차례 | 하는 일 | 명령 |
|---|---|---|
| 1 | 빌드(종료 코드를 본다) | `unity build . --target StandaloneWindows64 --execute-method Arcana.EditorTools.BuildScript.BuildWindows` |
| 2 | 하루를 여섯 때로 돌려 찍기(`result.txt` 가 OK) | `builds/Arcana.exe -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 -kitShot <폴더>` |
| 3 | 찍힌 화면을 직접 본다 | 확대해서 |

- 시험(EditMode)·자동 진행·둘러보기는 3단계(한 바퀴)에서 넣는다. 본보기: `<규정집 저장소>/tools/unity/Autoplay`, `Tests`.

## 4. 코드

- 장면 파일에는 아무것도 배치하지 않는다. `StarterRoot` 가 짓는다(게임이 자라면 `GameRoot` 로 바꾸고 지역은 자료에서 짓는다).
- 규칙(전투·세계 상태·시계)은 Unity 를 모르는 `Scripts/Core` 에 둔다. `Scripts/Game` 은 그리기·소리·입력·UI.
- 빛의 숫자는 `Scripts/Game/Light/LightProfile.cs` 한곳에만. 새 불빛은 둥근 빛 그림 + `LightField.Twin(그 그림)`.
- 파일은 작게(C# 450줄). 넘으면 먼저 나눈다.

## 5. 기록

- 커밋은 작게, 무엇을 왜.
- 겪어서 알게 된 것은 `<규정집 저장소>/LOG.md` 에 이 프로젝트 이름을 달아 적는다.
