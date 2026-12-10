"""N2 (2026-12-11) N-00 원형의 검 이펙트 세 번째 손질: 두 프레임 간격 이어 붙인 판과 세 숫자 (전·후 같은 방법).

사용자(12/11): "그리고 이펙트도 좀더 있어야할듯 보스의 원형의검이랑 일반 원형의검".
실제 창(--display 또는 HAZE_DISPLAY 모니터)에서 패턴 열한 개를 두 프레임마다 찍는다. 설정·저장은 임시 폴더(x4_shots.Shooter),
주인공은 테스트 모드(무적). 한 프레임을 세 번 그린다:
  full  = 게임 그대로
  bare  = 이펙트를 뺀 화면 (배경·타일·주인공·N-00 몸·기운·발밑 빛·노란 예고·검 그림·위험물 그림만)
  plain = bare에서 검과 위험물(꽂힌 검·기둥·조각·대검·낙하 결정·검기)까지 뺀 화면
'이펙트 픽셀' = full과 bare가 다른 곳, '무기 픽셀' = bare와 plain이 다른 곳(연결된 덩이마다 무기 하나).
세 숫자:
  1. 검만 떠 있는 장: 예고가 끝난 뒤부터 검이 다 돌아오기(또는 위험물이 사라지기)까지의 장 가운데, 어느 무기 하나라도
     그 둘레 4~48px 안에 이펙트 픽셀이 30개 미만인 장 (엄격하게: 검 하나라도 맨몸이면 센다).
  2. 닿은 뒤 0.5초: 그 장의 그림과 남아 있는 이펙트 이름, 이펙트 넓이(화면 대비 %).
  3. 같은 구간의 이펙트 넓이가 가장 큰 장과 가장 작은 장 (화면 대비 %).

  python tools/n2_shots.py measure --tag before --display 2 [--pattern thrust rain ...]
  python tools/n2_shots.py measure --tag after --display 2
  python tools/n2_shots.py table                 # 전·후 표 (shots/review/n2_raw/<tag>_metrics.json)
판: shots/review/N2_<tag>_<패턴>.png (원래 크기 600x380 칸, 붉은 테 = 검만 떠 있는 장, 노란 테 = 닿은 뒤 0.5초)
"""
import argparse
import json
import os
import random
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import n1_shots as N1  # noqa: E402

PATTERNS = ('thrust', 'rain', 'fan', 'prison', 'volley', 'pillar', 'chunk', 'greatblade', 'meteor', 'burst', 'qi')
HAZARDS = {'StuckBlade', 'Pillar', 'Chunk', 'GreatBlade', 'Meteor'}   # 검기 물결(QiWave)은 구운 이펙트 시트라 이펙트로 센다
FX_DROP = {'ExecDim'}                       # 타일 층에 그려지는 연출 (어둠)
FX_MODULES = {'effects', 'origin_fx', 'n2_fx'}
TW, TH = 600, 380
RING, CORE, NEED = 48, 4, 30
CAP = 3.2                                   # 예고 끝부터 이 초까지만 본다
DIFF = 36                                   # 픽셀이 '다르다'의 문턱 (RGB 차의 합)


