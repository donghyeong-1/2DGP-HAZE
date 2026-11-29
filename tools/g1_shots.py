"""G1 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 사슬 궁극기(0.05초 간격)와 무기 교체 뒤 주인공 그림(무기 넷 x 동작)을 찍는다.
설정·저장 파일은 임시 폴더로 돌린다.

  python tools/g1_shots.py shoot <폴더> [--root <코드 폴더>]     # 프레임 저장 (--root: 전 코드를 풀어 둔 폴더, 기본은 이 저장소)
  python tools/g1_shots.py board <전 폴더> <후 폴더> [shots/review]
      -> G1_chain_ult_<n>.png (전·후 나란히, 한 줄이 같은 시각), G1_weapon_swap_<동작 묶음>.png (무기마다 전·후 두 줄)
  프레임 폴더는 저장소 밖(임시 폴더)에 둔다. 전 = `git archive HEAD src assets data`를 임시 폴더에 풀어 --root로.
"""
import ctypes
import inspect
import json
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(HERE, 'assets', 'fonts', 'Galmuri14.ttf')
WEAPONS = ('pipe', 'pistol', 'gauntlet', 'chain')
NAMES = {'pipe': '철파이프', 'pistol': '쌍권총', 'gauntlet': '건틀릿', 'chain': '사슬'}
ACTIONS = (('idle', '대기'), ('run', '달리기'), ('stop', '멈춤'), ('rise', '점프 상승'), ('fall', '낙하'), ('dash', '대시'),
           ('attack', '평타'), ('air', '공중 평타'), ('charge', '차징 누름'), ('ult', '궁극기 시전'))


