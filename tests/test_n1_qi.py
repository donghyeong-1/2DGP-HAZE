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


def test_qi_wave_is_big_but_one_jump_clears_it_with_room():
    """N1-fix (12/11 지휘 쪽): '주인공 허리 높이의 반달 하나'는 약하다 -> 판정을 키우되 한 번 점프로 여유 있게 넘는다.
    여유 = 한 번 점프에서 발이 qi_h 위에 있는 시간이 검기가 주인공을 지나는 시간의 세 배 이상."""
    import math
    assert O['qi_h'] >= 0.6 * config.PLAYER_HB_H, O['qi_h']          # 주인공 키의 3/5 이상 (전 54 = 1/2)
    assert O['qi_w'] >= 52, O['qi_w']
    apex = config.JUMP_SPEED ** 2 / (2 * config.GRAVITY)
    assert O['qi_h'] <= apex * 0.45, (O['qi_h'], apex)                 # 꼭대기의 절반보다 낮다
    above = 2 * math.sqrt(2 * (apex - O['qi_h']) / config.GRAVITY)
    cross = (O['qi_w'] + config.PLAYER_HB_W) / O['qi_speed']
    assert above >= 3 * cross, (above, cross)


def test_qi_wave_hits_a_low_hover_inside_its_height():
    room, p, b = _setup(phase=2, gauge=60)
    floor_y = p.y
    hp0 = p.hp
    b.start_pattern('qi')
    for _ in range(200):
        p.y, p.vy, p.on_ground = floor_y + O['qi_h'] - 10, 0.0, False      # 판정 높이 안 (낮게 뜬 것)
        run(1, p)
        if p.hp < hp0:
            break
    assert p.hp < hp0, '판정 높이 안에 떠 있는데 맞지 않았다'


def test_qi_phase3_sends_two_waves_and_one_high_hover_clears_both():
    """3페이즈: 같은 쪽으로 검기 둘이 qi_gap초 어긋나 달린다 (한 번 높이 뛰거나 2단 점프로 넘는다)."""
    room, p, b = _setup(phase=3, gauge=60)
    floor_y = p.y
    hp0 = p.hp
    b.start_pattern('qi')
    most = 0
    for _ in range(240):
        p.y, p.vy, p.on_ground = floor_y + O['qi_h'] + 12, 0.0, False
        run(1, p)
        most = max(most, len(_waves()))
    assert most == 2, most
    assert p.hp == hp0
    assert 0.2 <= O['qi_gap'] <= 0.45                               # 둘 사이가 짧아 한 번의 점프(발이 판정 위 약 0.58초) 안에 든다


def test_qi_phase2_sends_one_wave():
    room, p, b = _setup(phase=2, gauge=60)
    floor_y = p.y
    b.start_pattern('qi')
    most = 0
    for _ in range(240):
        p.y, p.vy, p.on_ground = floor_y + O['qi_h'] + 12, 0.0, False
        run(1, p)
        most = max(most, len(_waves()))
    assert most == 1, most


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


# ----- N1-fix (2026-12-11 지휘 결정 C): 높은 단 위에 떠 있어도 주인공 바닥으로 검기를 보낸다 -----
# 결전 방(boss_arena)은 x 1328~1680에 한 칸(60px) 높은 단이 있다. 예전에는 '보스 발밑 바닥 = 주인공 바닥'일 때만 골라
# 실제 창 전체 싸움(보스 시드 6개)에서 검기가 한 번도 나오지 않았다.
STEP_X0, STEP_X1 = 1328, 1680


def _on_step(phase=2):
    import origin
    room, p, b = make(phase=phase, gauge=60)
    ground = origin.floor_at(room, 900, p.y + 4)
    top = origin.floor_at(room, 1500, ground + 200)
    assert top - ground >= 40, (ground, top)                    # 단이 정말 높다 (예전 규칙이면 고르지 못한다)
    p.x, p.y, p.vx, p.vy = 900.0, ground, 0.0, 0.0
    b.x, b.alt = 1500.0, top
    b.y = top + O['hover']
    b.face_dir = -1
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    run(2, p)
    return room, p, b, ground, top


def test_qi_is_chosen_from_a_higher_step():
    room, p, b, ground, top = _on_step()
    assert b._reaches('qi')
    assert 'qi' in b._options()


