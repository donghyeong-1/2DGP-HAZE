"""F3-fix2 촬영 (2026-12-15): F3-fix 보고에서 '확인하지 못한 것'을 실제 창에서 찍는다.

실제 창(--display 또는 HAZE_DISPLAY 모니터)에서 찍는다. 설정·저장은 임시 폴더(x4_shots.Shooter). 주인공은 테스트 모드(무적).
그림은 원래 크기(1배)로 자른다. 장면 하나가 여러 줄(예: 일반 적 / 정예)을 돌려준다.

  python tools/fx_f3_shots2.py shoot --display 2 [--scene elite ...]   # shots/review/f3_raw/fix2/
  python tools/fx_f3_shots2.py compose                                 # shots/review/F3fix2_<장면>.png
  python tools/fx_f3_shots2.py perf --display 2                        # 가장 붐비는 순간의 프레임 시간
"""
import argparse
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from fx_f3_shots import _crop, _room  # noqa: E402

DT = 1 / 60


def _still(kind, x, y, elite=None):
    """움직이지 않는 적 하나를 세운다 (촬영용)."""
    import enemy_kinds
    import game_world
    import play_mode
    e = enemy_kinds.make(kind, x, y, play_mode.room, play_mode.player)
    if elite:
        e.make_elite(elite)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def _times(s, steps, grab):
    """steps(프레임 수 목록)만큼 나아가며 grab()을 찍는다. 이름표는 지난 시간."""
    out, n = [], 0
    for t in steps:
        s.step(t)
        n += t
        out.append((grab(), f'+{n / 60:.2f}s'))
    return out


# ----- 1. 정예가 죽는 순간 -----
STEPS_KILL = (2, 2, 4, 6, 10, 20, 16, 20)


def _elite_pair(s, kind, mod):
    """같은 종류의 일반 적(왼쪽)과 정예(오른쪽)를 나란히 세우고 한 번에 쓰러뜨린다. 한 장에 둘 다 담는다."""
    p = _room(s)
    a = _still(kind, p.x + 150, p.y)
    b = _still(kind, p.x + 330, p.y, elite=mod)
    s.step(8)
    cx, cy = p.x + 240, p.y

    def grab():
        return _crop(s, s.grab(), cx, cy, w=560, h=300)
    first = (grab(), f'직전 (왼쪽 일반, 오른쪽 정예·{mod})')
    a.take_damage(99999, from_x=p.x)
    b.take_damage(99999, from_x=p.x)
    return [first] + _times(s, STEPS_KILL, grab)


def scene_elite(s):
    """일반 적과 정예를 나란히 쓰러뜨린다: 슬럼(작은 적)·강철, 사냥개·질주, 기사(큰 적)·강철, 슬럼·폭발."""
    return [_elite_pair(s, 'slum', 'tough'), _elite_pair(s, 'hound', 'swift'),
            _elite_pair(s, 'knight', 'tough'), _elite_pair(s, 'slum', 'volatile')]


# ----- 2. 얻는 순간: 실제 흐름 -----
def _zone_room(s, seed, zone, kind):
    """실제 판을 열고 zone의 kind 방(황금방·정비방 등)으로 들어간다 (u1_shots.go와 같은 길)."""
    import boss_intro
    import camera
    import config
    import effects
    import game_framework
    import options
    import play_mode
    import transition
    import b0_shots as B
    config.BOSS_INTRO = False
    random.seed(seed)
    boss_intro.reset_all()
    effects.reset()
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    s.p = p = play_mode.player
    options.test_mode = True
    play_mode._test_jump(zone)
    st = play_mode.stage
    if kind:
        coord = next(c for c in st.layout if st.type_of(c) == kind)
        st.enter_room(coord, 'L')
        play_mode.room = st.room
        if st.pedestals:                                     # 입구에 두면 아래·위 문으로 바로 빠져나가는 방이 있다: 진열대 앞에 선다
            p.x, p.y = st.pedestals[0].x, st.pedestals[0].y
            p.vy = 0
    camera.snap(p, st.room)
    p.gauge.value = 50
    p.gauge.zone = p.gauge._zone_of(50)
    s.step(30)
    p.invuln_left = 0.0                                     # 방에 들어올 때의 무적 깜빡임이 사진에 섞이지 않게
    transition.reveal(0.0)
    B.clear_cards()
    return p, st