def shoot(out, root):
    out = os.path.abspath(out)
    os.makedirs(out, exist_ok=True)
    sys.path.insert(0, os.path.join(root, 'src'))
    os.chdir(root)
    from PIL import Image
    import pico2d.pico2d as p2
    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, clear_canvas, close_canvas, open_canvas
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels

    import config
    import meta
    import options
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window(2)
    import camera
    import effects
    import game_framework
    import game_world
    import play_mode
    import stage as stage_mod
    import transition
    W, H = config.SCREEN_W, config.SCREEN_H
    buf = (ctypes.c_ubyte * (W * H * 4))()
    draw_src = inspect.getsource(play_mode.draw)

    def grab():
        clear_canvas()
        ns = dict(play_mode.__dict__)
        ns['update_canvas'] = lambda: None
        ns['clear_canvas'] = lambda: None
        exec(draw_src + '\ndraw()', ns)
        SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, buf, W * 4)
        return Image.frombuffer('RGBA', (W, H), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB')

    calm = [False]                                    # 무기 교체 장면: 방에 남은 적이 끼어들어 때리지 않게 매 프레임 걷는다

    def step(n=1):
        for _ in range(n):
            if calm[0]:
                for o in list(game_world.world[game_world.LAYER_ENEMY]):
                    game_world.remove_object(o)
            p.hp = p.max_hp
            effects.hit_stop_left = 0.0
            game_framework.frame_time = 1 / 60
            play_mode.update()

    random.seed(29)
    config.BOSS_INTRO = False
    play_mode.enter()
    p = play_mode.player
    st = stage_mod.next_stage(play_mode.stage)
    play_mode.stage, play_mode.room = st, st.room
    for o in game_world.world[game_world.LAYER_UI]:
        if hasattr(o, 'stage'):
            o.stage = st
    st.enter_room((5, 0), 'L')
    transition.reveal(0.0)

    def clean():
        """적·이펙트와 남은 연출(어두운 바탕, 임팩트 프레임, 느린 시간, 색 번짐)을 모두 걷는다 (앞 장면이 다음 장면에 번지지 않게)."""
        import postfx
        for o in list(game_world.world[game_world.LAYER_ENEMY]) + list(game_world.world[game_world.LAYER_EFFECT]):
            game_world.remove_object(o)
        for layer in (game_world.LAYER_TILES, game_world.LAYER_UI):
            for o in list(game_world.world[layer]):
                if type(o).__name__ in ('ExecDim', 'ImpactFrame'):
                    game_world.remove_object(o)
        effects.reset()
        postfx.clear()
        p.afterimages.clear()
        p.invuln_left = 0.0

    def reset(gauge, gaps, px=700.0):
        import enemy_kinds
        clean()
        random.seed(29)
        p.x = px
        p.vx = p.vy = 0.0
        p.face_dir = 1
        p.left = p.right = False
        p.attack_held = False
        step(20)
        p.gauge.value = float(gauge)
        p.gauge.zone = p.gauge._zone_of(float(gauge))
        foes = []
        for kind, gap in gaps:
            e = enemy_kinds.make(kind, p.x + gap, p.y, st.room, p)
            e.hp = e.max_hp = 2000
            e.stats = dict(e.stats, speed=0.0, sight=0)
            e.cooldown = 99.0
            game_world.add_object(e, game_world.LAYER_ENEMY)
            foes.append(e)
        p.weapon.cooldown = 0.0
        p.weapon.combo = 0
        step(8)
        camera.snap(p, st.room)
        p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
        return foes

    def ult_box():
        sx, sy = camera.to_screen(p.x, p.center[1])
        y = H - sy
        x0 = max(0, min(W - 1280, int(sx) - 640))
        y0 = max(0, min(H - 600, int(y) - 380))
        return (x0, y0, x0 + 1280, y0 + 600)

    index = {}

    # 1. 사슬 궁극기: 0.05초(3프레임) 간격
    p.give_weapon('chain')
    reset(90, [('slum', 260), ('guard', 430), ('hound', -300), ('slum', -470)], px=1000.0)
    for _ in range(3):
        p.request_enhance()
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    assert p.request_attack()
    box = ult_box()
    t = 0.0
    for i in range(32):
        step(3)
        t += 0.05
        u = getattr(p, 'active_ult', None)
        stage = getattr(u, 'stage', '') if u is not None else '끝'
        name = f'ult_{i:02d}.png'
        grab().crop(box).save(os.path.join(out, name))
        index.setdefault('ult', []).append([round(t, 2), stage, name])

    # 2. 무기 교체 뒤 동작마다 한 장 (주인공 둘레만)
    def body_box():
        sx, sy = camera.to_screen(p.x, p.y)
        y = H - sy
        return (int(sx) - 150, int(y) - 250, int(sx) + 150, int(y) + 30)

    def snap(wid, key):
        name = f'swap_{wid}_{key}.png'
        grab().crop(body_box()).save(os.path.join(out, name))
        frame = list(p._body_frame())
        index.setdefault('swap', {}).setdefault(wid, {})[key] = [name, frame]

    calm[0] = True
    for wid in WEAPONS:                               # 칸 둘: 철파이프 + 다른 무기. Q(swap_weapon)로 바꿔 든다
        p.set_loadout('pipe', 'pistol' if wid == 'pipe' else wid)
        p.swap_weapon(0)
        if wid != 'pipe':
            p.swap_weapon(1)
        assert p.weapon.weapon_id == wid, (wid, p.weapon.weapon_id)
        reset(40, [], px=900.0)
        step(30)
        snap(wid, 'idle')
        p.right = True
        step(24)
        snap(wid, 'run')
        p.right = False
        step(3)
        snap(wid, 'stop')
        reset(40, [], px=900.0)
        p.request_jump()
        step(6)
        snap(wid, 'rise')
        for _ in range(60):
            step(1)
            if p.vy < -200:
                break
        snap(wid, 'fall')
        reset(40, [], px=700.0)
        p.request_dash()
        step(3)
        snap(wid, 'dash')
        reset(40, [], px=900.0)
        step(10)
        p.request_attack()
        step(4)
        snap(wid, 'attack')
        reset(40, [], px=900.0)
        p.request_jump()
        step(8)
        p.request_attack()
        step(4)
        snap(wid, 'air')
        reset(40, [], px=900.0)
        p.attack_held = True
        p.request_attack()
        step(int((config.CHARGE_DELAY + config.CHARGE_TIME) * 60 * 0.6))
        snap(wid, 'charge')
        p.attack_held = False
        step(40)
        calm[0] = False
        reset(90, [('slum', 300)], px=900.0)
        for _ in range(3):
            p.request_enhance()
        p.request_attack()
        step(4)
        snap(wid, 'ult')
        for _ in range(240):
            step(1)
            if getattr(p, 'active_ult', None) is None:
                break
        step(90)                                      # 마무리 연출이 다 스러지게
        calm[0] = True

    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    close_canvas()
    print('저장', out)


def board(before, after, out):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True)
    font = ImageFont.truetype(FONT, 20)
    big = ImageFont.truetype(FONT, 34)
    ib = json.load(open(os.path.join(before, 'index.json'), encoding='utf-8'))
    ia = json.load(open(os.path.join(after, 'index.json'), encoding='utf-8'))

    # 사슬 궁극기: 한 판에 8줄씩, 왼쪽 전·오른쪽 후, 원래 크기의 절반
    rows = list(zip(ib['ult'], ia['ult']))
    scale = 0.5
    for part in range(0, len(rows), 8):
        chunk = rows[part:part + 8]
        tiles = []
        for (tb, sb, nb), (ta, sa, na) in chunk:
            pair = []
            for folder, t, stage, name in ((before, tb, sb, nb), (after, ta, sa, na)):
                img = Image.open(os.path.join(folder, name))
                tile = img.resize((int(img.width * scale), int(img.height * scale)), Image.NEAREST)
                d = ImageDraw.Draw(tile)
                text = f'{t:.2f}s {stage}'
                d.rectangle((0, 0, 14 + 12 * len(text), 30), fill=(0, 0, 0))
                d.text((6, 4), text, fill=(255, 255, 255), font=font)
                pair.append(tile)
            tiles.append(pair)
        tw, th = tiles[0][0].size
        head = 50
        img = Image.new('RGB', (tw * 2 + 8, head + th * len(tiles) + 4 * (len(tiles) - 1)), (40, 40, 40))
        d = ImageDraw.Draw(img)
        d.text((10, 8), '전 (bcf068a)', fill=(255, 220, 120), font=big)
        d.text((tw + 18, 8), '후 (G1: 다 감기면 블러)', fill=(140, 255, 200), font=big)
        for i, (a, b) in enumerate(tiles):
            y = head + i * (th + 4)
            img.paste(a, (0, y))
            img.paste(b, (tw + 8, y))
        path = os.path.join(out, f'G1_chain_ult_{part // 8 + 1}.png')
        img.save(path)
        print('저장', path)

    # 무기 교체: 동작 다섯씩 두 판. 무기마다 전·후 두 줄, 원래 크기(도트 2px 그대로)
    for half, acts in (('a', ACTIONS[:5]), ('b', ACTIONS[5:])):
        cw, ch, label_w, head = 300, 280, 150, 44
        rows_n = len(WEAPONS) * 2
        img = Image.new('RGB', (label_w + cw * len(acts), head + (ch + 24) * rows_n), (40, 40, 40))
        d = ImageDraw.Draw(img)
        for j, (_k, title) in enumerate(acts):
            d.text((label_w + j * cw + 8, 10), title, fill=(255, 255, 255), font=big)
        for i, wid in enumerate(WEAPONS):
            for r, (folder, idx, tag, color) in enumerate(((before, ib, '전', (255, 220, 120)),
                                                          (after, ia, '후', (140, 255, 200)))):
                y = head + (i * 2 + r) * (ch + 24)
                d.text((8, y + 100), f'{NAMES[wid]}\n{tag}', fill=color, font=big)
                for j, (k, _title) in enumerate(acts):
                    name, frame = idx['swap'][wid][k]
                    img.paste(Image.open(os.path.join(folder, name)), (label_w + j * cw, y))
                    d.text((label_w + j * cw + 4, y + ch + 2), f'{frame[0]} {frame[1]}', fill=color, font=font)
        path = os.path.join(out, f'G1_weapon_swap_{half}.png')
        img.save(path)
        print('저장', path)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'board':
        board(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, 'shots', 'review'))
    else:
        root = HERE
        if '--root' in sys.argv:
            root = os.path.abspath(sys.argv[sys.argv.index('--root') + 1])
        shoot(sys.argv[2], root)
