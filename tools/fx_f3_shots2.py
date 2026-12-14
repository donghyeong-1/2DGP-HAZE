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


SCENES = ['elite', 'gain_card', 'gain_ped', 'pick']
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose', 'perf'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'f3_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    a = ap.parse_args()
    if a.what == 'perf':
        perf(a)
    else:
        {'shoot': shoot, 'compose': compose}[a.what](a)


if __name__ == '__main__':
    main()
