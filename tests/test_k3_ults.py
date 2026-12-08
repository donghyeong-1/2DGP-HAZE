"""K3 궁극기 개편 (2026-12-09). 창 없이: python tests/test_k3_ults.py

사용자(12/9): "건틀릿이랑 파이프 궁극기도 개편하고 싶다. 파이프, 건틀릿 지금 대쉬 처형이랑 비슷한 느낌이거나 너무 단조로움.
메이플 스토리 하이퍼나 5차 스킬보고 반영해서 제작하자." 지휘 쪽이 보여 준 안에서 고른 것:
- 철파이프 '지금 것을 다듬기': 순간이동 난무는 그대로, 베기마다 적 몸에 베인 자국이 쌓이고, 제자리로 돌아와 솟구쳐 거대한
  헤이즈 파이프로 내려찍는다 -> 바닥이 갈라지며 헤이즈 기둥이 좌우로 차례차례 솟고, 기둥이 지나가며 자국이 터진다.
- 건틀릿 '천 개의 주먹': 이동하지 않는다. 화면 안의 적마다 헤이즈 주먹이 쏟아지고(점점 빨라짐, 'N 연타'),
  정적 뒤 하늘에서 거대한 주먹이 적이 몰린 곳(보스 우선)에 떨어져 바닥 충격파가 좌우로 퍼진다.
- 컷인·멈춤 '짧게만 허용': 시전 순간 0.3초 안쪽의 정지와 어두워짐, 마무리 순간 정지. 화면을 가리는 컷인 그림은 없다.
공통 규칙(적 하나가 받는 피해 합·보스 상한·무적·게이지 안 오름·궁극기 각성)은 그대로.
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

FPS = 60
WEAPONS = ('pipe', 'gauntlet')


def frames(seconds):
    return int(round(seconds * FPS))


def _of(name, layer=None):
    layers = [layer] if layer is not None else [game_world.LAYER_EFFECT, game_world.LAYER_UI, game_world.LAYER_TILES]
    return [o for lay in layers for o in game_world.world[lay] if type(o).__name__ == name]


def _watch(seen):
    def each():
        for layer in (game_world.LAYER_EFFECT, game_world.LAYER_UI, game_world.LAYER_TILES):
            for o in game_world.world[layer]:
                bucket = seen.setdefault(type(o).__name__, [])
                if o not in bucket:
                    bucket.append(o)
    return each


def _chain(*fns):
    def each():
        for f in fns:
            f()
    return each


def _run_out(each=None, limit=900):
    tu.run_out_ultimate(limit=limit, each=each)


# ===== 공통 =====
def test_names():
    import weapon
    assert weapon.ULT_NAMES['gauntlet'] == '천 개의 주먹'
    assert weapon.ULT_NAMES['pipe'] == '안개 난무'
    assert config.ULT_GAUNTLET_STYLE == 'fists' and config.PIPE_ULT_FINALE == 'slam'


def test_cast_freezes_briefly_and_dims_without_a_cutin():
    for wid in WEAPONS:
        room, p, foes, u = tu.cast(wid, [300])
        assert 0 < effects.hit_stop_left <= 0.3, (wid, effects.hit_stop_left)      # 시전 순간 0.3초 안쪽의 정지
        dims = [o for o in _of('ExecDim', game_world.LAYER_TILES) if getattr(o, 'instant', False)]
        assert dims and dims[0].alpha() > 0.3, wid                                 # 멈춘 첫 장면부터 어둡다 (캐릭터는 밝게: 타일 층)
        assert not hasattr(u, 'born'), wid                                         # 컷인 띠 없음
    assert config.ULT_CAST_STOP <= 0.3


def test_other_ultimates_still_do_not_freeze_on_cast():
    for wid in ('pistol', 'chain'):
        room, p, foes, u = tu.cast(wid, [300])
        assert effects.hit_stop_left == 0, wid


def test_invulnerable_for_the_whole_cast():
    for wid in WEAPONS:
        room, p, foes, u = tu.cast(wid, [260, 520], player_x=700.0)
        lows = []
        _run_out(each=lambda: lows.append(p.invuln_left) if tu.ultimates() else None)
        assert lows and min(lows) > 0, wid


def test_every_enemy_hit_takes_the_shared_budget_and_gauge_does_not_rise():
    for wid in WEAPONS:
        room, p, foes, u = tu.cast(wid, [220, 480, -300], player_x=900.0)
        g0 = p.gauge.value
        _run_out()
        tc.step(30)
        for e in foes:
            assert abs((e.max_hp - e.hp) - tu.budget(p)) < 1e-3, (wid, e.x, e.max_hp - e.hp, tu.budget(p))
        assert p.gauge.value <= g0 + 0.01, wid


def test_boss_damage_is_capped_and_boss_is_not_moved():
    from boss import Boss
    for wid in WEAPONS:
        room, p, _ = tu.stacked(99, 3, [])
        if wid != 'pipe':
            tu.give(p, wid)
        tc.set_gauge(p, 99)
        boss = Boss(p.x + 300, tu.FLOOR, room, p)
        boss.stats = dict(boss.stats, speed=0.0, sight=0)
        boss.cooldown = 99.0
        game_world.add_object(boss, game_world.LAYER_ENEMY)
        p.attack_bonus = 50.0
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        x0 = boss.x
        assert p.request_attack()
        _run_out()
        tc.step(20)
        dealt = boss.max_hp - boss.hp
        assert boss.alive and 0 < dealt <= boss.max_hp * config.ULT_BOSS_CAP + 1e-6, (wid, dealt)
        assert abs(boss.x - x0) < 40, wid


def test_ult_awaken_still_multiplies_damage():
    import cut_in
    out = {}
    for wid in WEAPONS:
        for awaken in (False, True):
            game_world.clear()
            effects.reset()
            cut_in.reset()
            room, p, (e,) = tu.stacked(90, 3, [300])
            if wid != 'pipe':
                tu.give(p, wid)
            if awaken:
                p.mutations = ['tide_cost', 'tide_chain', 'ult_awaken']
            p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
            assert p.request_attack()
            while cut_in.running():
                cut_in.update(1 / FPS)
            _run_out()
            tc.step(20)
            out[(wid, awaken)] = e.max_hp - e.hp
        assert abs(out[(wid, True)] - out[(wid, False)] * config.ULT_AWAKEN_MULT) < 1e-3, out


def test_runs_to_the_end_with_no_enemies():
    for wid in WEAPONS:
        room, p, foes, u = tu.cast(wid, [], player_x=900.0)
        phases = []
        _run_out(each=lambda: phases.append(u.phase) if not phases or phases[-1] != u.phase else None)
        assert u.phase == 'done', (wid, phases)
        assert p.active_ult is None


def test_reduce_flash_skips_the_black_and_white_frame():
    import options
    old = options.reduce_flash
    try:
        for flag in (False, True):
            options.reduce_flash = flag
            for wid in WEAPONS:
                room, p, foes, u = tu.cast(wid, [260, 480], player_x=700.0)
                seen = {}
                _run_out(each=_watch(seen))
                assert bool(seen.get('ImpactFrame')) == (not flag), (wid, flag)
    finally:
        options.reduce_flash = old


def test_cast_and_finale_flashes_are_not_more_than_three_per_second():
    for wid in WEAPONS:
        room, p, foes, u = tu.cast(wid, [260, 480], player_x=700.0)
        seen = {}
        _run_out(each=_watch(seen))
        assert len(seen.get('ImpactFrame', [])) <= 1, wid                         # 흑백 화면 전체 섬광은 마무리 한 번


# ===== 철파이프 =====
def test_pipe_cut_marks_stack_per_slash_and_all_burst_in_the_finale():
    room, p, (a, b), u = tu.cast('pipe', [220, -300], player_x=900.0)
    peak = {}

    def each():
        for key, m in u.marks.items():
            peak[key] = max(peak.get(key, 0), m.count)
    _run_out(each=each)
    assert peak[id(a)] == config.ULT_HITS and peak[id(b)] == config.ULT_HITS, peak   # 벨 때마다 한 겹씩
    assert u.bursts == {id(a): config.ULT_HITS, id(b): config.ULT_HITS}            # 마무리에서 모두 터진다
    assert not _of('CutMarks')


def test_pipe_finale_rises_with_a_giant_pipe_and_slams_overhead():
    room, p, (a,), u = tu.cast('pipe', [260], player_x=900.0)
    home_y = p.y
    top = [p.y]
    seen = {}
    _run_out(each=_chain(lambda: top.append(p.y), _watch(seen)))
    assert u.rise >= config.PIPE_ULT_RISE * 0.9
    assert max(top) - home_y >= config.PIPE_ULT_RISE * 0.8                        # 위로 솟구친다
    assert seen.get('GiantPipe')
    assert not seen.get('FinisherCut')                                            # 대시 처형과 같은 가로 마무리가 아니다
    assert abs(p.y - home_y) < 2                                                  # 내려찍고 바닥에 선다


def test_pipe_pillars_cover_the_room_width_near_to_far():
    room, p, foes, u = tu.cast('pipe', [260], player_x=1000.0)                    # 찍는 자리(앞 480px)에서 좌우 910px가 방 안에 들게
    _run_out()
    xs = sorted(x for x, _side, _t in u.pillars)
    sx = u.slam_at[0]
    reach = config.PIPE_ULT_PILLARS * config.PIPE_ULT_PILLAR_GAP
    assert xs[0] <= sx - reach * 0.9 and xs[-1] >= sx + reach * 0.9, (xs[0], xs[-1], sx)
    for side in (-1, 1):
        times = [t for x, s, t in sorted(u.pillars, key=lambda v: abs(v[0] - sx)) if s == side]
        assert times == sorted(times) and times[-1] > times[0]                    # 가까운 것부터 먼 것으로


def test_pipe_pillars_stop_at_a_wall():
    room, p, foes, u = tu.cast('pipe', [260], player_x=400.0)                     # 왼쪽 벽이 가깝다
    _run_out()
    assert min(x for x, _s, _t in u.pillars) >= config.TILE                       # 벽 속에 솟지 않는다


def test_pipe_low_ceiling_slams_in_place_without_rising():
    from room import Room
    cols, rows = 44, 18
    grid = [['.'] * cols for _ in range(rows)]
    for c in range(cols):
        grid[0][c] = grid[rows - 2][c] = grid[rows - 1][c] = '#'
        grid[rows - 5][c] = '#'                                                     # 천장이 낮다 (머리 위 한 칸 남짓)
    for r in range(rows):
        grid[r][0] = grid[r][cols - 1] = '#'
    game_world.clear()
    effects.reset()
    low = Room([''.join(r) for r in grid], name='low_ceiling')
    from player import Player
    p = Player(900.0, tu.FLOOR, low)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    tc.step(30)
    tc.set_gauge(p, 90)
    for _ in range(3):
        assert p.request_enhance()
    e = tc.freeze(tu.add_slum(p.x + 240, low, p))
    e.hp = e.max_hp = 10 ** 5
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    assert p.request_attack()
    u = tu.ultimates()[0]
    top = [p.y]
    _run_out(each=lambda: top.append(p.y) if u.phase in ('rise', 'hang', 'swing', 'slam', 'wave') else None)
    assert u.rise == 0 and max(top) - tu.FLOOR < 30, (u.rise, max(top))           # 마무리 동안 솟지 않는다 (베기 순간이동은 예전 그대로)
    assert u.slam_at is not None and u.pillars
    assert abs((e.max_hp - e.hp) - tu.budget(p)) < 1e-3


def test_pipe_air_cast_slams_down_to_the_floor_below():
    room, p, (a,), u = tu.stacked(90, 3, [260], player_x=900.0) + (None,)
    p.y = tu.FLOOR + 260
    p.on_ground = False
    p.state = 'FALL'
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    assert p.request_attack()
    u = tu.ultimates()[0]
    _run_out()
    assert abs(u.slam_at[1] - tu.FLOOR) < 4                                       # 아래 바닥에서 갈라진다
    assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3


def test_pipe_light_path_is_cut_at_the_slam():
    room, p, (a,), u = tu.cast('pipe', [260], player_x=900.0)
    tc.step(1)                                                                     # 빛 경로는 첫 갱신에 생긴다
    finish_phase = []
    real = u.path.finish

    def spy(*args, **kw):
        finish_phase.append(u.phase)
        real(*args, **kw)
    u.path.finish = spy
    _run_out()
    assert finish_phase == ['slam'], finish_phase                                  # 돌아올 때가 아니라 내려찍는 순간


def test_pipe_old_finale_is_one_value_away():
    old = config.PIPE_ULT_FINALE
    try:
        config.PIPE_ULT_FINALE = 'cut'
        room, p, (a,), u = tu.cast('pipe', [260], player_x=900.0)
        seen = {}
        _run_out(each=_watch(seen))
        assert seen.get('FinisherCut') and not seen.get('GiantPipe')
        assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3
    finally:
        config.PIPE_ULT_FINALE = old


# ===== 건틀릿 '천 개의 주먹' =====
def test_fists_player_does_not_move_on_ground_or_in_air():
    for air in (False, True):
        room, p, foes = tu.stacked(90, 3, [300, -260], player_x=900.0)
        tu.give(p, 'gauntlet')
        if air:
            p.y = tu.FLOOR + 240
            p.on_ground = False
            p.state = 'FALL'
            p.vy = 0.0
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        x0, y0 = p.x, p.y
        track = []
        assert p.request_attack()
        _run_out(each=lambda: track.append((p.x, p.y)))
        assert all(abs(x - x0) < 1 and abs(y - y0) < 1 for x, y in track), (air, track[:3], track[-3:])


def test_fists_barrage_hits_every_enemy_on_screen_but_not_far_ones():
    room, p, (front, behind, far), u = tu.cast('gauntlet', [380, -420, 1500], player_x=600.0)
    _run_out()
    for e in (front, behind):
        assert u.hits_on[id(e)] == u.volleys * config.ULT_FISTS_PER_VOLLEY, (e.x, u.hits_on)
    assert id(far) not in u.hits_on and id(far) not in u.barraged                 # 먼 적은 연타에 안 맞는다 (충격파는 방 끝까지 간다)


def test_fists_counter_shows_the_real_number_of_hits():
    room, p, foes, u = tu.cast('gauntlet', [300, 420, -380], player_x=900.0)
    shown = []
    _run_out(each=lambda: shown.append(u.counter.value) if u.counter is not None else None)
    assert u.hits == sum(u.hits_on.values()) == u.volleys * config.ULT_FISTS_PER_VOLLEY * 3
    assert max(shown) == u.hits
    assert shown == sorted(shown)                                                  # 줄지 않고 치솟는다


def test_fists_rhythm_gets_faster():
    room, p, foes, u = tu.cast('gauntlet', [300], player_x=900.0)
    _run_out()
    t = u.volley_times
    gaps = [b - a for a, b in zip(t, t[1:])]
    assert len(t) == u.volleys >= 20
    head, tail = sum(gaps[:3]) / 3, sum(gaps[-3:]) / 3                             # 실제 시각은 1/60초 칸에 맞춰지므로 평균으로 본다
    assert head > tail * 2.5, gaps
    plan = [b - a for a, b in zip(u.plan, u.plan[1:])]                              # 계획된 간격은 줄곧 짧아진다
    assert all(g2 <= g1 + 1e-9 for g1, g2 in zip(plan, plan[1:])), plan


def test_fists_total_time_is_under_three_seconds():
    room, p, foes, u = tu.cast('gauntlet', [300], player_x=900.0)
    n = 0
    while tu.ultimates():
        effects.hit_stop_left = 0.0
        tc.step(1)
        n += 1
        assert n < 900
    total = n / FPS + config.ULT_CAST_STOP + config.ULT_FISTS_SLAM_STOP
    assert total <= 3.0, total


def test_fists_finale_falls_where_enemies_crowd():
    room, p, foes, u = tu.cast('gauntlet', [-420, 300, 360, 420], player_x=900.0)
    _run_out()
    assert abs(u.slam_at[0] - (p.x + 360)) < 80, (u.slam_at, p.x)


def test_fists_finale_prefers_the_boss():
    from boss import Boss
    room, p, foes = tu.stacked(99, 3, [-300, -360, -420], player_x=900.0)
    tu.give(p, 'gauntlet')
    tc.set_gauge(p, 99)
    boss = Boss(p.x + 420, tu.FLOOR, room, p)
    boss.stats = dict(boss.stats, speed=0.0, sight=0)
    boss.cooldown = 99.0
    game_world.add_object(boss, game_world.LAYER_ENEMY)
    p.mouse_x, p.mouse_y = p.x - 400, p.center[1]
    assert p.request_attack()
    u = tu.ultimates()[0]
    _run_out()
    assert abs(u.slam_at[0] - boss.x) < 40, (u.slam_at, boss.x)


def test_fists_with_no_enemies_slam_the_floor_on_the_aimed_side():
    room, p, foes, u = tu.cast('gauntlet', [], player_x=900.0)
    _run_out()
    assert u.slam_at[0] > p.x + 100 and abs(u.slam_at[1] - tu.FLOOR) < 4


def test_fists_shockwave_launches_enemies_on_the_floor():
    room, p, (a, b), u = tu.cast('gauntlet', [300, 700], player_x=900.0)
    lifted = {id(a): 0.0, id(b): 0.0}

    def each():
        for e in (a, b):
            lifted[id(e)] = max(lifted[id(e)], e.y - tu.FLOOR)
    _run_out(each=each)
    for _ in range(20):
        tc.step(1)
        each()
    assert all(v > 20 for v in lifted.values()), lifted                           # 맞은 적은 위로 튕겨 오른다


def test_fists_wiped_by_a_room_change_leaves_nothing_stuck():
    """난타 도중 방을 옮기면(이펙트 층을 비움) 주인공이 제자리에 묶인 채 남지 않고, 연타 글자도 같이 사라진다."""
    room, p, foes, u = tu.cast('gauntlet', [300], player_x=900.0)
    n = 0
    while getattr(u, 'phase', None) != 'barrage':
        effects.hit_stop_left = 0.0
        tc.step(1)
        n += 1
        assert n < 200
    tc.step(10)
    p.on_room_change()
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        game_world.remove_object(o)
    tc.step(5)
    assert p.active_ult is None and not tu.ultimates()
    assert not [o for layer in game_world.world for o in layer if type(o).__name__ in ('HitCounter', 'FistsUlt')]
    assert p.motion_lock <= 0.0
    tc.step(60)
    assert p.request_attack()                                                       # 다시 칠 수 있다


def test_fists_old_meteor_is_one_value_away():
    import weapon
    old = config.ULT_GAUNTLET_STYLE
    try:
        config.ULT_GAUNTLET_STYLE = 'meteor'
        room, p, (a, b, far), u = tu.cast('gauntlet', [160, 360, 1400], player_x=500.0)
        assert isinstance(u, weapon.GauntletUlt) and u.name == '유성 돌진'
        _run_out()
        for e in (a, b, far):
            assert e.x > room.width - 300
    finally:
        config.ULT_GAUNTLET_STYLE = old


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
