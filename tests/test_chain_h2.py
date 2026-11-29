"""사슬 H2 (2026-11-29 사용자 요청). 창 없이: python tests/test_chain_h2.py

사용자의 말 (그대로):
> 사슬 차징 공격시 파이프 원형 공격이 나가는데 다른 공격이 나가도록 제작해라.
> 그리고 일반공격 1, 2타 범위를 조금더 늘리고, 뭔가 더 채찍처럼 나갈 수는 없나?

- 지상 차징 = 몸 둘레 원형 휘두르기(철파이프 원형 베기처럼 보였다)가 아니다. 사슬만 할 수 있는 공격(후보를 실제 창에서 찍어
  보고 하나를 골랐다, config.CHARGE_CHAIN_STYLE): 뒤의 적은 맞지 않고, 예전 원(반지름 230)보다 먼 앞의 적이 맞는다.
  한 적이 받는 피해 합은 예전 차징(CHARGE_CHAIN mult x2.0)을 넘지 않는다.
- 평타 1·2타 사거리 +20% (300 -> 360).
- 더 채찍처럼: 손에서 끝으로 파동이 전해지고(마디마다 시간차), 끝이 가장 늦게·가장 빠르게 펴지며 '딱'. 판정은 끝이 펴지는 순간
  선을 따라 (그 전에는 맞지 않는다). 펴진 뒤 살짝 더 뻗었다(overshoot) 되감긴다. 1타는 위에서, 2타는 아래에서 (서로 다른 궤적).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_charge_attack as ca  # noqa: E402
from test_chain_swing import setup, swing_once, lost  # noqa: E402

OLD_LASH_REACH = 300.0      # H2 전 1·2타 사거리
OLD_CHARGE_RADIUS = 230     # H2 전 차징 원 반지름


# ----- 지상 차징 -----
def _charge(gaps, style=None):
    if style:
        config.CHARGE_CHAIN_STYLE = style
    room, p = ca._world('chain', gauge=35)
    foes = [ca._enemy(room, p, g) for g in gaps]
    p.charge_cap = p.weapon._damage(config.CHARGE_CHAIN['mult'])          # 맞아서 게이지 구간이 오르기 전의 예전 차징 피해
    p.attack_held = True
    for i in range(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 92):
        if i == ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2:
            assert p.weapon.last_kind == 'charge'
            p.attack_held = False
        ca._run(1)
        p.gauge.value = 35.0                                              # 맞혀서 게이지 구간이 오르지 않게 (배율만 본다)
    return p, foes


def test_ground_charge_is_not_a_circle_swing_any_more():
    # H4 (11/29): 기본 차징은 양옆 펼침 'spread'(뒤도 맞는다, tests/test_chain_h4.py). H2의 serpent는 STYLE로 남아 이 규칙을 지킨다
    p, (front, far, back) = _charge([150, OLD_CHARGE_RADIUS + 200, -150], style='serpent')
    assert lost(front) > 0 and lost(far) > 0                              # 원보다 먼 앞의 적까지 (중장거리)
    assert lost(back) == 0                                                # 뒤는 맞지 않는다 (몸 둘레 원이 아니다)


def test_ground_charge_is_the_chosen_chain_move():
    # H2에서 고른 serpent는 H4(11/29 사용자 "양옆으로 사슬을 펼쳐서 ...")부터 기본값이 아니다 ('spread'). STYLE로 고르면 그대로 나간다
    import weapon
    config.CHARGE_CHAIN_STYLE = 'serpent'
    room, p = ca._world('chain', gauge=35)
    p.attack_held = True
    ca._run(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 4)
    found = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.ChainSerpent)]
    assert found, '지상 차징이 땅을 기는 사슬(ChainSerpent)이 아니다'


def test_ground_charge_damage_never_exceeds_the_old_charge():
    for style in ('serpent', 'harpoon', 'cross'):
        p, foes = _charge([140, 300, 460], style=style)
        cap = p.charge_cap + 0.5
        for e in foes:
            assert lost(e) <= cap, (style, lost(e), cap)
        assert lost(foes[0]) > 0, style
    config.CHARGE_CHAIN_STYLE = 'serpent'


def test_serpent_binds_then_squeezes_and_drags_the_line_closer():
    config.CHARGE_CHAIN_STYLE = 'serpent'
    room, p = ca._world('chain', gauge=35)
    a, b = ca._enemy(room, p, 200), ca._enemy(room, p, 420)
    x0 = (a.x - p.x, b.x - p.x)
    p.attack_held = True
    ca._run(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2)
    p.attack_held = False
    import weapon
    s = p.weapon.last_charge
    assert isinstance(s, weapon.ChainSerpent)
    seen_bound = False
    for _ in range(90):
        ca._run(1)
        if a in s.bound and b in s.bound and not s.squeezed:
            seen_bound = True                                             # 기어가며 묶고 -> 그 뒤에 조인다
    assert seen_bound and s.squeezed
    assert a.x - p.x < x0[0] and b.x - p.x < x0[1]                        # 조이며 주인공 쪽으로 끌려온다


def test_serpent_crawls_on_the_ground_and_misses_flyers_high_above():
    config.CHARGE_CHAIN_STYLE = 'serpent'
    room, p = ca._world('chain', gauge=35)
    low = ca._enemy(room, p, 260)
    high = ca._enemy(room, p, 330)
    high.y += 260                                                         # 땅에서 높이 떠 있는 적
    p.attack_held = True
    ca._run(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2)
    p.attack_held = False
    ca._run(90)
    assert lost(low) > 0 and lost(high) == 0


# ----- 평타 1·2타: 사거리 -----
def test_lash_reach_is_about_twenty_percent_longer():
    for i in (0, 1):
        r = config.CHAIN_SWING_REACH[i]
        assert OLD_LASH_REACH * 1.15 <= r <= OLD_LASH_REACH * 1.25, r


def test_lash_now_hits_an_enemy_just_beyond_the_old_reach():
    room, p, (e,) = setup([OLD_LASH_REACH + 85])
    swing_once(p)
    assert lost(e) > 0


# ----- 평타 1·2타: 채찍 -----
def test_lash_hits_only_when_the_tip_snaps_straight():
    room, p, (e,) = setup([200])
    assert p.request_attack()
    sw = p.weapon.swing
    crack = sw.crack_at[0]
    while sw.t / sw.total < crack - 0.04:
        tc.step(1)
        assert lost(e) == 0, sw.t / sw.total                              # 뻗는 동안(아직 휘어 있는 동안)은 맞지 않는다
    for _ in range(6):
        tc.step(1)
    assert lost(e) > 0                                                    # 끝이 펴지는 순간 선을 따라


def test_lash_wave_runs_from_hand_to_tip_and_the_tip_moves_fastest_at_the_crack():
    room, p, _ = setup([])
    assert p.request_attack()
    sw = p.weapon.swing
    crack = sw.crack_at[0]
    n = 60
    tips = [sw.lash_points(i / n)[-1] for i in range(n + 1)]
    speed = [math.hypot(tips[i + 1][0] - tips[i][0], tips[i + 1][1] - tips[i][1]) for i in range(n)]
    fastest = (speed.index(max(speed)) + 0.5) / n
    assert abs(fastest - crack) <= 0.08, (fastest, crack)                 # 끝이 가장 빠른 때 = '딱'
    # 마디마다 시간차: 손 쪽 마디가 먼저 조준선에 눕고 끝 마디가 가장 늦다
    assert sw.seg_fire(0.2) < sw.seg_fire(0.6) < sw.seg_fire(1.0) <= crack + 1e-6


def test_lash_overshoots_then_recoils():
    room, p, _ = setup([])
    assert p.request_attack()
    sw = p.weapon.swing
    ks = [i / 100 for i in range(101)]
    r = [sw.radius(k) for k in ks]
    peak = r.index(max(r))
    assert max(r) >= sw.reach * 1.03                                      # 펴진 뒤 살짝 더 뻗는다
    assert ks[peak] > sw.crack_at[0]
    assert r[-1] < sw.reach * 0.7                                         # 감겨 돌아온다


def test_first_and_second_lash_curl_on_opposite_sides():
    room, p, _ = setup([])
    s1 = swing_once(p)
    s2 = swing_once(p)

    def side_of(sw):
        hx, hy = sw.hand()
        k = sw.crack_at[0] * 0.5
        pts = sw.lash_points(k)
        a = math.radians(sw.aim)
        nx, ny = -math.sin(a), math.cos(a)                                # 조준선의 위쪽
        return sum((x - hx) * nx + (y - hy) * ny for x, y in pts[1:])
    assert side_of(s1) > 0 > side_of(s2)                                  # 1타는 위로 감긴 고리, 2타는 아래로


if __name__ == '__main__':
    import inspect
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and inspect.isfunction(fn):
            try:
                fn()
                print('ok  ', name)
            except Exception as ex:  # noqa: BLE001
                fails += 1
                print('FAIL', name, type(ex).__name__, ex)
    print('실패', fails)
    sys.exit(1 if fails else 0)
