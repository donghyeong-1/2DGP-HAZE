"""N2-fix (2026-12-11) 전·후 판과 프레임 시간: 사진을 원래 크기로 보고 고친 다섯 가지를 같은 장면으로 찍는다.

전(N2)과 후(N2-fix)는 한 프로세스에서 찍는다. 전 그림은 N2 커밋(52af8faa)의 시트를 --old 폴더에 꺼내 두고
assets 이미지 캐시를 그 파일로 바꿔 끼운다(저장소의 assets는 건드리지 않음). 설정·저장은 임시 폴더(x4_shots.Shooter).

  git show 52af8faa:assets/effects/n2-burst.png > <old>/effects/n2-burst.png   (light/glow_n2-burst.png도 같이)
  python tools/n2fix_shots.py burst --old <old> --display 2   # shots/review/N2fix_burst.png (터진 뒤 0.2초 두 프레임마다)
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import n1_shots as N1  # noqa: E402

REVIEW = os.path.join(ROOT, 'shots', 'review')


def _swap(old, rels):
    """assets 캐시의 이미지를 old 폴더의 같은 이름 파일로 바꿔 끼운다 (None이면 원래대로)."""
    import assets
    from pico2d import load_image
    for rel in rels:
        assets._images.pop(rel, None)
        if old:
            p = os.path.join(old, rel)
            if os.path.exists(p):
                assets._images[rel] = load_image(p)


def _shooter(display):
    import options
    from x4_shots import Shooter
    import e3_shots as E3
    s = Shooter(display)
    E3._install_clock(s)
    options.test_mode = True
    return s


def burst(a):
    """오버로드 폭발: 멈춤 동안 1장 + 멈춤이 풀린 뒤 0.2초를 두 프레임마다 7장. 윗줄 = 전(N2), 아랫줄 = 후."""
    from x4_shots import label, sheet
    import effects
    s = _shooter(a.display)
    rels = ('effects/n2-burst.png', 'light/glow_n2-burst.png')
    tiles = []
    for word, old in (('전(N2)', a.old), ('후(N2-fix)', None)):
        _swap(old, rels)
        random.seed(11)
        st, b = N1._origin_setup(s, 1, 300)
        b.self_gauge = 100.0
        b.start_pattern('burst')
        N1._until(s, lambda: b.pd.get('done'), 600)
        cx, cy = b.x, b.y
        img = N1._crop(s, s.grab(), cx, cy + 40, 640, 420, up=0.6)
        tiles.append(label(img, f'{word} 터짐 · 멈춤 동안 ({effects.hit_stop_left:.2f}초)'))
        N1._until(s, lambda: effects.hit_stop_left <= 0, 300)     # 멈춤 동안은 시트가 서 있다: 풀린 뒤부터 0.2초
        for k in range(7):
            img = N1._crop(s, s.grab(), cx, cy + 40, 640, 420, up=0.6)
            tiles.append(label(img, f'{word} 멈춤 뒤 +{k * 2 / 60:.3f}s'))
            s.step(2)
        N1._until(s, lambda: b.state != 'ATTACK', 900)
    _swap(None, rels)
    sheet(tiles, 8, os.path.join(a.review, 'N2fix_burst.png'))
    s.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('burst',))
    ap.add_argument('--old', help='N2 커밋의 시트를 꺼내 둔 폴더 (effects/, light/)')
    ap.add_argument('--review', default=REVIEW)
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    globals()[a.what](a)


if __name__ == '__main__':
    main()
