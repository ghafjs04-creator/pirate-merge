"""프로젝트용 Blender 실행기. 일반 Python에서 실행하며 bpy는 Blender 내부에서 사용한다."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def executable():
    override = os.environ.get('BLENDER_EXE')
    if override:
        path = Path(override)
        if not path.is_file():
            raise SystemExit(f'BLENDER_EXE 경로를 확인해 주세요: {path}')
        return str(path)
    command = shutil.which('blender')
    if command:
        return command
    candidates = sorted(Path('C:/Program Files/Blender Foundation').glob('Blender */blender.exe'),
                        key=lambda p: p.stat().st_mtime, reverse=True)
    if candidates:
        return str(candidates[0])
    raise SystemExit('Blender를 찾지 못했어요. BLENDER_EXE에 blender.exe의 전체 경로를 지정해 주세요.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='bpy·모델 가져오기·저장·내보내기·렌더 시험')
    parser.add_argument('--script', type=Path, help='Blender 내부에서 실행할 Python 스크립트')
    parser.add_argument('--open', type=Path, help='Blender UI에서 열 .blend 파일')
    args, extra = parser.parse_known_args()
    if sum([args.check, bool(args.script), bool(args.open)]) > 1:
        parser.error('--check, --script, --open은 한 번에 하나만 사용해 주세요.')
    command = [executable()]
    if args.open:
        path = args.open.resolve(strict=True)
        subprocess.Popen(command+[str(path)], cwd=ROOT,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return
    if args.check or args.script:
        script = (Path(__file__).with_name('blender_check.py') if args.check else args.script).resolve(strict=True)
        command += ['--background', '--factory-startup', '--disable-autoexec',
                    '--python-exit-code', '1', '--python', str(script)]
        if extra:
            command += ['--'] + (extra[1:] if extra[0] == '--' else extra)
    else:
        command += ['--version']
    env = os.environ.copy()
    if args.check or args.script:
        for suffix in ['CONFIG', 'SCRIPTS', 'DATAFILES', 'EXTENSIONS']:
            folder = ROOT / 'build/blender-user' / suffix.lower()
            folder.mkdir(parents=True, exist_ok=True)
            env['BLENDER_USER_'+suffix] = str(folder)
    raise SystemExit(subprocess.run(command, cwd=ROOT, env=env).returncode)


if __name__ == '__main__':
    main()
