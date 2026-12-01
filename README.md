# 해적 키우기 (웹 게임)

스타크래프트1 유즈맵 "당첨된 해적 키우기"를 모티브로 만든 HTML/JS 웹 게임이에요. 게임 로직은 `index.html`에 있고, 3D 캐릭터 파일은 `assets/characters/`에 있어요. 저장소 전체를 내려받으면 브라우저에서 바로 열 수 있어요.

## 플레이 방법

1. 이 저장소를 내려받아요 (Code → Download ZIP, 또는 `git clone`).
2. `index.html`을 브라우저(Chrome 권장)로 열어요.
3. **게임시작**을 누르면 새 시드로 난이도 0단계가 시작돼요.

### 규칙 요약
- **시민 뽑기**로 가장 낮은 등급(9급) 유닛을 얻어요. 미네랄은 적을 잡아야만 들어와요.
- **같은 등급 두 마리를 합성**하면 한두 등급 위 유닛이 나와요(+1이 기본, 20% 확률로 +2). 합성은 본진(회복 구역) 안에서만 돼요.
- 유닛은 기능이 셋이에요. **전사**(근거리, 보스 피해를 덜 받음), **광역**(원거리, 주변 적까지 피해), **저격**(원거리, 보스에게 강함).
- **부대원** 목록에서 살아 있는 유닛 전원의 그림, 등급, 역할을 볼 수 있어요. 전장의 캐릭터는 전사의 방패, 광역의 지팡이, 저격의 활로 구분해요.
- 쿼터뷰 전투 화면이 월드 지형에 이어져요. **마우스 휠**로 확대하고 전장을 드래그하면 시야가 이동해요. 전장의 아군을 눌러 부대원 목록에서 해당 유닛을 찾을 수 있어요.
- 1~5번 보스와 각 성채를 정리한 뒤 최종 보스를 잡으면 클리어예요. 기지가 부서지면 패배해요. 전투 화면 오른쪽 아래에서 보스 진행도를 볼 수 있어요.
- 전투는 자동이에요. **총공격 / 후퇴**로 부대에 명령을 내려요. **자동 합성**이 켜져 있으면 본진에서 같은 등급인 두 기를 자동으로 합쳐요.
- 보스를 잡으면 강화 카드 한 장이 자동으로 적용돼요.

### 같이 겨루는 법
주소 끝에 `?dev=1`을 붙이면 기존 개발용 화면에서 시드와 난이도(0~7단계)를 고를 수 있어요. 같은 **시드**면 보스 특성, 카드, 합성 운이 똑같아요. 난이도별 연승 기록이 저장돼요(도중에 나가거나 재시작하면 패배로 기록).

## 개발

### 파일
- `index.html`: 게임 전체. 맨 위 `CONFIG`에 밸런스 수치가 모여 있어요.
- `CLAUDE.md`: 지금까지 정한 기획 결정과 이유, 기각한 대안. **고치기 전에 꼭 읽어 주세요.**
- `AGENTS.md`: Codex 등 AI 코딩 도구용 안내(CLAUDE.md를 따르라는 내용).
- `docs/balance-log.md`: 밸런스 측정 기록.
- `docs/ref-map-analysis.md`: 원작 맵 분석(규칙과 수치만).
- `tools/bot.js`: 밸런스 측정용 봇.

### 작업 규칙
- 밸런스 숫자(확률, 비용, 능력치, 보상)는 코드에 직접 쓰지 말고 `CONFIG`에 모아요.
- 기획 결정을 바꾸면 `CLAUDE.md`를, 측정을 하면 `docs/balance-log.md`를 같이 고쳐요.
- 게임이 한 파일이라 동시에 고치면 충돌이 잘 나요. 각자 브랜치에서 작업하고 Pull Request로 합쳐요. 누가 어느 부분을 고치는지 미리 말해 두면 좋아요.
- 원작 맵 파일은 저작권이 있어 저장소에 올리지 않아요(`ref/`는 `.gitignore`에 있음).

### 월드와 전투 영역

