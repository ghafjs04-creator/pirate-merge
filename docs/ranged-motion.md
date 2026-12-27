# 저격수·광역 V2 동작 검토

## 2026-12-28 게임 적용

[실제 플레이 영상](character-previews/ranged-motion/gameplay.mp4) · [전투 화면](character-previews/ranged-motion/battle.jpg) · [군집 화면](character-previews/ranged-motion/crowd.jpg)

승인된 `sniper_motion.glb`와 `mage_motion.glb`를 각각 `assets/characters/sniper/`와 `assets/characters/mage/`에 복사하고 `python tools/characters/bundle_models.py`로 묶었다. 기존 정적 파일은 보존했다. 새 시안을 생성해도 플레이용 파일은 자동 교체되지 않는다.

일반 모드에서 시드 RangedV2, 0단계로 시작해 시민 18명을 뽑았다. 5.5초부터 7초 동안 전장 캔버스를 고정 시간 간격으로 녹화했다. 피해 시점에 저격 30회, 광역 20회, 전사 14회 모두 원본 0.54초 자세를 선택했다. 렌더러는 같은 30fps 구간의 준비 자세와 판정 자세를 따로 저장한다. 우클릭 이동과 본진 복귀는 별도로 확인했다.

## 적용 전 동작 검토
[영상](character-previews/ranged-motion/review.mp4) · [반복 GIF](character-previews/ranged-motion/review.gif) · [준비](character-previews/ranged-motion/draw.jpg) · [판정](character-previews/ranged-motion/impact.jpg)

저장소 루트에서 `python tools/characters/blender.py --script tools/characters/animate_ranged.py`를 실행하면 각 직업의 `source/*_refined.blend`를 열어 같은 폴더에 `*_motion.blend`를 만들고 검토용 GLB만 이 문서의 영상 폴더에 저장한다. 실행 시 동작 사본을 덮어쓴다. 영상은 별도 촬영본이다.

Blender에서 리그를 선택하고 NLA 편집기에서 한 번에 한 트랙만 켠다. 기본은 Idle이다. 두 리그 모두 18관절이며 50fps로 작성했다.

| 트랙 | 프레임 | 검토할 부분 |
|---|---|---|
| Idle | 0~140 | 호흡과 손목, 수정의 부유 |
| Walk | 0~32 | 제자리 보행, 한 주기 전진 거리 0.84, 망토와 로브 |
| Attack | 0~48 | 27프레임의 활시위 복귀와 지팡이 전방 시전 |

영상의 세로 눈금이 원본 0.54초다. 실제 공격 시간은 기존 `characterPose()`가 공격 속도에 맞춘다. 공격 효과와 피해 계산은 `fight()`에 그대로 있다. 검토용 화살은 발사 시 사라지며 별도 투사체 판정을 만들지 않는다. 광역의 로브 안쪽 바지와 장화 윗단은 동작 사본에서 가렸다.

검토용 GLB를 임시 브라우저의 렌더러에서 재생했다. 초당 0.5·1·2·4회 공격으로 두 직업의 판정 순간을 각각 대입했을 때 모두 Attack 0.54초였고 이전 동작이 섞이지 않았다. 일반 게임의 `goldenCheck()`는 기준 20판과 일치했다.
