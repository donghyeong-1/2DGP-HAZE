"""O4 촬영 (2026-12-10): 실제 창(pico2d)에서 O4의 네 가지를 전·후로 찍어 shots/review/에 모은다. 결과는 커밋하지 않는다.

설정·저장은 임시 폴더(options.PATH·meta.PATH)라 사용자의 파일을 열지도 고치지도 않는다. 주인공은 무적(체력을 채운다).
'전'은 이 도구 안에서 예전 동작으로 되돌려 찍는다(게임 코드는 그대로).

  python tools/o4_shots.py intro --display 2     # O4_intro_<보스>.png: 대사 줄마다 한 장(카메라가 가는 중 Space 한 번), 한 줄 대사(bark), 전·후
  python tools/o4_shots.py after_death           # O4_after_death.png: N-00 내려옴 / 쓰러진 뒤 +5.5초 / 엔딩 직전, 전·후
  python tools/o4_shots.py gauge                 # O4_gauge_name.png: 보스 막대 아래 이름 (60%·100%), 오버로드 글
  python tools/o4_shots.py blades                # O4_blade_<패턴>.png: 출발·비행·닿음, 원래 크기, 전(BLADE_FX 끔)·후
  python tools/o4_shots.py six reduce_flash      # O4_blade_six.png(여섯 자루 동시, 화면 전체), O4_reduce_flash.png
  python tools/o4_shots.py perf                  # 검 비(rain)를 되풀이하며 한 프레임 update·draw 시간, BLADE_FX 끔/켬
장면 이름 없이 부르면 모두 찍는다.
"""
import argparse
import ctypes
import inspect
import os
import random
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
OUT = os.path.join(ROOT, 'shots', 'review')
DT = 1 / 60

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('scenes', nargs='*')
ap.add_argument('--display', type=int, help='창을 띄울 모니터 번호 (기본: HAZE_DISPLAY 환경 변수)')
ap.add_argument('--bosses', default='gatekeeper crasher ark origin')
ap.add_argument('--patterns', default='thrust volley fan rain greatblade')
ARGS = ap.parse_args()

import log  # noqa: E402

log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')
import options  # noqa: E402

options.PATH = os.path.join(tempfile.mkdtemp(), 'options.json')
import meta  # noqa: E402

meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
meta.reset()

from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, clear_canvas, close_canvas, open_canvas  # noqa: E402
import pico2d.pico2d as p2  # noqa: E402
from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_Rect, SDL_RenderReadPixels  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import camera  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import game_framework  # noqa: E402
import game_world  # noqa: E402
import play_mode  # noqa: E402
from capture import quiet_start  # noqa: E402

SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
open_canvas(config.SCREEN_W, config.SCREEN_H)
from window_place import place_window  # noqa: E402

place_window(ARGS.display)
W, H = config.SCREEN_W, config.SCREEN_H
BUF = (ctypes.c_ubyte * (W * H * 4))()
T = config.TILE
O = config.ORIGIN
os.makedirs(OUT, exist_ok=True)
STAGE_OF = {'gatekeeper': 'stage1', 'crasher': 'stage2', 'ark': 'stage3', 'origin': 'stage3'}


def _read():
    SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, BUF, W * 4)
    return Image.frombuffer('RGBA', (W, H), bytes(BUF), 'raw', 'RGBA', 0, 1).convert('RGB')


def _grab_mode(mode):
    """mode.draw()를 화면에 내보내지 않고 렌더러에 그린 채로 읽는다."""
    clear_canvas()
    ns = dict(mode.__dict__)
    ns['update_canvas'] = lambda: None
    ns['clear_canvas'] = lambda: None
    exec(inspect.getsource(mode.draw) + '\ndraw()', ns)
    return _read()


def close_cards():
    import zone_card
    for o in game_world.world[game_world.LAYER_UI]:
        if isinstance(o, zone_card.ZoneCard):
            o.t = None
    zone_card.freezing = zone_card.showing = False


def grab(cards=False):
    if not cards:
        close_cards()
    return _grab_mode(play_mode)


def step(n=1, cards=False):
    p = play_mode.player
    for _ in range(int(n)):
        p.hp = p.max_hp
        if not cards:
            close_cards()
        game_framework.frame_time = DT
        play_mode.update()


