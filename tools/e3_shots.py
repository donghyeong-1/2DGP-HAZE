"""E3 촬영 (2026-12-10): 보스 공격 표, 발판 아래로 떨어지는 공격, 터지는 적, 화려한 순간의 예고, 번쩍임 줄이기.

실제 창(--display 또는 HAZE_DISPLAY 모니터)에서 찍는다. 설정·저장은 임시 폴더(x4_shots.Shooter). 주인공은 테스트 모드(무적).
그림은 원래 크기(1배)로 자른다. '전'은 이 파일을 예전 커밋의 작업 폴더에 복사해 그 폴더에서 --tag before로 돌린다
(새 속성에 기대지 않게 getattr로만 읽는다). 결과는 shots/review/ (커밋하지 않는다).

  python tools/e3_shots.py shoot --tag after --display 2 [--scene table_crasher fall_meteor ...]
  (예전 커밋 폴더에서) python tools/e3_shots.py shoot --tag before --out <이 저장소>/shots/review/e3_raw
  python tools/e3_shots.py compose      # E3_table_<보스>.png, E3_fall_<공격>.png, E3_explode_<적>.png, ... (위 전, 아래 후)
장면: table_crasher table_gatekeeper table_ark / fall_rubble fall_pillars fall_meteor fall_vault /
      explode_cart explode_cart_broken explode_volatile / explode_many / readable / reduce_flash
"""
import argparse
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

DT = 1 / 60
TW, TH = 700, 430                       # 공격 표 한 칸 (원래 크기)
T = 60
NOTES = {}                               # 장면별 덧붙일 글 (프레임 시간 등)


def _until(s, cond, limit=600):
    n = 0
    while not cond() and n < limit:
        s.step()
        n += 1
    return n < limit


def _crop(s, img, cx, cy, w=TW, h=TH, up=0.74):
    from x4_shots import crop_around
    return crop_around(s, img, cx, cy, w, h, up=up)


def _start(s, kind, phase, place):
    import e2_shots as E
    return E._start(s, kind, phase, place)


def _force(b, kind, pattern):
    import e2_shots as E
    E._force(b, kind, pattern)


# ----- 1. 공격 표: 공격마다 예고 · 출발 · 지나감 · 닿음 · 여운 -----
def _attack_row(s, kind, pattern, phase, dist, moments, center=None, setup=None):
    """moments: [(글, 조건 함수(b) 또는 None, 그 뒤 더 돌릴 프레임)]. 조건이 None이면 바로."""
    def place(p, b):
        p.x, p.y = max(120, b.x - dist), b.y
    st, b = _start(s, kind, phase, place)
    if setup:
        setup(s, st, b)
    _force(b, kind, pattern)
    if not _until(s, lambda: b.state == 'ATTACK', 400):
        print('경고: 공격이 시작되지 않았다', kind, pattern)
        return []
    out = []
    for text, cond, extra in moments:
        if cond is not None:
            _until(s, lambda: cond(b), 400)
        if extra:
            s.step(extra)
        img = s.grab()
        cx, cy = center(s, b) if center else ((b.x + s.p.x) / 2, min(b.y, s.p.y))
        out.append((_crop(s, img, cx, cy), f'{kind} {pattern} {phase}P · {text}'))
    return out


def _w(k):
    return lambda b: b.attack_time >= b._windup_time() * k


def _after_windup(sec):
    return lambda b: b.attack_time >= b._windup_time() + sec


def _generic(sec_hit=0.2):
    return [('예고', _w(0.6), 0), ('출발', _after_windup(1 / 60), 0), ('지나감 +0.08s', _after_windup(0.08), 0),
            (f'닿음 +{sec_hit:.2f}s', _after_windup(sec_hit), 0), ('여운 +0.6s', _after_windup(0.6), 0)]


