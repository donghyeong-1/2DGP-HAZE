"""pixelcore로 구운 방 그림 (PC1 2026-12-09 pillars_08 시험 -> M2 2026-12-10 구역 1(cell) 전부). 실행: python tests/test_baked_room.py

사용자: "지금 우리 맵 퀄리티가 너무 낮음 (파이썬으로 직선을 직직 그은 느낌)", "맵 전체적으로 pixelcore로 넓히자."
- 구운 그림(assets/rooms/*.json 전부)은 격자와 픽셀 단위로 맞아야 한다(충돌은 격자 그대로): 벽 칸은 거의 불투명, 벽에서 떨어진
  빈 칸은 거의 투명, 얇은 발판 칸의 윗줄은 불투명(밟는 면), 문 자리는 막혀 있지 않다. 템플릿을 고치면 그림이 낡았다고 알린다.
- 켠 테마(config.ROOM_ART_THEMES)는 판 생성기가 만드는 조합이 하나도 빠지지 않고 구워져 있어야 한다.
- ROOM_ART='tiles'(되돌리기)면 방 그리기 기록이 PC1 전과 같다. 켜지 않은 테마의 방도 같다.
  켠 테마의 방은 타일을 그리지 않고 테마의 원경·중경 -> 구운 방 -> 문 순서로 그린다.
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


def baked_rooms():
    import bake_room
    return bake_room.baked_list()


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
    planks = _rgba(os.path.join(ROOMS, f'{template}_{theme}_planks.png'))
    plug = _rgba(os.path.join(ROOMS, f'{template}_{theme}_plug.png'))
    far = _rgba(os.path.join(ROOT, 'assets', meta['far']))
    mid = _rgba(os.path.join(ROOT, 'assets', meta['mid']))
    rows = _rows(template)
    t = config.TILE
    for r, line in enumerate(rows):                                   # 문 막이는 문 칸을 가득 채운다 (이어진 방이 없는 문)
        for c, ch in enumerate(line):
            if ch in 'LRUD':
                assert (plug[r * t:(r + 1) * t, c * t:(c + 1) * t, 3] == 255).all(), f'문 막이 ({c},{r})'
    planks_rows = {r for r, line in enumerate(rows) if '=' in line}
    ys = np.nonzero(planks[:, :, 3].any(axis=1))[0]
    if len(ys):
        assert all(min(planks_rows) * t - t <= y < (max(planks_rows) + 4) * t for y in ys), '발판 그림이 칸마다 그리는 범위를 벗어난다'
    for name, a in [('room', room), ('planks', planks), ('plug', plug), ('far', far), ('mid', mid)]:
        assert _two_px(a), f'{template} {name}: 2px 격자가 아니다'
        assert set(np.unique(a[:, :, 3])) <= {0, 255}, f'{template} {name}: 반투명 px'
        n = len(np.unique(a[a[:, :, 3] == 255][:, :3], axis=0))
        assert n <= MAX_ROOM_COLORS, f'{template} {name}: {n}색'
    for name, a in [('planks', planks), ('plug', plug)]:
        assert a.shape == room.shape, name
    assert far.shape[:2] == (config.SCREEN_H, config.SCREEN_W) and (far[:, :, 3] == 255).all()
    assert mid.shape[0] == config.SCREEN_H and mid.shape[1] >= config.SCREEN_W


def check_fresh(template=TEMPLATE, theme=THEME):
    meta = json.load(open(os.path.join(ROOMS, f'{template}_{theme}.json'), encoding='utf-8'))
    now = hashlib.sha1('\n'.join(_rows(template)).encode('utf-8')).hexdigest()[:16]
    assert meta['grid_hash'] == now, (f'{template}.txt가 구운 그림보다 새롭다: 다시 굽는다 '
                                      f'(python tools/bake_room.py bake {theme} {template})')


def test_every_baked_room_matches_the_grid():
    got = baked_rooms()
    assert (TEMPLATE, THEME) in got
    for key in got:
        check_grid_match(*key)


def test_every_baked_room_follows_the_pixel_rules():
    for key in baked_rooms():
        check_pixels(*key)


def test_no_baked_room_is_stale():
    for key in baked_rooms():
        check_fresh(*key)


def test_enabled_themes_have_no_missing_room():
    """켠 테마의 방은 판에서 어느 모양이 나와도 구운 그림이 있다 (하나라도 빠지면 그 방만 타일로 보인다)."""
    import bake_room
    have = set(baked_rooms())
    for theme in config.ROOM_ART_THEMES:
        need = set(bake_room.combos(theme, runs=120))
        missing = sorted(need - have)
        assert not missing, f'{theme}: 굽지 않은 방 {missing} (python tools/bake_room.py bake {theme})'


def test_lightmap_files_are_gone():
    """M2: PC1의 빛 지도(_light, _lm)는 뺐다 (큰 방에서 가정이 깨지고 파일이 두 배)."""
    assert config.ROOM_LIGHTMAP is False
    left = [f for f in os.listdir(ROOMS) if f.endswith('_light.png') or f.endswith('_lm.png')]
    left += [f for f in os.listdir(os.path.join(ROOT, 'assets', 'backgrounds')) if f.endswith('_pc_lm.png')]
    assert not left, left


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


def test_tiles_art_draws_like_before():
    """ROOM_ART='tiles'(되돌리기 값)면 PC1 전 그림 그대로."""
    for key, want in TILES_BEFORE.items():
        assert _digest(_draw_log(*key)[1]) == want, key


def test_default_bakes_zone_one_and_other_themes_stay_tiles():
    assert config.ROOM_ART == 'baked' and 'cell' in config.ROOM_ART_THEMES
    for key, want in TILES_BEFORE.items():
        if key[1] in config.ROOM_ART_THEMES:
            continue
        assert _digest(_draw_log(*key, art='baked')[1]) == want, key


def test_baked_room_draws_the_baked_image_instead_of_tiles():
    r, log = _draw_log(TEMPLATE, THEME, ('L', 'R'), art='baked')
    assert r.baked is not None
    paths = [e[1] for e in log if len(e) > 1 and isinstance(e[1], str)]
    room_png = f'rooms/{TEMPLATE}_{THEME}.png'
    assert room_png in paths
    assert config.ROOM_ART_BG == 'old_veil'                          # M2-fix: 예전 배경 + 옅은 안개 한 겹이 기본
    assert 'backgrounds/far_cell.png' in paths and 'backgrounds/mid_cell.png' in paths
    assert 'backgrounds/far_cell_pc.png' not in paths and 'backgrounds/mid_cell_pc.png' not in paths
    assert paths.index('backgrounds/far_cell.png') < paths.index(room_png)
    tile_draws = [e for e in log if len(e) > 1 and e[1] == f'tiles/tile_set_{THEME}.png' and e[0] == 'draw_clip']
    doors = sum(1 for line in _rows(TEMPLATE) for ch in line if ch in 'LR')
    assert len(tile_draws) <= doors * 2, '타일을 그리고 있다'        # 문(문틀 + 빛)만 타일 세트에서
    assert all(log.index(next(e for e in log if len(e) > 1 and e[1] == room_png)) < log.index(e) for e in tile_draws)
    planks = [e for e in log if len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}_planks.png']
    assert len(planks) == sum(line.count('=') for line in _rows(TEMPLATE)), '얇은 발판은 칸마다'
    for e in log:                                                     # 벽 장식·전구 소품·벽 소품은 끈다 (구운 그림과 겹친다)
        assert not (len(e) > 1 and isinstance(e[1], str) and ('cell_bulb' in e[1] or 'barred_window' in e[1] or 'wanted_poster' in e[1])), e
        assert not (len(e) > 1 and e[0] == 'draw_image_mod'), '빛 지도는 뺐다'
    assert r.lights() == []                                           # 등 빛 번짐(분위기 층)도 구운 빛이 맡는다
    import light_shafts
    with _recorder() as rec:                                          # 빛줄기도 끈다 (등 자리와 맞지 않는다)
        light_shafts.draw(r, 1.0, 1.0, motes=True)
    assert rec.log == []
    # 잠기면 문에 쇠창살 (타일 세트), 이어진 방이 없는 문은 막는다
    r2, log2 = _draw_log(TEMPLATE, THEME, ('L',), locked=True, art='baked')
    assert any(e[0] == 'draw_clip' and e[1] == f'tiles/tile_set_{THEME}.png' for e in log2)
    plugs = [e for e in log2 if len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}_plug.png']
    assert len(plugs) == sum(line.count('R') for line in _rows(TEMPLATE)), '이어진 방이 없는 오른쪽 문은 구운 벽으로 막는다'


def test_room_art_bg_picks_the_backdrop_behind_baked_rooms():
    """ROOM_ART_BG: 'old' 예전 그림, 'old_veil' 예전 그림 + 안개 한 겹(원경·중경 위, 방 그림 아래), 'pc' 구운 새 배경."""
    old = config.ROOM_ART_BG
    room_png = f'rooms/{TEMPLATE}_{THEME}.png'
    try:
        found = {}
        for bg in ('old', 'old_veil', 'pc'):
            config.ROOM_ART_BG = bg
            _r, log = _draw_log(TEMPLATE, THEME, ('L', 'R'), art='baked')
            paths = [e[1] for e in log if len(e) > 1 and isinstance(e[1], str)]
            veil = [i for i, e in enumerate(log) if e[0] == 'draw_rect_color' and e[5:7] == config.ROOM_BG_VEIL]
            found[bg] = (paths, veil, log)
        for bg in ('old', 'old_veil'):
            paths = found[bg][0]
            assert 'backgrounds/far_cell.png' in paths and 'backgrounds/mid_cell.png' in paths, bg
            assert not any(p.endswith('_pc.png') for p in paths), bg
        assert 'backgrounds/far_cell_pc.png' in found['pc'][0] and 'backgrounds/mid_cell_pc.png' in found['pc'][0]
        assert found['old'][1] == [] and found['pc'][1] == []
        paths, veil, log = found['old_veil']
        assert len(veil) == 1
        mid_at = max(i for i, e in enumerate(log) if len(e) > 1 and e[1] == 'backgrounds/mid_cell.png')
        room_at = next(i for i, e in enumerate(log) if len(e) > 1 and e[1] == room_png)
        assert mid_at < veil[0] < room_at, '안개는 중경 위, 방 그림 아래'
    finally:
        config.ROOM_ART_BG = old


def test_neighbour_baked_rooms_are_loaded_ahead_and_others_released():
    """M2-fix: 방에 들어서면 문 너머 방의 구운 그림을 줄 세워 한 프레임에 한 장씩 읽고, 지금·이웃 방이 아닌 구운 그림은 놓는다."""
    import assets
    import room as R
    from pico2d import pico2d as p2d
    had_renderer = hasattr(p2d, 'renderer')
    saved_renderer = getattr(p2d, 'renderer', None)
    loaded = []
    saved_image, saved_cache = assets.image, dict(assets._images)
    others = [n for n, th in baked_rooms() if th == THEME and n != TEMPLATE][:3]
    try:
        assets._images.clear()
        assets._images['rooms/old_cell.png'] = object()               # 앞 방 그림 (놓아야 한다)
        assets._images['backgrounds/far_cell.png'] = object()        # 배경은 그대로
        assets.image = lambda path: loaded.append(path) or assets._images.setdefault(path, object())
        R.plan_preload((TEMPLATE, THEME), [(n, THEME) for n in others] + [('no_such_room', THEME), (TEMPLATE, 'no_such_theme')])   # M3a: 켜지 않은 테마의 예 (foundry는 켰다)
        assert 'rooms/old_cell.png' not in assets._images and 'backgrounds/far_cell.png' in assets._images
        want = [f'rooms/{n}_{THEME}{part}.png' for n in others for part in R.BAKED_PARTS]
        assert R._preload == want
        p2d.renderer = object()                                       # 창이 있을 때만 읽는다
        R.preload_step()
        assert loaded == want[:1], '한 프레임에 한 장만'
        for _ in range(len(want) + 3):
            R.preload_step()
        assert loaded == want and R._preload == []
        R.plan_preload((others[0], THEME), [(TEMPLATE, THEME)])
        assert all(p.startswith(f'rooms/{others[0]}_') or p.startswith(f'rooms/{TEMPLATE}_') for p in assets._images if p.startswith('rooms/'))
        p2d.renderer = None                                           # 창이 없으면(테스트) 줄을 비우고 읽지 않는다
        loaded.clear()
        assets._images.clear()
        R.plan_preload((TEMPLATE, THEME), [(others[1], THEME)])
        R.preload_step()
        assert loaded == [] and R._preload == []
    finally:
        if had_renderer:
            p2d.renderer = saved_renderer
        elif hasattr(p2d, 'renderer'):
            del p2d.renderer
        assets.image = saved_image
        assets._images.clear()
        assets._images.update(saved_cache)
        R._preload.clear()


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
    planks = [e for e in rec.log if len(e) > 1 and e[1] == f'rooms/{TEMPLATE}_{THEME}_planks.png']
    assert len(planks) == sum(line.count('=') for line in _rows(TEMPLATE)) - 3
    drawn_x = {e[6] for e in planks}
    assert not any(c * config.TILE in drawn_x and any(cc == c for cc, _ in cells) for c, _ in cells)


def test_tiles_art_has_no_baked_room():
    import room as R
    old = config.ROOM_ART
    try:
        config.ROOM_ART = 'tiles'
        assert R.Room.load(TEMPLATE, {'L', 'R'}, False, THEME).baked is None
    finally:
        config.ROOM_ART = old


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