def bare_draw(self, weapons=True):
    """이펙트를 뺀 N-00: 발밑 빛·기운·몸·검 그림·노란 예고만 (떨림·달아오름·잔상·꼬리 없음)."""
    import origin
    import origin_fx
    import effects
    import sprites
    if not self.alive:
        return
    x, y = int(self.x) // 2 * 2, int(self.y) // 2 * 2
    if not self.hidden:
        origin_fx.floor_glow(self, origin.floor_at(self.room, self.x, self.y + 4), 0.0)
        effects.draw_loop(self.aura_name(), x, y, self.time, flip=self.face_dir < 0)

    def blade(b):
        if b.mode in ('stuck', 'gone'):
            return
        sprites.draw(sprites.origin_blade(b.angle), 1, int(b.x) // 2 * 2, int(b.y) // 2 * 2, 1)
    if weapons:
        for b in self.blades:
            if b.home:
                blade(b)
    if not self.hidden:
        name, n = self._frame()
        sprites.draw(name, n, x, y, self.face_dir)
    if weapons:
        for b in self.blades:
            if not b.home:
                blade(b)
    self._draw_telegraphs()


def _is_fx(o):
    t = type(o)
    return t.__name__ in FX_DROP or t.__module__ in FX_MODULES


def grab_three(s, b):
    """full, bare, plain (PIL RGB)."""
    import game_world
    import origin
    full = s.grab()
    saved = [list(layer) for layer in game_world.world]
    fx_was = origin.BLADE_FX
    origin.BLADE_FX = False                     # 위험물(꽂힌 검·낙하·대검)이 스스로 그리는 연출도 빼고 그린다
    try:
        for li, layer in enumerate(game_world.world):
            if li == game_world.LAYER_EFFECT:
                layer[:] = [o for o in layer if type(o).__name__ in HAZARDS or type(o).__name__ == 'Mark']
            elif li != game_world.LAYER_UI:
                layer[:] = [o for o in layer if not _is_fx(o)]
        b.draw = types.MethodType(bare_draw, b)
        bare = s.grab()
        game_world.world[game_world.LAYER_EFFECT][:] = [o for o in game_world.world[game_world.LAYER_EFFECT]
                                                        if type(o).__name__ not in HAZARDS]
        b.draw = types.MethodType(lambda self: bare_draw(self, weapons=False), b)
        plain = s.grab()
    finally:
        origin.BLADE_FX = fx_was
        for layer, keep in zip(game_world.world, saved):
            layer[:] = keep
        del b.draw
    return full, bare, plain


def _mask(a, b_):
    import numpy as np
    d = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b_, dtype=np.int16)).sum(axis=2)
    return d > DIFF


def _warn_yellow(img):
    """예고 노랑(config.FALL_WARN_COLOR 둘레) 픽셀: 붉은·초록이 높고 파랑이 낮다. 진홍(초록 낮음)·흰색(파랑 높음)은 아니다."""
    import numpy as np
    a = np.asarray(img, dtype=np.int16)
    r, g, bl = a[..., 0], a[..., 1], a[..., 2]
    return (r > 120) & (g > 90) & (g > r * 0.55) & (bl < g * 0.75)


def analyse(full, bare, plain):
    """(이펙트 넓이 %, 무기 수, 맨몸 무기 수)."""
    import numpy as np
    from scipy import ndimage
    fx = _mask(full, bare)
    wpn = _mask(bare, plain) & ~_warn_yellow(bare)            # 위험물이 그리는 노란 예고(떨어질 자리 등)는 무기가 아니다
    area = float(fx.mean() * 100.0)
    lab, n = ndimage.label(ndimage.binary_dilation(wpn, iterations=3))
    weapons = bare_n = 0
    for k in range(1, n + 1):
        comp = lab == k
        if comp.sum() < 60:
            continue
        weapons += 1
        ys, xs = np.nonzero(comp)
        y0, y1 = max(0, ys.min() - RING - 2), min(comp.shape[0], ys.max() + RING + 3)
        x0, x1 = max(0, xs.min() - RING - 2), min(comp.shape[1], xs.max() + RING + 3)
        sub = comp[y0:y1, x0:x1]
        ring = ndimage.binary_dilation(sub, iterations=RING) & ~ndimage.binary_dilation(sub, iterations=CORE)
        if int((fx[y0:y1, x0:x1] & ring).sum()) < NEED:
            bare_n += 1
    return area, weapons, bare_n


