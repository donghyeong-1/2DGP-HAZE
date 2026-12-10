"""B1 (2026-12-11) 원형의 검 공중 평타는 조준한 쪽으로. 창 없이: python tests/test_b1_air.py

사용자 (12/11) "원형의 검 공중 공격시 항상 아래로만 공격하고": 공중 평타('검 비')가 마우스가 어디를 가리키든 몸 아래 상자만 쳤다.
- 공중 평타는 조준선을 따라 나간다 (위, 옆, 대각선). 판정은 누르는 순간 (지금 방식 그대로)
- 조준이 가파르게 아래(config.PLUNGE_AIM)면 지금처럼 내려찍기 (맞으면 튕겨 오름)
- 작은 떠오름(AIR_HOP)과 공중 적중 연결(mutations.on_air_hit: '체공')은 그대로 걸린다
- 강화 1·2단계도 공중에서 조준한 곳으로 나간다 (예전 공중 강화는 아래로 내리는 검 비)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402

LIFT = 240


def airborne(stages=0, gauge=50):
    room, p, _ = tu.stacked(gauge, stages, [])
    tu.give(p, 'blades')
    p.y += LIFT
    p.on_ground = False
    p.state = 'FALL'
    p.vy = 0.0
    return room, p


def foe(p, room, dx, dy):
    """플레이어 몸 가운데에서 (dx, dy)에 몸 가운데가 오는 움직이지 않는 적."""
    e = tc.freeze(tu.add_slum(p.x + dx, room, p))
    e.hp = e.max_hp = 10 ** 5
    cx, cy = e.center
    e.y += (p.center[1] + dy) - cy
    return e


def hurt(e):
    return e.max_hp - e.hp


def aim(p, dx, dy):
    p.mouse_x, p.mouse_y = p.x + dx, p.center[1] + dy


def test_aim_up_right_hits_up_right_not_below():
    room, p = airborne()
    up = foe(p, room, 210, 210)
    below = foe(p, room, 0, -LIFT + 20)
    aim(p, 300, 300)
    assert p.weapon.current_kind() == 'spin'
    p.weapon.try_attack()
    assert hurt(up) > 0, '오른쪽 위를 조준했는데 오른쪽 위 적이 안 맞았다'
    assert hurt(below) == 0, '오른쪽 위를 조준했는데 바로 아래 적이 맞았다'


def test_aim_up_hits_above_the_head():
    room, p = airborne()
    above = foe(p, room, 0, 280)
    aim(p, 0, 400)
    p.weapon.try_attack()
    assert hurt(above) > 0


def test_aim_sideways_reaches_like_a_thrown_line():
    room, p = airborne()
    side = foe(p, room, 360, 0)
    back = foe(p, room, -200, 0)
    aim(p, 400, 0)
    p.weapon.try_attack()
    assert hurt(side) > 0 and hurt(back) == 0


def test_damage_is_the_same_air_multiplier():
    import blades
    room, p = airborne()
    e = foe(p, room, 200, 0)
    aim(p, 400, 0)
    p.weapon.try_attack()
    assert abs(hurt(e) - p.weapon._damage(blades.RAIN['mult'])) < 1e-6


def test_steep_down_is_still_the_plunge_and_bounces():
    room, p = airborne()
    e = foe(p, room, 10, -LIFT + 30)
    p.mouse_x, p.mouse_y = p.x, p.y - 400
    assert p.weapon.current_kind() == 'plunge'
    p.weapon.try_attack()
    assert hurt(e) > 0 and p.vy == config.PLUNGE_BOUNCE


def test_air_hop_and_air_hit_link_still_work():
    import mutations
    room, p = airborne()
    mutations.give(p, 'air_hang')                                 # 공통 '체공': 공중에서 맞히면 잠깐 떨어지지 않는다
    e = foe(p, room, 250, 60)
    aim(p, 400, 100)
    p.vy = -200.0
    p.weapon.try_attack()
    assert hurt(e) > 0
    assert p.vy >= 0.0 and getattr(p, 'hang_left', 0.0) > 0, '공중 적중 연결(on_air_hit)이 안 걸렸다'
    room, p = airborne()
    aim(p, 400, 100)
    p.vy = -300.0
    p.weapon.try_attack()
    assert p.vy >= config.AIR_HOP                                 # 빗나가도 작은 떠오름


def test_walls_block_like_other_aimed_attacks():
    room, p = airborne()
    e = foe(p, room, 300, 0)
    import room as room_module
    col = int((p.x + 150) // config.TILE)
    for row in range(1, room.nrows - 2):
        line = room.rows[row]
        room.rows[row] = line[:col] + room_module.SOLID + line[col + 1:]
    aim(p, 400, 0)
    p.weapon.try_attack()
    assert hurt(e) == 0


def test_enhanced_air_goes_where_you_aim():
    for stages, gauge in ((1, 65), (2, 90)):
        room, p = airborne(stages, gauge)
        up = foe(p, room, 220, 200)
        below = foe(p, room, 0, -LIFT + 20)
        aim(p, 300, 280)
        p.weapon.try_attack()
        hold = up.y
        for _ in range(60):                       # 2단계 폭풍은 0.6초 머문다: 그동안 위의 적이 떨어져 아래 적 곁으로 가지 않게
            up.y, up.vy = hold, 0.0
            effects.hit_stop_left = 0.0
            tc.step(1)
        assert hurt(up) > 0, stages
        assert hurt(below) == 0, stages


# ----- B1-fix (12/11 지휘 쪽 B1_air.png '오른쪽': 줄기는 가늘게 지나가는데 160px 아래 바닥의 적이 맞았다) -----
def test_band_is_narrow_and_long_so_what_you_see_is_what_hits():
    import blades
    assert blades.RAIN['half'] <= 95 and blades.RAIN['length'] >= 520
    room, p = airborne()
    far = foe(p, room, blades.RAIN['length'] - 60, 0)              # 조준선 끝 가까이: 맞는다
    low = foe(p, room, 220, -160)                                  # 조준선 160px 아래 (예전 반폭 120이면 맞았다)
    aim(p, 400, 0)
    p.weapon.try_attack()
    assert hurt(far) > 0, '조준선 끝의 적이 안 맞았다'
    assert hurt(low) == 0, '조준선에서 160px 아래 적이 맞았다 (그림이 닿지 않는 곳)'


def test_drawn_lanes_cover_the_band_width():
    import blades
    import blades_fx
    seen = []
    real = blades_fx.slash
    blades_fx.slash = lambda x0, y0, x1, y1, name='b1-slash', delay=0.0: seen.append((x0, y0, x1, y1, name))
    try:
        room, p = airborne()
        aim(p, 300, 300)
        cx, cy = p.center
        p.weapon.try_attack()
    finally:
        blades_fx.slash = real
    shots = [s for s in seen if s[4] == 'b1-shot']
    assert len(shots) == 6, seen                                   # 여섯 자루 = 여섯 줄기
    half = blades.RAIN['half']
    ax = ay = 2 ** -0.5
    offs = sorted((x0 - cx) * -ay + (y0 - cy) * ax for x0, y0, x1, y1, _ in shots)
    assert offs[0] <= -half * 0.75 and offs[-1] >= half * 0.75, offs   # 띠 양 가장자리까지 줄기가 덮는다
    assert all(abs(o) <= half for o in offs), offs
    for x0, y0, x1, y1, _ in shots:                                # 줄기 길이 = 판정 길이, 방향 = 조준
        assert abs(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 - blades.RAIN['length']) < 1.0
        assert abs((x1 - x0) - (y1 - y0)) < 1.0


if __name__ == '__main__':
    import inspect
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and inspect.isfunction(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print('ok  ', name)
        except Exception as ex:                                   # noqa: BLE001
            failed += 1
            print('FAIL', name, '-', type(ex).__name__, ex)
    print(f'{len(tests) - failed}/{len(tests)} 통과')
    sys.exit(1 if failed else 0)
