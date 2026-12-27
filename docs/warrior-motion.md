# 전사 동작과 유닛 방향 검수

일반 게임에서 전사를 선택하고 우클릭으로 이동시킨 뒤 **본진 복귀**를 누르면 방향 전환과 보행을 볼 수 있다. 본진 앞에 적이 접근하면 검으로 공격한다. [게임 시작](../index.html) · [모델 회전·확대](../assets/characters/preview.html) · [이전 동작 검수 화면](character-previews/warrior-motion/review.html)

## 2026-12-22 재질과 장비 마감

`animate_warrior.py`의 `refine_surfaces()`가 기존 `warrior_game.blend`를 연 뒤 플레이용 사본에만 마감을 적용한다. 대검 양쪽에 좁은 능선을 내고, 버클과 가드의 모서리를 깎고, 방패 테두리에 황동 리벳 11개를 추가했다. 아래의 첫 제작 기록과 보행·공격 비교 영상은 마감 전 자료다.

[정면 사선 비교](character-previews/warrior-motion/steel-front.png) · [검을 든 자세](character-previews/warrior-motion/steel-sword.png) · [게임 화면 비교](character-previews/warrior-motion/steel-game.png)

## 2026-12-21 보행과 공격 보정

[변경 전후 비교 영상](character-previews/warrior-motion/weight-comparison.mp4)은 같은 각도와 시각에 두 GLB를 게임의 WebGL 렌더러로 그렸다. 왼쪽은 변경 전, 오른쪽은 변경 후다. 보행과 두 방향의 공격을 원본 속도로 반복한다. 아래의 기존 GIF와 군집 성능 자료는 보정 전 기록이다.

보행에서는 발을 디딘 직후 무릎을 굽히고 골반과 가슴을 반대로 돌린다. 검 끝은 손목보다 늦게 움직인다. 공격은 준비 때 뒤로 물러난 상체가 골반 회전을 따라 앞으로 나가고, 검을 내리친 뒤까지 무릎이 굽혀진다. 방패를 옆으로 열어 땋은 머리와 겹치지 않게 했다.

Blender 5.3.0에서 [리그 검사](character-previews/warrior-motion/rig-check.json)를 다시 실행했다. 검사한 키에서 검날·방패와 검사 대상 사이의 교차는 0건이었다. 접지 구간의 발 미끄러짐과 바닥 아래 오차는 각각 모델 단위 0.000001 미만이었다.

## Blender 모델과 동작

무장 전사의 기존 Blender 원본에서 시작했다. 본체·검·방패의 삼각형 8,412개와 재질 24개를 유지했다. 20개 기본 관절에 묶은 머리, 땋은 머리, 등 털 장식의 보조 관절을 추가했다. 게임용 GLB는 메시 3개, 스킨 1개, 관절 23개이며 원점은 두 발 사이의 지면이다. 장비는 각 손에 고정했다. [편집 원본](../assets/characters/warrior/source/warrior_motion.blend) · [게임용 GLB](../assets/characters/warrior/warrior_motion.glb) · [이전 무장 원본](../assets/characters/warrior/source/warrior_game.blend)

| 동작 | 원본 길이 | 포즈와 인게임 재생 |
|---|---:|---|
| 대기 | 2.80초 | 낮게 든 검과 방패를 유지하며 호흡과 좌우 무게 이동이 반복된다. 유닛마다 다른 위상에서 시작한다. |
| 이동 | 0.64초 | 접지발이 뒤로 움직이는 거리와 골반·상체 회전을 맞췄다. 게임에서는 실제 이동량과 표시 크기로 보폭을 계산한다. 멈춘 뒤 0.09초의 유예를 둔다. |
| 공격 | 0.96초 | 제공된 12프레임 GIF에서 검을 올리는 정점, 가로지르는 구간, 낮은 끝 자세를 읽어 손목·검 방향·흉곽·골반의 키를 잡았다. 원본 0.54초에 접촉한다. |

세 클립은 제자리 동작이다. 보행 시 발을 딛는 구간에서 일정한 속도를 유지하고 공격 시 몸통과 검이 먼저 움직인 뒤 머리·등 털·겹옷이 따라오도록 했다. Blender에서 50 Hz로 관절 키를 구웠고 게임은 0.10초 동안 관절 포즈를 블렌딩한다. 공격 시간은 원본 길이와 실제 공격 주기의 90% 중 짧은 값이다. 접근 중에는 거리와 재사용 대기시간으로 준비 동작을 시작한다. 이미 닿아 즉시 피해를 주는 경우에는 같은 프레임에 접촉 자세와 기존 타격 효과를 표시한다. [대기 GIF](character-previews/warrior-motion/idle.gif) · [보행 GIF](character-previews/warrior-motion/walk.gif) · [공격 GIF](character-previews/warrior-motion/attack.gif) · [사용자 레퍼런스](../references/characters/warrior_attack_reference.gif)

