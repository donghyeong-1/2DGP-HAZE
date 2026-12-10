"""W3 (2026-12-11) 무기 증강 열 개 + 흡혈 증강 셋 + W2 약점 고치기. 창 없이: python tests/test_w3_mutations.py

사용자 (12/11): "무기 증강도 조금 더 추가하고, 흡혈 증강도 조금 넣자. 약한 곳도 수정하자."
- 무기마다 둘, 있는 갈래에 기본 증강으로 (갈래를 새로 만들지 않는다). 숫자만 올리는 카드는 없다.
- 흡혈은 공통 갈래(위험·각성·대시)에 하나씩: 조건이 있고, 방마다 상한이 있고, 하나는 게이지를 대가로 쓴다.
- 증강마다 가지면 걸린다 / 안 가지면 안 걸린다.
"""
import os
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
import weapon as wp  # noqa: E402

NEW_WEAPON = {'air_reset': 'pipe_air', 'dashcut_brink': 'pipe_dash', 'ric_seek': 'pistol_ricochet', 'dshot_hover': 'pistol_dash',
              'charge_vent': 'gauntlet_charge', 'crash_rebound': 'gauntlet_crash', 'link_swap': 'chain_link',
              'pierce_mark': 'chain_pierce', 'bstick_recall': 'blades_stick', 'borbit_veil': 'blades_orbit'}
NEW_LEECH = {'ember_feast': 'ember', 'bloom_feast': 'bloom', 'dash_feast': 'dash'}


def setup(weapon=None, gaps=(200,), muts=(), gauge=40):
    room, p, foes = tu.stacked(gauge, 0, list(gaps))
    if weapon:
        p.give_weapon(weapon)
    for m in muts:
        mu.give(p, m)
    tc.step(3)
    return room, p, foes


def frames(n):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)


def lost(e):
    return e.max_hp - e.hp


def execs():
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, wp.DashExecution)]


# ----- 틀 -----
def test_new_cards_sit_in_existing_families_as_base_cards():
    for mid, fam in {**NEW_WEAPON, **NEW_LEECH}.items():
        m = mu.MUTATIONS[mid]
        assert m['family'] == fam and mu.tier(mid) == 'base', mid
        assert len(m['desc']) <= 46 and m['desc'].endswith(('다', ')', '%')), (mid, m['desc'])
        assert m.get('play'), f'{mid}: "어떻게 다르게 놀게 되는가" 한 줄이 없다'
    names = [m['name'] for m in mu.MUTATIONS.values()]
    assert len(names) == len(set(names))
    weapons = {}
    for mid, fam in NEW_WEAPON.items():
        weapons.setdefault(mu.FAMILIES[fam]['weapon'], []).append(mid)
    assert sorted(weapons) == ['blades', 'chain', 'gauntlet', 'pipe', 'pistol'] and all(len(v) == 2 for v in weapons.values())
    for fam in NEW_LEECH.values():
        assert mu.FAMILIES[fam].get('weapon') is None                 # 어느 무기를 들어도 나온다


def test_evolution_still_opens_at_two_base_cards():
    room, p, _ = setup('blades', muts=('bstick_recall',))
    assert not mu.available(p, 'bstick_evo')
    mu.give(p, 'bstick_wound')
    assert mu.available(p, 'bstick_evo')


# ----- 철파이프 -----
def _air_hit(muts, weapon=None):
    room, p, (e,) = setup(weapon, gaps=(70,), muts=muts)
    p.y += 40
    p.on_ground = False
    p.vy = 0.0
    p.jump_count = 2
    p.mouse_x, p.mouse_y = e.center
    p.weapon.cooldown = 0.0
    p.weapon.combo, p.weapon.combo_left = 0, 0.0
    p.request_attack()
    frames(2)
    return p, e


def test_air_reset_gives_the_double_jump_back():
    p, e = _air_hit(('air_reset',))
    assert lost(e) > 0 and p.jump_count < config.MAX_JUMPS, '공중에서 맞혔는데 2단 점프가 다시 차지 않았다'
    p, e = _air_hit(())
    assert lost(e) > 0 and p.jump_count == 2


