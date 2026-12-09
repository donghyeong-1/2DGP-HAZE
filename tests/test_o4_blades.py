"""O4 (2026-12-09) N-00 검 날리기 연출 테스트 (창 없이). 실행: python tests/test_o4_blades.py

사용자: "최종 보스 검 날리는거 빨간색 반투명한 잔상이 남는, 블러효과, 이펙트 등으로 조금더 화려하게 수정하자."
- 잔상·지나간 길 빛줄기·출발 터짐은 검이 이미 지나간 자리(검 꼬리 뒤)에만 남는다: 아직 위험한 검 앞을 가리지 않는다.
- 피해·속도·판정 상자·예고 시간은 그대로다 (연출만 더한다). BLADE_FX를 끄면 예전처럼 아무것도 남기지 않는다.
- 여섯 자루가 한꺼번에 날 때 잔상이 옅어지고 출발 터짐은 한 프레임에 셋까지.
- 새 시트는 구운 그림이고(방향 줄), 닿는 순간의 번쩍임은 번쩍임 줄이기를 따른다.
사용자의 실제 저장·설정 파일은 열지 않는다: options.PATH·meta.PATH를 임시 경로로 바꾼다.
"""
import json
import math
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import log  # noqa: E402

log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')
import options  # noqa: E402

options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
import meta  # noqa: E402

meta.PATH = os.path.join(tempfile.mkdtemp(), 'meta.json')

DT = 1 / 60


def _fight():
    import test_o4_bosses as T
    play_mode, st, p, modes = T._open('origin', intro=False)
    for _ in range(int(3 / T.DT)):
        T._step(play_mode, p)
    b = st.boss
    b.finish_intro()
    b.to_CHASE()
    b.cooldown = 1e9                                   # 패턴을 고르지 않게 (검을 테스트가 직접 날린다)
    for bl in b.blades:
        bl.mode = 'orbit'
    return T, play_mode, st, p, b


def _effects(play_mode, name):
    return [o for o in play_mode.game_world.world[play_mode.game_world.LAYER_EFFECT]
            if type(o).__name__ == 'SheetEffect' and getattr(o, 'name', None) == name]


def test_thrust_leaves_ghosts_and_wake_only_behind_the_live_blade():
    import origin
    T, play_mode, st, p, b = _fight()
    bl = b.blades[0]
    bl.x, bl.y = b.x + 200, b.y + 200
    bl.fly(0.0, origin.O['thrust_speed'], 1400, dict(damage=1, tag='thrust'))
    seen_ghost = seen_wake = seen_launch = False
    for _ in range(30):
        T._step(play_mode, p)
        seen_launch = seen_launch or bool(_effects(play_mode, 'origin-blade-launch'))
        if bl.mode != 'fly':
            break
        ux, uy = math.cos(math.radians(bl.angle)), math.sin(math.radians(bl.angle))
        for gx, gy, ang, age in bl.ghosts:
            seen_ghost = True
            assert (gx - bl.x) * ux + (gy - bl.y) * uy <= 1.0, '잔상이 살아 있는 검보다 앞에 있다'
        for w in _effects(play_mode, 'origin-wake'):
            seen_wake = True
            assert (w.x - bl.x) * ux + (w.y - bl.y) * uy < -20, '빛줄기 머리가 검 꼬리 뒤가 아니다'
    assert seen_ghost and seen_wake, (seen_ghost, seen_wake)
    assert seen_launch, '출발 터짐이 없다'


def test_blades_moved_by_the_pattern_also_leave_ghosts_and_bursts():
    """일제 관통·부채 베기는 검을 보스가 place()로 옮긴다(검 자신의 update 밖). 그때도 잔상이 남고, 곧게 나는 일제 관통은
    출발 터짐·빛줄기도 남는다. 휘며 도는 부채 베기에는 곧은 빛줄기를 띄우지 않는다(사방으로 튀는 조각처럼 보였다)."""
    import origin
    for name in ('volley', 'fan'):
        T, play_mode, st, p, b = _fight()
        b.x = p.x + 360
        b.cooldown = 1e9
        b.start_pattern(name)
        ghosts = launches = wakes = 0
        for _ in range(int(3 / T.DT)):
            T._step(play_mode, p)
            ghosts = max(ghosts, sum(len(bl.ghosts) for bl in b.blades))
            launches = max(launches, len(_effects(play_mode, 'origin-blade-launch')))
            wakes = max(wakes, len(_effects(play_mode, 'origin-wake')))
            if b.state != 'ATTACK':
                break
        assert ghosts > 0, f'{name}: 패턴이 옮기는 검에 잔상이 없다'
        assert launches > 0 or name == 'fan', f'{name}: 출발 터짐이 없다'
        assert wakes > 0 or name == 'fan', f'{name}: 지나간 길 빛줄기가 없다'      # 부채 베기는 휘며 돌아 잔상만
    origin.BLADE_FX = True