## 이동·전투 방향

이전 렌더러는 GLB 정면인 +Z를 화면 위쪽으로 환산했다. 실제 셰이더에서 +Z는 아래쪽으로 투영되므로 세로 방향에서 진행 방향과 정면이 어긋났다. 이동을 지시한 방향과 충돌을 해소한 뒤의 실제 변위가 달라질 때도 있었다.

현재는 아군·일반 적·보스가 같은 월드 회전 보간을 사용한다. 이동 명령이 있는 프레임에는 경계와 몸체 밀어내기까지 적용한 최종 변위를 읽고, 사거리 안에서는 공격 대기 중에도 대상 쪽으로 돈다. 제자리에서 밀려난 경우에는 보행을 시작하지 않는다. 작은 변위는 초당 0.8 월드 단위에서 걸러내고 회전 응답 계수는 초당 17이다. 화면을 그릴 때만 월드 방향을 카메라의 투영 기저와 모델의 정면 보정값으로 변환한다. [8방향 게임 영상](character-previews/warrior-motion/eight-directions.mp4)

## 실행 검수

| 항목 | 실제로 확인한 결과 |
|---|---|
| Blender 원본 | 세 클립을 정면·측면·사선·게임 경사각에서 렌더했다. 50 Hz의 모든 키에서 검날·방패판의 정점과 해당 손 관절의 최대 오차는 모델 단위 0.00000054 이하였다. 루프 양끝 관절 행렬의 최대 차이는 0.00000027 이하였다. |
| 관통과 접지 | 보행 중 방패가 옷단에, 공격 중 방패가 어깨 털과 땋은 머리 끝에 닿던 프레임을 찾아 방패 손의 궤적을 수정했다. 수정 후 검사한 모든 키에서 검날과 얼굴·상체·상완·의상·방패, 방패판과 검사 대상 의상의 삼각형 교차가 0건이었다. 접지 중 발의 앞뒤 미끄러짐과 바닥 아래 오차는 각각 모델 단위 0.0000006 이하였다. |
| 일반 플레이 | 시드 `BK6BBU`에서 시민 16명 중 전사 7명을 뽑고 총공격·후퇴를 실행했다. 첫 전투에서 세 상태와 실제 피해, 개발 화면에서 전사의 보행을 확인했다. 시작 자기 검사·콘솔·WebGL 오류는 0건이었다. |
| 방향 | 세 직업의 월드 8방향을 검사했다. 수렴 후 월드·투영 오차는 0.001° 미만이었다. 첫 지점의 해당 8방향에서 48방향 캐시 선택 후 최대 화면 각도 오차는 0.13°였다. 180° 반전 시 60 Hz에서 첫 프레임은 44.4°, 26프레임 후 남은 오차는 0.114°였다. 30·60·120 Hz에서 같은 시간 후 회전값이 일치했다. |
| 적과 카메라 조작 | 일반 적과 보스가 화면 그리기에 전달한 8방향의 최대 오차는 0.0001° 이하였다. 일반 게임의 실시간 프레임 루프에서 브라우저 휠로 약 2배 확대하고 왼쪽 버튼으로 드래그한 뒤 축소했다. 카메라 이동 중 같은 월드 방위가 유지됐고 기본 배율에서 최초 시점으로 돌아왔다. |
| 경로·목표 전환 | 원형 영역 둘레의 경유점을 따라가며 측정한 최대 추종 오차는 3.58°였다. 몸체에 밀려 옆으로 이동한 경우 최종 변위와 목표 방위의 오차는 0°였다. 공격 대기 중 이동한 대상 추적, 즉시 타격, 정지 후 마지막 방향 유지도 확인했다. 이 경로 시험에는 지정한 경유점을 사용했다. |
| 시야·캐시 | 확대·이동한 카메라에서 같은 월드 방위의 투영 방향이 유지됐다. 시야 밖에서 한 프레임에 0.8 월드 단위를 이동한 유닛의 스프라이트 요청은 0건이었다. 게임 캐시의 공격 29포즈 전체와 대기 1포즈·이동 2포즈를 48방향으로 검사해 네 테두리에 닿는 불투명 픽셀이 없음을 확인했다. |
| 전투 회귀 | 이전 커밋 `c149809`와 같은 시드·뽑기 16회·총공격·후퇴·고정 1/60초로 30초를 진행했다. 매초 기록한 아군·적 위치, 체력, 쿨다운, 본진 체력, 지점, 미네랄, 처치 수의 SHA-256이 일치했다. |

