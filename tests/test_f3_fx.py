"""F3 (2026-12-14) 한 판에 자주 보이는데 약했던 이펙트를 새 시트로 (창 없이). 실행: python tests/test_f3_fx.py

사용자가 되풀이한 말: "이펙트가 너무 적음", "파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임", "이펙트가 블록 같다".
여기서 지키는 것:
- 새 시트(tools/fx_f3.py)가 있고 크기·배율(2배)·재생 시간·빛 시트가 맞다.
- 예전 이름(dust-land·puff·death-burst·gk-slam)을 부르는 곳은 그대로 두고 그리는 시트만 새 그림이다 (부른 이름은 남는다).
- 상자 부서짐·물약·땅 위 대시 출발이 새 시트를 띄우고 꺼지지 않는다. 판정·피해·박자는 그대로(여기서는 부르는 줄만 본다).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
import test_combat as tc  # noqa: E402

SIZES = {'f3-dust-land': (128, 44), 'f3-dash-kick': (120, 50), 'f3-puff': (84, 84), 'f3-death': (150, 130),
         'f3-crate': (160, 124), 'f3-heal': (104, 140), 'f3-gk-slam': (300, 170),
         'f3-surge': (96, 120), 'f3-appear': (110, 110)}


def _effects():
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, effects.SheetEffect)]


def test_new_sheets_exist_with_size_scale_duration_and_glow():
    assert set(SIZES) == set(effects.F3_SHEETS)
    for name, size in SIZES.items():
        info = json.load(open(os.path.join(ROOT, 'assets', 'effects', name + '.json'), encoding='utf-8'))
        assert tuple(info['frameSize']) == size, name
        assert info.get('scale') == 2 and 0.3 <= info['duration'] <= 1.0, name
        assert info['frames'] >= 10, name
        assert os.path.exists(os.path.join(ROOT, 'assets', 'effects', name + '.png')), name
        assert effects.glow_of(name) is not None, name


def test_old_names_draw_the_new_sheets_and_keep_their_name():
    for old, new in effects.F3_SWAP.items():
        fx = effects.SheetEffect(old, 0, 0)
        assert fx.name == old and fx.sheet == new
        assert fx.info == effects.sheet_info(new)
        assert fx.duration == effects.sheet_info(new)['duration']
    plain = effects.SheetEffect('haze-blast', 0, 0)
    assert plain.sheet == plain.name == 'haze-blast'            # 주인공 타격 이펙트는 그대로


def test_reduce_flash_still_skips_the_white_start_of_the_new_death():
    options.reduce_flash = True
    try:
        fx = effects.SheetEffect('death-burst', 0, 0, duration=0.45)
        assert fx.time > 0
    finally:
        options.reduce_flash = False


def test_crate_smash_spawns_the_new_break_and_no_grey_puff():
    import devices
    room, p = tc.make_world(player_x=400.0)
    c = devices.Crate(p.x + 100, p.y, p, set(), ('t', 0), 3)
    before = p.shards
    c.smash()
    sheets = [o.sheet for o in _effects()]
    assert 'f3-crate' in sheets and 'f3-puff' not in sheets, sheets
    assert p.shards == before + 3 and c.gone


def test_potion_spawns_the_heal_rise():
    room, p = tc.make_world(player_x=400.0)
    p.hp = p.max_hp // 2
    p.potions, p.potion_cool = 1, 0
    assert p.drink_potion()
    assert any(o.sheet == 'f3-heal' for o in _effects())


def test_ground_dash_kicks_dust_backwards():
    for aim, flip in ((600, False), (-600, True)):
        room, p = tc.make_world(player_x=600.0)
        assert p.on_ground
        p.mouse_x, p.mouse_y = p.x + aim, p.center[1]
        p.request_dash()
        kicks = [o for o in _effects() if o.sheet == 'f3-dash-kick']
        assert len(kicks) == 1 and kicks[0].flip is flip, (aim, [(o.sheet, o.flip) for o in _effects()])
        tc.run_frames(40)                                          # 재생이 끝나면 사라진다
        assert not [o for o in _effects() if o.sheet == 'f3-dash-kick']


def test_wave_warn_and_appear_use_the_new_haze_sheets():
    import stage as stage_mod
    st = stage_mod.Stage.__new__(stage_mod.Stage)
    room, p = tc.make_world(player_x=400.0)
    e = tc.freeze(tc.add_enemy('slum', p.x + 300, room, p))
    game_world.remove_object(e)
    st.waves, st.wave_timer, st.wave_index = [[e]], None, 1
    st._advance_wave()
    assert [o.sheet for o in _effects()].count('f3-surge') == 1
    assert effects.sheet_info('f3-surge')['duration'] == config.WAVE_WARN       # 예고 시간과 같은 길이
    for _ in range(80):
        st._advance_wave()
        if e in game_world.world[game_world.LAYER_ENEMY]:
            break
    assert e in game_world.world[game_world.LAYER_ENEMY]
    assert 'f3-appear' in [o.sheet for o in _effects()]


def test_shard_reward_flies_shards_into_the_player():
    import stage as stage_mod
    room, p = tc.make_world(player_x=400.0)
    st = stage_mod.Stage.__new__(stage_mod.Stage)
    st.player, st.seed, st.coord = p, 1, (0, 0)
    before = p.shards
    st.grant_reward('shards')
    orbs = [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'AbsorbOrb']
    assert p.shards > before and orbs                      # 조각 수는 예전처럼 바로 오르고, 그림만 더해진다


if __name__ == '__main__':
    n = 0
    for k, v in list(globals().items()):
        if k.startswith('test_') and callable(v):
            v()
            n += 1
            print('ok', k)
    print(n, '개 통과')