def _dash_mark(muts, gauge, weapon=None):
    room, p, (e,) = setup(weapon, muts=muts, gauge=gauge)
    p.dash_attack_left = 0.2
    p.dash_marked = set()
    p.dash_refunded = True
    wp.dash_mark(p.weapon, e, False)
    return p, e


def test_dashcut_brink_executes_at_once_only_in_the_critical_zone_with_the_pipe():
    p, e = _dash_mark(('dashcut_brink',), 95)
    assert p.gauge.zone == 'CRITICAL'
    assert execs(), '위험 구간 대시 공격이 바로 처형하지 않았다'
    p, e = _dash_mark(('dashcut_brink',), 60)
    assert not execs() and e.dash_marks == 1
    p, e = _dash_mark((), 95)
    assert not execs() and e.dash_marks == 1
    p, e = _dash_mark(('dashcut_brink',), 95, weapon='blades')
    assert not execs() and e.dash_marks == 1, '철파이프 갈래가 원형의 검 대시 공격에 걸렸다'


# ----- 쌍권총 -----
def _wall_shot(muts):
    room, p, (e,) = setup('pistol', gaps=(200,), muts=muts)
    e.x = room.width - 560                                   # 벽에서 500px쯤, 총알보다 낮은 바닥에
    x = room.width - config.TILE * 1.5
    b = wp.Bullet(p.weapon, x, e.center[1] + 150, 1.0, 0.0, 5.0, False, p.weapon._fx(False), 1)
    game_world.add_object(b, game_world.LAYER_EFFECT)
    for _ in range(4):
        b.update(1 / 60)
    return b, e


def test_ric_seek_turns_a_wall_bullet_toward_the_nearest_enemy():
    b, e = _wall_shot(('ric_seek',))
    assert not b.gone and b.dx < -0.8 and b.dy < -0.1, '벽에서 튕긴 총알이 적 쪽으로 꺾이지 않았다'
    for _ in range(120):
        if b.gone:
            break
        b.update(1 / 60)
    assert lost(e) > 0, '꺾인 총알이 적을 맞히지 못했다'
    b, e = _wall_shot(())
    assert b.gone


def _air_shot(muts):
    room, p, _ = setup('pistol', muts=muts)
    p.y += 200
    p.on_ground = False
    p.vy = -300.0
    p.weapon.cooldown = 0.0
    assert p.weapon.try_attack()
    return p


def test_dshot_hover_holds_you_in_the_air_while_shooting():
    p = _air_shot(('dshot_hover',))
    assert p.vy >= 0 and p.hang_left > 0, '공중에서 쏘았는데 뜨지 않았다'
    for _ in range(20):                                           # 한 번 뜬 동안 쓸 수 있는 시간에는 끝이 있다
        p.weapon.cooldown = 0.0
        p.weapon.ammo = config.PISTOL_MAG
        p.vy = -300.0
        p.weapon.try_attack()
    assert abs(p.weapon.hover_air - mu.HOVER[1]) < 1e-6 and p.vy < 0, '반동 체공이 끝없이 이어진다'
    p = _air_shot(())
    assert p.vy < 0


# ----- 건틀릿 -----
def _full_charge(muts, gauge):
    room, p, (e,) = setup('gauntlet', gaps=(140,), muts=muts, gauge=gauge)
    g0 = p.gauge.value
    p.weapon._start_rush(1.0, False, 1.0, 300.0)
    return p, e, g0


def test_charge_vent_burns_gauge_and_bursts_in_the_critical_zone():
    p, e, g0 = _full_charge(('charge_vent',), 95)
    assert p.gauge.value <= g0 - mu.VENT[0] + 0.01, '위험 구간 완충 강타가 게이지를 태우지 않았다'
    assert lost(e) > 0
    p, e, g0 = _full_charge(('charge_vent',), 60)
    assert p.gauge.value == g0 and lost(e) == 0
    p, e, g0 = _full_charge((), 95)
    assert p.gauge.value == g0 and lost(e) == 0


