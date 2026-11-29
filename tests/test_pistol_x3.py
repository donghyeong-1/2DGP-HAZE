"""X3 쌍권총 궁극기 다시 + 사격 손맛 보강 (2026-11-29 사용자 두 번째 요청). 창 없이: python tests/test_pistol_x3.py

사용자: "권총 궁극기도 제대로 반영안됨. 아직도 파이프 궁극기를 가져다 쓴 수준" / "궁극기 4무기 모두 메이플스토리 모든 캐릭터의
하이퍼스킬, 5차스킬을 참고하여 제작" (참고 정리는 docs/reference/X3_pistols.md).

궁극기 '기탄 포격' (예전 '일제 사격' v3를 대신한다): 네 단계, 철파이프의 마무리(FinisherCut: 화면 가로 빛줄기·실루엣·두 동강)를 쓰지 않는다.
  1. 조준 고정: 제자리에서 마우스 쪽으로 조준선이 뻗는다 (아직 쏘지 않는다)
  2. 난사: 두 총을 번갈아 PISTOL_ULT_SHOTS발, 점점 빨라진다. 굵은 기 탄(bullet-ki-xl), 쏠 때마다 총구 블러. 맞은 적에 기운 씨앗이 박힌다
  3. 기탄포: 두 총을 모아(총구에 기운이 모인다) 화면을 가로지르는 큰 기 탄 한 발 (ki-lance), 지나간 자리에 굵은 빛줄기
  4. 연쇄 폭발: 씨앗이 박힌 적이 가까운 순서로 하나씩 터진다
적 하나가 받는 피해 합은 다른 궁극기와 같다: 난사 중에는 많아야 ULT_HITS - 1번, 나머지는 폭발이 채운다 (기탄포에만 맞은 적도 합 그대로).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402


def _effects(name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


def _cast(gaps, aim=(400, 0)):
    room, p, foes = tu.stacked(90, 3, gaps, player_x=1300.0)
    tu.give(p, 'pistol')
    p.mouse_x, p.mouse_y = p.x + aim[0], p.center[1] + aim[1]
    assert p.request_attack() and tu.ultimates()
    return room, p, foes, tu.ultimates()[0]


def test_pistol_ultimate_has_its_own_finale_not_the_pipe_finisher():
    room, p, (a, b), u = _cast([260, 620])
    seen = set()

    def watch():
        for o in game_world.world[game_world.LAYER_EFFECT]:
            seen.add(type(o).__name__)
    tu.run_out_ultimate(each=watch)
    assert 'FinisherCut' not in seen and 'CutHalves' not in seen, seen     # 철파이프·처형의 마무리 연출을 쓰지 않는다
    assert {'KiSight', 'KiLance', 'KiSeed'} <= seen, seen                     # 쌍권총만의 조준선·기탄포·씨앗
    assert u.detonated == 2                                                  # 맞은 둘이 하나씩 터졌다


def test_phases_lock_then_accelerating_barrage_then_one_lance():
    room, p, (a,), u = _cast([400])
    shot_times, lance_times = [], []
    bolts, lances = [], []                                                   # 객체를 붙잡아 둔다 (사라진 탄의 id를 새 탄이 받을 수 있다)

    def watch():
        for o in _effects('KiBolt'):
            if not any(o is b for b in bolts):
                bolts.append(o)
                shot_times.append(u.time)
        for o in _effects('KiLance'):
            if not any(o is b for b in lances):
                lances.append(o)
                lance_times.append(u.time)
    tu.run_out_ultimate(each=watch)
    assert len(bolts) == config.PISTOL_ULT_SHOTS and len(lances) == 1
    assert shot_times[0] >= config.PISTOL_ULT_LOCK - 1e-6                    # 조준 고정 동안은 쏘지 않는다
    gaps = [t1 - t0 for t0, t1 in zip(shot_times, shot_times[1:])]
    assert gaps[-1] < gaps[0] * 0.75, gaps                                    # 점점 빨라진다
    assert lance_times[0] > shot_times[-1] + config.PISTOL_ULT_HOLD * 0.8     # 마지막 난사 뒤 모으고 나서 기탄포


def test_lock_shows_an_aim_line_toward_the_cursor_before_any_shot():
    room, p, (a,), u = _cast([400], aim=(300, 200))
    tc.step(3)
    (sight,) = _effects('KiSight')
    assert not _effects('KiBolt')
    assert sight.dx > 0.5 and sight.dy > 0.3                                  # 마우스(오른쪽 위) 쪽


def test_bolts_are_thick_and_leave_a_trail_across_the_screen():
    room, p, (a,), u = _cast([400])
    seen = {}

    def watch():
        for o in _effects('KiBolt'):
            seen['bolt'] = o
        for o in _effects('KiLance'):
            seen['lance'] = o
        seen['trails'] = max(seen.get('trails', 0), len(_effects('RailTrail')))
    tu.run_out_ultimate(each=watch)
    assert seen['bolt'].SHEET == 'bullet-ki-xl' and seen['lance'].SHEET == 'ki-lance'
    assert config.PISTOL_ULT_HB >= 56 and config.PISTOL_ULT_LANCE_HB > config.PISTOL_ULT_HB
    assert config.PISTOL_ULT_LANCE_RANGE >= config.SCREEN_W                   # 화면을 가로지른다
    assert seen['trails'] >= 1
    root = os.path.join(HERE, '..', 'assets', 'effects')
    for name in ('bullet-ki-xl', 'ki-lance', 'ki-seed', 'ki-gather'):
        assert os.path.exists(os.path.join(root, name + '.png')), name


def test_every_struck_enemy_gets_exactly_the_ultimate_budget_and_barrage_leaves_room():
    room, p, (a, b, behind), u = _cast([200, 700, -500])
    before_lance = {}

    def watch():
        if _effects('KiLance') and not before_lance:
            before_lance['a'] = a.max_hp - a.hp
            assert max(u.counts.values()) <= config.ULT_HITS - 1               # 난사 중에는 ULT_HITS - 1번까지
    tu.run_out_ultimate(each=watch)
    assert 0 < before_lance['a'] < tu.budget(p)                               # 난사만으로는 합을 채우지 않는다 (폭발이 채운다)
    for e in (a, b):
        assert abs((e.max_hp - e.hp) - tu.budget(p)) < 1e-3, (e.max_hp - e.hp, tu.budget(p))
    assert behind.hp == behind.max_hp


def test_enemy_hit_only_by_the_lance_still_gets_the_full_budget():
    room, p, (a,), u = _cast([450], aim=(0, 500))                            # 난사는 위로 (적을 비킨다)

    def watch():
        if u.shots >= config.PISTOL_ULT_SHOTS:                                # 기탄포 직전에 적 쪽으로 돌린다
            p.mouse_x, p.mouse_y = a.center
    tu.run_out_ultimate(each=watch)
    assert u.counts.get(id(a), 0) == 0
    assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3


def test_hero_stays_put_and_invulnerable_for_the_whole_ultimate():
    room, p, (a,), u = _cast([400])
    x0, y0 = p.x, p.y
    p.right = True
    low = [99.0]

    def watch():
        if tu.ultimates():
            low[0] = min(low[0], p.invuln_left)
    tu.run_out_ultimate(each=watch)
    assert abs(p.x - x0) < 4 and abs(p.y - y0) < 4
    assert low[0] > 0


# ----- 처음 요청 줄별 확인에서 나온 것 -----
def test_charge_shot_flies_from_the_muzzle_to_the_cursor():
    """'지금 마우스 방향으로 총알이 제대로 발사 안됨': W-C가 평타는 고쳤지만 차징 한 발(W-A)은 몸 기준 방향을 총구에서 쏘고 있었다."""
    for aim in ((380, 0), (300, -60), (250, 220)):
        room, p = tc.make_world(600.0)
        p.give_weapon('pistol')
        tc.set_gauge(p, 35)
        p.mouse_x, p.mouse_y = p.center[0] + aim[0], p.center[1] + aim[1]
        p.weapon.charge_attack()
        (b,) = [o for o in _effects('Bullet')]
        want = math.atan2(p.mouse_y - b.y, p.mouse_x - b.x)
        got = math.atan2(b.dy, b.dx)
        assert abs((math.degrees(want - got) + 180) % 360 - 180) < 1.0, (aim, b.dx, b.dy)


def test_each_shot_kicks_the_camera_visibly():
    """참고(Nuclear Throne 권총: 320x240 화면에서 조준 반대로 6px): 1080 화면에서 3px은 보이지 않는다."""
    room, p = tc.make_world(600.0)
    p.give_weapon('pistol')
    tc.set_gauge(p, 35)
    effects.reset()
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    p.weapon.cooldown = 0
    assert p.weapon.try_attack()
    kx, _ky = effects.kick_offset()
    assert kx <= -6


def test_bullet_hitting_a_wall_leaves_a_mark_for_a_while():
    """참고(Vlambeer '영속성', Good Robot 탄흔): 벽에 맞은 탄은 작은 불꽃과 잠깐 남는 탄흔."""
    room, p = tc.make_world(600.0)
    p.give_weapon('pistol')
    tc.set_gauge(p, 35)
    p.mouse_x, p.mouse_y = p.x - 2000, p.center[1]                            # 왼쪽 벽으로
    p.weapon.cooldown = 0
    assert p.weapon.try_attack()
    for _ in range(60):
        tc.step(1)
        if _effects('BulletHole'):
            break
    (hole,) = _effects('BulletHole')
    tc.step(60)
    assert _effects('BulletHole')                                             # 1초 뒤에도 남아 있다


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