def fx_names():
    """지금 이펙트 층에 살아 있는 것의 이름 (시트 이름이 있으면 시트 이름)."""
    import game_world
    out = {}
    for li, layer in enumerate(game_world.world):
        for o in layer:
            if li != game_world.LAYER_EFFECT and not _is_fx(o):
                continue
            if type(o).__name__ in HAZARDS or type(o).__name__ == 'Later':
                continue
            nm = getattr(o, 'name', None) or getattr(o, 'sheet', None) or type(o).__name__
            if not isinstance(nm, str):
                nm = type(o).__name__
            out[nm] = out.get(nm, 0) + 1
    return out


def _settled(b):
    if b.state == 'ATTACK':
        return False
    if any(not bl.home for bl in b.blades):
        return False
    return not any(N1._hz(h) for h in ('StuckBlade', 'Chunk', 'GreatBlade', 'Meteor', 'QiWave'))


def measure_pattern(s, pattern, out_dir, tag):
    from PIL import Image, ImageDraw
    from x4_shots import label, sheet
    phase, gap, moments = N1.ORIGIN_PLAN[pattern]
    st, b = N1._origin_setup(s, phase, gap, 30)
    import origin
    if pattern not in origin.PATTERNS:
        return None
    if pattern == 'burst':
        b.self_gauge = 100.0
    b.start_pattern(pattern)
    w = b._windup_time()
    hit_cond = moments[1][1] or moments[0][1]
    N1._until(s, lambda: b.attack_time >= w - 0.12 or b.state != 'ATTACK', 900)
    cx0 = (b.x + s.p.x) / 2
    rows, tiles = [], []
    hit_frame = None
    frame = 0
    t_end = None
    while frame < int((CAP + 0.2) * 60):
        warn_over = b.attack_time >= w or b.state != 'ATTACK'
        if hit_frame is None and hit_cond(b):
            hit_frame = frame
        full, bare, plain = grab_three(s, b)
        area, nw, nb = analyse(full, bare, plain)
        in_win = warn_over and t_end is None
        rec = dict(f=frame, t=round(b.attack_time, 3), area=round(area, 3), weapons=nw, bare=nb, win=in_win,
                   hit=hit_frame is not None and frame - hit_frame)
        if hit_frame is not None and frame - hit_frame in (30, 31):
            rec['after_hit'] = fx_names()
        rows.append(rec)
        img = N1._crop(s, full, cx0, s.p.y, TW, TH, up=0.74)
        tiles.append((img, rec))
        if warn_over and _settled(b) and t_end is None:
            t_end = frame
        if t_end is not None and hit_frame is not None and frame >= hit_frame + 34 and frame >= t_end + 6:
            break
        s.step(2)
        frame += 2
    win = [r for r in rows if r['win'] and r['weapons'] > 0]
    allwin = [r for r in rows if r['win']]
    ah = next((r for r in rows if 'after_hit' in r), None)
    res = dict(pattern=pattern, frames=len(allwin), bare_frames=sum(1 for r in win if r['bare'] > 0),
               weapon_frames=len(win),
               area_max=max((r['area'] for r in allwin), default=0.0), area_min=min((r['area'] for r in allwin), default=0.0),
               area_max_t=max(allwin, key=lambda r: r['area'])['t'] if allwin else None,
               area_min_t=min(allwin, key=lambda r: r['area'])['t'] if allwin else None,
               after_hit=ah and ah['after_hit'], after_hit_area=ah and ah['area'], rows=rows)
    labelled = []
    for img, r in tiles:
        img = img.copy()
        d = ImageDraw.Draw(img)
        if r['win'] and r['bare'] > 0:
            d.rectangle((0, 0, TW - 1, TH - 1), outline=(255, 40, 40), width=4)
        if 'after_hit' in r:
            d.rectangle((4, 4, TW - 5, TH - 5), outline=(255, 230, 60), width=4)
        word = '맨몸' if r['win'] and r['bare'] > 0 else ('예고' if not r['win'] and r['f'] < (t_end or 9e9) else '')
        labelled.append(label(img, f"{tag} {pattern} f{r['f']} t{r['t']:.2f} 이펙트{r['area']:.1f}% {word}"))
    sheet(labelled, 8, os.path.join(out_dir, f'N2_{tag}_{pattern}.png'))
    return res