def scene_table_crasher(s):
    out = []
    lob_gone = {}

    def lob_landed(b):
        import game_world
        lobs = [o for layer in game_world.world for o in layer if type(o).__name__ == 'Lob']
        if lobs:
            lob_gone['seen'] = True
        return lob_gone.get('seen') and not lobs

    def debris_landed(b):
        import game_world
        ds = [o for layer in game_world.world for o in layer if type(o).__name__ == 'Debris']
        return any(getattr(d, 'falling', False) and d.y <= d.floor_y + 40 for d in ds) or (not ds and b.attack_time > 2)

    def debris_falling(b):
        import game_world
        return any(getattr(o, 'falling', False) for layer in game_world.world for o in layer if type(o).__name__ == 'Debris')

    def pillar_state(want):
        def f(b):
            import game_world
            return any(getattr(o, 'state', '') == want for layer in game_world.world for o in layer
                       if type(o).__name__ == 'ScrapPillar')
        return f
    out += _attack_row(s, 'crasher', 'smash', 1, 200, _generic(0.12))
    out += _attack_row(s, 'crasher', 'combo', 1, 230, [
        ('예고', _w(0.6), 0), ('1타', lambda b: getattr(b, 'hits_done', 0) >= 1, 2),
        ('2타', lambda b: getattr(b, 'hits_done', 0) >= 2, 2), ('3타 마무리', lambda b: getattr(b, 'hits_done', 0) >= 3, 2),
        ('여운 +0.4s', None, 24)])
    out += _attack_row(s, 'crasher', 'slam', 1, 450, _generic(0.3))
    out += _attack_row(s, 'crasher', 'leap', 1, 500, [
        ('예고', _w(0.6), 0), ('출발', lambda b: not b.on_ground, 1), ('공중', None, 14),
        ('착지', lambda b: not getattr(b, 'leaping', False), 1), ('여운 +0.5s', None, 30)],
        center=lambda s, b: ((b.x + s.p.x) / 2, min(b.y, s.p.y)))
    out += _attack_row(s, 'crasher', 'toss', 1, 450, [
        ('예고', _w(0.6), 0), ('출발', _after_windup(1 / 60), 1), ('지나감', None, 14),
        ('닿음', lob_landed, 0), ('여운 +0.5s', None, 30)])
    out += _attack_row(s, 'crasher', 'rubble', 1, 450, [
        ('예고(발 구르기 전)', _w(0.6), 0), ('출발(발 구르기)', _after_windup(1 / 60), 1),
        ('지나감(떨어지는 중)', debris_falling, 4), ('닿음', debris_landed, 1), ('여운 +0.5s', None, 30)],
        center=lambda s, b: (s.p.x, s.p.y))
    out += _attack_row(s, 'crasher', 'charge', 1, 750, [
        ('예고', _w(0.6), 0), ('출발', _after_windup(0.05), 0), ('지나감', _after_windup(0.3), 0),
        ('닿음(벽)', lambda b: getattr(b, 'crash_count', 0) > 0 or b.state != 'ATTACK', 1), ('여운 +0.5s', None, 30)],
        center=lambda s, b: (b.x, b.y), setup=lambda s, st, b: setattr(s.p, 'x', 3 * 60))
    out += _attack_row(s, 'crasher', 'pillars', 2, 450, [
        ('예고', _w(0.6), 0), ('출발(그림자)', _after_windup(1 / 60), 2), ('지나감(떨어짐)', pillar_state('fall'), 4),
        ('닿음', pillar_state('stand'), 1), ('여운 +0.5s', None, 30)],
        center=lambda s, b: (s.p.x, s.p.y))
    return out


