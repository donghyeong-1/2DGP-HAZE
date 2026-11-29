"""H8 게이지 구슬 확인 촬영 (2026-11-30): 실제 창에서 구슬이 적 위아래로 빠졌다가 주인공에게 빨려 드는 모습을 연속 프레임으로 찍는다.

사용자(11/30): "게이지 흡수할 때 주인공한테 직선으로 날라오는게 아니라 상대 주변으로 한번 빠졋다가 슈웅 들어오자.
위아래로 빠져서 주인공으로 날라오도록."
장면 셋: 한 번 타격(철파이프 평타, 구슬 3개) / 처치(타격 3 + 처치 8 = 구슬 11개) / 건틀릿 궁극기(적 넷, 구슬 많이).
H7 촬영(tools/h7_chain_shots.py)과 같은 방식: 게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter).
설정·저장 파일은 임시 폴더로 돌린다. 창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드 고정, 연습장(평평한 바닥).
--root로 다른 체크아웃의 src를 쓰면 '전'을 찍는다.

  python tools/h8_orb_shots.py shoot --tag before --root <전 체크아웃> --out <폴더>   # <폴더>/<tag>_<장면>.png
  python tools/h8_orb_shots.py shoot --tag after --out <폴더>
  python tools/h8_orb_shots.py pair --out <폴더> --review shots/review   # 전(위)·후(아래) -> shots/review/H8_gauge_orbs_<장면>.png
"""
import argparse
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DT = 1 / 60
SCENES = (('hit', '한 번 타격 (철파이프 평타, 구슬 3개)', 2, 20),
          ('kill', '처치 (타격 3 + 처치 8 = 구슬 11개)', 2, 24),
          ('ult', '건틀릿 궁극기 (실제 궁극기: 궁극기 타격은 게이지가 없고 처치만 구슬)', 2, 40),
          ('flood', '궁극기처럼 많이 (게이지를 직접 넣음: 적 넷에서 0.033초마다 +3, 6번 = 구슬 18개)', 2, 20))


def _room(s, wid, gauge):
    from y3_shots import _room as y3_room
    p = y3_room(s, wid)
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    return p


def _step(s, n=1):
    import effects
    for _ in range(n):
        s.step(1)
        effects.hit_stop_left = 0.0                      # 멈춤 없이 같은 시간 간격으로 (전·후 같게)


def _orbs():
    import game_world
    return sum(1 for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'GaugeOrb')


def shoot(s, scene, every, count):
    from x4_shots import crop_around, label
    wid = 'gauntlet' if scene == 'ult' else 'pipe'
    p = _room(s, wid, 95 if scene == 'ult' else 50)
    if scene == 'ult':
        foes = [s.spawn('guard', dx) for dx in (300, 420, 540, 680)]
    elif scene == 'flood':
        foes = [s.spawn('slum', dx) for dx in (-260, -120, 150, 300)]
    else:
        foes = [s.spawn('slum', 150)]
    for e in foes:
        e.hp = e.max_hp = (2000 if scene == 'hit' else 1)       # 궁극기 타격은 게이지가 없다: 처치(넷 x 8)로 구슬을 본다
        e.cooldown = 99.0
    _step(s, 10)
    s.mouse_at(p.x + 600, p.center[1])
    if scene == 'ult':
        p.gauge.value = 95
        p.gauge.zone = p.gauge._zone_of(95)
        for _ in range(3):                               # E 세 번 = 궁극기 (tools/x4_shots.py shoot_ult와 같다)
            p.request_enhance()
            _step(s, 1)
        s.mouse_at(p.x + 600, p.y + 50)
    if scene != 'flood':
        s.press()
        s.step(1)
        s.release()
    x0, y0 = p.x, p.y
    w, h, cx = {'ult': (1400, 520, x0 + 380), 'flood': (1100, 520, x0 + 20)}.get(scene, (900, 470, x0 + 75))
    tiles = []
    t = DT
    for _ in range(count):
        if scene == 'flood' and len(tiles) < 6:          # 궁극기의 연타처럼: 매 칸 다른 적에게서 +3
            import gauge_orbs
            gauge_orbs.note_source(foes[len(tiles) % len(foes)])
            p.gauge.add(3, 'hit')
        img = s.grab()
        tiles.append(label(crop_around(s, img, cx, y0, w, h, up=0.78), f'{t:+.3f}s 구슬 {_orbs()}'))
        _step(s, every)
        t += every * DT
    return tiles


