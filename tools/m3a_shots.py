"""M3a (2026-12-10) 공장(foundry)·황금방(gold)·정비방(shop)·보스방(boss) 테마의 방을 실제 창(모니터 2, HAZE_DISPLAY)에서 찍는다.
m2_shots.py(구역 1 전용)와 같은 방식이고, 테마에 맞는 구역으로 뛰어 그 테마로 방을 연다. 설정·저장 파일은 임시 폴더로 돌린다.

  python tools/m3a_shots.py rooms <출력 폴더> <테마> [baked|tiles] [템플릿 ...]   방마다 싸우는 순간 <템플릿>.png (+ 큰 방 카메라 셋) + timing.json
      테마 foundry: 구역 2의 전투방 자리에 템플릿을 놓는다. gold·shop: 구역 1의 그 종류 방. boss: 구역 2(크래셔)와 구역 3(아크) 보스방
      (boss는 템플릿 대신 boss_arena_s2, boss_arena_s3로 저장. 환경변수 M3_ORIGIN=1이면 구역 3에서 N-00 결전 원경까지)
  python tools/m3a_shots.py devices <출력 폴더> <테마> [baked|tiles]   구역 장치(증기 분출구)가 놓인 방을 장치 둘레로 찍는다
  python tools/m3a_shots.py board <출력.png> [--before <예전 폴더>] '<폴더>|<그림>|x0,y0,x1,y1|<이름>' ...   원래 크기 조각 모음 (전·후 나란히)
판·전후는 m2_shots.py의 sheet·pair를 그대로 쓴다.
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
from PIL import Image  # noqa: E402

W, H = 1920, 1080
STAGE = {'foundry': 'stage2', 'gold': 'stage1', 'shop': 'stage1', 'boss': 'stage2'}


class _Game:
    """창을 열고 게임 모듈을 준비한다 (m2_shots.rooms와 같은 준비)."""

    def __init__(self, art, theme):
        import pico2d.pico2d as p2
        from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas

        import config
        import meta
        import options
        meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
        meta.reset()
        options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
        art, _, bg = art.partition(':')
        config.ROOM_ART = art
        if theme not in config.ROOM_ART_THEMES:          # 아직 켜지 않은 테마도 구운 그림으로 본다 (config는 그대로)
            config.ROOM_ART_THEMES = tuple(config.ROOM_ART_THEMES) + (theme,)
        if bg:
            config.ROOM_ART_BG = bg
        SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
        open_canvas(config.SCREEN_W, config.SCREEN_H)
        from window_place import place_window
        place_window(2)
        import play_mode
        play_mode.update_canvas = lambda: None
        config.BOSS_INTRO = False
        self.p2, self.config, self.play_mode = p2, config, play_mode
        self.buf = (ctypes.c_ubyte * (W * H * 4))()

    def grab(self, path):
        import sdl2
        self.play_mode.draw()
        sdl2.SDL_RenderReadPixels(self.p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, self.buf, W * 4)
        Image.frombuffer('RGBA', (W, H), bytes(self.buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(path)
        self.p2.update_canvas()

    def run(self, n, bot=None, state=None):
        import balance_sim
        import game_framework
        import game_world
        import transition
        import zone_card
        p = self.play_mode.player
        for _ in range(n):
            zone_card.freezing = False
            for o in list(game_world.world[game_world.LAYER_UI]):
                if isinstance(o, zone_card.ZoneCard):
                    game_world.remove_object(o)
            if bot:
                balance_sim.bot_step(p, bot, 'pipe', state)
            p.hp = max(p.hp, p.max_hp * 0.6)
            game_framework.frame_time = 1 / 60
            self.play_mode.update()
        transition.reveal(0.0)
        transition.tick(5.0)

    def start(self, stage_key, seed):
        import boss_intro
        import effects
        import game_framework
        random.seed(seed)
        boss_intro.reset_all()
        effects.reset()
        game_framework.stack[:] = [self.play_mode]
        self.play_mode.enter()
        self.play_mode._test_jump(stage_key)
        return self.play_mode.stage

    def enter(self, st, coord):
        import camera
        import stage as S
        links = st.links_of(coord)
        side = 'L' if 'L' in links else (sorted(links)[0] if links else None)
        t0 = time.perf_counter()
        st.enter_room(coord, side)
        self.play_mode.room = st.room
        camera.snap(self.play_mode.player, st.room)
        self.play_mode.draw()
        void = S                                         # noqa: F841 (stage 모듈을 미리 읽어 둔다)
        return (time.perf_counter() - t0) * 1000

    def close(self):
        from pico2d import close_canvas
        close_canvas()


def _find(g, theme, tpl, i):
    """테마의 방을 연 판과 자리. gold·shop·boss는 그 종류 방이 있는 판을 시드를 바꿔 찾는다."""
    import stage as S
    if theme in ('gold', 'shop'):
        for k in range(40):
            st = g.start(STAGE[theme], 300 + k)
            coord = next((c for c in sorted(st.layout) if st.type_of(c) == theme), None)
            if coord is not None:
                return st, coord
        raise SystemExit(f'{theme} 방이 있는 판을 못 찾았다')
    for k in range(20):                               # 그 템플릿 방이 있는 판(시작방·이벤트방 포함), 없으면 문이 맞는 전투방 자리
        st = g.start(STAGE[theme], 100 + i + 1000 * k)
        coord = next((c for c in sorted(st.layout) if st.template_of(c) == tpl and st.type_of(c) not in ('gold', 'shop', 'boss', 'rift')), None)
        if coord is None:
            ex = S.template_exits(tpl)
            coord = next((c for c in sorted(st.layout) if st.type_of(c) == 'combat' and st.links_of(c) <= ex), None)
            if coord is None:
                continue
            st.layout[coord]['template'] = tpl
            st.templates[coord] = tpl
        break
    else:
        raise SystemExit(f'{tpl} 자리를 못 찾았다')
    st.layout[coord].pop('high_haze', None)
    st.layout[coord]['theme'] = theme
    return st, coord


def _fight(g, name, out, timing, t_enter):
    import camera
    import game_world
    st = g.play_mode.stage
    g.play_mode.player.set_loadout('pipe', 'pistol')
    state = {}
    g.run(40, bot='dodge', state=state)
    t1 = time.perf_counter()
    frames = 90
    for _ in range(frames):
        g.run(1, bot='dodge', state=state)
        g.play_mode.draw()
    t_frame = (time.perf_counter() - t1) * 1000 / frames
    g.grab(os.path.join(out, f'{name}.png'))
    r = st.room
    timing[name] = {'enter_ms': round(t_enter, 1), 'frame_ms': round(t_frame, 2), 'baked': r.baked is not None,
                    'theme': r.theme, 'size': [r.cols, r.nrows]}
    if r.cols > g.config.ROOM_COLS or r.nrows > g.config.ROOM_ROWS:
        p = g.play_mode.player
        for k, (fx, fy) in enumerate(((0.12, 0.15), (0.5, 0.5), (0.88, 0.85))):
            for o in list(game_world.world[game_world.LAYER_ENEMY]):
                game_world.remove_object(o)
            p.x, p.y, p.vx, p.vy = fx * r.width, max(fy * r.height, g.config.TILE * 3), 0, 0
            camera.snap(p, r)
            g.run(2)
            camera.snap(p, r)
            g.grab(os.path.join(out, f'{name}_p{k}.png'))
    print(name, timing[name], flush=True)


def rooms(out, theme, art='baked', templates=None):
    os.makedirs(out, exist_ok=True)
    import bake_room
    g = _Game(art, theme)
    timing = {}
    if theme == 'boss':
        stages = ['stage2', 'stage3']
        for i, sk in enumerate(stages):
            st = g.start(sk, 500 + i)
            import stage as S
            coord = S.boss_room(st)
            t = g.enter(st, coord)
            name = f'boss_arena_s{sk[-1]}'
            if os.environ.get('M3_ORIGIN') and sk == 'stage3':
                st.room.set_far('backgrounds/far_origin_core.png')
                st.room.far_mix = 1.0
            _fight(g, name, out, timing, t)
    else:
        if not templates:
            templates = sorted({t for (t, th) in bake_room.combos(theme)})
        for i, tpl in enumerate(templates):
            st, coord = _find(g, theme, tpl, i)
            t = g.enter(st, coord)
            _fight(g, tpl, out, timing, t)
    with open(os.path.join(out, 'timing.json'), 'w', encoding='utf-8') as f:
        json.dump(timing, f, indent=1)
    g.close()


def devices(out, theme, art='baked', count=4):
    """구역 장치가 놓인 방을 장치 둘레(카메라를 장치에 맞춤)로 찍는다."""
    os.makedirs(out, exist_ok=True)
    import camera
    import devices as D
    g = _Game(art, theme)
    n = 0
    for k in range(30):
        if n >= count:
            break
        st = g.start(STAGE[theme], 700 + k)
        for coord in sorted(st.layout):
            if st.type_of(coord) != 'combat' or n >= count:
                continue
            st.layout[coord]['theme'] = theme
            st.layout[coord].pop('high_haze', None)
            g.enter(st, coord)
            import game_world
            devs = [d for d in game_world.world[game_world.LAYER_TILES] if isinstance(d, (D.Vent, D.Crate, D.Laser))]
            if not devs:
                continue
            p = g.play_mode.player
            d = devs[0]
            p.x, p.y = d.x + 120, d.y + 10
            camera.snap(p, st.room)
            g.run(50)
            g.grab(os.path.join(out, f'dev_{n}_{st.template_of(coord)}.png'))
            print('device', n, st.template_of(coord), flush=True)
            n += 1
            break
    g.close()


def board(out, specs, before=None, cols=2):
    """원래 크기 조각을 한 장에: 스펙 '<폴더>|<그림>|<x0,y0,x1,y1>|<이름>'. before 폴더를 주면 그 줄의 왼쪽에 같은 자리를 (예전 타일)."""
    from PIL import Image, ImageDraw
    tiles = []
    for spec in specs:
        src, name, box, label = spec.split('|')
        box = tuple(int(v) for v in box.split(','))
        row = []
        for tag, folder in ([('BEFORE', before)] if before else []) + [('AFTER', src)]:
            im = Image.open(os.path.join(folder, name + '.png')).convert('RGB').crop(box)
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 8 * len(label) + 80, 20), fill=(0, 0, 0))
            d.text((4, 4), f'{tag} {label}', fill=(255, 220, 120))
            row.append(im)
        w = sum(i.width for i in row) + 8 * (len(row) - 1)
        im = Image.new('RGB', (w, row[0].height), (12, 12, 12))
        x = 0
        for i in row:
            im.paste(i, (x, 0)); x += i.width + 8
        tiles.append(im)
    cols = 1 if before else cols
    rows = [tiles[k:k + cols] for k in range(0, len(tiles), cols)]
    W = max(sum(t.width for t in r) + 8 * (len(r) - 1) for r in rows)
    H = sum(max(t.height for t in r) for r in rows) + 8 * (len(rows) - 1)
    sheet = Image.new('RGB', (W, H), (12, 12, 12))
    y = 0
    for r in rows:
        x = 0
        for t in r:
            sheet.paste(t, (x, y)); x += t.width + 8
        y += max(t.height for t in r) + 8
    sheet.save(out)
    print('saved', out, sheet.size)


if __name__ == '__main__':
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == 'rooms':
        rooms(rest[0], rest[1], rest[2] if len(rest) > 2 else 'baked', rest[3:])
    elif cmd == 'devices':
        devices(rest[0], rest[1], rest[2] if len(rest) > 2 else 'baked')
    elif cmd == 'board':
        before = None
        if rest[1] == '--before':
            before, rest = rest[2], [rest[0]] + rest[3:]
        board(rest[0], rest[1:], before)
    else:
        raise SystemExit(__doc__)
