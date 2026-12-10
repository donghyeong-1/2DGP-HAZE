"""W2 (2026-12-10) 원형의 검 기본 공격 사거리. 창 없이: python tests/test_w2_reach.py

사용자 (12/10) "기본 공격 범위 조금 더 길게 하자 너무 짧음".
고치기 전에 잰 값 (몸 가운데에서 앞으로, px): 검 끝 250 / 244 / 267, 실제로 닿는 끝 280 / 286 / 250.
1·2타는 판정이 반폭만큼 칼끝보다 멀리 닿고(허공을 맞힌다), 3타는 칼끝보다 덜 닿았다.
이제 REACH는 '칼끝 = 판정 끝'이다: 사거리 끝 바로 안의 적은 맞고, 바로 밖의 적은 맞지 않고, 적이 없을 때 허공 찌르기도 같은 거리까지 나간다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import effects  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402

OLD_EDGE = (280, 286, 250)        # 고치기 전에 실제로 닿던 끝
OLD_TIP = (250, 244, 267)         # 고치기 전 검 끝


def _setup(gap=None):
    room, p, foes = tu.stacked(50, 0, [gap] if gap else [])
    p.give_weapon('blades')
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    tc.step(5)
    return room, p, foes


def _strike_upto(p, i):
    """1타부터 i+1타까지 친다 (그 사이 기다림 없음). 마지막 타의 맞음 여부는 부르는 쪽이 본다."""
    w = p.weapon
    w.combo, w.combo_left = 0, 0.0
    for _ in range(i):
        w.cooldown = 0.0
        p.request_attack()
        effects.hit_stop_left = 0.0
    w.cooldown = 0.0


def _hit_at(i, edge):
    """적의 가까운 모서리가 몸 가운데에서 edge px 앞에 있을 때 i+1타가 맞는가."""
    room, p, (e,) = _setup(300)
    left, bottom, right, top = e.rect()
    e.x += (p.center[0] + edge) - left
    _strike_upto(p, i)
    hp = e.hp
    p.request_attack()
    return e.hp < hp


def test_reach_is_longer_than_before():
    import blades
    for i in range(3):
        assert blades.REACH[i] >= OLD_TIP[i] * 1.18, (i, blades.REACH[i])
        assert blades.REACH[i] >= OLD_EDGE[i] * 1.1, (i, blades.REACH[i])
    assert blades.REACH[2] >= max(blades.REACH[:2])          # 3타(부채꼴 쓸기)가 가장 길다


def test_enemy_at_the_edge_is_hit_and_just_beyond_is_not():
    import blades
    for i in range(3):
        assert _hit_at(i, blades.REACH[i] - 6), f'{i + 1}타: 사거리 끝 안쪽 적이 안 맞는다'
        assert not _hit_at(i, blades.REACH[i] + 8), f'{i + 1}타: 사거리 밖 적이 맞는다'


def test_whiff_reaches_the_same_distance():
    """적이 없을 때도 검 끝이 사거리 끝까지 나간다 (보이는 만큼 맞는다)."""
    import blades
    room, p, _ = _setup()
    w = p.weapon
    for i in range(3):
        cx, cy = p.center
        w.cooldown = 0.0
        if i == 0:
            w.combo, w.combo_left = 0, 0.0
        p.request_attack()
        far = 0.0
        for _ in range(30):
            effects.hit_stop_left = 0.0
            tc.step(1)
            for b in w.rig.blades:
                if not b.home:
                    far = max(far, b.tip()[0] - cx)
        assert abs(far - blades.REACH[i]) <= 12, (i + 1, round(far), blades.REACH[i])


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for name, fn in tests:
        fn()
        print('통과', name)
    print(f'모두 통과 ({len(tests)}개)')
