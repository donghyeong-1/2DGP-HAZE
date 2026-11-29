"""X2 사슬 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 사슬의 평타 1·2·3타, 점프, 대시 쓸어 당기기, 궁극기를
연속 프레임으로 찍어 장면마다 비교판 한 장으로 붙인다. 설정·저장 파일은 임시 폴더로 돌린다.

  python tools/x2_chain_shots.py shots/review
    -> X2_chain_1_combo.png   평타 1타(앞 채찍) -> 2타(내려찍기) -> 3타(회오리 -> 조임)
    -> X2_chain_2_air.png     점프 평타(공중 휘두르기)
    -> X2_chain_3_dash.png    대시 평타(지나온 적을 쓸어 앞으로 끌고 옴)
    -> X2_chain_4_ult.png     궁극기(양손 해방·블러 -> 원형 난사 -> 회오리 -> 조임)
    -> X2_chain_5_gather.png  3타 + 모으기 증강(조임 뒤 앞으로 끌어옴)
프레임 간격은 장면마다 다르다(0.05~0.083초). 칸 왼쪽 위에 시간(초)을 적는다.
"""
import ctypes
import inspect
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402


def main(out):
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
    font = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'Galmuri14.ttf'), 28)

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

    def reset(gauge, gaps, px=700.0, cards=()):
        import enemy_kinds
        import mutations
        for o in list(game_world.world[game_world.LAYER_ENEMY]) + list(game_world.world[game_world.LAYER_EFFECT]):
            game_world.remove_object(o)
        for m in list(getattr(p, 'mutations', [])):
            mutations.remove(p, m)
        for m in cards:
            mutations.give(p, m)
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
        y = H - sy                                      # 그림 좌표는 위가 0
        x0 = max(0, min(W - 1280, int(sx) - 640))
        y0 = max(0, min(H - 560, int(y) - 360))
        return (x0, y0, x0 + 1280, y0 + 560)

    def sheet(name, frames, cols=4, scale=0.5):
        tiles = []
        for t, label, img in frames:
            tile = img.resize((int(img.width * scale), int(img.height * scale)), Image.NEAREST)
            d = ImageDraw.Draw(tile)
            text = f'{t:.2f}s {label}'
            d.rectangle((0, 0, 14 + 15 * len(text), 36), fill=(0, 0, 0))
            d.text((6, 4), text, fill=(255, 255, 255), font=font)
            tiles.append(tile)
        tw, th = tiles[0].size
        rows = (len(tiles) + cols - 1) // cols
        out_img = Image.new('RGB', (tw * cols + 4 * (cols - 1), th * rows + 4 * (rows - 1)), (40, 40, 40))
        for i, tile in enumerate(tiles):
            out_img.paste(tile, ((i % cols) * (tw + 4), (i // cols) * (th + 4)))
        path = os.path.join(out, name)
        out_img.save(path)
        print('저장', path, len(tiles), '장')

    def film(frames, label, count, every, t0):
        box = crop_box()
        t = t0
        for _ in range(count):
            step(every)
            effects.hit_stop_left = 0.0
            t += every / 60
            frames.append((t, label, grab().crop(box)))
        return t

    # 1. 평타 1·2·3타
    reset(35, [('slum', 230), ('guard', 340), ('hound', -210)])
    frames = []
    t = 0.0
    for hit, (count, every) in zip(('1타 앞 채찍', '2타 내려찍기', '3타 회오리+조임'), ((4, 3), (5, 3), (12, 3))):
        while not p.weapon.ready:
            step(1)
            t += 1 / 60
        p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
        assert p.request_attack(), hit
        t = film(frames, hit, count, every, t)
    sheet('X2_chain_1_combo.png', frames)

    # 2. 점프 평타
    reset(35, [('slum', 220), ('hound', -200)])
    p.request_jump()
    step(10)
    frames = []
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    assert p.request_attack()
    film(frames, '점프 공중 휘두르기', 8, 3, 0.0)
    sheet('X2_chain_2_air.png', frames)

    # 3. 대시 쓸어 당기기
    reset(35, [('slum', 90), ('guard', 200), ('hound', 300)], px=500.0)
    frames = [(0.0, '대시 전', grab().crop(crop_box()))]
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    p.request_dash()
    step(2)
    assert p.request_attack()
    film(frames, '대시 쓸어 당기기', 15, 3, 2 / 60)
    sheet('X2_chain_3_dash.png', frames)

    # 4. 궁극기
    reset(90, [('slum', 260), ('guard', 430), ('hound', -300), ('slum', -470)], px=1000.0)
    for _ in range(3):
        p.request_enhance()
    frames = []
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    assert p.request_attack()
    film(frames, '궁극기', 20, 3, 0.0)
    sheet('X2_chain_4_ult.png', frames)

    # 5. 3타 + 모으기 증강
    reset(65, [('slum', 200), ('guard', 300), ('hound', -230)], cards=('gather_stun',))
    frames = []
    p.weapon.combo = 2
    assert p.request_attack()
    film(frames, '3타 + 모으기 증강', 16, 3, 0.0)
    sheet('X2_chain_5_gather.png', frames)
    close_canvas()


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join('shots', 'review'))
