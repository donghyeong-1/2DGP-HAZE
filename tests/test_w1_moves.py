"""W1 (2026-12-10) 원형의 검: 철파이프가 가진 칸을 모두 채우는가. 창 없이: python tests/test_w1_moves.py

- 평타 3연타(찌르기 -> 엇갈려 베기 -> 부채꼴 쓸기)가 철파이프보다 멀리(중거리) 닿고, 3타가 가장 세다
- 강화 1·2단계, 지상 차징(꿰뚫고 돌아오며 한 번 더), 공중 평타(검 비), 내려찍기(튕겨 오름), 점프 차징 착지, 대시 평타,
  대시 처형(진홍), 교체기 '검 날리기', 격발 이름, 궁극기(다른 궁극기와 같은 피해 합, 보스 상한)
- 검 여섯은 공격 뒤 모두 제자리로 돌아오고, 무기를 바꾸거나 방을 옮기면 곧장 제자리
- 몸은 맨손 자세(hero6_punch)와 건틀릿 이동 그림을 쓰고, 철파이프를 든 휘두르기 그림은 나오지 않는다
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import weapon  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402

FLOOR = tu.FLOOR


def world(gaps, gauge=50, wid='blades', player_x=1100.0):
    room, p, foes = tu.stacked(gauge, 0, gaps, player_x=player_x)
    p.give_weapon(wid)
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    return room, p, foes


def dealt(foes):
    return [round(e.max_hp - e.hp, 2) for e in foes]


def settle(frames=60):
    for _ in range(frames):
        effects.hit_stop_left = 0.0
        tc.step(1)


def all_home(p):
    return all(b.home for b in p.weapon.rig.blades)


def test_registered_everywhere_like_the_other_weapons():
    import blades
    import combo
    import mutations
    import player
    blades.register_late()
    for table in (weapon.WEAPONS, weapon.ULTIMATES, weapon.ULT_NAMES, weapon.ULT_COLORS, weapon.ULT_DEEP, combo.COLORS, combo.NAMES,
                  combo.STRIKE_NAMES, combo._STRIKES, mutations.WEAPON_NAMES, player.WEAPON_SKIN):
        assert 'blades' in table
    assert weapon.ult_name('blades') == '진홍 심판'
    import meta
    assert 'blades' not in meta.ALL_WEAPONS                               # 판 안 진열대·보상·보관인에는 나오지 않는다


def test_hud_and_cards_have_everything_the_blades_need():
    """무기 이름으로 그림 이름을 만드는 곳(무기 칸 HUD 세 모양·아이콘)에 원형의 검 그림이 있고, 형태 카드는 내놓지 않는다
    (형태가 없다. 예전에는 들고 있는 무기면 모두 내놓아 형태 표에 없는 무기에서 창이 멈췄다)."""
    import forms
    root = os.path.join(HERE, '..', 'assets', 'ui')
    for name in ('icon_w_blades', 'um_wp_row_slot_blades', 'um_wp_d_slot_blades', 'um_wpx_slot_blades', 'rack_blades'):
        assert os.path.exists(os.path.join(root, name + '.png')), name
    room, p, _ = world([])
    assert 'blades' not in forms.offer(p) and 'blades' not in forms.FORMS


def test_basic_three_hits_reach_mid_range_and_the_third_is_strongest():
    room, p, (near, far) = world([140, 235])
    hits = []
    for k in range(3):
        before = dealt([near, far])
        assert p.request_attack()
        settle(3)
        hits.append([a - b for a, b in zip(dealt([near, far]), before)])
        settle(int(config.PIPE_COOLDOWN[k] * 60) + 2)
    assert all(h[1] > 0 for h in hits), hits                              # 235px 앞의 적까지 닿는다 (철파이프 150px)
    assert hits[2][0] > hits[0][0] * 1.3, hits                            # 3타 부채꼴 쓸기가 가장 세다
    settle(60)
    assert all_home(p)


def test_pipe_does_not_reach_where_the_blades_do():
    room, p, (far,) = world([235], wid='pipe')
    p.request_attack()
    settle(3)
    assert dealt([far]) == [0]


def test_first_hit_is_a_narrow_thrust_and_misses_above():
    room, p, (e,) = world([200])
    e.y += 200                                                            # 조준선(수평)보다 한참 위
    p.request_attack()
    settle(3)
    assert dealt([e]) == [0]


def test_enhanced_levels_converge_and_the_second_is_stronger():
    """B1: 1단계 '모여 터지기'(0.13초에 한 방), 2단계 '검 폭풍'(0.6초 동안 다섯 번). 끝난 뒤에 잰다."""
    out = []
    for stages, gauge in ((1, 65), (2, 90)):
        room, p, (e,) = tu.stacked(gauge, stages, [200])
        tu.give(p, 'blades')
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        p.request_attack()
        settle(90)
        out.append(e.max_hp - e.hp)
        assert p.gauge.enhance_level == 0
    assert out[0] > 0 and out[1] > out[0] * 1.3, out


def test_ground_charge_pierces_a_long_line_and_cuts_again_on_return():
    room, p, (a, b) = world([200, 520])
    w = p.weapon
    w.charge_attack()
    settle(2)
    first = dealt([a, b])
    assert all(x > 0 for x in first), first                                # 일렬로 520px까지 꿰뚫는다
    settle(40)
    second = dealt([a, b])
    assert all(y > x for x, y in zip(first, second)), (first, second)      # 돌아오며 한 번 더


def test_air_attack_rains_blades_below():
    """B1 (12/11 사용자 \"공중 공격시 항상 아래로만 공격\"): 공중 평타는 조준한 쪽으로 쏜다. 적 쪽으로 비스듬히 아래를 겨누면 맞는다
    (오른쪽 수평을 겨누면 아래 적은 맞지 않는다: tests/test_b1_air.py)."""
    room, p, (e,) = world([280])
    p.y += 160                                                             # 적보다 위 (가파른 아래는 내려찍기)
    p.on_ground = False
    p.state = 'FALL'
    p.vy = 0.0
    ex, ey = e.center
    p.mouse_x, p.mouse_y = ex, ey
    assert p.weapon.current_kind() == 'spin'
    p.weapon.try_attack()
    assert dealt([e])[0] > 0


def test_plunge_hits_below_and_bounces():
    room, p, (e,) = world([10])
    p.y += 240
    p.on_ground = False
    p.state = 'FALL'
    p.mouse_x, p.mouse_y = p.x, p.y - 400
    assert p.weapon.current_kind() == 'plunge'
    p.weapon.try_attack()
    assert dealt([e])[0] > 0 and p.vy == config.PLUNGE_BOUNCE


def test_jump_charge_lands_and_plants_six_blades():
    room, p, (e,) = world([150])
    w = p.weapon
    hit = w.charge_land(p.x, p.y)
    assert hit == [e] and dealt([e])[0] > 0
    settle(4)
    assert sum(1 for b in w.rig.blades if b.stuck is not None) >= 3          # 착지 둘레 땅에 꽂혀 있다
    settle(90)
    assert all_home(p)


def test_dash_attack_cuts_along_the_path_with_blades_ahead():
    room, p, (e,) = world([200])
    w = p.weapon
    p.last_dash_path = (p.x, p.center[1], p.x + 360, p.center[1])
    p.dash_window = 0.2
    assert w.current_kind() == 'dash'
    w.try_attack()
    assert dealt([e])[0] > 0
    assert not all_home(p)                                                 # 검이 길을 훑는다
    assert p.swing_anim != 'n09_dashcut'                                   # 철파이프 돌진 베기 그림을 쓰지 않는다


def test_dash_execution_is_crimson_blades():
    import blades
    room, p, (e,) = world([200])
    ex = p.weapon.dash_execution(e)
    assert isinstance(ex, blades.BladesExecution) and ex.color == blades.COLOR


def test_swap_strike_throws_the_blades_at_the_nearest_enemy():
    import combo
    room, p, (e,) = world([400])
    i = next(i for i, w in enumerate(p.weapons) if w is not None and w.weapon_id == 'blades')
    p.swap_weapon(1 - i)                                                   # 다른 칸(철파이프)을 들었다가
    p.swap_cool = 0.0
    assert p.swap_weapon(i, strike=True)                                   # 원형의 검으로 바꾸며 교체기
    assert p.weapon.weapon_id == 'blades'
    assert dealt([e])[0] > 0
    assert combo.STRIKE_NAMES['blades'] == '검 날리기'


def test_ultimate_deals_the_same_total_and_respects_the_boss_cap():
    room, p, (e,), u = tu.cast('blades', [300])
    tu.run_out_ultimate()
    tc.step(20)
    total = e.max_hp - e.hp
    room2, p2, (e2,), u2 = tu.cast('pipe', [300])
    tu.run_out_ultimate()
    tc.step(20)
    assert round(total, 3) == round(e2.max_hp - e2.hp, 3) and total > 0
    assert u.nova_count >= 2


def test_ultimate_draws_before_it_starts():
    """12/10 사용자 "궁극기 사용시 게임이 꺼진다": 시전 정지 동안(_start 전) draw가 불려도 죽지 않는다."""
    from test_b1_ladder import no_window           # B1: 궁극기가 첫 장면부터 하늘의 검을 그린다 (창 없이 그리기만 돌려 본다)
    with no_window():
        room, p, (e,), u = tu.cast('blades', [300])
        u.draw()                                   # 시전 직후, 아직 한 걸음도 안 간 때
        for _ in range(12):
            tc.step(1)
            for o in tu.ultimates():
                o.draw()


def test_ultimate_boss_cap():
    from boss import Boss
    room, p, _ = tu.stacked(99, 3, [])
    tu.give(p, 'blades')
    tc.set_gauge(p, 99)
    boss = Boss(p.x + 250, FLOOR, room, p)
    boss.stats = dict(boss.stats, speed=0.0, sight=0)
    boss.cooldown = 99.0
    game_world.add_object(boss, game_world.LAYER_ENEMY)
    p.attack_bonus = 50.0
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    p.request_attack()
    tu.run_out_ultimate()
    tc.step(20)
    d = boss.max_hp - boss.hp
    assert boss.alive and 0 < d <= boss.max_hp * config.ULT_BOSS_CAP + 1e-6, d


def test_blades_snap_home_when_put_away_or_changing_rooms():
    room, p, (e,) = world([200])
    w = p.weapon
    w.charge_attack()
    settle(3)
    assert not all_home(p)
    w.on_room_change()
    assert all_home(p) and w.followup is None
    w.charge_attack()
    settle(3)
    w.on_put_away()
    assert all_home(p)


def test_body_uses_empty_hand_poses_not_the_pipe_swing():
    room, p, (e,) = world([200])
    for _ in range(3):
        p.request_attack()
        for _ in range(8):
            settle(1)
            name, n = p._body_frame()
            assert 'swing' not in name and 'pipe' not in name, name
        settle(30)
    p.state = 'IDLE'
    p.punch_left = 0.0
    assert p._body_frame()[0].startswith('n09_gauntlet') or p._body_frame()[0] == 'n09_idle'


def test_blades_fan_behind_the_body_and_never_cover_it():
    """떠 있는 검은 모두 가슴 높이보다 위·옆 (등 뒤 부채꼴). 몸 상자(42x108) 가운데 아래로 내려오지 않는다."""
    room, p, _ = world([])
    rig = p.weapon.rig
    for t in range(0, 300, 7):
        rig.time = t * 0.05
        for i in range(6):
            x, y = rig.slot(i)
            assert y >= p.y + config.PLAYER_HB_H * 0.5, (i, y - p.y)
            assert abs(x - p.x) <= 100


def test_moves_do_not_crash_through_a_long_fight():
    """봇처럼 오래 쳐도 멈추지 않는다 (모든 칸을 섞어서)."""
    import random
    rng = random.Random(3)
    room, p, foes = world([150, 260, 420], gauge=60)
    for f in range(900):
        r = rng.random()
        if r < 0.05:
            p.weapon.charge_attack() if p.weapon.ready else None
        elif r < 0.25:
            p.request_attack()
        p.mouse_x = p.x + rng.choice((-400, 400))
        p.mouse_y = p.center[1] + rng.choice((0, 0, 200, -200))
        settle(1)
    assert sum(dealt(foes)) > 0


if __name__ == '__main__':
    import inspect
    names = [n for n, f in list(globals().items()) if n.startswith('test_') and inspect.isfunction(f)]
    for n in names:
        globals()[n]()
        print('통과', n)
    print(len(names), '개 통과')
