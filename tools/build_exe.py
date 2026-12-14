"""실행 파일 만들기 (2026-11-21 퀄리티 계획 3-1). 파이썬 없는 Windows PC에서 켜지는 폴더 + zip을 만든다.

실행: python tools/build_exe.py            (PyInstaller 필요: python -m pip install pyinstaller)
결과: dist/Haze/Haze.exe (폴더째 옮겨야 한다), dist/Haze_win64.zip (나눠 줄 파일)

- 한 폴더(onedir) 방식: 한 파일(onefile)보다 켜질 때 빠르고 백신 오탐이 적다.
- 콘솔 창 없이(windowed) 켠다. 오류는 저장 폴더의 기록 파일에 남긴다(계획 3-2).
- 게임이 읽는 폴더만 넣는다(INCLUDE). 원화(forge, 600MB)·컨셉·발표·상점 그림은 넣지 않는다.
- SDL2 DLL은 pysdl2-dll 패키지(sdl2dll)에서 가져온다.
"""
import os
import shutil
import re
import subprocess
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
NAME = 'Haze'
# 게임 코드가 읽는 폴더 (tests/test_build.py가 src를 훑어 빠진 것이 없는지 본다)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import config  # noqa: E402

# T4 (2026-12-14): 넣을 폴더를 손으로 적던 목록(INCLUDE)에서 '넣지 않을 것만 적는' 목록(SKIP)으로 바꿨다.
# 11월 목록에는 assets/light(빛 시트)와 assets/rooms(구운 방)가 없어 그대로 만들면 exe에서 빠졌다.
# 이제 assets/ 아래에 새 폴더·파일이 생기면 저절로 들어간다. 빼야 하는 원화·자료만 여기에 적는다.
# S5: 배경음악은 고른 묶음(config.MUSIC_SET) 폴더 하나만 넣는다 (두 묶음을 다 넣으면 60MB를 넘는다)
MUSIC_FOLDER = 'assets/' + config.MUSIC_DIRS[config.MUSIC_SET]
SKIP = (
    'assets/concept', 'assets/presentation_examples', 'assets/store',          # 컨셉·발표·상점 그림 (게임이 읽지 않는다)
    'assets/sfx_src',                                                           # 효과음을 굽기 전 원본
    'assets/sfx_v3_s2', 'assets/sfx_v6_e2', 'assets/sfx_v6_e3',                 # 효과음 듣기 V로 옛 판과 비교하는 묶음 (개발용)
    'assets/sfx_v6_z2a',                                                        # Z2-fix가 다시 만든 여섯 소리의 12/14 판 (되돌리기용, 게임이 읽지 않는다)
) + tuple('assets/' + d for d in config.MUSIC_DIRS.values() if 'assets/' + d != MUSIC_FOLDER)   # 고르지 않은 곡 묶음
SPRITE_FOLDERS = ('assets/sprites/unified',)     # sprites 아래는 게임이 읽는 이것만 (forge 500MB·gemini·pixellab 원본은 넣지 않는다)


def include_folders():
    """exe에 넣을 폴더: assets/의 모든 폴더(SKIP 빼고, sprites는 SPRITE_FOLDERS만) + data."""
    out = []
    for name in sorted(os.listdir(os.path.join(ROOT, 'assets'))):
        rel = 'assets/' + name
        if not os.path.isdir(os.path.join(ROOT, rel)) or rel in SKIP:
            continue
        if name == 'sprites':
            out += [f for f in SPRITE_FOLDERS if os.path.isdir(os.path.join(ROOT, f))]
        else:
            out.append(rel)
    return tuple(out) + ('data',)


INCLUDE = include_folders()
# 게임 실행에 필요 없는데 딸려 들어오는 큰 패키지 (numpy는 소리·그림 만드는 도구에서만 쓴다)
EXCLUDE = ('IPython', 'jedi', 'parso', 'numpy', 'scipy', 'matplotlib', 'tkinter', 'pytest', 'pygments', 'prompt_toolkit', 'zmq')
ICON_SOURCE = 'assets/sprites/unified/hero6_idle_1.png'    # T4: 지금 주인공 (전 n09_idle_1, 옛 주인공)
ICON_DOT = 2                                                 # 그 그림의 도트 한 칸 크기(px): 1배로 줄인 뒤 정수배로 키운다


# ----- 점검: 게임이 읽는 폴더가 모두 들어가는가 (T4) -----
_LITERAL = re.compile(r"""[f]?['"]([a-z0-9_]+)/[^'"\n]*?\.(?:png|wav|ogg|mp3|json|ttf)['"]""")
_JOINED = re.compile(r"""(?:ASSET_DIR|'assets')\s*,\s*'([a-z0-9_]+)'""")


