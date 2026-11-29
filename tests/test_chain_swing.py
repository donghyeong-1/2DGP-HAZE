"""사슬 W-B 개편 (2026-11-29 사용자 요청): 중장거리 휘두르기 무기. 창 없이: python tests/test_chain_swing.py

사용자의 말: "기본공격시 일자로 쭉 공격하는 형태에서 휘둘러서 공격하는 형태로 변경바람. 그에 따른 기본 3연속 공격
점프 공격을 구현한다." / "대시 평타시 대시하며 지나온 적들을 쓸어 당겨서 앞으로 모두 데리고 오는 공격" /
"궁극기는 광범위하게 원형으로 난사 공격(사슬을 양손으로 해방, 첫 사슬 방출때 블러 효과 적용) 후 마지막에 주인공 주변으로
끌어당기는 공격" / "데미지는 현재와 같이 많이 강력하지 않은 형태".

- 평타 = 휘두르기 3연타. 1타 위에서 앞 아래로 후려침, 2타 반대로 올려침, 3타 몸 둘레를 한 바퀴 크게 돌린 뒤 조준 쪽으로
  갈고리를 내리꽂는다(지금까지의 사슬 규칙 - 모으기 증강의 끌어오기·관통·반사·묶기·구간 기절 - 은 이 갈고리가 이어받는다).
- 사거리는 철파이프(PIPE_REACH)보다 확실히 길고, 한 번의 피해는 예전 기본 사슬 한 방(CHAIN_DAMAGE x CHAIN_LASH_MULT)을 넘지 않는다.
- 점프 평타 = 공중 휘두르기 (한 번, 크게 돈다).
- 대시 평타 = 지나온 길의 적을 사슬로 쓸어 모아 대시가 끝난 자리 앞으로 모두 끌고 온다. 끌 수 없는 적(보스)은 피해만.
- 궁극기 = 여러 갈래 사슬을 사방으로 난사(첫 방출에 블러) -> 마지막에 맞은 적을 주인공 둘레로 끌어당긴다.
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


def setup(gaps, gauge=35, cards=(), player_x=300.0):
    import mutations
    room, p = tc.make_world(player_x)
    p.give_weapon('chain')
    for c in cards:
        mutations.give(p, c)
    tc.set_gauge(p, gauge)
    foes = []
    for gap in gaps:
        e = tc.freeze(tc.add_enemy('slum', p.x + gap, room, p))
        e.hp = e.max_hp = 1000
        foes.append(e)
    tc.step(5)
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    return room, p, foes


def swing_once(p, limit=90):
    """한 번 휘두르고 다음 공격이 가능해질 때까지 돌린다. 나간 휘두르기를 돌려준다."""
    assert p.request_attack()
    sw = p.weapon.swing
    assert sw is not None, '휘두르기가 나가지 않았다'
    for _ in range(limit):
        tc.step(1)
        if p.weapon.ready:
            break
    return sw


def lost(e):
    return e.max_hp - e.hp


# ----- 평타 3연타 -----
def test_three_swings_follow_three_different_paths():
    room, p, _ = setup([])
    s1, s2, s3 = swing_once(p), swing_once(p), swing_once(p)
    assert (s1.step, s2.step, s3.step) == (1, 2, 3)
    assert s1.sweep * s2.sweep < 0                                       # 2타는 1타와 반대쪽으로 돈다
    assert abs(s1.sweep) >= 90 and abs(s2.sweep) >= 90                   # 넓게 휘두른다 (일자가 아니다)
    assert abs(s3.sweep) >= 300                                          # 3타는 몸 둘레를 크게 한 바퀴
    assert s3.reach > 0 and s1.reach > config.PIPE_REACH * 1.6           # 철파이프보다 확실히 길다


def test_a_swing_hits_far_beyond_the_pipe_and_not_beyond_its_reach():
    room, p, (near, far) = setup([config.PIPE_REACH + 100, 900])
    sw = swing_once(p)
    assert lost(near) > 0                                                # 철파이프가 닿지 않는 거리
    assert lost(far) == 0 and sw.reach < 900


def test_the_first_swing_comes_down_and_the_second_goes_up():
    room, p, _ = setup([])
    s1, s2 = swing_once(p), swing_once(p)
    assert s1.start > 0 > s1.end                                         # 1타: 조준선 위에서 아래로 후려친다
    assert s2.start < 0 < s2.end                                         # 2타: 아래에서 위로 되돌려 올려친다


def test_the_finisher_circles_behind_then_throws_the_hook():
    room, p, (behind,) = setup([-200])
    swing_once(p)
    swing_once(p)
    hp_before = behind.hp
    assert p.request_attack()
    s3 = p.weapon.swing
    assert s3.step == 3
    thrown = False
    for _ in range(120):
        tc.step(1)
        if p.weapon.hook is not None:
            thrown = True
            break
    assert behind.hp < hp_before                                         # 한 바퀴 돌며 뒤쪽 적도 친다
    assert thrown                                                        # 돌린 뒤 조준 쪽으로 갈고리를 내리꽂는다


def test_swing_damage_stays_at_the_old_chain_level():
    old = config.CHAIN_DAMAGE * config.CHAIN_LASH_MULT                   # 예전 기본 사슬 한 방
    for m in config.CHAIN_SWING_MULT:
        assert config.CHAIN_DAMAGE * m <= old + 1e-9
    assert config.CHAIN_DAMAGE * config.CHAIN_SWING_MULT[0] * config.CHAIN_AIR_MULT <= old + 1e-9
    assert config.CHAIN_DAMAGE * config.CHAIN_SWEEP_MULT <= old + 1e-9


def test_swings_do_not_pass_through_walls():
    room, p = tc.make_world_with(tc.walled_room(), 14 * config.TILE + 30)
    p.give_weapon('chain')
    behind = tc.freeze(tc.add_enemy('slum', 16 * config.TILE + 60, room, p))
    behind.hp = behind.max_hp = 1000
    p.mouse_x, p.mouse_y = behind.center
    swing_once(p)
    assert behind.hp == 1000


# ----- 점프 평타 -----
def test_air_swing_is_one_big_swing_that_hits_harder():
    room, p, (e,) = setup([220])
    swing_once(p)
    ground = lost(e)
    room, p, (e,) = setup([220])
    p.on_ground = False
    p.state = 'JUMP'
    p.y += 30
    e.y = p.y
    assert p.request_attack()
    sw = p.weapon.swing
    assert sw.kind == 'air' and abs(sw.sweep) >= 240
    tc.step(30)
    assert lost(e) > 0
    assert abs(sw.damage - ground * config.CHAIN_AIR_MULT) < 1e-6


# ----- 대시 평타: 쓸어 당기기 -----
def dash_right(p):
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    p.request_dash()
    tc.step(2)
    assert p.state == 'DASH'


def wait_reel(p, limit=120):
    for _ in range(limit):
        tc.step(1)
        if p.weapon.hook is None and p.weapon.ready:
            return
    raise AssertionError('쓸어 당기기가 끝나지 않았다')


def test_dash_sweep_drags_everyone_passed_to_the_front_of_the_dash_end():
    room, p, (a, b) = setup([90, 220])
    dash_right(p)
    assert p.state == 'DASH'
    assert p.request_attack()                                           # 대시 중에 평타
    wait_reel(p)
    assert p.x > b.x - 200                                               # 대시는 끝까지 갔다
    for e in (a, b):
        assert lost(e) > 0, '지나온 적이 맞지 않았다'
        assert e.x > p.x and e.x - p.x < 220, (e.x, p.x)                # 대시가 끝난 자리 앞으로 끌려왔다


def test_dash_sweep_right_after_the_dash_also_drags_them_forward():
    room, p, (a,) = setup([120])
    dash_right(p)
    tc.step(12)                                                          # 대시가 끝났다 (DASH_ATTACK_WINDOW 안)
    assert p.state != 'DASH' and p.dash_window > 0
    assert p.request_attack()
    wait_reel(p)
    assert lost(a) > 0 and a.x > p.x and a.x - p.x < 220


def test_dash_sweep_cannot_drag_a_boss_but_hits_it():
    from boss import Boss
    room, p, _ = setup([])
    boss = Boss(p.x + 160, tc.FLOOR_Y, room, p)
    boss.stats = dict(boss.stats, speed=0.0, sight=0)
    boss.cooldown = 99.0
    game_world.add_object(boss, game_world.LAYER_ENEMY)
    tc.step(3)
    x0, hp0 = boss.x, boss.hp
    dash_right(p)
    p.request_attack()
    for _ in range(90):
        tc.step(1)
    assert boss.hp < hp0 and abs(boss.x - x0) < 4                        # 맞지만 끌려오지 않는다


def test_dash_sweep_ignores_enemies_off_the_path():
    room, p, (off,) = setup([150])
    off.y += 400                                                         # 대시 길에서 한참 위
    off.stats = dict(off.stats, gravity=0)
    dash_right(p)
    p.request_attack()
    wait_reel(p)
    assert off.hp == 1000


# ----- 궁극기 -----
def test_ultimate_sprays_chains_in_a_circle_with_a_blur_then_drags_them_around_me():
    import test_ultimate as tu
    room, p, (a, b, far), u = tu.cast('chain', [430, -430, 1300])
    blurs0 = len([o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'BlurSmear'])
    seen = {'spokes': 0, 'blur': 0}

    def each():
        seen['spokes'] = max(seen['spokes'], len(getattr(u, 'spokes', [])))
        seen['blur'] = max(seen['blur'], len([o for o in game_world.world[game_world.LAYER_EFFECT]
                                              if type(o).__name__ == 'BlurSmear']))
    tu.run_out_ultimate(each=each)
    assert seen['spokes'] >= 8                                           # 여러 갈래 사슬이 사방으로
    assert seen['blur'] > blurs0 or u.release_blur                       # 첫 방출에 블러
    assert a.x > p.x and b.x < p.x                                       # 양쪽 적이 제 쪽에서
    assert abs(a.x - p.x) < 200 and abs(b.x - p.x) < 200                 # 주인공 둘레로 끌려왔다
    assert abs(lost(a) - tu.budget(p)) < 1e-3                            # 피해 합은 다른 무기와 같다
    assert far.hp == far.max_hp


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
