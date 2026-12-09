"""O3·O3-fix 촬영 (2026-12-09): 실제 창(pico2d)에 결전 방 + 실험체 N-00 원형을 세우고 장면마다 찍어 shots/review/에 모은다.

설정·저장은 임시 폴더(options.PATH·meta.PATH)라 사용자의 파일을 열지도 고치지도 않는다. 주인공은 대부분 무적(체력을 채운다).
스테이지를 넘긴 뒤 구역 이름 글자("은신처")와 처음 안내 카드를 지우고 시작한다(capture.quiet_start). 결과는 커밋하지 않는다.

  python tools/o3_shots.py telegraph --display 2   # O3fix_telegraph_<패턴>.png: 예고 시작 / 잠김 / 판정, 전(점)·후(구운 그림), 어두운 곳·밝은 곳
  python tools/o3_shots.py light                   # O3fix_light.png: 오버로드 폭발·대검·낙하 착지의 움직이는 빛 끔/켬 (config.DYN_LIGHT)
  python tools/o3_shots.py ending                  # O3fix_ending_flow.png: 아크 처치 -> N-00 등장 -> 처치 -> 장면 -> 안내 -> 엔딩 화면
  python tools/o3_shots.py patterns_p1 patterns_p2 patterns_p3 allies gauge aura intro_death above reduce_flash
                                                   # O3_<장면>.png (O3 때 찍은 판들, 같은 방법)
장면 이름 없이 부르면 O3-fix 장면 셋(telegraph light ending)을 찍는다.
"""
import argparse
import ctypes
import inspect
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
OUT = os.path.join(ROOT, 'shots', 'review')
DT = 1 / 60

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('scenes', nargs='*')
ap.add_argument('--display', type=int, help='창을 띄울 모니터 번호 (기본: HAZE_DISPLAY 환경 변수)')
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
from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels  # noqa: E402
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
    """보스·구역 이름 띠를 닫는다: 사진을 가리고, 보스 띠가 열려 있는 동안은 게임이 멈춘다(방에 다시 들어갈 때마다 뜬다)."""
    import zone_card
    for o in game_world.world[game_world.LAYER_UI]:
        if hasattr(o, 'close_now') and hasattr(o, 't'):
            o.t = None
    zone_card.freezing = zone_card.showing = False


def grab():
    close_cards()
    return _grab_mode(play_mode)


# ----- 판 준비: 은신처 -> 탑(stage3), 끝 방 -----
import stage as stage_mod  # noqa: E402

game_framework.stack[:] = [play_mode]
play_mode.hide_cursor = lambda: None
play_mode.enter()
P = play_mode.player
ST = play_mode.stage
for _ in range(3):
    ST = stage_mod.next_stage(ST)
play_mode.stage, play_mode.room = ST, ST.room
for _o in game_world.world[game_world.LAYER_UI]:
    if hasattr(_o, 'stage'):
        _o.stage = ST
quiet_start(play_mode)
BOSS_CELL = stage_mod.boss_room(ST)
import transition  # noqa: E402


def setup(phase=1, px=None, py=None, intro=False, gauge=60, ark=False):
    """결전 방에 다시 들어가 N-00을 세운다 (ark=True면 아크를 그대로 두고 N-00은 세우지 않는다)."""
    import origin
    config.BOSS_INTRO = intro
    effects.reset()
    ST.cleared.discard(BOSS_CELL)
    ST.finished = False
    ST.enter_room(BOSS_CELL, 'L')
    room = ST.room
    P.x = px if px is not None else 14 * T
    P.y = py if py is not None else 2 * T
    P.vx = P.vy = 0.0
    P.hp = P.max_hp
    P.gauge.value = gauge
    P.gauge.zone = P.gauge._zone_of(gauge)
    quiet_start(play_mode)
    camera.snap(P, room)
    transition.reveal(0.0)
    if ark:
        return ST.boss
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    room.locked = True
    b = origin.spawn(room, P)
    ST.boss = b
    if not intro:
        room.far_mix = 1.0                                   # 결전 원경으로 다 바뀐 뒤
        b.finish_intro()
        place(b, P.x + 500)
    b.phase = phase
    if phase >= 2:
        b.command_done = True
    b.cooldown = 99.0
    return b


def place(b, x, y_floor=None):
    import origin
    b.x = x
    b.alt = origin.floor_at(ST.room, x, (P.y if y_floor is None else y_floor) + 4)
    b.y = b.alt + O['hover']
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)


def step(n, god=True):
    for _ in range(int(n)):
        if god:
            P.hp = P.max_hp
        close_cards()
        game_framework.frame_time = DT
        play_mode.update()


