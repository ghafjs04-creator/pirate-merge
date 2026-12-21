# Blender 작업 환경

2026-12-01 Windows에서 Blender 5.3.0, 내장 Python 3.13.13을 확인했다.
실행파일은 `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe`다.
일반 시스템 Python에 bpy를 설치할 필요는 없다. Blender 내장 Python에서 스크립트를 실행한다.

프로젝트 루트에서:

```powershell
python tools/characters/blender.py
python tools/characters/blender.py --check
python tools/characters/blender.py --script tools/characters/작업스크립트.py
python tools/characters/blender.py --open build/blender-check/warrior-workspace.blend
```

`--script` 뒤 `-- 인자`는 Blender 스크립트에 전달된다. 스크립트는 `sys.argv`의 `--` 뒤를 읽는다.
백그라운드 작업은 공장 기본값과 자동 실행 비활성화로 시작한다. 명시한 스크립트는 실행한다.
예외 발생 시 종료코드 1을 반환한다. 사용자 설정·확장 디렉터리는 프로젝트의
`build/blender-user/`로 분리한다. UI로 여는 경우에는 기존 사용자 설정을 사용한다.
실행기 탐색 순서는 `BLENDER_EXE`, PATH, Blender Foundation 설치 폴더다.
여러 버전이 설치되면 재현성을 위해 아래처럼 버전을 지정한다. 시스템 PATH는 변경하지 않았다.

```powershell
$env:BLENDER_EXE = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
python tools/characters/blender.py --check
```

환경 시험은 전사 V2 GLB의 메시·20본 스켈레톤·Idle/Walk/Attack을 가져온 뒤
시험 GLB, 편집 가능한 `.blend`, CPU Cycles 480×480 렌더와 `report.json`을
`build/blender-check/`에 저장한다. 이 폴더는 Git에서 제외한다.
시험은 기본 장면을 비운 별도 백그라운드 프로세스에서 실행하며 게임 원본은 교체하지 않는다.
실제 실행 성공을 확인했다. UI 수동 조작과 GPU Cycles 렌더는 이번 시험에 포함하지 않았다.

이후 수정 가능한 정식 원본은 직업별 `assets/characters/<직업>/source/`에 `.blend`로 관리한다.
레퍼런스는 `references/characters/`에 계속 분리한다. 이번 시험 파일은 정식 모델 원본으로 승인한 파일이 아니다.
Blender 내보내기가 성공해도 기존 커스텀 게임 로더와의 호환성을 보장하지 않는다.
정식 적용 전 스킨 24본 제한, 단색 재질, 텍스처·필수 확장 유무,
Idle/Walk/Attack 및 발바닥 원점·방향을 검사하고 게임 프리뷰에서 확인해야 한다.
검증한 GLB만 직업별 에셋 경로에 반영하고 `bundle_models.py`로 묶음을 갱신한다.

추가 설치나 사용자 권한 변경은 필요하지 않았다. 다음 모델 작업부터 이 실행기를 사용한다.