def test_qi_from_a_step_lands_and_runs_on_the_players_floor():
    room, p, b, ground, top = _on_step()
    b.start_pattern('qi')
    pd = b.pd
    assert pd['floor'] == ground                                # 예고(띠·내리찍을 자리)도 이 바닥에 그린다
    assert pd['x0'] < STEP_X0 - 24                              # 단 끝을 넘어 주인공 쪽 바닥에 꽂는다
    assert pd["x0"] > p.x + 24                                  # 주인공을 지나쳐 꽂지 않는다 (검기가 주인공 쪽으로 달린다)
    wave = None
    for _ in range(int(O['qi_warn'] * b._wm() * 60) + 10):
        run(1, p)
        if _waves():
            wave = _waves()[0]
            break
    assert wave is not None
    x0r, y0r, x1r, y1r = wave.rect()
    assert abs(y0r - ground) <= 2, (y0r, ground)                    # 주인공 바닥을 달린다
    hp0 = p.hp
    for _ in range(120):
        run(1, p)
    assert p.hp < hp0                                           # 서 있으면 맞는다


def test_qi_is_not_chosen_when_the_floor_path_is_blocked():
    room, p, b, ground, top = _on_step()
    room.line_blocked = lambda *a, **k: True
    assert not b._reaches('qi')
    assert 'qi' not in b._options()


def test_qi_counts_the_floor_under_a_jumping_player():
    """실제 창 싸움에서 주인공은 고르는 순간 자주 공중에 있었다 (발 높이가 바닥과 40px 넘게 달라 늘 빠졌다).
    검기는 qi_warn초 뒤에 오므로 공중 높이가 아니라 내려설 바닥으로 정한다."""
    room, p, b, ground, top = _on_step()
    p.y, p.on_ground = ground + 120, False
    assert b._reaches('qi')
    b.start_pattern('qi')
    assert b.pd['floor'] == ground


def test_qi_is_not_chosen_when_the_player_is_on_a_far_high_platform():
    import origin
    room, p, b, ground, top = _on_step()
    p.x = 500.0
    p.y = origin.floor_at(room, p.x, ground + 600)               # x 368~848의 높은 발판 (바닥보다 240px 위)
    assert p.y - ground >= 200
    assert not b._reaches('qi')                                 # 보스 앞 QI_FAR 안에 그 발판으로 꽂을 자리가 없다

# ----- N1-fix (지휘 결정 A): 페이즈를 여는 기술. 2·3페이즈에 들어서면 그 페이즈에 검기가 한 번은 꼭 나온다 -----
# 실제 창 전체 싸움에서 2·3페이즈의 고르기는 12번쯤이라 무게만으로는 평균 1번이었다.
def _shift_to(b, p, nxt):
    b.phase, b.next_phase = nxt - 1, nxt
    b._begin_shift()
    for _ in range(90):
        run(1, p)
        if b.phase == nxt:
            break
    assert b.phase == nxt


def test_entering_phase2_and_phase3_owes_one_qi():
    for nxt in (2, 3):
        room, p, b, ground, top = _on_step(phase=nxt - 1)
        assert not getattr(b, 'qi_owed', False)
        _shift_to(b, p, nxt)
        assert b.qi_owed


def test_owed_qi_is_the_first_choice_when_it_has_a_spot():
    room, p, b, ground, top = _on_step(phase=2)
    _shift_to(b, p, 3)
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    b.history = ['thrust']
    assert b._options() == {'qi': 1}
    b.start_pattern('qi')
    assert not b.qi_owed                                        # 한 번 쓰면 갚았다
    b.history = ['thrust']
    assert set(b._options()) != {'qi'}                          # 그다음부터는 무게표대로


def test_owed_qi_waits_for_a_spot_instead_of_being_lost():
    room, p, b, ground, top = _on_step(phase=2)
    _shift_to(b, p, 3)
    real = room.line_blocked
    room.line_blocked = lambda *a, **k: True                    # 꽂을 자리가 없다: 이번 고르기는 건너뛰되 빚은 남는다
    b.history = ['thrust']
    assert 'qi' not in b._options()
    assert b.qi_owed
    room.line_blocked = real                                    # 자리가 생긴 다음 고르기
    assert b._options() == {'qi': 1}


def test_owed_qi_keeps_the_no_repeat_rule():
    room, p, b, ground, top = _on_step(phase=2)
    _shift_to(b, p, 3)
    b.history = ['qi']                                          # 바로 앞이 검기였으면 이번에는 미룬다
    assert b._options() != {'qi': 1}
    assert b.qi_owed


if __name__ == '__main__':
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('통과', name)
            n += 1
    print(f'{n}개 통과')
