"""K2 새 동작 효과음 (2026-11-29, 사용자 "새 동작에 맞는 소리들 제작해줘"). 창·오디오 없이: python tests/test_sfx_k2.py

- W-F 뒤에 생긴 동작(사슬 채찍 '딱'·serpent·3타 조임·균열 사슬·처형, 무기별 찍기·대시 3타, 궁극기 넷의 새 단계, 대시 표식)에
  v5(assets/sfx_v5, tools/sfx_v5/k2.py) 전용 소리를 코드로 합성해 붙였다. 파일 규칙(길이·최대값·앞 무음·변주·결정적)은
  tests/test_sfx_v5.py가 v5 전체에 대해 본다. 여기서는 새 이름이 v5에만 있고, 실제 동작을 돌리면 v5에서는 새 소리가,
  예전 묶음(v1)에서는 예전에 그 자리에서 나던 소리가 그대로 나는지(새 이름은 하나도 안 나는지) 본다.
- 소리가 나는 때·조건은 바꾸지 않았다: 새로 붙인 자리는 예전 묶음에서 조용하고, 빌리던 자리는 예전 소리를 그대로 낸다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import assets  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402

# 새 이름 -> 예전 묶음이 그 자리에서 내는 소리 (None = 예전엔 조용, 새로 붙인 자리)
K2 = {
    'chain_crack': None, 'chain_crack_ground': None, 'chain_cinch': 'chain_latch', 'chain_serpent': 'chain_throw_enhanced',
    'chain_bite': 'chain_clash', 'chain_squeeze': 'chain_latch', 'chain_quake': 'chain_clash',
    'exec_start': 'swing_critical', 'exec_chain_wrap': 'swing_critical', 'exec_chain_cinch': 'chain_clash',
    'exec_pipe_clang': 'impact_pipe_heavy', 'exec_pistol_seeds': 'swing_critical', 'exec_pistol_pop': None,
    'exec_gauntlet_pulse': 'swing_critical', 'exec_gauntlet_uppercut': None,
    'mark_1': None, 'mark_2': None, 'mark_3': None,
    'charge_land_pipe': None, 'pipe_ult_blink': 'ult_hit', 'pipe_ult_surge': None,
    'pistol_dive_volley': None, 'pistol_dive_shot': None, 'ult_ki_sight': None, 'ult_ki_seed': 'ult_hit',
    'ult_ki_gather': 'ult_cast', 'ult_ki_lance': 'shot_critical', 'ult_ki_burst': 'ult_hit',
    'charge_land_gauntlet': None, 'ult_gauntlet_pulse_1': None, 'ult_gauntlet_pulse_2': None, 'ult_gauntlet_pulse_3': None,
    'ult_gauntlet_combo_2': None, 'ult_gauntlet_combo_3': None, 'ult_gauntlet_combo_4': None, 'ult_gauntlet_combo_5': None,
    'ult_gauntlet_collapse': None, 'ult_chain_unbind': None, 'ult_chain_gather': 'chain_clash',
}
REDESIGNED = ('chain_swing_1', 'chain_swing_2', 'chain_swing_3', 'chain_swing_air', 'ult_chain_pull', 'ult_gauntlet_gather')
OLD_SETS = ('v1', 'v2', 'v3', 'v3s2', 'v4')
FREQUENT = ('chain_crack', 'pipe_ult_blink', 'pistol_dive_shot', 'ult_ki_seed', 'ult_ki_burst')


class Heard:
    """config.SFX_SET을 sfx_set으로 두고 assets.play_sound에 들어온 이름을 모은다 (변주 고르기 전 이름)."""

    def __init__(self, sfx_set):
        self.sfx_set, self.names = sfx_set, []

    def __enter__(self):
        self.old = config.SFX_SET, assets.play_sound
        config.SFX_SET = self.sfx_set
        assets.play_sound = self.names.append
        return self

    def __exit__(self, *exc):
        config.SFX_SET, assets.play_sound = self.old


def _both(run):
    """run()을 v5와 v1에서 한 번씩 돌려 (v5에서 들린 이름, v1에서 들린 이름)."""
    with Heard('v5') as a:
        run()
    with Heard('v1') as b:
        run()
    setup = ('pickup', 'ui_move', 'ui_select')                    # 시험장 준비(무기 주기 등)에서 나는 소리는 뺀다
    return [n for n in a.names if n not in setup], [n for n in b.names if n not in setup]


def _no_k2(names):
    bad = [n for n in names if n in K2]
    assert not bad, bad


# ----- 파일·목록 -----
def test_k2_sounds_exist_only_in_v5_as_new_code_designs():
    import json
    man = json.load(open(os.path.join(ROOT, 'assets', 'sfx_v5', 'MANIFEST.json'), encoding='utf-8'))['sounds']
    assert len(K2) == 39
    for n in K2:
        assert assets.has_own(n, 'v5'), n
        assert man[n]['origin'] == 'v5' and man[n]['reference'] and man[n]['synth'] == 'code', n
        for s in OLD_SETS:
            assert not assets.has_own(n, s) and assets.sfx_path(n, s) is None, (n, s)
    for n in REDESIGNED:
        assert man[n]['origin'] == 'v5' and 'K2' in man[n]['design'], n


def test_frequent_k2_sounds_rotate_three_variants():
    for n in FREQUENT:
        assert n in config.SFX_VARIANTS_NEW, n
        assert all(assets.has_own(f, 'v5') for f in (n, n + '_v2', n + '_v3')), n


def test_whip_crack_is_short_and_sharp():
    import sfx_metrics as M
    x, rate = M.read_wav(os.path.join(ROOT, 'assets', 'sfx_v5', 'chain_crack.wav'))
    m = M.measure(x)
    assert m['length'] <= 0.15 and m['lead_ms'] <= 0.5, m
    assert m['centroid'] >= 2000 and m['low'] < 0.05, m                      # 고역 앞소리, 저음 몸통이 없다
    e = (x ** 2).cumsum()
    assert e[int(0.03 * rate)] >= 0.8 * e[-1]                                 # 에너지의 80%가 첫 30ms 안 (아주 짧은 꼬리)


def test_sfx_room_lists_k2_sounds_under_their_own_groups():
    import sfx_mode
    sfx_mode._catalog = None
    labels = dict(sfx_mode.catalog())
    assert {'exec_start', 'exec_pipe_clang', 'exec_pistol_pop'} <= set(labels['처형'])
    assert {'mark_1', 'mark_2', 'mark_3'} <= set(labels['표식'])
    assert 'chain_crack' in labels['사슬'] and 'ult_ki_lance' in labels['궁극기']
    listed = {n for names in labels.values() for n in names}
    assert set(K2) <= listed
    assert sfx_mode.listen_order('chain_crack') == ['v6', 'v6e2', 'v5']      # 새 사건은 v6(E3)·E2판·v5로 들려준다
    sfx_mode._catalog = None


def test_k2_names_are_always_played_through_play_new():
    """새 이름을 play_sound로 직접 부르면 예전 묶음에서 빈 소리가 된다: 모두 play_new(새 이름, 예전 소리)로 부른다."""
    text = open(os.path.join(ROOT, 'src', 'weapon.py'), encoding='utf-8').read()
    for n in K2:
        assert f"play_sound('{n}'" not in text, n


# ----- 실제 동작: 사슬 -----
def test_chain_lash_cracks_with_its_own_sound_and_old_sets_keep_the_throw_sound():
    from test_chain_swing import setup, swing_once

    def run():
        room, p, _ = setup([])
        swing_once(p)
        swing_once(p)
    a, b = _both(run)
    assert a == ['chain_swing_1', 'chain_crack', 'chain_swing_2', 'chain_crack', 'chain_crack'], a   # 1타 한 번, 2타 두 번 '딱'
    _no_k2(b)
    assert len(b) == 2 and all(n.startswith('chain_throw') for n in b), b


def test_air_lash_snapping_on_the_ground_sounds_different():
    import test_chain_h3 as h3

    def run():
        room, p, sw, _ = h3._air_lash((0.0, -1.0), lift=90.0)
        h3._run_swing(sw)
        assert sw.ground_hit is not None
    a, b = _both(run)
    assert 'chain_crack_ground' in a and 'chain_crack' not in a, a
    _no_k2(b)


def test_chain_third_hit_cinch_serpent_and_quake_have_their_own_sounds():
    import test_chain_h2 as h2
    import test_charge_attack as ca
    from test_chain_swing import setup, swing_once

    def third():
        room, p, _ = setup([120])
        for _ in range(3):
            swing_once(p)
        import test_combat as tc
        tc.step(20)
    a, b = _both(third)
    assert 'chain_cinch' in a, a
    _no_k2(b)
    assert any(n.startswith('chain_latch') for n in b), b

    style = config.CHARGE_CHAIN_STYLE
    a, b = _both(lambda: h2._charge([150, 300], style='serpent'))        # H4부터 기본값은 spread (serpent는 STYLE로 남음)
    config.CHARGE_CHAIN_STYLE = style
    assert a.index('chain_serpent') < a.index('chain_bite') < a.index('chain_squeeze'), a   # 내리꽂아 기고 -> 물고 -> 조인다
    _no_k2(b)
    assert 'chain_throw_enhanced' in b and 'chain_clash' in b, b

    def quake():
        room, p, e = ca._jump_charge('chain')
        for _ in range(90):
            effects.hit_stop_left = 0.0
            ca._run(1)
            if p.on_ground:
                break
        ca._run(4)
    a, b = _both(quake)
    assert 'chain_quake' in a and 'charge_land_chain' in a, a
    _no_k2(b)
    assert 'chain_clash' in b, b


# ----- 실제 동작: 무기별 찍기 -----
def test_plunge_landings_add_weapon_sounds():
    import test_charge_attack as ca

    def land(wid):
        def run():
            room, p, e = ca._jump_charge(wid)
            for _ in range(90):
                effects.hit_stop_left = 0.0
                ca._run(1)
                if p.on_ground:
                    break
            ca._run(4)
        return _both(run)
    a, b = land('pipe')
    assert 'charge_land' in a and 'charge_land_pipe' in a, a
    _no_k2(b)
    a, b = land('pistol')
    assert 'pistol_dive_volley' in a and 'charge_land_pistol' in a, a
    _no_k2(b)
    a, b = land('gauntlet')
    assert 'charge_land_gauntlet' in a and 'charge_land' not in a, a
    _no_k2(b)


# ----- 실제 동작: 대시 표식·처형 -----
def test_dash_marks_and_each_weapon_execution():
    import test_h1_dash3 as h1
    own = {'pipe': ('exec_start', 'exec_pipe_clang'), 'chain': ('exec_chain_wrap', 'exec_chain_cinch'),
           'pistol': ('exec_pistol_seeds', 'exec_pistol_pop'), 'gauntlet': ('exec_gauntlet_pulse', 'exec_gauntlet_uppercut')}
    for wid, (start, hit) in own.items():
        a, b = _both(lambda: h1._execution(wid))
        assert {'mark_1', 'mark_2', 'mark_3', start, hit} <= set(a), (wid, a)
        assert a.index('mark_2') < a.index(start) < a.index(hit), (wid, a)
        assert 'impact_enh2' in a, (wid, a)                                     # 처형 공통 둘째 일격은 그대로
        _no_k2(b)
        assert 'swing_critical' in b and 'impact_enh2' in b, (wid, b)


# ----- 실제 동작: 궁극기 -----
def test_ultimates_play_their_new_stage_sounds():
    import test_ultimate as tu

    def ult(wid, gaps, player_x=1100.0):
        def run():
            tu.cast(wid, gaps, player_x=player_x)
            tu.run_out_ultimate(limit=900)
        return _both(run)
    a, b = ult('pipe', [200, 420])
    assert 'pipe_ult_blink' in a and 'pipe_ult_surge' in a and 'ult_final_pipe' in a, a
    _no_k2(b)
    assert 'ult_hit' in b, b

    a, b = ult('pistol', [260, 620], player_x=1300.0)
    for n in ('ult_ki_sight', 'ult_ki_shot', 'ult_ki_seed', 'ult_ki_gather', 'ult_ki_lance', 'ult_final_pistol', 'ult_ki_burst'):
        assert n in a, (n, a)
    assert a.index('ult_ki_sight') < a.index('ult_ki_gather') < a.index('ult_ki_lance') < a.index('ult_ki_burst'), a
    _no_k2(b)
    assert b.count('ult_cast') == 2 and 'shot_critical' in b, b                # 시전 + 모으기(예전 그대로), 기탄포

    a, b = ult('gauntlet', [200, 420, 640], player_x=400.0)                     # K3: '천 개의 주먹' (12/09)
    assert {'ult_gauntlet_gather', 'punch_1', 'punch_2', 'punch_3', 'ult_gauntlet_crash'} <= set(a), a
    assert a.index('punch_1') < a.index('ult_final_gauntlet') < a.index('ult_gauntlet_collapse'), a
    _no_k2(b)
    old_style = config.ULT_GAUNTLET_STYLE                                       # 아래는 되돌림 값 'meteor'(유성 돌진)의 소리
    config.ULT_GAUNTLET_STYLE = 'meteor'
    try:
        a, b = ult('gauntlet', [200, 420, 640], player_x=400.0)
    finally:
        config.ULT_GAUNTLET_STYLE = old_style
    pulses = [n for n in a if n.startswith('ult_gauntlet_pulse_')]
    assert pulses == ['ult_gauntlet_pulse_1', 'ult_gauntlet_pulse_2', 'ult_gauntlet_pulse_3'], a
    assert 'charge_full' not in a, a                                            # 셋째 박동이 빌리던 차징 가득 참은 이제 안 난다
    combos = [n for n in a if n.startswith('ult_gauntlet_combo_')]
    assert combos == ['ult_gauntlet_combo_2', 'ult_gauntlet_combo_3'], combos    # 첫 펀치 + 추돌 둘 -> 2·3 연쇄
    assert a.index('ult_final_gauntlet') < a.index('ult_gauntlet_collapse'), a
    _no_k2(b)

    a, b = ult('chain', [200, 420])
    assert a.index('ult_chain_unbind') < a.index('ult_chain_release') < a.index('ult_chain_pull') < a.index('ult_chain_gather'), a
    _no_k2(b)
    assert b.count('chain_clash') >= 2, b                                       # 끌어당김 + 둘째 블러 (예전 그대로)


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
