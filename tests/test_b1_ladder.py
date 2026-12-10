"""B1 (2026-12-11) 원형의 검 강화 1단계·2단계·궁극기가 서로 다른 기술인가. 창 없이: python tests/test_b1_ladder.py

사용자 (12/11) "궁극기랑 강화단계에 따른 스킬들의 차별점을 만들어라 ... 메이플 스토리 하이퍼스킬이나 5차스킬을 참고해".
- 1단계 '한 점에서 터지는 한 방': 조준점에 한 번 (피해 합 = _enh('damage') 그대로)
- 2단계 '검 폭풍': 조준점 둘레에서 다섯 번 (합은 그대로), 가벼운 적은 가운데로 조금 끌리고 보스는 안 끌린다
- 궁극기는 tests/test_b1_ult.py
- 새 기술 객체는 시전 정지 중 그리기, 도중 방 이동·무기 교체·죽음, 대상이 도중에 죽음, 적이 없음, 바닥 없는 공중에서 꺼지지 않는다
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


class _Img:
    """창 없이 그리기를 돌려 보려는 가짜 그림 (크기만 진짜)."""

    def __init__(self, path):
        from PIL import Image
        import assets
        try:
            self.w, self.h = Image.open(os.path.join(assets.ASSET_DIR, path)).size
        except OSError:
            self.w = self.h = 8
        self.texture = None

    def __getattr__(self, name):
        return lambda *a, **k: None


class no_window:
    """assets의 그리기 함수를 아무것도 안 하는 것으로 바꿔 draw()가 터지지 않는지만 본다."""
    NAMES = ('draw_image', 'draw_image_tinted', 'draw_image_added', 'draw_image_mod', 'draw_clip', 'draw_clip_added',
             'draw_clip_tinted', 'draw_rect_color', 'draw_rect_image', 'draw_text')

    def __enter__(self):
        import assets
        self.saved = {n: getattr(assets, n) for n in self.NAMES + ('image', 'silhouette', 'outline_image')}
        cache = {}
        for n in self.NAMES:
            setattr(assets, n, lambda *a, **k: None)
        assets.image = lambda path: cache.setdefault(path, _Img(path))
        assets.silhouette = assets.image
        assets.outline_image = lambda path, *a, **k: assets.image(path)
        return self

    def __exit__(self, *exc):
        import assets
        for n, f in self.saved.items():
            setattr(assets, n, f)


def setup(stages, gauge, gaps):
    room, p, foes = tu.stacked(gauge, stages, gaps)
    tu.give(p, 'blades')
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    return room, p, foes


def settle(frames, each=None):
    for i in range(frames):
        effects.hit_stop_left = 0.0
        tc.step(1)
        if each:
            each(i)


def watch(e):
    """적이 받은 타격 수 (체력이 줄어든 프레임 수)와 총 피해를 센다."""
    log = dict(hits=0, last=e.hp)

    def each(i):
        if e.hp < log['last'] - 1e-9:
            log['hits'] += 1
        log['last'] = e.hp
    return log, each


def effect_objects(name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


def expected(p, level):
    """강화 피해 합 (_enh('damage')) + 강화 추가 타격 (EXTRA_HIT_RATIO x 타수): 예전 모여 꽂힘과 같은 합."""
    w = p.weapon
    w.level = level
    total = w._damage(config.ENHANCE_LEVELS[level]['damage'])
    extra = max(config.EXTRA_HITS.get(p.gauge.zone, 0), config.ENHANCE_LEVELS[level]['extra'])
    return total * (1 + config.EXTRA_HIT_RATIO * extra)


def test_stage1_is_one_burst_with_the_same_total():
    room, p, (e,) = setup(1, 65, [220])
    log, each = watch(e)
    assert p.request_attack()
    assert effect_objects('BladesBurst'), '1단계 기술 객체가 없다'
    p.gauge.value, p.gauge.zone = 30.0, p.gauge._zone_of(30.0)   # 얻는 게이지로 구간이 바뀌지 않게 (보통 구간 안)
    settle(90, each)
    total = e.max_hp - e.hp
    want = expected(p, 1)
    assert abs(total - want) < want * 0.01, (total, want)
    first = [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'BladesBurst']
    assert not first


def test_stage2_is_a_storm_of_five_hits_with_the_same_total():
    room, p, (e,) = setup(2, 90, [220])
    hits = []
    last = [e.hp]
    assert p.request_attack()
    assert effect_objects('BladesStorm'), '2단계 기술 객체가 없다'
    p.gauge.value, p.gauge.zone = 30.0, p.gauge._zone_of(30.0)   # 얻는 게이지로 구간이 바뀌지 않게 (보통 구간 안)
    for i in range(50):                                  # 폭풍 동안 (0.8초): 추가 타격(ExtraHits)이 시작되기 전까지 센다
        effects.hit_stop_left = 0.0
        tc.step(1)
        if e.hp < last[0] - 1e-9:
            hits.append(i)
        last[0] = e.hp
        if effect_objects('ExtraHits'):
            break
    assert len(hits) >= 5, hits
    assert hits[-1] - hits[0] >= 25, hits                  # 0.4초 넘게 머무른다 (1단계는 한 번)
    settle(90)
    total = e.max_hp - e.hp
    want = expected(p, 2)
    assert abs(total - want) < want * 0.01, (total, want)


def test_stage2_pulls_light_enemies_but_not_the_boss():
    from boss import Boss
    room, p, (e,) = setup(2, 90, [330])
    x0 = e.x
    p.mouse_x, p.mouse_y = p.x + 260, p.center[1]
    boss = Boss(p.x + 230, tu.FLOOR, room, p)
    boss.stats = dict(boss.stats, speed=0.0, sight=0)
    boss.cooldown = 99.0
    game_world.add_object(boss, game_world.LAYER_ENEMY)
    bx0 = boss.x
    assert p.request_attack()
    settle(30)
    import blades
    storm = effect_objects('BladesStorm')
    assert storm
    cx = storm[0].tx
    assert abs(e.x - cx) < abs(x0 - cx) - 10, (x0, e.x, cx)       # 가벼운 적은 가운데로 조금
    assert abs(e.x - x0) <= blades.STORM['pull_max'] + 1
    assert abs(boss.x - bx0) < 1.0                                   # 보스는 안 끌린다


def test_stage_one_and_two_differ_in_reach_time_and_blades():
    import blades
    assert blades.STORM['radius'] > blades.BURST['radius']
    assert blades.STORM['hits'][-1] > blades.BURST['at'] * 3


def test_air_stage1_and_2_go_where_you_aim():
    for stages, gauge, kind in ((1, 65, 'BladesBurst'), (2, 90, 'BladesStorm')):
        room, p, (e,) = setup(stages, gauge, [250])
        p.y += 200
        p.on_ground = False
        p.state = 'FALL'
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1] - 120
        assert p.weapon.current_kind() == 'spin'
        p.request_attack()
        assert effect_objects(kind), kind


def test_skill_objects_survive_bad_timing():
    with no_window():
        _skill_objects_survive_bad_timing()


def _skill_objects_survive_bad_timing():
    import blades
    for stages, gauge in ((1, 65), (2, 90)):
        for what in ('draw_first', 'room', 'swap', 'death', 'target_dies', 'empty', 'air'):
            gaps = [] if what == 'empty' else [220, 300]
            room, p, foes = setup(stages, gauge, gaps)
            if what == 'air':
                p.y += 400
                p.on_ground = False
                p.state = 'FALL'
                p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
            assert p.request_attack()
            objs = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, (blades.BladesBurst, blades.BladesStorm))]
            assert objs, (stages, what)
            o = objs[0]
            o.draw()                                                   # update 전에 그려도 (시전 정지 중)
            if what == 'room':
                p.on_room_change()
                game_world.clear_layer(game_world.LAYER_EFFECT) if hasattr(game_world, 'clear_layer') else None
            elif what == 'swap':
                i = next(i for i, w in enumerate(p.weapons) if w is not None and w.weapon_id != 'blades')
                p.swap_weapon(i)
            elif what == 'death':
                p.hp = 0
                p.state = 'DEAD'
            elif what == 'target_dies':
                foes[0].take_damage(10 ** 7, from_x=p.x)
            for _ in range(80):
                effects.hit_stop_left = 0.0
                tc.step(1)
                for x in list(game_world.world[game_world.LAYER_EFFECT]):
                    if hasattr(x, 'draw'):
                        x.draw()
            assert o not in game_world.world[game_world.LAYER_EFFECT], (stages, what)


def test_stage_skills_paint_their_own_color_not_the_cyan_blast():
    """B1-fix (12/11 지휘 쪽 B1_ladder.png 첫 칸 '가운데가 흰 덩어리, 보라는 거의 안 보인다'): 1·2단계는 청록 안개 폭발(haze-blast)·
    흰 별 섬광을 쓰지 않고 자기 시트가 그린다. 고리는 단계 색. 폭발 피해(옆 적)는 그대로."""
    for stages, gauge, name in ((1, 65, 'BladesBurst'), (2, 90, 'BladesStorm')):
        room, p, (e, other) = setup(stages, gauge, [220, 300])
        sheets, rings = [], []
        real_spawn, real_ring = effects.spawn, effects.spawn_ring
        effects.spawn = lambda n, *a, **k: (sheets.append(n), real_spawn(n, *a, **k))[1]
        effects.spawn_ring = lambda x, y, color, *a, **k: (rings.append(tuple(color)), real_ring(x, y, color, *a, **k))[1]
        try:
            assert p.request_attack()
            settle(90)
        finally:
            effects.spawn, effects.spawn_ring = real_spawn, real_ring
        color = tuple(config.ENHANCE_LEVEL_COLOR[stages])
        assert 'haze-blast' not in sheets, (name, sheets)
        assert rings and all(r == color for r in rings), (name, rings, color)
        assert other.max_hp - other.hp > 0                          # 옆 적도 맞는다 (폭발·범위)
    w = p.weapon
    assert w.blast_sheet == 'haze-blast' and w.quiet_ring is None    # 기술이 끝나면 되돌린다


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
