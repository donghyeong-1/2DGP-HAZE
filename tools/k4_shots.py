"""K4 확인 촬영: 철파이프·건틀릿 궁극기 이펙트, 건틀릿 평타 이펙트, 주인공 둘레 빛(오라 없음/있음)을 실제 창에서 찍는다.

사용자(12/09): "파이프 건틀릿 하이퍼 다시 수정 파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임." / "건틀릿 평타 이펙트 추가" /
"주인공 오라가 안나올 때 주변에 광원 효과는 안나오도록 수정."
고치기 전과 뒤를 같은 시드·같은 자리로 찍어 shots/k4/<tag>/에 원본을 남기고(grab), 두 벌을 모아 비교판을 만든다(board).
게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter). 설정·저장 파일은 임시 폴더로 돌린다.

  python tools/k4_shots.py grab --tag before --display 2     # 고치기 전 (커밋 전 코드에서 한 번)
  python tools/k4_shots.py grab --tag after --display 2      # 고친 뒤
  python tools/k4_shots.py board                             # shots/review/K4_*.png
  python tools/k4_shots.py perf --display 2                  # 궁극기 동안 한 프레임 그리기 시간 (글로 출력)
  python tools/k4_shots.py grab --tag after --only pipe      # 일부만 (pipe, fists, basic, pool)

K4-fix (12/10): --fix면 원본을 shots/k4fix/<tag>/에 두고 비교판은 shots/review/K4fix_*.png. 내려찍기 앞뒤(휘두름~분출)는 매 프레임,
솟구침·머무름은 화면 전체(1920x1080)도 남긴다(쳐든 파이프 끝이 화면 위에서 잘리는지). pipehigh = 주인공이 화면 높이(공중 260px)에서 쓴 철파이프.
  python tools/k4_shots.py grab --fix --tag after --only pipe,pipehigh,fists --display 2
  python tools/k4_shots.py board --fix
"""
import argparse
import glob
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from x4_shots import Shooter, label, sheet  # noqa: E402

DT = 1 / 60
BASE = os.path.join(ROOT, 'shots', 'k4')
REVIEW = os.path.join(ROOT, 'shots', 'review')
FIX = False
FOES = (260, 420, -300)


def _room(s, wid, gauge=95):
    import y3_shots
    random.seed(7)
    p = y3_shots._room(s, wid)
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    return p


def _spawn(s, kind, dx, dy=0.0, hp=10 ** 5):
    e = s.spawn(kind, dx, dy)
    e.hp = e.max_hp = hp
    return e


def _cast(s, p, aim=(600, 50)):
    for _ in range(3):
        p.request_enhance()
        s.step(1)
    s.mouse_at(p.x + aim[0], p.y + aim[1])
    s.press()
    s.step(1)
    s.release()


def _phase(p):
    u = p.active_ult
    return getattr(u, 'phase', '-') if u is not None else 'end'