- `CONFIG.world`의 `minX`, `minY`, `maxX`, `maxY`는 월드 외곽 좌표예요. `tileSize`는 지형 타일의 한 변 길이예요.
- `CONFIG.battle.bounds`의 `behindBase`와 `beyondTarget`은 본진 뒤와 보스 지점 너머의 길이예요. `halfWidth`는 두 지점을 잇는 축에서 좌우로 갈 수 있는 거리예요. `stages[i].bounds` 또는 `finalBoss.bounds`에 지점별 값을 지정할 수 있어요. 생략한 값은 공통 설정을 따라요.
- `CONFIG.camera`의 `minZoom`과 `maxZoom`은 지점별 기본 배율(1.0) 기준이에요. `fitPadding`은 기본 배율에서 전투 경계와 화면 가장자리 사이의 여백이에요. `wheelSensitivity`는 휠 감도, `zoomResponse`는 보간 속도, `tilt`는 투영의 세로 압축 비율이에요. `dragThreshold`는 클릭과 드래그를 구분하는 거리(CSS px)예요. 기본 배율의 전투 시야가 이동 가능 범위가 되며, 축소하면 이 범위에 맞춰 중심이 조정돼요.

### 3D 캐릭터

- `assets/characters/preview.html`에서 실제 모델을 회전·확대할 수 있어요. 전사 동작을 Idle, Walk, Attack 중에서 선택할 수 있어요. WebGL을 지원하는 브라우저가 필요해요.
- 일반 게임에서 시민 뽑기로 전사를 얻은 뒤 총공격을 누르면 검을 들어 베는 동작을 볼 수 있어요. 후퇴를 누르면 전사가 돌아서서 기지로 걸어와요. 직업은 무작위예요. [게임 시작](index.html) · [동작별 GIF와 8방향 이동 영상](docs/character-previews/warrior-motion/review.html)
- `index.html?artTest=1`에서 1/10/20/40명, 적 90명과 보스, 직업·등급·동작·지점·배율·캐시를 바꿔 볼 수 있어요. 이 화면은 렌더링 시험용으로 전투와 전적 저장을 진행하지 않아요.
- 현재 플레이용 파일은 `assets/characters/warrior/warrior_motion.glb`예요. `python tools/characters/blender.py --script tools/characters/animate_warrior.py`와 `python tools/characters/bundle_models.py` 순서로 재생성해요. Windows Chrome에서 `node tools/characters/preview_blockout.mjs --play`로 실제 전투, `--motion`으로 방향·전투 재현·군집 성능을 검증해요. [원본, 재현 절차 및 검수 결과](docs/warrior-motion.md)
- 원본 GLB를 교체한 뒤 `python tools/characters/bundle_models.py`를 실행하면 인게임용 `models.js`와 통계 `manifest.json`이 갱신돼요. `build_models.py`는 기존 절차적 시안을 생성하며 업로드된 전사 파일을 보존해요.
- 레퍼런스 원본은 `references/characters/`, 검토 이미지와 적용 방식은 `docs/character-previews/`와 `docs/character-models.md`에 있어요.

### 밸런스 측정 (봇)
판단은 봇 60판 기준으로 해요(20판은 ±5판씩 흔들려요).

1. 이 폴더에서 로컬 서버를 띄워요: `python -m http.server 8765`
2. 브라우저로 `http://127.0.0.1:8765/index.html?dev=1`을 열고 개발자 도구 콘솔을 열어요.
3. `tools/bot.js` 내용을 콘솔에 붙여 넣고 실행한 뒤:

```js
await measure(60, false)   // 0단계 60판 (시드 S0~S59)
await measure(60, true)    // 7단계 60판
await measure(60, true, 'CONFIG.finalBoss.hp *= 1.1;')   // 후보 수치를 시뮬레이션 안에서만 적용
```

결과는 `{ 클리어: '17/60', 시간중앙값, 패배: { '5번': 30, ... } }` 형태예요. 봇은 재시작을 못 해서, 적을 다 잡은 뒤 5분 동안 변화가 없으면 '막힘'으로 셉니다(사람이면 재시작 = 패배). 봇은 기능을 골라 키우거나 손으로 유닛을 빼는 판단을 못 하니, 재미와 체감 난이도는 사람 플레이로 확인해야 해요.

현재 목표(봇 기준): 0단계 클리어 70~85%, 7단계 10~20%, 패배는 지점마다 나뉘게.
