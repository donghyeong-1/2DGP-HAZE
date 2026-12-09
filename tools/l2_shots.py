"""L2 움직이는 빛 확인 촬영 (2026-12-09): 실제 창(모니터 2)에서 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다.
같은 게임 상태를 config.DYN_LIGHT 끔/켬으로 두 번 그리므로 전·후가 정확히 같은 순간이다. 설정·저장 파일은 임시 폴더로 돌린다.
결과는 shots/review/L2_*.png (커밋하지 않는다).

  python tools/l2_shots.py all [--out 폴더]
  python tools/l2_shots.py raw     # 모아 보기(make_dyn_light --look)의 바탕: 빛 없이 찍은 슬럼·공장·탑 (shots/fx/L2_raw_*.png)
  python tools/l2_shots.py pool    # L2_pool_before_after_<slum|factory|tower>.png
  python tools/l2_shots.py zones   # L2_pool_zones.png
  python tools/l2_shots.py wall    # L2_pool_wall.png
  python tools/l2_shots.py flash   # L2_flash_<기술>.png
  python tools/l2_shots.py baked   # L2_baked_room.png
  python tools/l2_shots.py reduce  # L2_reduce_flash.png
  python tools/l2_shots.py bright  # L2_bright_room.png
  python tools/l2_shots.py perf    # 프레임 시간 (빛 없이/있이/번쩍임 여섯 개)
"""
import argparse
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from x4_shots import Shooter  # noqa: E402

DT = 1 / 60
T = 60
TEMPLATE = 'pillars_08'
THEMES = {'slum': 'cell', 'factory': 'foundry', 'tower': 'haze', 'gold': 'gold'}
FLOOR_Y = 120                      # pillars_08 바닥 윗면 (세계 y)
SPOTS = {                          # 이름 -> (x, y, 설명)
    'floor': (16.5 * T, FLOOR_Y, '바닥 가운데'),
    'wall': (3.5 * T, 13 * T, '벽 옆 (왼쪽 위 긴 발판 끝)'),
    'plank': (16.5 * T, 9 * T, '얇은 발판 위'),
    'narrow': (15.5 * T, FLOOR_Y, '좁은 통로 (가운데 돌판 아래)'),
}
FONT = None


def font():
    global FONT
    if FONT is None:
        try:
            FONT = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'galmuri11.ttf'), 22)
        except Exception:
            FONT = ImageFont.truetype('malgun.ttf', 20)
    return FONT


def label(img, text):
    base = Image.new('RGB', (img.width, img.height + 30), (0, 0, 0))
    base.paste(img, (0, 30))
    ImageDraw.Draw(base).text((8, 4), text, fill=(255, 240, 140), font=font())
    return base


def grid(cells, cols, gap=10, bg=(18, 18, 22)):
    """cells: [Image]. 같은 크기라고 본다."""
    w, h = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    out = Image.new('RGB', (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), bg)
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    return out