def _band(s, img, x, floor, w=1920, h=720, up=0.8):
    sx, sy = s.screen_of(x, floor)
    top = max(0, min(s.H - h, sy - int(h * up)))
    left = max(0, min(s.W - w, sx - w // 2))
    return img.crop((left, top, left + w, top + h))


def _save(img, tag, name):
    d = os.path.join(BASE, tag)
    os.makedirs(d, exist_ok=True)
    img.save(os.path.join(d, name + '.png'))


FINE = ('swing', 'contact', 'slam')       # K4-fix: 이 단계와 그 뒤 wave 첫 FINE_WAVE 프레임은 매 프레임 저장 (<이름>_f_NNN_<단계>)
FINE_WAVE = 14
FULL = ('rise', 'hang', 'swing', 'contact')   # 화면 전체 저장 (<이름>_full_NNN_<단계>)


def ult(s, tag, wid, every=4, name=None, lift=0):
    """궁극기 하나 전체: every 프레임마다 바닥 기준 띠(1920x720)를 저장한다. 이름: <wid>_NNN_<단계>.
    lift면 주인공을 그만큼 공중에 띄운 채 쓴다(화면 높은 곳에서 쓴 경우)."""
    name = name or wid
    p = _room(s, wid)
    floor = p.y
    for dx in FOES:
        _spawn(s, 'guard', dx)
    s.step(20)
    for f in glob.glob(os.path.join(BASE, tag, f'{name}_*.png')):
        os.remove(f)
    if lift:
        p.y += lift
        p.vy = 0.0
    _cast(s, p)
    n = 0
    x0 = p.x + 60
    wave_n = 0
    while n < 60 * 5:
        ph = _phase(p)
        if FIX and wid == 'gauntlet' and (ph in ('hush', 'fall') and n % 2 == 0 or ph == 'wave' and wave_n < 8):
            wave_n += ph == 'wave'
            _save(s.grab(), tag, f'{name}_full_{n:03d}_{ph}')
        if FIX and wid == 'pipe':
            img = s.grab()
            if ph in FINE or (ph == 'wave' and wave_n < FINE_WAVE):
                wave_n += ph == 'wave'
                _save(_band(s, img, x0, floor), tag, f'{name}_f_{n:03d}_{ph}')
            if ph in FULL and n % 2 == 0:
                _save(img, tag, f'{name}_full_{n:03d}_{ph}')
        if n % every == 0:
            _save(_band(s, s.grab(), x0, floor), tag, f'{name}_{n:03d}_{ph}')
        if ph == 'end' and n > 30:
            for k in range(2):
                s.step(every)
                n += every
                _save(_band(s, s.grab(), x0, floor), tag, f'{name}_{n:03d}_end')
            break
        s.step(1)
        n += 1
    print(name, tag, '프레임', n)


def basic(s, tag):
    """건틀릿 평타: 1·2·3타(오른쪽), 1·3타(오른쪽 위 대각), 차징 돌진. 타마다 0, 2, 4, 6, 9, 12 프레임 뒤를 잘라 둔다(500x360, 1배)."""
    import config
    p = _room(s, 'gauntlet', gauge=30)
    floor = p.y
    _spawn(s, 'guard', 230)
    p.gauge.value = 30
    p.gauge.zone = p.gauge._zone_of(30)
    s.step(20)
    for f in glob.glob(os.path.join(BASE, tag, 'basic_*.png')):
        os.remove(f)

    def shoot(label_, aim):
        x0, y0 = p.x, floor
        s.mouse_at(p.x + aim[0], p.center[1] + aim[1])
        s.press()
        got = 0
        for n in range(14):
            if n in (0, 2, 4, 6, 9, 12):
                img = s.grab()
                sx, sy = s.screen_of(x0 + 70, y0)
                img.crop((sx - 250, sy - 300, sx + 250, sy + 60)).save(os.path.join(BASE, tag, f'basic_{label_}_{n:02d}.png'))
                got += 1
            s.step(1)
            if n == 0:
                s.release()
    os.makedirs(os.path.join(BASE, tag), exist_ok=True)
    s.step(40)
    for combo in (1, 2, 3):
        shoot(f'r{combo}', (400, 0))
        s.step(int(config.GAUNTLET_PUNCH_COOLDOWN[combo - 1] * 60) - 13 + 2)
    s.step(60)
    for combo in (1, 2, 3):
        shoot(f'u{combo}', (300, 300))
        s.step(int(config.GAUNTLET_PUNCH_COOLDOWN[combo - 1] * 60) - 13 + 2)
    s.step(60)
    for combo in (1, 2, 3):                                           # 각성 구간 (색 규칙)
        p.gauge.value = 70
        p.gauge.zone = p.gauge._zone_of(70)
        shoot(f'a{combo}', (400, 0))
        s.step(int(config.GAUNTLET_PUNCH_COOLDOWN[combo - 1] * 60) - 13 + 2)
    print('평타', tag)


def pool(s, tag):
    """주인공 둘레 빛: 노멀(오라 없음) / 각성(오라 있음) / 강화1 / 페이드를 어두운 방에서. 둘레 900x500."""
    import config
    p = _room(s, 'pipe', gauge=30)
    for label_, g, enh in (('normal', 30, False), ('awake', 70, False), ('fade', 10, False), ('enh1', 30, True)):
        p.gauge.value = g
        p.gauge.zone = p.gauge._zone_of(g)
        p.gauge.enhance_level = 1 if enh else 0
        p.gauge.enhance_timer = 99.0 if enh else 0.0
        s.step(30)
        p.gauge.value = g
        p.gauge.zone = p.gauge._zone_of(g)
        img = s.grab()
        sx, sy = s.screen_of(p.x, p.y)
        img.crop((sx - 450, sy - 380, sx + 450, sy + 120)).save(os.path.join(BASE, tag, f'pool_{label_}.png'))
    p.gauge.enhance_level, p.gauge.enhance_timer = 0, 0.0
    del config
    print('빛', tag)


def grab(s, tag, only):
    os.makedirs(os.path.join(BASE, tag), exist_ok=True)
    if 'pipe' in only:
        ult(s, tag, 'pipe')
    if 'pipehigh' in only:
        ult(s, tag, 'pipe', name='pipehigh', lift=260)
    if 'fists' in only:
        ult(s, tag, 'gauntlet')
    if 'basic' in only:
        basic(s, tag)
    if 'pool' in only:
        pool(s, tag)


def perf(s):
    import assets
    import game_world
    import play_mode
    from pico2d import clear_canvas
    assets.preload(sounds=False)
    code = compile(s.draw_src + '\ndraw()', 'draw', 'exec')
    for wid in ('pipe', 'gauntlet'):
        p = _room(s, wid)
        for dx in (240, 330, 420, 510, -260, -360, -460, 600):
            _spawn(s, 'guard', dx)
        s.step(20)
        _cast(s, p)
        ns = dict(play_mode.__dict__)
        ns['update_canvas'] = lambda: None
        ns['clear_canvas'] = lambda: None
        ts, objs = [], []
        for n in range(60 * 6):
            s.step(1)
            clear_canvas()
            t0 = time.perf_counter()
            exec(code, ns)
            ts.append((time.perf_counter() - t0) * 1000)
            objs.append(sum(len(layer) for layer in game_world.world))
            if _phase(p) == 'end' and n > 30:
                break
        ts.sort()
        print(f'{wid}: 프레임 {len(ts)}, 객체 최대 {max(objs)}, 그리기 평균 {sum(ts) / len(ts):.1f}ms, '
              f'95% {ts[int(len(ts) * 0.95)]:.1f}ms, 최대 {ts[-1]:.1f}ms, 16.7ms 넘은 프레임 {sum(1 for t in ts if t > 16.7)}')


# ----- 비교판 -----
def _frames(tag, prefix):
    """띠 그림만 (<이름>_NNN_<단계>). K4-fix의 매 프레임(_f_)·화면 전체(_full_)는 뺀다."""
    return sorted(f for f in glob.glob(os.path.join(BASE, tag, prefix + '_*.png'))
                  if os.path.basename(f)[len(prefix) + 1:len(prefix) + 4].isdigit())


def _open(path, size=None):
    from PIL import Image
    im = Image.open(path).convert('RGB')
    return im.resize(size) if size else im


def board_strip(wid, out, cols=6):
    """전(위 묶음)·후(아래 묶음) 연속 사진. 한 칸은 띠(1920x720)를 절반(960x360)으로."""
    tiles = []
    for tag in ('before', 'after'):
        fs = _frames(tag, wid)
        for f in fs:
            n, ph = os.path.basename(f)[:-4].split('_')[1:3]
            tiles.append(label(_open(f, (960, 360)), f'{"전" if tag == "before" else "후"} t={int(n) / 60:.2f}s {ph}'))
        while len(tiles) % cols:
            from PIL import Image
            tiles.append(Image.new('RGB', tiles[0].size, (20, 20, 20)))
    if tiles:
        sheet(tiles, cols, os.path.join(out, out_name(wid)))


def out_name(wid):
    if FIX:
        return {'pipe': 'K4fix_pipe_strip.png', 'gauntlet': 'K4fix_gauntlet_strip.png'}[wid]
    return {'pipe': 'K4_pipe_strip.png', 'gauntlet': 'K4_gauntlet_strip.png'}[wid]


def board_basic(out):
    tiles = []
    for tag in ('before', 'after'):
        for key in ('r1', 'r2', 'r3', 'u1', 'u3', 'a3'):
            for n in (0, 2, 4, 6, 9):
                f = os.path.join(BASE, tag, f'basic_{key}_{n:02d}.png')
                if os.path.exists(f):
                    tiles.append(label(_open(f), f'{"전" if tag == "before" else "후"} {key} +{n}f'))
    if tiles:
        sheet(tiles, 5, os.path.join(out, 'K4_gauntlet_basic.png'))


def board_pool(out):
    tiles = []
    for tag in ('before', 'after'):
        for key in ('normal', 'fade', 'awake', 'enh1'):
            f = os.path.join(BASE, tag, f'pool_{key}.png')
            if os.path.exists(f):
                aura = '오라 없음' if key == 'normal' else '오라 있음'
                tiles.append(label(_open(f), f'{"전" if tag == "before" else "후"} {key} ({aura})'))
    if tiles:
        sheet(tiles, 4, os.path.join(out, 'K4_pool.png'))


def method_compare(out, plab):
    """제작 방법 비교: 철파이프 마무리의 내려찍는 호를 (가) fxkit 스미어 / (다) PixelLab vfx_workbench heavy_slash로 만들어
    게임 화면(고치기 전 촬영의 끝 장면) 위에 원래 크기(2배 최근접)로 나란히. plab = PixelLab에서 내려받은 시트(320x474 칸, 4열)."""
    import json
    import numpy as np
    from PIL import Image
    bg = _open(sorted(_frames('before', 'pipe'))[0])
    hit = (1380, 576)                                                   # 찍은 자리 (띠 그림 좌표)

    def put(base, cell, light, pivot):
        b = np.asarray(base, np.float32)
        cw, ch = cell.size
        x0, y0 = hit[0] - pivot[0] * 2, hit[1] - pivot[1] * 2
        if light is not None:
            la = np.asarray(light.resize((cw * 2, ch * 2), Image.NEAREST), np.float32)
            sl = b[max(0, y0):y0 + ch * 2, max(0, x0):x0 + cw * 2]
            la = la[max(0, -y0):max(0, -y0) + sl.shape[0], max(0, -x0):max(0, -x0) + sl.shape[1]]
            sl += la[..., :3] * (la[..., 3:4] / 255.0) * 0.85
            np.clip(b, 0, 255, out=b)
        img = Image.fromarray(b.astype(np.uint8))
        big = cell.resize((cw * 2, ch * 2), Image.NEAREST)
        img.paste(big, (x0, y0), big)
        return img
    info = json.load(open(os.path.join(ROOT, 'assets', 'effects', 'k4-pipe-arc.json'), encoding='utf-8')) if os.path.exists(
        os.path.join(ROOT, 'assets', 'effects', 'k4-pipe-arc.json')) else None
    import make_fx_k4 as K
    meta, create, _ = K.COLOR['k4-pipe-arc']
    import fxkit
    fr = fxkit.render(meta, create)
    del info
    sheet_p = Image.open(plab).convert('RGBA')
    pw, ph = 320, 474

    def pcell(i):
        return sheet_p.crop(((i % 4) * pw, (i // 4) * ph, (i % 4 + 1) * pw, (i // 4 + 1) * ph))
    tiles = []
    for i, j, title in ((4, 1, '휘두름'), (6, 3, '찍힘'), (9, 6, '흩어짐')):
        a = put(bg, fr[i][0], fr[i][1], meta['origin'])
        b = put(bg, pcell(j), None, (170, 400))
        tiles.append(label(a, f'(가) fxkit 스미어 {title} (f{i})'))
        tiles.append(label(b, f'(다) PixelLab heavy_slash {title} (f{j})'))
    sheet(tiles, 2, os.path.join(out, 'K4_method_compare.png'))


# 원래 크기 자르기: (이름, 띠 그림 이름 접두, 자를 상자 (띠 좌표), 전·후 장 번호들)
CROPS = (('finale', 'pipe', (600, 60, 1920, 720), ('080', '088', '096')),
         ('flurry_hit', 'pipe', (60, 260, 1400, 720), ('036', '044')),
         ('giant_fist', 'gauntlet', (300, 0, 1700, 720), ('112', '120')),
         ('fists_barrage', 'gauntlet', (300, 300, 1400, 640), ('060', '092')))


def board_crops(out):
    """마무리 순간·난무 타격·거대한 주먹을 원래 크기(줄이지 않음)로 전·후 나란히: K4_crop_<이름>.png."""
    for name, wid, box, nums in CROPS:
        tiles = []
        for n in nums:
            for tag in ('before', 'after'):
                fs = [f for f in _frames(tag, wid) if os.path.basename(f).split('_')[1] == n]
                if fs:
                    tiles.append(label(_open(fs[0]).crop(box), f'{"전" if tag == "before" else "후"} {wid} {n}f'))
        if tiles:
            sheet(tiles, 2, os.path.join(out, f'K4_crop_{name}.png'))


def board_family(out):
    """새 시트를 이미 있는 그림(타격 불꽃 hit-*, 휘두르기 초승달, 쌍권총 기탄포, DashStreak 실제 화면)과 한 판에 원래 크기(2배 최근접)로."""
    import json
    import numpy as np
    from PIL import Image
    eff = os.path.join(ROOT, 'assets', 'effects')

    def frame(name, i, variant=0, tint=None):
        info = json.load(open(os.path.join(eff, name + '.json'), encoding='utf-8'))
        img = Image.open(os.path.join(eff, name + '.png')).convert('RGBA')
        fw, fh = info['frameSize']
        cols = info['columns']
        if tint is not None:                                            # 두 겹 시트: 회색 줄에 색을 곱하고 흰 심을 얹는다
            v = info['tint']
            body = np.asarray(img.crop((i * fw, variant * fh, (i + 1) * fw, (variant + 1) * fh)), np.float32)
            body[..., :3] *= np.array(tint, np.float32) / 255.0
            im = Image.fromarray(body.astype(np.uint8), 'RGBA')
            core = img.crop((i * fw, (variant + v) * fh, (i + 1) * fw, (variant + v + 1) * fh))
            im.alpha_composite(core)
        else:
            n = info['frames'] // info.get('variants', 1)
            k = variant * n + i
            im = img.crop(((k % cols) * fw, (k // cols) * fh, (k % cols + 1) * fw, (k // cols + 1) * fh))
        im = im.resize((fw * 2, fh * 2), Image.NEAREST)
        bg = Image.new('RGBA', im.size, (12, 16, 24, 255))
        bg.alpha_composite(im)
        return bg.convert('RGB')
    items = [('k4-slash f2', frame('k4-slash', 2, 0)), ('k4-slash f3 v3', frame('k4-slash', 3, 3)),
             ('k4-cut-mark f3', frame('k4-cut-mark', 3, 1)), ('k4-punch 3타 f2', frame('k4-punch', 2, 32, (46, 230, 214))),
             ('k4-fist f3', frame('k4-fist', 3, 0)), ('k4-pipe-arc f5', frame('k4-pipe-arc', 5)),
             ('k4-pipe-erupt f5', frame('k4-pipe-erupt', 5)), ('k4-giant-fist f6', frame('k4-giant-fist', 6)),
             ('hit-normal f2', frame('hit-normal', 2)), ('pipe-slash f2 (초승달)', frame('pipe-slash', 2)),
             ('ki-lance f2 (기탄포)', frame('ki-lance', 2))]
    fl = [f for f in _frames('after', 'pipe') if os.path.basename(f).split('_')[1] == '040']
    if fl:
        items.append(('DashStreak (실제 화면, 난무)', _open(fl[0]).crop((300, 200, 1300, 720))))
    tiles = [label(im, t) for t, im in items]
    W, H = max(t.width for t in tiles), max(t.height for t in tiles)
    padded = []
    for t in tiles:                                                     # 크기가 다른 칸은 줄이지 않고 같은 칸에 왼쪽 위로 놓는다
        c = Image.new('RGB', (W, H), (20, 20, 20))
        c.paste(t, (0, 0))
        padded.append(c)
    sheet(padded, 4, os.path.join(out, 'K4_family.png'))


# ----- K4-fix 비교판 (원래 크기, 줄이지 않음) -----
def _by_phase(tag, prefix):
    """[(장 번호, 단계, 경로)] (띠 그림만, 매 프레임·전체 화면 제외)."""
    out = []
    for f in _frames(tag, prefix):
        parts = os.path.basename(f)[:-4].split('_')
        if len(parts) == 3 and parts[1].isdigit():
            out.append((int(parts[1]), parts[2], f))
    return out


def _pick(tag, prefix, phase, k=0):
    fs = [f for f in _by_phase(tag, prefix) if f[1] == phase]
    return fs[min(k, len(fs) - 1)] if fs else None


def _tag_name(tag):
    return '전' if tag == 'before' else '후'


def board_fix(out):
    from PIL import Image
    os.makedirs(out, exist_ok=True)
    for wid in ('pipe', 'gauntlet'):
        board_strip(wid, out)
    # 거대한 주먹 (화면 전체 높이, 원래 크기): 내려옴(정적 가운데) / 내리꽂힘 / 닿은 뒤(흑백 장면 다음)
    tiles = []
    for tag in ('before', 'after'):
        fs = sorted(glob.glob(os.path.join(BASE, tag, 'gauntlet_full_*.png')))
        hush = [f for f in fs if f.endswith('_hush.png')]
        fall = [f for f in fs if f.endswith('_fall.png')]
        wave = [f for f in fs if f.endswith('_wave.png')]
        for title, f in (('내려옴', hush[len(hush) // 2] if hush else None), ('내리꽂힘', fall[-1] if fall else None),
                         ('닿은 뒤', wave[min(3, len(wave) - 1)] if wave else None)):
            if f:
                tiles.append(label(_open(f).crop((500, 0, 1500, 1080)), f'{_tag_name(tag)} {title} {os.path.basename(f)[14:17]}f'))
    if tiles:
        sheet(tiles, 3, os.path.join(out, 'K4fix_giant_fist.png'))
    # 난타
    tiles = []
    for tag in ('before', 'after'):
        bar = [f for f in _by_phase(tag, 'gauntlet') if f[1] == 'barrage']
        for k in (len(bar) // 3, len(bar) * 2 // 3, len(bar) - 1):
            if bar:
                f = bar[k]
                tiles.append(label(_open(f[2]).crop((300, 300, 1400, 640)), f'{_tag_name(tag)} 난타 {f[0]}f'))
    if tiles:
        sheet(tiles, 3, os.path.join(out, 'K4fix_barrage.png'))
    # 철파이프 마무리: 휘두름 마지막부터 매 프레임 (전·후 줄)
    rows = []
    for tag in ('before', 'after'):
        fs = sorted(glob.glob(os.path.join(BASE, tag, 'pipe_f_*.png')))
        swing = [f for f in fs if f.endswith('_swing.png')]
        start = fs.index(swing[-1]) if swing else 0
        pick = fs[start:start + 10]
        rows.append([label(_open(f).crop((700, 60, 1700, 720)),
                           f'{_tag_name(tag)} {os.path.basename(f)[7:10]}f {os.path.basename(f)[11:-4]}') for f in pick])
    if rows and all(rows):
        n = max(len(r) for r in rows)
        tiles = []
        for r in rows:
            tiles += r + [Image.new('RGB', r[0].size, (20, 20, 20))] * (n - len(r))
        sheet(tiles, n // 2, os.path.join(out, 'K4fix_pipe_finale.png'))
    # 쳐든 파이프 (화면 전체를 반으로): 보통 / 높은 곳, 전·후
    tiles = []
    for prefix in ('pipe', 'pipehigh'):
        for tag in ('before', 'after'):
            fs = sorted(glob.glob(os.path.join(BASE, tag, prefix + '_full_*.png')))
            hang = [f for f in fs if f.endswith('_hang.png')]
            for f in (hang[len(hang) // 2] if hang else None, hang[-1] if hang else None):
                if f:
                    tiles.append(label(_open(f, (960, 540)), f'{_tag_name(tag)} {prefix} 화면 전체 1/2 {os.path.basename(f)[-12:-4]}'))
    if tiles:
        sheet(tiles, 4, os.path.join(out, 'K4fix_pipe_raise.png'))


def board(out):
    if FIX:
        board_fix(out)
        return
    os.makedirs(out, exist_ok=True)
    for wid in ('pipe', 'gauntlet'):
        board_strip(wid, out)
    board_basic(out)
    board_pool(out)
    board_crops(out)
    board_family(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('scene', choices=('grab', 'board', 'perf', 'method'))
    ap.add_argument('--plab', help='method: PixelLab에서 내려받은 시트')
    ap.add_argument('--tag', default='after')
    ap.add_argument('--only', default='pipe,fists,basic,pool')
    ap.add_argument('--out', default=REVIEW)
    ap.add_argument('--display', type=int)
    ap.add_argument('--fix', action='store_true', help='K4-fix: shots/k4fix, K4fix_* 비교판')
    a = ap.parse_args()
    global BASE, FIX
    if a.fix:
        FIX = True
        BASE = os.path.join(ROOT, 'shots', 'k4fix')
    if a.scene == 'board':
        board(a.out)
        return
    if a.scene == 'method':
        method_compare(a.out, a.plab)
        return
    s = Shooter(a.display)
    try:
        if a.scene == 'grab':
            grab(s, a.tag, a.only.split(','))
        else:
            perf(s)
    finally:
        s.close()


if __name__ == '__main__':
    main()
