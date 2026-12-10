"""B1 (2026-12-11) 원형의 검 궁극기 '진홍 심판'을 1·2단계와 다른 기술로. 창 없이: python tests/test_b1_ult.py

사용자 (12/11) "궁극기랑 강화단계에 따른 스킬들의 차별점을 만들어라 ... 메이플 스토리 하이퍼스킬이나 5차스킬을 참고해".
참고 docs/reference/B1_blades.md (Adele 테리토리·인피니트·루인, Kaiser 블레이드폴).
- 화면 안의 적 모두(최대 ULT['targets'])에게: 머리 위에 수십 자루(ULT['sky'])가 맺혔다가 네 번 쏟아지고, 대검이 떨어진다
- 적 하나가 받는 합은 다른 궁극기와 같다 (4 x 0.15 + 0.4), 보스는 상한(ULT_BOSS_CAP)까지
- 화면 밖 적은 맞지 않는다
- 시전 정지 중(update 전) 그리기, 도중 방 이동·죽음, 적 없음, 공중, 대상이 도중에 죽음에서 꺼지지 않는다
- 대검은 주인공 것(b1_greatblade): 보스 N-00의 대검 그림(origin_greatblade)을 쓰지 않는다
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402
from test_b1_ladder import no_window  # noqa: E402


def test_ultimate_rains_on_every_enemy_on_screen_and_keeps_the_total():
    room, p, foes, u = tu.cast('blades', [300, -500, 700])
    tu.run_out_ultimate()
    tc.step(20)
    got = [e.max_hp - e.hp for e in foes]
    room2, p2, (e2,), u2 = tu.cast('pipe', [300])
    tu.run_out_ultimate()
    tc.step(20)
    one = e2.max_hp - e2.hp
    for g in got:                                                      # 화면 안 셋 모두 같은 합 (다른 궁극기 한 적 몫과 같다)
        assert abs(g - one) < 1e-6, (got, one)


def test_ultimate_far_enemy_off_screen_is_not_hit():
    room, p, (near, far), u = tu.cast('blades', [300, 1400])
    tu.run_out_ultimate()
    tc.step(20)
    assert near.max_hp - near.hp > 0 and far.max_hp - far.hp == 0


def test_rain_falls_in_waves_before_the_great_blade():
    import blades
    room, p, (e,), u = tu.cast('blades', [300])
    seen = []
    last = [e.hp]

    def each():
        if e.hp < last[0] - 1e-9:
            seen.append(u.time)
        last[0] = e.hp
    tu.run_out_ultimate(each=each)
    waves = [t for t in seen if t < blades.ULT['great'][1] - 1e-6]
    assert len(waves) == len(blades.ULT['rain']), seen                 # 네 번 쏟아진다
    assert len(seen) == len(waves) + 1, seen                           # 그리고 대검 한 번
    assert blades.ULT['sky'] >= 24                                     # 하늘에 맺히는 검은 수십 자루 (1단계 6, 2단계 6 x 두 바퀴와 갈린다)


def test_boss_is_capped():
    from boss import Boss
    room, p, _ = tu.stacked(99, 3, [])
    tu.give(p, 'blades')
    tc.set_gauge(p, 99)
    boss = Boss(p.x + 250, tu.FLOOR, room, p)
    boss.stats = dict(boss.stats, speed=0.0, sight=0)
    boss.cooldown = 99.0
    game_world.add_object(boss, game_world.LAYER_ENEMY)
    p.attack_bonus = 50.0
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    x0 = boss.x
    p.request_attack()
    tu.run_out_ultimate()
    tc.step(20)
    dealt = boss.max_hp - boss.hp
    assert boss.alive and 0 < dealt <= boss.max_hp * config.ULT_BOSS_CAP + 1e-6, dealt
    assert abs(boss.x - x0) < 40


def test_great_blade_is_the_heros_not_the_boss():
    import sprites
    drawn = set()
    real = sprites.draw

    def spy(name, *a, **k):
        drawn.add(name)
    with no_window():
        sprites.draw = spy
        try:
            room, p, foes, u = tu.cast('blades', [300, 600])
            tu.run_out_ultimate(each=lambda: u.draw())
        finally:
            sprites.draw = real
    assert 'b1_greatblade' in drawn and 'origin_greatblade' not in drawn, drawn
    assert any(n.startswith('blades_blade_') for n in drawn), drawn    # 하늘의 검


def test_ultimate_survives_bad_timing():
    with no_window():
        _ultimate_survives_bad_timing()


def _ultimate_survives_bad_timing():
    for what in ('room', 'death', 'empty', 'air', 'target_dies'):
        gaps = [] if what == 'empty' else [300, 420]
        room, p, foes = tu.stacked(90, 3, gaps)
        tu.give(p, 'blades')
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        if what == 'air':
            p.y += 400
            p.on_ground = False
            p.state = 'FALL'
            p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        assert p.request_attack()
        u = tu.ultimates()[0]
        u.draw()                                                       # 시전 정지 중 (_start 전)
        for k in range(150):
            if k == 30:
                if what == 'room':
                    p.on_room_change()
                elif what == 'death':
                    p.no_death = False
                    p.invuln_left = p.steady_left = 0.0
                    p.hp = 1
                    p.take_hit(10 ** 6, source='test')
                elif what == 'target_dies':
                    foes[0].take_damage(10 ** 7, from_x=p.x)
            effects.hit_stop_left = 0.0
            tc.step(1)
            for x in list(game_world.world[game_world.LAYER_EFFECT]):
                x.draw()
        assert not tu.ultimates(), what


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
            import traceback
            traceback.print_exc()
            print('FAIL', name, '-', type(ex).__name__, ex)
    print(f'{len(tests) - failed}/{len(tests)} 통과')
    sys.exit(1 if failed else 0)
