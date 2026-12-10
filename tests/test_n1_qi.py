"""N1 (2026-12-11) N-00 새 기술 '검기 날리기'(qi) 규칙 테스트. 실행: python tests/test_n1_qi.py

사용자(12/11): "막 검기를 날린다거나 ... 최종보스 다운 포스가 없음." 지휘 쪽 제안: 2페이즈부터 진홍 검기가 바닥을 타고 달려온다,
점프·대시로 넘을 수 있다. 규칙:
- 검기에 닿으면 피해와 게이지 변화(qi_net)를 받는다.
- 검기 높이(qi_h)보다 높이 떠 있으면 맞지 않는다 (뛰어넘기).
- 1페이즈에는 나오지 않는다.
- 게이지를 더 깎는 것은 주인공 게이지가 drain_floor 이상일 때만 (E2 '게이지 처형 막기', 다른 패턴과 같다).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
from test_o3_origin import make, run  # noqa: E402

O = config.ORIGIN
T = config.TILE


def _setup(phase=2, gauge=60, gap=420):
    room, p, b = make(phase=phase, gauge=gauge)
    b.x = p.x + gap
    if not (2 * T < b.x < room.width - 2 * T):
        b.x = p.x - gap
    b.face_dir = 1 if p.x > b.x else -1
    run(5)
    return room, p, b


def _waves():
    import origin_hazards as hz
    return [o for layer in game_world.world for o in layer if isinstance(o, hz.QiWave)]


def test_qi_is_a_phase2_pattern_and_never_in_phase1():
    import origin
    assert origin.PATTERNS['qi']['phase'] == 2
    assert 'qi' not in origin.WEIGHTS[1]
    assert 'qi' in origin.WEIGHTS[2] and 'qi' in origin.WEIGHTS[3]
    room, p, b = _setup(phase=1)
    for seed in range(40):
        b.rng = random.Random(seed)
        b.history = []
        assert 'qi' not in b._options()


def test_qi_wave_hits_for_damage_and_gauge():
    room, p, b = _setup(phase=2, gauge=60)
    hp0, g0 = p.hp, p.gauge.value
    b.start_pattern('qi')
    hit = False
    for _ in range(180):
        run(1, p)
        if p.hp < hp0:
            hit = True
            break
    assert hit, '검기가 바닥에 선 주인공을 맞히지 않았다'
    assert hp0 - p.hp == O['qi_damage']
    assert p.gauge.value < g0                                   # 깎는 공격 (qi_net)
    assert abs((p.gauge.value - g0) - O['qi_net']) <= 1.0


def test_qi_wave_can_be_jumped_over():
    room, p, b = _setup(phase=2, gauge=60)
    floor_y = p.y
    hp0 = p.hp
    b.start_pattern('qi')
    seen = False
    for _ in range(200):
        p.y, p.vy, p.on_ground = floor_y + O['qi_h'] + 12, 0.0, False      # 검기 높이보다 조금 위에 떠 있다 (뛰어넘는 순간)
        run(1, p)
        if _waves():
            seen = True
    assert seen, '검기가 나오지 않았다'
    assert p.hp == hp0


def test_qi_respects_drain_floor():
    room, p, b = _setup(phase=2, gauge=O['drain_floor'] - 15)
    g0 = p.gauge.value
    b.start_pattern('qi')
    hp0 = p.hp
    for _ in range(180):
        run(1, p)
        if p.hp < hp0:
            break
    assert p.hp < hp0
    assert O['qi_net'] < config.LOSS_DAMAGED                    # 더 깎는 공격이지만
    assert abs((p.gauge.value - g0) - config.LOSS_DAMAGED) <= 1.0     # 게이지가 낮으면 보통 피해만큼만


def test_qi_telegraph_time_is_reported():
    room, p, b = _setup(phase=2)
    b.start_pattern('qi')
    assert 0.5 <= b._windup_time() < 2.0
    assert not _waves()                                         # 예고 동안은 검기가 없다
    run(int(O['qi_warn'] * b._wm() * 60) - 3, p)
    assert not _waves()


if __name__ == '__main__':
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('통과', name)
            n += 1
    print(f'{n}개 통과')
