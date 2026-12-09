"""K4-fix 철파이프 마무리 순서·쳐든 호 예비·난타 주먹 겹침 (2026-12-10). 창 없이: python tests/test_k4fix.py

지휘 쪽이 K4 비교판을 원래 크기로 보고 찾은 흠:
- 철파이프 마무리: 찍는 순간 공통 광역 폭발(ult-nova)과 마지막 타격의 큰 별 섬광이 새 호·분출을 덮는다.
  -> 호가 바닥에 닿은 장면(k4-pipe-arc 6장)이 먼저 2~3프레임 읽히고, 그다음에 섬광·분출. 폭발은 분출 뒤에 짧게,
     자국이 터질 때의 별 섬광은 작은 것으로 (이 궁극기만. 다른 궁극기의 _deal은 그대로). 전체 시간·피해는 그대로.
- 쳐든 호 예비(k4-pipe-raise)가 화면 위에서 잘린다 -> 주인공이 화면 높이 있어도 끝이 화면 안에 들어오는 각도를 고른다.
- 난타 주먹이 셋씩 한자리에 겹쳐 주황 덩어리가 된다 -> 한 프레임에 같은 자리(반경 FIST_NEAR)에 셋이 겹치지 않는다. 크기·각도가 섞인다.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import weapon  # noqa: E402
import test_ultimate as tu  # noqa: E402
import test_k3_ults as k3  # noqa: E402
from test_k4_ults import _draw_ult  # noqa: E402


class Timeline:
    """그리기·띄우기·별 섬광을 프레임 번호와 함께 적는다."""

    def __enter__(self):
        self.frame = 0
        self.log = []
        self._spawn, self._sheet, self._flare = effects.spawn, effects.draw_sheet_frame, effects.spawn_flare
        self._quick = effects.spawn_quick

        def quick(name, x, y, duration):
            self.log.append(('spawn', self.frame, name, 0, x, y, duration))
            return self._quick(name, x, y, duration)

        def spawn(name, x, y, flip=False, duration=0.35, variant=0):
            self.log.append(('spawn', self.frame, name, variant, x, y, duration))
            return self._spawn(name, x, y, flip, duration, variant)

        def sheet(name, x, y, t, flip=False, variant=0, glow=1.0, color=None):
            self.log.append(('draw', self.frame, name, variant, x, y, t))

        def flare(x, y, color, big=False, line=False, small=False):
            self.log.append(('flare', self.frame, 'small' if small else 'big', 0, x, y, 0))
            return self._flare(x, y, color, big=big, line=line, small=small)
        effects.spawn, effects.draw_sheet_frame, effects.spawn_flare = spawn, sheet, flare
        effects.spawn_quick = quick
        return self

    def __exit__(self, *exc):
        effects.spawn, effects.draw_sheet_frame, effects.spawn_flare = self._spawn, self._sheet, self._flare
        effects.spawn_quick = self._quick

    def each(self, u):
        draw = _draw_ult(u)

        def f():
            draw()
            self.frame += 1
        return f

    def first(self, kind, name):
        return next((e for e in self.log if e[0] == kind and e[2] == name), None)


# ===== 철파이프 마무리 순서 =====
def test_pipe_arc_contact_reads_before_flash_and_eruption():
    with Timeline() as tl:
        room, p, (a,), u = tu.cast('pipe', [260], player_x=1000.0)
        k3._run_out(each=tl.each(u))
    erupt = tl.first('spawn', 'k4-pipe-erupt')
    assert erupt is not None
    contact = [e for e in tl.log if e[0] == 'draw' and e[2] == 'k4-pipe-arc' and int(e[6] * weapon.GiantPipe.FRAMES) == 6
               and e[1] < erupt[1]]
    frames = sorted(set(e[1] for e in contact))
    assert len(frames) >= 2, ('찍힌 호(6장)가 분출보다 먼저 2프레임 이상 보인다', frames, erupt[1])
    assert abs(config.PIPE_ULT_CONTACT + config.PIPE_ULT_SLAM_STOP - 0.12) < 1e-9, '닿음 + 정지 = 예전 정지 0.12초 (전체 시간 그대로)'
    assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3


def test_pipe_finale_nova_sits_behind_the_eruption_and_is_short():
    with Timeline() as tl:
        room, p, (a,), u = tu.cast('pipe', [260], player_x=1000.0)
        k3._run_out(each=tl.each(u))
    spawns = [e for e in tl.log if e[0] == 'spawn']
    erupt_i = next(i for i, e in enumerate(spawns) if e[2] == 'k4-pipe-erupt')
    novas = [(i, e) for i, e in enumerate(spawns) if e[2] == 'ult-nova-pipe']
    last_i, last = novas[-1]
    assert last_i < erupt_i, '마무리의 공통 폭발은 분출보다 먼저 띄워 분출 뒤에 그려진다'
    assert last[6] <= config.PIPE_ULT_NOVA_TIME + 1e-9 and config.PIPE_ULT_NOVA_TIME <= 0.32
    assert u.nova_count >= 2


def test_pipe_mark_bursts_use_softs_only():
    with Timeline() as tl:
        room, p, foes, u = tu.cast('pipe', [220, -300], player_x=900.0)
        k3._run_out(each=tl.each(u))
    slam = tl.first('spawn', 'k4-pipe-erupt')[1]
    after = [e for e in tl.log if e[0] == 'flare' and e[1] >= slam]
    assert after, '자국이 터질 때 별 섬광은 남는다'
    assert all(e[2] == 'small' for e in after), after


def test_other_ults_keep_the_big_last_hit_flare():
    with Timeline() as tl:
        room, p, foes, u = tu.cast('pistol', [220], player_x=900.0)
        k3._run_out(each=tl.each(u))
    assert any(e[0] == 'flare' and e[2] == 'big' for e in tl.log)


# ===== 쳐든 호 예비 =====
def _raise_tip_top(g, variant):
    import camera
    ult = g.ult
    p = ult.weapon.owner
    hx, hy = p.x + ult.side * 6, p.y + weapon.PipeUlt.HAND
    a = math.radians(weapon.GiantPipe.RAISE_ANGLES[variant])
    return camera.to_screen(hx, hy + config.PIPE_ULT_GIANT * math.sin(a))[1]


def test_raised_pipe_stays_on_screen_even_when_the_hero_is_high():
    import camera
    room, p, (a,), u = tu.cast('pipe', [260], player_x=1000.0)
    seen = []
    with Timeline() as tl:
        def each():
            g = getattr(u, 'giant', None)
            if g is not None and u.phase in ('rise', 'hang'):
                for lift in (0, 300, 600):                             # 주인공이 화면 아래·가운데·위에 있을 때
                    camera.x, camera.y = p.x - config.SCREEN_W / 2, p.y - 200 - lift
                    tl.log.clear()
                    g.draw()
                    d = [e for e in tl.log if e[2] == 'k4-pipe-raise']
                    assert d, '쳐든 동안은 예비 시트를 그린다'
                    v = d[-1][3]
                    seen.append((lift, v, _raise_tip_top(g, v)))
        k3._run_out(each=each)
    assert seen
    for lift, v, top in seen:
        assert top <= config.SCREEN_H - weapon.GiantPipe.RAISE_MARGIN + 1, (lift, v, top)
    assert len(set(v for _, v, _ in seen)) >= 2, '높이에 따라 다른 각도를 고른다'


# ===== 난타 주먹 =====
def test_barrage_fists_never_stack_three_in_one_spot():
    with Timeline() as tl:
        room, p, foes, u = tu.cast('gauntlet', [300, 340, -260], player_x=900.0)
        k3._run_out(each=tl.each(u))
    by_frame = {}
    for e in tl.log:
        if e[0] == 'draw' and e[2] == 'k4-fist':
            by_frame.setdefault(e[1], []).append((e[4], e[5], e[3]))
    assert by_frame
    near = weapon.FistsUlt.FIST_NEAR
    for f, fists in by_frame.items():
        for x, y, _ in fists:
            crowd = sum(1 for x2, y2, _ in fists if math.hypot(x2 - x, y2 - y) < near)
            assert crowd <= 2, (f, crowd, fists)
    variants = set(v for fs in by_frame.values() for _, _, v in fs)
    sizes = set(v // 8 for v in variants)
    assert len(sizes) >= 2, ('크기가 섞인다', variants)
    assert len(set(v % 8 for v in variants)) >= 5, ('각도가 섞인다', variants)


def test_barrage_hit_count_and_damage_unchanged():
    room, p, (a,), u = tu.cast('gauntlet', [300], player_x=900.0)
    k3._run_out()
    assert u.hits == config.ULT_FISTS_VOLLEYS * config.ULT_FISTS_PER_VOLLEY
    assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3


def test_barrage_enemy_flashes_white_only_every_third_hit():
    """난타 내내 적이 하얗게 번쩍이면 흰 덩어리 위에서 주먹 모양이 묻힌다: 세 번에 한 번만 (1, 4, 7...번째)."""
    import test_combat as tc
    room, p, (a,), u = tu.cast('gauntlet', [300], player_x=900.0)
    seen = {True: 0, False: 0}
    for _ in range(900):
        if not tu.ultimates():
            break
        before = u.hits_on.get(id(a), 0) if u.started else 0
        a.flash = 0.0
        effects.hit_stop_left = 0.0
        tc.step(1)
        after = u.hits_on.get(id(a), 0) if u.started else 0
        if after == before + 1:
            assert (a.flash > 0) == (after % 3 == 1), (after, a.flash)
            seen[after % 3 == 1] += 1
    assert seen[True] and seen[False], seen

if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
