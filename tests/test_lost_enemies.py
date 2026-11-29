"""Y1 (2026-11-29) '남은 적 N인데 화면에 적이 없고 문이 안 열린다' 안전장치. 창 없이: python tests/test_lost_enemies.py

사용자(2스테이지=구역 2): 방에 들어서자마자 오른쪽 위 '남은 적 N'은 남았는데 화면에 적이 없다. 재현은 못 했고(docs/opus/TASKS.md Y1),
지휘 쪽 결정대로 아래 셋을 넣는다.
- 화살표: 잠긴 방에서 보이는 적이 하나도 없으면(모두 화면 밖이거나 위쪽 HUD 띠 밑) 남은 수·큰 방과 상관없이 화살표를 띄운다.
  몸이 위쪽 HUD 띠(체력·게이지·미니맵) 밑에 있는 적은 화면 밖으로 쳐서 위쪽 화살표를 받는다.
- 구출: 잠긴 방에서 살아 있는 적(보스 제외)이 방 밖이나 벽 속에 LOST_RESCUE_TIME 넘게 있으면 가까운 빈자리로 옮긴다.
- 드론 스폰: 바닥 스폰 칸에서 띄워 시작할 때 천장(벽)에 박히지 않게 위쪽 빈 높이만큼만 띄운다 (shaft_09 맨 윗칸).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import offscreen  # noqa: E402
import room as room_mod  # noqa: E402
import test_stage as ts  # noqa: E402
from room import Room  # noqa: E402

W, H = config.SCREEN_W, config.SCREEN_H


class Foe:
    def __init__(self, x, y, alive=True):
        self.x, self.y, self.alive = x, y, alive

    @property
    def center(self):
        return self.x, self.y + 40


class LockedRoom:
    locked = True


class FakeStage:
    def __init__(self, n):
        self.room, self.n, self.coord = LockedRoom(), n, (0, 0)

    def is_big(self, c):
        return False

    def enemy_count(self):
        return self.n


def test_arrows_show_when_no_enemy_is_visible_even_with_many_left():
    far = [Foe(3000 + i * 200, 300) for i in range(5)]                 # 다섯 모두 오른쪽 화면 밖
    st = FakeStage(len(far))
    assert not offscreen.active(st)                                    # 예전 규칙: 넷 이상 + 큰 방 아님 -> 없음
    assert offscreen.active(st, far, (0, 0))                           # 보이는 적이 없다 -> 띄운다
    near = far + [Foe(800, 300)]                                       # 화면 안에 하나라도 보이면 예전 규칙 그대로
    assert not offscreen.active(FakeStage(len(near)), near, (0, 0))


def test_enemy_under_the_top_hud_band_gets_an_up_marker():
    foe = Foe(1700, H - 120)                                           # 발이 화면 안이지만 몸은 미니맵·게이지 띠 밑
    got = offscreen.markers([foe], (0, 0), (W / 2, H / 2))
    assert len(got) == 1 and got[0][2] == 'u', got
    assert offscreen.active(FakeStage(5), [foe] * 5, (0, 0))
    assert offscreen.markers([Foe(1700, 300)], (0, 0), (W / 2, H / 2)) == []      # 띠 아래면 그대로 화면 안


def _shaft_top_spawn():
    room = Room.load('shaft_09')
    top = max(room.enemy_spawns, key=lambda s: s[1])                   # 맨 위 스폰 칸 (천장 바로 아래)
    return room, top


def test_drone_does_not_start_inside_the_ceiling():
    import enemy_kinds
    room, (x, y, _k) = _shaft_top_spawn()
    d = enemy_kinds.make('drone', x, y, room, None)
    left, bottom, right, top = d.rect()
    for px in (left + 1, d.x, right - 1):
        for py in (bottom + 1, (bottom + top) / 2, top - 1):
            assert room.tile_at_world(px, py) != room_mod.SOLID, (px, py, d.y)
    assert d.y > y                                                     # 그래도 바닥에서는 떠서 시작한다


def _locked_stage():
    st, p = ts.make_stage(3, 'stage2')
    for c in sorted(st.layout):
        if st.type_of(c) == 'combat':
            st.enter_room(c, 'L')
            break
    foes = [e for e in game_world.world[game_world.LAYER_ENEMY] if e.alive]
    assert st.room.locked and foes
    return st, p, foes


def _in_wall(room, e):
    return room.tile_at_world(e.x, e.y + e.hb_h / 2) == room_mod.SOLID


def _inside(room, e):
    return 0 <= e.x <= room.width and 0 <= e.y <= room.height


def test_enemy_outside_the_room_is_brought_back():
    st, p, foes = _locked_stage()
    e = foes[0]
    e.x, e.y, e.vx, e.vy = -900.0, -900.0, 0.0, 0.0
    for _ in range(int((config.LOST_RESCUE_TIME + 0.5) * 60)):
        st.update()                                                    # stage.update만: 적은 스스로 움직이지 않는다
    assert _inside(st.room, e) and not _in_wall(st.room, e), (e.x, e.y)


def test_enemy_stuck_in_a_wall_is_moved_to_open_space():
    st, p, foes = _locked_stage()
    room = st.room
    e = next(f for f in foes if f.kind != 'eye')
    e.x, e.y = config.TILE * 0.5, room.height - config.TILE * 1.5        # 왼쪽 위 구석 벽 속
    assert _in_wall(room, e)
    for _ in range(int((config.LOST_RESCUE_TIME + 0.5) * 60)):
        st.update()
    assert not _in_wall(room, e) and _inside(room, e), (e.x, e.y)


def test_brief_trips_outside_are_left_alone():
    st, p, foes = _locked_stage()
    e = foes[0]
    e.x, e.y = -300.0, 200.0
    for _ in range(int(config.LOST_RESCUE_TIME * 60) - 10):
        st.update()
    assert e.x == -300.0                                               # 잠깐(띄우기·날아감)은 건드리지 않는다


def test_wall_walkers_and_wall_mounted_enemies_stay_put():
    import enemy_kinds
    st, p, foes = _locked_stage()
    room = st.room
    x, y = config.TILE * 0.5, room.height - config.TILE * 1.5
    for kind in ('wraith', 'eye'):
        e = enemy_kinds.make(kind, 600, 200, room, p)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        e.x, e.y = x, y                                                # 망령은 벽을 지나다니고, 감시 눈은 벽에 붙는다
        for _ in range(int((config.LOST_RESCUE_TIME + 0.5) * 60)):
            st.update()
        assert (e.x, e.y) == (x, y), kind


def test_bosses_are_never_moved():
    st, p, foes = _locked_stage()
    e = foes[0]
    e.BOSS = True
    e.x, e.y = -900.0, -900.0
    for _ in range(int((config.LOST_RESCUE_TIME + 0.5) * 60)):
        st.update()
    assert (e.x, e.y) == (-900.0, -900.0)


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
