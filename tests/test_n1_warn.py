"""N1 (2026-12-11) 공격 예고(노랑) 다시 만들기: 그림은 바뀌어도 판정·예고 시간은 그대로이고, 몸 전체 노란 깜빡임은 없어진다.

사용자(12/11): "보스 공격 전에 나오는 노란색 효과 개선하자."
- 예고 중 몸 색(틴트)은 바꾸지 않는다 (빈틈의 푸른 회색과 헷갈리지 않게, 노랑은 테두리·손에 맺히는 기운으로).
- 보스는 모든 패턴 예고에 머리 위 '!'가 뜬다 (크래셔·아크는 move가 아닌 pattern을 써서 예전에는 없었다).
- 예고 그림의 세 박자: 진행 -> 마지막 0.1초 잠김.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
from enemy import Enemy  # noqa: E402
from player import Player  # noqa: E402

DT = 1 / 60


def step(n):
    for _ in range(n):
        game_world.update(DT)


def arena():
    import balance_sim
    game_world.clear()
    effects.reset()
    room = balance_sim.arena()
    floor = float(2 * config.TILE)
    p = Player(6 * config.TILE, floor, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return room, p, floor


def test_windup_no_longer_tints_the_whole_body_yellow():
    room, p, floor = arena()
    e = Enemy('guard', p.x + 300, floor, room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    e.state, e.move = 'ATTACK', 'heavy'
    for t in (0.0, 0.05, 0.1, 0.2):
        e.attack_time = t
        assert e._tint() is None, t                         # 예고는 테두리 빛·손의 기운으로 (몸 색은 그대로)
    e.state = 'OPEN'
    assert e._tint() == config.ENEMY_OPENING_TINT            # 빈틈의 푸른 회색은 그대로


def test_boss_patterns_all_show_the_bang_during_windup():
    from ark import Ark
    from boss import Boss
    room, p, floor = arena()
    for cls, pattern in ((Boss, 'smash'), (Boss, 'rubble'), (Ark, 'barrage'), (Ark, 'field')):
        b = cls(p.x + 500, floor, room, p)
        b.state, b.pattern, b.attack_time = 'ATTACK', pattern, 0.0
        if cls is Ark:
            b.teleported = True
        assert b.telegraph() is not None, (cls.__name__, pattern)
        b.attack_time = b._windup_time() + 0.01
        assert b.telegraph() is None, (cls.__name__, pattern)


def test_warn_stage_ends_with_a_short_lock():
    import warn_fx
    assert warn_fx.stage(0.0, 1.0)[0] == 'prog'
    assert warn_fx.stage(0.85, 1.0) == ('prog', 0.85 / 0.9)
    assert warn_fx.stage(0.95, 1.0)[0] == 'lock'
    assert warn_fx.stage(0.1, 0.12)[0] == 'lock'             # 아주 짧은 예고: 잠김은 길이의 절반까지만
    assert warn_fx.stage(0.05, 0.12)[0] == 'prog'


def test_warn_strip_picks_the_nearest_color_row():
    import warn_fx
    assert warn_fx.strip_row(config.FALL_WARN_COLOR) == 0
    assert warn_fx.strip_row((255, 80, 60)) == 1
    assert warn_fx.strip_row((120, 240, 255)) == 2


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok', name)
