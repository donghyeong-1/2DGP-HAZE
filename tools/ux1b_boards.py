"""UX1-2 (2026-12-09) 검토판: 'core' 타이틀 2차와 N-00 결전 방 원경. 결과는 shots/review/UX1b_*.png (커밋하지 않는다).

  python tools/ux1b_boards.py shoot <출력 폴더>              결전 방(구역 3 보스 방)을 실제 창(모니터 2)에서 원경 셋으로 찍는다
  python tools/ux1b_boards.py boards <출력 폴더> <타이틀 1차 폴더> <타이틀 2차 폴더>
        타이틀: 1차·2차 폴더는 tools/ux1_shots.py title로 찍은 것(title_<장면>_mist/core.png). mist · 1차 core · 2차 core를 나란히
        결전 방: shoot으로 찍은 방 위에 주인공·N-00·동료·결정 기둥을 게임 크기 그대로 얹는다 (tools/o2_origin_boards.py의 배치)

원경 셋: (가) 지금의 붉은 원경(테마 'boss'의 far·mid), (나) 어둡게 한 zone_haze(O3가 임시로 쓰는 것과 같은 만듦새: 화면 크기로
최근접 확대 후 0.35배), (다) 새 원경 far_origin_core.png. 셋 다 게임의 room.set_far 길(중경 없이 원경 한 장)로 그린다((가)만 평소 길).
설정·저장 파일은 임시 폴더로 돌린다 (u1_shots.Shooter).
"""
import math
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
REVIEW = os.path.join(ROOT, 'shots', 'review')
BG_DIR = os.path.join(ROOT, 'assets', 'backgrounds')
TMP_HAZE = '_ux1b_haze_dark.png'                     # 찍는 동안만 두는 임시 그림 (끝나면 지운다)
BACKS = (('red', '(가) 지금 원경: 붉은 결전 방 (far_boss + mid_boss)'), ('haze_dark', '(나) 어둡게 한 zone_haze (O3 임시)'),
         ('origin', '(다) 새 원경 far_origin_core.png'))
VIEWS = (('mid', 1440), ('left', 300), ('right', 2580))   # 카메라를 맞출 주인공 x (방 가로 2880)


# ----- 결전 방 찍기 -----
def _haze_dark():
    bg = Image.open(os.path.join(BG_DIR, 'zone_haze.png')).convert('RGB').resize((1920, 1080), Image.NEAREST)
    Image.eval(bg, lambda v: int(v * 0.35)).save(os.path.join(BG_DIR, TMP_HAZE))


def shoot(out):
    import u1_shots as u1
    s = u1.Shooter(out)
    import camera
    import game_world
    import play_mode
    _haze_dark()
    try:
        s.new_run(77)
        play_mode._test_jump('stage3')
        play_mode._test_jump('boss')
        s.run(5)
        u1._clear_enemies()
        st = play_mode.stage
        st.boss = None
        room = play_mode.room
        p = play_mode.player
        for o in list(game_world.world[game_world.LAYER_UI]):
            game_world.remove_object(o)
        for view, px in VIEWS:
            p.x = px
            camera.snap(p, room)
            floor = 1080 - ((room.nrows - 18) * 60 - int(round(camera.y)))    # 바닥(18째 줄) 윗면의 화면 y (위가 0)
            for o in list(game_world.world[game_world.LAYER_PLAYER]):
                game_world.remove_object(o)
            for back, _label in BACKS:
                if back == 'red':
                    room.far_over = None
                else:
                    room.far_over = 'backgrounds/' + (TMP_HAZE if back == 'haze_dark' else 'far_origin_core.png')
                    room.far_mix = 1.0
                s.grab(f'arena_{view}_{back}')
            game_world.add_object(p, game_world.LAYER_PLAYER)
            with open(os.path.join(out, f'arena_{view}.txt'), 'w') as f:
                f.write(f'{floor} {int(round(camera.x))}\n')
            print('찍음', view, '바닥 y', floor, '카메라 x', int(round(camera.x)), '테마', room.theme)
    finally:
        os.remove(os.path.join(BG_DIR, TMP_HAZE))
    from pico2d import close_canvas
    close_canvas()


# ----- 판 -----
def _font(size=22):
    import o2_origin_boards as o2
    return o2.font(size)


def _label(im, text, size=22):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, size + 14), fill=(12, 14, 20))
    d.text((12, 6), text, fill=(225, 230, 238), font=_font(size))
    return im


def _stack(ims, path, gap=8):
    w = max(i.width for i in ims)
    out = Image.new('RGB', (w, sum(i.height for i in ims) + gap * (len(ims) - 1)), (12, 14, 20))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + gap
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print('비교판', path)
    return path