def _fling_to_wall(muts):
    room, p, (e,) = setup('gauntlet', gaps=(200,), muts=muts)
    e.x = room.width - config.TILE * 2.5
    fl = wp.Fling(p.weapon, e, 10.0, 650.0)
    game_world.add_object(fl, game_world.LAYER_EFFECT)
    back = False
    for _ in range(50):
        tc.step(1)
        back = back or e.vx < -100
    return back


def test_crash_rebound_sends_a_wall_hit_enemy_back():
    assert _fling_to_wall(('crash_rebound',)), '벽에 부딪힌 적이 되돌아오지 않았다'
    assert not _fling_to_wall(('crash_wall',))


# ----- 사슬 -----
def _swap_with_net(muts):
    room, p, foes = setup('chain', gaps=(160, 520), muts=muts)
    p.give_weapon('pipe', slot=0)
    p.swap_weapon(1)
    net = mu.bind(p, foes)
    assert net is not None
    xs = [e.x for e in foes]
    p.swap_cool = 0.0
    p.swap_weapon(strike=True)
    slams = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, wp.LinkSlam)]
    frames(20)
    return foes, xs, slams


def test_link_swap_slams_bound_enemies_together_on_swap():
    foes, xs, slams = _swap_with_net(('link_swap',))
    assert slams and all(lost(e) > 0 for e in foes), '교체기에 묶인 적이 서로 부딪히지 않았다'
    assert abs(foes[1].x - foes[0].x) < abs(xs[1] - xs[0]) - 60
    foes, xs, slams = _swap_with_net(('link_bind',))
    assert not slams


def test_pierce_mark_puts_a_dash_mark_on_chain_hits():
    room, p, (e,) = setup('chain', muts=('pierce_mark',))
    p.weapon._hit(e, 1.0, 0, p.weapon._fx(False), extra=False)
    assert getattr(e, 'dash_marks', 0) == 1
    p.weapon._hit(e, 1.0, 0, p.weapon._fx(False), extra=False)
    assert e.dash_marks == 1, '같은 적에 한꺼번에 표식이 쌓였다 (적마다 1초에 하나)'
    room, p, (e,) = setup('chain')
    p.weapon._hit(e, 1.0, 0, p.weapon._fx(False), extra=False)
    assert getattr(e, 'dash_marks', 0) == 0
    room, p, (e,) = setup('pipe', muts=('pierce_mark',))
    p.weapon._hit(e, 1.0, 0, p.weapon._fx(False), extra=False)
    assert getattr(e, 'dash_marks', 0) == 0


# ----- 원형의 검 -----
def _stab_then_dash(muts):
    room, p, (e,) = setup('blades', gaps=(220,), muts=muts)
    p.mouse_x, p.mouse_y = e.center
    w = p.weapon
    w.combo, w.combo_left, w.cooldown = 0, 0.0, 0.0
    p.request_attack()
    frames(20)
    n0 = sum(1 for b in w.rig.blades if b.host is e)
    hp0 = e.hp
    p.mouse_x, p.mouse_y = p.x - 400, p.center[1]
    p.request_dash()
    frames(30)
    return w, e, n0, hp0


def test_bstick_recall_pulls_lodged_blades_back_on_dash():
    w, e, n0, hp0 = _stab_then_dash(('bstick_recall',))
    assert n0 == 1
    assert sum(1 for b in w.rig.blades if b.host is e) == 0, '대시했는데 박힌 검이 돌아오지 않았다'
    assert e.hp < hp0
    w, e, n0, hp0 = _stab_then_dash(('bstick_wound',))
    assert n0 == 1 and sum(1 for b in w.rig.blades if b.host is e) == 1 and e.hp == hp0


def test_borbit_veil_blocks_one_hit_after_enhance():
    room, p, _ = setup('blades', muts=('borbit_veil',), gauge=60)
    assert p.request_enhance()
    hp = p.hp
    p.invuln_left = 0.0
    p.take_hit(12)
    assert p.hp == hp, '강화 뒤 첫 공격을 검 장막이 막지 않았다'
    p.invuln_left = 0.0
    p.take_hit(12)
    assert p.hp < hp
    room, p, _ = setup('blades', gauge=60)
    assert p.request_enhance()
    p.invuln_left = 0.0
    hp = p.hp
    p.take_hit(12)
    assert p.hp < hp


