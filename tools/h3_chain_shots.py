"""H3 사슬 확인 촬영 (2026-11-29): 실제 창에서 ① 점프 평타(마우스 방향 채찍)를 방향별로, ② 지상 차징(땅을 기는 사슬)을
실제 방의 문제 자리(낭떠러지 끝·턱 앞·얇은 바닥·높은 단 끝)에서 연속 프레임으로 찍는다.

사용자(11/29): "사슬 점프 평타 마우스 위치로 공격(대각 아래, 아래)추가" / "사슬 차징 공격 사슬 땅 아래로 기어가지 않도록 하자."
게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter). 설정·저장 파일은 임시 폴더로 돌린다.
창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드 고정.
--root로 다른 체크아웃의 src를 쓰면(예: 임시 worktree에 꺼낸 HEAD) 같은 장면의 '전'을 찍을 수 있다.

  python tools/h3_chain_shots.py shoot --tag after --out <폴더>
  python tools/h3_chain_shots.py shoot --tag before --root <전 체크아웃> --out <폴더>
  python tools/h3_chain_shots.py pair --out <폴더> --review shots/review       # -> shots/review/H3_*.png
"""
import argparse
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT = 1 / 60

# 점프 평타: (이름, 조준 (x, y), 땅에서 뜬 높이 px, 제목)
AIR_SCENES = (
    ('front', (1.0, 0.0), 200, '앞'),
    ('upfwd', (1.0, 1.0), 200, '대각 위'),
    ('downfwd', (1.0, -1.0), 200, '대각 아래 (땅에 닿지 않음)'),
    ('downfwd_low', (1.0, -1.0), 70, '대각 아래, 땅 가까이 (끝이 땅에서 튕김)'),
    ('down', (0.0, -1.0), 200, '바로 아래 (땅에 닿아 튕김)'),
)
# 지상 차징: (이름, 방, 열, 줄(서는 땅 칸), 칸 안 x, 쪽, 제목)
SERPENT_SCENES = (
    ('ledge', 'arena_05', 8, 9, 8, -1, 'arena_05 높은 단 왼쪽 끝 (낭떠러지 쪽으로)'),
    ('thin', 'arena_05', 9, 9, 30, 1, 'arena_05 높은 단 -> 얇은 바닥(=) 위로'),
    ('wall', 'boss_arena', 21, 18, 38, 1, 'boss_arena 턱에 몸을 붙이고'),
    ('block', 'stairs_07', 10, 12, 40, 1, 'stairs_07 떠 있는 단 오른쪽 끝'),
)


def _settle(s, p, room, x, y):
    import camera
    p.x, p.y, p.vx, p.vy = x, y, 0.0, 0.0
    s.step(20)
    camera.snap(p, room)
    s.step(2)


def _use_room(s, name):
    """지금 구역의 방을 name 방(문 L·R 열림)으로 바꿔 끼운다. 적·이펙트는 치운다."""
    import game_world
    import play_mode
    from room import Room
    st = play_mode.stage
    for layer in (game_world.LAYER_TILES, game_world.LAYER_ENEMY, game_world.LAYER_EFFECT):
        for o in list(game_world.world[layer]):
            game_world.remove_object(o)
    room = Room.load(name, ('L', 'R'), False, 'cell')
    game_world.add_object(room, game_world.LAYER_TILES)
    st.room = play_mode.room = room
    s.p.room = room
    for layer in game_world.world:                                   # 구역 이름 띠를 걷는다
        for o in list(layer):
            if type(o).__name__ == 'ZoneCard':
                game_world.remove_object(o)
    return room


def shoot_air(s, aim, lift, every=2, count=10):
    """연습장에서 lift px 떠서 aim 쪽으로 점프 평타. 누르는 순간부터 every 프레임 간격."""
    from x4_shots import crop_around, label
    from y3_shots import _room
    p = _room(s, 'chain')
    p.gauge.value = 35
    p.gauge.zone = p.gauge._zone_of(35)
    floor = p.y
    p.y += lift
    p.vy = 0.0
    p.on_ground = False
    p.state = 'JUMP'
    cx, cy = p.center
    s.mouse_at(cx + aim[0] * 300, cy + aim[1] * 300)
    assert p.request_attack()
    tiles = []
    t = 0.0
    x0 = p.x
    for _ in range(count):
        tiles.append(label(crop_around(s, s.grab(), x0 + 60, floor, 760, 600, up=0.86), f't={t:.3f}s'))
        s.step(every)
        p.gauge.value = 35
        t += every * DT
    return tiles