def folders_read_by_game():
    """src/*.py에서 에셋 경로 글자('backgrounds/x.png', f'light/{k}.png', os.path.join(ASSET_DIR, 'rooms', ...))의 맨 앞 폴더와
    PRELOAD_FOLDERS, 효과음·곡 묶음 폴더. assets/ 아래에 실제로 있는 폴더 이름만 돌려준다."""
    import glob
    names = set()
    for path in glob.glob(os.path.join(ROOT, 'src', '*.py')):
        text = open(path, encoding='utf-8').read()
        names |= set(_LITERAL.findall(text)) | set(_JOINED.findall(text))
    import assets
    names |= {f.split('/')[0] for f in assets.PRELOAD_FOLDERS}
    names |= set(config.SFX_CHAIN[config.SFX_SET]) | {config.MUSIC_DIRS[config.MUSIC_SET], 'fonts'}
    return sorted(n for n in names if os.path.isdir(os.path.join(ROOT, 'assets', n)))


def missing_folders():
    """게임이 읽는데 exe에 넣지 않는 폴더 (빈 목록이면 통과). sprites는 sprites/unified만 본다."""
    out = []
    for n in folders_read_by_game():
        rel = 'assets/' + n
        if n == 'sprites':
            continue
        if rel not in INCLUDE:
            out.append(rel)
    return out


def missing_in_bundle(bundle):
    """만든 exe 폴더(dist/Haze/_internal)에 원본 폴더의 파일이 다 있는가. 빠진 파일 목록 (상대 경로)."""
    out = []
    for folder in INCLUDE:
        src = os.path.join(ROOT, folder)
        for dirpath, _dirs, files in os.walk(src):
            for fn in files:
                rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
                if not os.path.exists(os.path.join(bundle, rel)):
                    out.append(rel.replace(os.sep, '/'))
    return out


def make_icon(out_path):
    """주인공 대기 그림을 정사각형에 놓고 최근접으로 키워 아이콘(.ico)을 만든다 (빌드용, 게임 화면에는 안 쓴다).
    T4: 2px 도트 그림이라 먼저 1배로 줄여(잃는 픽셀 없음) 256 안에서 가장 큰 정수배로 키운다."""
    from PIL import Image
    im = Image.open(os.path.join(ROOT, ICON_SOURCE)).convert('RGBA')
    l, t, r, b = im.getbbox()
    d = ICON_DOT
    im = im.crop((l // d * d, t // d * d, -(-r // d) * d, -(-b // d) * d))
    im = im.resize((im.width // d, im.height // d), Image.NEAREST)
    side = max(im.size)
    square = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    square.paste(im, ((side - im.width) // 2, side - im.height))
    k = max(1, 256 // side)
    big = square.resize((side * k, side * k), Image.NEAREST)
    canvas = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    canvas.paste(big, ((256 - big.width) // 2, (256 - big.height) // 2))
    canvas.save(out_path, sizes=[(256, 256), (64, 64), (48, 48), (32, 32), (16, 16)])


def build():
    gone = missing_folders()
    if gone:
        raise SystemExit(f'게임이 읽는데 exe에 넣지 않는 폴더: {gone} (tools/build_exe.py의 SKIP을 확인)')
    work = os.path.join(ROOT, 'build', 'pyinstaller')
    dist = os.path.join(ROOT, 'dist')
    os.makedirs(work, exist_ok=True)
    icon = os.path.join(work, 'haze.ico')
    make_icon(icon)
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--name', NAME,
            '--icon', icon, '--paths', os.path.join(ROOT, 'src'),
            '--workpath', work, '--specpath', work, '--distpath', dist,
            '--collect-all', 'sdl2dll', '--hidden-import', 'transitions']
    for mod in EXCLUDE:
        args += ['--exclude-module', mod]
    for folder in INCLUDE:
        args += ['--add-data', f'{os.path.join(ROOT, folder)}{os.pathsep}{folder}']
    args.append(os.path.join(ROOT, 'src', 'main.py'))
    subprocess.run(args, check=True, cwd=ROOT)
    shutil.copyfile(os.path.join(ROOT, 'assets', 'fonts', 'OFL.txt'), os.path.join(dist, NAME, 'FONT_LICENSE_OFL.txt'))
    with open(os.path.join(dist, NAME, 'README.txt'), 'w', encoding='utf-8') as f:
        f.write('헤이즈 (HAZE)\n\nHaze.exe를 실행한다. 이 폴더(_internal 포함)를 통째로 옮겨야 한다.\n'
                '설정·저장은 사용자 폴더의 .haze_options.json, .haze_save.json에 남는다.\n')
    dropped = missing_in_bundle(os.path.join(dist, NAME, '_internal'))
    if dropped:
        raise SystemExit(f'exe 폴더에 빠진 에셋 {len(dropped)}개: {dropped[:10]}')
    zip_path = os.path.join(dist, f'{NAME}_win64.zip')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        base = os.path.join(dist, NAME)
        for dirpath, _dirs, files in os.walk(base):
            for fn in files:
                full = os.path.join(dirpath, fn)
                z.write(full, os.path.join(NAME, os.path.relpath(full, base)))
    return os.path.join(dist, NAME, NAME + '.exe'), zip_path


if __name__ == '__main__':
    exe, zp = build()
    print('실행 파일', os.path.relpath(exe, ROOT))
    print('나눠 줄 zip', os.path.relpath(zp, ROOT), f'{os.path.getsize(zp) // 1024 // 1024}MB')
