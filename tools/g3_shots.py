"""G3 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 네 무기를 Q로 바꿔 들고 동작마다 주인공 둘레를 찍는다.
무기별 동작 그림(PixelLab, docs/opus/TASKS.md G3)이 동작 그림은 같고 무기만 다른지, 공격 자세와 이어지는지 본다.
설정·저장 파일은 임시 폴더로 돌린다. tools/g1_shots.py의 창·방 준비를 그대로 쓴다.

  python tools/g3_shots.py shoot <폴더> [--root <코드 폴더>]     # 전 = `git archive <커밋> src assets data`를 임시 폴더에 풀어 --root로
  python tools/g3_shots.py board <전 폴더> <후 폴더> [shots/review] [--tag 전이름]
      -> G3_weapon_art_<묶음>.png (동작마다 한 칸, 무기마다 전·후 두 줄, 원래 크기)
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
GROUPS = (('a', (('idle1', '대기 1'), ('idle2', '대기 2'), ('idle3', '대기 3'), ('attack', '평타(비교)'))),
          ('b', (('run1', '달리기 1'), ('run2', '달리기 2'), ('run3', '달리기 3'), ('stop', '멈춤'))),
          ('c', (('rise', '점프 상승'), ('top', '정점'), ('fall', '낙하'), ('dash', '대시'))),
          ('d', (('hurt1', '피격 1'), ('hurt2', '피격 2'), ('death1', '죽음 1'), ('death2', '죽음 2'), ('death3', '죽음 3'))))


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

    def body_box():
        sx, sy = camera.to_screen(p.x, p.y)
        y = H - sy
        return (int(sx) - 150, int(y) - 250, int(sx) + 150, int(y) + 30)

    def snap(wid, key):
        name = f'{wid}_{key}.png'
        grab().crop(body_box()).save(os.path.join(out, name))
        index.setdefault(wid, {})[key] = [name, list(p._body_frame())]

    calm[0] = True
    for wid in WEAPONS:                               # 칸 둘: 철파이프 + 다른 무기. Q(swap_weapon)로 바꿔 든다
        p.set_loadout('pipe', 'pistol' if wid == 'pipe' else wid)
        p.swap_weapon(0)
        if wid != 'pipe':
            p.swap_weapon(1)
        assert p.weapon.weapon_id == wid, (wid, p.weapon.weapon_id)
        reset(40, [], px=900.0)
        step(30)
        for k in ('idle1', 'idle2', 'idle3'):         # 숨쉬기: 0.25초 한 장, 세 장을 건너뛰며
            snap(wid, k)
            step(int(config.IDLE_FRAME_TIME * 60 * 2.5))
        p.right = True
        step(24)
        for k in ('run1', 'run2', 'run3'):
            snap(wid, k)
            step(5)
        p.right = False
        step(3)
        snap(wid, 'stop')
        reset(40, [], px=900.0)
        p.request_jump()
        step(5)
        snap(wid, 'rise')
        for _ in range(60):
            step(1)
            if p.vy < 60:
                break
        snap(wid, 'top')
        for _ in range(90):                           # 낙하 그림(점프 4번)이 나올 때까지
            step(1)
            if p._pose_frame() == ('n09_jump', 4):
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
        p.invuln_left = 0.0
        p.take_hit(1, 0, None)
        step(2)
        snap(wid, 'hurt1')
        step(int(config.HIT_STUN * 60 * 0.55))
        p.invuln_left = 0.0                           # 피격 무적 깜빡임에 걸려 몸이 안 그려지지 않게 (촬영만)
        snap(wid, 'hurt2')
        reset(40, [], px=900.0)
        step(int(config.HIT_STUN * 60) + 40)
        p.die()
        for k, t in (('death1', 0.08), ('death2', 0.3), ('death3', 0.8)):
            while p.dead_time < t:
                step(1)
            snap(wid, k)
        p.hp = p.max_hp                                # 다시 세워 다음 무기로 (사망 화면으로 넘어가기 전)
        p.to_FALL()
        step(40)

    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    close_canvas()
    print('저장', out)


def board(before, after, out, tag='전'):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True)
    font = ImageFont.truetype(FONT, 20)
    big = ImageFont.truetype(FONT, 34)
    ib = json.load(open(os.path.join(before, 'index.json'), encoding='utf-8'))
    ia = json.load(open(os.path.join(after, 'index.json'), encoding='utf-8'))
    for half, acts in GROUPS:
        cw, ch, label_w, head = 300, 280, 150, 44
        rows_n = len(WEAPONS) * 2
        img = Image.new('RGB', (label_w + cw * len(acts), head + (ch + 24) * rows_n), (40, 40, 40))
        d = ImageDraw.Draw(img)
        for j, (_k, title) in enumerate(acts):
            d.text((label_w + j * cw + 8, 10), title, fill=(255, 255, 255), font=big)
        for i, wid in enumerate(WEAPONS):
            for r, (folder, idx, label, color) in enumerate(((before, ib, tag, (255, 220, 120)),
                                                            (after, ia, '후', (140, 255, 200)))):
                y = head + (i * 2 + r) * (ch + 24)
                d.text((8, y + 100), NAMES[wid] + '\n' + label, fill=color, font=big)
                for j, (k, _title) in enumerate(acts):
                    name, frame = idx[wid][k]
                    img.paste(Image.open(os.path.join(folder, name)), (label_w + j * cw, y))
                    d.text((label_w + j * cw + 4, y + ch + 2), f'{frame[0]} {frame[1]}', fill=color, font=font)
        path = os.path.join(out, f'G3_weapon_art_{half}.png')
        img.save(path)
        print('저장', path)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'board':
        tag = sys.argv[sys.argv.index('--tag') + 1] if '--tag' in sys.argv else '전'
        args = [a for a in sys.argv[2:] if a not in ('--tag', tag)]
        board(args[0], args[1], args[2] if len(args) > 2 else os.path.join(HERE, 'shots', 'review'), tag)
    else:
        root = HERE
        if '--root' in sys.argv:
            root = os.path.abspath(sys.argv[sys.argv.index('--root') + 1])
        shoot(sys.argv[2], root)