def grab_mode(s, mod):
    """play_mode가 아닌 맨 위 화면(카드 창 등)을 화면에 내보내기 전에 읽는다."""
    import inspect
    import pico2d.pico2d as p2
    from PIL import Image
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels
    ns = dict(mod.__dict__)
    ns['update_canvas'] = lambda: None
    exec(inspect.getsource(mod.draw) + '\ndraw()', ns)
    SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, s.buf, s.W * 4)
    return Image.frombuffer('RGBA', (s.W, s.H), bytes(s.buf), 'raw', 'RGBA', 0, 1).convert('RGB')


def _press(key):
    """창 안의 SDL 이벤트 큐에 키를 넣는다 (운영체제 입력을 흉내 내지 않는다: 이 창만 받는다)."""
    import sdl2
    ev = sdl2.SDL_Event()
    ev.type = sdl2.SDL_KEYDOWN
    ev.key.keysym.sym = key
    sdl2.SDL_PushEvent(ev)


STEPS_GAIN = (1, 1, 2, 4, 6, 8, 10, 16)


def scene_gain_card(s):
    """방 보상 증강: grant_reward -> 카드 창(push_mode) -> Enter -> 돌아와서 몸에 맺힌다. 고른 프레임의 다음 프레임부터 찍는다."""
    import game_framework
    import mutation_mode
    import play_mode
    import sdl2
    rows = []
    for seed in (5, 9):
        p, st = _zone_room(s, seed, 'stage1', 'start')
        st.grant_reward('mutation')                           # 방을 깼을 때와 같은 길 (on_mutation이 카드 창을 쌓는다)
        assert game_framework.stack[-1] is mutation_mode
        cx, cy = p.x, p.y

        def crop(img):
            return _crop(s, img, cx, cy, w=640, h=360, up=0.62)
        row = []
        for i in range(24):                                   # 카드가 올라와 멈춘다 (0.4초)
            game_framework.frame_time = DT
            mutation_mode.update()
            if i in (6, 23):
                row.append((crop(grab_mode(s, mutation_mode)), '카드 창' if i == 6 else 'Enter 직전'))
        _press(sdl2.SDLK_RETURN)
        mutation_mode.handle_events()                          # 실제 키 처리 길: _pick -> choose -> pop_mode
        assert game_framework.stack[-1] is play_mode
        row += _times(s, STEPS_GAIN, lambda: crop(s.grab()))
        rows.append(row)
    return rows