class L2(Shooter):
    def __init__(self, display=None):
        super().__init__(display)
        import config
        config.BOSS_INTRO = False

    def pair(self):
        """같은 순간을 빛 끔/켬으로: (전, 후)."""
        import config
        import game_world
        counted = [(o, o.drawn) for layer in game_world.world for o in layer if hasattr(o, 'drawn')]   # 임팩트 프레임은 그린 횟수로 넘어간다
        config.DYN_LIGHT = False
        a = self.grab()
        for o, n in counted:
            o.drawn = n
        config.DYN_LIGHT = True
        b = self.grab()
        return a, b

    def frames(self, n):
        """게임처럼 그리고 나서 한 프레임 진행하기를 n번 (그린 횟수로 넘어가는 임팩트 프레임까지 실제와 같게)."""
        for _ in range(n):
            self.grab()
            self.step(1)

    def run(self, n):
        import effects
        import game_world
        import zone_card
        for _ in range(n):
            zone_card.freezing = False
            for o in list(game_world.world[game_world.LAYER_UI]):
                if type(o).__name__ in ('ZoneCard', 'Tutorial'):         # 구역 이름 띠·처음 안내판은 걷는다 (주인공을 가린다)
                    game_world.remove_object(o)
            import play_mode
            play_mode.message_time = 0.0
            self.step(1)
        import transition
        transition.reveal(0.0)
        transition.tick(5.0)
        effects.hit_stop_left = 0.0

    def room(self, theme='cell', seed=21, stage_name='stage1', weapon=None, gauge=35, art='tiles'):
        """pillars_08을 그 테마로 구역의 첫 전투방에 놓고 들어간다. 적은 치운다."""
        import boss_intro
        import camera
        import config
        import effects
        import game_framework
        import game_world
        import light
        import play_mode
        config.ROOM_ART = art
        random.seed(seed)
        boss_intro.reset_all()
        effects.reset()
        light.clear()
        game_framework.stack[:] = [play_mode]
        play_mode.enter()
        play_mode._test_jump(stage_name)
        st = play_mode.stage
        coord = sorted(c for c in st.layout if st.type_of(c) == 'combat')[0]
        st.layout[coord]['template'] = TEMPLATE
        st.templates[coord] = TEMPLATE
        st.layout[coord].pop('high_haze', None)
        st.layout[coord]['theme'] = theme
        st.enter_room(coord, 'L')
        play_mode.room = st.room
        p = self.p = play_mode.player
        if weapon and weapon != 'pipe':
            p.give_weapon(weapon)
        camera.snap(p, st.room)
        self.run(20)
        self.clear_enemies()
        self.set_gauge(gauge)
        self.run(10)
        return p

    def clear_enemies(self):
        import game_world
        for o in list(game_world.world[game_world.LAYER_ENEMY]):
            game_world.remove_object(o)

    def set_gauge(self, v):
        p = self.p
        p.gauge.value = v
        p.gauge.zone = p.gauge._zone_of(v)

    def place(self, x, y, face=1):
        import camera
        import play_mode
        p = self.p
        p.x, p.y, p.vx, p.vy = x, y, 0, 0
        p.mouse_screen = (1500 if face > 0 else 400, 520)
        camera.snap(p, play_mode.room)

    def foot(self):
        return self.screen_of(self.p.x, self.p.y)


