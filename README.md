# pixel2d-game — Claude Code로 2D 도트 게임 만들기: 규정집 + 스킬

![Arcana: 같은 장소를 낮·저녁·밤으로 찍은 화면](docs/arcana-light-periods.jpg)

Claude Code가 Unity로 탑다운 2D 도트 게임(Arcana)을 만드는 동안 실제로 겪은 일을 모았다.
- 실수, 거절당한 것, 고친 방법을 날짜순으로 적은 **경험 기록**(LOG.md, 90여 항목)
- 그 기록에서 뽑은 **규정집**(RULEBOOK.md: 일하는 방식, 도트 그림, 그림 생성, 맵, UI, 소리, 빛, 검증)
- Claude Code가 읽고 따라 하는 **스킬**(skill/pixel2d-game): 기획서 양식의 질문에 답하면, 기술 결정은 표준대로 정해 만든다
- 실제로 쓴 **도구와 시작 뼈대**(tools/, kit/starter, new_project.py)

## 먼저 알아 둘 것 (정직하게)

- **첫 판이다.** 게임 하나(Arcana, 탑다운 액션 RPG)에서 나왔다. 다른 장르나 화풍에서는 맞지 않는 규정이 있을 수 있다.
- **Arcana는 아직 출시 전이고, 사람이 처음부터 끝까지 해 본 플레이도 아직 없다.** 이 스킬로 "완성된 게임이 나온다"고 약속하지 않는다.
- Windows, Unity 6.x(URP 2D), Python 3.11(numpy, Pillow)에서 썼다. 다른 환경은 시험하지 않았다.
- 그림은 이미지 생성 도구로 뽑아 도트 격자로 옮기는 방식이다. 원본에서 쓰던, 웹 서비스를 자동으로 조작하는 크롬 확장은 서비스 약관 문제 때문에 이 공개본에서 뺐다. 그림은 직접 뽑거나 공식 API를 쓴다.

## 쓰는 법

```
git clone <이 저장소 주소>
cd pixel2d-game-skill
python install_skill.py          # ~/.claude/skills/pixel2d-game/ 에 스킬을 놓는다(이 폴더 경로가 스킬 안에 채워진다)
```

그다음 Claude Code에서 새 게임을 시작할 때 "pixel2d-game 스킬로 시작하자"고 말한다.
스킬이 기획서 양식(skill/pixel2d-game/references/planning-template.md)의 질문을 묻고, 나머지는 standards.md의 표준대로 정한다.
막히면 RULEBOOK.md의 그 장과 LOG.md에서 낱말을 찾는다.

## 기록에서 몇 가지

- 맵을 그림 한 장으로 박았다가 거절당했다 → 바닥은 타일, 위는 떼어 낸 배치물로 (LOG 2026-11-17)
- 코드로 찍은 인물은 "품질이 한참 못 미친다"는 말을 들었다 → 인물은 생성 그림을 도트 격자로 옮긴다
- 걷기 8장이 "어색하다"는 말을 두 번 들었다. 앞 4장과 뒤 4장이 다른 그림에서 와서 0.2초마다 몸 크기가 4~8% 바뀌고 있었다 → 되풀이 동작은 한 그림에 여러 장을 뽑는다

![걷기 8장: 위가 고치기 전, 아래가 고친 뒤](docs/arcana-walk-before-after.png)

## 무엇이 어디에

| 파일·폴더 | 무엇 |
| --- | --- |
| `RULEBOOK.md` | 규정집. 지킬 것과 그 이유(실제로 겪은 일) |
| `LOG.md` | 경험 기록. 날짜·있었던 일·원인·배운 것·연결된 규정 (근거 칸의 `records/` 는 원본 저장소에만 있다) |
| `TOOLS.md`, `tools/` | 도구: 파이썬(도트 변환·타일·소리·UI), Unity 편집기·실행 코드의 본보기 |
| `skill/pixel2d-game/` | 스킬: SKILL.md(만드는 차례·확인), references/(기획서 양식, 기술 표준, 빛의 표준, 그림 길) |
| `kit/starter`, `new_project.py` | 새 Unity 프로젝트에 시작 뼈대(빛 표준 포함 시작 화면)를 놓는다 |

## 만든 사람

Unity 게임 클라이언트 개발자 GaMaius(https://gamaius.github.io). Arcana는 Claude Code가 개발하고 사람이 방향과 판단을 맡는 방식으로 만들고 있다.
고칠 점이나 다른 장르에서 맞지 않은 규정은 이슈로 알려 주면 LOG에 적고 고친다.

## 라이선스

MIT (LICENSE 참고). 그림 파일(docs/의 Arcana 화면)은 소개용이며 게임 에셋으로 재사용하는 것은 허락하지 않는다.
