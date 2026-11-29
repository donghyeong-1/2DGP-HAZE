"""사슬 Y2 (2026-11-29 사용자 세 번째 요청). 창 없이: python tests/test_chain_y2.py

사용자의 말 (그대로):
> 사슬의 공격을 크게 원으로 휘두르는 것이 아니라 앞으로 채찍처럼 공격하도록 수정 하고 3타만 원으로 하자.
> 그리고 각 무기 별로 찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경하자.
> 사슬 궁극기 사용시 사슬들에게도 쌍권총 궁극기처럼 광원효과를 주자. 사슬들의 위치가 잘 안보이고 화려하지 않음.

- 평타 1·2타 = 앞으로 뻗는 채찍: 조준 방향으로 쭉 뻗었다가 끝이 '딱' 튕기고(1타 한 번, 2타 두 번) 되감긴다. 큰 호·원 궤적이 없다.
  판정은 뻗는 선을 따라서만(조준선에서 크게 벗어난 적·뒤의 적은 맞지 않는다). 사거리는 X2와 같은 중장거리.
- 점프 평타도 채찍(공중에서 조준 쪽으로). '3타만 원'이라서 (지휘 쪽 해석).
- 3타만 원(회오리 한 바퀴 반)으로 남는다.
- 궁극기: 사슬 하나하나(난사 갈래·큰 사슬·양손 해방·회오리 고리·끌어당기는 줄)에 빛 = 빛나는 심지 + 바깥 번짐 + 끝의 밝은 점,
  날아가는 갈래는 끝이 지나온 자리에 꼬리 빛.
- 찍기(공중 차징) 착지 = 사슬이 땅에 박혀 사방으로 갈라지는 균열 사슬(ChainQuake), 맞은 적은 땅에서 솟은 사슬에 묶인다.
- 대시 3타(표식 셋 = 처형) = 사슬이 적을 휘감아 조이는 마무리(ChainExecution). 피해 규칙은 다른 무기의 처형과 같다.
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
from test_chain_swing import setup, swing_once, lost  # noqa: E402


def effects_of(name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


# ----- 평타 1·2타: 앞으로 뻗는 채찍 -----
def test_first_two_hits_are_forward_lashes_and_only_the_third_is_a_circle():
    room, p, _ = setup([])
    s1, s2, s3 = swing_once(p), swing_once(p), swing_once(p)
    for s in (s1, s2):
        assert s.kind == 'lash'
        assert abs(s.sweep) <= 40                                        # 큰 호가 없다 (X2: 100도·220도)
        assert s.reach >= config.PIPE_REACH * 1.8                        # 중장거리 그대로
    assert s1.start > 0 > s2.start                                       # 1타 위 -> 앞, 2타 아래 -> 앞 (서로 다르다)
    assert s3.step == 3 and abs(s3.sweep) >= 500                         # 3타만 원


def test_lash_cracks_at_the_tip_once_then_twice():
    room, p, _ = setup([])
    s1, s2 = swing_once(p), swing_once(p)
    assert s1.cracks == 1 and s2.cracks == 2                             # 끝에서 '딱' (2타는 두 번 튕긴다)


def test_lash_hits_straight_ahead_at_mid_range():
    room, p, (e,) = setup([config.CHAIN_SWING_REACH[0] - 30])
    swing_once(p)
    assert lost(e) > 0


def test_lash_does_not_sweep_over_an_enemy_far_off_the_aim_line():
    room, p, (e,) = setup([200])
    p.mouse_x, p.mouse_y = p.x + 300, p.center[1] + 360                  # 위로 50도쯤 겨눈다: 땅의 적은 조준선에서 멀다
    swing_once(p)
    p.mouse_x, p.mouse_y = p.x + 300, p.center[1] + 360
    swing_once(p)
    assert lost(e) == 0                                                  # X2의 큰 호(1타 100도, 2타 220도)는 쓸고 지나갔다


def test_lash_does_not_hit_behind():
    room, p, (e,) = setup([-150])
    swing_once(p)
    swing_once(p)
    assert lost(e) == 0                                                  # X2 2타는 머리 뒤에서 넘겨 쳤다


def test_lash_hit_box_follows_the_extending_line():
    room, p, _ = setup([])
    assert p.request_attack()
    sw = p.weapon.swing
    lengths = []
    for _ in range(int(sw.total * 60) + 2):
        lengths.append(sw.radius(min(1.0, sw.t / sw.total)))
        tc.step(1)
    assert lengths[0] < sw.reach * 0.6 and max(lengths) >= sw.reach * 0.99   # 손에서 뻗어 나가 끝까지
    assert lengths[-1] < sw.reach * 0.7                                  # 되감긴다


def test_air_attack_is_a_lash_too():
    room, p, (e,) = setup([220])
    p.on_ground = False
    p.state = 'JUMP'
    p.y += 30
    e.y = p.y
    assert p.request_attack()
    sw = p.weapon.swing
    assert sw.kind == 'lash' and abs(sw.sweep) <= 40
    tc.step(30)
    assert lost(e) > 0


# ----- 궁극기: 사슬마다 빛 -----
def ult(p):
    for _ in range(3):
        p.request_enhance()
    assert p.request_attack()
    import weapon
    found = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.ChainUlt)]
    assert found, '궁극기가 나가지 않았다'
    return found[0]


def test_ultimate_chains_each_carry_light_and_a_tail():
    import weapon
    room, p, foes = setup([260, -300], gauge=90)
    u = ult(p)
    seen_spokes = seen_cross = 0
    tails = 0
    for _ in range(40):
        tc.step(1)
        for s in u.spokes:
            assert isinstance(s, weapon.LitChain) and s.light                # 갈래마다 빛 (심지 + 번짐 + 끝 점)
            seen_spokes += 1
            tails = max(tails, len(s.tail))
        for c in u.crosses:
            assert isinstance(c, weapon.LitChain) and c.light
            seen_cross += 1
        if u.stage == 'bind':
            break
    assert seen_spokes > 0 and seen_cross > 0
    assert tails >= 3                                                    # 날아가는 동안 끝이 지나온 자리 (꼬리 빛)
    assert u.dim is not None                                             # 쌍권총처럼 배경을 어둡게 깔아 빛이 돋보이게


def test_light_points_lie_on_the_chain():
    import weapon
    pts = [(0.0, 0.0), (100.0, 0.0), (200.0, 50.0)]
    core, halo, tip = weapon.chain_light_spots(pts)
    assert len(core) >= 10 and len(halo) >= 3
    assert tip == (200.0, 50.0)
    for x, y in core + halo:                                             # 모두 사슬 줄 위
        d = min(abs(y) if 0 <= x <= 100 else 1e9,
                abs((y - 0) - (x - 100) * 0.5) / math.hypot(1, 0.5) if 100 <= x <= 200 else 1e9)
        assert d < 1.0


# ----- 찍기 (공중 차징) -----
def plunge(p):
    p.on_ground = False
    p.state = 'JUMP'
    p.y += 120
    p.weapon.charge_plunge()
    for _ in range(90):
        tc.step(1)
        if p.charge_dive is None and p.on_ground:
            break


def test_chain_plunge_lands_as_ground_cracking_chains():
    room, p, (a, b, far) = setup([140, -160, 900])
    plunge(p)
    quakes = effects_of('ChainQuake')
    assert quakes, '사슬 찍기 착지가 균열 사슬이 아니다'
    q = quakes[0]
    assert len(q.cracks) >= 6                                            # 사방으로 갈라지는 사슬
    left = [c for c in q.cracks if c.dx < 0]
    right = [c for c in q.cracks if c.dx > 0]
    assert left and right
    assert lost(a) > 0 and lost(b) > 0 and lost(far) == 0
    assert a in q.bound and b in q.bound                                 # 땅에서 솟은 사슬에 묶인다


def test_other_weapons_keep_their_own_plunge():
    room, p, (a,) = setup([140])
    p.give_weapon('pipe')
    plunge(p)
    assert not effects_of('ChainQuake')


# ----- 대시 3타 (표식 처형) -----
def dash_hit_marked(weapon_id):
    room, p, (e,) = setup([200])
    if weapon_id != 'chain':
        p.give_weapon(weapon_id)
    e.dash_marks = 2
    e.dash_mark_left = 5.0
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    p.request_dash()
    tc.step(2)
    assert p.request_attack()
    for _ in range(60):
        tc.step(1)
    return p, e


def test_chain_dash_third_mark_wraps_and_squeezes():
    import weapon
    p, e = dash_hit_marked('chain')
    seen = getattr(p.weapon, 'last_execution', None)
    assert isinstance(seen, weapon.ChainExecution)
    assert isinstance(seen, weapon.DashExecution)                        # 피해 규칙은 처형 그대로
    assert seen.coils >= 3 and seen.squeezed                             # 감고 -> 조인다
    assert lost(e) >= config.DASH_EXEC_DAMAGE * 0.8


def test_pipe_dash_third_mark_is_not_the_chain_squeeze():
    import weapon
    p, e = dash_hit_marked('pipe')
    seen = getattr(p.weapon, 'last_execution', None)
    assert seen is None or not isinstance(seen, weapon.ChainExecution)


if __name__ == '__main__':
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                print('통과', name)
            except Exception as ex:  # noqa: BLE001
                fails += 1
                print('실패', name, type(ex).__name__, ex)
    print('실패', fails) if fails else print('모두 통과')
    sys.exit(1 if fails else 0)