def measure(a):
    import options
    from x4_shots import Shooter
    import e3_shots as E3
    s = Shooter(a.display)
    E3._install_clock(s)
    options.test_mode = True
    raw = os.path.join(a.review, 'n2_raw')
    os.makedirs(raw, exist_ok=True)
    path = os.path.join(raw, f'{a.tag}_metrics.json')
    data = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    for p in a.pattern or PATTERNS:
        random.seed(11)
        r = measure_pattern(s, p, a.review, a.tag)
        if r is None:
            continue
        data[p] = r
        print(f"{a.tag} {p:<11} 구간 {r['frames']:3d}장  검만 {r['bare_frames']:3d}/{r['weapon_frames']:3d}  "
              f"넓이 {r['area_min']:.2f}~{r['area_max']:.2f}%  닿은 뒤 0.5초 {r['after_hit_area']}% {r['after_hit']}", flush=True)
        json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    s.close()


def table(a):
    raw = os.path.join(a.review, 'n2_raw')
    tags = a.tags.split(',')
    data = {t: json.load(open(os.path.join(raw, f'{t}_metrics.json'), encoding='utf-8')) for t in tags
            if os.path.exists(os.path.join(raw, f'{t}_metrics.json'))}
    print('| 패턴 | 검만 떠 있는 장 (' + ' → '.join(tags) + ') | 넓이 최소~최대 % | 닿은 뒤 0.5초 넓이 % |')
    print('|---|---|---|---|')
    for p in PATTERNS:
        cells = [data[t].get(p) for t in tags if t in data]
        if not any(cells):
            continue

        def f(c, k):
            return '-' if c is None else c[k]
        bare = ' → '.join('-' if c is None else f"{c['bare_frames']}/{c['weapon_frames']}" for c in cells)
        area = ' → '.join('-' if c is None else f"{c['area_min']:.1f}~{c['area_max']:.1f}" for c in cells)
        ah = ' → '.join('-' if c is None else str(c['after_hit_area']) for c in cells)
        print(f'| {p} | {bare} | {area} | {ah} |')
    for t in tags:
        for p in PATTERNS:
            c = data.get(t, {}).get(p)
            if c:
                print(t, p, '닿은 뒤 0.5초:', c['after_hit'])


def cutin(a):
    """N2_cutin.png: 궁극기 멈춤 안의 눈 띠 (화면 전체를 반으로 줄임). 윗줄 = 처음(온전히, 대검), 아랫줄 = 두 번째(짧게, 오버로드)."""
    import options
    import effects
    from x4_shots import Shooter, label, sheet
    import e3_shots as E3
    s = Shooter(a.display)
    E3._install_clock(s)
    options.test_mode = True
    random.seed(11)
    st, b = N1._origin_setup(s, 3, 430)
    tiles = []
    for name, word in (('greatblade', '처음 · 대검'), ('burst', '두 번째 · 오버로드')):
        if name == 'burst':
            b.self_gauge = 100.0
        b.start_pattern(name)
        total = effects.hit_stop_left
        for i in range(6):
            img = s.grab()
            k = 1.0 - effects.hit_stop_left / max(total, 1e-3)
            tiles.append(label(img.resize((img.width // 2, img.height // 2)), f'{word} 멈춤 {k * 100:.0f}% ({total:.2f}초)'))
            s.step(4)
        N1._until(s, lambda: b.state != 'ATTACK', 900)
        s.step(30)
    sheet(tiles, 6, os.path.join(a.review, 'N2_cutin.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('measure', 'table', 'cutin'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--tags', default='before,after')
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--pattern', nargs='*')
    a = ap.parse_args()
    {'measure': measure, 'table': table, 'cutin': cutin}[a.what](a)


if __name__ == '__main__':
    main()
