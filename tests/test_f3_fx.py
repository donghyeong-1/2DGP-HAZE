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
         'f3-surge': (96, 120), 'f3-appear': (110, 110),
         # F3-fix: 죽는 순간 터짐 (작은·보통·큰) + 쓰러진 그림을 픽셀째 흩는 시트 (그림 크기를 따른다)
         'f3-kill-s': (166, 166), 'f3-kill-m': (220, 220), 'f3-kill-l': (282, 282),
         'f3-dis-slum': (120, 113), 'f3-dis-rat': (102, 106), 'f3-dis-knight': (142, 111), 'f3-dis-hound': (146, 106),
         'f3-dis-guard': (139, 119), 'f3-dis-wraith': (85, 125), 'f3-dis-eye': (101, 124), 'f3-dis-shaman': (148, 97),
         'f3-dis-thrower': (138, 120),
         'f3-pillar-s': (80, 62), 'f3-pillar-m': (96, 94), 'f3-pillar-l': (112, 106),
         'f3-burst-in-s': (192, 112), 'f3-burst-in-m': (208, 144), 'f3-burst-in-l': (224, 156),
         'f3-gk-slam2': (440, 230),
         'f3-land-1': (192, 66), 'f3-land-2': (242, 82), 'f3-land-3': (300, 102), 'f3-dash-kick2': (180, 76),
         'f3-heal2': (124, 160), 'f3-door-v': (110, 140), 'f3-door-h': (150, 160), 'f3-gain': (240, 200),
         'f3-elite-tough': (300, 260), 'f3-elite-swift': (300, 260),
         'f3-pick': (40, 40), 'f3-pick-done': (90, 110), 'f3-crystal': (120, 170)}


def _effects():
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, effects.SheetEffect)]


def test_new_sheets_exist_with_size_scale_duration_and_glow():
    assert set(SIZES) == set(effects.F3_SHEETS)
    for name, size in SIZES.items():
        info = json.load(open(os.path.join(ROOT, 'assets', 'effects', name + '.json'), encoding='utf-8'))
        assert tuple(info['frameSize']) == size, name
        assert info.get('scale') == 2 and 0.15 <= info['duration'] <= 1.0, name   # 줍기 반짝임(f3-pick)은 0.2초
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
    assert any(o.name == 'f3-heal' and o.sheet == 'f3-heal2' for o in _effects())     # F3-fix: 몸 바깥에서 읽히는 회복
    w = effects.sheet_info('f3-heal2')['frameSize'][0]
    assert w > effects.sheet_info('f3-heal')['frameSize'][0]                      # 기운보다 넓게


def test_ground_dash_kicks_dust_backwards():
    for aim, flip in ((600, False), (-600, True)):
        room, p = tc.make_world(player_x=600.0)
        assert p.on_ground
        p.mouse_x, p.mouse_y = p.x + aim, p.center[1]
        p.request_dash()
        kicks = [o for o in _effects() if o.name == 'f3-dash-kick']
        assert len(kicks) == 1 and kicks[0].flip is flip, (aim, [(o.sheet, o.flip) for o in _effects()])
        tc.run_frames(40)                                          # 재생이 끝나면 사라진다
        assert not [o for o in _effects() if o.sheet == 'f3-dash-kick']


def _wave(kind):
    import stage as stage_mod
    st = stage_mod.Stage.__new__(stage_mod.Stage)
    room, p = tc.make_world(player_x=400.0)
    e = tc.freeze(tc.add_enemy(kind, p.x + 300, room, p))
    game_world.remove_object(e)
    st.waves, st.wave_timer, st.wave_index = [[e]], None, 1
    st._advance_wave()
    warn = [o.sheet for o in _effects()]
    for _ in range(80):
        st._advance_wave()
        if e in game_world.world[game_world.LAYER_ENEMY]:
            break
    assert e in game_world.world[game_world.LAYER_ENEMY]
    return warn, [o.sheet for o in _effects()]


def test_wave_warn_is_a_pillar_as_tall_as_the_enemy_then_a_burst():
    for kind, size in (('rat', 's'), ('slum', 'm'), ('knight', 'l')):
        warn, after = _wave(kind)
        assert warn.count(f'f3-pillar-{size}') == 1, kind
        assert effects.sheet_info(f'f3-pillar-{size}')['duration'] == config.WAVE_WARN       # 예고 시간과 같은 길이
        assert f'f3-burst-in-{size}' in after, kind
    h = {k: effects.sheet_info(f'f3-pillar-{k}')['frameSize'][1] for k in 'sml'}
    assert h['s'] < h['m'] < h['l']


