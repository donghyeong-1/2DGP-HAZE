"""Y2 사슬 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 사슬의 평타 1·2·3타, 궁극기, 찍기(공중 차징), 대시 3타(표식 처형)를
연속 프레임으로 찍는다. 설정·저장 파일은 임시 폴더로 돌린다.

  python tools/y2_chain_shots.py shoot <폴더>                 # 지금 코드로 프레임 저장 (장면마다 PNG 여러 장 + index.json)
  python tools/y2_chain_shots.py board <전 폴더> <후 폴더> [shots/review]   # 전·후 나란히 붙인 비교판 Y2_chain_<장면>.png
  프레임 폴더는 저장소 밖(임시 폴더)에 둔다. 전 = main 5f8155d를 체크아웃한 상태에서 shoot.

장면: 1_combo(1타 -> 2타 -> 3타), 2_ult(궁극기), 3_plunge(찍기), 4_dash3(대시 3타 처형).
프레임 간격은 0.05초(3 프레임 @60Hz). 칸 왼쪽 위에 시간(초)을 적는다.
"""
import ctypes
import inspect
import json
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

SCENES = ('1_combo', '2_ult', '3_plunge', '4_dash3')
FONT = os.path.join(ROOT, 'assets', 'fonts', 'Galmuri14.ttf')


def shoot(out):
    os.makedirs(out, exist_ok=True)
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

    def step(n=1):
        for _ in range(n):
            p.hp = p.max_hp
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
    p.give_weapon('chain')

    def reset(gauge, gaps, px=700.0):
        import enemy_kinds
        for o in list(game_world.world[game_world.LAYER_ENEMY]) + list(game_world.world[game_world.LAYER_EFFECT]):
            game_world.remove_object(o)
        random.seed(29)
        p.x = px
        p.vx = p.vy = 0.0
        p.face_dir = 1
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

    def crop_box():
        sx, sy = camera.to_screen(p.x, p.center[1])
        y = H - sy
        x0 = max(0, min(W - 1280, int(sx) - 640))
        y0 = max(0, min(H - 600, int(y) - 380))
        return (x0, y0, x0 + 1280, y0 + 600)

    index = {}

    def film(scene, label, count, every, t0, box=None):
        box = box or crop_box()
        t = t0
        for _ in range(count):
            step(every)
            effects.hit_stop_left = 0.0
            t += every / 60
            n = len(index.setdefault(scene, []))
            name = f'{scene}_{n:02d}.png'
            grab().crop(box).save(os.path.join(out, name))
            index[scene].append([round(t, 3), label, name])
        return t

    # 1. 평타 1·2·3타 (앞 적 둘, 뒤 하나, 조준선 위 45도에 하나)
    reset(35, [('slum', 230), ('guard', 340), ('hound', -210)])
    t = 0.0
    for hit, count in (('1타', 6), ('2타', 7), ('3타', 12)):
        while not p.weapon.ready:
            step(1)
            t += 1 / 60
        p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
        assert p.request_attack(), hit
        t = film('1_combo', hit, count, 3, t)

    # 2. 궁극기
    reset(90, [('slum', 260), ('guard', 430), ('hound', -300), ('slum', -470)], px=1000.0)
    for _ in range(3):
        p.request_enhance()
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    assert p.request_attack()
    film('2_ult', '궁극기', 20, 3, 0.0)

    # 3. 찍기 (공중 차징): 높이 뛰어 차징이 가득 찬 것으로 보고 바로 내려찍기
    reset(35, [('slum', 150), ('guard', -170), ('hound', 260)])
    box = crop_box()                                    # 땅에 선 자리 기준 (착지가 칸 안에 들게)
    p.request_jump()
    step(16)
    p.weapon.charge_plunge()
    p.weapon.last_kind = 'charge_plunge'
    film('3_plunge', '찍기', 14, 3, 0.0, box)

    # 4. 대시 3타: 표식 둘이 쌓인 적을 대시 평타로 -> 셋째 표식 = 처형
    foes = reset(35, [('guard', 220)], px=500.0)
    foes[0].dash_marks = 2
    foes[0].dash_mark_left = 5.0
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    box = crop_box()
    p.request_dash()
    step(2)
    assert p.request_attack()
    film('4_dash3', '대시 3타', 16, 3, 2 / 60, box)

    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    close_canvas()
    print('저장', out, {k: len(v) for k, v in index.items()})


def board(before, after, out, scale=0.4):
    """장면마다 왼쪽 = 전, 오른쪽 = 후. 한 줄이 같은 시각."""
    os.makedirs(out, exist_ok=True)
    font = ImageFont.truetype(FONT, 22)
    big = ImageFont.truetype(FONT, 40)
    ib = json.load(open(os.path.join(before, 'index.json'), encoding='utf-8'))
    ia = json.load(open(os.path.join(after, 'index.json'), encoding='utf-8'))
    for scene in SCENES:
        rows = list(zip(ib.get(scene, []), ia.get(scene, [])))
        if not rows:
            continue
        tiles = []
        for (tb, lb, nb), (ta, la, na) in rows:
            pair = []
            for folder, t, label, name in ((before, tb, lb, nb), (after, ta, la, na)):
                img = Image.open(os.path.join(folder, name))
                tile = img.resize((int(img.width * scale), int(img.height * scale)), Image.NEAREST)
                d = ImageDraw.Draw(tile)
                text = f'{t:.2f}s {label}'
                d.rectangle((0, 0, 14 + 15 * len(text), 36), fill=(0, 0, 0))
                d.text((6, 4), text, fill=(255, 255, 255), font=font)
                pair.append(tile)
            tiles.append(pair)
        tw, th = tiles[0][0].size
        head = 56
        img = Image.new('RGB', (tw * 2 + 8, head + th * len(tiles) + 4 * (len(tiles) - 1)), (40, 40, 40))
        d = ImageDraw.Draw(img)
        d.text((10, 8), '전 (main 5f8155d)', fill=(255, 220, 120), font=big)
        d.text((tw + 18, 8), '후 (Y2)', fill=(140, 255, 200), font=big)
        for i, (a, b) in enumerate(tiles):
            y = head + i * (th + 4)
            img.paste(a, (0, y))
            img.paste(b, (tw + 8, y))
        path = os.path.join(out, f'Y2_chain_{scene}.png')
        img.save(path)
        print('저장', path, len(tiles), '줄')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'board':
        board(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else os.path.join('shots', 'review'))
    else:
        shoot(sys.argv[2])
