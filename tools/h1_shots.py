"""H1 확인 촬영: 대시 3타(표식 처형)와 표식 모양을 실제 창에서 연속 프레임으로 (2026-11-29).

사용자(11/29): "내가 삭제하라는 건 긴 파랑 줄이 아니라 ... 이 주변에 나오는 흰색 줄 여러개랑 주인공 잔상들임."
사용자 사진의 장면(적 셋, 블러, 색 번짐)처럼 적 셋을 나란히 세우고 대시 공격으로 세 번 지나가 처형을 낸다.
게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter).
설정·저장 파일은 임시 폴더로 돌린다. 창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드 고정.

  python tools/h1_shots.py exec --weapon pipe --tag before --out shots/h1       # -> <out>/<tag>_exec_<무기>.png
  python tools/h1_shots.py exec --weapon pipe --hide BlurSmear,ImpactBurst      # 그 객체들을 그리지 않고 찍기 (출처 찾기)
  python tools/h1_shots.py exec --weapon pipe --log                             # 프레임마다 이펙트 층의 객체 이름
  python tools/h1_shots.py pair --weapon pipe --out shots/h1 --review shots/review   # -> shots/review/H1_<무기>_dash3.png
  python tools/h1_shots.py marks --out shots/h1 --review shots/review           # 표식 후보 x 1·2·3개 -> H1_mark_candidates.png
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

NAMES = {'pipe': '철파이프', 'pistol': '쌍권총', 'gauntlet': '건틀릿', 'chain': '사슬'}
DT = 1 / 60
FOES = (170, 260, 350)          # 적 셋의 자리 (주인공에서 dx)


def _room(s, wid, gauge=50):
    """연습장(평평한 바닥)으로 가서 허수아비를 치우고 주인공을 가운데쯤에 세운다 (y3_shots와 같은 방)."""
    from y3_shots import _room as y3_room
    p = y3_room(s, wid)
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    return p


def _execs():
    import game_world
    import weapon
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.DashExecution)]


def _hide(names):
    """그 이름의 클래스(src 모듈 어디든)의 draw를 아무것도 안 하게 바꾼다 (출처 찾기)."""
    import effects
    import weapon
    import player
    found = []
    for mod in (effects, weapon, player):
        for n in names:
            cls = getattr(mod, n, None)
            if isinstance(cls, type):
                cls.draw = lambda self: None
                found.append(n)
    if 'afterimages' in names:                      # 주인공 대시 잔상 (Player.draw 안에서 그린다)
        import player as pl
        orig = pl.Player._update_afterimages

        def no_ghost(self, dt):
            orig(self, dt)
            self.afterimages.clear()
        pl.Player._update_afterimages = no_ghost
        found.append('afterimages')
    print('숨김:', found)


def shoot_exec(s, wid, every=3, count=20, lead=4, log=False):
    """적 셋을 지나가는 대시 공격 세 번 -> 표식 처형(셋). 셋째 대시를 시작하기 조금 전부터 0.05초 간격."""
    import game_world
    from x4_shots import crop_around, label
    p = _room(s, wid)
    raw_step = s.step

    def step(n=1, god=True):                                        # 게이지를 50%에 묶는다 (처치 셋으로 오버로드가 터지지 않게)
        for _ in range(n):
            raw_step(1, god)
            p.gauge.value = 50.0
    s.step = step
    foes = []
    for dx in FOES:
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 10 ** 5
        foes.append(e)
    s.step(20)

    def dash(toward):
        s.mouse_at(p.x + 600 * toward, p.center[1])
        p.dash_slots = max(p.dash_slots, 1)
        p.weapon.cooldown = 0.0
        p.request_dash()
        s.step()
        p.attack_held = True
        p.request_attack()
        p.attack_held = False

    mid = sum(e.x for e in foes) / len(foes)
    ex, ey = mid, foes[0].y
    tiles = []
    shots, started, tick = [], False, 0
    for k in range(8):                                               # 표식 셋이 찰 때까지 적 셋 쪽으로 대시 공격 (건틀릿은 돌진이 멈춰 더 걸린다)
        dash(1 if p.x < mid else -1)
        for _ in range(70):
            if _execs():
                started = True
                break
            tick += 1
            if tick % every == 0:                                    # 처형 직전 몇 장도 남긴다
                shots.append(s.grab())
                del shots[:-lead]
            s.step()
        if started:
            break
        shots.clear()
    if started:
        for i in range(count):
            shots.append(s.grab())
            if log:
                names = sorted({type(o).__name__ for o in game_world.world[game_world.LAYER_EFFECT]})
                print(f'{i:02d}', ' '.join(names), 'ghosts', len(p.afterimages))
            s.step(every)
    if not started:
        print('경고: 처형이 나지 않았다', wid)
    print('처형 수', len(_execs()))
    t = -(len(shots) - count) * every * DT if started else 0.0
    for k, img in enumerate(shots):
        tiles.append(label(crop_around(s, img, ex, ey, 1100, 560, up=0.72), f'{NAMES[wid]} 대시 3타 {t:+.2f}s'))
        t += every * DT
    return tiles


def shoot_ult(s, wid, every=3, count=40, log=False):
    """사용자 사진의 장면 확인용: 적 셋 사이에서 궁극기 (게이지 90, E 세 번). 시전부터 0.05초 간격."""
    import game_world
    from x4_shots import crop_around, label
    p = _room(s, wid, gauge=90)
    foes = []
    for dx in (-200, 220, 420):
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 10 ** 5
        foes.append(e)
    s.step(10)
    for _ in range(3):
        p.gauge.value = 90.0
        p.request_enhance()
    s.mouse_at(p.x + 400, p.center[1])
    p.request_attack()
    x0, y0 = p.x, p.y
    tiles, t = [], 0.0
    for i in range(count):
        if log:
            names = sorted({type(o).__name__ for o in game_world.world[game_world.LAYER_EFFECT]})
            print(f'{i:02d}', ' '.join(names))
        tiles.append(label(crop_around(s, s.grab(), x0 + 100, y0, 1300, 600, up=0.72), f'{NAMES[wid]} 궁극기 {t:+.2f}s'))
        s.step(every)
        t += every * DT
    return tiles


def pair(before, after, out, title, left='전', right='후 (H1)'):
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    a, b = Image.open(before), Image.open(after)
    gap, head = 24, 40
    sheet = Image.new('RGB', (a.width + gap + b.width, max(a.height, b.height) + head), (6, 6, 8))
    sheet.paste(a, (0, head))
    sheet.paste(b, (a.width + gap, head))
    d = ImageDraw.Draw(sheet)
    d.text((8, 4), title, fill=(255, 255, 255), font=_font(22))
    d.text((a.width - 300, 8), left, fill=(255, 140, 140), font=_font(22))
    d.text((a.width + gap + 8, 8), right, fill=(140, 255, 160), font=_font(22))
    if sheet.width > 4000:
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
    sheet.save(out, optimize=True)
    if os.path.getsize(out) > 4_500_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print('비교판:', out, os.path.getsize(out) // 1000, 'KB')


def shoot_marks(s, out_path):
    """표식 후보마다 적 셋의 머리 위에 1·2·3개가 쌓인 모습 (막 쌓인 번쩍임 한 장 + 가라앉은 한 장)."""
    import config
    import game_world
    import weapon
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    from x4_shots import crop_around
    rows = []
    for style in config.MARK_STYLES:
        config.MARK_STYLE = style
        p = _room(s, 'pipe')
        foes = []
        for n, dx in zip((1, 2, 3), (-240, 0, 240)):
            e = s.spawn('guard', dx + 40)
            e.hp = e.max_hp = 10 ** 5
            e.dash_marks = n
            e.dash_mark_left = 99.0
            e.mark_tag = weapon.MarkTag(e)
            game_world.add_object(e.mark_tag, game_world.LAYER_EFFECT)
            foes.append(e)
        p.x -= 400
        s.step(10)
        cx, cy = foes[1].x, foes[1].y
        settled = crop_around(s, s.grab(), cx, cy, 760, 260, up=0.95)
        for e in foes:
            e.mark_tag.pop = 0.12
        popped = crop_around(s, s.grab(), cx, cy, 760, 260, up=0.95)
        rows.append((style, settled, popped))
    w, h = rows[0][1].size
    sheet = Image.new('RGB', (110 + w * 2 + 12, 44 + len(rows) * (h + 8)), (8, 8, 10))
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), '대시 표식 후보 (적 머리 위 1·2·3개, 실제 창 원래 크기). 왼쪽: 쌓인 뒤 / 오른쪽: 막 쌓인 순간(번쩍임)',
           fill=(255, 255, 255), font=_font(18))
    for r, (style, a, b) in enumerate(rows):
        y = 44 + r * (h + 8)
        d.text((8, y + h // 2 - 10), style, fill=(255, 240, 120), font=_font(20))
        sheet.paste(a, (110, y))
        sheet.paste(b, (110 + w + 12, y))
    sheet.save(out_path, optimize=True)
    print('표식 후보:', out_path, os.path.getsize(out_path) // 1000, 'KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('exec', 'ult', 'pair', 'marks'))
    ap.add_argument('--weapon', default='pipe', choices=tuple(NAMES))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'h1'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--hide', default='')
    ap.add_argument('--log', action='store_true')
    ap.add_argument('--count', type=int, default=20)
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == 'pair':
        os.makedirs(a.review, exist_ok=True)
        bf, af = (os.path.join(a.out, f'{tg}_exec_{a.weapon}.png') for tg in ('before', 'after'))
        name = {'pipe': 'pipe', 'chain': 'chain', 'gauntlet': 'gauntlet', 'pistol': 'pistol'}[a.weapon]
        pair(bf, af, os.path.join(a.review, f'H1_{name}_dash3.png'),
             f'{NAMES[a.weapon]} 대시 3타(표식 처형, 적 셋), 0.05초 간격, 실제 창', left='전 (지금 main 3aa9b72)')
        return
    random.seed(7)
    from x4_shots import Shooter, sheet
    if a.hide:
        _hide([n for n in a.hide.split(',') if n])
    s = Shooter(a.display)
    try:
        if a.mode == 'marks':
            os.makedirs(a.review, exist_ok=True)
            shoot_marks(s, os.path.join(a.review, 'H1_mark_candidates.png'))
            return
        shoot = shoot_ult if a.mode == 'ult' else shoot_exec
        tiles = shoot(s, a.weapon, count=a.count, log=a.log)
        sheet(tiles, 4, os.path.join(a.out, f'{a.tag}_{a.mode}_{a.weapon}.png'))
    finally:
        s.close()


if __name__ == '__main__':
    main()
