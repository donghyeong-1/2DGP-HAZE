"""F1 코드 검토 2-1·1-4 확인 (2026-11-29): 사슬·철파이프 궁극기를 실제 창에서 돌려 한 프레임의 그리기 호출 수·시간을 재고,
철파이프 궁극기 빛줄기의 번지는 빛 자리를 고치기 전·후로 찍는다.

그리기 호출 수 = pico2d가 부르는 SDL_RenderCopy·SDL_RenderCopyEx 수 (모든 그림·사각형이 이 둘로 간다).
시간 = 그 궁극기 객체의 draw() 하나 + 화면 전체 draw(play_mode.draw)를 SDL_RenderFlush까지 (픽셀 읽기는 빼고).
설정·저장 파일은 임시 폴더로 돌린다(tools/x4_shots.py Shooter). 창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다.

  python tools/f1_ult_perf.py measure --tag before        # -> shots/review/F1_ult_perf_before.json (+ 화면에 표)
  python tools/f1_ult_perf.py measure --tag after
  python tools/f1_ult_perf.py compare                     # before·after 표
  python tools/f1_ult_perf.py look --tag after            # 궁극기 연속 프레임 -> shots/review/F1_ult_look_<tag>_<무기>.png
  python tools/f1_ult_perf.py bloom                       # 1-4 고치기 전(옛 식)·후 -> shots/review/F1_pipe_ult_bloom.png
"""
import argparse
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
REVIEW = os.path.join(ROOT, 'shots', 'review')
# 적 여섯 (궁극기 둘레 안): 사슬은 둘레 모두, 철파이프는 가까운 순으로 벤다
FOES = (('slum', 220), ('guard', 380), ('hound', -240), ('slum', -420), ('guard', 560), ('hound', 120))
CLASSES = {'chain': ('ChainUlt',), 'pipe': ('PipeUlt', 'PipeUltPath')}


class Counter:
    """pico2d의 SDL_RenderCopy·SDL_RenderCopyEx를 감싸 부른 수를 센다."""

    def __init__(self):
        import pico2d.pico2d as p2
        self.p2 = p2
        self.n = 0
        self.real = (p2.SDL_RenderCopy, p2.SDL_RenderCopyEx)

        def copy(*a):
            self.n += 1
            return self.real[0](*a)

        def copy_ex(*a):
            self.n += 1
            return self.real[1](*a)
        p2.SDL_RenderCopy, p2.SDL_RenderCopyEx = copy, copy_ex

    def close(self):
        self.p2.SDL_RenderCopy, self.p2.SDL_RenderCopyEx = self.real


def _scene(s, wid):
    """연습장 평평한 바닥에 적 여섯, 게이지를 채워 E 세 번 -> 궁극기를 쏜다."""
    import y3_shots
    random.seed(7)
    p = y3_shots._room(s, wid)
    for kind, dx in FOES:
        e = s.spawn(kind, dx)
        e.hp = e.max_hp = 10 ** 6
    s.step(20)
    p.gauge.value = 90
    p.gauge.zone = p.gauge._zone_of(90)
    for _ in range(3):
        assert p.request_enhance()
    s.mouse_at(p.x + 500, p.center[1])
    random.seed(11)
    assert p.request_attack() and p.ult_alive()
    return p


def _objs(wid):
    import game_world
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ in CLASSES[wid]]


def _full_draw(s):
    """화면 전체 그리기 (Shooter.grab과 같은 것, 픽셀 읽기 없이 렌더러 비우기까지)."""
    import pico2d.pico2d as p2
    import play_mode
    from pico2d import clear_canvas
    clear_canvas()
    ns = dict(play_mode.__dict__)
    ns['update_canvas'] = lambda: None
    ns['clear_canvas'] = lambda: None
    exec(s.draw_src + '\ndraw()', ns)
    p2.SDL_RenderFlush(p2.renderer)


def measure(s, wid, limit=150):
    """궁극기가 끝나고 빛줄기가 사라질 때까지 매 프레임: (궁극기 그림 호출 수, 그 시간 ms, 화면 전체 호출 수, 화면 전체 ms)."""
    import effects
    import pico2d.pico2d as p2
    _scene(s, wid)
    rows = []
    c = Counter()
    try:
        for _ in range(limit):
            effects.hit_stop_left = 0.0
            s.step(1)
            objs = _objs(wid)
            if not objs:
                break
            c.n = 0
            t0 = time.perf_counter()
            for o in objs:
                o.draw()
            p2.SDL_RenderFlush(p2.renderer)
            own_ms, own_n = (time.perf_counter() - t0) * 1000, c.n
            c.n = 0
            t0 = time.perf_counter()
            _full_draw(s)
            rows.append((own_n, round(own_ms, 2), c.n, round((time.perf_counter() - t0) * 1000, 2)))
    finally:
        c.close()
    return rows


