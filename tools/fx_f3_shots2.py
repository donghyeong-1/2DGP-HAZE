"""F3-fix2 촬영 (2026-12-15): F3-fix 보고에서 '확인하지 못한 것'을 실제 창에서 찍는다.

실제 창(--display 또는 HAZE_DISPLAY 모니터)에서 찍는다. 설정·저장은 임시 폴더(x4_shots.Shooter). 주인공은 테스트 모드(무적).
그림은 원래 크기(1배)로 자른다. 장면 하나가 여러 줄(예: 일반 적 / 정예)을 돌려준다.

  python tools/fx_f3_shots2.py shoot --display 2 [--scene elite ...]   # shots/review/f3_raw/fix2/
  python tools/fx_f3_shots2.py compose                                 # shots/review/F3fix2_<장면>.png
  python tools/fx_f3_shots2.py perf --display 2                        # 가장 붐비는 순간의 프레임 시간
"""
import argparse
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from fx_f3_shots import _crop, _room  # noqa: E402

DT = 1 / 60


def _still(kind, x, y, elite=None):
    """움직이지 않는 적 하나를 세운다 (촬영용)."""
    import enemy_kinds
    import game_world
    import play_mode
    e = enemy_kinds.make(kind, x, y, play_mode.room, play_mode.player)
    if elite:
        e.make_elite(elite)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def _times(s, steps, grab):
    """steps(프레임 수 목록)만큼 나아가며 grab()을 찍는다. 이름표는 지난 시간."""
    out, n = [], 0
    for t in steps:
        s.step(t)
        n += t
        out.append((grab(), f'+{n / 60:.2f}s'))
    return out


# ----- 1. 정예가 죽는 순간 -----
STEPS_KILL = (2, 2, 4, 6, 10, 20, 16, 20)


def _elite_pair(s, kind, mod):
    """같은 종류의 일반 적(왼쪽)과 정예(오른쪽)를 나란히 세우고 한 번에 쓰러뜨린다. 한 장에 둘 다 담는다."""
    p = _room(s)
    a = _still(kind, p.x + 150, p.y)
    b = _still(kind, p.x + 330, p.y, elite=mod)
    s.step(8)
    cx, cy = p.x + 240, p.y

    def grab():
        return _crop(s, s.grab(), cx, cy, w=560, h=300)
    first = (grab(), f'직전 (왼쪽 일반, 오른쪽 정예·{mod})')
    a.take_damage(99999, from_x=p.x)
    b.take_damage(99999, from_x=p.x)
    return [first] + _times(s, STEPS_KILL, grab)


def scene_elite(s):
    """일반 적과 정예를 나란히 쓰러뜨린다: 슬럼(작은 적)·강철, 사냥개·질주, 기사(큰 적)·강철, 슬럼·폭발."""
    return [_elite_pair(s, 'slum', 'tough'), _elite_pair(s, 'hound', 'swift'),
            _elite_pair(s, 'knight', 'tough'), _elite_pair(s, 'slum', 'volatile')]


SCENES = ['elite']
TITLE = {'elite': '정예가 죽는 순간'}


def shoot(a):
    import options
    from x4_shots import Shooter
    import e3_shots
    s = Shooter(a.display)
    e3_shots._install_clock(s)
    options.test_mode = True
    out = os.path.join(a.out, 'fix2')
    os.makedirs(out, exist_ok=True)
    for name in a.scene or SCENES:
        random.seed(11)
        rows = globals()['scene_' + name](s)
        labels = []
        for r, row in enumerate(rows):
            labels.append([])
            for i, (img, text) in enumerate(row):
                img.save(os.path.join(out, f'{name}_{r}_{i}.png'))
                labels[-1].append(text)
        json.dump(dict(labels=labels), open(os.path.join(out, f'{name}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print('fix2', name, sum(len(r) for r in rows), '장')
    s.close()


def compose(a):
    from PIL import Image
    from x4_shots import label, sheet
    src = os.path.join(a.out, 'fix2')
    for name in a.scene or SCENES:
        jp = os.path.join(src, f'{name}.json')
        if not os.path.exists(jp):
            continue
        meta = json.load(open(jp, encoding='utf-8'))
        rows = [[label(Image.open(os.path.join(src, f'{name}_{r}_{i}.png')).convert('RGB'), t) for i, t in enumerate(row)]
                for r, row in enumerate(meta['labels'])]
        cols = max(len(r) for r in rows)
        size = rows[0][0].size
        blank = Image.new('RGB', size, (24, 24, 24))
        tiles = []
        for r in rows:
            tiles += [t if t.size == size else t.resize(size) for t in r] + [blank] * (cols - len(r))
        sheet(tiles, cols, os.path.join(a.review, f'F3fix2_{name}.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose', 'perf'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'f3_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    a = ap.parse_args()
    if a.what == 'perf':
        perf(a)
    else:
        {'shoot': shoot, 'compose': compose}[a.what](a)


if __name__ == '__main__':
    main()