def scene_table_gatekeeper(s):
    out = []

    def marks():
        import game_world
        return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'SummonMark']

    def vault_setup(s, st, b):
        s.p.x, s.p.y = 9 * 60 + 30, st.room.height - 11 * 60
    out += _attack_row(s, 'gatekeeper', 'slam', 1, 220, _generic(0.3))
    out += _attack_row(s, 'gatekeeper', 'shove', 1, 150, _generic(0.12))
    out += _attack_row(s, 'gatekeeper', 'charge', 1, 700, [
        ('예고', _w(0.6), 0), ('출발', _after_windup(0.05), 0), ('지나감', _after_windup(0.3), 0),
        ('닿음/멈춤', lambda b: b.attack_time >= b._windup_time() + b._active_time() - 0.02 or getattr(b, 'stunned_left', 0) > 0, 1),
        ('여운 +0.5s', None, 30)], center=lambda s, b: (b.x, b.y))
    out += _attack_row(s, 'gatekeeper', 'vault', 1, 500, [
        ('예고', _w(0.6), 0), ('출발', lambda b: not b.on_ground, 1), ('공중', None, 14),
        ('착지', lambda b: b.state != 'ATTACK' or (b.on_ground and b.attack_time > b._windup_time() + 0.2), 1),
        ('여운 +0.5s', None, 30)], center=lambda s, b: (b.x, b.y + 60), setup=vault_setup)
    out += _attack_row(s, 'gatekeeper', 'call', 1, 500, [
        ('예고', _w(0.6), 0), ('출발(표시)', lambda b: bool(marks()), 3), ('표시 +0.4s', None, 21),
        ('닿음(등장)', lambda b: not marks(), 4), ('여운 +0.4s', None, 24)],
        center=lambda s, b: (marks()[0].x, marks()[0].y) if marks() else (s.p.x, s.p.y))
    return out


def scene_table_ark(s):
    out = []
    out += _attack_row(s, 'ark', 'barrage', 1, 450, _generic(0.25))
    out += _attack_row(s, 'ark', 'slash', 1, 400, [
        ('예고(흩어지기 전)', lambda b: b.attack_time >= 0.06, 0), ('출발(흩어짐)', lambda b: b.attack_time >= 0.22, 0),
        ('나타남', lambda b: getattr(b, 'teleported', False), 3), ('베기', _after_windup(0.02), 0), ('여운 +0.4s', None, 24)])
    out += _attack_row(s, 'ark', 'absorb', 2, 400, _generic(0.5))
    out += _attack_row(s, 'ark', 'overcharge', 2, 400, _generic(0.3))
    out += _attack_row(s, 'ark', 'field', 1, 300, _generic(0.25))
    out += _attack_row(s, 'ark', 'crystals', 3, 400, _generic(0.3))
    return out


# ----- 2. 떨어지는 공격: 발판 아래의 주인공 -----
UNDER = (9 * 60 + 30, 120)      # boss_arena 왼쪽 얇은 발판 밑 바닥 (주인공 발)


def _fall_series(s, b, frames, cx, cy, every):
    out = []
    for i in range(frames):
        s.step(every)
        out.append((_crop(s, s.grab(), cx, cy, 760, 760, up=0.86), f'+{(i + 1) * every / 60:.2f}s'))
    return out


def scene_fall_rubble(s):
    def place(p, b):
        p.x, p.y = UNDER
    st, b = _start(s, 'crasher', 1, place)
    b.cooldown = 99.0
    b._stomp_rubble()
    return _fall_series(s, b, 8, s.p.x, s.p.y, 9)


def scene_fall_pillars(s):
    def place(p, b):
        p.x, p.y = UNDER
    st, b = _start(s, 'crasher', 2, place)
    b.cooldown = 99.0
    b._drop_pillars()
    return _fall_series(s, b, 8, s.p.x, s.p.y, 8)


def _origin(s, phase):
    import game_world
    import origin
    import e2_shots as E
    st, ark = _start(s, 'ark', 1, lambda p, b: None)
    game_world.remove_object(ark)
    b = origin.spawn(st.room, s.p)
    b.finish_intro()
    st.boss = b
    b.phase = phase
    b.command_done = True
    b.cooldown = 99.0
    s.p.x, s.p.y = UNDER
    b.x = s.p.x + 520
    b.alt = origin.floor_at(st.room, b.x, s.p.y + 4)
    b.y = b.alt + config_origin()['hover']
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    b.rng = random.Random(4)
    s.step(20)
    _ = E
    return st, b


def config_origin():
    import config
    return config.ORIGIN


