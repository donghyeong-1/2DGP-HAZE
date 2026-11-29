"""적이 화면에 실제로 그려지는지 실제 창으로 잰다 (Y1 2026-11-29, '2스테이지에서 적이 안 보인다' 조사용).

방법: 한 프레임을 그대로 그린 화면(A)과, 적 하나의 draw만 끈 화면(B)을 견준다. 화면 안에 서 있는데
A와 B가 50픽셀 미만으로만 다르면 '안 보임'(그려지지 않았거나 다른 것에 덮였다)으로 적고 그 화면을 저장한다.
방에 들어간 뒤 물결이 끝날 때까지 CHECK_EVERY 프레임마다 잰다. 2번째 검사마다 적 하나를 쓰러뜨려 다음 물결로 넘긴다.

python tools/enemy_visibility.py --stage 2 --out shots/y1_vis            # 구역 2로 바로
python tools/enemy_visibility.py --stage 2 --flow --out shots/y1_vis     # 구역 1 문지기를 쓰러뜨려 저절로 구역 2로 (실제 흐름)
python tools/enemy_visibility.py --stage 2 --flow --save ~/.haze_save.json --out ...   # 그 저장의 사본으로 (원본은 건드리지 않는다)

설정·저장 파일은 임시 폴더로 돌린다. 창은 --display(기본 2)번 모니터에 뜬다.
"""
import argparse
import ctypes
import inspect
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

CHECK_EVERY = 30        # 프레임 (0.5초)
MAX_CHECKS = 40         # 방 하나에서 최대 검사 수
INVISIBLE_PX = 50       # 이보다 적게 바뀌면 안 보임


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--stage', type=int, default=2, help='1~3 구역')
    ap.add_argument('--flow', action='store_true', help='앞 구역의 끝 방(관문·보스)을 깨고 저절로 넘어간다')
    ap.add_argument('--save', help='이 저장 파일의 사본으로 시작한다 (영구 강화·처치한 보스)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--display', type=int, default=2)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    import numpy as np
    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, clear_canvas, close_canvas, open_canvas
    import pico2d.pico2d as p2
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels
    from PIL import Image

    import camera
    import config
    import game_framework
    import game_world
    import meta
    import options
    import play_mode
    import stage as stage_mod
    import transition
    import zone_card
    from window_place import place_window

    temp = tempfile.mkdtemp()
    options.PATH = os.path.join(temp, 'options.json')
    meta.PATH = os.path.join(temp, 'save.json')
    if a.save:
        shutil.copy(os.path.expanduser(a.save), meta.PATH)
        meta.load()
    else:
        meta.reset()
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    place_window(a.display)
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

    game_framework.push_mode = lambda mode: None          # 증강 선택 창은 띄우지 않는다
    play_mode.enter()
    p = play_mode.player

    def step(n):
        for _ in range(n):
            p.hp = p.max_hp
            game_framework.frame_time = 1 / 60
            play_mode.update()

    def use(st):
        play_mode.stage, play_mode.room = st, st.room
        for o in game_world.world[game_world.LAYER_UI]:
            if hasattr(o, 'stage'):
                o.stage = st

    st = play_mode.stage
    target = 'stage%d' % a.stage
    while st.name != target:
        if a.flow and st.name != 'hideout' and stage_mod.boss_room(st) is not None:
            st.enter_room(stage_mod.boss_room(st), 'L')
            camera.snap(p, st.room)
            step(400)                                     # 등장씬
            for e in list(game_world.world[game_world.LAYER_ENEMY]):
                e.take_damage(99999, from_x=p.x)
            name = st.name
            for _ in range(1500):
                step(1)
                if play_mode.stage.name != name:
                    break
            st = play_mode.stage
        else:
            st = stage_mod.next_stage(st)
            use(st)
    print('구역', st.name, '시드', st.seed)
    step(300)

    bad = 0
    for c in sorted(st.layout):
        if st.type_of(c) not in ('combat', 'boss'):
            continue
        st.enter_room(c, 'L')
        camera.snap(p, st.room)
        for k in range(MAX_CHECKS):
            step(CHECK_EVERY)
            if k % 2 == 1:
                for e in list(game_world.world[game_world.LAYER_ENEMY])[:1]:
                    if e.alive:
                        e.take_damage(99999, from_x=p.x)
            transition.reveal(0.0)
            for o in game_world.world[game_world.LAYER_UI]:
                if isinstance(o, zone_card.ZoneCard) and not zone_card.freezing:
                    o.close_now()
            img = grab()
            A = np.asarray(img).astype(int)
            for e in list(game_world.world[game_world.LAYER_ENEMY]):
                sx, sy = e.x - camera.x, e.y - camera.y
                if not (0 < sx < W and 0 < sy < H):
                    continue
                draw = e.draw
                e.draw = lambda: None
                B = np.asarray(grab()).astype(int)
                e.draw = draw
                changed = int((np.abs(A - B).sum(axis=2) > 30).sum())
                if changed < INVISIBLE_PX:
                    bad += 1
                    tag = f'{c[0]}_{c[1]}_{k:02d}_{e.kind}'
                    img.save(os.path.join(a.out, tag + '.png'))
                    print(f'  안 보임 {tag} 화면=({int(sx)},{int(sy)}) 상태={e.state} 바뀐 픽셀={changed}')
            if not game_world.world[game_world.LAYER_ENEMY] and not st.room.locked:
                break
        print(f' 방 {c} {st.type_of(c)} 검사 {k + 1}번, 물결 {st.wave_index}/{st.wave_total}')
    close_canvas()
    print('화면 안인데 안 보인 경우:', bad)


if __name__ == '__main__':
    main()
