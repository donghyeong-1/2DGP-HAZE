"""W2 (2026-12-10) 실제 게임 흐름의 프레임 순서로 무기 동작을 돌리는 장면 모음 (테스트·촬영 도구가 같이 쓴다).

사용자 (12/10) "원형의 검 현재 궁극기 사용시 게임이 꺼진다": 궁극기 시전 정지(hit stop) 동안 update는 건너뛰고 draw만 불려
_start 전에 그리다가 죽었다. 예전 촬영 도구(shoot_w1 ult)는 정지를 0으로 지우고 update를 먼저 돌린 뒤에야 그려서 못 잡았다.

그래서 여기서는 한 프레임을 game_framework.run과 같은 순서로 돈다:
    입력(act) -> draw (입력으로 넣은 객체가 update 전에 그려진다: 정지 중·앞 레이어에 넣은 때와 같다) -> play_mode.update -> draw
정지(effects.hit_stop_left)는 지우지 않는다. draw는 play_mode.draw 전체(세계·HUD·전환)다.

창: tests는 SDL dummy 드라이버 + 소프트웨어 렌더러(open_headless, 보이지 않음), tools/shoot_w2.py는 실제 창.
저장·설정은 임시 폴더만 쓴다 (사용자 파일을 읽지도 쓰지도 않는다).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (os.path.join(ROOT, 'src'), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
DT = 1 / 60
TMP = tempfile.mkdtemp(prefix='haze_frames_')
os.environ.setdefault('HAZE_LOG_PATH', os.path.join(TMP, 'log.txt'))

import options  # noqa: E402
import meta  # noqa: E402
options.PATH = os.path.join(TMP, 'options.json')
meta.PATH = os.path.join(TMP, 'save.json')


def open_headless():
    """보이지 않는 그림판 (SDL dummy 영상 드라이버 + 소프트웨어 렌더러). pico2d가 가속 렌더러를 못 만들면 바꿔 끼운다."""
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
    os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import config
    from pico2d import open_canvas
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    import pico2d.pico2d as p2
    from sdl2 import SDL_CreateRenderer, SDL_RENDERER_SOFTWARE, SDL_SetRenderDrawBlendMode, SDL_BLENDMODE_BLEND
    if not p2.renderer:
        p2.renderer = SDL_CreateRenderer(p2.window, -1, SDL_RENDERER_SOFTWARE)
        SDL_SetRenderDrawBlendMode(p2.renderer, SDL_BLENDMODE_BLEND)
    _quiet_modes()


def _quiet_modes():
    import game_framework
    import play_mode
    play_mode.update_canvas = lambda: None
    play_mode.hide_cursor = lambda: None
    Runner.modes = []
    game_framework.change_mode = lambda m: Runner.modes.append(('change', m.__name__))
    game_framework.push_mode = lambda m: Runner.modes.append(('push', m.__name__))


class Runner:
    """한 프레임 = 입력 -> draw -> update -> draw. draws는 그린 횟수, on_draw(frame)는 매 draw 뒤 (촬영 도구가 찍는다)."""
    modes = []

    def __init__(self, on_draw=None, thin=False):
        self.on_draw = on_draw
        self.draws = 0
        self.frame = 0
        self.paused = False
        self.thin = thin                      # 테스트용: 위험한 프레임(입력·정지 중·새 객체)은 늘, 나머지는 4프레임마다 그린다
        self.seen = set()

    def _changed(self):
        import game_world
        now = {id(o) for layer in game_world.world for o in layer}
        new = bool(now - self.seen)
        self.seen = now
        return new

    def draw(self):
        import play_mode
        import transition
        transition.reveal(0.0)
        if self.paused:
            import pause_mode
            pause_mode.update_canvas = lambda: None
            pause_mode.draw()
        else:
            play_mode.draw()
        self.draws += 1
        if self.on_draw:
            self.on_draw(self)

    def step(self, act=None, god=True):
        import game_framework
        import play_mode
        p = play_mode.player
        if god and p is not None and p.state != 'DEAD':
            p.hp = p.max_hp
        if act:
            act(p)
            self.draw()                       # 입력으로 넣은 객체: 자기 update 전에 먼저 그려진다
        game_framework.frame_time = DT
        if not self.paused:
            play_mode.update()
        import effects
        if not self.thin or self.paused or effects.hit_stop_left > 0 or self._changed() or self.frame % 4 == 0:
            self.draw()
        self.frame += 1

    def run(self, seconds, act_at=None, god=True):
        """seconds 동안. act_at = {프레임: 함수(p)} (이 run 안에서 센 프레임)."""
        for i in range(int(round(seconds / DT))):
            self.step((act_at or {}).get(i), god=god)


GIVE = []          # fresh_play가 판마다 주는 증강 (장면을 증강을 든 채로 돌릴 때: blade_mutations())


def blade_mutations():
    import mutations
    return [mid for mid, m in mutations.MUTATIONS.items() if mutations.FAMILIES[m['family']].get('weapon') == 'blades']


def fresh_play(stage=1, weapon='blades', relic=False):
    """새 판: 은신처에서 시작해 stage까지 넘기고 방의 적을 지운다 (shoot_w1과 같은 순서)."""
    import camera
    import game_framework
    import game_world
    import play_mode
    import stage as stage_mod
    import transition
    meta.reset()
    if relic:
        meta.take_relic()
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    st = play_mode.stage
    for _ in range(stage):
        st = stage_mod.next_stage(st)
    play_mode.stage, play_mode.room = st, st.room
    for o in game_world.world[game_world.LAYER_UI]:
        if hasattr(o, 'stage'):
            o.stage = st
    play_mode.message_time = 0.0
    play_mode.clear_notice = 0.0
    import tutorial
    meta.state['hints'] = list(tutorial.HINTS)
    p = play_mode.player
    if stage:
        for o in list(game_world.world[game_world.LAYER_ENEMY]):
            game_world.remove_object(o)
    if weapon and weapon != 'pipe':
        p.give_weapon(weapon)
    if GIVE:
        import mutations
        for mid in GIVE:
            mutations.give(p, mid)
    camera.snap(p, st.room)
    transition.reveal(0.0)
    return play_mode, st, p


def dummy(x, p, room, hp=10 ** 6, kind='slum', y=None):
    import enemy_kinds
    import game_world
    e = enemy_kinds.make(kind, x, p.y if y is None else y, room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    e.hp = e.max_hp = hp
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def set_gauge(p, v):
    p.gauge.value = float(v)
    p.gauge.zone = p.gauge._zone_of(float(v))


def aim(p, dx, dy=0.0):
    p.mouse_x, p.mouse_y = p.x + dx, p.center[1] + dy


def press(p):
    p.attack_held = True
    p.request_attack()


def release(p):
    p.attack_held = False


def ult_ready(p):
    set_gauge(p, 95)
    for _ in range(3):
        p.request_enhance()


def ultimates():
    import game_world
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if getattr(o, 'is_ultimate', False)]


# ----------------------------------------------------------------------------------------------------------------
# 장면: (이름, 함수(runner)) . 함수는 fresh_play부터 끝까지 스스로 돈다. 동작이 실제로 나갔는지 확인할 값을 돌려준다.
def _ground(r, weapon='blades', foes=(230, 420)):
    play_mode, st, p = fresh_play(weapon=weapon)
    r.run(0.4)
    aim(p, 400)
    es = [dummy(p.x + d, p, st.room) for d in foes]
    return st, p, es


def scene_combo(r):
    st, p, es = _ground(r)
    r.run(1.2, {0: press, 1: release, 22: press, 23: release, 44: press, 45: release})
    return sum(e.max_hp - e.hp for e in es) > 0


def scene_whiff(r):
    st, p, es = _ground(r, foes=())
    r.run(1.2, {0: press, 1: release, 22: press, 23: release, 44: press, 45: release})
    return True


def scene_enh(level):
    def scene(r):
        st, p, es = _ground(r)
        set_gauge(p, 90 if level == 2 else 65)

        def go(p):
            for _ in range(level):
                p.request_enhance()
            press(p)
        r.run(1.0, {0: go, 1: release})
        return sum(e.max_hp - e.hp for e in es) > 0
    return scene


def scene_charge(r):
    st, p, es = _ground(r, foes=(230, 420, 560))
    r.run(2.2, {0: press, 100: release})
    return sum(e.max_hp - e.hp for e in es) > 0


def _airborne(p, lift=150):
    p.y += lift
    p.on_ground = False
    p.state = 'FALL'


def scene_air(r):
    st, p, es = _ground(r, foes=(90, 160))

    def go(p):
        _airborne(p)
        press(p)
    r.run(1.0, {0: go, 1: release})
    return True


def scene_plunge(r):
    st, p, es = _ground(r, foes=(40, 60))

    def go(p):
        _airborne(p)
        p.mouse_x, p.mouse_y = p.x, p.y - 400
        press(p)
    r.run(1.0, {0: go, 1: release})
    return True


def scene_air_charge(r):
    st, p, es = _ground(r, foes=(120, 200))

    def go(p):
        _airborne(p, 200)
        press(p)
    r.run(2.4, {0: go, 110: release})
    return True


def scene_dash(r):
    st, p, es = _ground(r)

    def go(p):
        p.request_dash()
        press(p)
    r.run(1.0, {0: go, 1: release})
    return sum(e.max_hp - e.hp for e in es) > 0


def scene_exec(r):
    st, p, es = _ground(r, foes=(160,))
    import config
    es[0].dash_marks = config.DASH_MARKS - 1
    es[0].dash_mark_left = 3.0

    def go(p):
        p.request_dash()
        press(p)
    r.run(1.6, {0: go, 1: release})
    return True


def scene_swap(r):
    st, p, es = _ground(r)
    p.give_weapon('pipe')

    def go(p):
        i = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'blades')
        p.swap_cool = 0.0
        p.swap_weapon(i, strike=True)
    r.run(1.0, {0: go})
    return sum(e.max_hp - e.hp for e in es) > 0


def _cast(p):
    ult_ready(p)
    press(p)


def scene_ult(n_foes, weapon='blades'):
    def scene(r):
        play_mode, st, p = fresh_play(weapon=weapon)
        r.run(0.4)
        aim(p, 400)
        es = [dummy(p.x + 200 + 120 * k * (1 if k % 2 == 0 else -1), p, st.room) for k in range(n_foes)]
        r.run(2.6 if weapon == 'blades' else 4.0, {0: _cast, 1: release})
        return not ultimates() and (n_foes == 0 or sum(e.max_hp - e.hp for e in es) > 0)
    return scene


def scene_ult_edge(r):
    play_mode, st, p = fresh_play()
    import config
    p.x = config.TILE * 2 + 30                                # 왼쪽 벽에 붙어 벽 쪽으로
    r.run(0.4)
    aim(p, -400)
    dummy(p.x + 60, p, st.room)
    r.run(2.6, {0: _cast, 1: release})
    return not ultimates()


def scene_ult_air(r):
    play_mode, st, p = fresh_play()
    r.run(0.4)
    aim(p, 400)
    es = [dummy(p.x + 260, p, st.room)]

    def go(p):
        _airborne(p, 200)
        _cast(p)
    r.run(2.6, {0: go, 1: release})
    return not ultimates() and es[0].hp < es[0].max_hp


def _mid_cast(r, what, at=20):
    play_mode, st, p = fresh_play()
    r.run(0.4)
    aim(p, 400)
    dummy(p.x + 260, p, st.room)
    r.run(at / 60, {0: _cast, 1: release})
    what(r, p, st)
    return p, st


def scene_ult_room(r):
    def go(r, p, st):
        st.cleared.discard(st.coord)
        st.enter_room(st.coord)                               # 시전 중 방을 옮긴다 (F5와 같은 길)
        r.run(1.6)
    for at in (2, 20, 55, 75):                                # 정지 중 / 감옥 / 대검이 떨어지는 중 / 닿은 뒤
        p, st = _mid_cast(r, go, at)
        assert not ultimates() and all(b.home for b in p.weapon.rig.blades)
    return True


def scene_ult_death(r):
    def go(r, p, st):
        p.invuln_left = p.steady_left = 0.0
        p.no_death = False
        p.hp = 1
        p.take_hit(10 ** 6, source='test')
        r.run(2.0, god=False)
    for at in (2, 40):
        _mid_cast(r, go, at)
    return True


def scene_ult_pause(r):
    def go(r, p, st):
        r.paused = True
        r.run(0.5)
        r.paused = False
        p.sync_inputs(pressed=lambda k: False, mouse_left=False)
        r.run(1.8)
    for at in (2, 40):
        _mid_cast(r, go, at)
    return not ultimates()


def scene_ult_boss(r):
    """탑 꼭대기: 아크에게 한 번, 아크를 쓰러뜨려 내려온 N-00에게 한 번 (보스 상한이 걸린다)."""
    import config
    import game_framework
    import stage as stage_mod
    play_mode, st, p = fresh_play(stage=0, relic=True)
    old = config.BOSS_INTRO
    config.BOSS_INTRO = False
    try:
        play_mode._go_stage('stage3')
        st = play_mode.stage
        st.enter_room(stage_mod.boss_room(st), 'L')
        p = play_mode.player
        p.no_death = True
        p.give_weapon('blades')
        r.run(1.0)
        hurt = []
        for k in range(2):
            b = st.boss
            if hasattr(b, 'finish_intro'):
                b.finish_intro()
            p.x = b.x - 300
            p.vx = 0.0
            p.invuln_left = 3.0                               # 보스에게 맞아 경직(HIT)이면 시전이 안 나간다: 풀릴 때까지
            for _ in range(120):
                if p.state != 'HIT':
                    break
                r.step()
            aim(p, 400)
            hp0 = b.hp
            r.run(2.6, {0: _cast, 1: release})
            hurt.append((b.hp < hp0 or k == 1) and not ultimates())     # N-00은 앞에서 막는다(검 방패): 끝까지 도는지만 본다
            if k == 0:
                b.take_damage(10 ** 7, from_x=p.x)            # 아크를 쓰러뜨린다 -> N-00이 내려온다
                r.run(3.0)
        return all(hurt) and type(st.boss).__module__ == "origin"
    finally:
        config.BOSS_INTRO = old
        game_framework.stack[:] = [play_mode]


BLADES_SCENES = [
    ('combo', scene_combo), ('whiff', scene_whiff), ('enh1', scene_enh(1)), ('enh2', scene_enh(2)), ('charge', scene_charge),
    ('air', scene_air), ('plunge', scene_plunge), ('air_charge', scene_air_charge), ('dash', scene_dash), ('exec', scene_exec),
    ('swap', scene_swap), ('ult0', scene_ult(0)), ('ult1', scene_ult(1)), ('ult4', scene_ult(4)), ('ult_edge', scene_ult_edge),
    ('ult_air', scene_ult_air), ('ult_room', scene_ult_room), ('ult_death', scene_ult_death), ('ult_pause', scene_ult_pause),
    ('ult_boss', scene_ult_boss),
]
OTHER_ULTS = [(f'ult_{w}', scene_ult(3, w)) for w in ('pipe', 'pistol', 'gauntlet', 'chain')]


# ----------------------------------------------------------------------------------------------------------------
# W3 (2026-12-11) 새 증강 열셋: 증강을 든 채로 그 증강이 걸리는 동작을 실제 프레임 순서로 돈다 (테스트 tests/test_w3_frames.py,
# 촬영 tools/shoot_w3.py가 같은 장면을 쓴다). 돌려주는 값 = 그 증강이 실제로 걸렸는가.
def _with(muts, weapon, foes=(230, 420), gauge=None, hp=None):
    import mutations
    play_mode, st, p = fresh_play(weapon=weapon)
    for mid in muts:
        mutations.give(p, mid)
    es = [dummy(p.x + d, p, st.room, hp=hp or 10 ** 6) for d in foes]
    aim(p, 400)
    if gauge is not None:
        set_gauge(p, gauge)
    return st, p, es


def _hurt(es):
    return sum(e.max_hp - e.hp for e in es)


def w3_air_reset(r):
    st, p, es = _with(('air_reset',), 'pipe', foes=(70, 120))
    r.run(0.3)
    used = []

    def go(p):
        _airborne(p, 130)
        p.jump_count = 2
        press(p)
    r.run(0.6, {0: go, 1: release, 20: lambda p: used.append(p.jump_count)})
    return bool(used) and used[0] < 2


def w3_dashcut_brink(r):
    import config
    st, p, es = _with(('dashcut_brink',), 'pipe', foes=(160,), gauge=95)
    r.run(0.3, {0: lambda p: set_gauge(p, 95)})

    def go(p):
        set_gauge(p, 95)
        p.request_dash()
        press(p)
    r.run(1.4, {0: go, 1: release})
    return _hurt(es) > 0 and config.DASH_MARKS == 3


def w3_ric_seek(r):
    st, p, es = _with(('ric_seek',), 'pistol', foes=(260,))
    r.run(0.3)

    def go(p):
        aim(p, 160, -300)                                   # 바닥을 쏜다 -> 튕겨 적에게 꺾여 든다
        press(p)
    r.run(1.0, {0: go, 30: release})
    return True


def w3_dshot_hover(r):
    st, p, es = _with(('dshot_hover',), 'pistol', foes=(300,))
    r.run(0.3)
    ys = []

    def go(p):
        _airborne(p, 200)
        p.vy = 0.0
        press(p)
    r.run(0.8, {0: go, 30: release, 12: lambda p: ys.append(getattr(p.weapon, 'hover_air', 0))})
    return bool(ys)


def w3_charge_vent(r):
    st, p, es = _with(('charge_vent',), 'gauntlet', foes=(150, 260), gauge=95)
    r.run(0.3, {0: lambda p: set_gauge(p, 95)})
    before = []
    r.run(2.4, {0: lambda p: (set_gauge(p, 96), press(p)), 95: lambda p: (before.append(p.gauge.value), set_gauge(p, 96)),
                100: release})
    return _hurt(es) > 0


def w3_crash_rebound(r):
    st, p, es = _with(('crash_rebound',), 'gauntlet', foes=(110,))
    r.run(0.3)
    r.run(2.4, {0: press, 100: release})
    return _hurt(es) > 0


def w3_link_swap(r):
    import mutations
    st, p, es = _with(('link_swap',), 'chain', foes=(180, 380))
    p.give_weapon('pipe')
    i = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'chain')
    p.swap_weapon(i, strike=False)
    r.run(0.3)

    def swap(p):
        j = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'pipe')
        p.swap_cool = 0.0
        p.swap_weapon(j, strike=True)
    seen = []

    def look(p):
        import game_world
        seen.append(any(type(o).__name__ == 'LinkSlam' for o in game_world.world[game_world.LAYER_EFFECT]))
    r.run(2.0, {0: press, 1: release, 30: lambda p: mutations.bind(p, es), 40: swap, 42: look})   # 묶기는 갈고리가 둘을 걸 때와 같은 함수
    return mutations.has(p, 'link_swap') and seen == [True]


def w3_pierce_mark(r):
    st, p, es = _with(('pierce_mark',), 'chain', foes=(200, 300))
    r.run(0.3)
    r.run(1.2, {0: press, 1: release})
    return any(getattr(e, 'dash_marks', 0) > 0 for e in es)


def w3_bstick_recall(r):
    st, p, es = _with(('bstick_wound', 'bstick_recall'), 'blades', foes=(220,))
    r.run(0.3)

    def back(p):
        aim(p, -400)
        p.request_dash()
    r.run(1.4, {0: press, 1: release, 30: back})
    return not any(b.host is not None for b in p.weapon.rig.blades)


def w3_borbit_veil(r):
    st, p, es = _with(('borbit_veil',), 'blades', foes=(230,), gauge=70)
    r.run(0.3)
    hit = []

    def enh(p):
        set_gauge(p, 70)
        p.request_enhance()

    def strike(p):
        hp = p.hp
        p.invuln_left = 0.0
        p.take_hit(10, source=es[0])
        hit.append(p.hp == hp)
    r.run(1.2, {0: enh, 20: strike})
    return hit == [True]


def _feast(mid, zone_gauge, weapon='pipe', dash=False):
    def scene(r):
        st, p, es = _with((mid,), weapon, foes=(120,), gauge=zone_gauge, hp=10 ** 6 if dash else 5)
        r.run(0.2)
        p.hp = p.max_hp - 40
        hp0 = []

        def go(p):
            set_gauge(p, zone_gauge)
            hp0.append(p.hp)
            if dash:
                es[0].dash_marks = 2
                es[0].dash_mark_left = 3.0
                p.request_dash()
            press(p)
        best = []
        acts = {k: (lambda p: best.append(p.hp)) for k in range(4, 96, 4)}   # 위험 구간은 처치 게이지로 곧 오버로드: 가장 높았던 때를 본다
        acts.update({0: go, 1: release})
        r.run(1.6, acts, god=False)
        return max(best) > hp0[0]
    return scene


W3_SCENES = [
    ('w3_air_reset', w3_air_reset), ('w3_dashcut_brink', w3_dashcut_brink), ('w3_ric_seek', w3_ric_seek),
    ('w3_dshot_hover', w3_dshot_hover), ('w3_charge_vent', w3_charge_vent), ('w3_crash_rebound', w3_crash_rebound),
    ('w3_link_swap', w3_link_swap), ('w3_pierce_mark', w3_pierce_mark), ('w3_bstick_recall', w3_bstick_recall),
    ('w3_borbit_veil', w3_borbit_veil), ('w3_ember_feast', _feast('ember_feast', 92)),
    ('w3_bloom_feast', _feast('bloom_feast', 75)), ('w3_dash_feast', _feast('dash_feast', 50, dash=True)),
]