def scene_fall_meteor(s):
    st, b = _origin(s, 3)
    b.start_pattern('meteor')
    return _fall_series(s, b, 8, s.p.x + 150, s.p.y, 12)


def scene_fall_vault(s):
    """문지기방: 매달린 벽 밑 왼쪽 발판의 주인공에게 방 반대쪽에서 뛰어 찍기."""
    def place(p, b):
        p.x, p.y = 9 * 60 + 30, 11 * 60 * 0 + 420
    st, b = _start(s, 'gatekeeper', 1, place)
    s.p.y = st.room.height - 11 * 60
    _force(b, 'gatekeeper', 'vault')
    b.cooldown = 0.0
    _until(s, lambda: b.state == 'ATTACK', 300)
    _until(s, lambda: b.attack_time >= b._windup_time(), 200)
    out = []
    for i in range(8):
        s.step(6)
        out.append((_crop(s, s.grab(), 640 + 360, 420, 1300, 760, up=0.75), f'+{(i + 1) * 0.1:.1f}s  boss=({b.x:.0f},{b.y:.0f})'))
    return out


# ----- 3. 터지는 적 -----
def _practice(s):
    import b0_shots as B
    return B.practice_room(s)


def _explode_series(s, make, n=9, every=3, w=640, h=520):
    import options
    p = _practice(s)
    options.test_mode = True
    e, trigger = make(s, p)
    s.step(6)
    cx, cy = e.x, e.y
    out = [(_crop(s, s.grab(), cx, cy, w, h, up=0.7), '직전')]
    trigger()
    for i in range(n):
        s.step(every)
        out.append((_crop(s, s.grab(), cx, cy, w, h, up=0.7), f'+{(i + 1) * every / 60:.2f}s'))
    return out