def pair(before, after, out, title, left, right):
    """전(위)·후(아래)로 쌓는다."""
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    a, b = Image.open(before).convert('RGB'), Image.open(after).convert('RGB')
    head = 44
    sheet = Image.new('RGB', (max(a.width, b.width), a.height + b.height + head * 3), (6, 6, 8))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), title, fill=(255, 255, 255), font=_font(30))
    d.text((8, head + 6), left, fill=(255, 140, 140), font=_font(30))
    sheet.paste(a, (0, head * 2))
    d.text((8, head * 2 + a.height + 6), right, fill=(140, 255, 160), font=_font(30))
    sheet.paste(b, (0, head * 3 + a.height))
    while sheet.width > 4000:
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
    sheet.save(out, optimize=True)
    if os.path.getsize(out) > 4_500_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print('비교판:', out, os.path.getsize(out) // 1000, 'KB')


def zoom(before, after, out, title, left, right, frames=range(2, 12), box=(230, 40, 760, 470)):
    """한 번 타격 장면의 구슬이 나는 구간(0.067~0.35초)만 적 둘레를 잘라 전(위)·후(아래) 한 줄씩. 원래 크기(1:1)."""
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    rows = []
    for path in (before, after):
        a = Image.open(path).convert('RGB')
        tw, th = 900, 470 + 28                                     # shoot의 한 칸 (글자 띠 28 포함)
        tiles = []
        for i in frames:
            x, y = (i % 4) * (tw + 4), (i // 4) * (th + 4)
            tile = a.crop((x, y, x + tw, y + th))
            tiles.append((tile.crop((0, 0, 260, 28)), tile.crop((box[0], 28 + box[1], box[2], 28 + box[3]))))
        rows.append(tiles)
    w, h = box[2] - box[0], box[3] - box[1] + 28
    head = 44
    sheet = Image.new('RGB', (w * len(frames) + 4 * (len(frames) - 1), head * 3 + h * 2), (6, 6, 8))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), title, fill=(255, 255, 255), font=_font(30))
    for r, (tiles, name, col) in enumerate(zip(rows, (left, right), ((255, 140, 140), (140, 255, 160)))):
        y0 = head * (r + 1) + r * h
        d.text((8, y0 + 6), name, fill=col, font=_font(30))
        for i, (lab, img) in enumerate(tiles):
            sheet.paste(lab, (i * (w + 4), y0 + head))
            sheet.paste(img, (i * (w + 4), y0 + head + 28))
    sheet.save(out, optimize=True)
    if os.path.getsize(out) > 4_500_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print('확대판:', out, os.path.getsize(out) // 1000, 'KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('shoot', 'pair'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--root', default=HERE, help='src·assets를 읽을 체크아웃 (전 = HEAD를 꺼낸 임시 worktree)')
    ap.add_argument('--out', default=os.path.join(HERE, 'shots', 'h8'))
    ap.add_argument('--review', default=os.path.join(HERE, 'shots', 'review'))
    ap.add_argument('--before', default='전 (HEAD 76f091c, W-E 곡선 하나)')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    scenes = [sc for sc in SCENES if not a.only or sc[0] in a.only]
    if a.mode == 'pair':
        sys.path.insert(0, os.path.join(HERE, 'tools'))
        os.makedirs(a.review, exist_ok=True)
        for scene, name, every, _ in scenes:
            bf, af = (os.path.join(a.out, f'{tg}_{scene}.png') for tg in ('before', 'after'))
            if os.path.exists(bf) and os.path.exists(af):
                pair(bf, af, os.path.join(a.review, f'H8_gauge_orbs_{scene}.png'),
                     f'게이지 구슬 - {name}, {every * DT:.3f}초 간격, 실제 창 (연습장)', a.before, '후 (H8 위아래로 빠졌다가 슈웅)')
                if scene == 'hit':
                    zoom(bf, af, os.path.join(a.review, 'H8_gauge_orbs_zoom.png'),
                         '게이지 구슬 확대 - 한 번 타격, 0.033초 간격, 원래 크기 (적 둘레)', a.before, '후 (H8)')
        return
    sys.path.insert(0, os.path.join(a.root, 'src'))
    sys.path.insert(1, os.path.join(a.root, 'tools'))
    sys.path.insert(2, os.path.join(HERE, 'tools'))
    os.chdir(a.root)
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    try:
        for scene, _name, every, count in scenes:
            random.seed(7)
            import gauge_orbs
            gauge_orbs._rng.seed(29)                     # 구슬의 흩어짐도 장면마다 같게
            sheet(shoot(s, scene, every, count), 4, os.path.join(a.out, f'{a.tag}_{scene}.png'))
    finally:
        s.close()


if __name__ == '__main__':
    main()
