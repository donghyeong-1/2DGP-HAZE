"""건틀릿 개편 (W-A, 2026-11-29 사용자 요청). 창 없이: python tests/test_gauntlet_v9.py

사용자:
- "기본공격부터 차징공격이 아니라 그냥 주먹으로 공격하는 걸로 가자. 차징공격을 앞으로 돌진하며 공격하는 걸로 하자."
- "게이지 소모 안하는 걸로 변경하자."
- "궁극기 사용시 차징 후 마우스 방향으로 빠르게 돌진 후 처음 만난 적에게 강력한 펀치를 날린 후(이때 블러 효과)
   그 뒤에 있는 적들과 충돌하면 연쇄 추돌과 함께 같이 뒤로 끝까지 날라간다.(벽과 만날때 까지)"
- "강화 공격 2타시 적과 충돌 하면 블러 효과 적용"
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import charge  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402

# K3 (2026-12-09): 지금 건틀릿 궁극기는 '천 개의 주먹'(tests/test_k3_ults.py). 이 파일은 유성 돌진을 되돌림 값으로 계속 지킨다
# (run_all은 파일마다 따로 돌므로 다른 파일에 번지지 않는다).
config.ULT_GAUNTLET_STYLE = 'meteor'

FPS = 60


def frames(seconds):
    return int(round(seconds * FPS))


def _armed(gauge=40):
    room, p = tc.make_world()
    p.give_weapon('gauntlet')
    tc.set_gauge(p, gauge)
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    return room, p


def _enemy(room, p, dx, hp=10 ** 5):
    e = tc.freeze(tc.add_enemy('slum', p.x + dx, room, p))
    e.hp = e.max_hp = hp
    return e


def _run(n, each=None):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)
        if each:
            each()


def _click(p):
    p.attack_held = True
    ok = p.request_attack()
    _run(1)
    p.attack_held = False
    return ok


def _blurs():
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'BlurSmear']


# ----- 평타 = 그냥 주먹, 게이지 소모 없음 -----
def test_basic_attack_is_a_plain_punch_that_lands_at_once_and_costs_no_gauge():
    room, p = _armed(40)
    e = _enemy(room, p, 100)
    g0 = p.gauge.value
    p.attack_held = True
    assert p.request_attack()
    assert e.hp < e.max_hp                                             # 누르는 순간 맞는다 (충전 없음)
    assert not p.weapon.rushing and not charge.active(p)
    assert abs(p.gauge.value - (g0 + config.GAIN_HIT)) < 1e-6         # 게이지는 맞힌 만큼 오르기만 한다
    p.attack_held = False


def test_punches_chain_into_a_three_hit_combo_and_the_third_is_heavier():
    room, p = _armed(40)
    e = _enemy(room, p, 100)
    dealt = []
    for _ in range(3):
        hp = e.hp
        _click(p)
        dealt.append(hp - e.hp)
        _run(frames(max(config.GAUNTLET_PUNCH_COOLDOWN)) + 1)
    assert all(d > 0 for d in dealt), dealt
    assert dealt[2] > dealt[0] * 1.4, dealt
    assert not p.weapon.rushing


def test_no_gauntlet_attack_spends_gauge_dash_air_or_critical():
    room, p = _armed(40)                                               # 대시 공격
    g0 = p.gauge.value
    p.request_dash()
    _run(2)
    _click(p)
    _run(30)
    assert p.weapon.last_kind in ('gauntlet_dash', 'gauntlet'), p.weapon.last_kind
    assert p.gauge.value >= g0 - 0.5, (p.gauge.value, g0)
    room, p = _armed(40)                                               # 공중 공격
    g0 = p.gauge.value
    p.request_jump()
    _run(6)
    _click(p)
    _run(30)
    assert p.gauge.value >= g0 - 0.5
    room, p = _armed(95)                                               # 위험 구간: 전에는 즉시 돌진에 -15%
    g0 = p.gauge.value
    _click(p)
    assert p.gauge.value >= g0 - 0.5 and not p.weapon.rushing


def test_old_gauge_burning_rules_are_gone():
    for name in ('GAUNTLET_DRAIN', 'GAUNTLET_CRIT_COST', 'GAUNTLET_QUICK_COST', 'GAUNTLET_MIN_RATIO'):
        assert not hasattr(config, name), name


# ----- 지상 차징 = 앞으로 돌진하며 주먹 -----
def test_ground_charge_rushes_forward_and_punches_the_first_enemy():
    room, p = _armed(40)
    e = _enemy(room, p, 300)
    x0 = p.x
    p.attack_held = True
    rushed = []
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 3, each=lambda: rushed.append(p.weapon.rushing))
    assert any(rushed)                                                 # 가득 찬 순간 돌진
    _run(30)
    assert p.x - x0 > 150
    assert e.max_hp - e.hp >= config.GAUNTLET_DAMAGE * 0.95            # 완충 강타 그대로의 피해


def test_ground_charge_costs_no_gauge():
    room, p = _armed(40)
    g0 = p.gauge.value
    p.attack_held = True
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 30)
    assert p.weapon.last_kind == 'charge'
    assert p.gauge.value >= g0 - 1.0


# ----- 강화 2단계: 부딪히면 블러 -----
def test_enhanced_second_stage_blurs_when_it_crashes_into_an_enemy():
    room, p, (e,) = tu.stacked(90, 2, [220])
    tu.give(p, 'gauntlet')
    seen = []
    p.request_attack()
    for _ in range(40):
        effects.hit_stop_left = 0.0
        tc.step(1)
        seen += [b for b in _blurs() if b not in seen]
    assert e.hp < e.max_hp and seen


def test_enhanced_first_stage_does_not_blur():
    room, p, (e,) = tu.stacked(65, 1, [220])
    tu.give(p, 'gauntlet')
    seen = []
    p.request_attack()
    for _ in range(40):
        effects.hit_stop_left = 0.0
        tc.step(1)
        seen += [b for b in _blurs() if b not in seen]
    assert e.hp < e.max_hp and not seen                                # 자주 나는 공격에는 붙이지 않는다 (화면이 지저분해진다)


# ----- 궁극기: 모으기 -> 마우스 쪽 돌진 -> 첫 적 강펀치(블러) -> 연쇄 추돌로 벽까지 -----
def test_ultimate_gathers_first_then_rushes_toward_the_mouse():
    room, p, foes, u = tu.cast('gauntlet', [], player_x=600.0)
    x0 = p.x
    _run(frames(config.ULT_GAUNTLET_GATHER) - 2)
    assert abs(p.x - x0) < 4                                           # 모으는 동안은 제자리
    _run(12)
    assert p.x - x0 > 100                                              # 그 뒤 빠르게 돌진


def test_ultimate_rushes_diagonally_when_aiming_up():
    room, p, _ = tu.stacked(90, 3, [], player_x=600.0)
    tu.give(p, 'gauntlet')
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1] + 400
    y0 = p.y
    assert p.request_attack()
    _run(frames(config.ULT_GAUNTLET_GATHER) + 10)
    assert p.y - y0 > 60                                               # 마우스 방향(위)으로


def _wall_x(room):
    return room.width - config.TILE


def test_ultimate_punch_blurs_and_chain_crash_carries_everyone_to_the_wall():
    room, p, (a, b, c), u = tu.cast('gauntlet', [200, 520, 820], player_x=500.0)
    seen = []
    tu.run_out_ultimate(limit=900, each=lambda: seen.extend(x for x in _blurs() if x not in seen))
    for e in (a, b, c):                                                # 맞은 적과 그 뒤 적들이 함께 벽까지
        assert e.x > _wall_x(room) - 260, (e.x, _wall_x(room))
        assert e.hp < e.max_hp
    assert seen                                                        # 첫 펀치에 블러
    xs = [e.x for e in (a, b, c)]
    _run(30)
    assert all(abs(e.x - x) < 30 for e, x in zip((a, b, c), xs))       # 벽에서 멈췄다 (더 밀리지 않는다)


def test_ultimate_total_damage_per_enemy_matches_the_shared_budget():
    room, p, (a, b), u = tu.cast('gauntlet', [200, 520], player_x=500.0)
    tu.run_out_ultimate(limit=900)
    for e in (a, b):
        assert abs((e.max_hp - e.hp) - tu.budget(p)) < 1e-3, (e.max_hp - e.hp, tu.budget(p))


def test_ultimate_stops_the_player_at_the_first_enemy():
    room, p, (a, b), u = tu.cast('gauntlet', [300, 700], player_x=500.0)
    x0 = p.x
    tu.run_out_ultimate(limit=900)
    assert p.x - x0 < 300 + 120                                        # 첫 적에서 멈춰 친다 (끌고 가지 않는다)


def test_ultimate_does_not_launch_a_boss_but_hits_it_hard():
    from boss import Boss
    room, p, _ = tu.stacked(99, 3, [])
    tu.give(p, 'gauntlet')
    tc.set_gauge(p, 99)
    boss = Boss(p.x + 260, tu.FLOOR, room, p)
    boss.stats = dict(boss.stats, speed=0.0, sight=0)
    boss.cooldown = 99.0
    game_world.add_object(boss, game_world.LAYER_ENEMY)
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    x0 = boss.x
    p.request_attack()
    tu.run_out_ultimate(limit=900)
    assert abs(boss.x - x0) < 40 and boss.hp < boss.max_hp


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