def crop_at(img, cx, cy, w=960, h=560, up=0.66):
    l = max(0, min(img.width - w, cx - w // 2))
    t = max(0, min(img.height - h, cy - int(h * up)))
    return img.crop((l, t, l + w, t + h))


# ----- 장면 -----
def raw(s, out):
    """make_dyn_light --look 바탕 (빛 없이). 발 위치를 파일 이름 옆 txt에 남긴다."""
    fx = os.path.join(ROOT, 'shots', 'fx')
    os.makedirs(fx, exist_ok=True)
    lines = []
    for key in ('slum', 'factory', 'tower', 'gold'):
        s.room(THEMES[key])
        s.place(*SPOTS['wall'][:2])
        s.run(20)
        a, _ = s.pair()
        path = os.path.join(fx, f'L2_raw_{key}.png')
        a.save(path)
        x, y = s.foot()
        lines.append(f'{path}:{x}:{y}:{THEMES[key]}')
    print(' '.join(lines))


def pool(s, out):
    for key in ('slum', 'factory', 'tower'):
        cells = []
        for spot in ('floor', 'wall'):
            s.room(THEMES[key])
            s.place(*SPOTS[spot][:2])
            s.run(24)
            a, b = s.pair()
            fx, fy = s.foot()
            cells += [label(a.resize((960, 540), Image.NEAREST), f'{key} 전 (L2 없음) {SPOTS[spot][2]} 1/2'),
                      label(b.resize((960, 540), Image.NEAREST), f'{key} 후 (웅덩이, 보통 구간) 1/2'),
                      label(crop_at(a, fx, fy), '전 1배'), label(crop_at(b, fx, fy), '후 1배')]
        grid(cells, 2).save(os.path.join(out, f'L2_pool_before_after_{key}.png'))
        print('저장', f'L2_pool_before_after_{key}.png')


ZONES = [('페이드 (10%)', 10, 0), ('보통 (35%)', 35, 0), ('각성 (60%)', 60, 0), ('위험', 'crit', 0),
         ('강화 1', 95, 1), ('강화 2', 95, 2), ('강화 3', 95, 3)]


def _zone(s, v, k):
    import config
    if v == 'crit':
        v = s.p.gauge.cap - config.CRITICAL_MARGIN + 3
    s.set_gauge(v)
    for _ in range(k):
        s.p.request_enhance()
    s.run(30)


def zones(s, out):
    cells = []
    for name, v, k in ZONES:
        s.room('cell')
        s.place(*SPOTS['floor'][:2])
        s.run(10)
        _zone(s, v, k)
        a, b = s.pair()
        fx, fy = s.foot()
        if not cells:
            cells.append(label(crop_at(a, fx, fy), '빛 없음 (L2 전, 보통 35%)'))
        cells.append(label(crop_at(b, fx, fy), f'{name}  {s.p.gauge.zone} 강화{s.p.gauge.enhance_level if s.p.gauge.enhanced else 0}'))
    grid(cells, 4).save(os.path.join(out, 'L2_pool_zones.png'))
    print('저장 L2_pool_zones.png')


def wall(s, out):
    cells = []
    for spot in ('wall', 'plank', 'narrow'):
        for gauge, gname in ((35, '보통'), (60, '각성')):
            s.room('cell')
            s.place(*SPOTS[spot][:2])
            s.run(24)
            s.set_gauge(gauge)
            s.run(20)
            a, b = s.pair()
            fx, fy = s.foot()
            if gauge == 35:
                cells.append(label(crop_at(a, fx, fy), f'{SPOTS[spot][2]} 전'))
            cells.append(label(crop_at(b, fx, fy), f'{SPOTS[spot][2]} 후 {gname}'))
    grid(cells, 3).save(os.path.join(out, 'L2_pool_wall.png'))
    print('저장 L2_pool_wall.png')


# ----- 번쩍임 -----
def _until_flash(s, limit=400, seen=None, want=None):
    """번쩍임이 새로 생기는 프레임까지 돈다(이미 생겼으면 그 프레임). seen: 동작 전에 있던 번쩍임,
    want: 고를 번쩍임의 조건. 못 찾으면 None."""
    import light
    seen = set(id(f) for f in light.flashes) if seen is None else seen
    for i in range(limit + 1):
        new = [f for f in light.flashes if id(f) not in seen and (want is None or want(f))]
        if new:
            return new[0]
        seen |= set(id(f) for f in light.flashes if want is not None and not want(f))
        if i < limit:
            s.step(1)
    return None


extra_n = [0]


def _covered():
    """임팩트 프레임·궁극기 마무리 컷(FinisherCut)·실루엣 컷인이 화면을 덮고 있는가."""
    import cut_in
    import game_world
    import impact_frame
    import weapon
    return (cut_in.running() or impact_frame._current() is not None or
            any(isinstance(o, weapon.FinisherCut) for o in game_world.world[game_world.LAYER_EFFECT]))


def _after_cover(s, f, limit=240):
    """+2프레임까지 덮여 있었으면, 걷히는 첫 프레임의 (전, 후). 그때까지 번쩍임이 남아 있어야 한다."""
    import light
    if not _covered():
        return None
    for n in range(limit):
        s.frames(1)
        if not _covered():
            extra_n[0] = n + 3
            print('  덮개가 걷힌 프레임', n + 3, '번쩍임 남음' if f in light.flashes else '번쩍임 이미 사라짐')
            return s.pair()
    return None


def _cast(s, p, aim=(600, 50)):
    for _ in range(3):
        p.request_enhance()
        s.step(1)
    s.mouse_at(p.x + aim[0], p.y + aim[1])
    s.press()
    s.step(1)
    s.release()


def _dummy(s, dx, hp=10 ** 5, kind='guard'):
    e = s.spawn(kind, dx)
    e.hp = e.max_hp = hp
    return e


def _act_charge(s, p):                    # 철파이프 차징 (가득 차면 들어 올렸다가 내려친다)
    s.mouse_at(p.x + 400, p.y + 60)
    s.press()


def _act_enh2(wid):
    def act(s, p):                         # E 두 번 -> 평타: 강화 2단계 (철파이프 2단계 강타 / 사슬 충격)
        for _ in range(2):
            p.request_enhance()
            s.step(1)
        s.mouse_at(p.x + 400, p.y + 60)
        s.press()
        s.step(1)
        s.release()
    return act


def _act_ult(s, p):
    _cast(s, p)


def _act_overload(s, p):
    s.set_gauge(p.gauge.cap - 0.5)
    p.gauge.add(5, 'hit')


def _act_kill(s, p):
    _dummy(s, 110, hp=1, kind='slum')
    s.mouse_at(p.x + 400, p.y + 60)
    s.press()
    s.step(1)
    s.release()


def _act_boss(s, p):                      # 크래셔 2페이즈 포효의 땅 강타 (보스 큰 착탄)
    import game_world
    import play_mode
    from boss import Boss
    b = Boss(p.x + 420, p.y, play_mode.room, p)
    b.stats = dict(b.stats, speed=0.0, sight=0)
    game_world.add_object(b, game_world.LAYER_ENEMY)
    s.step(2)
    b._enter_phase2()


FLASHES = [   # (파일 이름, 설명, 무기, 게이지, 준비 함수, 허수아비 거리, 자리)
    ('smash', '철파이프 강화 2단계 강타', 'pipe', 95, _act_enh2('pipe'), 260, 'floor'),
    ('charge_pipe', '철파이프 차징 강타', 'pipe', 40, _act_charge, 260, 'floor'),
    ('gauntlet', '건틀릿 완충(차징)', 'gauntlet', 40, _act_charge, 260, 'floor'),
    ('chain', '사슬 충격 (강화 2단계, 돌아온 순간 땅 강타)', 'chain', 95, _act_enh2('chain'), 260, 'floor'),
    ('overload', '오버로드', 'pipe', 90, _act_overload, None, 'floor'),
    ('ult_pipe', '궁극기 철파이프 마무리', 'pipe', 95, _act_ult, 300, 'floor'),
    ('ult_gauntlet', '궁극기 건틀릿 마무리', 'gauntlet', 95, _act_ult, 300, 'floor'),
    ('kill', '처치', 'pipe', 35, _act_kill, None, 'floor'),
    ('boss', '보스 착탄 (크래셔 포효 땅 강타)', 'pipe', 35, _act_boss, None, 'floor'),
]


def flash(s, out, only=None, quiet=False):
    import light
    found = {}
    for key, name, wid, gauge, act, dummy, spot in FLASHES:
        if only and key not in only:
            continue
        p = s.room('cell', weapon=wid, gauge=gauge)
        s.place(*SPOTS[spot][:2])
        s.run(20)
        s.set_gauge(gauge)
        if dummy:
            _dummy(s, dummy)
        s.run(2)
        import light
        seen = set(id(f) for f in light.flashes)
        act(s, p)
        want = (lambda f: f.color == (255, 200, 140)) if key == 'chain' else None   # 사슬: 갈고리 폭발이 아닌 땅 강타(기본 색)
        f = None
        limit = 600
        if key.startswith('ult'):                        # 궁극기: 마무리(가장 큰 번쩍임)를 찾는다
            best, frame, n = None, None, 0
            snaps = []
            while n < limit:
                g = _until_flash(s, limit - n, seen)
                seen.add(id(g)) if g is not None else None
                if g is None:
                    break
                n += 1
                if best is None or g.radius >= best.radius:
                    best = g
                    snaps = [s.pair()]
                    for _ in range(2):
                        s.step(1)
                        snaps.append(s.pair())
                    n += 2
            f = best
        else:
            f = _until_flash(s, limit, seen, want)
            if f is not None:
                snaps = [s.pair()]
                for _ in range(2):
                    s.step(1)
                    snaps.append(s.pair())
        if f is None:
            print('번쩍임 없음:', key, name)
            found[key] = None
            continue
        extra = _after_cover(s, f)
        if extra is not None:
            snaps.append(extra)
        found[key] = (f.radius, round(f.life, 3), f.color)
        sx, sy = s.screen_of(f.x, f.y)
        cells = []
        for i, (a, b) in enumerate(snaps):
            t = f' +{i}프레임' if i else ' 터지는 프레임'
            if i == 3:
                t = f' 화면을 덮던 연출이 걷힌 첫 프레임 (+{extra_n[0]}프레임)'
            cells += [label(crop_at(a, sx, sy, 960, 600, 0.6), f'{name} 전{t}'), label(crop_at(b, sx, sy, 960, 600, 0.6), f'후{t}')]
        grid(cells, 2).save(os.path.join(out, f'L2_flash_{key}.png'))
        if not quiet:
            print('저장', f'L2_flash_{key}.png', found[key])
    return found


def baked(s, out):
    cells = []
    for spot in ('floor', 'wall', 'plank'):
        s.room('cell', art='baked')
        s.place(*SPOTS[spot][:2])
        s.run(24)
        a, b = s.pair()
        fx, fy = s.foot()
        cells += [label(crop_at(a, fx, fy), f'구운 방 {SPOTS[spot][2]} 전'), label(crop_at(b, fx, fy), '후 (빛 지도 다음에 더함)')]
    s.room('cell', art='baked', gauge=95)
    s.place(*SPOTS['floor'][:2])
    s.run(20)
    _dummy(s, 260)
    _act_enh2('pipe')(s, s.p)
    if _until_flash(s, 300, set()) is not None:
        s.frames(2)                                      # 터지는 프레임은 임팩트 프레임(검은 화면)이라 두 프레임 뒤
        a, b = s.pair()
        fx, fy = s.foot()
        cells += [label(crop_at(a, fx, fy), '구운 방 강화 2단계 강타 전'), label(crop_at(b, fx, fy), '후 (번쩍임)')]
    else:
        print('구운 방: 번쩍임을 못 찾음')
    import config
    config.ROOM_ART = 'tiles'
    grid(cells, 2).save(os.path.join(out, 'L2_baked_room.png'))
    print('저장 L2_baked_room.png')


def _until_slam(s, limit=300):
    """새 quake-blast 시트(땅 강타)가 뜨는 프레임까지."""
    import game_world
    seen = set(id(o) for o in game_world.world[game_world.LAYER_EFFECT])
    for _ in range(limit):
        if any(getattr(o, 'name', '') == 'quake-blast' and id(o) not in seen for o in game_world.world[game_world.LAYER_EFFECT]):
            return True
        s.step(1)
    return False


def reduce(s, out):
    import light
    import options
    cells = []
    wait = 16
    for on in (False, True):
        options.reduce_flash = on
        s.room('cell', gauge=95)
        s.place(*SPOTS['floor'][:2])
        s.run(20)
        _dummy(s, 260)
        _act_enh2('pipe')(s, s.p)
        _until_slam(s)                                   # 땅 강타 시트가 뜬 프레임 (켬이면 번쩍임은 생기지 않는다)
        assert on or light.flashes, '번쩍임 줄이기 끔인데 번쩍임이 없다'
        assert not on or not light.flashes, '번쩍임 줄이기 켬인데 번쩍임이 있다'
        s.frames(2)
        _, b = s.pair()
        fx, fy = s.foot()
        cells.append(label(crop_at(b, fx, fy), f'번쩍임 줄이기 {"켬: 번쩍임 없음, 웅덩이만" if on else "끔: 강타 번쩍임"}'))
    options.reduce_flash = False
    grid(cells, 2).save(os.path.join(out, 'L2_reduce_flash.png'))
    print('저장 L2_reduce_flash.png')


def bright(s, out):
    """밝은 방: 공장·황금방에서 각성·강화3 웅덩이와 번쩍임이 하얗게 뜨지 않는지. 화면 평균 밝기와 255에 닿은 픽셀 비율도 적는다."""
    import numpy as np
    cells = []
    stats = []
    for key in ('factory', 'gold'):
        for v, k, tag in ((60, 0, '각성'), (95, 3, '강화 3')):
            s.room(THEMES[key])
            s.place(*SPOTS['floor'][:2])
            s.run(20)
            _zone(s, v, k)
            a, b = s.pair()
            fx, fy = s.foot()
            ca, cb = crop_at(a, fx, fy), crop_at(b, fx, fy)
            na, nb = np.asarray(ca).astype(int), np.asarray(cb).astype(int)
            sat = lambda n: float((n.max(axis=2) >= 250).mean())
            stats.append(f'{key} {tag}: 평균 밝기 {na.mean():.0f} -> {nb.mean():.0f}, 하얗게 닿은 칸 {sat(na) * 100:.1f}% -> {sat(nb) * 100:.1f}%')
            cells += [label(ca, f'{key} {tag} 전'), label(cb, f'{key} {tag} 후')]
        s.room(THEMES[key], gauge=95)
        s.place(*SPOTS['floor'][:2])
        s.run(20)
        _dummy(s, 260)
        _act_enh2('pipe')(s, s.p)
        if _until_flash(s, 300, set()) is not None:
            s.frames(2)
            a, b = s.pair()
            fx, fy = s.foot()
            cells += [label(crop_at(a, fx, fy), f'{key} 강타 번쩍임 전'), label(crop_at(b, fx, fy), f'{key} 강타 번쩍임 후')]
    grid(cells, 2).save(os.path.join(out, 'L2_bright_room.png'))
    print('저장 L2_bright_room.png')
    print('\n'.join(stats))


def perf(s, out):
    """한 장 그리는 시간 (play_mode.draw + 픽셀 읽기 없이 렌더러에 그리기만). 평균과 p95, ms."""
    import config
    import light
    import play_mode
    from pico2d import clear_canvas
    import pico2d.pico2d as p2
    import sdl2

    def measure(n=180, flashes=0):
        ts = []
        for i in range(n):
            if flashes and i % 10 == 0:
                light.clear()
                for k in range(flashes):
                    light.flash(s.p.x - 600 + k * 240, s.p.y + 80 + (k % 2) * 200, (400, 550, 700)[k % 3], (255, 160, 80), 0.25)
            s.step(1)
            clear_canvas()
            t0 = time.perf_counter()
            play_mode.draw()
            sdl2.SDL_RenderReadPixels(p2.renderer, sdl2.SDL_Rect(0, 0, 1, 1), sdl2.SDL_PIXELFORMAT_RGBA32, px, 4)   # GPU가 다 칠할 때까지 기다린다
            ts.append((time.perf_counter() - t0) * 1000)
        ts.sort()
        return sum(ts) / len(ts), ts[int(len(ts) * 0.95)]
    import ctypes
    px = (ctypes.c_ubyte * 4)()
    play_mode.update_canvas = lambda: None
    lines = []
    for theme in ('cell', 'foundry'):
        s.room(theme)
        s.place(*SPOTS['floor'][:2])
        s.run(20)
        measure(60)                                       # 데우기 (그림 불러오기·첫 그리기)
        config.DYN_LIGHT = False
        off = measure()
        config.DYN_LIGHT = True
        on = measure()
        many = measure(flashes=6)
        lines.append(f'{theme}: 빛 없음 평균 {off[0]:.2f}ms p95 {off[1]:.2f} / 웅덩이 평균 {on[0]:.2f} p95 {on[1]:.2f} / '
                     f'웅덩이+번쩍임 6개 평균 {many[0]:.2f} p95 {many[1]:.2f}')
    print('\n'.join(lines))
    with open(os.path.join(out, 'L2_perf.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', nargs='+')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int, default=None)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    s = L2(args.display or int(os.environ.get('HAZE_DISPLAY', '2')))
    jobs = {'raw': raw, 'pool': pool, 'zones': zones, 'wall': wall, 'flash': flash, 'baked': baked, 'reduce': reduce,
            'bright': bright, 'perf': perf}
    what = list(jobs) if 'all' in args.what else args.what
    for w in what:
        if w.startswith('flash:'):
            flash(s, args.out, only=w.split(':', 1)[1].split(','))
        else:
            jobs[w](s, args.out)
    s.close()


if __name__ == '__main__':
    main()