def test_wave_warn_can_be_switched_back_to_f3_in_one_line():
    effects.F3_WAVE2 = False
    try:
        warn, after = _wave('slum')
        assert warn.count('f3-surge') == 1 and 'f3-appear' in after
    finally:
        effects.F3_WAVE2 = True


def test_shard_reward_flies_shards_into_the_player():
    import stage as stage_mod
    room, p = tc.make_world(player_x=400.0)
    st = stage_mod.Stage.__new__(stage_mod.Stage)
    st.player, st.seed, st.coord = p, 1, (0, 0)
    before = p.shards
    st.grant_reward('shards')
    orbs = [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'AbsorbOrb']
    assert p.shards > before and orbs                      # 조각 수는 예전처럼 바로 오르고, 그림만 더해진다


def _kill(kind, elite=None, from_x=None):
    room, p = tc.make_world(player_x=300.0)
    e = tc.add_enemy(kind, 600.0, room, p)
    if elite:
        e.elite = elite
    game_world.world[game_world.LAYER_EFFECT].clear()
    e.hp = 1
    assert e.take_damage(999, from_x=from_x if from_x is not None else p.x)
    return e, _effects()


def test_kill_burst_size_follows_the_body_and_elites_go_one_up():
    assert effects.kill_size(36) == 's' and effects.kill_size(100) == 'm' and effects.kill_size(120) == 'l'
    assert effects.kill_size(36, elite=True) == 'm' and effects.kill_size(120, elite=True) == 'l'
    _, fx = _kill('rat')
    assert [f.name for f in fx if f.name.startswith('f3-kill')] == ['f3-kill-s']
    _, fx = _kill('knight')
    assert [f.name for f in fx if f.name.startswith('f3-kill')] == ['f3-kill-l']


def test_kill_burst_flies_away_from_the_hit():
    e, fx = _kill('slum', from_x=300.0)                     # 왼쪽에서 맞았다 -> 오른쪽으로 (뒤집지 않음)
    assert [f.flip for f in fx if f.name.startswith('f3-kill')] == [False]
    e, fx = _kill('slum', from_x=900.0)
    assert [f.flip for f in fx if f.name.startswith('f3-kill')] == [True]


def test_kill_burst_can_be_switched_off_in_one_line():
    effects.F3_KILL = False
    try:
        _, fx = _kill('slum')
        assert not [f for f in fx if f.name.startswith('f3-kill')]
    finally:
        effects.F3_KILL = True


def test_elite_kill_adds_its_shell_breaking_in_the_modifier_colour():
    # F3-fix2: 일반 적 옆에서 정예가 한눈에 다르게 (강철·질주만. 폭발 정예는 자기 폭발이 있다)
    for mod in ('tough', 'swift'):
        _, fx = _kill('slum', elite=mod)
        assert [f.name for f in fx if f.name.startswith('f3-elite')] == [f'f3-elite-{mod}']
    for mod in (None, 'volatile'):
        _, fx = _kill('slum', elite=mod)
        assert not [f for f in fx if f.name.startswith('f3-elite')]
    effects.F3_ELITE = False
    try:
        _, fx = _kill('slum', elite='tough')
        assert not [f for f in fx if f.name.startswith('f3-elite')]
    finally:
        effects.F3_ELITE = True


def test_corpse_dissolves_into_its_own_pixels_and_leaves():
    import enemy as enemy_mod
    for kind in effects.DISSOLVE_KINDS:
        tc.make_world(player_x=300.0)
        c = enemy_mod.Corpse(f'enemy_{kind}_death', 600.0, 200.0, -1, 0.0)
        game_world.add_object(c, game_world.LAYER_EFFECT)
        for _ in range(int(config.CORPSE_TIME / 0.02) + 2):
            c.update(0.02)
        fx = _effects()
        assert [(f.name, f.flip) for f in fx] == [(f'f3-dis-{kind}', True)], kind
        assert c not in game_world.world[game_world.LAYER_EFFECT], kind       # 그림은 시트가 이어 그린다
    effects.F3_DISSOLVE = False
    try:
        tc.make_world(player_x=300.0)
        c = enemy_mod.Corpse('enemy_rat_death', 600.0, 200.0, 1, 0.0)
        game_world.add_object(c, game_world.LAYER_EFFECT)
        for _ in range(int(config.CORPSE_TIME / 0.02) + 2):
            c.update(0.02)
        assert [f.name for f in _effects()] == ['death-burst']
    finally:
        effects.F3_DISSOLVE = True