def _row(ims, gap=8):
    out = Image.new('RGB', (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), (12, 14, 20))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def _cast(c, phase, floor):
    """같은 배치: 주인공(왼쪽) 대 N-00(페이즈) + 떠 있는 칼 여섯 + 동료 넷 + 결정 기둥·꽂힌 대검. 게임 크기 그대로."""
    import o2_origin_boards as o2
    name = {1: 'v6_origin_idle', 2: 'v6_origin_p2_idle', 3: 'v6_origin_p3_idle'}[phase]
    o2.put(c, 'hero6_idle', 1, 420, floor)
    o2.put(c, 'origin_pillar_high', 1, 640, floor)
    o2.put(c, 'origin_blade_stuck', 1, 560, floor)
    o2.put(c, 'origin_pillar_low', 1, 1260, floor)
    o2.put(c, 'v6_origin_ally_c_idle', 1, 900, floor, flip=True)
    o2.put(c, 'v6_origin_ally_a_idle', 1, 1060, floor, flip=True)
    o2.put(c, 'v6_origin_ally_d_idle', 1, 1660, floor - 120, flip=True)
    o2.put(c, 'v6_origin_ally_b_idle', 1, 1800, floor - 60, flip=True)
    bx, by = 1440, floor - o2.HOVER - 20
    o2.put(c, name, 1, bx, by, flip=True)
    for i in range(6):                                  # 보스 머리 위 부채꼴로 바깥을 향해 떠 있는 칼 여섯 (O2 장면과 같은 배치)
        deg = 20 + i * 28
        t = math.radians(deg)
        im = o2.img(f'origin_blade_{round(deg / 22.5) % 16:02d}')
        x = bx + int(math.cos(t) * 170) - im.width // 2
        y = by - 110 - int(math.sin(t) * 150) - im.height // 2
        c.alpha_composite(im, (x // 2 * 2, y // 2 * 2))
    return c


def arena_boards(src):
    floor = int(open(os.path.join(src, 'arena_mid.txt')).read().split()[0])
    made = []
    for phase in (1, 2, 3):
        ims = []
        for back, label in BACKS:
            c = Image.open(os.path.join(src, f'arena_mid_{back}.png')).convert('RGBA')
            ims.append(_label(_cast(c, phase, floor).convert('RGB'), f'P{phase} · {label} · 게임 크기 그대로(칼 빛·기운 효과 없음)'))
        made.append(_stack(ims, os.path.join(REVIEW, f'UX1b_arena_scene_p{phase}.png')))
    # 세 원경을 한 판에: P2 배치를 절반 크기로 나란히 + 원래 크기로 자른 싸움 띠 (주인공·보스 둘레)
    halves, crops = [], []
    for back, label in BACKS:
        c = _cast(Image.open(os.path.join(src, f'arena_mid_{back}.png')).convert('RGBA'), 2, floor).convert('RGB')
        halves.append(_label(c.resize((960, 540), Image.NEAREST), label, 18))
        crops.append(_label(c.crop((260, floor - 420, 1900, floor + 40)), label + ' · 원래 크기', 18))
    made.append(_stack([_row(halves)] + crops, os.path.join(REVIEW, 'UX1b_arena_compare.png')))
    # 타일과의 어울림: 새 원경 + 탑 테마 타일(진홍 벽돌)만, 방 왼쪽·가운데·오른쪽 (사람 없이)
    ims = [_label(Image.open(os.path.join(src, f'arena_{v}_origin.png')).convert('RGB'), f'새 원경 + 결전 방 타일 · 카메라 {v}') for v, _x in VIEWS]
    ims.append(_label(Image.open(os.path.join(src, 'arena_left_red.png')).convert('RGB'), '비교: 지금 원경 + 같은 타일 · 카메라 left'))
    made.append(_stack(ims, os.path.join(REVIEW, 'UX1b_arena_tiles.png')))
    return made


TITLE_SCENES = (('sel0', '평소'), ('bolt1', '줄기만 1'), ('flash1', '번쩍 1'), ('flash2', '번쩍 2'), ('flash3', '번쩍 3'),
                ('glow', '잔광'), ('reduce', '번쩍임 줄이기'))
TITLE_CROPS = (('왼쪽 판잣집 더미', (0, 380, 560, 920)), ('메뉴 뒤 가운데', (560, 560, 1360, 900)),
               ('오른쪽 판잣집 더미', (1360, 340, 1920, 920)), ('먼 판자촌', (560, 420, 1360, 640)))


def title_boards(v1, v2):
    made = []
    for scene, label in TITLE_SCENES:
        ims = [_label(Image.open(os.path.join(v2, f'title_{scene}_mist.png')).convert('RGB'), f'{label} · mist (지금 기본값)'),
               _label(Image.open(os.path.join(v1, f'title_{scene}_core.png')).convert('RGB'), f'{label} · core 1차 (UX1)'),
               _label(Image.open(os.path.join(v2, f'title_{scene}_core.png')).convert('RGB'), f'{label} · core 2차 (UX1-2)')]
        made.append(_stack(ims, os.path.join(REVIEW, f'UX1b_title_before_after_{scene}.png')))
    rows = []
    for label, box in TITLE_CROPS:
        rows.append(_row([_label(Image.open(os.path.join(d, f'title_sel0_{sk}.png')).convert('RGB').crop(box), f'{label} · {name}', 18)
                          for d, sk, name in ((v2, 'mist', 'mist'), (v1, 'core', '1차'), (v2, 'core', '2차'))]))
    made.append(_stack(rows, os.path.join(REVIEW, 'UX1b_title_crops.png')))
    return made


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ('shoot', 'boards'):
        print(__doc__)
        return 1
    if sys.argv[1] == 'shoot':
        shoot(sys.argv[2])
    else:
        arena_boards(sys.argv[2])
        if len(sys.argv) >= 5:
            title_boards(sys.argv[3], sys.argv[4])
    return 0


if __name__ == '__main__':
    sys.exit(main())
