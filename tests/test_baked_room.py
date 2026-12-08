"""PC1 (2026-12-09): pixelcore로 구운 방 그림 시험 (구역 1 슬럼 전투방 pillars_08). 실행: python tests/test_baked_room.py

사용자: "지금 우리 맵 퀄리티가 너무 낮음 (파이썬으로 직선을 직직 그은 느낌)" -> 방 하나를 pixelcore로 구워 붙여 본다.
- 구운 그림은 격자와 픽셀 단위로 맞아야 한다(충돌은 격자 그대로): 벽 칸은 거의 불투명, 벽에서 떨어진 빈 칸은 거의 투명,
  얇은 발판 칸의 윗줄은 불투명(밟는 면), 문 자리는 막혀 있지 않다. 템플릿을 고치면 그림이 낡았다고 알린다(격자 해시).
- config.ROOM_ART 기본값 'tiles'면 방 그리기 기록이 PC1 전과 같다. 'baked'여도 구운 그림이 없는 방은 같다.
  'baked'인 pillars_08(슬럼)은 타일을 그리지 않고 새 원경·중경 -> 구운 방 -> 문 순서로 그리고, 빛 지도는 캐릭터 뒤·이펙트 앞에 곱하기로.
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import config  # noqa: E402

TEMPLATE, THEME = 'pillars_08', 'cell'
ROOMS = os.path.join(ROOT, 'assets', 'rooms')
MAX_ROOM_COLORS = 256      # 구운 방·배경: pixelcore 팔레트 한도(256)가 곧 색 수 한도. 빛이 만드는 중간색(mix ramps)이 들어가
                           # 타일의 64색으로는 등불 둘레가 띠로 갈라진다 (PC1에서 정함, docs/pixel_rules.md)


def _rows(template):
    with open(os.path.join(ROOT, 'data', 'rooms', template + '.txt'), encoding='utf-8') as f:
        return [line.rstrip('\r') for line in f.read().split('\n') if line.strip('\r') != '']


def _rgba(path):
    return np.asarray(Image.open(path).convert('RGBA'))


def check_grid_match(template=TEMPLATE, theme=THEME):
    rows = _rows(template)
    a = _rgba(os.path.join(ROOMS, f'{template}_{theme}.png'))[:, :, 3] > 0
    planks = _rgba(os.path.join(ROOMS, f'{template}_{theme}_planks.png'))[:, :, 3] > 0
    assert not (a & planks).any(), '방 그림과 발판 그림이 겹친다'
    a = a | planks
    t = config.TILE
    assert a.shape == (len(rows) * t, len(rows[0]) * t), a.shape
    solid = [[ch == '#' for ch in line] for line in rows]
    walls, frees = [], []
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            cell = a[r * t:(r + 1) * t, c * t:(c + 1) * t]
            if ch == '#':
                walls.append(cell.mean())
                assert cell.mean() >= 0.75, f'벽 칸 ({c},{r})이 비어 있다: 불투명 {cell.mean():.2f}'
            elif ch == '=':
                top = cell[:2].any(axis=0)                        # 칸의 맨 윗줄(게임 2px = 그림 1px)이 밟는 면
                assert top.mean() >= 0.9, f'발판 칸 ({c},{r})의 윗줄이 비어 있다: {top.mean():.2f}'
            elif ch in 'LRUD':
                assert cell.mean() <= 0.2, f'문 칸 ({c},{r})이 막혀 있다: 불투명 {cell.mean():.2f}'
            else:
                near = any(0 <= r + dr < len(rows) and 0 <= c + dc < len(line) and (solid[r + dr][c + dc] or rows[r + dr][c + dc] == '=')
                           for dr in range(-2, 3) for dc in range(-2, 3))
                if not near:
                    frees.append(cell.mean())
                    assert cell.mean() <= 0.15, f'벽에서 떨어진 빈 칸 ({c},{r})이 가려져 있다: 불투명 {cell.mean():.2f}'
    assert np.mean(walls) >= 0.95, np.mean(walls)
    assert frees and np.mean(frees) <= 0.04, np.mean(frees)


def _two_px(a):
    return a.shape[0] % 2 == 0 and a.shape[1] % 2 == 0 and (a[0::2, 0::2] == a[1::2, 1::2]).all() \
        and (a[0::2, 0::2] == a[0::2, 1::2]).all() and (a[0::2, 0::2] == a[1::2, 0::2]).all()


def check_pixels(template=TEMPLATE, theme=THEME):
    meta = json.load(open(os.path.join(ROOMS, f'{template}_{theme}.json'), encoding='utf-8'))
    room = _rgba(os.path.join(ROOMS, f'{template}_{theme}.png'))
    light = _rgba(os.path.join(ROOMS, f'{template}_{theme}_light.png'))
    planks = _rgba(os.path.join(ROOMS, f'{template}_{theme}_planks.png'))
    plug = _rgba(os.path.join(ROOMS, f'{template}_{theme}_plug.png'))
    far = _rgba(os.path.join(ROOT, 'assets', meta['far']))
    mid = _rgba(os.path.join(ROOT, 'assets', meta['mid']))
    for which in ('far', 'mid'):                                       # 빛 지도용으로 밝힌 판도 같은 크기·같은 알파
        lm = _rgba(os.path.join(ROOT, 'assets', meta[which][:-4] + '_lm.png'))
        base = far if which == 'far' else mid
        assert lm.shape == base.shape and (lm[:, :, 3] == base[:, :, 3]).all() and _two_px(lm), which
    rows = _rows(template)
    t = config.TILE
    for r, line in enumerate(rows):                                   # 문 막이는 문 칸을 가득 채운다 (이어진 방이 없는 문)
        for c, ch in enumerate(line):
            if ch in 'LRUD':
                assert (plug[r * t:(r + 1) * t, c * t:(c + 1) * t, 3] == 255).all(), f'문 막이 ({c},{r})'
    planks_rows = {r for r, line in enumerate(rows) if '=' in line}
    ys = np.nonzero(planks[:, :, 3].any(axis=1))[0]
    assert all(min(planks_rows) * t - t <= y < (max(planks_rows) + 4) * t for y in ys), '발판 그림이 칸마다 그리는 범위를 벗어난다'
    extra = [(f'{part}{lm}', _rgba(os.path.join(ROOMS, f'{template}_{theme}{part}{lm}.png')))
             for part in ('', '_planks', '_plug') for lm in ('', '_lm') if part or lm]
    for name, a in [('room', room), ('light', light), ('far', far), ('mid', mid)] + extra:
        assert _two_px(a), f'{name}: 2px 격자가 아니다'
        assert set(np.unique(a[:, :, 3])) <= {0, 255}, f'{name}: 반투명 px'
    assert light.shape[:2] == room.shape[:2] and (light[:, :, 3] == 255).all()
    for name, a in extra:                                              # 나눈 판도 같은 자리가 불투명하다
        assert a.shape == room.shape, name
    assert ((dict(extra)['_lm'][:, :, 3] == 255) == (room[:, :, 3] == 255)).all()
    floor = int(meta['light_floor'] * 255 * 0.6)                       # 바닥값(선형)은 sRGB로 더 밝다: 넉넉히
    assert light[:, :, :3].max(axis=2).min() >= floor, '빛 지도가 너무 어둡다 (캐릭터가 안 보인다)'
    assert far.shape[:2] == (config.SCREEN_H, config.SCREEN_W) and (far[:, :, 3] == 255).all()
    assert mid.shape[0] == config.SCREEN_H and mid.shape[1] >= config.SCREEN_W
    for name, a in [('room', room), ('far', far), ('mid', mid)] + extra:
        if name.endswith('light'):
            continue
        n = len(np.unique(a[a[:, :, 3] == 255][:, :3], axis=0))
        assert n <= MAX_ROOM_COLORS, f'{name}: {n}색'


def check_fresh(template=TEMPLATE, theme=THEME):
    meta = json.load(open(os.path.join(ROOMS, f'{template}_{theme}.json'), encoding='utf-8'))
    now = hashlib.sha1('\n'.join(_rows(template)).encode('utf-8')).hexdigest()[:16]
    assert meta['grid_hash'] == now, (f'{template}.txt가 구운 그림보다 새롭다: 다시 굽는다 '
                                      f'(python tools/bake_room.py setup/shoot/finish)')


def test_baked_room_matches_the_grid():
    check_grid_match()


def test_baked_room_pixels_follow_the_rules():
    check_pixels()


def test_baked_room_is_not_stale():
    check_fresh()


def test_grid_hash_changes_with_the_template():
    import bake_room
    assert bake_room.grid_hash(TEMPLATE) == hashlib.sha1('\n'.join(_rows(TEMPLATE)).encode('utf-8')).hexdigest()[:16]
    assert bake_room.grid_hash('hall_01') != bake_room.grid_hash(TEMPLATE)


# ----- 그리기 기록 -----
# PC1 전(room.py를 고치기 전)에 tiles 그리기를 기록한 해시: (방, 테마, 문, 잠김) -> (줄 수, sha1 앞 16자리)
TILES_BEFORE = {
    ('pillars_08', 'cell', ('L', 'R'), False): (204, '1f07d36d781b72bb'),
    ('pillars_08', 'cell', ('L',), True): (198, 'cf4056c21614e002'),
    ('hall_01', 'cell', ('L', 'R'), False): (247, 'fd3e6293a0330b55'),
    ('pillars_08', 'haze', ('L', 'R'), False): (208, '82c51fc3784ce8bd'),
    ('start_hall', 'cell', ('R',), False): (208, '4e98a557ac94dde4'),
}


def _recorder():
    from test_ui_skin import _Recorder

    class Rec(_Recorder):
        FNS = _Recorder.FNS + ('draw_image_mod',)
    return Rec()


def _draw_log(name, theme, links, locked=False, art='tiles'):
    import atmosphere
    import camera
    import room as R
    old = config.ROOM_ART
    try:
        config.ROOM_ART = art
        atmosphere.active = None
        r = R.Room.load(name, set(links), False, theme)
        r.locked = locked
        camera.x, camera.y = 30, 0
        with _recorder() as rec:
            r.draw()
            r.draw_foreground()
        return r, rec.log
    finally:
        config.ROOM_ART = old


def _digest(log):
    return len(log), hashlib.sha1(repr(log).encode()).hexdigest()[:16]


def test_default_is_tiles_and_tiles_draw_is_unchanged():
    assert config.ROOM_ART == 'tiles'
    for key, want in TILES_BEFORE.items():
        assert _digest(_draw_log(*key)[1]) == want, key


def test_baked_mode_without_baked_art_draws_like_tiles():
    for key, want in TILES_BEFORE.items():
        if key[:2] == (TEMPLATE, THEME):
            continue
        assert _digest(_draw_log(*key, art='baked')[1]) == want, key


def test_baked_room_draws_the_baked_image_instead_of_tiles():
    r, log = _draw_log(TEMPLATE, THEME, ('L', 'R'), art='baked')
    assert r.baked is not None
    paths = [e[1] for e in log if len(e) > 1 and isinstance(e[1], str)]
    room_png = f'rooms/{TEMPLATE}_{THEME}_lm.png'                     # 빛 지도를 켜면 빛 지도로 미리 나눈 판
    assert room_png in paths and f'rooms/{TEMPLATE}_{THEME}.png' not in paths
    assert 'backgrounds/far_cell_pc_lm.png' in paths and 'backgrounds/mid_cell_pc_lm.png' in paths
    assert 'backgrounds/far_cell.png' not in paths and 'backgrounds/mid_cell.png' not in paths
    i_far = paths.index('backgrounds/far_cell_pc_lm.png')
    i_room = paths.index(room_png)
    assert i_far < i_room
    tile_draws = [e for e in log if len(e) > 1 and e[1] == f'tiles/tile_set_{THEME}.png' and e[0] == 'draw_clip']
    doors = sum(1 for line in _rows(TEMPLATE) for ch in line if ch in 'LR')
    assert len(tile_draws) <= doors * 2, '타일을 그리고 있다'        # 문(문틀 + 빛)만 타일 세트에서
    assert all(log.index(next(e for e in log if len(e) > 1 and e[1] == room_png)) < log.index(e) for e in tile_draws)
    planks = [e for e in log if len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}_planks_lm.png']
    assert len(planks) == sum(line.count('=') for line in _rows(TEMPLATE)), '얇은 발판은 칸마다'
    for e in log:                                                     # 벽 장식·전구 소품·벽 소품은 끈다 (구운 그림과 겹친다)
        assert not (len(e) > 1 and isinstance(e[1], str) and ('cell_bulb' in e[1] or 'barred_window' in e[1] or 'wanted_poster' in e[1])), e
    assert r.lights() == []                                           # 등 빛 번짐(분위기 층)도 구운 빛이 맡는다
    import light_shafts
    with _recorder() as rec:                                          # 빛줄기도 끈다 (등 자리와 맞지 않는다)
        light_shafts.draw(r, 1.0, 1.0, motes=True)
    assert rec.log == []
    # 잠기면 문에 쇠창살 (타일 세트), 이어진 방이 없는 문은 막는다
    r2, log2 = _draw_log(TEMPLATE, THEME, ('L',), locked=True, art='baked')
    assert any(e[0] == 'draw_clip' and e[1] == f'tiles/tile_set_{THEME}.png' for e in log2)
    plugs = [e for e in log2 if len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}_plug_lm.png']
    assert len(plugs) == sum(line.count('R') for line in _rows(TEMPLATE)), '이어진 방이 없는 오른쪽 문은 구운 벽으로 막는다'
    # 빛 지도를 끄면 미리 나누지 않은 판
    config.ROOM_LIGHTMAP = False
    try:
        _, log3 = _draw_log(TEMPLATE, THEME, ('L', 'R'), art='baked')
    finally:
        config.ROOM_LIGHTMAP = True
    assert any(len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}.png' for e in log3)
    assert any(len(e) > 1 and e[1] == 'backgrounds/far_cell_pc.png' for e in log3)


def test_crumbled_plank_cells_are_not_drawn():
    import camera
    import room as R
    old = config.ROOM_ART
    try:
        config.ROOM_ART = 'baked'
        r = R.Room.load(TEMPLATE, {'L', 'R'}, False, THEME)
        cells = [(c, rr) for rr, line in enumerate(_rows(TEMPLATE)) for c, ch in enumerate(line) if ch == '='][:3]
        r.removed = set(cells)
        camera.x, camera.y = 30, 0
        with _recorder() as rec:
            r.draw()
    finally:
        config.ROOM_ART = old
    planks = [e for e in rec.log if len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}_planks_lm.png']
    assert len(planks) == sum(line.count('=') for line in _rows(TEMPLATE)) - 3
    drawn_x = {e[6] for e in planks}
    assert not any(c * config.TILE in drawn_x and any(cc == c for cc, _ in cells) for c, _ in cells)


def test_light_map_draws_with_multiply_after_characters_and_before_effects():
    import game_world
    import play_mode
    import room as R
    old = config.ROOM_ART
    calls = []
    try:
        config.ROOM_ART = 'baked'
        r = R.Room.load(TEMPLATE, {'L', 'R'}, False, THEME)
        with _recorder() as rec:
            r.draw_lightmap()
        assert [e[0] for e in rec.log] == ['draw_image_mod'] and rec.log[0][1] == f'rooms/{TEMPLATE}_{THEME}_light.png'

        class P:
            def draw_glow(self):
                calls.append('glow')
        saved = play_mode.room, play_mode.player
        play_mode.room, play_mode.player = r, P()
        r.draw_lightmap = lambda: calls.append('light')
        try:
            with _recorder():
                for layer in range(game_world.LAYER_UI):
                    calls.append(f'layer{layer}')
                    play_mode._apply_shake(layer)
        finally:
            play_mode.room, play_mode.player = saved
        i = calls.index('light')
        assert calls.index(f'layer{game_world.LAYER_EFFECT}') < i < calls.index('glow')     # 캐릭터 뒤, 이펙트 앞, 그다음 더하기 빛
        assert calls.index(f'layer{game_world.LAYER_PLAYER}') < i
        config.ROOM_LIGHTMAP = False
        calls.clear()
        play_mode.room, play_mode.player = r, P()
        try:
            play_mode._apply_shake(game_world.LAYER_EFFECT)
        finally:
            play_mode.room, play_mode.player = saved
        assert calls == []
    finally:
        config.ROOM_ART = old
        config.ROOM_LIGHTMAP = True


def test_tiles_mode_draws_no_light_map():
    import game_world
    import play_mode
    import room as R
    r = R.Room.load(TEMPLATE, {'L', 'R'}, False, THEME)
    assert r.baked is None
    calls = []
    r.draw_lightmap = lambda: calls.append('light')
    saved = play_mode.room
    play_mode.room = r
    try:
        play_mode._apply_shake(game_world.LAYER_EFFECT)
    finally:
        play_mode.room = saved
    assert calls == []


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
