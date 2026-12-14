"""실행 파일(PyInstaller) 준비 테스트 (빌드 없이). 실행: python tests/test_build.py

2026-11-21 퀄리티 계획 3-1: 파이썬 없는 PC에서 켜지는 실행 파일.
- 실행 파일 안에서는 에셋·데이터를 PyInstaller가 풀어 둔 폴더(sys._MEIPASS)에서 찾는다.
- 빌드에 넣는 폴더(tools/build_exe.INCLUDE)가 게임 코드가 읽는 폴더를 모두 덮는다. 원화(forge)·컨셉·발표 자료는 넣지 않는다.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import assets  # noqa: E402
import build_exe  # noqa: E402


def test_resource_root_uses_bundle_folder_when_frozen():
    assert os.path.abspath(assets.resource_root()) == ROOT                       # 개발: 저장소 폴더
    assert assets.resource_root(frozen=True, bundle=r'C:\game\_internal') == r'C:\game\_internal'


def test_build_includes_every_folder_the_game_reads():
    """T4 (12/14): 11월 목록에는 assets/light·assets/rooms가 없었다. 이제 src가 읽는 폴더를 훑어 모두 들어가는지 본다."""
    assert build_exe.missing_folders() == [], build_exe.missing_folders()
    read = build_exe.folders_read_by_game()
    for must in ('light', 'rooms', 'effects', 'backgrounds', 'ui', 'sfx_v6'):
        assert must in read, f'점검이 {must} 폴더를 찾지 못한다 (src를 훑는 규칙 확인)'
        assert 'assets/' + must in build_exe.INCLUDE, must
    assert 'data' in build_exe.INCLUDE
    for big in ('assets/sprites/forge', 'assets/sprites/gemini', 'assets/sprites/pixellab', 'assets/concept',
                'assets/presentation_examples', 'assets/store', 'assets/sfx_src'):
        assert big not in build_exe.INCLUDE and not any(i.startswith(big) for i in build_exe.INCLUDE), big


def test_new_asset_folders_go_in_by_themselves():
    """다른 작업이 assets/ 아래에 새 폴더를 만들어도 저절로 들어간다 (SKIP에 적은 것과 sprites 원본만 빠진다)."""
    for name in os.listdir(os.path.join(ROOT, 'assets')):
        rel = 'assets/' + name
        if not os.path.isdir(os.path.join(ROOT, rel)) or name == 'sprites':
            continue
        assert (rel in build_exe.INCLUDE) != (rel in build_exe.SKIP), rel
    assert 'assets/sprites/unified' in build_exe.INCLUDE


def test_missing_in_bundle_finds_dropped_files():
    import shutil
    import tempfile
    bundle = tempfile.mkdtemp()
    try:
        first = build_exe.INCLUDE[0]
        some = sorted(os.listdir(os.path.join(ROOT, first)))[0]
        gone = build_exe.missing_in_bundle(bundle)
        assert f'{first}/{some}' in gone
    finally:
        shutil.rmtree(bundle, ignore_errors=True)


def test_icon_is_the_current_hero():
    assert 'hero6_' in build_exe.ICON_SOURCE and os.path.exists(os.path.join(ROOT, build_exe.ICON_SOURCE))


def test_included_size_is_small():
    total = 0
    for folder in build_exe.INCLUDE:
        for dirpath, _dirs, files in os.walk(os.path.join(ROOT, folder)):
            total += sum(os.path.getsize(os.path.join(dirpath, f)) for f in files)
    assert total < 180 * 1024 * 1024, f'{total // 1024 // 1024}MB'              # 원화가 섞여 들어가지 않았다 (S4 60 -> 70MB, E2 -> 90MB,
    #                                                                              T4: 빠져 있던 빛 시트 27MB·구운 방 10MB를 넣어 122MB, Z1 곡 6MB -> 한도 180MB)


def test_title_logo_is_store_logo_at_1x():
    """퀄리티 계획 4-1: 타이틀 로고는 상점 로고(T29, 2x2 블록)를 정확히 절반으로 줄인 1배 그림 (tools/make_store_art.py)."""
    from PIL import Image
    big = Image.open(os.path.join(ROOT, 'assets', 'store', 'library_logo.png')).convert('RGBA')
    small = Image.open(os.path.join(ROOT, 'assets', 'ui', 'logo_title.png')).convert('RGBA')
    half = big.resize((big.width // 2, big.height // 2), Image.NEAREST)
    assert small.tobytes() == half.crop(half.getbbox()).tobytes()              # 잃는 픽셀 없이 절반
    src = open(os.path.join(ROOT, 'src', 'title_mode.py'), encoding='utf-8').read()
    assert "ui/logo_title.png" in src


def test_preload_loads_every_game_image_once():
    """첫 방 입장·첫 이펙트 때 그림을 읽느라 프레임이 끊기지 않게(점검 도구: 첫 입장 약 45ms) 시작할 때 미리 읽는다."""
    import pico2d
    loaded = []
    old = pico2d.load_image
    pico2d.load_image = lambda path: loaded.append(path) or object()
    try:
        assets._images.clear()
        n = assets.preload(sounds=False)
    finally:
        pico2d.load_image = old
    names = set(assets._images)
    assert len(loaded) >= n > 300                                         # 그림 n장 + 적 테두리 판
    for must in ('props/cell_bulb_1.png', 'decor/haze_teal_panel.png', 'ui/wipe_08.png', 'backgrounds/far_cell.png',
                 'sprites/unified/n09_idle_1.png'):
        assert must in names, must
    assets._images.clear()


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