def test_damage_speed_and_hitbox_are_unchanged_and_switch_off_restores_old():
    import config
    import origin
    O = config.ORIGIN if hasattr(config, 'ORIGIN') else origin.O
    assert O['thrust_speed'] == 1550.0 and O['thrust_damage'] == origin.O['thrust_damage']
    T, play_mode, st, p, b = _fight()
    bl = b.blades[1]
    bl.x, bl.y, bl.angle = 500.0, 400.0, 0.0
    assert bl.box() == (500.0 - 16, 400.0 - 16, 500.0 + 42 + 16, 400.0 + 16)
    origin.BLADE_FX = False
    try:
        bl.fly(0.0, origin.O['thrust_speed'], 800, dict(damage=1, tag='thrust'))
        for _ in range(15):
            T._step(play_mode, p)
        assert not bl.ghosts and bl.smear == 0
        assert not _effects(play_mode, 'origin-wake') and not _effects(play_mode, 'origin-blade-launch')
    finally:
        origin.BLADE_FX = True


def test_six_blades_at_once_are_dimmer_and_bursts_are_capped():
    import origin
    T, play_mode, st, p, b = _fight()
    for i, bl in enumerate(b.blades):
        bl.x, bl.y = b.x + 100, b.y + 120 + i * 30
        bl.place(bl.x, bl.y, 0.0)
        bl.last = (bl.x, bl.y)                         # 테스트가 옮긴 것은 움직임이 아니다
    T._step(play_mode, p)
    for bl in b.blades:
        bl.fly(0.0, origin.O['thrust_speed'], 900, None)
    T._step(play_mode, p)
    assert len(_effects(play_mode, 'origin-blade-launch')) <= origin.BURSTS_PER_FRAME
    T._step(play_mode, p)
    assert b.blades[0].ghost_alpha() == origin.GHOST_ALPHA[1] < origin.GHOST_ALPHA[0]


def test_new_sheets_are_baked_with_direction_rows():
    want = {'origin-blade-ghost': 16, 'origin-blade-smear': 16, 'origin-blade-launch': 16, 'origin-wake': 48,
            'origin-shard-hit': 16}
    for name, rows in want.items():
        info = json.load(open(os.path.join(ROOT, 'assets', 'effects', name + '.json'), encoding='utf-8'))
        assert info.get('variants') == rows, (name, info.get('variants'))
        assert os.path.exists(os.path.join(ROOT, 'assets', 'light', 'glow_' + name + '.png')), name
    for name in ('origin-blade-dock', 'origin-great-ghost'):
        assert os.path.exists(os.path.join(ROOT, 'assets', 'effects', name + '.png')), name


def test_hit_flash_is_crimson_and_follows_reduce_flash():
    import config
    import light
    assert light.SHEET_FLASH['origin-shard-hit'][2] == light.ORIGIN_RED
    old_dyn, old_rf = config.DYN_LIGHT, options.reduce_flash
    try:
        config.DYN_LIGHT = True
        light.reset() if hasattr(light, 'reset') else None
        options.reduce_flash = True
        n0 = len(light.flashes) if hasattr(light, 'flashes') else 0
        light.on_sheet('origin-shard-hit', 100, 100)
        assert (len(light.flashes) if hasattr(light, 'flashes') else 0) == n0
    finally:
        config.DYN_LIGHT, options.reduce_flash = old_dyn, old_rf


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            print('통과', name)
    print(sum(1 for n in globals() if n.startswith('test_')), '개 통과')