def board(name, rows, labels, crop=None, cols=None):
    """rows: [[그림, ...], ...] (한 줄 = 한 조건). crop=(x0, y0, x1, y1)이면 화면을 그만큼 잘라 원래 크기로 붙인다."""
    flat = [im.crop(crop) if crop else im for row in rows for im in row]
    cols = cols or max(len(r) for r in rows)
    tw, th = flat[0].size
    n_rows = (len(flat) + cols - 1) // cols
    out = Image.new('RGB', (tw * cols, th * n_rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, (im, lab) in enumerate(zip(flat, labels)):
        x, y = (i % cols) * tw, (i // cols) * th
        out.paste(im, (x, y))
        d.rectangle((x, y, x + 7 * len(lab) + 12, y + 18), fill=(0, 0, 0))
        d.text((x + 5, y + 3), lab, fill=(255, 255, 255))
        d.rectangle((x, y, x + tw - 1, y + th - 1), outline=(60, 60, 70))
    path = os.path.join(OUT, name + '.png')
    out.save(path)
    print('저장', path, out.size)


def crop_around(x, y, w=1100, h=620):
    """세계 좌표 (x, y) 둘레의 화면 영역 (화면 밖으로 나가지 않게)."""
    sx, sy = camera.to_screen(x, y) if hasattr(camera, 'to_screen') else (x - camera.x, y - camera.y)
    sy_img = H - sy
    x0 = int(min(max(0, sx - w // 2), W - w))
    y0 = int(min(max(0, sy_img - h // 2), H - h))
    return (x0, y0, x0 + w, y0 + h)


# ----- 예고 전·후: '전'은 O3 때의 점 예고(effects.draw_dot)를 이 도구 안에서 그대로 다시 그린다 -----
def _old_telegraphs(self):
    import room as room_module
    from origin import WARN
    t = self.attack_time

    def dot_line(x0, y0, ang, length, alpha, size, start=50):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        d = start
        while d < length:
            x, y = x0 + ca * d, y0 + sa * d
            if self.room.tile_at_world(x, y) == room_module.SOLID:
                break
            effects.draw_dot(x, y, WARN, size, alpha * (1.0 - 0.6 * d / length), glow=d < start + 40)
            d += 34

    def dot_ring(cx, cy, r, alpha, n, size):
        rot = self.time * 0.6
        for i in range(n):
            a = rot + i / n * math.tau
            effects.draw_dot(cx + math.cos(a) * r, cy + math.sin(a) * r, WARN, size, alpha, glow=False)

    for b, ang, locked in self.thrust_aims():
        blink = locked and int(t * 16) % 2 == 0
        dot_line(b.x, b.y, ang, 900, 0.85 if not blink else 0.4, 1 if locked else 0)
    if self.state == 'ATTACK' and self.pattern == 'volley':
        stage, k = self.volley_phase(t)
        if stage == 'align':
            cx, cy = self.body_center()
            for a, reach in self.pd['lines']:
                dot_line(cx, cy, a, reach, 0.35 + 0.5 * k, 0, start=110)
    ring = self.prison_ring()
    if ring is not None:
        (cx, cy), r, k = ring
        dot_ring(cx, cy, r - 40, 0.4 + 0.5 * k, 26, 1 if k > 0.75 else 0)
    if self.state == 'ATTACK' and self.pattern == 'burst' and not self.pd.get('done'):
        cx, cy = self.body_center()
        k = min(1.0, t / O['burst_warn'])
        dot_ring(cx, cy, O['burst_r'], 0.35 + 0.55 * k, 44, 1 if k > 0.7 else 0)
        effects.draw_loop('origin-gather', cx, cy, t)
    col = self.great_column()
    if col is not None:
        x, f, locked, k = col
        effects.draw_beam('origin-column', x, f, min(self.room.height, f + 1100), t if not locked else t * 2.5)
    if self.state == 'ATTACK' and self.pattern == 'fan' and self.pd.get('moved') and not self.pd.get('struck'):
        k = (self.attack_time - O['fan_vanish']) / max(0.05, O['fan_appear'] * self._wm())
        cx, cy = self.body_center()
        r = O['fan_reach'] - 30
        for i in range(11):
            a = math.radians(100 - 170 * i / 10)
            effects.draw_dot(cx + math.cos(a) * r * self.face_dir, cy + math.sin(a) * r * 0.9, WARN, 1 if k > 0.7 else 0,
                             0.35 + 0.55 * min(1.0, k), glow=False)


def _times(name, wm=1.0):
    """패턴마다 (예고 시작, 잠김·끝 무렵, 판정) 시각(초, 패턴 시작부터)."""
    if name == 'thrust':
        aim = O['thrust_aim'] * wm
        return (0.2 + aim * 0.3, 0.2 + aim - O['thrust_lock'] * 0.5, 0.2 + aim + 0.06)
    if name == 'volley':
        a = O['volley_align'] * wm
        return (a * 0.25, a * 0.85, a + O['volley_out'] * 0.7)
    if name == 'prison':
        w = O['prison_warn'] * wm
        return (O['prison_form'] + w * 0.15, O['prison_form'] + w * 0.88, O['prison_form'] + w + 0.06)
    if name == 'burst':
        return (O['burst_warn'] * 0.25, O['burst_warn'] * 0.9, O['burst_warn'] + 0.05)
    if name == 'fan':
        a = O['fan_appear'] * wm
        return (O['fan_vanish'] + a * 0.25, O['fan_vanish'] + a * 0.85, O['fan_vanish'] + a + 0.04)
    raise KeyError(name)


def _pattern_cells(name, old, bright):
    """한 조건(전/후 x 어두운/밝은)의 세 장."""
    import origin
    orig = origin.Origin._draw_telegraphs
    if old:
        origin.Origin._draw_telegraphs = _old_telegraphs
    try:
        if bright:                                             # 밝은 곳: 주인공이 가운데 높은 발판 위 (원경의 밝은 위쪽이 뒤에 온다)
            b = setup(1, px=24 * T, py=10 * T)
            place(b, P.x + 380, P.y)
        else:
            b = setup(1, px=14 * T)
            place(b, P.x + (520 if name == 'thrust' else 420))
        step(30)
        if name == 'burst':
            b.self_gauge = 100.0
        b.cooldown = 99.0
        b.start_pattern(name)
        cells, t = [], 0.0
        for at in _times(name):
            step(round((at - t) / DT))
            t = at
            cx = (P.x + b.x) / 2
            print(f'  {name} old={old} bright={bright} t={at:.2f} state={b.state} pattern={b.pattern} at={b.attack_time:.2f}')
            cells.append((grab(), crop_around(cx, P.y + 150)))
        while b.state == 'ATTACK':
            step(10)
    finally:
        origin.Origin._draw_telegraphs = orig
    return cells


def s_telegraph():
    names = os.environ.get('O3_PATTERNS', 'thrust volley prison burst fan').split()
    for name in names:
        rows, labels = [], []
        for bright in (False, True):
            for old in (True, False):
                cells = _pattern_cells(name, old, bright)
                rows.append([im.crop(box) for im, box in cells])
                tag = f"{'before dots' if old else 'after baked'} / {'bright' if bright else 'dark'}"
                labels += [f'{name} {tag}: start', f'{name} {tag}: locked/late', f'{name} {tag}: hit']
        board(f'O3fix_telegraph_{name}', rows, labels)


def s_light():
    rows, labels = [], []
    for name, at in (('burst', O['burst_warn'] + 0.03), ('greatblade', None), ('meteor', None)):
        row = []
        for on in (False, True):
            config.DYN_LIGHT = on
            b = setup(3, px=14 * T)
            place(b, P.x + 300)
            step(30)
            if name == 'burst':
                b.self_gauge = 100.0
            b.cooldown = 99.0
            b.start_pattern(name)
            if at is not None:
                step(round(at / DT))
            else:                                                     # 첫 착지 이펙트가 뜬 바로 그 프레임
                key = 'origin-great-impact' if name == 'greatblade' else 'origin-meteor-impact'
                for _ in range(400):
                    step(1)
                    if any(getattr(o, 'name', '') == key for o in game_world.world[game_world.LAYER_EFFECT]):
                        break
                step(2)
            row.append(grab())
            labels.append(f'{name} DYN_LIGHT={on}')
            while b.state == 'ATTACK':
                step(10)
        rows.append(row)
    config.DYN_LIGHT = True
    board('O3fix_light', rows, labels, crop=(160, 140, 1760, 1040))


def s_ending():
    """실제 흐름: 아크 처치 -> N-00 내려옴 -> 처치(체력 1로 내린 뒤 보통 한 방) -> 쓰러지는 장면 -> 최종 안내 -> 엔딩 화면."""
    import ending_mode
    import origin
    modes = []
    real_change = game_framework.change_mode
    game_framework.change_mode = lambda m: modes.append(m)
    tiles, labels = [], []
    try:
        ark = setup(px=14 * T, ark=True)
        ST.room.far_mix = 0.0
        step(60)
        ark.hp = 1
        ark.take_damage(30, from_x=P.x)
        step(round(0.6 / DT))
        tiles.append(grab()); labels.append('ark down +0.6s (no clear notice)')
        step(round(1.2 / DT))
        b = ST.boss
        tiles.append(grab()); labels.append(f'N-00 descending +1.8s ({type(b).__name__}, notice={play_mode.clear_notice:.1f})')
        for _ in range(60 * 20):                                     # 등장이 끝나고 싸움이 시작될 때까지 (대사·카드는 건너뛴다)
            step(1)
            import boss_intro
            if getattr(boss_intro, 'freezing', False) and hasattr(boss_intro, 'skip'):
                boss_intro.skip()
            if b.intro_left <= 0 and not getattr(boss_intro, 'freezing', False):
                break
        b.phase, b.command_done = 3, True
        step(30)
        b.hp = 1
        b.take_damage(30, from_x=P.x)
        for at in (0.5, 2.0, 4.5):
            step(round((at - (b.dead_time)) / DT) if b.dead_time < at else 0)
            tiles.append(grab()); labels.append(f'N-00 death +{b.dead_time:.1f}s (notice={play_mode.clear_notice:.1f})')
        for _ in range(60 * 3):
            step(1)
            if play_mode.clear_notice > 0:
                break
        step(20)
        tiles.append(grab()); labels.append(f'scene over: "{play_mode.clear_title}" / "{play_mode.clear_hint}"')
        for _ in range(60 * 10):
            step(1)
            if modes:
                break
        if modes and modes[0] is ending_mode:
            ending_mode.result = 'clear'
            ending_mode.enter()
            transition.reveal(0.0)
            for _ in range(90):
                game_framework.frame_time = DT
                ending_mode.update()
            tiles.append(_grab_mode(ending_mode)); labels.append('ending screen (escape)')
        else:
            tiles.append(grab()); labels.append(f'no ending yet: modes={modes}')
    finally:
        game_framework.change_mode = real_change
    board('O3fix_ending_flow', [tiles], labels, cols=4)


# ----- O3 때의 판 (같은 방법으로 다시 찍을 수 있게) -----
def pattern_shot(b, name, at):
    b.cooldown = 99.0
    b.start_pattern(name)
    step(round(at / DT))
    img = grab()
    step(round(1.6 / DT))
    while b.state == 'ATTACK':
        step(10)
    b.cooldown = 99.0
    return img


def scene_patterns(phase, names):
    tiles, labels = [], []
    for name, at, dx in names:
        b = setup(phase, px=14 * T)
        place(b, P.x + dx)
        step(30)
        tiles.append(pattern_shot(b, name, at))
        labels.append(f'P{phase} {name} t={at:.2f}s')
    return tiles, labels


def half(name, tiles, labels, cols=2):
    board(name, [[t.resize((W // 2, H // 2), Image.NEAREST) for t in tiles]], labels, cols=cols)


def s_patterns_p1():
    names = [('thrust', 0.2 + O['thrust_aim'] - 0.1, 520), ('rain', O['rain_rise'] + O['rain_warn'] * 0.6, 420),
             ('fan', O['fan_vanish'] + O['fan_appear'] * 0.6, 420), ('guard', 0.6, 300),
             ('prison', O['prison_form'] + O['prison_warn'] * 0.6, 420), ('volley', O['volley_align'] * 0.8, 360),
             ('thrust', 0.2 + O['thrust_aim'] + 0.12, 520), ('volley', O['volley_align'] + O['volley_out'] * 0.8, 360)]
    half('O3_patterns_p1', *scene_patterns(1, names))


def s_patterns_p2():
    wm = O['windup_mult'][2]
    names = [('pillar', O['pillar_warn'] * wm * 0.6, 420), ('pillar', O['pillar_warn'] * wm + 0.25, 420),
             ('chunk', O['chunk_flight'] * 0.6, 520), ('chunk', O['chunk_flight'] + 0.4, 520),
             ('rain', O['rain_rise'] + O['rain_warn'] * wm * 0.6, 420), ('prison', O['prison_form'] + O['prison_warn'] * wm * 0.7, 420)]
    half('O3_patterns_p2', *scene_patterns(2, names))


def s_patterns_p3():
    wm = O['windup_mult'][3]
    names = [('greatblade', O['great_warn'] * wm * 0.7, 420), ('greatblade', O['great_warn'] * wm + 0.35, 420),
             ('meteor', O['meteor_warn'] * wm * 0.6, 420), ('meteor', O['meteor_warn'] * wm + 0.45, 420),
             ('volley', O['volley_align'] * wm * 0.8, 360), ('fan', O['fan_vanish'] + O['fan_appear'] * wm * 0.6, 420)]
    half('O3_patterns_p3', *scene_patterns(3, names))


def s_allies():
    tiles, labels = [], []
    b = setup(1, px=14 * T)
    b.take_damage(b.max_hp, from_x=P.x)
    step(30)
    tiles.append(grab()); labels.append('P2 shift (0.5s)')
    step(108)
    tiles.append(grab()); labels.append('wave 1: N-03 + N-05, boss commands above')
    step(150)
    tiles.append(grab()); labels.append('wave 1 fighting (+2.5s)')
    for a in sorted(b.allies, key=lambda a: a.letter != 'd'):
        if a.alive:
            a.take_damage(10 ** 5, from_x=P.x)
    step(54)
    tiles.append(grab()); labels.append('absorb (piles -> N-00)')
    step(round((O['absorb_time'] + O['wave_gap'] + 1.0) / DT))
    tiles.append(grab()); labels.append('wave 2: N-07 shield + N-08 lantern')
    half('O3_allies', tiles, labels)


def s_gauge():
    tiles, labels = [], []
    b = setup(1, px=14 * T)
    b.self_gauge = 60
    step(20)
    tiles.append(grab()); labels.append('self gauge 60% under HP bar')
    b.self_gauge = 100
    b.cooldown = 0.0
    step(round(O['burst_warn'] * 0.6 / DT))
    tiles.append(grab()); labels.append('100%: overload burst warn')
    step(round((O['burst_warn'] * 0.4 + 0.15) / DT))
    tiles.append(grab()); labels.append('burst')
    step(72)
    tiles.append(grab()); labels.append('kneel (takes x%.1f)' % O['kneel_mult'])
    half('O3_gauge', tiles, labels)


def s_aura():
    tiles, labels = [], []
    for phase in (1, 2, 3):
        b = setup(phase, px=14 * T)
        place(b, P.x + 300)
        step(40)
        tiles.append(grab()); labels.append(f'aura P{phase}')
    half('O3_aura', tiles, labels)


def s_intro_death():
    tiles, labels = [], []
    setup(1, px=14 * T, intro=True)
    step(round(O['intro'] * 0.4 / DT))
    tiles.append(grab()); labels.append('descending')
    b = setup(3, px=14 * T)
    step(10)
    b.hp = 1
    b.take_damage(30, from_x=P.x)                       # 체력 1에서 보통 한 방 (촬영용 큰 피해 숫자가 남지 않게)
    step(30)
    tiles.append(grab()); labels.append('death +0.5s')
    step(90)
    tiles.append(grab()); labels.append('death +2.0s')
    half('O3_intro_death', tiles, labels)


def s_above():
    tiles, labels = [], []
    for name, at in (('thrust', 0.2 + O['thrust_aim'] - 0.1), ('rain', O['rain_rise'] + O['rain_warn'] * 0.6),
                     ('fan', O['fan_vanish'] + O['fan_appear'] * 0.6), ('prison', O['prison_form'] + O['prison_warn'] * 0.6)):
        b = setup(1, px=9.5 * T, py=6 * T)
        place(b, 16 * T)
        step(30)
        tiles.append(pattern_shot(b, name, at)); labels.append(f'player on platform: {name}')
    half('O3_above', tiles, labels)


def s_reduce_flash():
    tiles, labels = [], []
    for rf in (False, True):
        options.reduce_flash = rf
        b = setup(1, px=14 * T)
        place(b, P.x + 260)
        b.self_gauge = 100
        b.cooldown = 0.0
        for _ in range(120):
            step(1)
            if b.pattern == 'burst' and b.state == 'ATTACK':
                break
        step(round((O['burst_warn'] + 0.05) / DT))
        tiles.append(grab()); labels.append(f'burst reduce_flash={rf}')
    options.reduce_flash = False
    half('O3_reduce_flash', tiles, labels)


SCENES = dict(telegraph=s_telegraph, light=s_light, ending=s_ending, patterns_p1=s_patterns_p1, patterns_p2=s_patterns_p2,
              patterns_p3=s_patterns_p3, allies=s_allies, gauge=s_gauge, aura=s_aura, intro_death=s_intro_death, above=s_above,
              reduce_flash=s_reduce_flash)
for _name in (ARGS.scenes or ['telegraph', 'light', 'ending']):
    SCENES[_name]()
close_canvas()
