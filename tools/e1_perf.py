"""E1 길찾기 성능: 잠긴 방에 일반 적 20마리를 세우고 game_world.update 한 번(1/60초)의 시간을 잰다 (창 없음).

  python tools/e1_perf.py [--room hall_01] [--frames 600]

처음 한 번(그래프 만들기 포함)과 그 뒤 평균·95% 값을 찍는다. 주인공은 테스트 모드(무적)로 방을 좌우로 뛰어다닌다.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
from room import Room  # noqa: E402

KINDS = ['slum', 'hound', 'guard', 'thrower', 'rat', 'knight', 'cart', 'shaman', 'drone', 'slum',
         'hound', 'guard', 'rat', 'slum', 'knight', 'thrower', 'hound', 'slum', 'drone', 'guard']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--room', default='hall_01')
    ap.add_argument('--frames', type=int, default=600)
    a = ap.parse_args()
    import enemy_kinds
    from player import Player
    options.test_mode = True
    game_world.clear()
    effects.reset()
    room = Room.load(a.room, links=('L', 'R'))
    room.locked = True
    x0, y0 = room.spawn
    p = Player(x0, y0, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    spawns = room.enemy_spawns or [(x0, y0, None)]
    for i, kind in enumerate(KINDS):
        sx, sy, _k = spawns[i % len(spawns)]
        e = enemy_kinds.make(kind, sx + (i // len(spawns)) * 70, sy, room, p)
        game_world.add_object(e, game_world.LAYER_ENEMY)
    times = []
    d = 1
    for i in range(a.frames):
        if p.x < 3 * config.TILE:
            d = 1
        elif p.x > room.width - 3 * config.TILE:
            d = -1
        p.right, p.left = d > 0, d < 0
        if i % 90 == 0:
            p.request_jump()
        t = time.perf_counter()
        game_world.update(1 / 60)
        times.append((time.perf_counter() - t) * 1000)
    rest = sorted(times[1:])
    alive = sum(1 for e in game_world.world[game_world.LAYER_ENEMY] if getattr(e, 'alive', False))
    print(f'{a.room}: 적 {len(KINDS)} (살아 있음 {alive}), 프레임 {a.frames}')
    print(f'  첫 프레임 {times[0]:.1f}ms, 평균 {sum(rest) / len(rest):.2f}ms, 95% {rest[int(len(rest) * 0.95)]:.2f}ms, '
          f'최대 {rest[-1]:.1f}ms')


if __name__ == '__main__':
    main()