# ----- 흡혈 -----
def _kill(p, e):
    e.hp = 1
    e.take_damage(10, from_x=p.x)
    tc.step(1)


def test_ember_feast_heals_on_kills_in_the_critical_zone_up_to_the_room_cap():
    room, p, foes = setup(muts=('ember_feast',), gaps=(200, 260, 320, 380, 440, 500), gauge=95)
    p.hp = 40
    _kill(p, foes[0])
    assert p.hp == 40 + mu.EMBER_FEAST[0]
    for e in foes[1:]:
        tc.set_gauge(p, 95)
        _kill(p, e)
    assert p.hp == 40 + mu.EMBER_FEAST[1], f'방마다 상한에서 멈추지 않았다: {p.hp}'
    p.on_room_change()
    room, p, (e,) = setup(muts=('ember_feast',), gauge=60)
    p.hp = 40
    _kill(p, e)
    assert p.hp == 40
    room, p, (e,) = setup(muts=('ember_feast',), gauge=95)
    p.hp = p.max_hp - 2
    _kill(p, e)
    assert p.hp == p.max_hp


def test_feast_cap_resets_when_the_room_changes():
    room, p, foes = setup(muts=('ember_feast',), gaps=(200, 260, 320, 380, 440, 500), gauge=95)
    p.hp = 20
    for e in foes[:5]:
        tc.set_gauge(p, 95)
        _kill(p, e)
    assert p.hp == 20 + mu.EMBER_FEAST[1]
    p.on_room_change()
    tc.set_gauge(p, 95)
    _kill(p, foes[5])
    assert p.hp == 20 + mu.EMBER_FEAST[1] + mu.EMBER_FEAST[0]


def test_bloom_feast_trades_gauge_for_health_in_the_awake_zone():
    def run(muts, hp, gauge=70):
        room, p, (e,) = setup(muts=muts, gauge=gauge)
        p.gauge.orb_spawner = None
        p.hp = hp
        g0 = p.gauge.value
        _kill(p, e)
        return p, g0
    p, g0 = run(('bloom_feast',), 50)
    q, h0 = run((), 50)
    assert p.hp == 50 + mu.BLOOM_FEAST[1]
    assert abs((g0 - p.gauge.value) - (h0 - q.gauge.value) - mu.BLOOM_FEAST[0]) < 0.01, '게이지를 대가로 쓰지 않았다'
    p, g0 = run(('bloom_feast',), None or 100)
    assert p.hp == p.max_hp
    q, h0 = run((), 100)
    assert abs(p.gauge.value - q.gauge.value) < 0.01, '체력이 가득한데 게이지를 썼다'
    p, g0 = run(('bloom_feast',), 50, gauge=35)
    assert p.hp == 50


def test_dash_feast_heals_on_executions():
    def run(muts):
        room, p, (e,) = setup('pipe', gaps=(120,), muts=muts)
        p.hp = 40
        ex = wp.DashExecution(p.weapon, e)
        ex.on_hit()
        return p
    assert run(('dash_feast',)).hp == 40 + mu.DASH_FEAST[0]
    assert run(()).hp == 40


# ----- W2 약점 -----
def test_pipe_dash_cards_do_not_touch_the_blades_dash_attack():
    room, p, _ = setup('blades', muts=('dashcut_wide', 'dashcut_power'))
    half, damage, _fx = p.weapon._dash_strike_stats(False)
    room, q, _ = setup('blades')
    half0, damage0, _fx = q.weapon._dash_strike_stats(False)
    assert half == half0 and damage == damage0, '철파이프 대시 갈래가 원형의 검 대시 공격을 키웠다'
    room, p, _ = setup('pipe', muts=('dashcut_wide', 'dashcut_power'))
    room, q, _ = setup('pipe')
    assert p.weapon._dash_strike_stats(False)[0] > q.weapon._dash_strike_stats(False)[0]
    _p, e = _dash_mark(('dashcut_refund',), 40, weapon='blades')
    assert e.dash_marks == 1
    _p, e = _dash_mark(('dashcut_refund',), 40, weapon='pipe')
    assert e.dash_marks == 2


