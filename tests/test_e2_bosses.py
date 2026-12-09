"""E2 보스 개편 테스트 (2026-12-09, 창 없이). 실행: python tests/test_e2_bosses.py

사용자(2026-12-09): "보스, 몬스터들 개편 하고 싶다. 보스의 패턴, 스킬 이펙트 퀄리티, 스킬 패턴, 맵에 끼는 등의 버그 방지(똑똑하게 주인공을 공격)"
근거: docs/project/enemy_audit_1209.md (B0 조사). 여기서는 조사가 찾은 문제를 다시 일으켜 고쳐졌는지 본다.

공통 (세 보스 모두, src/boss_brain.py):
- 같은 패턴을 연달아 쓰는 횟수는 2번까지. 헛돈 패턴(제자리 착지·판정이 주인공 근처에도 못 감) 다음에는 다른 패턴.
- 3초 넘게 아무 일도 못 했으면 자리를 다시 잡는 패턴(도약·순간이동)을 고른다.
- 주인공의 높이를 본다: 보스방의 모든 설 수 있는 칸에서, 그 자리에 닿는 패턴의 가중치가 절반 이상.
- 자리를 정하는 기술(도약 착지·순간이동·증원·기둥·결정 벽)은 벽 속·방 밖·보스 몸 위에 놓지 않는다.
보스별: 조사 문서 3-5절의 재현 명령을 짧게 돌린다(크래셔 계단 교착·발판 아래 헛치기, 문지기 발판, 아크 결정 벽 속 순간이동).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
import room as room_module  # noqa: E402
from player import Player  # noqa: E402
from room import Room  # noqa: E402

T = config.TILE
ARENA = {'gatekeeper': 'gate_arena', 'crasher': 'boss_arena', 'ark': 'boss_arena'}
_INFO = {}


def info(name):
    import ai_probe
    if name not in _INFO:
        _INFO[name] = ai_probe.RoomInfo(name)
    return _INFO[name]


def make(kind, cell=None, phase=1, seed=0):
    """잠긴 보스방에 주인공(cell 칸, 없으면 들어온 자리)과 보스(B 칸). 시간을 돌리지 않는다."""
    game_world.clear()
    effects.reset()
    inf = info(ARENA[kind])
    room = Room.load(ARENA[kind])
    room.locked = True
    px, py = inf.world(cell or inf.entry)
    p = Player(px, py, room)
    p.on_ground = True
    game_world.add_object(p, game_world.LAYER_PLAYER)
    bx, by = inf.world(inf.boss_cell)
    if kind == 'gatekeeper':
        from gatekeeper import Gatekeeper as K
    elif kind == 'ark':
        from ark import Ark as K
    else:
        from boss import Boss as K
    b = K(bx, by, room, p)
    b.rng = random.Random(seed)
    b.phase = phase
    b.on_ground = True
    game_world.add_object(b, game_world.LAYER_ENEMY)
    return room, p, b


def choose(b):
    """보스가 지금 고를 패턴 (문지기는 기술 이름)."""
    if hasattr(b, '_choose_pattern'):
        b.count = max(getattr(b, 'count', 1), 1)
        return b._choose_pattern()
    b.attacks = max(b.attacks, 1)
    return b._pick_move(abs(b.player.x - b.x), b.player.y - b.y)


def body_fits(room, x, y, w, h):
    """몸 상자 (x 가운데, y 발)가 벽·방 밖에 걸치지 않고 발밑에 바닥이 있다."""
    if x - w / 2 < 0 or x + w / 2 > room.width or y < 0 or y + h > room.height:
        return False
    for c in range(room.col_of(x - w / 2 + 1), room.col_of(x + w / 2 - 1) + 1):
        for r in range(room.row_of(y + h - 1), room.row_of(y + 1) + 1):
            if room.tile_at(c, r) == room_module.SOLID:
                return False
    return any(room.tile_at_world(x + k, y - 4) in (room_module.SOLID, room_module.ONEWAY) for k in (-w / 4, 0, w / 4))


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ----------------------------------------------------------------------------------------------------------------
# 공통
def test_same_pattern_at_most_twice_in_a_row():
    for kind in ARENA:
        inf = info(ARENA[kind])
        cells = sorted(inf.reach)
        for phase in ((1, 2) if kind != 'ark' else (1, 2, 3)):
            for cell in cells[::5]:
                room, p, b = make(kind, cell, phase)
                seq = []
                for _ in range(40):
                    name = choose(b)
                    assert name, (kind, cell)
                    seq.append(name)
                    b.note_end(name, whiff=False)
                run = 1
                for a, c in zip(seq, seq[1:]):
                    run = run + 1 if a == c else 1
                    assert run <= 2, (kind, phase, cell, seq)


def test_whiffed_pattern_is_not_chosen_again():
    for kind in ARENA:
        inf = info(ARENA[kind])
        for cell in sorted(inf.reach)[::7]:
            room, p, b = make(kind, cell)
            for _ in range(10):
                name = choose(b)
                b.note_end(name, whiff=True)                   # 헛돌았다
                nxt = choose(b)
                assert nxt != name, (kind, cell, name)
                b.note_end(nxt, whiff=False)


def test_stalled_boss_repositions():
    """3초 넘게 아무 일도 못 했다: 자리를 다시 잡는 패턴."""
    expect = {'crasher': {'leap'}, 'gatekeeper': {'vault', 'charge'}, 'ark': {'slash'}}
    for kind, names in expect.items():
        inf = info(ARENA[kind])
        for cell in sorted(inf.reach)[::9]:
            room, p, b = make(kind, cell)
            b.stall_time = 3.2
            assert choose(b) in names, (kind, cell)


def test_every_standing_cell_has_a_pattern_that_reaches():
    """보스방의 설 수 있는 칸 어디에 서도, 그 자리에 닿는 패턴이 가중치의 절반 이상 (안전 자리 없음)."""
    for kind in ARENA:
        inf = info(ARENA[kind])
        for phase in ((1, 2) if kind != 'ark' else (1, 2, 3)):
            for cell in sorted(inf.reach):
                room, p, b = make(kind, cell, phase)
                opts = b._options()
                total = sum(opts.values())
                good = sum(w for n, w in opts.items() if b._reaches(n))
                assert total > 0 and good / total >= 0.5, (kind, phase, cell, opts)


def test_placing_skills_never_put_bodies_in_walls():
    """도약 착지·순간이동·증원 자리는 벽 속·방 밖이 아니고 발밑에 바닥이 있다. 기둥·결정 벽은 보스 몸 위에 서지 않는다."""
    import boss_terrain
    for kind in ARENA:
        inf = info(ARENA[kind])
        for cell in sorted(inf.reach):
            room, p, b = make(kind, cell, 3 if kind == 'ark' else 2)
            if kind == 'crasher':
                spot = b.leap_landing()
                if spot is not None:
                    assert body_fits(room, spot[0], spot[1], b.hb_w, b.hb_h), (kind, cell, spot)
                for x in b.pillar_spots():
                    pil = boss_terrain.ScrapPillar(x, room, p)
                    assert not overlap(pil.rect(), b.rect()), (cell, x)
            elif kind == 'gatekeeper':
                spot = b.vault_landing()
                if spot is not None:
                    assert body_fits(room, spot[0], spot[1], b.hb_w, b.hb_h), (kind, cell, spot)
                for x, y, k in b.summon_spots(3):
                    w, h = config.ENEMY_STATS[k]['hb']
                    assert body_fits(room, x, y, w, h), (kind, cell, x, y, k)
            else:
                spot = b.teleport_spot()
                if spot is not None:
                    assert body_fits(room, spot[0], spot[1], b.hb_w, b.hb_h), (kind, cell, spot)
                for x in b.crystal_spots():
                    wall = boss_terrain.CrystalWall(x, room, p)
                    assert not overlap(wall.rect(), b.rect()), (cell, x)
                    assert not overlap(wall.rect(), p.rect()), (cell, x)


def test_teleport_lands_beside_crystal_walls_not_inside():
    """조사 3-5 사례 3: 3페이즈 결정 벽이 선 뒤에도 순간이동 자리는 벽 밖."""
    import boss_terrain
    inf = info('boss_arena')
    for cell in sorted(inf.reach):
        room, p, b = make('ark', cell, 3)
        for x in (p.x - 3 * T, p.x + 3 * T, p.x - 2.5 * T, p.x + 2.5 * T):
            if 2 * T <= x <= room.width - 2 * T:
                w = boss_terrain.CrystalWall(x, room, p)
                w._claim()
        spot = b.teleport_spot()
        if spot is not None:
            assert body_fits(room, spot[0], spot[1], b.hb_w, b.hb_h), (cell, spot)


# ----------------------------------------------------------------------------------------------------------------
# 보스별: 조사의 재현 명령을 짧게
def probe(kind, cell, phase=1, seconds=20.0, seed=0):
    import ai_probe
    ai_probe.install()
    options.test_mode = True
    pr = ai_probe.Probe(ARENA[kind], kind, 'cell', seed, seconds, phase=phase, cell=cell)
    r = pr.run()
    return pr, r


def boss_hits(r, kind):
    return sum(v for k, v in r['hits'].items() if k.split(':')[0] in (kind, 'Shockwave', 'Debris', 'Lob', 'ScrapPillar',
                                                                       'HazeBullet', 'GaugeWave', 'slum', 'hound'))


def test_crasher_no_leap_loop_beside_the_step():
    """조사 사례 1: 계단(17줄 22~27열) 왼쪽 (21,17)에서 도약만 되풀이하던 교착."""
    pr, r = probe('crasher', (21, 17), seconds=20.0)
    assert not [e for e in pr.events if e['event'] == 'boss_repeat'], pr.events
    seq = [m for _t, k, m in pr.engage_log if k == 'crasher']
    run = best = 1
    for a, c in zip(seq, seq[1:]):
        run = run + 1 if a == c else 1
        best = max(best, run)
    assert best <= 2, seq
    assert boss_hits(r, 'crasher') >= 2, r['hits']


def test_crasher_reaches_player_on_high_platform():
    """조사 사례 4: 가운데 위 발판 (25,9) 아래에서 허공만 치던 것."""
    for phase in (1, 2):
        pr, r = probe('crasher', (25, 9), phase=phase, seconds=20.0)
        assert boss_hits(r, 'crasher') >= 2, (phase, r['hits'], r['uses'])
        assert not [e for e in pr.events if e['event'] == 'safe_spot']


def test_gatekeeper_reaches_player_on_platforms():
    """조사 사례 2: 문지기는 발판 위 주인공을 한 번도 못 때렸다 (발판 22칸 전부)."""
    for cell in ((19, 6), (9, 10), (30, 10)):
        for phase in (1, 2):
            pr, r = probe('gatekeeper', cell, phase=phase, seconds=20.0)
            assert boss_hits(r, 'gatekeeper') >= 1, (cell, phase, r['hits'], r['uses'])


def test_gatekeeper_adds_threaten_player_on_platform():
    """부른 증원이 발판 위 주인공에게 닿는다 (조사: 증원이 한 대도 못 침)."""
    hits = 0
    for cell in ((9, 10), (30, 10)):
        pr, r = probe('gatekeeper', cell, phase=2, seconds=20.0)
        hits += sum(v for k, v in r['hits'].items() if k.split(':')[0] in ('slum', 'hound'))
    assert hits >= 1


def test_ark_phase3_never_teleports_into_crystal_walls():
    """조사 사례 3: (1,17) 3페이즈, 결정 벽 속 순간이동 22건·가장자리 걸침 227건."""
    for cell in ((1, 17), (25, 17), (37, 17), (3, 17)):
        pr, r = probe('ark', cell, phase=3, seconds=12.0)
        bad = [e for e in pr.events if e['event'] in ('in_wall', 'edge_in_wall')]
        assert not bad, (cell, bad[:3])


def test_crasher_does_not_chain_shockwaves():
    """게이지로 죽는 문제: 충격파(최종 -20)를 패턴 셋 안에 두 번 쓰지 않는다."""
    inf = info('boss_arena')
    for cell in sorted(inf.reach)[::3]:
        room, p, b = make('crasher', cell)
        seq = []
        for _ in range(30):
            name = choose(b)
            seq.append(name)
            b.note_end(name, whiff=False)
        for i in range(len(seq) - 2):
            assert seq[i:i + 3].count('slam') <= 1, (cell, seq)


def test_crasher_vents_more_steam_when_gauge_is_low():
    """회복할 길: 주인공 게이지가 낮으면 증기 분출(+12)의 가중치가 오른다."""
    room, p, b = make('crasher', (10, 17))
    p.gauge.value = 70.0
    hi = b._options().get('steam', 0) / sum(b._options().values())
    p.gauge.value = 18.0
    lo = b._options().get('steam', 0) / sum(b._options().values())
    assert lo >= hi * 2 and lo > 0.25, (hi, lo)


def test_crasher_low_gauge_steam_share_everywhere_and_still_no_safe_spot():
    """봇 1차: 쇠파이프 판은 8~9초에 게이지 0%로 죽었다. 증기가 '닿지 않는 패턴'이라 가중치 맞추기에서 깎였다.
    게이지가 낮으면 어느 칸에서든 증기 비중 25% 이상, 그래도 닿는 패턴이 절반 이상."""
    inf = info('boss_arena')
    for phase in (1, 2):
        for cell in sorted(inf.reach)[::2]:
            room, p, b = make('crasher', cell, phase)
            p.gauge.value = 20.0
            opts = b._options()
            total = sum(opts.values())
            good = sum(w for n, w in opts.items() if b._reaches(n))
            assert opts.get('steam', 0) / total >= 0.25 and good / total >= 0.5, (phase, cell, opts)


def test_crasher_spares_shockwave_when_it_would_empty_the_gauge():
    """봇 2차: 쇠파이프 판은 첫 패턴 충격파(-20)로 게이지 30 -> 9, 그 뒤 피격 두 번에 0%로 죽었다.
    첫 패턴은 게이지가 40 아래면 충격파가 아니고, 충격파 한 번(최종 -20)에 바닥이 날 게이지(25 이하)면 충격파를 고르지 않는다."""
    inf = info('boss_arena')
    for cell in sorted(inf.reach)[::3]:
        room, p, b = make('crasher', cell)
        p.gauge.value = 30.0
        b.count = 0
        assert b._choose_pattern() != 'slam', cell
        p.gauge.value = 22.0
        assert 'slam' not in b._options(), cell
        b.count = 1
        for _ in range(20):
            name = b._choose_pattern()
            assert name != 'slam', cell
            b.note_end(name)


def test_crasher_leap_landing_hit_costs_only_the_base_gauge():
    """도약 직격은 피해만 (게이지는 피격 기본 -5). 충격파(-20)와 겹쳐 두 번 깎이던 것을 막는다."""
    options.test_mode = False
    room, p, b = make('crasher', (30, 17))
    b.pattern = 'leap'
    b.cooldown = 0
    b.engage()
    b.leap_target, b.leap_from = (b.x, b.y), b.x
    p.x, p.y = b.x + 40, b.y
    p.invuln_left = 0.0
    g0 = p.gauge.value
    b._land()
    assert p.gauge.value == g0 + config.LOSS_DAMAGED, (g0, p.gauge.value)


def test_crasher_shockwaves_only_drain_a_gauge_that_can_take_it():
    """충격파의 게이지 깎기(-15)는 게이지가 넉넉할 때(OPEN_SLAM_GAUGE 이상)만. 낮으면 피해만 준다.
    (조사: 쇠파이프 판이 게이지 29에서 도약 착지 충격파 -20을 맞고 9, 두 대 더 맞고 0%로 죽었다)"""
    import boss, projectile
    room, p, b = make('crasher', (30, 17))
    for g, drains in ((boss.OPEN_SLAM_GAUGE + 10, True), (boss.OPEN_SLAM_GAUGE - 11, False)):
        p.gauge.value = g
        b._shockwaves()
        waves = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, projectile.Shockwave)][-2:]
        assert len(waves) == 2
        for w in waves:
            assert (w.gauge_delta < 0) == drains, (g, w.gauge_delta)


def test_crasher_charge_is_used_at_mid_range_and_crashes_into_walls():
    """돌진을 쓸모 있게: 같은 높이 300px 넘게 떨어지면 후보에 있고, 벽에 부딪히면 비틀거려 빈틈 + 천장에서 고철."""
    room, p, b = make('crasher', (30, 17))
    assert abs(p.x - b.x) >= 300
    assert b._options().get('charge', 0) > 0
    import projectile
    p.x = 3 * T                                                      # 주인공은 멀리, 보스는 왼쪽 벽을 향해 달린다
    b.x = 6 * T
    b.face_dir = -1
    b.pattern = 'charge'
    b.cooldown = 0
    b.engage()
    debris = 0
    for _ in range(120):
        game_world.update(1 / 60)
        debris = max(debris, sum(1 for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, projectile.Debris)))
    assert b.crash_count >= 1 and debris >= 3, (b.crash_count, debris)


def test_crasher_breaks_pillar_in_its_way():
    """2페이즈 고철 기둥이 보스 자신을 막지 않는다: 걸어가다 막히면 부순다."""
    import boss_terrain
    room, p, b = make('crasher', (20, 17), phase=2)
    pil = boss_terrain.ScrapPillar(b.x - 3 * T, room, p)
    game_world.add_object(pil, game_world.LAYER_EFFECT)
    pil.state = 'stand'
    pil._claim()
    b.see()
    b.cooldown = 99.0
    for _ in range(240):
        game_world.update(1 / 60)
        if pil not in game_world.world[game_world.LAYER_EFFECT]:
            break
    assert pil not in game_world.world[game_world.LAYER_EFFECT] or pil.state == 'crumble'


def test_gatekeeper_close_range_is_not_slam_only():
    room, p, b = make('gatekeeper', (24, 15))
    p.x = b.x - 110
    seen = set()
    for _ in range(40):
        name = choose(b)
        seen.add(name)
        b.note_end(name, whiff=False)
    assert 'shove' in seen and 'slam' in seen, seen


def test_gatekeeper_summon_marks_before_adds_appear():
    """증원: 나올 자리에 표시가 먼저 뜨고, 그 뒤에 나온다. 발판 위 주인공이면 발판으로 오는 증원이 있다."""
    import gatekeeper
    room, p, b = make('gatekeeper', (19, 6))
    marks = b.call_adds()
    assert marks >= 2
    alive = [o for o in game_world.world[game_world.LAYER_ENEMY] if o is not b]
    assert not alive                                                  # 아직 나오지 않았다
    assert [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, gatekeeper.SummonMark)]
    for _ in range(90):
        game_world.update(1 / 60)
    alive = [o for o in game_world.world[game_world.LAYER_ENEMY] if o is not b]
    assert len(alive) >= 2
    assert any(o.kind == 'hound' for o in alive)


def test_gatekeeper_has_more_hp_so_phase2_is_seen():
    """싸움 길이: 봇 기준 6.6~10.7초에 죽어 2페이즈를 거의 못 봤다 -> 체력·예고를 늘려 15~25초를 노린다."""
    assert config.ENEMY_STATS['gatekeeper']['hp'] >= 900


def test_gatekeeper_single_hits_are_smaller_now_that_it_reaches_everywhere():
    """체력을 두 배로 하고 발판까지 닿게 했더니 봇이 쌍권총·사슬로 0% (E2 1차 봇 결과).
    한 방 피해를 줄여 버틸 틈을 준다: 내려찍기·뛰어 내려찍기 18 이하, 방패 돌진 16 이하, 밀쳐내기 10 이하."""
    import gatekeeper
    s = config.ENEMY_STATS['gatekeeper']
    assert s['damage'] <= 18 and s['charge_damage'] <= 16, s
    assert gatekeeper.SHOVE_DAMAGE <= 10


def test_ark_blink_hides_the_body_instead_of_the_shard_frame():
    """E2-fx 아크 순간이동: 예고 동안 몸 조각 그림(v6_ark_vanish, 화면에서 '겹친 잎'처럼 읽힘)을 쓰지 않는다.
    처음엔 웅크리고, 흩어지는 시간의 40%부터 몸을 숨기고 그 자리에 서리 흩어짐 이펙트를 띄운다. 나타난 뒤에는 다시 보인다."""
    import ark as ark_mod
    room, p, a = make('ark', (30, 17))
    a.pattern = 'slash'
    a.cooldown = 0
    a.engage()
    seen, hidden_seen, fx_seen = set(), False, False
    for _ in range(int(config.ARK_VANISH_TIME * 60 * 2) + 6):
        if not a.teleported:
            seen.add(a._body_frame()[0])
            hidden_seen = hidden_seen or a.body_hidden()
            fx_seen = fx_seen or any(getattr(o, 'name', None) == 'ark-vanish' for o in game_world.world[game_world.LAYER_EFFECT])
        game_world.update(1 / 60)
    assert 'boss_ark_vanish' not in seen, seen
    assert hidden_seen and fx_seen
    assert a.teleported and not a.body_hidden()
    assert ark_mod.VANISH_HIDE < 1.0


def test_ark_bullets_are_big_enough_to_read():
    import projectile
    assert projectile.HazeBullet.R >= 11
    import json
    d = json.load(open(os.path.join(HERE, '..', 'assets', 'effects', 'orb-ark.json'), encoding='utf-8'))
    assert d['frameSize'][0] * d.get('scale', 1) >= 4 * projectile.HazeBullet.R      # 그림 칸이 판정 지름의 두 배 이상


def test_no_runtime_rectangles_in_boss_effects():
    """실행 중 사각형으로 그리던 보스 이펙트(발 구르기 세로 줄, 증기 예고 줄, 농도 띠)를 구운 시트로."""
    import inspect
    import boss_terrain
    import projectile
    for fn in (boss_terrain.HazeBands.draw, projectile.Debris.draw, projectile.SteamVent.draw):
        assert 'draw_rect_color' not in inspect.getsource(fn), fn


def test_new_boss_effect_sheets_exist():
    names = ('crasher-dust', 'crasher-crash', 'crasher-slam-1', 'crasher-slam-2', 'crasher-slam-3', 'rubble-mark', 'dust-fall',
             'shockwave-drain', 'boss-hit', 'orb-ark', 'ark-hand', 'wave-absorb-2', 'wave-overcharge-2', 'band-dense',
             'band-clear', 'ark-vanish', 'ark-appear', 'ark-slash', 'pillar-impact', 'crystal-rise', 'summon-mark', 'summon-burst',
             'gk-vault-land', 'gk-shove', 'scrap-toss')                 # E2-fx
    for n in names:
        assert os.path.exists(os.path.join(HERE, '..', 'assets', 'effects', n + '.json')), n



def _sheet_widths(name, thick=1):
    """구운 시트의 장마다 칠해진 폭(화면 px): 칠해진 칸이 thick개 이상인 열의 수. thick를 올리면 가는 고리·흩어진 점은 빠지고 덩어리 폭만 남는다."""
    import json
    from PIL import Image
    meta = json.load(open(os.path.join(HERE, '..', 'assets', 'effects', name + '.json'), encoding='utf-8'))
    im = Image.open(os.path.join(HERE, '..', 'assets', 'effects', name + '.png')).convert('RGBA')
    fw, fh = meta['frameSize']
    alpha = im.getchannel('A').load()
    out = []
    for i in range(meta['frames']):
        cols = sum(1 for x in range(fw) if sum(1 for y in range(fh) if alpha[i * fw + x, y] > 0) >= thick)
        out.append(cols * meta.get('scale', 1))
    return out


def test_crasher_combo_impacts_match_the_body_and_the_finisher_is_bigger():
    """E2-fx: 세 번 내리치기 착탄 폭은 크래셔 몸 폭(그림 190px)의 0.8~1.5배, 마무리는 앞 타격보다 한 단계 크다.
    (지휘 검토: 착탄이 몸통의 1/4도 안 됐고 마무리도 앞 둘과 비슷했다)"""
    body = 190
    w = [max(_sheet_widths(f'crasher-slam-{k}', thick=6)) for k in (1, 2, 3)]      # 덩어리 폭 (가는 고리 빼고). 고치기 전 68·144·220
    assert 0.8 * body <= w[0] and w[2] <= 1.6 * body, w
    assert w[0] < w[1] < w[2] and w[2] >= 1.2 * w[1], w


def test_gatekeeper_new_moves_have_their_own_big_effects():
    """E2-fx: 뛰어올라 내려찍기 착지·밀쳐내기는 전용 시트이고 판정 크기에 맞는다(착지 직격 ±150px, 밀쳐내기 앞 162px)."""
    import gatekeeper
    land = max(_sheet_widths('gk-vault-land', thick=4))
    assert 2 * gatekeeper.VAULT_RADIUS * 0.8 <= land, land
    shove = max(_sheet_widths('gk-shove'))
    assert 120 <= shove <= 260, shove
    src = open(os.path.join(HERE, '..', 'src', 'gatekeeper.py'), encoding='utf-8').read()
    assert "'gk-vault-land'" in src and "'gk-shove'" in src


def test_summon_mark_is_a_yellow_warning_that_fills_the_whole_wait():
    """E2-fx: 증원 표시는 노랑 예고(E1 색 규칙)이고 0.8초 동안 한 번 차오른다(반복 0.4초가 아니라)."""
    import json
    import gatekeeper
    meta = json.load(open(os.path.join(HERE, '..', 'assets', 'effects', 'summon-mark.json'), encoding='utf-8'))
    assert abs(meta['frames'] / meta['fps'] - gatekeeper.SUMMON_WARN) < 0.05, meta['frames']
    from PIL import Image
    raw = Image.open(os.path.join(HERE, '..', 'assets', 'effects', 'summon-mark.png')).convert('RGB').tobytes()
    px = [c for c in zip(raw[0::3], raw[1::3], raw[2::3]) if sum(c) > 300]
    yellow = sum(1 for r, g, b in px if r > 200 and g > 160 and b < 150)
    red = sum(1 for r, g, b in px if r > 200 and g < 130)
    assert yellow > 3 * max(1, red), (yellow, red)


def test_crasher_toss_uses_its_own_bigger_scrap():
    """E2-fx: 크래셔가 던진 고철은 투척병의 작은 고철(scrap-spin)이 아니라 scrap-toss (투척병 그림은 그대로)."""
    import boss, projectile
    room, p, b = make('crasher', (30, 17))
    b.pattern = 'toss'
    b._toss_scrap()
    lobs = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, projectile.Lob)]
    assert lobs and all(o.sheet == 'scrap-toss' for o in lobs)
    assert projectile.Lob(0, 0, 1, 1, 5, room, p).sheet == 'scrap-spin'


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    failed = 0
    for t in tests:
        try:
            t()
            print('통과', t.__name__)
        except Exception as ex:                                  # noqa: BLE001  (하나씩 다 보고 실패 수를 센다)
            failed += 1
            print('실패', t.__name__, type(ex).__name__, str(ex)[:300])
    if failed:
        print(f'{failed}개 실패')
        sys.exit(1)
    print(f'{len(tests)}개 통과')
