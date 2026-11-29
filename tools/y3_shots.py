"""Y3 확인 촬영: 철파이프·쌍권총·건틀릿의 찍기(점프 차징 내려찍기)와 대시 3타(표식 처형)를 실제 창에서 연속 프레임으로.

사용자(11/29): "각 무기 별로 찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경하자."
게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter를 쓴다).
설정·저장 파일은 임시 폴더로 돌린다. 창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드를 고정해 전·후를 같게 찍는다.

  python tools/y3_shots.py shoot --tag before --out shots/y3        # 세 무기 x (찍기, 대시 3타) -> <out>/<tag>_<장면>_<무기>.png
  python tools/y3_shots.py pair --out shots/y3 --review shots/review  # before·after를 나란히 -> shots/review/Y3_<장면>_<무기>.png
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

WEAPONS = ('pipe', 'pistol', 'gauntlet')
NAMES = {'pipe': '철파이프', 'pistol': '쌍권총', 'gauntlet': '건틀릿', 'chain': '사슬'}
DT = 1 / 60


def _room(s, wid):
    """연습장(평평한 바닥, 시드와 상관없이 같은 방)으로 가서 허수아비를 치우고 주인공을 가운데쯤에 세운다."""
    import camera
    import game_world
    import play_mode
    random.seed(7)
    p = s.new_room(weapon=wid, gauge=50)
    play_mode._go_stage('practice')
    for e in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(e)
    for layer in game_world.world:                                  # 구역 이름 띠를 걷는다
        for o in list(layer):
            if type(o).__name__ == 'ZoneCard':
                game_world.remove_object(o)
    room = play_mode.room
    p.x = room.width * 0.42
    s.step(30)
    camera.snap(p, room)
    import transition
    transition.reveal(0.0)
    s.step(30)
    p.gauge.value = 50
    p.gauge.zone = p.gauge._zone_of(50)
    return p


def _execs():
    import game_world
    import weapon
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.DashExecution)]


def shoot_plunge(s, wid, every=3, count=20):
    """점프 -> 누른 채로 -> 가득 차면 내려찍기. 내려찍기가 시작되는 프레임부터 0.05초 간격."""
    import game_world
    p = _room(s, wid)
    for dx in (-150, 160):
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 10 ** 5
    s.step(20)
    s.mouse_at(p.x + 300, p.y + 40)
    floor = p.y
    p.request_jump()
    s.step(4)
    s.press()

    def diving():
        if getattr(p, 'charge_dive', None) is not None:
            return True
        r = getattr(p.weapon, 'rush', None)
        return bool(r and r.get('plunge'))
    from x4_shots import crop_around, label
    lead, n = [], 0
    for _ in range(240):
        if diving():
            break
        s.step()
        n += 1
        if n % every == 0:                                           # 내려찍기 직전 0.15초도 남긴다 (모으기 -> 낙하)
            lead.append(s.grab())
            del lead[:-3]
    else:
        print('경고: 내려찍기가 시작되지 않았다', wid)
    s.release()
    tiles = [label(crop_around(s, im, p.x, floor, 1000, 520, up=0.78), f'{NAMES[wid]} 찍기 -{(len(lead) - i) * every * DT:.2f}s')
             for i, im in enumerate(lead)]
    count -= len(lead)
    t = 0.0
    for i in range(count):
        img = s.grab()
        tiles.append(label(crop_around(s, img, p.x, floor, 1000, 520, up=0.78), f'{NAMES[wid]} 찍기 +{t:.2f}s'))
        s.step(every)
        t += every * DT
    return tiles


def shoot_exec(s, wid, every=3, count=16):
    """같은 적에게 대시 공격 세 번 -> 표식 처형. 처형이 생기는 프레임부터 0.05초 간격."""
    p = _room(s, wid)
    e = s.spawn('guard', 150)
    e.hp = e.max_hp = 10 ** 5
    s.step(20)

    def dash(toward, after=70):
        s.mouse_at(p.x + 600 * toward, p.center[1])
        p.dash_slots = max(p.dash_slots, 1)
        p.weapon.cooldown = 0.0
        p.request_dash()
        s.step()
        p.attack_held = True
        p.request_attack()
        p.attack_held = False
        if after:
            s.step(after)
    for k in range(6):
        if _execs():
            break
        dash(1 if (p.x < e.x) else -1, 0)
        for _ in range(70):
            if _execs():
                break
            s.step()
    if not _execs():
        print('경고: 처형이 나지 않았다', wid)
    tiles = []
    t = 0.0
    from x4_shots import crop_around, label
    ex, ey = e.x, e.y
    for i in range(count):
        img = s.grab()
        tiles.append(label(crop_around(s, img, (p.x + ex) / 2, ey, 1000, 520, up=0.72), f'{NAMES[wid]} 대시 3타 +{t:.2f}s'))
        s.step(every)
        t += every * DT
    return tiles


def pair(before, after, out, title):
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    a, b = Image.open(before), Image.open(after)
    gap, head = 24, 40
    sheet = Image.new('RGB', (a.width + gap + b.width, max(a.height, b.height) + head), (6, 6, 8))
    sheet.paste(a, (0, head))
    sheet.paste(b, (a.width + gap, head))
    d = ImageDraw.Draw(sheet)
    d.text((8, 4), title, fill=(255, 255, 255), font=_font(22))
    d.text((a.width - 260, 8), '전 (main 5f8155d)', fill=(255, 140, 140), font=_font(22))
    d.text((a.width + gap + 8, 8), '후 (Y3)', fill=(140, 255, 160), font=_font(22))
    if sheet.width > 4000:
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
    sheet.save(out, optimize=True)
    if os.path.getsize(out) > 4_500_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print('비교판:', out, os.path.getsize(out) // 1000, 'KB')


def side_by_side(out, tag, review):
    """<tag>_<장면>_<무기>.png 연속 프레임에서 같은 시각 몇 장을 골라 무기마다 한 줄로 (장면마다 한 판)."""
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    picks = {'plunge': (2, 3, 5, 7, 9, 12), 'exec': (0, 3, 5, 7, 9, 12)}
    for sc, idx in picks.items():
        rows = []
        for wid in WEAPONS + ('chain',):
            path = os.path.join(out, f'{tag}_{sc}_{wid}.png')
            if not os.path.exists(path):
                continue
            im = Image.open(path)
            tw, th = (im.width + 4) // 4, None
            nrows = 5 if sc == 'plunge' else 4
            th = (im.height + 4) // nrows
            tiles = [im.crop(((i % 4) * tw, (i // 4) * th, (i % 4) * tw + tw - 4, (i // 4) * th + th - 4)).resize(((tw - 4) // 2, (th - 4) // 2))
                     for i in idx]
            rows.append((wid, tiles))
        if not rows:
            continue
        w, h = rows[0][1][0].size
        sheet = Image.new('RGB', (w * len(idx) + 110, h * len(rows) + 40), (8, 8, 10))
        d = ImageDraw.Draw(sheet)
        what = '찍기(점프 차징)' if sc == 'plunge' else '대시 3타(표식 처형)'
        d.text((8, 8), f'{what} 무기 나란히 ({tag}), 0.05초 간격 중 고른 장, 실제 창', fill=(255, 255, 255), font=_font(20))
        for r, (wid, tiles) in enumerate(rows):
            d.text((8, 40 + r * h + h // 2 - 10), NAMES[wid], fill=(255, 240, 120), font=_font(20))
            for c, t in enumerate(tiles):
                sheet.paste(t, (110 + c * w, 40 + r * h))
        path = os.path.join(review, f'Y3_{tag}_{sc}_side.png')
        os.makedirs(review, exist_ok=True)
        sheet.save(path, optimize=True)
        print('나란히:', path, os.path.getsize(path) // 1000, 'KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('shoot', 'pair', 'side'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'y3'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--scene', choices=('plunge', 'exec'))
    ap.add_argument('--weapon', choices=WEAPONS + ('chain',))
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    scenes = (a.scene,) if a.scene else ('plunge', 'exec')
    weapons = (a.weapon,) if a.weapon else WEAPONS
    if a.mode == 'side':                                               # 무기들을 줄로 나란히 (무엇이 같은지 한눈에)
        side_by_side(a.out, a.tag, a.review)
        return
    if a.mode == 'pair':
        os.makedirs(a.review, exist_ok=True)
        for sc in scenes:
            for wid in weapons:
                bf, af = (os.path.join(a.out, f'{tg}_{sc}_{wid}.png') for tg in ('before', 'after'))
                if os.path.exists(bf) and os.path.exists(af):
                    what = '찍기(점프 차징)' if sc == 'plunge' else '대시 3타(표식 처형)'
                    pair(bf, af, os.path.join(a.review, f'Y3_{sc}_{wid}.png'), f'{NAMES[wid]} {what}, 0.05초 간격, 실제 창')
        return
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    try:
        for sc in scenes:
            for wid in weapons:
                tiles = (shoot_plunge if sc == 'plunge' else shoot_exec)(s, wid)
                sheet(tiles, 4, os.path.join(a.out, f'{a.tag}_{sc}_{wid}.png'))
    finally:
        s.close()


if __name__ == '__main__':
    main()
