"""M2 (2026-12-10) 구운 방 전부를 실제 창(모니터 2, HAZE_DISPLAY)에서 실제 그리기 코드로 찍고, 방 옮김·전투 프레임 시간을 잰다.
설정·저장 파일은 임시 폴더로 돌린다. 같은 시드·같은 프레임 수라 art만 바꿔 찍으면 같은 순간이다.

  python tools/m2_shots.py rooms <출력 폴더> [baked|tiles] [템플릿 ...]   방마다 싸우는 순간 <템플릿>.png (큰 방은 카메라 셋 _p0~_p2)
                                                                           + timing.json (방 옮김 ms, 전투 프레임 ms)
  python tools/m2_shots.py sheet <폴더> <출력 앞이름> [템플릿 ...]        여섯 장씩 이름을 붙인 판 (<앞이름>_<n>.png)
  python tools/m2_shots.py pair <전 폴더> <후 폴더> <템플릿> <출력.png>     전·후 전체 화면을 위아래로
  python tools/m2_shots.py crops <폴더> <출력 앞이름> <템플릿:부분:x0,y0,x1,y1> ...   원래 크기로 자른 부분 (<앞이름>_<부분>.png)
"""
import ctypes
import json
import os
import random
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 1920, 1080


def _font(size):
    for f in (r'C:\Windows\Fonts\malgun.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def _label(im, text, size=28):
    d = ImageDraw.Draw(im)
    f = _font(size)
    w = d.textlength(text, font=f)
    d.rectangle((0, 0, w + 16, size + 12), fill=(0, 0, 0))
    d.text((8, 4), text, fill=(255, 230, 120), font=f)
    return im


def rooms(out, art='baked', templates=None):
    os.makedirs(out, exist_ok=True)
    import pico2d.pico2d as p2
    import sdl2
    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, close_canvas, open_canvas

    import config
    import meta
    import options
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
    art, _, bg = art.partition(':')                  # 'baked:old' 처럼 구운 방 뒤 배경(config.ROOM_ART_BG)을 고른다
    config.ROOM_ART = art
    theme = os.environ.get('M2_THEME', 'cell')      # M3: 다른 테마는 M2_THEME=<테마> (그 테마를 켜기 전에도 구운 그림으로 찍는다)
    zone = {'cell': 'stage1', 'foundry': 'stage2', 'haze': 'stage3'}.get(theme, 'stage1')
    if theme not in config.ROOM_ART_THEMES:
        config.ROOM_ART_THEMES = tuple(config.ROOM_ART_THEMES) + (theme,)
    if bg:
        config.ROOM_ART_BG = bg
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window(2)
    import bake_room
    import balance_sim
    import boss_intro
    import camera
    import effects
    import game_framework
    import game_world
    import play_mode
    import stage as S
    import transition
    import zone_card
    play_mode.update_canvas = lambda: None
    config.BOSS_INTRO = False
    buf = (ctypes.c_ubyte * (W * H * 4))()
    if not templates:
        templates = [t for (t, th) in bake_room.baked_list(theme)]

    def grab(name):
        play_mode.draw()
        sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, W * 4)
        Image.frombuffer('RGBA', (W, H), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(os.path.join(out, f'{name}.png'))
        p2.update_canvas()

    def run(n, bot=None, state=None):
        p = play_mode.player
        for _ in range(n):
            zone_card.freezing = False
            for o in list(game_world.world[game_world.LAYER_UI]):
                if isinstance(o, zone_card.ZoneCard):
                    game_world.remove_object(o)
            if bot:
                balance_sim.bot_step(p, bot, 'pipe', state)
            p.hp = max(p.hp, p.max_hp * 0.6)
            game_framework.frame_time = 1 / 60
            play_mode.update()
        transition.reveal(0.0)
        transition.tick(5.0)

    timing = {}
    for i, tpl in enumerate(templates):
        random.seed(100 + i)
        boss_intro.reset_all()
        effects.reset()
        game_framework.stack[:] = [play_mode]
        play_mode.enter()
        play_mode._test_jump(zone)
        st = play_mode.stage
        coord = next((c for c in sorted(st.layout) if st.templates[c] == tpl), None)
        if coord is None:                              # 이번 판에 없으면 문이 맞는 전투방 자리에 놓는다
            ex = S.template_exits(tpl)
            coord = next(c for c in sorted(st.layout) if st.type_of(c) == 'combat' and st.links_of(c) <= ex)
            st.layout[coord]['template'] = tpl
            st.templates[coord] = tpl
        st.layout[coord].pop('high_haze', None)
        st.layout[coord].pop('theme', None)
        if theme not in ('cell', 'foundry', 'haze'):
            st.layout[coord]['theme'] = theme
        links = st.links_of(coord)
        side = 'L' if 'L' in links else sorted(links)[0]
        if os.environ.get('M2_PRELOAD'):               # M2-fix: 이웃 방에 먼저 들어가 몇 프레임 지낸 뒤(미리 읽기가 도는 동안) 이 방으로 온다
            import room as room_mod
            st.enter_room(st.neighbour(coord, side), S.OPPOSITE[side])
            play_mode.room = st.room
            for _ in range(12):
                st.update(1 / 60)
            timing.setdefault('_preload_left', {})[tpl] = len(room_mod._preload)
        t0 = time.perf_counter()
        st.enter_room(coord, side)
        play_mode.room = st.room
        camera.snap(play_mode.player, st.room)
        play_mode.draw()
        t_enter = (time.perf_counter() - t0) * 1000
        play_mode.player.set_loadout('pipe', 'pistol')
        state = {}
        run(40, bot='dodge', state=state)
        t1 = time.perf_counter()
        frames = 90
        for _ in range(frames):                        # 전투 프레임: 갱신 + 그리기
            run(1, bot='dodge', state=state)
            play_mode.draw()
        t_frame = (time.perf_counter() - t1) * 1000 / frames
        grab(tpl)
        r = st.room
        timing[tpl] = {'enter_ms': round(t_enter, 1), 'frame_ms': round(t_frame, 2), 'baked': r.baked is not None, 'size': [r.cols, r.nrows]}
        if r.cols > config.ROOM_COLS or r.nrows > config.ROOM_ROWS:   # 큰 방: 카메라 셋 (왼쪽 아래 -> 가운데 -> 오른쪽 위)
            p = play_mode.player
            for k, (fx, fy) in enumerate(((0.12, 0.15), (0.5, 0.5), (0.88, 0.85))):
                for o in list(game_world.world[game_world.LAYER_ENEMY]):
                    game_world.remove_object(o)
                p.x, p.y, p.vx, p.vy = fx * r.width, max(fy * r.height, config.TILE * 3), 0, 0
                camera.snap(p, r)
                run(2)
                camera.snap(p, r)
                grab(f'{tpl}_p{k}')
        print(tpl, timing[tpl], flush=True)
    with open(os.path.join(out, 'timing.json'), 'w', encoding='utf-8') as f:
        json.dump(timing, f, indent=1)
    close_canvas()


def sheet(src, prefix, templates=None):
    """여섯 장씩: 2열 x 3행, 한 칸은 원래 화면의 절반 (960x540, 최근접)."""
    names = templates or sorted(f[:-4] for f in os.listdir(src) if f.endswith('.png') and '_p' not in f[-7:])
    for k in range(0, len(names), 6):
        part = names[k:k + 6]
        out = Image.new('RGB', (2 * 960 + 8, 3 * 540 + 16), (12, 12, 12))
        for j, n in enumerate(part):
            im = Image.open(os.path.join(src, n + '.png')).convert('RGB').resize((960, 540), Image.NEAREST)
            _label(im, n, 24)
            out.paste(im, ((j % 2) * 968, (j // 2) * 548))
        out.save(f'{prefix}_{k // 6 + 1}.png')
        print('saved', f'{prefix}_{k // 6 + 1}.png')


def pair(before, after, tpl, out, names=('BEFORE', 'AFTER')):
    a = _label(Image.open(os.path.join(before, tpl + '.png')).convert('RGB'), f'{names[0]} {tpl}')
    b = _label(Image.open(os.path.join(after, tpl + '.png')).convert('RGB'), f'{names[1]} {tpl}')
    im = Image.new('RGB', (W, 2 * H + 12), (12, 12, 12))
    im.paste(a, (0, 0))
    im.paste(b, (0, H + 12))
    im.save(out)


def crops(src, prefix, specs, before=None):
    """원래 크기로 자른다. before 폴더를 주면 전·후를 나란히."""
    for spec in specs:
        tpl, part, box = spec.split(':')
        box = tuple(int(v) for v in box.split(','))
        b = _label(Image.open(os.path.join(src, tpl + '.png')).convert('RGB').crop(box), f'AFTER {tpl} {part}', 18)
        if before:
            a = _label(Image.open(os.path.join(before, tpl + '.png')).convert('RGB').crop(box), f'BEFORE {tpl} {part}', 18)
            im = Image.new('RGB', (a.width * 2 + 8, a.height), (12, 12, 12))
            im.paste(a, (0, 0))
            im.paste(b, (a.width + 8, 0))
        else:
            im = b
        im.save(f'{prefix}_{part}.png')


if __name__ == '__main__':
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == 'rooms':
        rooms(rest[0], rest[1] if len(rest) > 1 else 'baked', rest[2:])
    elif cmd == 'sheet':
        sheet(rest[0], rest[1], rest[2:])
    elif cmd == 'pair':
        pair(*rest[:4])
    elif cmd == 'crops':
        before = None
        if rest[0] == '--before':
            before, rest = rest[1], rest[2:]
        crops(rest[0], rest[1], rest[2:], before)
    else:
        raise SystemExit(__doc__)