def _ped_pick(s, seed, kind, item=None):
    import camera
    p, st = _zone_room(s, seed, 'stage1', kind)
    peds = [d for d in st.pedestals if not d.gone and (item is None or d.item_id == item)]
    ped = peds[len(peds) // 2]
    p.shards = 200
    p.x, p.y = ped.x, ped.y
    camera.snap(p, st.room)
    s.step(4)
    cx, cy = p.x, p.y

    def crop(img):
        return _crop(s, img, cx, cy, w=820, h=440, up=0.62)
    row = [(crop(s.grab()), f'{kind}: F 직전')]
    st.interact()                                              # F 키가 부르는 길
    return row + _times(s, STEPS_GAIN, lambda: crop(s.grab()))


def scene_gain_ped(s):
    """황금방 진열대에서 줍기(남은 것은 연기로), 정비방에서 사기."""
    return [_ped_pick(s, 21, 'gold'), _ped_pick(s, 22, 'shop')]


# ----- 3. 줍기: 조각 하나(적 하나 처치) / 조각 여럿(방 보상) / 헤이즈 결정(방 보상) -----
STEPS_PICK = (3, 3, 3, 3, 4, 4, 5, 6, 8, 12)


def scene_pick(s):
    import play_mode
    rows = []
    for what in ('one', 'many', 'crystal'):
        p, st = _zone_room(s, 31, 'stage1', 'start')
        cx, cy = p.x + 60, p.y

        def crop(img):
            return _crop(s, img, cx, cy, w=560, h=420, up=0.74)
        if what == 'one':
            e = _still('rat', p.x + 200, p.y)
            s.step(6)
            row = [(crop(s.grab()), '쥐 하나 처치 직전')]
            e.take_damage(99999, from_x=p.x)
        else:
            row = [(crop(s.grab()), '방 보상 ' + ('조각' if what == 'many' else '결정') + ' 직전')]
            st.grant_reward('shards' if what == 'many' else 'crystal')
        row += _times(s, STEPS_PICK, lambda: crop(s.grab()))
        rows.append(row)
    return rows


# ----- 4. 문: 황금방·보스방으로 가는 문, 보스방 자체의 문 -----
def _watch_doors():
    """stage가 부르는 effects.doors_open을 감싸 부서진 문 목록과 그때를 적어 둔다 (그림은 그대로)."""
    import effects
    got = []
    orig = effects.doors_open

    def wrapped(room):
        r = orig(room)
        got.append(r)
        return r
    effects.doors_open = wrapped
    return got, lambda: setattr(effects, 'doors_open', orig)


def _door_crop(s, x, y, d):
    def crop(img):
        sx, sy = s.screen_of(x, y)
        w, h = 520, 440
        x0 = max(0, min(s.W - w, sx - (w - 150 if d == 'R' else 150 if d == 'L' else w // 2)))
        y0 = max(0, min(s.H - h, sy - (300 if d in 'LR' else 120 if d == 'U' else 300)))
        return img.crop((x0, y0, x0 + w, y0 + h))
    return crop


STEPS_DOOR = (2, 3, 4, 6, 8, 10, 14, 20)


def _door_row(s, kind_next):
    """kind_next(황금방·보스방)로 가는 문이 있는 전투방에서 마지막 적을 쓰러뜨린다."""
    import camera
    import game_world
    import play_mode
    for seed in range(41, 80):                                  # 옆문(L·R)으로 kind_next에 이어진 전투방이 있는 판을 찾는다
        p, st = _zone_room(s, seed, 'stage1', None)
        found = []
        for c in st.layout:
            if st.type_of(c) in ('gold', 'shop', 'boss', 'start', 'rift', 'event', 'gate'):
                continue
            for d in st.links_of(c):
                n = st.neighbour(c, d)
                if n is not None and st.type_of(n) == kind_next:
                    found.append((d not in 'LR', c, d))       # 옆문을 먼저 (위·아래 문은 카메라 밖일 때가 많다)
        if found and not min(found)[0]:
            break
    assert found, kind_next
    _, c, d = min(found)
    import transition
    st.enter_room(c, 'L')
    play_mode.room = st.room
    transition.reveal(0.0)
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    st.waves, st.wave_timer = [], None
    st.pending_reward = None
    x, y = st.room.door_center(d)
    p.x, p.y = x + (-200 if d == 'R' else 200 if d == 'L' else 0), p.y

    def hold():
        """위·아래 문: 주인공을 문 아래 공중에 붙잡아 카메라가 문을 담게 한다 (촬영용)."""
        if d in 'UD':
            p.x, p.y = x + 160, y - (300 if d == 'U' else -120)
            p.vy = 0.0
            camera.snap(p, st.room)

    def step(n):
        for _ in range(n):
            s.step(1)
            hold()
    hold()
    camera.snap(p, st.room)
    step(20)
    transition.reveal(0.0)
    p.invuln_left = 0.0
    e = _still('rat', p.x + (100 if d != 'R' else -100), p.y)
    st.room.locked = True
    step(6)
    x, y = st.room.door_center(d)
    crop = _door_crop(s, x, y, d)
    got, undo = _watch_doors()
    row = [(crop(s.grab()), f'{kind_next}로 가는 문({d}) 잠김')]
    e.take_damage(99999, from_x=p.x)
    n = 0
    while not got and n < 120:
        step(1)
        n += 1
    undo()
    row.append((crop(s.grab()), f'열린 프레임 (+{n / 60:.2f}s)'))
    out, t = [], 0
    for k in STEPS_DOOR:
        step(k)
        t += k
        out.append((crop(s.grab()), f'+{t / 60:.2f}s'))
    return row + out


def _boss_row(s):
    """구역 1 보스방: 보스가 쓰러지고 방이 풀리는 순간."""
    import camera
    import play_mode
    p, st = _zone_room(s, 43, 'stage1', None)
    import game_world
    import transition
    play_mode._test_jump('boss')
    st = play_mode.stage
    play_mode.room = st.room
    transition.reveal(0.0)
    s.step(30)
    transition.reveal(0.0)
    p.invuln_left = 0.0
    b = st.boss
    d = next(iter(st.room.links))
    x, y = st.room.door_center(d)
    crop = _door_crop(s, x, y, d)
    got, undo = _watch_doors()
    row = [(crop(s.grab()), f'보스방 문({d}) 잠김' if st.room.locked else f'보스방 문({d})')]
    b.hp = 1
    b.take_damage(99999, from_x=p.x)
    n = 0
    while not got and n < 60 * 20:
        s.step(1)
        n += 1
    undo()
    row.append((crop(s.grab()), f'열린 프레임 (+{n / 60:.1f}s)' if got else '안 열림'))
    return row + _times(s, STEPS_DOOR, lambda: crop(s.grab()))


def scene_door(s):
    return [_door_row(s, 'gold'), _door_row(s, 'gate'), _boss_row(s)]   # 구역 1의 보스방은 관문(문지기)


def scene_busy(s):
    """5. 가장 붐비는 순간 (프레임 시간을 잰 장면과 같다): 잠긴 방에서 적 여덟(정예 둘)이 한꺼번에 쓰러진다 -> 조각 -> 문 -> 방 보상."""
    import play_mode
    p = _room(s)
    st = play_mode.stage
    kinds = ['slum', 'hound', 'rat', 'knight', 'slum', 'hound', 'rat', 'slum']
    es = []
    for i, k in enumerate(kinds):
        dx = (-1) ** i * (140 + 70 * (i // 2))
        es.append(_still(k, p.x + dx, p.y, elite=('tough' if i == 1 else 'swift' if i == 4 else None)))
    st.room.locked = True
    st.rewards[st.coord] = 'shards'
    s.step(30)
    p.invuln_left = 0.0
    row = [(s.grab(), '직전')]
    for e in es:
        e.take_damage(99999, from_x=p.x)
    return [row + _times(s, (3, 12, 24, 21, 20, 30), s.grab)]


SCENES = ['elite', 'gain_card', 'gain_ped', 'pick', 'door', 'busy']
TITLE = {'elite': '정예가 죽는 순간'}


def shoot(a):
    import options
    from x4_shots import Shooter
    import e3_shots
    s = Shooter(a.display)
    e3_shots._install_clock(s)
    options.test_mode = True
    out = os.path.join(a.out, 'fix2')
    os.makedirs(out, exist_ok=True)
    for name in a.scene or SCENES:
        random.seed(11)
        rows = globals()['scene_' + name](s)
        labels = []
        for r, row in enumerate(rows):
            labels.append([])
            for i, (img, text) in enumerate(row):
                img.save(os.path.join(out, f'{name}_{r}_{i}.png'))
                labels[-1].append(text)
        json.dump(dict(labels=labels), open(os.path.join(out, f'{name}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print('fix2', name, sum(len(r) for r in rows), '장')
    s.close()


def compose(a):
    from PIL import Image
    from x4_shots import label, sheet
    src = os.path.join(a.out, 'fix2')
    for name in a.scene or SCENES:
        jp = os.path.join(src, f'{name}.json')
        if not os.path.exists(jp):
            continue
        meta = json.load(open(jp, encoding='utf-8'))
        rows = [[label(Image.open(os.path.join(src, f'{name}_{r}_{i}.png')).convert('RGB'), t) for i, t in enumerate(row)]
                for r, row in enumerate(meta['labels'])]
        cols = max(len(r) for r in rows)
        size = rows[0][0].size
        blank = Image.new('RGB', size, (24, 24, 24))
        tiles = []
        for r in rows:
            tiles += [t if t.size == size else t.resize(size) for t in r] + [blank] * (cols - len(r))
        sheet(tiles, cols, os.path.join(a.review, f'F3fix2_{name}.png'))


# ----- 5. 가장 붐비는 순간의 프레임 시간 -----
def perf(a):
    """잠긴 방에서 적 여덟(정예 둘)이 한꺼번에 죽는다 -> 조각 입자가 빨려 오고 -> 방이 풀려 문이 부서지고 -> 방 보상(조각).
    죽인 프레임부터 2초(120프레임)를 세 번. update+draw+읽기(렌더러 대기)까지 잰다."""
    import ctypes
    import time
    import game_framework
    import game_world
    import options
    import play_mode
    import pico2d.pico2d as p2
    from pico2d import clear_canvas
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_Rect, SDL_RenderReadPixels
    from x4_shots import Shooter
    import e3_shots
    s = Shooter(a.display)
    e3_shots._install_clock(s)
    options.test_mode = True
    if a.look:                                             # 'before': F3·F3-fix·F3-fix2 스위치를 모두 끈 같은 장면 (비교용)
        from fx_f3_shots import set_look
        set_look(a.look)
    px = (ctypes.c_ubyte * 4)()
    res, worst = [], []
    for rep in range(3):
        p = _room(s)
        st = play_mode.stage
        kinds = ['slum', 'hound', 'rat', 'knight', 'slum', 'hound', 'rat', 'slum']
        es = []
        for i, k in enumerate(kinds):
            dx = (-1) ** i * (140 + 70 * (i // 2))
            es.append(_still(k, p.x + dx, p.y, elite=('tough' if i == 1 else 'swift' if i == 4 else None)))
        st.room.locked = True
        st.rewards[st.coord] = 'shards'
        s.step(150)                                          # 주인공의 서 있는 그림이 한 바퀴 돈다 (실제 판에서는 싸우기 전에 이미 읽혀 있다)
        frames = []
        for i in range(-10, 120):
            if i == 0:
                for e in es:
                    if e.alive:
                        e.take_damage(99999, from_x=p.x)
            p.hp = p.max_hp
            game_framework.frame_time = DT
            prof = None
            if a.profile is not None and rep == a.prep and i in a.profile:
                import cProfile
                prof = cProfile.Profile()
                prof.enable()
            t0 = time.perf_counter()
            play_mode.update()
            clear_canvas()
            ns = dict(play_mode.__dict__)
            ns['update_canvas'] = lambda: None
            ns['clear_canvas'] = lambda: None
            exec(s.draw_src + '\ndraw()', ns)
            SDL_RenderReadPixels(p2.renderer, SDL_Rect(0, 0, 1, 1), SDL_PIXELFORMAT_RGBA32, px, 4)
            if prof is not None:
                prof.disable()
                import pstats
                print('--- 프레임', i)
                pstats.Stats(prof).sort_stats(a.sort).print_stats(22)
            if i >= 0:
                frames.append((time.perf_counter() - t0) * 1000)
        res.append(frames)
        top = sorted(range(len(frames)), key=lambda j: -frames[j])[:5]
        worst.append([(j, round(frames[j], 1)) for j in top])
        n_fx = len(game_world.world[game_world.LAYER_EFFECT])
        print('rep', rep, 'max', round(max(frames), 1), '튀는 프레임(번호, ms)', worst[-1], '남은 이펙트', n_fx)
    s.close()
    flat = sorted(f for r in res for f in r)
    over = [(r, j, round(f, 1)) for r, fr in enumerate(res) for j, f in enumerate(fr) if f > 16.7]
    out = dict(tag=a.tag, mean=round(sum(flat) / len(flat), 2), p95=round(flat[int(len(flat) * 0.95)], 2), max=round(flat[-1], 2),
               over_16_7=over, worst=worst)
    print(json.dumps(out, ensure_ascii=False))
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, f'perf2_{a.tag}.json'), 'w', encoding='utf-8'), ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose', 'perf'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'f3_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    ap.add_argument('--tag', default='fix2')
    ap.add_argument('--profile', nargs='*', type=int, help='perf: --prep번째 판의 이 프레임들을 cProfile로')
    ap.add_argument('--prep', type=int, default=0)
    ap.add_argument('--sort', default='cumulative')
    ap.add_argument('--look', choices=('before', 'f3', 'fix'), help='perf: 한 줄 스위치로 고른 때의 그림 (비교용)')
    a = ap.parse_args()
    if a.what == 'perf':
        perf(a)
    else:
        {'shoot': shoot, 'compose': compose}[a.what](a)


if __name__ == '__main__':
    main()
