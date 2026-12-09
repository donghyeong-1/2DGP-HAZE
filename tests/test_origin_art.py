"""최종 보스 N-00 원형·동료 실험체 그림(O2, 2026-12-09)이 등록된 이름대로 있는지 확인한다.

- sprites.ORIGIN_SETS의 이름이 모두 FRAMES에 있고, 1..장수 파일이 다 있다.
- 장수·기준점이 이름표(assets/sprites/pixellab/origin_v6/FRAMES.md의 표)와 같다.
- 칼 16방향은 같은 캔버스·가운데 기준점이고, 방향 고르기 함수가 0=오른쪽, 반시계로 22.5도씩이다.
- 보스 세 페이즈는 같은 동작 이름을 가지며(P3는 phase 없음) 같은 캔버스다.
실행: python tests/test_origin_art.py 또는 pytest
"""
import os
import re
import sys

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))

import sprites  # noqa: E402

UNI = os.path.join(ROOT, 'assets', 'sprites', 'unified')
TABLE = os.path.join(ROOT, 'assets', 'sprites', 'pixellab', 'origin_v6', 'FRAMES.md')


def table_rows():
    rows = {}
    pat = re.compile(r'^\| `([a-z0-9_]+)` \| (\d+) \| \((\d+), (\d+)\) \| (\d+)x(\d+) \|')
    with open(TABLE, encoding='utf-8') as fp:
        for line in fp:
            m = pat.match(line)
            if m:
                rows[m.group(1)] = tuple(int(v) for v in m.groups()[1:])
    return rows


def test_every_origin_set_is_registered_with_files():
    assert len(sprites.ORIGIN_SETS) == len(set(sprites.ORIGIN_SETS))
    for name in sprites.ORIGIN_SETS:
        assert name in sprites.FRAMES, name
        count = sprites.FRAMES[name][0]
        assert count >= 1, name
        for n in range(1, count + 1):
            assert os.path.exists(os.path.join(UNI, f'{name}_{n}.png')), f'{name}_{n}.png'
        assert not os.path.exists(os.path.join(UNI, f'{name}_{count + 1}.png')), f'{name}: 등록 장수보다 파일이 많다'


def test_frame_counts_and_anchors_match_the_table():
    rows = table_rows()
    assert set(rows) == set(sprites.ORIGIN_SETS), set(rows) ^ set(sprites.ORIGIN_SETS)
    for name, (count, ax, ay, w, h) in rows.items():
        assert sprites.FRAMES[name] == (count, ax, ay), (name, sprites.FRAMES[name], rows[name])
        assert Image.open(os.path.join(UNI, f'{name}_1.png')).size == (w, h), name


def test_boss_phases_share_motion_names_and_canvas():
    for motion in sprites.ORIGIN_MOTIONS:
        for prefix in sprites.ORIGIN_PHASES:
            name = f'{prefix}_{motion}'
            if prefix == 'v6_origin_p3' and motion == 'phase':
                assert name not in sprites.FRAMES
                continue
            assert Image.open(os.path.join(UNI, f'{name}_1.png')).size == (256, 256), name
    for ally in sprites.ORIGIN_ALLIES:
        for motion in sprites.ORIGIN_ALLY_MOTIONS:
            assert Image.open(os.path.join(UNI, f'{ally}_{motion}_1.png')).size == (192, 192)


def test_blade_directions():
    sizes = {Image.open(os.path.join(UNI, f'origin_blade_{k:02d}_1.png')).size for k in range(16)}
    assert sizes == {(128, 128)}
    assert {sprites.FRAMES[f'origin_blade_{k:02d}'] for k in range(16)} == {(1, 64, 64)}
    assert sprites.origin_blade(0) == 'origin_blade_00'
    assert sprites.origin_blade(90) == 'origin_blade_04'
    assert sprites.origin_blade(180) == 'origin_blade_08'
    assert sprites.origin_blade(-90) == 'origin_blade_12'
    assert sprites.origin_blade(350) == 'origin_blade_00'
    # 0번은 칼끝이 오른쪽: 오른쪽 절반이 왼쪽 절반보다 가늘다(손잡이·코등이가 왼쪽)
    import numpy as np
    a = np.asarray(Image.open(os.path.join(UNI, 'origin_blade_00_1.png')))[:, :, 3] > 0
    cols = a.sum(axis=0)
    xs = np.nonzero(cols)[0]
    mid = (xs.min() + xs.max()) // 2
    assert cols[xs.min():mid].max() > cols[mid:xs.max() + 1].max()
    # 4번(위)은 0번을 반시계로 90도 돌린 것
    b = np.asarray(Image.open(os.path.join(UNI, 'origin_blade_04_1.png')))
    assert (np.rot90(np.asarray(Image.open(os.path.join(UNI, 'origin_blade_00_1.png')))) == b).all()


def test_portraits_and_card_exist():
    for n in (1, 2):
        assert Image.open(os.path.join(ROOT, 'assets', 'portraits', f'origin_{n}.png')).size == (200, 200)
    assert Image.open(os.path.join(ROOT, 'assets', 'backgrounds', 'boss_card_origin.png')).size == (1920, 400)


if __name__ == '__main__':
    for fn in [v for k, v in dict(globals()).items() if k.startswith('test_')]:
        fn()
        print('통과', fn.__name__)
