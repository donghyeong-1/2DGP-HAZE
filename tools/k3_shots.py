"""K3 확인 촬영: 철파이프 궁극기(새 마무리)와 건틀릿 궁극기 '천 개의 주먹'을 실제 창에서 찍어 비교판을 만든다.

사용자(12/09): "파이프, 건틀릿 지금 대쉬 처형이랑 비슷한 느낌이거나 너무 단조로움."
게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter). 설정·저장 파일은 임시 폴더로 돌린다.
창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드를 고정해 전·후를 같게 찍는다. 결과는 shots/review/K3_*.png.

  python tools/k3_shots.py all                 # 비교판 모두
  python tools/k3_shots.py strip               # K3_pipe_strip.png, K3_gauntlet_strip.png (0.1초 간격, 절반 크기)
  python tools/k3_shots.py before_after        # K3_before_after.png (되돌림 값 'cut'·'meteor'와 지금)
  python tools/k3_shots.py vs_dash             # K3_vs_dash.png (대시 3타 처형 / 철파이프 / 건틀릿의 가장 센 순간)
  python tools/k3_shots.py crops               # K3_crop_*.png (주먹·거대한 주먹·기둥·베인 자국, 1배)
  python tools/k3_shots.py boss                # K3_boss.png (크래셔·아크)
  python tools/k3_shots.py flash               # K3_reduce_flash.png (섬광 줄이기 켬/끔)
  python tools/k3_shots.py scenes              # K3_scenes.png (공중 시전·적 하나·적 없음)
  python tools/k3_shots.py perf                # 난타 중 객체 수와 한 장 그리는 시간 (글로 출력)
"""
import argparse
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from x4_shots import Shooter, crop_around, label, sheet  # noqa: E402

DT = 1 / 60
NAMES = {'pipe': '철파이프', 'gauntlet': '건틀릿'}


def _room(s, wid, gauge=95):
    """연습장(평평한 바닥)에 주인공을 세운다 (tools/y3_shots.py와 같은 방)."""
    import y3_shots
    random.seed(7)
    p = y3_shots._room(s, wid)
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    return p


def _spawn(s, kind, dx, dy=0.0, hp=10 ** 5):
    e = s.spawn(kind, dx, dy)
    e.hp = e.max_hp = hp                       # 끝까지 보려고 (피해 합은 그대로)
    return e


