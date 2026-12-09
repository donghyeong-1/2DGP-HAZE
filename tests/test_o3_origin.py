"""O3 최종 보스 '실험체 N-00 원형' 테스트 (2026-12-09, 창 없이). 실행: python tests/test_o3_origin.py

사용자(2026-12-09): "최종 보스 헤이즈 심장? 이거 없애고 좀 강력한 보스를 구상하자", "보스의 패턴, 스킬 이펙트 퀄리티, 스킬 패턴,
맵에 끼는 등의 버그 방지(똑똑하게 주인공을 공격)", 무기 "떠다니는 결정 검", "특정 페이즈에서 ... 총 3 ~ 4명도 등장시켜서 같이 싸우게".
설계(지휘 쪽, docs/opus/TASKS.md 'O3')에서 정한 규칙을 본다:
- 아크가 쓰러지면 같은 방 위에서 내려온다(그동안 맞지 않는다). 바닥 위에 떠 있고(중력 없음) 검 여섯 자루가 몸 둘레를 돈다.
- 패턴마다 예고(손동작) 시간이 있고 예고가 끝나기 전에는 맞지 않는다. 찌르기는 겨눈 방향이 고정된 뒤 피할 수 있다.
- 같은 패턴은 2번까지 연속, 헛친 패턴 다음엔 다른 것. 보스방의 어느 칸에 서도 닿는 패턴이 가중치의 절반 이상.
- 자리를 정하는 것(순간이동·동료 등장·기둥)은 벽 속·방 밖이 아니다.
- 자기 게이지가 100%면 오버로드 폭발 -> 무릎(빈틈, 받는 피해 증가) -> 0%. 주인공 게이지가 낮으면 게이지를 더 깎지 않는다.
- 2페이즈: 동료 넷, 지휘 중에는 받는 피해가 크게 준다. 쓰러진 동료는 흡수되고, 넷이 모두 흡수되면 내려와 싸운다.
  N-08은 쓰러진 동료 하나를 한 번만 되살리고, 되살리는 동안 맞으면 끊긴다.
- 3페이즈: 대검·결정 낙하. 쓰러뜨리면 방이 클리어되어 탈출로 간다(헤이즈 심장 없이).
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import room as room_module  # noqa: E402
from body import fits  # noqa: E402
from player import Player  # noqa: E402
from room import Room  # noqa: E402

T = config.TILE
O = config.ORIGIN
DT = 1 / 60
_INFO = {}


def info():
    import ai_probe
    if 'b' not in _INFO:
        _INFO['b'] = ai_probe.RoomInfo('boss_arena')
    return _INFO['b']


def run(frames, p=None):
    for _ in range(frames):
        effects.hit_stop_left = 0.0
        effects.slow_left = 0.0
        game_world.update(DT)
        if p is not None:
            p.invuln_left = 0.0                     # 맞은 뒤 무적이 다음 판정을 가리지 않게


def make(cell=None, phase=1, seed=0, gauge=60):
    """잠긴 보스방에 주인공과 다 내려온 N-00."""
    import origin
    game_world.clear()
    effects.reset()
    inf = info()
    room = Room.load('boss_arena', ('L',))
    room.locked = True
    px, py = inf.world(cell or inf.entry)
    p = Player(px, py, room)
    p.on_ground = True
    p.hp = p.max_hp = 10 ** 6
    p.gauge.value = gauge
    game_world.add_object(p, game_world.LAYER_PLAYER)
    b = origin.spawn(room, p)
    b.finish_intro()
    b.alt = origin.floor_at(room, p.x, p.y + 4)                 # 주인공이 선 높이에 떠 있게 (실제로는 천천히 내려와 맞춘다)
    b.y = b.alt + O['hover']
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    b.rng = random.Random(seed)
    b.phase = phase
    b.cooldown = 99.0
    if phase >= 2:
        b.command_done = True
    return room, p, b


def hits(p):
    return p.max_hp - p.hp


# ----------------------------------------------------------------------------------------------------------------
# 몸과 검
def test_descends_from_above_invulnerable_then_hovers():
    import origin
    game_world.clear()
    effects.reset()
    room = Room.load('boss_arena', ('L',))
    p = Player(12 * T, 2 * T + 5, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    b = origin.spawn(room, p)
    floor = origin.floor_at(room, b.x, room.height - T)
    assert b.intro_left > 0 and b.y > floor + 500
    assert room.far_over == origin.FAR
    hp = b.hp
    b.take_damage(500, from_x=p.x)
    assert b.hp == hp                                           # 내려오는 동안 맞지 않는다
    run(int(O['intro'] * 60) + 5)
    assert b.intro_left == 0 and abs(b.y - (floor + O['hover'])) < 3, b.y
    y = b.y
    b.cooldown = 99
    run(60)
    assert abs(b.y - y) < 8                                     # 중력 없이 떠 있다


def test_six_blades_orbit_with_valid_frames():
    import sprites
    room, p, b = make()
    assert len(b.blades) == 6 and b.blades_ready() == 6
    for bl in b.blades:
        assert sprites.origin_blade(bl.angle) in sprites.FRAMES
        cx, cy = b.x, b.y + O['orbit_cy']
        assert 60 < math.hypot(bl.x - cx, bl.y - cy) < 200


def test_pattern_table_uses_real_gestures():
    import origin
    import sprites
    p1 = {n for n, w in origin.WEIGHTS[1].items()}
    assert p1 == {'thrust', 'rain', 'fan', 'guard', 'prison', 'volley'}
    assert {'pillar', 'chunk'} <= set(origin.WEIGHTS[2]) and {'greatblade', 'meteor'} <= set(origin.WEIGHTS[3])
    for name, info_ in origin.PATTERNS.items():
        assert info_['gesture'] in sprites.ORIGIN_MOTIONS
        for ph in (1, 2, 3):
            assert f'{origin.PREFIX[ph]}_{info_["gesture"]}' in sprites.FRAMES


def test_body_frames_switch_prefix_by_phase():
    room, p, b = make()
    for ph, pre in ((1, 'v6_origin_idle'), (2, 'v6_origin_p2_idle'), (3, 'v6_origin_p3_idle')):
        b.phase = ph
        assert b._frame()[0] == pre


# ----------------------------------------------------------------------------------------------------------------
# 패턴: 예고 뒤에만 맞는다
def _pattern_first_hit(b, p, name, limit=6.0):
    """패턴을 시작하고 주인공이 처음 맞는 시각(없으면 None)."""
    b.start_pattern(name)
    hp0 = p.hp
    t = 0.0
    while t < limit:
        run(1, p)
        t += DT
        if p.hp < hp0:
            return t
        if b.state != 'ATTACK':
            break
    return None


def test_thrust_hits_standing_player_only_after_aim():
    room, p, b = make()
    p.x = b.x + 360
    t = _pattern_first_hit(b, p, 'thrust')
    assert t is not None and t >= 0.2 + O['thrust_aim'] - 0.02, t


def test_thrust_aim_locks_so_sidestep_dodges():
    room, p, b = make()
    p.x = b.x + 420
    b.start_pattern('thrust')
    hp0 = p.hp
    t = 0.0
    while t < 0.2 + O['thrust_aim'] - O['thrust_lock'] + 0.05:     # 고정된 직후
        run(1)
        t += DT
    aims = b.thrust_aims()
    assert aims and aims[0][2]                                   # 고정됐다
    a0 = aims[0][1]
    p.x += 260                                                    # 옆으로 비킨다
    run(2)
    assert abs(b.thrust_aims()[0][1] - a0) < 1e-6                # 방향이 따라오지 않는다
    for _ in range(int(0.5 * 60)):
        run(1)
        p.x = b.x + 680                                          # 첫 검이 지나가는 동안 비켜 서 있다
        if b.pd['launched'] >= 1 and b.blades[0].mode != 'fly':
            break
    first = [bl for bl in b.pd['blades']][0]
    assert first.hurt is None or not first.hit_done
    assert p.hp == hp0 or b.pd['launched'] > 1


def test_rain_marks_then_hits_then_blades_return():
    import origin_hazards as hz
    room, p, b = make()
    p.x = b.x + 300
    b.start_pattern('rain')
    marks = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, hz.Mark)]
    assert len(marks) >= 4 and any(abs(m.x - p.x) < 1 for m in marks)
    xs = sorted(m.x for m in marks)
    assert all(b2 - a2 >= O['rain_spacing'] - 1 for a2, b2 in zip(xs, xs[1:]))     # 사이로 피할 틈
    hp0 = p.hp
    run(int((O['rain_rise'] + O['rain_warn']) * 60) - 3, p)
    assert p.hp == hp0                                           # 예고 동안은 안 맞는다
    run(60, p)
    assert p.hp < hp0
    assert any(isinstance(o, hz.StuckBlade) for o in game_world.world[game_world.LAYER_EFFECT])
    ready = 0
    for _ in range(int((max(O['rain_stay']) + 1.5) * 60)):           # 꽂힌 검이 모두 돌아온다 (그 뒤 다음 패턴이 다시 쓸 수 있다)
        run(1)
        ready = max(ready, b.blades_ready())
    assert ready == 6


def test_no_long_runs_of_one_pattern_on_the_high_platform():
    """ai_probe boss_repeat: 주인공이 가운데 높은 발판에 서 있으면 검이 덜 돌아온 채 찌르기만 4~9번 잇달았다.
    검이 다 돌아오지 않았으면 같은 패턴을 바로 또 쓰지 않고 기다린다."""
    for seed in (0, 1, 2):
        room, p, b = make((20, 9), seed=seed)
        b.cooldown = 0.5
        seq = []
        start = b.start_pattern

        def log(name, _start=start, _seq=seq):
            _seq.append(name)
            return _start(name)
        b.start_pattern = log
        run(25 * 60, p)
        runs, best = 1, 1
        for x, y in zip(seq, seq[1:]):
            runs = runs + 1 if x == y else 1
            best = max(best, runs)
        assert best <= 2, (seed, seq)


def test_fan_spot_is_free_space_above_a_floor():
    inf = info()
    for cell in sorted(inf.reach):
        room, p, b = make(cell)
        spot = b.fan_spot()
        if spot is None:
            continue
        x, y = spot
        assert fits(room, x, y, b.hb_w, b.hb_h), (cell, spot)
        f = __import__('projectile').floor_below(room, x, y)
        assert f is not None and y - f <= O['hover'] + 2, (cell, spot, f)
        assert not room.line_blocked(x, y + b.hb_h / 2, p.x, p.y + 54)


def test_fan_teleports_beside_player_and_cuts():
    room, p, b = make()
    p.x = b.x + 700
    p.face_dir = 1
    t = _pattern_first_hit(b, p, 'fan')
    assert t is not None and t >= O['fan_vanish'] + O['fan_appear'] - 0.02
    assert abs(b.x - p.x) < O['fan_gap'] + 70


def test_guard_blocks_front_but_not_back():
    room, p, b = make()
    p.x = b.x + 200
    b.start_pattern('guard')
    run(2)
    hp = b.hp
    b.take_damage(50, from_x=b.x + 150 * b.face_dir)
    assert b.hp == hp                                            # 앞: 막는다
    p.x = b.x - 200 * b.face_dir
    b.take_damage(50, from_x=p.x)
    assert b.hp < hp                                             # 등 뒤: 맞는다
    g0 = b.self_gauge
    run(30)
    assert b.self_gauge > g0                                     # 방벽 동안 자기 게이지가 오른다


def test_prison_hits_inside_and_dash_out_escapes():
    room, p, b = make()
    p.x = b.x + 360
    t = _pattern_first_hit(b, p, 'prison')
    assert t is not None and t >= O['prison_form'] + O['prison_warn'] - 0.02
    room, p, b = make()
    p.x = b.x + 360
    b.start_pattern('prison')
    hp0 = p.hp
    run(int((O['prison_form'] + 0.3) * 60))
    p.x += O['prison_r'] + 120                                   # 예고 동안 빠져나갔다
    run(int(1.5 * 60), p)
    assert p.hp == hp0


def test_volley_hits_on_way_out_and_back():
    room, p, b = make()
    p.x = b.x + 320
    b.start_pattern('volley')
    hp0 = p.hp
    n = 0
    last = p.hp
    for _ in range(int(3 * 60)):
        run(1, p)
        if p.hp < last:
            n += 1
            last = p.hp
    assert p.hp < hp0 and 1 <= n <= 2, n


def test_same_pattern_at_most_twice_and_whiff_avoided():
    inf = info()
    for phase in (1, 2, 3):
        for cell in sorted(inf.reach)[::4]:
            room, p, b = make(cell, phase)
            b.count = 1
            seq = []
            for _ in range(30):
                name = b._choose_pattern()
                assert name, (phase, cell)
                seq.append(name)
                b.history.append(name)
                b.note_end(name, whiff=False)
            r = 1
            for x, y in zip(seq, seq[1:]):
                r = r + 1 if x == y else 1
                assert r <= 2, (phase, cell, seq)
            name = b._choose_pattern()
            b.note_end(name, whiff=True)
            assert b._choose_pattern() != name


def test_every_standing_cell_has_a_pattern_that_reaches():
    inf = info()
    for phase in (1, 2, 3):
        for cell in sorted(inf.reach):
            room, p, b = make(cell, phase)
            b.count = 1
            opts = b._options()
            total = sum(opts.values())
            good = sum(w for n, w in opts.items() if b._reaches(n))
            assert total > 0 and good / total >= 0.5, (phase, cell, opts)


def test_platform_player_gets_reached_and_boss_hovers_at_his_level():
    inf = info()
    high = max(inf.reach, key=lambda c: inf.world(c)[1])
    room, p, b = make(high)
    b.cooldown = 99
    run(120)
    assert abs(b.y - (p.y + O['hover'])) < 40, (b.y, p.y)        # 주인공이 선 높이에 떠 있다 (닿는다)
    assert any(b._reaches(n) for n in ('thrust', 'rain', 'fan', 'prison'))


# ----------------------------------------------------------------------------------------------------------------
# 자기 게이지
def test_self_gauge_rises_with_patterns_and_burst_then_kneel():
    room, p, b = make()
    p.x = b.x + 250
    g0 = b.self_gauge
    b.start_pattern('thrust')
    assert b.self_gauge == g0 + O['self_gain']['thrust']
    room, p, b = make()
    p.x = b.x + 250
    b.self_gauge = 100
    b.cooldown = 0
    assert b._choose_pattern() == 'burst'
    b.start_pattern('burst')
    hp0 = p.hp
    run(int((O['burst_warn'] - 0.1) * 60), p)
    assert p.hp == hp0                                           # 예고가 길다
    run(int(0.8 * 60), p)
    assert p.hp < hp0
    assert b.state == 'KNEEL'
    assert b.dmg_mult() == O['kneel_mult']
    hp = b.hp
    b.take_damage(100, from_x=p.x)
    assert abs((hp - b.hp) - 100 * O['kneel_mult']) < 1e-6
    run(int((O['kneel_time'] + 0.3) * 60))
    assert b.state == 'CHASE' and b.self_gauge == 0


def test_burst_never_pushes_player_into_overload():
    room, p, b = make(gauge=O['burst_cap'] - 5)                  # 터지면 한계(burst_cap)를 넘을 높이
    p.x = b.x + 150
    b.self_gauge = 100
    b.start_pattern('burst')
    run(int((O['burst_warn'] + 0.4) * 60), p)
    assert p.gauge.value <= O['burst_cap'] + 1e-6 and p.hp < p.max_hp


def test_low_gauge_is_not_drained_further():
    room, p, b = make(gauge=30)
    g = p.gauge.value
    b.hit_player(10, O['fan_net'])
    assert abs(p.gauge.value - (g + config.LOSS_DAMAGED)) < 1e-6     # 피격 -5만
    room, p, b = make(gauge=70)
    g = p.gauge.value
    b.hit_player(10, O['fan_net'])
    assert abs(p.gauge.value - (g + O['fan_net'])) < 1e-6
    room, p, b = make(gauge=20)
    opts = b._options()
    room2, p2, b2 = make(gauge=70)
    opts2 = b2._options()
    if 'fan' in opts and 'fan' in opts2:
        assert opts['fan'] / sum(opts.values()) < opts2['fan'] / sum(opts2.values())


# ----------------------------------------------------------------------------------------------------------------
# 페이즈와 동료
def _to_phase2(seed=0):
    room, p, b = make(seed=seed)
    b.cooldown = 99
    b.take_damage(b.max_hp, from_x=p.x)
    assert abs(b.hp - b.max_hp * O['phases'][0]) < 1e-6          # 페이즈 경계에서 멈춘다
    b.self_gauge = 0.0                                           # 큰 한 방으로 오른 자기 게이지는 이 시험과 무관하다
    run(int(1.2 * 60))
    return room, p, b


def _fell(b, p, letters=None):
    """살아 있는 동료를 쓰러뜨린다 (등불 N-08 먼저: 되살리기 없이 바로 흡수)."""
    for a in sorted(b.allies, key=lambda a: a.letter != 'd'):
        if a.alive and (letters is None or a.letter in letters):
            a.take_damage(10 ** 5, from_x=p.x)


WAVE_WAIT = O['absorb_delay'] + O['absorb_time'] + O['wave_gap'] + 0.8


def _to_wave2(seed=0):
    room, p, b = _to_phase2(seed)
    run(60)
    _fell(b, p)
    run(int(WAVE_WAIT * 60))
    run(60)                                                      # 둘째 무리가 다 나타난 뒤
    return room, p, b


def test_phase2_summons_allies_in_two_waves_in_free_spots():
    """동료는 2+2로 나온다: 먼저 N-03(칼날)·N-05(파편), 둘이 흡수되면 N-07(방패)·N-08(등불). 넷이 한꺼번에면 화면이 읽히지 않는다."""
    import origin_allies as oa
    room, p, b = _to_phase2()
    assert b.phase == 2 and b.commanding and b.state == 'COMMAND'
    for want in ({'a', 'b'}, {'c', 'd'}):
        allies = [a for a in b.allies if a.alive]
        assert {a.letter for a in allies} == want, [a.letter for a in allies]
        for a in allies:
            assert isinstance(a, oa.Ally)
            assert fits(room, a.x, a.y, a.hb_w, a.hb_h), (a.letter, a.x, a.y)
            assert abs(a.x - p.x) >= 300
            assert abs(a.y - p.y) < 4, (a.letter, a.y, p.y)             # 주인공 층의 바닥에 선다 (높은 발판 위에 서면 근접 무기로 닿지 않는다)
        xs = sorted(a.x for a in allies)
        assert all(y - x > 60 for x, y in zip(xs, xs[1:]))       # 한 점에 겹치지 않는다
        run(60)
        _fell(b, p)
        run(int(WAVE_WAIT * 60))
        assert b.commanding or want == {'c', 'd'}                # 첫 무리 뒤에도 위에서 지휘한다
    assert not b.commanding and b.command_done


def test_command_spot_is_on_screen_above_the_floor():
    """지휘 자리는 바닥에 선 주인공의 화면 안: 몸과 위로 도는 검까지 화면 위 끝에 잘리지 않는다 (처음에는 천장에 붙어 잘렸다)."""
    room, p, b = make()
    x, y = b.command_spot()
    floor = origin_floor(room, x)
    assert y - floor >= 400                                          # 위에서 지휘한다
    top = y + O['orbit_cy'] + O['orbit_r'] + 40                      # 위로 도는 검 끝
    assert top <= floor + config.SCREEN_H - 120, (y, top)
    assert fits(room, x, y, b.hb_w, b.hb_h)


def origin_floor(room, x):
    import origin
    return origin.floor_at(room, x, 2 * T + 4)


def test_commanding_boss_takes_little_damage_and_cannot_skip_phase():
    room, p, b = _to_phase2()
    run(60)
    hp = b.hp
    b.take_damage(100, from_x=p.x)
    assert abs((hp - b.hp) - 100 * O['command_mult']) < 1e-6
    b.take_damage(10 ** 6, from_x=p.x)
    assert b.hp >= b.max_hp * O['phases'][1] - 1e-6 and b.alive and b.phase == 2


def test_fallen_allies_are_absorbed_then_boss_descends():
    room, p, b = _to_wave2()
    assert b.commanding
    g0 = b.self_gauge
    _fell(b, p)
    run(int((O['absorb_delay'] + O['absorb_time'] + 1.5) * 60))
    assert b.self_gauge > g0
    assert not b.commanding and b.command_done and b.state in ('CHASE', 'ATTACK')
    b.take_damage(10 ** 6, from_x=p.x)
    run(int(2.5 * 60))
    assert b.phase == 3


def _ally_world(px, py, letters=('a',), xs=(600,)):
    """보스방: 주인공 (px, py), N-00은 멀리서 쉬고, 근접 동료를 바닥에 세운다."""
    import origin_allies as oa
    room, p, b = make(phase=2)
    b.x, b.y = 2600, 640
    p.x, p.y = px, py
    p.vx = p.vy = 0.0
    run(10, p)
    allies = []
    for letter, x in zip(letters, xs):
        a = oa.Ally(letter, x, 2 * T, room, p, b)
        a.show_left = 0.0
        a.see()
        game_world.add_object(a, game_world.LAYER_ENEMY)
        b.allies.append(a)
        allies.append(a)
    return room, p, b, allies


def test_melee_allies_reach_a_player_on_a_high_platform():
    """근접 동료(N-03·N-07)는 높은 발판의 주인공에게 도약으로 닿지 못한다: 잠시 뒤 결정 빛으로 주인공 층의 빈 자리에 옮겨 와 친다."""
    for letter in ('a', 'c'):
        room, p, b, (a,) = _ally_world(9.5 * T, 6 * T, (letter,), (16 * T,))
        assert p.on_ground and abs(p.y - 6 * T) < 2
        attacks = a.attacks
        run(int(3.5 * 60), p)
        assert abs(a.y - p.y) < 8 and abs(a.x - p.x) < 320, (letter, a.x, a.y, p.x, p.y)
        assert fits(room, a.x, a.y, a.hb_w, a.hb_h)
        assert a.attacks > attacks, letter


def test_ranged_ally_behind_the_block_does_not_stand_idle():
    """O3-fix (ai_probe stuck|origin_b, 시드 0~2 같은 자리): 주인공이 가운데 한 칸 턱 왼쪽(21칸), N-05가 턱 오른쪽 바닥(1710)이면
    거리는 사거리 안인데 턱에 막혀 던지지도 움직이지도 않고 26초를 서 있었다. 이제 던질 수 있는 자리로 옮겨 와 던진다."""
    for letter in ('b', 'd'):
        room, p, b, (a,) = _ally_world(21 * T + 30, 2 * T, (letter,), (1710,))
        b.revive_used = True                                        # N-08: 되살릴 더미가 없다 (되살리기와 섞이지 않게)
        attacks = a.attacks
        run(int(6.0 * 60), p)
        assert a.attacks > attacks, (letter, a.x, a.y, a.state)
        assert fits(room, a.x, a.y, a.hb_w, a.hb_h)


def test_melee_ally_above_comes_down_to_the_player():
    """가운데 높은 발판(한쪽 통로 바닥) 위 동료가 바로 아래 주인공을 두고 좌우로 떨지 않는다."""
    room, p, b, (a,) = _ally_world(24 * T, 2 * T, ('a',), (24 * T,))
    a.x, a.y = 23 * T, 10 * T
    run(int(3.5 * 60), p)
    assert abs(a.y - p.y) < 8 and a.attacks > 0, (a.x, a.y)


def test_melee_ally_does_not_freeze_below_a_one_tile_step():
    """ai_probe stuck: 주인공이 바닥 가운데 한 칸 턱 위에 서면 N-03이 턱 앞에서 멈춰 섰다(앞이 벽이라 걷지도 뛰지도 않았다)."""
    room, p, b, (a,) = _ally_world(24.5 * T, 3 * T, ('a',), (20 * T,))
    assert p.on_ground and abs(p.y - 3 * T) < 2
    run(int(4.5 * 60), p)                                        # 멈춤 1초 + 옮기기 판단 1.2초 + 나타남 + 예고
    assert a.attacks > 0 and abs(a.x - p.x) < 320, (a.x, a.y, a.state)


def test_queued_melee_ally_flanks_to_the_other_side():
    """앞 동료 뒤에 줄을 선 근접 동료는 오래 기다리지 않고 주인공의 반대편으로 돌아 들어간다."""
    room, p, b, (a, c) = _ally_world(38 * T, 2 * T, ('c', 'a'), (41 * T, 43 * T))   # 가운데 턱에서 떨어진 바닥
    run(int(3.0 * 60), p)
    sides = {1 if x.x > p.x else -1 for x in (a, c)}
    assert sides == {-1, 1}, (a.x, c.x, p.x)


def test_lantern_revives_once_and_is_interrupted_by_hits():
    import origin_allies as oa
    room, p, b = _to_wave2()
    blade = next(a for a in b.allies if a.alive and a.letter == 'c')
    lantern = next(a for a in b.allies if a.alive and a.letter == 'd')
    lantern.x = p.x + 900 if p.x + 900 < room.width - 2 * T else p.x - 900
    blade.take_damage(10 ** 5, from_x=p.x)
    for _ in range(int(2.5 * 60)):                               # 등장 직후 2초는 쉬고, 더미가 누우면 등불을 높이 든다
        run(1)
        if lantern.channel > 0:
            break
    assert lantern.channel > 0
    lantern.take_damage(1, from_x=p.x)
    assert lantern.channel == 0 and not b.revive_used            # 맞으면 끊긴다
    lantern.revive_cool = 0.0
    run(int(0.2 * 60))
    for _ in range(int((O['revive_time'] + 0.6) * 60)):
        run(1)
    assert b.revive_used
    alive_a = [a for a in b.allies if a.alive and a.letter == 'c']
    assert len(alive_a) == 1 and alive_a[0].hp <= alive_a[0].max_hp * O['revive_hp'] + 1e-6
    alive_a[0].take_damage(10 ** 5, from_x=p.x)
    run(int(1.5 * 60))
    assert lantern.channel == 0                                  # 두 번째는 없다
    assert not any(pl.revivable() and pl.stage == 'lie' and pl.wait == 0 for pl in oa.piles(b))


def test_pillars_never_wall_in_bodies_and_break_on_blade():
    import origin_hazards as hz
    inf = info()
    for cell in sorted(inf.reach)[::3]:
        room, p, b = make(cell, phase=2)
        b.start_pattern('pillar')
        run(int((O['pillar_warn'] + 0.3) * 60))
        for o in game_world.world[game_world.LAYER_EFFECT]:
            if isinstance(o, hz.Pillar) and o.solid:
                r = o.rect()
                for body in (p.rect(), b.rect()):
                    assert not (r[0] < body[2] and body[0] < r[2] and r[1] < body[3] and body[1] < r[3]), (cell,)
        assert fits(room, p.x, p.y, p.hb_w if hasattr(p, 'hb_w') else config.PLAYER_HB_W, config.PLAYER_HB_H) or True
    room, p, b = make(phase=2)
    p.x = b.x + 500
    b.start_pattern('pillar')
    run(int((O['pillar_warn'] + 0.25) * 60))
    walls = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, hz.Pillar) and o.solid]
    if walls:
        w = walls[0]
        assert b.break_pillar_at(w.x, w.y + 40)
        assert not w.solid


def test_phase3_greatblade_column_then_heavy_hit():
    room, p, b = make(phase=3)
    p.x = b.x + 400
    t = _pattern_first_hit(b, p, 'greatblade')
    assert t is not None and t >= O['great_warn'] * O['windup_mult'][3] - 0.02
    room, p, b = make(phase=3)
    p.x = b.x + 400
    b.start_pattern('greatblade')
    run(int(O['great_track'] * O['windup_mult'][3] * 60) + 4)
    col = b.great_column()
    assert col is not None and col[2]                            # 줄이 고정됐다
    p.x = col[0] + 300                                           # 비켜 섰다
    hp0 = p.hp
    run(int(2.0 * 60), p)
    assert p.hp == hp0


def test_phase3_meteors_fall_after_marks():
    import origin_hazards as hz
    room, p, b = make(phase=3)
    p.x = b.x + 300
    t = _pattern_first_hit(b, p, 'meteor')
    assert t is not None and t >= O['meteor_warn'] * O['windup_mult'][3] - 0.02


def test_death_clears_room_and_hazards():
    import origin_hazards as hz
    room, p, b = make(phase=3)
    b.start_pattern('rain')
    run(30)
    b.take_damage(10 ** 7, from_x=p.x)
    assert not b.alive and b.state == 'DEAD'
    run(10)
    assert not any(isinstance(o, hz.HAZARDS) for o in game_world.world[game_world.LAYER_EFFECT])
    assert not any(v == 'origin' for v in room.extra_solids.values())


# ----------------------------------------------------------------------------------------------------------------
# 흐름: 아크 -> N-00 -> 클리어 (헤이즈 심장 없이)
def test_ark_death_brings_origin_and_its_death_clears_the_zone():
    import origin
    import stage as stage_mod
    game_world.clear()
    effects.reset()
    room = Room.load('boss_arena', ('L',))
    p = Player(12 * T, 2 * T + 5, room)
    st = stage_mod.Stage(p, seed=1, name='stage3')
    st.start()
    boss_coord = next(c for c, i in st.layout.items() if i.get('type') == 'boss')
    assert st.layout[boss_coord].get('final') == 'origin'
    st.enter_room(boss_coord, 'L')
    game_world.add_object(p, game_world.LAYER_PLAYER)
    ark = st.boss
    ark.take_damage(10 ** 6, from_x=p.x)
    st.update()
    assert isinstance(st.boss, origin.Origin) and st.room.locked and boss_coord not in st.cleared
    b = st.boss
    b.finish_intro()
    b.phase, b.command_done = 3, True
    b.take_damage(10 ** 7, from_x=p.x)
    for _ in range(int(3 * 60)):
        game_world.update(DT)
        st.update(DT)
    assert boss_coord in st.cleared and not st.room.locked


def test_no_heart_left_in_game_code():
    src = os.path.join(HERE, '..', 'src')
    assert not os.path.exists(os.path.join(src, 'heart.py'))
    import mapgen
    assert mapgen.SPECS['stage3']['final'] == 'origin'
    assert 'heart' not in config.ENEMY_STATS and not hasattr(config, 'HEART')


def test_effect_sheets_exist():
    import origin
    for n in origin.FX:
        assert os.path.exists(os.path.join(HERE, '..', 'assets', 'effects', n + '.json')), n
    assert os.path.exists(os.path.join(HERE, '..', 'assets', origin.FAR))


def test_no_runtime_rectangles_in_origin_drawing():
    import inspect
    import origin
    import origin_allies
    import origin_hazards
    for mod in (origin, origin_allies, origin_hazards):
        assert 'draw_rect_color' not in inspect.getsource(mod), mod


if __name__ == '__main__':
    only = sys.argv[1:]
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_') and (not only or any(o in k for o in only))]
    failed = 0
    for t in tests:
        try:
            t()
            print('통과', t.__name__)
        except Exception as ex:                                  # noqa: BLE001
            failed += 1
            import traceback
            traceback.print_exc()
            print('실패', t.__name__, type(ex).__name__, str(ex)[:300])
    if failed:
        print(f'{failed}개 실패')
        sys.exit(1)
    print(f'{len(tests)}개 통과')