def shoot_serpent(s, name, col, row, off, side, every=4, count=11):
    import config
    import game_world
    from x4_shots import crop_around, label
    from y3_shots import _room
    p = _room(s, 'chain')
    room = _use_room(s, name)
    T = config.TILE
    x, y = col * T + off, room.tile_top(row)
    _settle(s, p, room, x, y)
    p.gauge.value = 35
    p.gauge.zone = p.gauge._zone_of(35)
    for dx in (side * 140, side * 330):                              # 앞의 적 둘 (물려 묶이는지)
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 10 ** 5
        e.y = y
    for e in list(game_world.world[game_world.LAYER_ENEMY]):         # 땅 위에 서 있지 못하는 적은 치운다 (떨어지며 화면을 어지럽힌다)
        if room.tile_at_world(e.x, y - 8) not in ('#', '='):
            game_world.remove_object(e)
    s.step(4)
    s.mouse_at(p.x + side * 500, p.center[1])
    p.attack_held = True
    need = int(round((config.CHARGE_DELAY + config.CHARGE_TIME) * 60))
    s.step(need - 1)
    tiles = []
    t = -DT
    for _ in range(count):
        import camera
        camera.snap(p, room)                                        # 카메라가 따라 흔들리지 않게 (전·후 같은 자리)
        tiles.append(label(crop_around(s, s.grab(), x + side * 200, y, 720, 300, up=0.62), f't={t:+.2f}s'))
        s.step(every)
        p.gauge.value = 35
        t += every * DT
        if t > 0.1:
            p.attack_held = False
    p.attack_held = False
    return tiles


def board(rows, out, title):
    """rows = [(제목, [그림...]), ...] -> 줄마다 제목 + 그림 한 줄."""
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    head = 34
    tw, th = rows[0][1][0].size
    cols = max(len(r[1]) for r in rows)
    W = cols * (tw + 4)
    H = 44 + sum(th + head + 6 for _ in rows)
    sheet = Image.new('RGB', (W, H), (6, 6, 8))
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), title, fill=(255, 255, 255), font=_font(24))
    y = 44
    for name, tiles in rows:
        d.text((8, y + 4), name, fill=(255, 240, 120), font=_font(22))
        for i, t in enumerate(tiles):
            sheet.paste(t, (i * (tw + 4), y + head))
        y += th + head + 6
    while sheet.width > 4000:
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
    sheet.save(out, optimize=True)
    if os.path.getsize(out) > 4_500_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print('비교판:', out, os.path.getsize(out) // 1000, 'KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('shoot', 'pair'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--root', default=HERE, help='src·assets를 읽을 체크아웃 (전 = HEAD를 꺼낸 임시 worktree)')
    ap.add_argument('--out', default=os.path.join(HERE, 'shots', 'h3'))
    ap.add_argument('--review', default=os.path.join(HERE, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == 'pair':
        from PIL import Image
        os.makedirs(a.review, exist_ok=True)
        for scene, title in (('air', '사슬 점프 평타, 방향별, 0.033초 간격, 실제 창'),
                             ('serpent', '사슬 지상 차징 serpent, 실제 방의 문제 자리, 0.067초 간격, 실제 창')):
            bf, af = (os.path.join(a.out, f'{tg}_{scene}.png') for tg in ('before', 'after'))
            if not (os.path.exists(bf) and os.path.exists(af)):
                continue
            for src, tag, label_ in ((bf, 'before', '전 (HEAD 170e636)'), (af, 'after', '후 (H3)')):
                img = Image.open(src).convert('RGB')
                pair_out = os.path.join(a.review, f'H3_chain_{scene}_{tag}.png')
                board([(f'{title} - {label_}', [img])], pair_out, '')
        return
    sys.path.insert(0, os.path.join(a.root, 'src'))
    sys.path.insert(1, os.path.join(a.root, 'tools'))             # 그 체크아웃의 촬영 도구 (그 도구가 자기 src를 앞에 넣는다)
    os.chdir(a.root)
    random.seed(7)
    from x4_shots import Shooter
    s = Shooter(a.display)
    try:
        rows = [(f'{label_} (조준 {aim[0]:+.0f}, {aim[1]:+.0f}, 땅에서 {lift}px)', shoot_air(s, aim, lift))
                for _, aim, lift, label_ in AIR_SCENES]
        board(rows, os.path.join(a.out, f'{a.tag}_air.png'), f'사슬 점프 평타 [{a.tag}]')
        rows = [(label_, shoot_serpent(s, name, col, row, off, side)) for _, name, col, row, off, side, label_ in SERPENT_SCENES]
        board(rows, os.path.join(a.out, f'{a.tag}_serpent.png'), f'사슬 지상 차징 [{a.tag}]')
    finally:
        s.close()


if __name__ == '__main__':
    main()