def board(name, rows, labels, cols=None):
    flat = [im for row in rows for im in row]
    cols = cols or max(len(r) for r in rows)
    tw = max(im.size[0] for im in flat)
    th = max(im.size[1] for im in flat)
    n_rows = (len(flat) + cols - 1) // cols
    out = Image.new('RGB', (tw * cols, th * n_rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, (im, lab) in enumerate(zip(flat, labels)):
        x, y = (i % cols) * tw, (i // cols) * th
        out.paste(im, (x, y))
        d.rectangle((x, y, x + 7 * len(lab) + 12, y + 18), fill=(0, 0, 0))
        d.text((x + 5, y + 3), lab, fill=(255, 255, 255))
        d.rectangle((x, y, x + im.size[0] - 1, y + im.size[1] - 1), outline=(60, 60, 70))
    path = os.path.join(OUT, name + '.png')
    out.save(path)
    print('저장', path, out.size)


def crop_box(x, y, w=640, h=420):
    """세계 좌표 (x, y) 둘레의 화면 영역 (화면 밖으로 나가지 않게)."""
    sx, sy_img = x - camera.x, H - (y - camera.y)
    x0 = int(min(max(0, sx - w // 2), W - w))
    y0 = int(min(max(0, sy_img - h // 2), H - h))
    return (x0, y0, x0 + w, y0 + h)


def half(im):
    return im.resize((W // 2, H // 2), Image.BOX)        # 살펴보기용 축소 (평균: 최근접은 점무늬가 생긴다)


# ----- 판 열기 -----
ARK_AT = [0.0, 0.0]     # N-00 판을 열 때 아크가 쓰러진 자리 ('전' 사진에서 그 자리를 보려고)

def _intro_obj():
    import boss_intro
    for o in game_world.world[game_world.LAYER_UI]:
        if isinstance(o, boss_intro.BossIntro):
            return o
    return None


def open_boss(kind, intro=True):
    """그 보스의 구역으로 가서 보스 방에 들어간다. N-00이면 아크 등장씬을 넘기고 아크를 쓰러뜨려 내려오게 한다."""
    import boss_intro
    import stage as stage_mod
    config.BOSS_INTRO = intro
    effects.reset()
    game_framework.stack[:] = [play_mode]
    play_mode.hide_cursor = lambda: None
    play_mode.enter()
    play_mode._go_stage(STAGE_OF[kind])
    st = play_mode.stage
    st.enter_room(stage_mod.boss_room(st), 'L')
    close_cards()
    quiet_start(play_mode)
    import transition
    transition.reveal(0.0)
    p = play_mode.player
    p.no_death = True
    if kind == 'origin':
        boss_intro.seen.add('ark')
        it = _intro_obj()
        for i in range(int(20 / DT)):
            step(1, cards=True)
            if it is not None and it.step is not None and it.age >= boss_intro.ADVANCE_GUARD:
                it.advance()
            if (it is None or it.step in (None, 'out')) and i > 30:
                break
        close_cards()
        ARK_AT[:] = [st.boss.x, st.boss.y]
        st.boss.take_damage(10 ** 6, from_x=p.x)
    return st, p


# ----- 1. 등장 대사: '전'은 O4 이전의 advance·_go·_finish와 한 줄 대사 카메라(없음) -----
def _old_go(self, step_name):
    if self.step == 'drop' and step_name != 'drop':
        self._land(quiet=True)
        effects.slow_left = 0.0
    self.step, self.t = step_name, 0.0
    if step_name == 'lines':
        self.line_index, self.line_t = 0, 0.0
        self._set_camera(self.cam_boss)


def _old_advance(self):
    import boss_intro
    if self.step not in boss_intro.FROZEN or self.age < boss_intro.ADVANCE_GUARD:
        return
    if self.step in ('wait', 'pan', 'drop'):
        self._go('lines')
    elif self.step == 'lines':
        if self.typed() < len(self.line()):
            self.line_t = len(self.line()) / boss_intro.TYPE_CPS
        else:
            self._next_line()
    elif self.step == 'card':
        self.card.close_now()
        self._finish()
    elif self.step == 'back':
        self._finish()
    self._sync()


class Old:
    """with Old(on): O4 이전 동작으로 잠깐 되돌린다."""

    def __init__(self, on):
        self.on = on

    def __enter__(self):
        import boss_intro
        import origin
        bi = boss_intro.BossIntro
        self.saved = (bi.advance, bi._go, bi._finish, boss_intro.bark_box, origin.PREV_CLEAR_AT)
        if self.on:
            new_finish = bi._finish

            def old_finish(it):
                keep = it.drop
                if it.step != 'drop':
                    it.drop = False                       # 예전: 떨어지는 중(drop)에 끝날 때만 착지시켰다
                new_finish(it)
                it.drop = keep
            bi.advance, bi._go, bi._finish = _old_advance, _old_go, old_finish
            boss_intro.bark_box = lambda room=None: None
            origin.PREV_CLEAR_AT = 1e9                    # 아크의 몸을 치우지 않는다
            self.prev_clear = origin.Origin._clear_prev
            origin.Origin._clear_prev = lambda o: None
        return self

    def __exit__(self, *a):
        import boss_intro
        import origin
        bi = boss_intro.BossIntro
        bi.advance, bi._go, bi._finish, boss_intro.bark_box, origin.PREV_CLEAR_AT = self.saved
        if self.on:
            origin.Origin._clear_prev = self.prev_clear


def _intro_row(kind, old):
    """등장씬: 카메라가 가는 중(pan)에 Space 한 번. 대사 줄마다 다 찍힌 순간 한 장."""
    import boss_intro
    boss_intro.reset_all()
    with Old(old):
        st, p = open_boss(kind)
        it = _intro_obj()
        tiles, labels, shot = [], [], set()
        pressed = False
        for _ in range(int(25 / DT)):
            step(1, cards=True)
            if not pressed and it.step == 'pan' and it.age >= boss_intro.ADVANCE_GUARD:
                it.advance()
                pressed = True
            if it.step == 'lines' and it.boss is not None and it.boss.kind == kind and it.line():
                if it.line_index not in shot and it.typed() >= len(it.line()):
                    shot.add(it.line_index)
                    b = it.boss
                    inside = (camera.x <= b.x - b.hb_w / 2 and b.x + b.hb_w / 2 <= camera.x + W
                              and camera.y <= b.y and b.y + b.hb_h <= camera.y + H)
                    tiles.append(half(_grab_mode(play_mode)))
                    labels.append(f'{"before" if old else "after"} line {it.line_index + 1}: boss {"IN" if inside else "OUT"} view '
                                  f'(y={b.y:.0f}, cam y={camera.y:.0f})')
            if it.step in (None, 'out') and shot:
                break
    return tiles, labels


def _bark_row(kind, old):
    """페이즈 한 줄: 주인공이 보스에게서 1500px(방 안으로) 떨어져 있을 때, 한 줄이 뜨고 0.6초 뒤."""
    import boss_intro
    boss_intro.reset_all()
    with Old(old):
        st, p = open_boss(kind, intro=False)
        b = st.boss
        if kind == 'origin':
            step(int(3 / DT))
            b = st.boss
            b.finish_intro()
        room = st.room
        far = b.x - 1500 if b.x >= room.width / 2 else b.x + 1500
        far = max(100.0, min(room.width - 100.0, far))
        p.x = far
        camera.snap(p, room)
        step(5)
        boss_intro.bark(b, 'phase2')
        for _ in range(int(0.6 / DT)):
            p.x = far
            step(1)
        inside = camera.x <= b.x - b.hb_w / 2 and b.x + b.hb_w / 2 <= camera.x + W
        return half(grab()), f'{"before" if old else "after"} bark (player 1500px away): boss {"IN" if inside else "OUT"} view'


def s_intro():
    for kind in ARGS.bosses.split():
        rows, labels = [], []
        for old in (True, False):
            tiles, labs = _intro_row(kind, old)
            bt, bl = _bark_row(kind, old)
            rows.append(tiles + [bt])
            labels += labs + [bl]
        cols = max(len(r) for r in rows)
        padded, labs, it = [], [], iter(labels)
        for r in rows:                                    # 줄 길이를 맞춘다 (빈 칸은 검게, 이름표 없음)
            labs += [next(it) for _ in r] + [''] * (cols - len(r))
            padded.append(r + [Image.new('RGB', (W // 2, H // 2))] * (cols - len(r)))
        board(f'O4_intro_{kind}', padded, labs)


# ----- 2. N-00이 쓰러진 뒤 -----
def _death_row(old):
    import boss_intro
    import ending_mode
    import origin
    modes = []
    real_change = game_framework.change_mode
    game_framework.change_mode = lambda m: modes.append(m)
    tiles, labels = [], []
    tag = 'before' if old else 'after'
    boss_intro.reset_all()
    try:
        with Old(old):
            st, p = open_boss('origin', intro=False)
            step(round(1.8 / DT))
            tiles.append(half(grab())); labels.append(f'{tag}: N-00 descending +1.8s')
            b = st.boss
            for _ in range(int(4 / DT)):
                step(1)
                if b.intro_left <= 0:
                    break
            b.finish_intro()
            b.phase, b.revive_used = 2, True
            b._begin_command()
            step(round(1.5 / DT))
            alive = [a for a in b.allies if a.alive]
            if alive:
                alive[0].take_damage(10 ** 6, from_x=p.x)
            step(round(1.0 / DT))
            b.phase, b.commanding, b.command_done = 3, False, True
            b.to_CHASE()
            b.hp = 1
            b.take_damage(30, from_x=p.x)
            step(round(1.0 / DT))
            tiles.append(half(grab())); labels.append(f'{tag}: N-00 death +1.0s')
            step(round((origin.DEATH_SCENE + 0.5 - 1.0) / DT))
            p.x = max(150.0, ARK_AT[0] - 220)                  # 아크가 쓰러진 자리가 화면에 들게
            p.y = ARK_AT[1] + 4
            p.vx = p.vy = 0.0
            camera.snap(p, st.room)
            step(2)
            tiles.append(half(grab())); labels.append(f'{tag}: death +{origin.DEATH_SCENE + 0.5:.1f}s real time (N-00 own fallen crystals, slow-mo)')
            for _ in range(int(10 / DT)):
                step(1)
                if modes:
                    break
            tiles.append(half(grab())); labels.append(f'{tag}: just before ending (modes={[m.__name__ for m in modes]})')
    finally:
        game_framework.change_mode = real_change
    del ending_mode
    return tiles, labels


def s_after_death():
    rows, labels = [], []
    for old in (True, False):
        t, l = _death_row(old)
        rows.append(t)
        labels += l
    board('O4_after_death', rows, labels)


# ----- 3. 게이지 이름 -----
def _origin_fight(phase=1, gauge=60):
    st, p = open_boss('origin', intro=False)
    step(int(3 / DT))
    b = st.boss
    b.finish_intro()
    st.room.far_mix = 1.0
    b.phase = phase
    if phase >= 2:
        b.command_done = True
    b.cooldown = 99.0
    b.self_gauge = gauge
    p.x = 14 * T
    p.y = 2 * T
    p.vx = p.vy = 0.0
    camera.snap(p, st.room)
    import origin
    b.x = p.x + 420
    b.alt = origin.floor_at(st.room, b.x, p.y + 4)
    b.y = b.alt + O['hover']
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    return st, p, b


def s_gauge():
    import ui
    tiles, labels = [], []
    st, p, b = _origin_fight(1, 60)
    step(20)
    x0 = (W - ui.BOSS_W) // 2 - 60
    y_bar = H - ui.BOSS_Y
    box = (x0, y_bar - 70, x0 + ui.BOSS_W + 120, y_bar + 90)
    im = grab()
    tiles.append(im.crop(box)); labels.append('bar: self gauge 60% (label)')
    b.self_gauge = 100
    b.cooldown = 0.0
    for _ in range(200):
        step(1)
        if b.pattern == 'burst':
            break
    step(6)
    im2 = grab()
    tiles.append(im2.crop(box)); labels.append(f'bar at 100% ({b.pattern})')
    tiles.append(im2.crop(crop_box(b.x, b.y + 250, ui.BOSS_W + 120, 300))); labels.append('overload word over boss')
    board('O4_gauge_name', [[t] for t in tiles], labels, cols=1)
    board('O4_gauge_full', [[half(im), half(im2)]], ['60%', '100% burst warn'])


# ----- 4. 검 이펙트 -----
HIT_NAMES = ('origin-shard-hit', 'origin-blade-hit', 'origin-great-impact', 'origin-rain-impact')
LAUNCH_NAMES = ('origin-blade-launch', 'origin-fan')     # 부채 베기는 쓸어 베는 순간을 '출발'로


def _fx_names():
    return [(getattr(o, 'name', ''), o) for o in game_world.world[game_world.LAYER_EFFECT]]


def _fastest(b, last):
    """(빠르기, x, y): 지난 프레임에서 가장 많이 움직인 검."""
    best = (0.0, b.x, b.y + 100)
    for bl in b.blades:
        px, py = last.get(bl.i, (bl.x, bl.y))
        v = ((bl.x - px) ** 2 + (bl.y - py) ** 2) ** 0.5 / DT
        if v > best[0]:
            best = (v, bl.x, bl.y)
    for o in game_world.world[game_world.LAYER_EFFECT]:
        if type(o).__name__ == 'GreatBlade' and o.stage == 'fall':
            best = (O['great_speed'], o.x, o.tip + 120)
    return best


def _blade_run(name, fx_on, plan=None):
    """패턴 하나를 돌린다. plan이 없으면 출발·비행·닿음 프레임을 찾아 plan을 만든다(켬). 있으면 그 프레임에 찍는다."""
    import origin
    origin.BLADE_FX = fx_on
    random.seed(11)
    phase = 3 if name == 'greatblade' else 1
    st, p, b = _origin_fight(phase)
    if name == 'thrust':
        b.x = p.x + 560
    step(30)
    random.seed(12)
    b.cooldown = 99.0
    b.start_pattern(name)
    last = {bl.i: (bl.x, bl.y) for bl in b.blades}
    found, shots = {}, {}
    seen = {id(o): o for n, o in _fx_names()}            # 참조를 붙잡아 둔다 (사라진 것의 id를 새 것이 물려받지 않게)
    for f in range(int(6 / DT)):
        step(1)
        v, x, y = _fastest(b, last)
        last = {bl.i: (bl.x, bl.y) for bl in b.blades}
        if plan is None:
            new = [(n, o) for n, o in _fx_names() if id(o) not in seen]
            seen.update((id(o), o) for n, o in new)
            if 'launch' not in found:
                for n, o in new:
                    if n in LAUNCH_NAMES or type(o).__name__ == 'GreatBlade':
                        if hasattr(o, 'tip'):                     # 대검: 화면 위에서 떨어지기 시작한다 -> 칼끝이 화면에 들어온 때
                            found['launch'] = (f + 11, crop_box(o.x, o.floor + 560))
                        else:
                            found['launch'] = (f + 1, crop_box(o.x, o.y))
                        break
            elif 'flight' not in found and f >= found['launch'][0] + {'fan': 3, 'greatblade': 14}.get(name, 5):
                found['flight'] = (f, crop_box(x, y))
            elif 'flight' in found and 'hit' not in found:
                for n, o in new:
                    if n in HIT_NAMES:
                        found['hit'] = (f + 2, crop_box(o.x, o.y + 40))
                        break
                if name == 'volley' and f >= found['launch'][0] + round(O['volley_out'] / DT):
                    found['hit'] = (f, crop_box(x, y))            # 주인공에 안 닿으면: 다 뻗은 때
                if name == 'fan' and f >= found['launch'][0] + 8:
                    found['hit'] = (f, crop_box(b.x + b.face_dir * 200, b.y + 120))
            for k, (ff, box) in found.items():
                if ff == f and k not in shots:
                    shots[k] = grab().crop(box)
        else:
            for k, (ff, box) in plan.items():
                if ff == f:
                    shots[k] = grab().crop(box)
        if f % 20 == 0 and os.environ.get('O4_DEBUG'):
            print('   ', name, f, b.state, b.pattern, round(b.attack_time, 2), [type(o).__name__ for n, o in _fx_names() if not n][:6])
        if b.state != 'ATTACK' and f > 30:
            break
    origin.BLADE_FX = True
    return found, shots


def s_blades():
    for name in ARGS.patterns.split():
        plan, after = _blade_run(name, True)
        _, before = _blade_run(name, False, plan)
        rows, labels = [], []
        for tag, shots in (('before', before), ('after', after)):
            row = []
            for k in ('launch', 'flight', 'hit'):
                im = shots.get(k)
                row.append(im if im is not None else Image.new('RGB', (640, 420)))
                labels.append(f'{name} {tag}: {k}' + ('' if im is not None else ' (none)'))
            rows.append(row)
        print(f'  {name}: plan', {k: v[0] for k, v in plan.items()})
        board(f'O4_blade_{name}', rows, labels)


def _six(fx_on, after=0.1):
    """가장 나쁜 경우: 여섯 자루를 한 프레임에 주인공 쪽 부채꼴로 날린다(판정 없음, 찌르기 빠르기). after초 뒤 화면 전체."""
    import math
    import origin
    origin.BLADE_FX = fx_on
    random.seed(11)
    st, p, b = _origin_fight(1)
    b.x = p.x + 900
    b.cooldown = 1e9
    step(30)
    b.to_CHASE()
    cx, cy = b.body_center()
    for k, bl in enumerate(b.blades):
        bl.x, bl.y = cx - 60, cy - 90 + k * 36
        bl.last = (bl.x, bl.y)
        bl.place(bl.x, bl.y, 180.0)
    step(1)
    for k, bl in enumerate(b.blades):
        bl.fly(180.0 + (k - 2.5) * 6.0, O['thrust_speed'], 1300, None)
    step(round(after / DT))
    out = grab()
    origin.BLADE_FX = True
    return out, len(b.blades)


def s_six():
    tiles, labels = [], []
    for on in (False, True):
        im, n = _six(on)
        tiles.append(im)
        labels.append(f'worst case: {n} blades launched in one frame, +0.1s, {"after" if on else "before"}')
    board('O4_blade_six', [tiles], labels)


def s_reduce_flash():
    tiles, labels = [], []
    for rf in (False, True):
        for name in ('volley', 'thrust'):
            options.reduce_flash = rf
            plan, shots = _blade_run(name, True)
            for k in ('launch', 'hit'):
                im = shots.get(k)
                tiles.append(im if im is not None else Image.new('RGB', (640, 420)))
                labels.append(f'{name} {k} reduce_flash={rf}')
    options.reduce_flash = False
    board('O4_reduce_flash', [tiles[:4], tiles[4:]], labels)


# ----- 프레임 시간 (검 비) -----
def s_perf():
    import origin
    px = (ctypes.c_ubyte * 4)()
    res = {}
    for on in (False, True, False, True):
        origin.BLADE_FX = on
        random.seed(5)
        st, p, b = _origin_fight(1)
        step(30)
        ups, draws = [], []
        for rep in range(4):
            b.cooldown = 99.0
            b.start_pattern('rain')
            for _ in range(int(4 / DT)):
                p.hp = p.max_hp
                close_cards()
                game_framework.frame_time = DT
                t0 = time.perf_counter()
                play_mode.update()
                t1 = time.perf_counter()
                clear_canvas()
                t2 = time.perf_counter()
                ns = dict(play_mode.__dict__)
                ns['update_canvas'] = lambda: None
                ns['clear_canvas'] = lambda: None
                exec(_DRAW_SRC, ns)
                SDL_RenderReadPixels(p2.renderer, SDL_Rect(0, 0, 1, 1), SDL_PIXELFORMAT_RGBA32, px, 4)  # GPU가 다 칠할 때까지
                t3 = time.perf_counter()
                if b.state == 'ATTACK' and b.pattern == 'rain':
                    ups.append((t1 - t0) * 1000)
                    draws.append((t3 - t2) * 1000)
                if b.state != 'ATTACK':
                    break
        ups.sort(); draws.sort()
        res.setdefault(on, []).append((sum(ups) / len(ups), ups[int(len(ups) * 0.95)],
                                       sum(draws) / len(draws), draws[int(len(draws) * 0.95)], len(ups)))
    origin.BLADE_FX = True
    for on, runs in res.items():
        for r in runs:
            print(f'rain BLADE_FX={on}: update 평균 {r[0]:.2f}ms p95 {r[1]:.2f} / draw 평균 {r[2]:.2f}ms p95 {r[3]:.2f} ({r[4]}프레임)')


_DRAW_SRC = inspect.getsource(play_mode.draw) + '\ndraw()'

SCENES = dict(intro=s_intro, after_death=s_after_death, gauge=s_gauge, blades=s_blades, six=s_six,
              reduce_flash=s_reduce_flash, perf=s_perf)
for _name in (ARGS.scenes or list(SCENES)):
    SCENES[_name]()
close_canvas()
