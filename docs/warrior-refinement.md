# 전사 본체 수정과 무장 자세 검토

이 문서는 외형과 첫 무장 적용본의 기록이다. 이후 같은 전사에 적용한 동작과 방향 제어는 [현재 게임 적용 결과](warrior-motion.md)에서 확인할 수 있다.

## 첫 일반 게임 적용

사용자의 후속 요청으로 검과 방패를 든 모습을 일반 게임 전사에 적용했다. Blender 편집 원본에서 본체·검·방패에 20관절 스킨을 연결했다. 플레이용 GLB는 재질 24개와 삼각형 8,412개를 유지하며 GPU에 그리는 메시는 3개로 묶었다. 대기는 2.8초, 보행은 0.6초 클립을 실제 이동 거리에 맞춰 재생한다. 공격은 기존 피해 발생 시점에 검을 내민 뒤 0.45초 동안 회수한다. [플레이용 Blender 원본](../assets/characters/warrior/source/warrior_game.blend) · [플레이용 GLB](../assets/characters/warrior/warrior_refined.glb)

일반 시작 화면에서 시민 16명을 뽑았고 그중 전사 7명이 등장했다. 총공격과 후퇴를 눌러 실제 전투에서 대기·이동·공격 상태를 확인했다. 기존 캐시 크기에서 긴 검을 온전히 담기 위해 전사 스프라이트의 가로 시야와 화면 출력 폭에 같은 1.65배를 적용했다. 대기 1포즈, 이동 2포즈, 공격 2포즈를 각각 48방향으로 찍어 검사한 결과 좌우 경계에 잘린 픽셀은 없었다. 이번 검증은 데스크톱 Chrome의 첫 전투를 대상으로 했다. 모바일 성능과 최종 보스까지의 연속 플레이 결과는 미측정이다. [게임 시작](../index.html) · [동작 재생](../assets/characters/preview.html) · [검증 기록](character-previews/warrior-refinement/playable-check.json) · [전투 캡처](character-previews/warrior-refinement/playable-battle.png)

재생성은 `python tools/characters/blender.py --script tools/characters/rig_refined_warrior.py`와 `python tools/characters/bundle_models.py` 순서로 진행한다. 일반 게임 확인은 `node tools/characters/preview_blockout.mjs --play`로 실행한다.

## 정적 외형 검토 이력

중립 자세와 무장 자세는 같은 머리·몸통·의상·하체를 사용한다. 무장 시안에는 새 턴어라운드에 맞춰 굽힌 오른팔과 검을 쥔 손, 왼팔에 붙인 방패가 들어 있다. 첫 본체 검토본은 `2e28114`의 파일과 원래 경로에 보존했다. [최신 검토 화면](character-previews/warrior-refinement/review.html) · [중립 원화](../references/characters/warrior_turnaround.png) · [무장 원화](../references/characters/warrior_armed_turnaround.png)

## 본체에서 달라진 부분

| 부위 | 조형한 부분 |
|---|---|
| 얼굴과 금발 | 콧대에서 코끝까지의 돌출, 광대, 귀밑에서 내려오는 수염, 중앙에서 두 갈래로 나뉘는 턱수염에 별도 면을 잡았다. 앞머리와 옆머리 끝을 좁히고, 한쪽 땋은 머리가 가슴 스트랩 앞까지 이어지도록 두 가닥을 엇물렸다. |
| 어깨와 등 | 목에서 등 중앙까지 안쪽 털가죽이 이어진다. 짧게 옆으로 퍼지는 갈래와 길게 등으로 떨어지는 갈래의 폭·두께·방향을 따로 정했다. |
| 몸통과 팔 | 가슴 단면의 최대 반폭을 제작 좌표 102에서 110으로 넓혔다. 가슴 앞·등의 부피를 늘리고 허리 윗부분은 좁게 잡았다. 삼각근 아래, 상완, 팔꿈치, 전완에 서로 다른 방향으로 꺾이는 단면을 두었다. |
| 가죽과 천 | 교차 스트랩의 양 가장자리를 튜닉 표면에 맞췄다. 교차점에서 위쪽 스트랩만 들어 올렸다. 파우치는 벨트 아래에서 옷단을 따라 기울고, 덮개가 본체 위로 내려온다. 안팎 옷단의 접힘과 끝 위치를 어긋나게 했다. |
| 부츠 | 종아리 뒤쪽과 발목 사이의 굵기 차이를 키웠다. 발등에서 앞코로 이어지는 단면을 낮추고, 부츠 윗단이 종아리와 겹치는 지점을 재렌더로 점검했다. |