def test_stuck_blades_still_join_the_third_sweep_and_stay_stuck():
    room, p, (e,) = setup('blades', gaps=(220,), muts=('bstick_wound',))
    p.mouse_x, p.mouse_y = e.center
    w = p.weapon
    w.combo, w.combo_left, w.cooldown = 0, 0.0, 0.0
    p.request_attack()
    frames(20)
    assert sum(1 for b in w.rig.blades if b.host is e) == 1
    for _ in range(2):
        w.cooldown = 0.0
        p.request_attack()
        effects.hit_stop_left = 0.0
    frames(3)
    flying = sum(1 for b in w.rig.blades if (b.step or {}).get('kind') == 'arc' or any(st[0] == 'arc' for st in b.script))
    assert flying == 6, f'3타 쓸기에 검 {flying}자루만 나갔다 (박힌 검이 빠졌다)'
    frames(60)
    assert sum(1 for b in w.rig.blades if b.host is e) == 1, '3타 뒤 박힌 검이 제자리로 돌아오지 않았다'


def test_return_cut_hits_each_enemy_once_per_swing():
    room, p, (e,) = setup('blades', gaps=(220,), muts=('bret_cut', 'bret_quad'))
    p.mouse_x, p.mouse_y = e.center
    w = p.weapon
    w.combo, w.combo_left, w.cooldown = 1, 1.0, 0.0
    hits = []
    orig = w._hit

    def spy(enemy, damage, gain, fx, **kw):
        hits.append(damage)
        return orig(enemy, damage, gain, fx, **kw)
    w._hit = spy
    p.request_attack()
    frames(60)
    assert len(hits) == 2, f'2타(네 자루)가 한 적을 {len(hits)}번 벴다 (나갈 때 1 + 돌아올 때 1이어야 한다)'


# ----- 4.3 검 비·검 감옥이 섬광에 가리지 않고 주인공 것으로 읽힌다 -----
def _spy_hits(w):
    calls = []
    orig = w._hit

    def spy(enemy, damage, gain, fx, **kw):
        calls.append(kw)
        return orig(enemy, damage, gain, fx, **kw)
    w._hit = spy
    return calls


def test_rain_blades_rise_from_the_hero_and_draw_over_the_flashes():
    room, p, (e,) = setup('blades', gaps=(260,), muts=('bstick_wound', 'bstick_burst', 'bstick_evo'))
    p.mouse_x, p.mouse_y = e.center
    w = p.weapon
    for _ in range(2):
        w.combo, w.combo_left, w.cooldown = 0, 0.0, 0.0
        p.request_attack()
        frames(14)
    calls = _spy_hits(w)
    w.combo, w.combo_left, w.cooldown = 0, 0.0, 0.0
    p.request_attack()
    first = None
    for _ in range(40):
        frames(1)
        if any(b.over for b in w.rig.blades):
            first = [(b.step, list(b.script)) for b in w.rig.blades]
            break
    assert first is not None, '검 비가 섬광 위 층(over)으로 그려지지 않는다'
    assert all(b.over for b in w.rig.blades), '여섯 자루 모두 섬광 위에 그려야 한다'
    hx = p.x
    for step, script in first:                                   # 첫 걸음: 주인공 머리 위로 솟는다 (주인공에서 나온다)
        to = step if step and step.get('kind') == 'to' else None
        x, y = (to['x'], to['y']) if to else (script[0][1], script[0][2])
        assert abs(x - hx) < 90 and y > p.y + config.PLAYER_HB_H, (x, y, hx)
    frames(70)
    rain = [kw for kw in calls if kw.get('shake') == 0.8]          # 검 비가 꽂히는 타격 (찌르기·터뜨리기 빼고)
    assert rain and all(kw.get('quiet') for kw in rain), '검 비 타격은 섬광을 줄인 조용한 타격이어야 한다'
    assert not any(b.over for b in w.rig.blades if b.home)


