"""공통 차징 공격 (W-A, 2026-11-29 사용자 요청). 창 없이: python tests/test_charge_attack.py

사용자: "차징 공격을 추가하고, 마우스 좌클릭 꾹 눌러서 하는 것으로 하며 캐릭터 위에 게이지를 추가하고,
게이지가 완벽하게 가득 차면 차징 공격이 나간다. 점프 차징 공격은 공중에서 아래로 찍는 공격으로 하자."

- 누르는 순간에는 지금처럼 평타가 나간다 (짧은 클릭 = 평타 그대로).
- 누른 채로 CHARGE_DELAY초가 지나면 머리 위 게이지가 차오르기 시작하고, CHARGE_TIME초에 가득 차면 **그 순간** 차징 공격이 나간다.
- 가득 차기 전에 떼면 취소(아무것도 나가지 않는다). 누르고 있어도 평타가 저절로 이어지지 않는다(전에는 쿨다운마다 이어 쳤다).
- 맞거나 대시하면 취소, 다시 누를 때까지 차오르지 않는다. 차는 동안은 천천히 걷는다(CHARGE_MOVE).
- 땅 = 무기별 차징 공격(charge_attack), 공중 = 아래로 내리찍기(네 무기 공통 동작, 착지 피해·이펙트만 다르다).
- 차징 공격은 게이지를 쓰지 않는다 (맞히면 평타 규칙대로 오른다).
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

FPS = 60


def frames(seconds):
    return int(round(seconds * FPS))


def _world(wid='pipe', gauge=40):
    room, p = tc.make_world()
    if wid != 'pipe':
        p.give_weapon(wid)
    tc.set_gauge(p, gauge)
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    return room, p


def _enemy(room, p, dx, hp=10 ** 5):
    e = tc.freeze(tc.add_enemy('slum', p.x + dx, room, p))
    e.hp = e.max_hp = hp
    return e


def _press(p):
    p.attack_held = True
    p.request_attack()


def _run(n):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)


def _basic(w):
    """그 무기의 평타 한 방 피해 (건틀릿은 기본 피해가 돌진 강타 기준이라 주먹 1타)."""
    return w.base_damage * (config.GAUNTLET_PUNCH_MULT[0] if w.weapon_id == 'gauntlet' else 1.0)


def _hold_to_full(p):
    """누른 채로 가득 찰 때까지 (조금 더)."""
    _press(p)
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 3)


# ----- 누르기·떼기 구분 -----
def test_short_click_is_a_plain_basic_attack_and_never_charges():
    room, p = _world()
    e = _enemy(room, p, 110)
    _press(p)
    assert e.hp == e.max_hp - config.PIPE_DAMAGE                       # 누르는 순간 평타
    _run(frames(config.CHARGE_DELAY) - 2)
    assert not charge.active(p)                                        # 아직 차오르지 않는다
    p.attack_held = False
    _run(frames(1.5))
    assert not charge.active(p) and p.weapon.last_kind == 'pipe'       # 차징 공격은 나가지 않았다


def test_holding_starts_the_gauge_after_the_delay_and_it_fills_up():
    room, p = _world()
    _press(p)
    _run(frames(config.CHARGE_DELAY) + 2)
    assert charge.active(p)
    r1 = charge.ratio(p)
    _run(frames(config.CHARGE_TIME * 0.4))
    r2 = charge.ratio(p)
    assert 0.0 < r1 < r2 < 1.0, (r1, r2)


def test_full_gauge_fires_the_charge_attack_by_itself_while_still_held():
    room, p = _world()
    e = _enemy(room, p, 120)
    _press(p)
    after_basic = e.hp
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 3)
    assert p.attack_held                                               # 아직 누르고 있다
    assert p.weapon.last_kind == 'charge'                              # 가득 찬 순간 나갔다 (떼기를 기다리지 않는다)
    _run(10)                                                           # 철파이프는 들어 올렸다가 내려친다 (0.09초 뒤 바닥)
    assert e.hp < after_basic
    hp = e.hp
    _run(frames(2.5))                                                  # 계속 누르고 있어도 다시 차오르거나 나가지 않는다
    assert not charge.active(p) and e.hp == hp


def test_releasing_before_full_cancels_without_attacking():
    room, p = _world()
    e = _enemy(room, p, 120)
    _press(p)
    hp = e.hp
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME * 0.6))
    assert charge.active(p)
    p.attack_held = False
    _run(2)
    assert not charge.active(p)
    _run(frames(1.0))
    assert e.hp == hp and p.weapon.last_kind == 'pipe'


def test_holding_no_longer_repeats_basic_attacks():
    """전에는 누르고 있으면 쿨다운마다 평타가 이어졌다. 이제 누르고 있기 = 차징이라 평타는 누를 때 한 번."""
    room, p = _world()
    e = _enemy(room, p, 110)
    _press(p)
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME * 0.8))
    assert e.hp == e.max_hp - config.PIPE_DAMAGE


def test_clicking_again_still_chains_the_combo():
    room, p = _world()
    e = _enemy(room, p, 110)
    for _ in range(3):                                                 # 연타 손맛은 그대로: 다시 누르면 다음 타
        _press(p)
        _run(2)
        p.attack_held = False
        _run(frames(0.32))
    assert p.weapon.combo == 3 or p.weapon.combo == 0
    assert e.max_hp - e.hp > config.PIPE_DAMAGE * 2.5


def test_getting_hit_cancels_and_needs_a_new_press():
    room, p = _world()
    _press(p)
    _run(frames(config.CHARGE_DELAY) + 6)
    assert charge.active(p)
    p.take_hit(3)
    _run(1)
    assert not charge.active(p)
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 30)        # 누른 채 경직이 풀려도 다시 차지 않는다
    assert not charge.active(p) and p.weapon.last_kind != 'charge'


def test_dashing_cancels_the_charge():
    room, p = _world()
    _press(p)
    _run(frames(config.CHARGE_DELAY) + 6)
    assert charge.active(p)
    p.request_dash()
    _run(2)
    assert not charge.active(p)


def test_walking_is_slow_while_charging():
    room, p = _world()
    p.right = True
    _run(10)
    full = abs(p.vx)
    _press(p)
    _run(frames(config.CHARGE_DELAY) + 10)
    assert charge.active(p)
    assert abs(abs(p.vx) - full * config.CHARGE_MOVE) < full * 0.08, (p.vx, full)


# ----- 무기별 지상 차징 공격 -----
def test_every_weapon_has_its_own_ground_charge_attack_stronger_than_a_basic_hit():
    import weapon
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        assert 'charge_attack' in vars(getattr(weapon, {'pipe': 'Pipe', 'pistol': 'Pistols', 'gauntlet': 'Gauntlet',
                                                         'chain': 'Chain'}[wid])), wid   # 무기 클래스 안에 따로
        room, p = _world(wid)
        e = _enemy(room, p, 160)
        p.attack_held = True
        _run(1)                                                        # 평타 없이 바로 누르고 있기부터 (누르는 순간의 평타와 섞지 않는다)
        _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2)
        assert p.weapon.last_kind == 'charge', (wid, p.weapon.last_kind)
        _run(90)                                                       # H4: 사슬은 펼침 -> 끌기 -> 속박 -> 회오리·조임까지 약 1초
        dealt = e.max_hp - e.hp
        assert dealt > _basic(p.weapon) * 1.4, (wid, dealt)


def test_chain_charge_reaches_far_both_ways():
    # H2 (2026-11-29 사용자 "사슬 차징 공격시 파이프 원형 공격이 나가는데 다른 공격이 나가도록"): 몸 둘레 원형 휘두르기(뒤도 맞음)를
    # 땅을 기는 사슬로 바꿨다 (tests/test_chain_h2.py). H4 (같은 날 사용자 "양옆으로 사슬을 펼쳐서 주변으로 끌어오고 ..."):
    # 기본 차징은 양옆 펼침이라 앞·뒤 모두 멀리까지 닿는다 (tests/test_chain_h4.py)
    room, p = _world('chain')
    p.x = 700.0                                                    # 양옆으로 펼칠 땅이 있게 (test_01 왼쪽 벽 60)
    front = _enemy(room, p, 150)
    far = _enemy(room, p, 450)
    back = _enemy(room, p, -420)
    p.attack_held = True
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 60)
    assert front.hp < front.max_hp and far.hp < far.max_hp and back.hp < back.max_hp


def test_pistol_charge_is_one_piercing_shot():
    room, p = _world('pistol')
    a = _enemy(room, p, 200)
    b = _enemy(room, p, 420)
    p.attack_held = True
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 40)
    assert a.hp < a.max_hp and b.hp < b.max_hp                         # 둘 다 꿰뚫는다


def test_charge_attacks_do_not_spend_gauge():
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        room, p = _world(wid, gauge=40)
        g0 = p.gauge.value
        p.attack_held = True
        _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 20)
        assert p.weapon.last_kind == 'charge', wid
        assert p.gauge.value >= g0 - 1.0, (wid, p.gauge.value)       # 시간 경과(-1%/3초)만큼만 줄었다


# ----- 점프 차징 = 내려찍기 -----
def _jump_charge(wid):
    room, p = _world(wid)
    e = _enemy(room, p, 60)
    p.attack_held = True                                               # 땅에서 누르기 시작해 차는 동안 뛴다 (점프는 막지 않는다)
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME - 0.3))
    p.request_jump()
    for _ in range(frames(0.5)):                                       # 공중에서 가득 차는 순간까지
        _run(1)
        if p.weapon.last_kind == 'charge_plunge':
            break
    return room, p, e


def test_jump_charge_is_a_downward_slam_for_every_weapon():
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        room, p, e = _jump_charge(wid)
        assert p.weapon.last_kind == 'charge_plunge', (wid, p.weapon.last_kind)
        fell = p.vy < -1000 or p.on_ground                             # 발판이 바로 밑이면 한 프레임에 닿는다
        for _ in range(90):
            effects.hit_stop_left = 0.0
            tc.step(1)
            if p.vy < -1000:
                fell = True                                            # 빠르게 곧장 떨어진다
            if p.on_ground:
                break
        assert fell and p.on_ground, wid
        _run(4)
        assert e.hp < e.max_hp, wid                                    # 착지 충격이 발밑 적을 친다
        assert e.max_hp - e.hp > _basic(p.weapon) * 1.4, (wid, e.max_hp - e.hp)


def test_jump_charge_landing_hits_around_the_landing_spot_only():
    room, p, near = _jump_charge('pipe')
    far = _enemy(room, p, 900)
    _run(60)
    assert near.hp < near.max_hp and far.hp == far.max_hp


def test_jump_charge_is_stronger_than_the_quick_plunge():
    """지금 있는 내려찍기(공중에서 아래를 겨누고 클릭)는 빠른 판으로 남고, 점프 차징이 더 센 판이다."""
    assert config.CHARGE_PLUNGE['pipe']['mult'] > config.PLUNGE_MULT
    for wid in ('pipe', 'pistol', 'chain'):
        assert config.CHARGE_PLUNGE[wid]['radius'] > 0


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
