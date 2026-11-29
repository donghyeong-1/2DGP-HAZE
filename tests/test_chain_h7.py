"""사슬 H7 (2026-11-29 사용자 요청). 창 없이: python tests/test_chain_h7.py

사용자의 말 (그대로):
> 사슬 차징 시 땅으로 사슬날리지 말고 공중으로 날려

- 지상 차징 spread(H4)의 흐름(양옆 -> 끌어옴 -> 속박 -> 회오리)은 그대로, 사슬이 날아가는 길만 땅 대신 공중:
  주인공 손(가슴 높이)에서 양옆으로 사슬이 공중을 가르며 뻗는다(살짝 위로 휘는 길, 끝 갈고리가 앞장선다).
- 판정은 사슬 선 둘레 일정 두께: 공중에 뜬 적·나는 적도 걸리고, 땅의 적(작은 쥐까지)도 몸 높이에 걸린다.
- 벽·천장(공중의 단단한 칸 포함)에서 멈춘다. 걸리면 끌어옴 -> 속박 -> 3타 회오리가 이어진다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_charge_attack as ca  # noqa: E402
from test_chain_swing import lost  # noqa: E402
from test_chain_h4 import _world, _fire, _watch  # noqa: E402


def _pinned(room, p, dx, lift):
    """발이 땅에서 lift px 위에 뜬 적 (떨어지지 않게 매 프레임 붙잡는다)."""
    e = ca._enemy(room, p, dx)
    e.y = p.y + lift
    e.vy = 0.0
    return e


def _run_pinned(n, pins):
    for _ in range(n):
        for e, y in pins:
            if e.state != 'HIT':                                          # 걸리기 전까지만 붙잡는다 (걸린 뒤는 사슬이 다룬다)
                e.y, e.vy = y, 0.0
        ca._run(1)


def test_chain_flies_at_chest_height_not_along_the_floor():
    room, p = _world()
    hand_y = p.center[1] + 8
    s = _fire(p)
    floor = s.floor
    seen = 0
    for _ in range(14):
        ca._run(1)
        if s.stage != 'spread':
            break
        for arm in s.arms:
            pts = arm.points()
            if arm.head < 80:
                continue
            seen += 1
            for (x, y) in pts[1:]:
                assert y > floor + 40, (arm.side, x, y, floor)           # 땅을 기지 않는다 (H4는 바닥선 12px 위)
                assert y < hand_y + 70, (arm.side, x, y, hand_y)          # 가슴 높이에서 살짝 위로 휠 뿐
            hx, hy = pts[-1]
            assert abs(hy - hand_y) < 50, (hy, hand_y)                    # 끝(갈고리)도 가슴 높이 근처
    assert seen >= 4


def test_flyers_and_ground_enemies_at_body_height_are_caught():
    import enemy_kinds
    room, p = _world()
    floor = p.y
    flyer = _pinned(room, p, 320, 110)                                    # 발이 땅에서 110px 위 (H4는 90 넘게 뜬 적을 못 물었다)
    drone = tc.freeze(enemy_kinds.make('drone', p.x - 300, floor + 90, room, p))   # 떠다니는 드론, 가슴 높이
    game_world.add_object(drone, game_world.LAYER_ENEMY)
    drone.hp = drone.max_hp = 10 ** 5
    drone.y = floor + 90
    rat = tc.freeze(tc.add_enemy('rat', p.x - 180, room, p))             # 작은 땅의 적도 몸 높이에 걸린다
    rat.hp = rat.max_hp = 10 ** 5
    pins = [(flyer, floor + 110), (drone, floor + 90)]
    p.attack_held = True
    for _ in range(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2):
        _run_pinned(1, pins)
        if p.weapon.last_kind == 'charge':
            break
    p.attack_held = False
    s = p.weapon.last_charge
    _run_pinned(20, pins)
    assert s.has(flyer), '공중에 뜬 적이 걸리지 않았다'
    assert s.has(drone), '떠다니는 드론이 걸리지 않았다'
    assert s.has(rat), '땅의 작은 적이 걸리지 않았다'
    assert lost(flyer) > 0 and lost(drone) > 0 and lost(rat) > 0
    assert drone.FLOATS


def test_far_above_and_out_of_reach_are_missed():
    room, p = _world()
    far = ca._enemy(room, p, -640)                                        # 사거리(560) 밖
    sky = _pinned(room, p, 300, 300)                                      # 머리 훨씬 위
    pins = [(sky, p.y + 300)]
    p.attack_held = True
    for _ in range(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 122):
        _run_pinned(1, pins)
        if p.weapon.last_kind == 'charge':
            p.attack_held = False
    assert lost(far) == 0 and lost(sky) == 0


def test_stops_at_a_block_in_the_air_and_at_walls():
    """가슴 높이 공중의 단단한 칸(땅의 사슬은 그 밑을 지나갔다)과 턱에서 멈추고, 점이 단단한 칸 속에 들어가지 않는다."""
    room, p = _world()
    col, row = room.col_of(p.x + 260), room.row_of(p.y + 80)
    room.extra_solids[(col, row)] = None
    block_left = col * config.TILE
    s = _fire(p)
    for _ in range(40):
        ca._run(1)
        for arm in s.arms:
            for (x, y) in arm.points()[1:]:
                assert room.tile_at_world(x, y) != '#', (arm.side, x, y)
        if s.stage != 'spread':
            break
    right, left = s.arms[1], s.arms[0]
    assert right.x0 + right.head_max <= block_left + 1, (right.x0, right.head_max, block_left)
    assert right.head_max > 150
    assert left.head_max > 480                                            # 왼쪽은 막힘 없이 끝까지

    room2, q = _world(px=1200.0)                                          # 오른쪽 1380의 턱 (두 칸, 가슴 높이를 막는다)
    s2 = _fire(q)
    ca._run(40)
    assert s2.arms[1].x0 + s2.arms[1].head_max <= 1380 + 1


def test_air_catch_still_pulls_binds_and_whirls():
    room, p = _world()
    flyer = _pinned(room, p, 360, 110)
    pins = [(flyer, p.y + 110)]
    p.attack_held = True
    for _ in range(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2):
        _run_pinned(1, pins)
        if p.weapon.last_kind == 'charge':
            break
    p.attack_held = False
    s = p.weapon.last_charge
    d0 = abs(flyer.x - p.x)
    stages = []
    for _ in range(60):
        _run_pinned(1, pins)
        if s.stage not in stages:
            stages.append(s.stage)
        if s.stage == 'pull':
            arm = s.arms[1]
            tx, ty = arm.points()[-1]
            left, bottom, right_, top = flyer.rect()
            assert left - 20 <= tx <= right_ + 20 and bottom - 20 <= ty <= top + 20, '끌어올 때 사슬 끝이 걸린 적에 붙어 있지 않다'
        if s.over:
            break
    assert 'pull' in stages and 'bind' in stages, stages
    assert abs(flyer.x - p.x) < d0 - 200
    assert _watch(p, 60) is not None or p.weapon.last_snap is not None   # 회오리 (+ 끝 조임)로 이어진다


def test_ground_path_is_still_selectable():
    """H4의 땅 길은 CHARGE_SPREAD['path'] = 'ground'로 그대로 고를 수 있다."""
    import weapon
    old = config.CHARGE_SPREAD.get('path')
    config.CHARGE_SPREAD['path'] = 'ground'
    try:
        room, p = _world()
        s = _fire(p)
        assert all(isinstance(a, weapon.ChainSpreadArm) for a in s.arms)
    finally:
        config.CHARGE_SPREAD['path'] = old
    assert config.CHARGE_SPREAD['path'] == 'air'


if __name__ == '__main__':
    import inspect
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and inspect.isfunction(fn):
            try:
                fn()
                print('ok  ', name)
            except Exception as ex:                                       # noqa: BLE001
                fails += 1
                print('FAIL', name, type(ex).__name__, ex)
    print('fail', fails)
    sys.exit(1 if fails else 0)