동작별 렌더, 실제 전투 캡처, 관절 오차와 방향별 원시 수치는 개별 파일로 남겼다. [렌더·동영상](character-previews/warrior-motion/review.html) · [전투 화면](character-previews/warrior-motion/playable-battle.png) · [Blender 검사](character-previews/warrior-motion/rig-check.json) · [게임 검사](character-previews/warrior-motion/playable-check.json) · [방향·전투 기록](character-previews/warrior-motion/motion-check.json)

## 군집 성능

Windows의 RTX 3080, Chrome 158 헤드리스, 1440×1000, DPR 1에서 측정했다. 첫 지점 기본 배율에 혼합 등급 전사 40명·일반 적 90명·보스 1명을 배치했다. 동일한 검수 장면을 이전 커밋과 현재 버전에서 각각 30프레임 예열하고 120프레임의 실제 브라우저 프레임 간격을 기록했다. 세 번째 조건은 40명이 서로 다른 위상으로 원을 따라 도는 장면이다.

| 조건 | 버전 | 평균 FPS | 프레임 중앙값 / P95 | 캐시 적중 | 종료 시 캐시 픽셀 |
|---|---|---:|---:|---:|---:|
| 같은 방향 보행 | 이전 | 158.4 | 6.1 / 6.2 ms | 97.25% | 30.94 MiB |
| 같은 방향 보행 | 현재 | 165.0 | 6.1 / 6.2 ms | 96.85% | 8.86 MiB |
| 동시 공격 | 이전 | 165.0 | 6.1 / 6.1 ms | 99.77% | 2.62 MiB |
| 동시 공격 | 현재 | 165.0 | 6.1 / 6.2 ms | 99.32% | 1.92 MiB |
| 개별 방향 회전 | 이전 | 63.7 | 17.8 / 19.1 ms | 48.93% | 48.00 MiB |
| 개별 방향 회전 | 현재 | 156.0 | 6.1 / 7.2 ms | 80.03% | 48.00 MiB |

한 포즈의 관절 행렬을 본체·검·방패가 공유한다. 게임 스프라이트는 30포즈/초·48방향이며 실제 표시 크기에 따라 96×128 또는 192×256을 사용한다. 최대 캐시 픽셀 예산은 48 MiB다. 개별 회전 조건에서 캐시 미스 생성 시간의 누계는 723.6 ms에서 198.4 ms로 줄었다. 게임 시야 밖 유닛은 시뮬레이션과 방향만 갱신한다. [프레임 및 캐시 측정 원본](character-previews/warrior-motion/motion-check.json)

군집 수치는 렌더링 전용 장면의 짧은 데스크톱 측정이다. 실제 한 판 전체의 프레임 시간, 모바일·내장 GPU, 브라우저와 GPU 복사본을 포함한 총 메모리, 모든 의상 조각 사이의 상호 관통은 미측정이다. 게임 방향 캐시는 7.5° 간격이므로 연속 회전과 차이가 있다. 차기 시각 검토에서는 최종 지점의 실제 병력 밀도에서 검을 드는 정점과 접촉이 얼마나 잘 읽히는지 확인하는 것이 좋다.

## 변경 파일과 재현 방법

- 게임의 이동·전투 상태와 렌더 연결은 `index.html`, GPU 스킨 계산과 방향별 캐시는 `assets/characters/gltf.js`, `assets/characters/renderer.js`에 있다.
- 무장 원본에서 새 클립을 제작하는 파일은 `tools/characters/animate_warrior.py`다. 기존 내보내기 함수는 `rig_refined_warrior.py`에서 재사용한다. `bundle_models.py`가 새 GLB에서 `assets/characters/models.js`와 `manifest.json`을 생성한다.
- Blender 검수는 `check_motion_rig.py`와 `render_warrior_motion.py`, 게임 검수는 `preview_blockout.mjs`, `verify_playable_warrior.mjs`, `verify_warrior_motion.mjs`에 있다. 아래 명령은 저장소 루트에서 실행한다. 렌더와 영상 인코딩에는 FFmpeg가 필요하다.

```powershell
python tools/characters/blender.py --script tools/characters/animate_warrior.py
python tools/characters/bundle_models.py
python tools/characters/blender.py --script tools/characters/check_motion_rig.py
python tools/characters/blender.py --script tools/characters/render_warrior_motion.py
node tools/characters/preview_blockout.mjs --play
node tools/characters/preview_blockout.mjs --motion
```