def _boss(s, kind, dx):
    import game_world
    import play_mode
    p = s.p
    if kind == 'ark':
        from ark import Ark
        e = Ark(p.x + dx, p.y, play_mode.room, p)
    else:
        from boss import Boss
        e = Boss(p.x + dx, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    e.hp = e.max_hp = 10 ** 6
    e.update = (lambda dt=None, _e=e: None)      # 촬영용: 패턴을 쓰지 않고 서 있는다 (궁극기가 주는 효과만 본다)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def _cast(s, p, aim=(600, 50)):
    """E 세 번 -> 좌클릭 (tests/test_ultimate.py의 cast와 같다)."""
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


def run(s, wid, foes=(260, 420, -300), air=False, boss=None, flags=None, every=6, frames=None, keys=None, single=False):
    """궁극기 하나를 돌리며 every 프레임마다 화면을 모은다. 돌려주는 것: (장면들 [(t, phase, img)], 주인공, 바닥 y, 적들, 열쇠 장면 {이름: img}).
    keys: {이름: 조건(p, u, 단계가 바뀐 첫 프레임인가)} -> 그 조건이 처음 맞는 프레임을 따로 잡는다."""
    import config
    old = {k: getattr(config, k) for k in (flags or {})}
    for k, v in (flags or {}).items():
        setattr(config, k, v)
    try:
        p = _room(s, wid)
        floor = p.y
        es = []
        if not single:
            for dx in foes:
                es.append(_spawn(s, 'guard', dx))
        else:
            es.append(_spawn(s, 'guard', foes[0]))
        if boss:
            es.append(_boss(s, boss, 420))
        s.step(20)
        if air:
            p.request_jump()
            s.step(14)
        _cast(s, p)
        shots, got = [], {}
        last = None
        n = 0
        limit = frames or 60 * 5
        while n < limit:
            ph = _phase(p)
            changed = ph != last
            last = ph
            if n % every == 0:
                shots.append((n * DT, ph, s.grab()))
            for name, cond in (keys or {}).items():
                if name not in got and cond(p, p.active_ult, changed, n):
                    got[name] = s.grab()
            if ph == 'end' and n > 30:
                for _ in range(3):
                    s.step(every)
                    n += every
                    shots.append((n * DT, 'end', s.grab()))
                break
            s.step(1)
            n += 1
        return shots, p, floor, es, got
    finally:
        for k, v in old.items():
            setattr(config, k, v)


def _band(s, img, p, floor, w=1920, h=640, up=0.78):
    """바닥 기준 띠 (주인공 위쪽을 넉넉히): 1920 x 640."""
    sx, sy = s.screen_of(p.x, floor)
    top = max(0, min(s.H - h, sy - int(h * up)))
    return img.crop((0, top, w, top + h))


def strip(s, out):
    for wid, tag in (('pipe', 'K3_pipe_strip'), ('gauntlet', 'K3_gauntlet_strip')):
        shots, p, floor, es, _ = run(s, wid)
        tiles = [label(im.resize((960, 540)), f'{NAMES[wid]} t={t:.1f}s {ph}') for t, ph, im in shots]   # 화면 전체를 절반으로
        sheet(tiles, 4, os.path.join(out, tag + '.png'))
        print(wid, '총 시간', f'{shots[-4][0]:.2f}s' if len(shots) > 4 else '?', '장면', len(shots))


def _pick(shots, n):
    """궁극기가 도는 동안의 장면에서 n개를 고르게 (끝난 뒤 장면 하나 포함)."""
    live = [x for x in shots if x[1] != 'end']
    idx = [round(i * (len(live) - 1) / (n - 2)) for i in range(n - 1)]
    return [live[i] for i in idx] + [next((x for x in shots if x[1] == 'end'), shots[-1])]


def before_after(s, out):
    rows = []
    for wid, flags, title in (('pipe', {'PIPE_ULT_FINALE': 'cut'}, '전: 철파이프 (K1 마무리)'),
                              ('pipe', {}, '후: 철파이프 (내려찍기 + 기둥)'),
                              ('gauntlet', {'ULT_GAUNTLET_STYLE': 'meteor'}, '전: 건틀릿 유성 돌진'),
                              ('gauntlet', {}, '후: 건틀릿 천 개의 주먹')):
        shots, p, floor, es, _ = run(s, wid, flags=flags)
        for t, ph, im in _pick(shots, 6):
            rows.append(label(_band(s, im, p, floor).resize((640, 213)), f'{title} t={t:.1f}s {ph}'))
    sheet(rows, 6, os.path.join(out, 'K3_before_after.png'))


def _key_pipe():
    return {'slam0': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'wave' and ch,          # 찍는 순간 (흑백 장면)
            'slam': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'wave' and getattr(u, 'phase_t', 0) >= 0.04,
            'pillars': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'wave' and getattr(u, 'phase_t', 0) > 0.2,
            'rise': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'swing' and ch,
            'marks': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'rise' and ch}


def _key_fists():
    def counter_at(k):
        return lambda p, u, ch, n: u is not None and getattr(u, 'hits', 0) >= k
    return {'early': counter_at(9), 'mid': counter_at(36), 'late': counter_at(66),
            'fall': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'fall' and getattr(u, 'phase_t', 0) > 0.06,
            'impact0': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'wave' and ch,
            'impact': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'wave' and getattr(u, 'phase_t', 0) >= 0.04,
            'wave': lambda p, u, ch, n: u is not None and getattr(u, 'phase', '') == 'wave' and getattr(u, 'phase_t', 0) > 0.18}


def vs_dash(s, out):
    import y3_shots
    random.seed(7)
    dash = y3_shots.shoot_exec(s, 'pipe', every=3, count=10)
    tiles = [dash[i] for i in (1, 3, 5)]
    tiles = [t.resize((t.width * 640 // t.width, t.height * 640 // t.width)) for t in tiles]
    _, p, floor, es, got = run(s, 'pipe', keys=_key_pipe())
    for k in ('rise', 'slam', 'pillars'):
        if k in got:
            tiles.append(label(_band(s, got[k], p, floor, w=1920, h=1040, up=0.86).resize((640, 347)), f'철파이프 궁극기: {k}'))
    _, p, floor, es, got = run(s, 'gauntlet', keys=_key_fists())
    for k in ('late', 'fall', 'impact'):
        if k in got:
            tiles.append(label(_band(s, got[k], p, floor, w=1920, h=1040, up=0.86).resize((640, 347)), f'건틀릿 궁극기: {k}'))
    w = max(t.width for t in tiles)
    h = max(t.height for t in tiles)
    from PIL import Image
    norm = []
    for t in tiles:
        c = Image.new('RGB', (w, h), (0, 0, 0))
        c.paste(t, (0, 0))
        norm.append(c)
    sheet(norm, 3, os.path.join(out, 'K3_vs_dash.png'))


def crops(s, out):
    _, p, floor, es, got = run(s, 'gauntlet', keys=_key_fists())
    e = es[0]
    if 'mid' in got:
        crop_around(s, got['mid'], e.x, e.y, 520, 420, up=0.75).save(os.path.join(out, 'K3_crop_fist.png'))
    u_spot = None
    if 'fall' in got:
        crop_around(s, got['fall'], (p.x + e.x) / 2 + 200, floor, 1100, 1000, up=0.9).save(os.path.join(out, 'K3_crop_giant_fist.png'))
    if 'wave' in got:
        crop_around(s, got['wave'], p.x + 300, floor, 1400, 420, up=0.7).save(os.path.join(out, 'K3_crop_shockwave.png'))
    _, p, floor, es, got = run(s, 'pipe', keys=_key_pipe())
    e = es[0]
    if 'marks' in got:
        crop_around(s, got['marks'], e.x, e.y, 360, 360, up=0.7).save(os.path.join(out, 'K3_crop_cut_marks.png'))
    if 'pillars' in got:
        crop_around(s, got['pillars'], p.x + 420, floor, 1000, 560, up=0.85).save(os.path.join(out, 'K3_crop_pillar.png'))
    if 'rise' in got:
        crop_around(s, got['rise'], p.x + 200, floor, 1000, 900, up=0.9).save(os.path.join(out, 'K3_crop_giant_pipe.png'))
    del u_spot
    print('잘라 보기 저장')


def boss(s, out):
    tiles = []
    for kind in ('crasher', 'ark'):
        _, p, floor, es, got = run(s, 'pipe', foes=(), boss=kind, keys=_key_pipe())
        for k in ('slam', 'pillars'):
            if k in got:
                tiles.append(label(_band(s, got[k], p, floor, h=860, up=0.86).resize((960, 430)), f'{kind} 철파이프 {k}'))
        _, p, floor, es, got = run(s, 'gauntlet', foes=(), boss=kind, keys=_key_fists())
        for k in ('mid', 'impact'):
            if k in got:
                tiles.append(label(_band(s, got[k], p, floor, h=860, up=0.86).resize((960, 430)), f'{kind} 건틀릿 {k}'))
    sheet(tiles, 2, os.path.join(out, 'K3_boss.png'))


def flash(s, out):
    import options
    tiles = []
    for rf in (False, True):
        options.reduce_flash = rf
        try:
            _, p, floor, es, got = run(s, 'pipe', keys=_key_pipe())
            if 'slam0' in got:
                tiles.append(label(_band(s, got['slam0'], p, floor).resize((960, 320)), f'철파이프 내려찍기 섬광 줄이기={"켬" if rf else "끔"}'))
            _, p, floor, es, got = run(s, 'gauntlet', keys=_key_fists())
            if 'impact0' in got:
                tiles.append(label(_band(s, got['impact0'], p, floor).resize((960, 320)), f'거대한 주먹 섬광 줄이기={"켬" if rf else "끔"}'))
        finally:
            options.reduce_flash = False
    sheet(tiles, 2, os.path.join(out, 'K3_reduce_flash.png'))


def scenes(s, out):
    tiles = []
    for wid in ('pipe', 'gauntlet'):
        keys = _key_pipe() if wid == 'pipe' else _key_fists()
        want = ('rise', 'slam', 'pillars') if wid == 'pipe' else ('mid', 'fall', 'impact')
        for title, kw in (('공중 시전', dict(air=True)), ('적 하나', dict(single=True)), ('적 없음', dict(foes=()))):
            _, p, floor, es, got = run(s, wid, keys=keys, **kw)
            for k in want:
                if k in got:
                    tiles.append(label(_band(s, got[k], p, floor, h=860, up=0.86).resize((640, 287)), f'{NAMES[wid]} {title} {k}'))
    sheet(tiles, 3, os.path.join(out, 'K3_scenes.png'))


def perf(s, out):
    """적 여덟과 궁극기 하나 전체: 한 프레임 그리기 시간(렌더러 읽기는 빼고)과 세계 객체 수. 되돌림 값(예전)과 지금을 나란히.
    게임처럼 assets.preload를 먼저 한다 (첫 사용 끊김은 따로: 빛 시트는 시전 정지 동안 읽는다)."""
    import assets
    import config
    import game_world
    import play_mode
    from pico2d import clear_canvas
    assets.preload(sounds=False)
    code = compile(s.draw_src + '\ndraw()', 'draw', 'exec')
    for wid, flags in (('pipe', {'PIPE_ULT_FINALE': 'cut'}), ('pipe', {}),
                       ('gauntlet', {'ULT_GAUNTLET_STYLE': 'meteor'}), ('gauntlet', {})):
        old = {k: getattr(config, k) for k in flags}
        for k, v in flags.items():
            setattr(config, k, v)
        try:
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
        finally:
            for k, v in old.items():
                setattr(config, k, v)
        ts.sort()
        print(f'{wid} {"되돌림 " + str(flags) if flags else "지금"}: 프레임 {len(ts)}, 객체 최대 {max(objs)}, 그리기 평균 {sum(ts) / len(ts):.1f}ms, '
              f'95% {ts[int(len(ts) * 0.95)]:.1f}ms, 최대 {ts[-1]:.1f}ms, 16.7ms 넘은 프레임 {sum(1 for t in ts if t > 16.7)}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('scene', choices=('all', 'strip', 'before_after', 'vs_dash', 'crops', 'boss', 'flash', 'scenes', 'perf'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    s = Shooter(a.display)
    try:
        todo = ('strip', 'before_after', 'vs_dash', 'crops', 'boss', 'flash', 'scenes', 'perf') if a.scene == 'all' else (a.scene,)
        for name in todo:
            globals()[name](s, a.out)
    finally:
        s.close()


if __name__ == '__main__':
    main()
