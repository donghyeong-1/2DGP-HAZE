"""F3 촬영 (2026-12-14): 한 판에 자주 보이는 이펙트를 실제 창에서 전·후로 찍는다.

실제 창(--display 또는 HAZE_DISPLAY 모니터)에서 찍는다. 설정·저장은 임시 폴더(x4_shots.Shooter). 주인공은 테스트 모드(무적).
그림은 원래 크기(1배)로 자른다. 결과는 shots/review/ (커밋하지 않는다).

  python tools/fx_f3_shots.py shoot --tag before --display 2 [--scene land dash ...]
  python tools/fx_f3_shots.py shoot --tag after --display 2
  python tools/fx_f3_shots.py compose        # shots/review/F3_<장면>.png (위 전, 아래 후, 이펙트마다 프레임을 이어 붙임)
  python tools/fx_f3_shots.py perf --tag before   # 적 여덟이 한꺼번에 죽는 순간의 프레임 시간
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
NOTES = {}
LONG = [False]          # F3-fix: 죽음 장면을 흩어짐이 끝날 때(2초)까지 찍는다


def set_look(look):
    """F3-fix 세 줄 비교: 같은 코드에서 한 줄 스위치로 'before'(F3 전 그림) / 'f3'(F3) / 'fix'(지금)를 고른다.
    코드를 직접 바꾼 장면(상자·물약·대시·물결)은 스위치로 못 돌리므로 f3_raw/before를 그대로 쓴다."""
    import effects
    if look in ('before', 'f3'):
        effects.F3_KILL = effects.F3_DISSOLVE = False
        for k in getattr(effects, 'F3FIX_OFF', ()):
            setattr(effects, k, False)
        effects.F3_SWAP.clear()
        effects.F3_SWAP.update(getattr(effects, 'F3_SWAP_F3', {}))
    if look == 'before':
        effects.F3_SWAP.clear()


def _crop(s, img, cx, cy, w=420, h=300, up=0.7):
    from x4_shots import crop_around
    return crop_around(s, img, cx, cy, w, h, up=up)


def _room(s, cell=(5, 0)):
    import options
    random.seed(7)
    p = s.new_room(cell=cell, gauge=50)
    options.test_mode = True
    s.step(20)
    import b0_shots as B
    B.clear_cards()                     # 구역 이름 카드가 화면 가운데를 가리지 않게
    return p


def _series(s, cx, cy, n, every, w=420, h=300, up=0.7, first=None):
    out = []
    if first:
        out.append((_crop(s, s.grab(), cx() if callable(cx) else cx, cy() if callable(cy) else cy, w, h, up), first))
    for i in range(n):
        s.step(every)
        out.append((_crop(s, s.grab(), cx() if callable(cx) else cx, cy() if callable(cy) else cy, w, h, up),
                    f'+{(i + 1) * every / 60:.2f}s'))
    return out


# ----- 주인공 움직임 -----
def scene_land(s):
    """높은 곳에서 떨어져 착지: 착지 먼지."""
    p = _room(s)
    x0, y0 = p.x, p.y
    p.y += 240
    p.on_ground = False
    p.air_time = 1.0
    n = 0
    while not p.on_ground and n < 200:
        s.step(1)
        n += 1
    return _series(s, x0, y0, 7, 2, first='닿는 순간')


def scene_dash(s):
    """땅에서 대시 출발: 발밑 먼지."""
    p = _room(s)
    x0, y0 = p.x, p.y
    s.mouse_at(p.x + 400, p.y + 30)
    p.request_dash()
    return _series(s, x0 + 60, y0, 7, 2, w=480, first='출발')


# ----- 일반 적 죽음 -----
def _death(s, kind, dx=170):
    import enemy_kinds
    import game_world
    import play_mode
    p = _room(s)
    e = enemy_kinds.make(kind, p.x + dx, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    s.step(8)
    cx, cy = e.x, e.y
    first = (_crop(s, s.grab(), cx, cy), '직전')
    e.take_damage(99999, from_x=p.x)
    if LONG[0]:
        out = [first]
        for t, lab in ((2, '+0.03s'), (4, '+0.10s')):
            s.step(t)
            out.append((_crop(s, s.grab(), cx, cy), lab))
        return out + [(img, f'+{float(lab[1:-1]) + 0.1:.2f}s') for img, lab in _series(s, cx, cy, 11, 10)]
    return [first] + _series(s, cx, cy, 9, 7)


def scene_death_slum(s):
    return _death(s, 'slum')


def scene_death_hound(s):
    return _death(s, 'hound')


def scene_death_drone(s):
    return _death(s, 'drone')


def scene_death_rat(s):
    return _death(s, 'rat')


def scene_death_knight(s):
    return _death(s, 'knight')


# ----- 장치 -----
def scene_crate(s):
    """상자가 부서진다."""
    import devices
    import game_world
    p = _room(s)
    c = devices.Crate(p.x + 160, p.y, p, set(), ('f3', 0), 3)
    game_world.add_object(c, game_world.LAYER_EFFECT)
    s.step(4)
    first = (_crop(s, s.grab(), c.x, c.y), '직전')
    c.smash()
    return [first] + _series(s, c.x, c.y, 8, 3)


def scene_potion(s):
    """물약 (Q): 회복."""
    p = _room(s)
    p.hp = p.max_hp // 3
    p.potions = max(1, getattr(p, 'potions', 1))
    p.potion_cool = 0
    first = (_crop(s, s.grab(), p.x, p.y), '직전')
    orig = p.max_hp
    p.drink_potion()
    out = [first]
    for i in range(7):
        s.step(3)
        p.hp = min(p.hp, orig)
        out.append((_crop(s, s.grab(), p.x, p.y), f'+{(i + 1) * 3 / 60:.2f}s'))
    return out


def scene_reward(s):
    """방 보상(회복·조각): 지금은 글자만 뜬다."""
    import play_mode
    p = _room(s)
    st = play_mode.stage
    first = (_crop(s, s.grab(), p.x, p.y), '직전')
    st.grant_reward('heal')
    st.grant_reward('shards')
    return [first] + _series(s, p.x, p.y, 7, 4)


# ----- 보스 -----
def scene_gk_slam(s):
    import e3_shots as E
    out = E._attack_row(s, 'gatekeeper', 'slam', 1, 220, [
        ('닿음', E._after_windup(1 / 60), 0), ('+0.07s', None, 4), ('+0.13s', None, 4), ('+0.2s', None, 4),
        ('+0.3s', None, 6), ('+0.45s', None, 9), ('+0.6s', None, 9)])
    return [(img.crop((0, 40, 712, 440)), t.split("· ")[-1]) for img, t in out]   # F3-fix: 양옆으로 달리는 흙먼지 벽이 보이게 넓게


def scene_boss_hit(s):
    """철파이프로 문지기를 때린다 (보스가 맞을 때)."""
    import e2_shots as E2

    def place(p, b):
        p.x, p.y = b.x - 120, b.y
    st, b = E2._start(s, 'gatekeeper', 1, place)
    b.cooldown = 99.0
    p = s.p
    s.mouse_at(b.x, b.y + 60)
    s.press()
    s.step(1)
    s.release()
    out = []
    for i in range(8):
        s.step(2)
        out.append((_crop(s, s.grab(), b.x - 40, b.y, 480, 340), f'+{(i + 1) * 2 / 60:.2f}s'))
    return out


def scene_volatile(s):
    import e3_shots as E
    out = E.scene_explode_volatile(s)
    return [(img.crop((60, 60, 580, 480)), t) for img, t in out[3:]]


def scene_wave(s):
    """물결 전투: 다음 적이 나올 자리(예고 0.6초) -> 나타남."""
    import enemy_kinds
    import game_world
    import play_mode
    p = _room(s)
    st = play_mode.stage
    e = enemy_kinds.make('slum', p.x + 200, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    st.waves, st.wave_timer, st.wave_index = [[e]], None, 1
    st.wave_total = 2
    cx, cy = e.x, e.y
    first = (_crop(s, s.grab(), cx, cy), '직전')
    play_mode.room.locked = True             # F3-fix: 잠긴 방이어야 예고 뒤에 적이 나온다 (나타나는 순간까지 찍는다)
    st._advance_wave()
    return [first] + _series(s, cx, cy, 10, 5)


def scene_wave_mix(s):
    """F3-fix: 물결에 작은·보통·큰 적(쥐·죄수·기사)이 한꺼번에 나온다 (전체 화면, 원래 크기). 기둥 높이가 적 키를 따르는지."""
    import enemy_kinds
    import play_mode
    p = _room(s)
    st = play_mode.stage
    es = []
    for k, dx in (('rat', 150), ('slum', 300), ('knight', -200)):
        e = enemy_kinds.make(k, p.x + dx, p.y, play_mode.room, p)
        e.stats = dict(e.stats, speed=0.0, sight=0)
        es.append(e)
    st.waves, st.wave_timer, st.wave_index = [es], None, 1
    st.wave_total = 2
    cx, cy = p.x + 50, p.y
    play_mode.room.locked = True
    st._advance_wave()
    return _series(s, cx, cy, 9, 6, w=760, h=320)


def scene_volatile_factory(s):
    """폭발 정예가 공장(구역 2) 바닥 위에서 터진다: 불길이 바닥 색에 묻히는지."""
    import b0_shots as B
    import enemy_kinds
    import game_world
    import options
    import play_mode
    import stage as stage_mod
    import config
    import play_mode as pm
    config.BOSS_INTRO = False
    pm.enter()
    st = pm.stage
    for _ in range(2):
        st = stage_mod.next_stage(st)
    pm.stage = st
    st.enter_room(st.start_coord, 'L')
    pm.room = st.room
    s.p = pm.player
    B.clear_cards()
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    options.test_mode = True
    p = s.p
    p.x = st.room.width * 0.3
    s.step(30)
    e = enemy_kinds.make('slum', p.x + 260, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    e.make_elite('volatile')
    game_world.add_object(e, game_world.LAYER_ENEMY)
    s.step(6)
    cx, cy = e.x, e.y
    e.take_damage(99999, from_x=p.x)
    s.step(30)
    return _series(s, cx, cy, 8, 3, w=520, h=420)


def scene_door(s):
    """F3-fix: 방의 마지막 적을 쓰러뜨리면 잠긴 문의 창살이 부서진다 (전체 화면)."""
    import enemy_kinds
    import game_world
    import play_mode
    p = _room(s)
    e = enemy_kinds.make('slum', p.x + 200, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    play_mode.room.locked = True
    s.step(10)
    out = [(s.grab(), '잠김')]
    e.take_damage(99999, from_x=p.x)
    for t in (3, 4, 6, 8, 10, 14):
        s.step(t)
        out.append((s.grab(), ''))
    n = 0
    lab = []
    for t in (3, 4, 6, 8, 10, 14):
        n += t
        lab.append(f'+{n / 60:.2f}s')
    W, H = out[0][0].size
    box = (W - 520, H - 520, W, H - 40)                  # 오른쪽 문 둘레 (원래 크기)
    return [(out[0][0].crop(box), '잠김')] + [(img.crop(box), l) for (img, _), l in zip(out[1:], lab)]


def scene_gain(s):
    """F3-fix: 증강을 고른 순간 (몸에 힘이 드는 연출). F3까지는 글자와 소리뿐이었다."""
    import mutation_mode
    import mutations as mu
    p = _room(s)
    mid = next(m for m in mu.MUTATIONS if not mu.has(p, m))
    mutation_mode.player, mutation_mode.choices, mutation_mode.selected = p, [mid], 0
    first = (_crop(s, s.grab(), p.x, p.y), '고르기 직전')
    mutation_mode.choose()
    return [first] + _series(s, p.x, p.y, 8, 6)


def scene_mass_kill(s):
    """실제 싸움 화면: 적 여섯이 한꺼번에 쓰러지고 흩어진다 (전체 화면, 원래 크기)."""
    import enemy_kinds
    import game_world
    import play_mode
    p = _room(s)
    es = []
    for i, k in enumerate(['slum', 'hound', 'rat', 'slum', 'hound', 'rat']):
        dx = (-1) ** i * (150 + 90 * (i // 2))
        e = enemy_kinds.make(k, p.x + dx, p.y, play_mode.room, p)
        e.stats = dict(e.stats, speed=0.0, sight=0)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        es.append(e)
    s.step(6)
    for e in es:
        e.take_damage(99999, from_x=p.x)
    s.mouse_at(p.x + 300, p.y + 30)
    p.request_dash()
    out = []
    if LONG[0]:
        n = 0
        for t in (3, 9, 24, 24, 12, 18, 30):
            s.step(t)
            n += t
            out.append((s.grab(), f'+{n / 60:.2f}s'))
        return out
    for t in (6, 30, 26, 6):
        s.step(t)
        out.append((s.grab(), ''))
    return [(img, f'{lab}') for img, lab in zip([o[0] for o in out], ['+0.10s 대시 출발', '+0.60s', '+1.03s 흩어짐', '+1.13s'])]


def scene_bright(s):
    """구역 3(탑) 시작 방, 번쩍임 줄이기 켬: 적 셋이 쓰러져 흩어지고 주인공이 높은 곳에서 떨어져 착지한다."""
    import b0_shots as B
    import config
    import enemy_kinds
    import game_world
    import options
    import play_mode as pm
    import stage as stage_mod
    import transition
    import camera
    config.BOSS_INTRO = False
    pm.enter()
    st = pm.stage
    for _ in range(3):
        st = stage_mod.next_stage(st)
    pm.stage = st
    st.enter_room(st.start_coord, 'L')
    pm.room = st.room
    s.p = p = pm.player
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    options.test_mode = True
    options.reduce_flash = True
    p.x = st.room.width * 0.4
    s.step(30)
    camera.snap(p, st.room)
    transition.reveal(0.0)
    B.clear_cards()
    es = []
    for dx in (160, 260, -200):
        e = enemy_kinds.make('slum', p.x + dx, p.y, pm.room, p)
        e.stats = dict(e.stats, speed=0.0, sight=0)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        es.append(e)
    s.step(6)
    for e in es:
        e.take_damage(99999, from_x=p.x)
    s.step(50)
    p.y += 200
    p.on_ground, p.air_time = False, 1.0
    out = []
    for t in (12, 4, 4):
        s.step(t)
        out.append((_crop(s, s.grab(), p.x + 40, p.y, 760, 360), f'+{t}f'))
    options.reduce_flash = False
    return out


SCENES = ['land', 'dash', 'death_slum', 'death_hound', 'death_drone', 'death_rat', 'death_knight',
          'crate', 'potion', 'reward', 'gk_slam', 'boss_hit', 'volatile', 'wave', 'volatile_factory', 'mass_kill']
TITLE = {'land': '착지 먼지', 'dash': '대시 출발 먼지', 'death_slum': '죽음: 슬럼 죄수', 'death_hound': '죽음: 사냥개',
         'death_drone': '죽음: 드론', 'death_rat': '죽음: 쥐', 'death_knight': '죽음: 기사', 'crate': '상자 부서짐',
         'potion': '물약 회복', 'reward': '방 보상(회복·조각)', 'gk_slam': '문지기 내려찍기', 'boss_hit': '보스가 맞을 때',
         'volatile': '폭발 정예의 폭발'}


def shoot(a):
    import options
    from x4_shots import Shooter
    import e3_shots
    LONG[0] = a.long
    if a.look:
        set_look(a.look)
    s = Shooter(a.display)
    e3_shots._install_clock(s)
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
    names = a.scene or SCENES
    for name in names:
        rows = {}
        for tag, word in (('before', '전'), ('after', '후')):
            jp = os.path.join(a.out, tag, f'{name}.json')
            if not os.path.exists(jp):
                continue
            meta = json.load(open(jp, encoding='utf-8'))
            rows[tag] = [label(Image.open(os.path.join(a.out, tag, f'{name}_{i}.png')).convert('RGB'), f'{word} · {t}')
                         for i, t in enumerate(meta['labels'])]
        if not rows:
            continue
        cols = max(len(r) for r in rows.values())
        size = next(iter(rows.values()))[0].size
        blank = Image.new('RGB', size, (24, 24, 24))
        tiles = []
        for tag in ('before', 'after'):
            r = rows.get(tag)
            if r is None:
                continue
            tiles += [t if t.size == size else t.resize(size) for t in r] + [blank] * (cols - len(r))
        tag = 'F3_' if len(rows) == 2 else f'F3_{next(iter(rows))}_'
        sheet(tiles, cols, os.path.join(a.review, f'{tag}{name}.png'))


def compose3(a):
    """F3-fix 비교판: 위부터 F3 전(맨 처음) · F3 · F3-fix 세 줄. --rows로 세 줄의 원본 폴더(f3_raw 아래)를 고른다."""
    from PIL import Image
    from x4_shots import label, sheet
    rows_dirs = a.rows or ['before', 'f3', 'fix']
    for name in a.scene or SCENES:
        rows = []
        for tag, word in zip(rows_dirs, ('F3 전', 'F3', 'F3-fix')):
            jp = os.path.join(a.out, tag, f'{name}.json')
            if not os.path.exists(jp):
                rows.append(None)
                continue
            meta = json.load(open(jp, encoding='utf-8'))
            rows.append([label(Image.open(os.path.join(a.out, tag, f'{name}_{i}.png')).convert('RGB'), f'{word} · {t}')
                         for i, t in enumerate(meta['labels'])])
        if not any(rows):
            continue
        cols = max(len(r) for r in rows if r)
        size = next(r for r in rows if r)[0].size
        blank = Image.new('RGB', size, (24, 24, 24))
        tiles = []
        for r in rows:
            r = r or []
            tiles += [t if t.size == size else t.resize(size) for t in r] + [blank] * (cols - len(r))
        sheet(tiles, cols, os.path.join(a.review, f'F3fix_{name}.png'))
        print('F3fix_' + name)


# ----- 프레임 시간: 큰 방에서 적 여덟이 한꺼번에 죽는다 -----
def perf(a):
    import game_framework
    import game_world
    import enemy_kinds
    import options
    import play_mode
    import pico2d.pico2d as p2
    import ctypes
    from pico2d import clear_canvas
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_Rect, SDL_RenderReadPixels
    from x4_shots import Shooter
    import e3_shots
    s = Shooter(a.display)
    e3_shots._install_clock(s)
    options.test_mode = True
    if a.look:                                    # F3-fix: 한 줄 스위치로 고른 때의 그림
        set_look(a.look)
    elif a.tag == 'before':                       # 전: 새 시트로 바꿔 그리지 않는다 (예전 그림 그대로)
        import effects
        effects.F3_SWAP.clear()
    px = (ctypes.c_ubyte * 4)()
    res = []
    for rep in range(3):
        p = _room(s)
        kinds = ['slum', 'hound', 'rat', 'slum', 'drone', 'hound', 'slum', 'rat']
        es = []
        for i, k in enumerate(kinds):
            dx = (-1) ** i * (140 + 70 * (i // 2))
            e = enemy_kinds.make(k, p.x + dx, p.y, play_mode.room, p)
            e.stats = dict(e.stats, speed=0.0, sight=0)
            game_world.add_object(e, game_world.LAYER_ENEMY)
            es.append(e)
        s.step(6)
        frames = []
        for i in range(-20, 100):
            if i == 0:
                for e in es:
                    if e.alive:
                        e.take_damage(99999, from_x=p.x)
            p.hp = p.max_hp
            game_framework.frame_time = DT
            t0 = time.perf_counter()
            play_mode.update()
            clear_canvas()
            ns = dict(play_mode.__dict__)
            ns['update_canvas'] = lambda: None
            ns['clear_canvas'] = lambda: None
            exec(s.draw_src + '\ndraw()', ns)
            SDL_RenderReadPixels(p2.renderer, SDL_Rect(0, 0, 1, 1), SDL_PIXELFORMAT_RGBA32, px, 4)
            if i >= 0:
                frames.append((time.perf_counter() - t0) * 1000)
        res.append(frames)
        print("rep", rep, "max", round(max(frames), 1), "at", frames.index(max(frames)), "top", sorted(range(len(frames)), key=lambda i: -frames[i])[:4])
    s.close()
    flat = sorted(f for r in res for f in r)
    out = dict(tag=a.tag, mean=sum(flat) / len(flat), p95=flat[int(len(flat) * 0.95)], max=flat[-1])
    print(json.dumps(out, ensure_ascii=False))
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, f'perf_{a.tag}.json'), 'w', encoding='utf-8'), ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose', 'compose3', 'perf'))
    ap.add_argument('--look', choices=('before', 'f3', 'fix'), help='F3-fix: 한 줄 스위치로 어느 때의 그림을 찍을지')
    ap.add_argument('--long', action='store_true', help='F3-fix: 죽음 장면을 흩어짐이 끝날 때까지')
    ap.add_argument('--rows', nargs=3, help='compose3: 세 줄의 원본 폴더 이름 (f3_raw 아래)')
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'f3_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    a = ap.parse_args()
    {'shoot': shoot, 'compose': compose, 'compose3': compose3, 'perf': perf}[a.what](a)


if __name__ == '__main__':
    main()