def test_gatekeeper_slam_draws_the_big_sheet_and_keeps_its_name():
    fx = effects.SheetEffect('gk-slam', 0, 0)
    assert fx.name == 'gk-slam' and fx.sheet == 'f3-gk-slam2'           # 맵 번쩍임(light.SHEET_FLASH)은 부른 이름으로 건다
    assert effects.F3_SWAP_F3['gk-slam'] == 'f3-gk-slam'                 # F3 그림은 남아 있다 (한 줄로 되돌린다)
    w = effects.sheet_info('f3-gk-slam2')['frameSize'][0]
    assert w > effects.sheet_info('f3-gk-slam')['frameSize'][0] * 1.4


def test_landing_dust_grows_with_the_fall_and_other_dust_is_bigger_too():
    assert effects.SheetEffect('dust-land', 0, 0).sheet == 'f3-land-1'          # 무기·적이 부르는 먼지도 1.5배
    assert effects.SheetEffect('f3-dash-kick', 0, 0).sheet == 'f3-dash-kick2'
    w = [effects.sheet_info(f'f3-land-{n}')['frameSize'][0] for n in (1, 2, 3)]
    assert w[0] >= effects.sheet_info('f3-dust-land')['frameSize'][0] * 1.45 and w[0] < w[1] < w[2]
    for air, n in ((0.3, 1), (0.7, 1), (1.0, 2), (1.6, 3)):
        room, p = tc.make_world(player_x=400.0)
        game_world.world[game_world.LAYER_EFFECT].clear()
        p.air_time = air
        p.on_landing()
        assert [f.sheet for f in _effects()] == [f'f3-land-{n}'], (air, n)


def test_landing_steps_can_be_switched_off_in_one_line():
    effects.F3_LAND_STEPS = False
    try:
        room, p = tc.make_world(player_x=400.0)
        game_world.world[game_world.LAYER_EFFECT].clear()
        p.air_time = 1.6
        p.on_landing()
        assert [f.name for f in _effects()] == ['dust-land']
    finally:
        effects.F3_LAND_STEPS = True


def test_clearing_the_room_breaks_the_bars_of_every_linked_door():
    from room import Room
    tc.make_world(player_x=400.0)
    r = Room.load('test_01', links=None)
    r.exits = {'L': [(0, 5), (0, 6), (0, 7)], 'R': [(20, 5), (20, 6), (20, 7)], 'U': [(9, 0), (10, 0), (11, 0)]}
    r.links = {'L': 1, 'R': 1}
    game_world.world[game_world.LAYER_EFFECT].clear()
    broke = effects.doors_open(r)
    got = sorted((f.sheet, f.flip) for f in _effects())
    assert got == [('f3-door-v', False), ('f3-door-v', True)], got            # 이어진 문만 (위 출입구는 이어지지 않았다)
    # F3-fix2: 부서지는 순간을 한 곳에서 (Z2의 문 소리): 부른 프레임이 시트 0프레임, 돌려준 문 목록 = 부서진 문
    assert effects.DOOR_BREAK_AT == 0.0
    assert sorted(d for d, _, _ in broke) == ['L', 'R']
    effects.F3_DOOR = False
    try:
        game_world.world[game_world.LAYER_EFFECT].clear()
        broke = effects.doors_open(r)
        assert not _effects()
        assert sorted(d for d, _, _ in broke) == ['L', 'R']        # 그림을 꺼도 문은 열린다 (소리는 그대로 붙일 수 있게)
    finally:
        effects.F3_DOOR = True


def test_picking_an_augment_or_an_item_shows_power_entering_the_body():
    import mutation_mode
    import mutations as mu
    room, p = tc.make_world(player_x=400.0)
    game_world.world[game_world.LAYER_EFFECT].clear()
    mid = next(m for m in mu.MUTATIONS if not mu.has(p, m))
    mutation_mode.player, mutation_mode.choices, mutation_mode.selected = p, [mid], 0
    mutation_mode.choose()
    assert 'f3-gain' in [f.sheet for f in _effects()]
    effects.F3_GAIN = False
    try:
        game_world.world[game_world.LAYER_EFFECT].clear()
        effects.spawn_gain(p)
        assert not _effects()
    finally:
        effects.F3_GAIN = True