def _cart(s, p, dx=260):
    import enemy_kinds
    import game_world
    import play_mode
    e = enemy_kinds.make('cart', p.x + dx, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def scene_explode_cart(s):
    """자폭 수레가 그 자리에서 터진다 (가까이서 예고 뒤 터지는 것과 같은 함수)."""
    def make(s, p):
        e = _cart(s, p)
        return e, lambda: e.explode(e.stats['damage'], e.stats['blast_enemy'] // 2)
    return _explode_series(s, make)


def scene_explode_cart_broken(s):
    """부순 수레: 예고 고리가 조여 든 뒤 터진다."""
    def make(s, p):
        e = _cart(s, p)
        return e, lambda: e.take_damage(9999, from_x=p.x)
    return _explode_series(s, make, n=10, every=5)


def scene_explode_volatile(s):
    """폭발 정예: 쓰러진 뒤 예고 고리가 조여 들고 터진다."""
    def make(s, p):
        import enemy_kinds
        import game_world
        import play_mode
        e = enemy_kinds.make('slum', p.x + 260, p.y, play_mode.room, p)
        e.stats = dict(e.stats, speed=0.0, sight=0)
        e.make_elite('volatile')
        game_world.add_object(e, game_world.LAYER_ENEMY)
        return e, lambda: e.take_damage(9999, from_x=p.x)
    return _explode_series(s, make, n=10, every=5)


def scene_explode_many(s):
    """수레 여섯이 한꺼번에 터진다: 화면 전체 + 터지는 1초 동안 한 프레임 update·draw 시간 (세 번 되풀이).
    draw는 play_mode.draw 뒤 1칸 읽기(GPU가 다 칠할 때까지)까지만 잰다. 촬영용 전체 화면 읽기는 시간에 넣지 않는다 (o4_shots s_perf와 같은 방식)."""
    import ctypes
    import game_framework
    import options
    import play_mode
    import pico2d.pico2d as p2
    from pico2d import clear_canvas
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_Rect, SDL_RenderReadPixels
    px = (ctypes.c_ubyte * 4)()
    ups, draws, base_u, base_d = [], [], [], []
    shots = []
    for rep in range(3):
        p = _practice(s)
        options.test_mode = True
        carts = [_cart(s, p, dx) for dx in (-520, -340, -170, 170, 340, 520)]
        s.step(6)
        for i in range(-30, 60):
            if i == 0:
                for e in carts:
                    e.explode(e.stats['damage'], e.stats['blast_enemy'] // 2)
            p.hp = p.max_hp
            game_framework.frame_time = DT
            t0 = time.perf_counter()
            play_mode.update()
            t1 = time.perf_counter()
            clear_canvas()
            t2 = time.perf_counter()
            ns = dict(play_mode.__dict__)
            ns['update_canvas'] = lambda: None
            ns['clear_canvas'] = lambda: None
            exec(s.draw_src + chr(10) + 'draw()', ns)
            SDL_RenderReadPixels(p2.renderer, SDL_Rect(0, 0, 1, 1), SDL_PIXELFORMAT_RGBA32, px, 4)
            t3 = time.perf_counter()
            (ups if i >= 0 else base_u).append((t1 - t0) * 1000)
            (draws if i >= 0 else base_d).append((t3 - t2) * 1000)
            if rep == 0 and i in (1, 6, 14, 30):
                shots.append((s.grab(), f'여섯 대 동시 +{(i + 1) / 60:.2f}s'))

    def st(v):
        v = sorted(v)
        return f'{sum(v) / len(v):.2f}/{v[int(len(v) * 0.95)]:.2f}'
    note = (f'터지는 1초 update 평균/p95 {st(ups)}ms, draw {st(draws)}ms · 터지기 전 update {st(base_u)}, draw {st(base_d)} '
            f'(3회 x 60프레임)')
    print('explode_many', note)
    NOTES['explode_many'] = note
    return shots


# ----- 4. 가장 화려한 순간에 예고가 읽히는가 (화면 전체) -----
def scene_readable(s):
    out = []
    for kind, pattern, phase, dist, sec in (('crasher', 'combo', 2, 230, None), ('crasher', 'rubble', 2, 450, 0.25),
                                            ('gatekeeper', 'call', 2, 500, None)):
        def place(p, b, dist=dist):
            p.x, p.y = max(120, b.x - dist), b.y
        st, b = _start(s, kind, phase, place)
        _force(b, kind, pattern)
        _until(s, lambda: b.state == 'ATTACK', 400)
        if pattern == 'combo':
            _until(s, lambda: getattr(b, 'hits_done', 0) >= 3, 400)
            s.step(3)
        elif pattern == 'call':
            _until(s, lambda: b.attack_time >= b._windup_time() + 0.3, 300)
        else:
            _until(s, lambda: b.attack_time >= b._windup_time() + sec, 300)
        out.append((s.grab(), f'{kind} {pattern} {phase}P 화면 전체'))
    return out


def scene_reduce_flash(s):
    import options
    out = []
    for flag in (False, True):
        options.reduce_flash = flag
        word = '켬' if flag else '끔'

        def place(p, b):
            p.x, p.y = max(120, b.x - 230), b.y
        st, b = _start(s, 'crasher', 1, place)
        _force(b, 'crasher', 'combo')
        _until(s, lambda: b.state == 'ATTACK', 400)
        _until(s, lambda: getattr(b, 'hits_done', 0) >= 3, 400)
        s.step(3)
        out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, b.y, 900, 520), f'크래셔 마무리 · 번쩍임 줄이기 {word}'))
        p = _practice(s)
        options.test_mode = True
        e = _cart(s, p)
        s.step(4)
        e.explode(e.stats['damage'], e.stats['blast_enemy'] // 2)
        s.step(4)
        out.append((_crop(s, s.grab(), e.x, e.y, 900, 520), f'수레 폭발 +0.07s · 번쩍임 줄이기 {word}'))
    options.reduce_flash = False
    return out


SCENES = ('table_crasher', 'table_gatekeeper', 'table_ark', 'fall_rubble', 'fall_pillars', 'fall_meteor', 'fall_vault',
          'explode_cart', 'explode_cart_broken', 'explode_volatile', 'explode_many', 'readable', 'reduce_flash')
BOARD = {'table_crasher': ('E3_table_crasher', 5), 'table_gatekeeper': ('E3_table_gatekeeper', 5),
         'table_ark': ('E3_table_ark', 5), 'fall_rubble': ('E3_fall_rubble', 9), 'fall_pillars': ('E3_fall_pillars', 8),
         'fall_meteor': ('E3_fall_meteor', 8), 'fall_vault': ('E3_fall_vault', 8), 'explode_cart': ('E3_explode_cart', 10),
         'explode_cart_broken': ('E3_explode_cart_broken', 11), 'explode_volatile': ('E3_explode_volatile', 11),
         'explode_many': ('E3_explode_many', 4), 'readable': ('E3_readable', 3), 'reduce_flash': ('E3_reduce_flash', 4)}


class GameClock:
    """postfx(블러·굴절)는 벽시계(time.monotonic)로 돈다. 촬영은 실제 시간보다 빨리 프레임을 돌리므로 그대로 두면
    0.3초짜리 굴절이 몇 초 동안 남은 것처럼 찍힌다. 촬영 중에는 게임 시간(돌린 프레임 x 1/60초)으로 바꾼다."""
    def __init__(self):
        self.t = 1000.0

    def monotonic(self):
        return self.t

    def __getattr__(self, name):
        return getattr(time, name)


CLOCK = GameClock()


def _install_clock(s):
    import play_mode
    import postfx
    postfx.time = CLOCK
    orig_update = play_mode.update

    def update(*a, **k):
        CLOCK.t += DT
        return orig_update(*a, **k)
    play_mode.update = update


def shoot(a):
    import options
    from x4_shots import Shooter
    s = Shooter(a.display)
    _install_clock(s)
    options.test_mode = True
    out = os.path.join(a.out, a.tag)
    os.makedirs(out, exist_ok=True)
    for name in a.scene or SCENES:
        random.seed(11)
        tiles = globals()['scene_' + name](s)
        labels = []
        for i, (img, text) in enumerate(tiles):
            img.save(os.path.join(out, f'{name}_{i}.png'))
            labels.append(text)
        json.dump(dict(labels=labels, note=NOTES.get(name, '')), open(os.path.join(out, f'{name}.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
        print(a.tag, name, len(tiles), '장')
    s.close()


def compose(a):
    from PIL import Image
    from x4_shots import label, sheet
    for name in SCENES:
        title, cols = BOARD[name]
        rows = {}
        for tag, word in (('before', '전'), ('after', '후')):
            jp = os.path.join(a.out, tag, f'{name}.json')
            if not os.path.exists(jp):
                continue
            meta = json.load(open(jp, encoding='utf-8'))
            note = f' [{meta["note"]}]' if meta.get('note') else ''
            rows[tag] = [label(Image.open(os.path.join(a.out, tag, f'{name}_{i}.png')).convert('RGB'), f'{word} · {t}{note}')
                         for i, t in enumerate(meta['labels'])]
        if not rows:
            continue
        tiles = []
        size = next(iter(rows.values()))[0].size
        blank = Image.new('RGB', size, (24, 24, 24))
        if name.startswith('table_'):                      # 공격마다 전 줄 다음 후 줄
            n = max(len(r) for r in rows.values())
            for k in range(0, n, cols):
                for tag in ('before', 'after'):
                    r = rows.get(tag, [])[k:k + cols]
                    tiles += [t if t.size == size else t.resize(size) for t in r] + [blank] * (cols - len(r))
        else:
            for tag in ('before', 'after'):
                r = rows.get(tag, [])
                for k in range(0, max(len(r), 1), cols):
                    part = r[k:k + cols]
                    tiles += [t if t.size == size else t.resize(size) for t in part] + [blank] * (cols - len(part))
        sheet(tiles, cols, os.path.join(a.review, f'{title}.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'e3_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    a = ap.parse_args()
    if a.what == 'shoot':
        shoot(a)
    else:
        compose(a)


if __name__ == '__main__':
    main()
