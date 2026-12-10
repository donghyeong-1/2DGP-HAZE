"""W2 (2026-12-10) 원형의 검 증강 12개 (갈래 셋 x 기본 3 + 진화 1). 창 없이: python tests/test_w2_mutations.py

사용자 (12/10) "증강들도 추가하고". 다른 무기와 같은 틀: FAMILIES(무기 'blades')·MUTATIONS·WEAPON_NAMES·카드 뽑기·합성 조건.
증강마다 '가지면 걸린다 / 없으면 안 걸린다'를 본다. 12개를 다 가진 채 긴 싸움도 돌린다.
- 박힌 검: 찌르기(1타)에 맞은 적에 검이 박혀 남는다. 상처 벌리기(박힌 검마다 받는 피해 +), 터뜨리기(3타가 박힌 검을 터뜨림),
  표식 검(박힐 때 대시 표식 +1), 진화 검 비(박힌 검이 셋이면 그 적 위로 검 여섯이 쏟아진다)
- 돌아오는 검: 되돌아 베기(1·2타 검이 돌아오는 길에 한 번 더), 긴 궤도(사거리 +), 네 자루(2타가 네 자루),
  진화 부채 베기(3타 뒤 반대로 한 번 더 크게 쓸어 밀어낸다)
- 맴도는 검: 검 방패(가까이 온 적 투사체를 쳐냄), 휘도는 검(대시 끝에 몸 둘레를 돌며 벰), 진홍 호흡(게이지를 가운데로),
  진화 검 감옥(대시 공격에 맞은 적을 가두고 한꺼번에 꽂힘)
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import mutations as mu  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402

FAMS = ('blades_stick', 'blades_return', 'blades_orbit')


def blade_ids():
    return [m for m, d in mu.MUTATIONS.items() if d['family'] in FAMS and m not in mu.W3_CARDS]   # W3 카드는 test_w3_mutations.py


def setup(gaps=(260,), muts=(), gauge=50):
    room, p, foes = tu.stacked(gauge, 0, list(gaps))
    p.give_weapon('blades')
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    for m in muts:
        mu.give(p, m)
    tc.step(3)
    return room, p, foes


def frames(n):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)


def hit(p, k=1, wait=0):
    """k타 (1부터): 그 앞의 타는 바로 이어 친다."""
    w = p.weapon
    w.combo, w.combo_left = 0, 0.0
    for _ in range(k):
        w.cooldown = 0.0
        p.request_attack()
        effects.hit_stop_left = 0.0
    frames(wait)


def lost(e):
    return e.max_hp - e.hp


def lodged(p, e):
    return sum(1 for b in p.weapon.rig.blades if b.host is e)


# ----- 틀 -----
def test_twelve_in_three_families_like_the_other_weapons():
    ids = blade_ids()
    assert len(ids) == 12
    for fam in FAMS:
        assert mu.FAMILIES[fam]['weapon'] == 'blades'
        members = [m for m in ids if mu.MUTATIONS[m]['family'] == fam]
        assert len(members) == 4
        assert sum(1 for m in members if mu.tier(m) == 'evo') == 1
        evo = mu.evolution_of(fam)
        assert mu.MUTATIONS[evo].get('ready') and mu.FAMILIES[fam]['set'] == '진화: ' + mu.MUTATIONS[evo]['name']
    assert mu.WEAPON_NAMES['blades'] == '원형의 검'                # 증강 화면·일시정지: 무기 이름 (원형의 검을 만들기 전에도)
    names = [mu.MUTATIONS[m]['name'] for m in mu.MUTATIONS]
    assert len(names) == len(set(names))                           # 다른 증강과 이름이 겹치지 않는다
    for m in ids:
        d = mu.MUTATIONS[m]['desc']
        assert len(d) <= 46 and d.endswith(('다', ')', '%')), (m, d)    # 화면 글자 기준: 짧은 문장


def test_cards_appear_only_when_holding_the_blades():
    room, p, _ = setup()
    rng = random.Random(3)
    seen = set()
    for _ in range(200):
        seen.update(mu.offer(p, rng))
    assert {m for m in blade_ids() if mu.tier(m) == 'base'} <= seen
    room, q, _ = tu.stacked(50, 0, [])
    for _ in range(200):
        assert not (set(mu.offer(q, rng)) & set(blade_ids()))       # 철파이프만: 원형의 검 카드는 없다


def test_evolution_opens_after_two_and_counts_for_the_open_duos():
    room, p, _ = setup(muts=('bstick_wound', 'bstick_burst'))
    assert mu.available(p, 'bstick_evo') and mu.offerable(p, 'bstick_evo')
    mu.give(p, 'bstick_evo')
    assert mu.evolved_weapons(p) == {'blades'}
    assert not mu.available(p, 'duo_imprint_storm')
    p.give_weapon('chain')
    for m in ('pierce_through', 'pierce_ramp', 'pierce_evo'):
        mu.give(p, m)
    assert mu.available(p, 'duo_imprint_storm') and mu.offerable(p, 'duo_imprint_storm')
    assert mu.available(p, 'duo_swap_mist') and mu.offerable(p, 'duo_swap_mist')
    info = mu.card_info(p, 'bret_cut')
    assert '진화까지' in info['note']


def test_first_stick_card_says_what_it_does():
    room, p, _ = setup()
    assert '박' in mu.card_info(p, 'bstick_wound')['note']


# ----- 박힌 검 -----
def test_thrust_lodges_a_blade_only_with_the_stick_family():
    for muts, want in (((), 0), (('bstick_wound',), 1)):
        room, p, (e,) = setup(muts=muts)
        hit(p, 1, wait=12)
        assert lodged(p, e) == want, muts
    frames(int(60 * (mu.STICK_TIME + 0.6)))
    assert lodged(p, e) == 0                                       # 시간이 지나면 빠져 돌아온다
    assert all(b.home for b in p.weapon.rig.blades)


def test_wound_amplifies_blade_damage_per_lodged_blade():
    out = []
    for muts in (('bstick_burst',), ('bstick_wound',)):
        room, p, (e,) = setup(muts=muts)
        for _ in range(2):
            hit(p, 1, wait=14)
        assert lodged(p, e) == 2
        before = lost(e)
        hit(p, 1)
        out.append(lost(e) - before)
    assert abs(out[1] / out[0] - (1 + 2 * mu.STICK_WOUND)) < 0.02, out


def test_burst_pops_lodged_blades_on_the_third_hit():
    out = []
    for muts in (('bstick_wound',), ('bstick_wound', 'bstick_burst')):
        room, p, (e,) = setup(muts=muts)
        for _ in range(2):
            hit(p, 1, wait=14)
        assert lodged(p, e) == 2
        before = lost(e)
        p.weapon.combo, p.weapon.combo_left = 2, 1.0              # 다음이 3타
        p.weapon.cooldown = 0.0
        p.request_attack()
        frames(20)
        out.append((lost(e) - before, lodged(p, e)))
    assert out[0][1] == 2 and out[1][1] == 0                      # 터뜨리기가 없으면 3타는 박힌 검을 건드리지 않는다
    assert out[1][0] > out[0][0] * 1.3, out


def test_mark_blade_adds_a_dash_mark_when_it_lodges():
    for muts, want in ((('bstick_wound',), 0), (('bstick_mark',), 1)):
        room, p, (e,) = setup(muts=muts)
        hit(p, 1, wait=14)
        assert getattr(e, 'dash_marks', 0) == want, muts


def test_rain_falls_when_three_blades_are_lodged():
    for muts in (('bstick_wound', 'bstick_burst'), ('bstick_wound', 'bstick_burst', 'bstick_evo')):
        room, p, (e, f) = setup(gaps=(260, 330), muts=muts)
        for _ in range(3):
            hit(p, 1, wait=14)
        before_e, before_f = lost(e), lost(f)
        frames(70)
        rained = lost(e) - before_e
        if 'bstick_evo' in muts:
            assert rained >= p.weapon._damage(1.0) * mu.RAIN_MULT * 0.9   # 검 비가 쏟아졌다 (둘레 적도)
            assert lost(f) > before_f
            assert lodged(p, e) == 0
        else:
            assert rained == 0 and lodged(p, e) == 3


# ----- 돌아오는 검 -----
def test_return_cut_hits_again_on_the_way_back():
    out = []
    for muts in ((), ('bret_cut',)):
        room, p, (e,) = setup(muts=muts)
        hit(p, 1)
        first = lost(e)
        frames(40)
        out.append(lost(e) / first)
    assert abs(out[1] - out[0] - mu.RETURN_CUT) < 0.02, out      # 구간 추가 타격은 둘 다 같다: 차이가 돌아오는 검


def test_long_orbit_reaches_further():
    import blades
    edge = blades.REACH[0] + 30
    out = []
    for muts in ((), ('bret_reach',)):
        room, p, (e,) = setup(gaps=(300,), muts=muts)
        left, _, _, _ = e.rect()
        e.x += (p.center[0] + edge) - left
        hit(p, 1)
        out.append(lost(e) > 0)
    assert out == [False, True]


def test_four_blades_on_the_second_hit():
    out = []
    for muts in ((), ('bret_quad',)):
        room, p, (e,) = setup(muts=muts)
        hit(p, 1)
        before = lost(e)
        flying = sum(1 for b in p.weapon.rig.blades if not b.home)
        p.weapon.cooldown = 0.0
        p.request_attack()
        out.append((lost(e) - before, sum(1 for b in p.weapon.rig.blades if not b.home) - flying))
    assert out[0][1] == 2 and out[1][1] >= 3
    assert abs(out[1][0] / out[0][0] - mu.QUAD_MULT) < 0.02, out


def test_fan_evolution_sweeps_back_wider_and_pushes():
    import blades
    far = blades.REACH[2] * 1.15
    out = []
    for muts in ((), ('bret_evo',)):
        room, p, (e, f) = setup(gaps=(200, int(far)), muts=muts)
        hit(p, 3)
        frames(40)
        out.append((lost(e), lost(f)))
    assert out[0][1] == 0 and out[1][1] > 0                       # 사거리 밖이던 적도 두 번째 쓸기에 맞는다
    assert out[1][0] > out[0][0]


# ----- 맴도는 검 -----
def _shot(p, dx):
    from projectile import Scrap
    s = Scrap(p.x + dx, p.center[1], -1, 400.0, 10, p.room, p)
    game_world.add_object(s, game_world.LAYER_EFFECT)
    return s


def test_guard_blade_parries_a_shot_then_rests():
    def alive(o):
        return o in game_world.world[game_world.LAYER_EFFECT]
    room, p, _ = setup(gaps=())
    s = _shot(p, 120)
    frames(2)
    assert alive(s)                                               # 증강이 없으면 그대로 날아온다
    room, p, _ = setup(gaps=(), muts=('borbit_guard',))
    s = _shot(p, 120)
    frames(2)
    assert not alive(s)
    s2 = _shot(p, 140)
    frames(1)
    assert alive(s2)                                              # 바로 다음 것은 쉰다 (쿨다운)
    game_world.remove_object(s2)
    frames(int(60 * mu.ORBIT_GUARD[1]) + 2)
    s3 = _shot(p, 120)
    frames(2)
    assert not alive(s3)


def test_whirl_cuts_around_the_body_when_a_dash_ends():
    for muts, want in (((), False), (('borbit_dash',), True)):
        room, p, (e,) = setup(gaps=(330,), muts=muts)            # 대시(400px)가 적을 지나 조금 앞에서 끝난다
        p.face_dir = 1
        p.request_dash()
        frames(40)
        assert (lost(e) > 0) == want, muts


def test_crimson_breath_pulls_the_gauge_toward_the_middle():
    for gauge, sign in ((82, -1), (24, 1)):
        gains = []
        for muts in ((), ('borbit_pulse',)):
            room, p, (e,) = setup(muts=muts, gauge=gauge)
            v = p.gauge.value
            p.weapon._hit(e, 1.0, config.GAIN_HIT, p.weapon._fx(False))
            gains.append(p.gauge.value - v)
        assert (gains[1] - gains[0]) * sign > 0, (gauge, gains)


def test_prison_evolution_traps_the_enemy_hit_by_a_dash_attack():
    out = []
    for muts in ((), ('borbit_evo',)):
        room, p, (e,) = setup(gaps=(160,), muts=muts)
        p.face_dir = 1
        p.request_dash()
        p.request_attack()
        frames(8)
        held = e.state == 'HIT'
        frames(80)
        out.append((lost(e), held))
    assert out[1][0] > out[0][0] + 40 and out[1][1]


# ----- 다 가진 채로 -----
def test_all_twelve_in_a_long_fight_never_crash():
    """12개를 다 가진 채 움직이는 적(던지는 적 포함)과 40초씩: 봇 평타·대시·E 강화·궁극기, 사슬과 바꿔 들기."""
    import balance_sim
    kinds = ('slum', 'thrower', 'guard', 'hound')
    for second in (None, 'chain'):
        room, p, _ = setup(gaps=(), muts=blade_ids())
        if second:
            p.give_weapon(second)
        tc.set_gauge(p, 60)
        state = {}
        wave = 0
        for i in range(60 * 40):
            p.hp = p.max_hp
            if not 25 <= p.gauge.value <= 85:                     # 죽지 않는지만 본다: 게이지 0%·오버로드는 막아 둔다
                tc.set_gauge(p, 55)
            if not any(e.alive for e in game_world.world[game_world.LAYER_ENEMY]):
                for k, d in enumerate((260, -300, 420)):
                    balance_sim.spawn(kinds[(wave + k) % len(kinds)], p.x + d, room, p)
                wave += 1
            balance_sim.bot_step(p, 'dodge', p.weapon.weapon_id, state)
            if i % 180 == 0:
                p.request_enhance()
            if i % 600 == 300:
                for _ in range(3):
                    p.request_enhance()
            if second and i % 500 == 250:
                p.swap_cool = 0.0
                p.swap_weapon(strike=True)
            tc.step(1)
        assert p.state != 'DEAD' and wave >= 2, wave


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for name, fn in tests:
        fn()
        print('통과', name)
    print(f'모두 통과 ({len(tests)}개)')