def _absorb_all(p, shards, gauge_orbs=0):
    game_world.world[game_world.LAYER_EFFECT].clear()
    effects.spawn_absorb(p.x + 200, p.y + 60, p, shards, gauge_orbs=gauge_orbs)
    seen = []
    for _ in range(200):
        for o in list(game_world.world[game_world.LAYER_EFFECT]):
            o.update(1 / 60)
            if getattr(o, 'name', '').startswith('f3-pick') and o not in seen:
                seen.append(o)
        if not [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, effects.AbsorbOrb)]:
            break
    seen += [o for o in game_world.world[game_world.LAYER_EFFECT] if getattr(o, 'name', '').startswith('f3-pick') and o not in seen]
    return [o.name for o in seen]


def test_picking_shards_sparkles_small_and_finishes_with_one_ring():
    # F3-fix2: 조각 입자가 닿는 자리마다 작은 반짝임(둘에 하나), 마지막에 고리 한 장. 여럿이어도 하얗게 뜨지 않게.
    room, p = tc.make_world(player_x=400.0)
    names = _absorb_all(p, 6)
    assert names.count('f3-pick-done') == 1
    assert 1 <= names.count('f3-pick') <= 6
    names = _absorb_all(p, 1)
    assert names.count('f3-pick-done') == 1 and names.count('f3-pick') == 1
    effects.F3_PICK = False
    try:
        assert _absorb_all(p, 6) == []
    finally:
        effects.F3_PICK = True


def test_many_kills_at_once_cap_orbs_and_finishing_rings():
    # F3-fix2 5: 여럿이 한꺼번에 쓰러지는 가장 붐비는 순간. 살아 있는 흡수 입자 수와 마무리 고리 수에 상한 (값은 이미 올랐다: 보이는 것만)
    room, p = tc.make_world(player_x=400.0)
    game_world.world[game_world.LAYER_EFFECT].clear()
    for i in range(10):
        effects.spawn_absorb(p.x + 100 + 20 * i, p.y + 60, p, 2, gauge_orbs=3)
    orbs = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, effects.AbsorbOrb)]
    assert len(orbs) <= effects.ABSORB_LIVE_CAP + 10              # 상한을 넘은 뒤에도 처치마다 하나씩은 (예전: 100개)
    assert len({id(o.group) for o in orbs}) == 10                  # 처치마다 적어도 하나는 날아온다
    rings = 0
    for _ in range(200):
        for o in list(game_world.world[game_world.LAYER_EFFECT]):
            o.update(1 / 60)
        rings = max(rings, len([o for o in game_world.world[game_world.LAYER_EFFECT] if getattr(o, 'name', '') == 'f3-pick-done']))
    assert rings <= 2


def test_only_a_few_kill_sheets_lay_their_glow_in_one_frame():
    effects.tick_shake(1 / 60)
    got = [effects._glow_ok('f3-dis-slum') for _ in range(8)]
    assert got == [True] * effects.GLOW_FAMILY_CAP + [False] * (8 - effects.GLOW_FAMILY_CAP)
    assert effects._glow_ok('f3-kill-m') and effects._glow_ok('hit-normal')
    effects.tick_shake(1 / 60)                                     # 다음 프레임은 다시
    assert effects._glow_ok('f3-dis-slum')


def test_crystal_reward_shows_crystals_dropping_into_the_body():
    room, p = tc.make_world(player_x=400.0)
    game_world.world[game_world.LAYER_EFFECT].clear()
    effects.spawn_crystal(p)
    assert [f.name for f in _effects()] == ['f3-crystal']
    effects.F3_PICK = False
    try:
        game_world.world[game_world.LAYER_EFFECT].clear()
        effects.spawn_crystal(p)
        assert not _effects()
    finally:
        effects.F3_PICK = True


if __name__ == '__main__':
    n = 0
    for k, v in list(globals().items()):
        if k.startswith('test_') and callable(v):
            v()
            n += 1
            print('ok', k)
    print(n, '개 통과')