[이전 본체와 정면·측면 비교](character-previews/warrior-refinement/neutral/iteration.png) · [부위별 확대](character-previews/warrior-refinement/neutral/details.png) · [클레이와 실제 면 경계](character-previews/warrior-refinement/neutral/clay-wire.png)

## 무장 자세

첫 무장 렌더를 좌우 측면 원화와 대조한 뒤 검이 앞으로 기우는 정도를 줄이고 옆에서 보이는 검날의 폭을 넓혔다. 방패를 왼팔 쪽으로 당겨 방패가 있는 측면에서는 문양이 보이고 반대쪽에서는 팔과 몸통이 판을 가리게 했다. 방패 위쪽 테두리는 팔과 만나는 곳에서 바깥으로 조금 더 휘게 했다. Blender에서 검과 방패의 컬렉션을 각각 열거나 숨길 수 있다. 두 장비는 각 손잡이 위치를 기준점으로 가지며 GLB에도 별도 부모 노드로 들어간다. [원화와 같은 높이의 무장 4방향](character-previews/warrior-refinement/armed/turnaround-review.png) · [무장 8방향](character-previews/warrior-refinement/armed/turnaround-eight.png) · [검을 쥔 손](character-previews/warrior-refinement/armed/hand.png)

## 검수 결과

| Blender 5.3.0 | 버텍스 | 삼각형 | 메시 오브젝트 | 사용 재질 |
|---|---:|---:|---:|---:|
| 중립 본체 | 4,147 | 7,862 | 112 | 18 |
| 무장 자세 | 4,448 | 8,412 | 125 | 24 |

메시별 비매니폴드 엣지와 면적이 0에 가까운 면은 두 자세 모두 0개였다. GLB의 삼각형 수와 Blender의 합계를 대조했다. 검 부모 아래에 메시 4개, 방패 부모 아래에 메시 9개가 있다. [본체 메시 기록](character-previews/warrior-refinement/neutral/model-check.json) · [무장 메시 기록](character-previews/warrior-refinement/armed/model-check.json)

같은 발바닥 기준선과 전체 높이에서 원화와 모델의 실루엣을 겹쳤다. 중립 자세의 정면·좌측·후면·우측 겹침률은 88.3%, 86.1%, 84.3%, 85.6%였다. 무장 자세는 82.0%, 78.0%, 75.2%, 72.7%였다. 원화 외곽은 배경색과 연결된 픽셀을 이용한 근사치여서 밝은 털, 칼날 반사면, 발밑 그림자에서 차이가 난다. 측면 원화에서 보이는 검날의 각도와 손·손잡이의 겹침, 후면 옷단의 길이는 모델과 차이가 남아 있다. [중립 실루엣 오버레이](character-previews/warrior-refinement/neutral/reference-comparison.png) · [무장 실루엣 오버레이](character-previews/warrior-refinement/armed/reference-comparison.png)

기존 게임 개발 화면에서 각 후보 GLB를 임시로 불러와 첫 지점 1명·40명, 최종 지점 40명, 첫 지점 2.4배 확대 40명을 각각 촬영했다. 일반 적 90명과 보스를 함께 표시한 8개 정적 장면에서 콘솔·WebGL 오류는 0건이었다. 첫 지점 기본 배율에서 같은 방향을 보는 병력의 밝은 검은 식별된다. 몸 뒤로 방패가 가려지는 방향이 있고 기본 배율에서 금색 문양의 세부 형태는 읽기 어렵다. 관절 변형, 동작 중 장비 간섭, 전투 FPS는 이번 정적 검수 범위 밖이다. 리깅·애니메이션과 플레이용 모델 교체는 외형 승인 이후 단계다. [중립 게임 검수 기록](character-previews/warrior-refinement/neutral/game-check.json) · [무장 게임 검수 기록](character-previews/warrior-refinement/armed/game-check.json)

## 편집 원본과 재생성

[중립 Blender 원본](../assets/characters/warrior/source/warrior_neutral_refined.blend) · [무장 Blender 원본](../assets/characters/warrior/source/warrior_armed_refined.blend) · [중립 GLB](character-previews/warrior-refinement/neutral/warrior-neutral.glb) · [무장 GLB](character-previews/warrior-refinement/armed/warrior-armed.glb)

```powershell
python tools/characters/blender.py --script tools/characters/blender_warrior_body.py
python tools/characters/blender.py --script tools/characters/blender_warrior_body.py -- --armed
node tools/characters/preview_blockout.mjs --neutral
node tools/characters/preview_blockout.mjs --armed
```