def test_prison_blades_draw_over_and_the_lock_hit_is_quiet():
    room, p, (e,) = setup('blades', gaps=(160,), muts=('borbit_evo',))
    w = p.weapon
    calls = _spy_hits(w)
    p.face_dir = 1
    p.request_dash()
    p.request_attack()
    seen = False
    for _ in range(40):
        frames(1)
        seen = seen or all(b.over for b in w.rig.blades)
    assert seen, '검 감옥의 검이 섬광 위 층에 그려지지 않는다'
    frames(40)
    lock = [kw for kw in calls if kw.get('big')]
    assert lock and all(kw.get('quiet') for kw in lock), '감옥이 꽂히는 타격의 큰 별 섬광이 검을 가린다'


def test_play_mode_draws_the_weapon_over_layer_at_the_top_of_the_world():
    import play_mode
    room, p, (e,) = setup('blades', gaps=(220,))
    drawn = []
    p.weapon.draw_over = lambda: drawn.append(1)
    old = play_mode.player
    play_mode.player = p
    try:
        play_mode._apply_shake(game_world.LAYER_UI)
    finally:
        play_mode.player = old
    assert drawn == [1]


def test_quiet_hit_spawns_no_star_flare():
    room, p, (e,) = setup('blades', gaps=(220,))
    w = p.weapon

    def flares():
        return sum(1 for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'TintFx' and o.name.startswith('flare'))
    n0 = flares()
    w._hit(e, 1, 0, w._fx(False), quiet=True)
    assert flares() == n0
    w._hit(e, 1, 0, w._fx(False))
    assert flares() > n0


def _jump_attack(muts):
    """실제 점프 공격: JUMP/FALL 상태에서 누르면 철파이프는 회전 베기(spin)가 나간다 (땅 연타가 공중에 걸린 것이 아니라)."""
    room, p, (e,) = setup('pipe', gaps=(70,), muts=muts)
    p.y += 60
    p.on_ground = False
    p.state = 'FALL'
    p.vy = 0.0
    p.jump_count = 2
    p.mouse_x, p.mouse_y = e.x, p.center[1]                       # 옆으로 겨눈다 (아래로 겨누면 내려찍기)
    p.weapon.cooldown = 0.0
    assert p.weapon.current_kind() == 'spin'
    hp = e.hp
    p.request_attack()
    frames(2)
    assert e.hp < hp, '점프 공격이 맞지 않았다'
    return p


def test_air_cards_fire_on_the_real_jump_attack():
    """W3 frame_check가 찾음: 회전 베기(점프 공격)가 on_air_hit을 부르지 않아 '구름 밟기'·'체공'이 점프 공격으로는 걸리지 않았다."""
    p = _jump_attack(('air_reset',))
    assert p.jump_count == config.MAX_JUMPS - 1, '점프 공격으로 맞혔는데 2단 점프가 돌아오지 않았다'
    p = _jump_attack(('air_hang',))
    assert p.hang_left > 0, '점프 공격으로 맞혔는데 체공이 걸리지 않았다'
    p = _jump_attack(())
    assert p.jump_count == config.MAX_JUMPS and p.hang_left <= 0


def test_leech_stays_small_per_room():
    """W3 봇 구역 통판(shots/review/w3/leech_each.txt·leech_bloom.txt): 피 거름 (6%, 7, 방마다 21)이면 구역 2 원형의 검 통과가
    0%에서 80%로 뛰었다 (게이지만 깎는 대조군은 10%: 효과는 체력 쪽). 셋을 다 가져도 한 방에서 채우는 양이 기본 체력의 1/3을 넘지 않게."""
    caps = mu.EMBER_FEAST[1] + mu.BLOOM_FEAST[2] + mu.DASH_FEAST[1]
    assert caps <= config.PLAYER_HP // 3, caps
    assert mu.BLOOM_FEAST[1] < mu.BLOOM_FEAST[0], '피 거름은 내는 게이지(%)보다 받는 체력이 적어야 대가가 된다'
    for mid in NEW_LEECH:
        assert '방마다' in mu.MUTATIONS[mid]['desc'], (mid, '방마다 상한이 카드에 보여야 한다')


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    fails = 0
    for t in tests:
        try:
            t()
            print('통과', t.__name__)
        except Exception as ex:          # noqa: BLE001
            fails += 1
            print('실패', t.__name__, type(ex).__name__, ex)
    print(f'{len(tests) - fails}/{len(tests)} 통과')
    sys.exit(1 if fails else 0)