def _summary(rows):
    def stat(i):
        vals = [r[i] for r in rows]
        return {'max': max(vals), 'mean': round(sum(vals) / len(vals), 1)}
    return {'frames': len(rows), 'ult_calls': stat(0), 'ult_ms': stat(1), 'frame_calls': stat(2), 'frame_ms': stat(3)}


def _table(result):
    print(f"{'무기':6} {'프레임':>5} {'궁극기 호출 최대/평균':>20} {'궁극기 ms 최대/평균':>18} {'화면 호출 최대/평균':>18} {'화면 ms 최대/평균':>17}")
    for wid, r in result.items():
        sm = r['summary']
        print(f"{wid:6} {sm['frames']:>5} {sm['ult_calls']['max']:>10}/{sm['ult_calls']['mean']:<9} "
              f"{sm['ult_ms']['max']:>9}/{sm['ult_ms']['mean']:<8} {sm['frame_calls']['max']:>9}/{sm['frame_calls']['mean']:<8} "
              f"{sm['frame_ms']['max']:>8}/{sm['frame_ms']['mean']:<8}")


def cmd_measure(s, tag):
    result = {}
    for wid in ('chain', 'pipe'):
        rows = measure(s, wid)
        result[wid] = {'summary': _summary(rows), 'rows': rows}
    os.makedirs(REVIEW, exist_ok=True)
    path = os.path.join(REVIEW, f'F1_ult_perf_{tag}.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    _table(result)
    print('저장:', path)


def cmd_compare():
    for tag in ('before', 'after'):
        path = os.path.join(REVIEW, f'F1_ult_perf_{tag}.json')
        with open(path, encoding='utf-8') as f:
            print(f'== {tag}')
            _table(json.load(f))


def _film(s, wid, title, every=3, count=16):
    import effects
    from x4_shots import crop_around, label
    p = _scene(s, wid)
    tiles = []
    for i in range(count):
        img = s.grab()
        tiles.append(label(crop_around(s, img, p.x, p.y, 980, 440, up=0.75), f'{title} t={i * every / 60:.2f}s'))
        for _ in range(every):
            effects.hit_stop_left = 0.0
            s.step(1)
    return tiles


def cmd_look(s, tag):
    from x4_shots import sheet
    for wid in ('chain', 'pipe'):
        sheet(_film(s, wid, f'{wid} {tag}'), 4, os.path.join(REVIEW, f'F1_ult_look_{tag}_{wid}.png'))


def cmd_bloom(s):
    """1-4: 옛 식(x에서 img.w // 2를 한 번 더 뺌)으로 한 번, 지금 식으로 한 번. 위 줄 = 고치기 전, 아래 줄 = 고친 뒤."""
    import assets
    import weapon
    from x4_shots import sheet
    real = weapon.PipeUltPath.__dict__['_bloom']                    # staticmethod 그대로 (클래스에서 꺼내면 함수만 나온다)

    def old(x, y, color, alpha):
        import options
        if alpha <= 0.01:
            return
        img = assets.image('light/bloom_256.png')
        img.opacify(min(1.0, alpha) * (0.5 if options.reduce_flash else 1.0))
        assets.draw_image_added(img, int(x) // 2 * 2 - img.w // 2, int(y) // 2 * 2 - img.h // 2, color=color, times=1)
        img.opacify(1.0)
    picks = (2, 4, 6, 8)
    weapon.PipeUltPath._bloom = staticmethod(old)
    try:
        before = _film(s, 'pipe', '고치기 전 (옛 식)', every=3, count=10)
    finally:
        weapon.PipeUltPath._bloom = real
    after = _film(s, 'pipe', '고친 뒤', every=3, count=10)
    tiles = [before[i] for i in picks] + [after[i] for i in picks]
    sheet(tiles, len(picks), os.path.join(REVIEW, 'F1_pipe_ult_bloom.png'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('measure', 'compare', 'look', 'bloom'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--display', type=int, default=None)
    a = ap.parse_args()
    if a.cmd == 'compare':
        cmd_compare()
        return
    from x4_shots import Shooter
    s = Shooter(a.display)
    try:
        if a.cmd == 'measure':
            cmd_measure(s, a.tag)
        elif a.cmd == 'look':
            cmd_look(s, a.tag)
        else:
            cmd_bloom(s)
    finally:
        s.close()


if __name__ == '__main__':
    main()
