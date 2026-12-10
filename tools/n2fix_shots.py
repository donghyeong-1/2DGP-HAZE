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


def cutin(a):
    """눈 띠: 대검(처음, 온전히)과 오버로드(두 번째, 짧게)의 멈춤 안을 원래 크기 화면으로 찍어 --raw 폴더에 <tag>_cutin_<i>.png.
    전(N2) 그림은 N2 커밋을 꺼낸 폴더에서 이 파일을 돌려 찍는다 (UltCutIn 코드가 달라서 시트만 바꿔 끼울 수 없다)."""
    import json
    import effects
    s = _shooter(a.display)
    random.seed(11)
    st, b = N1._origin_setup(s, 3, 430)
    os.makedirs(a.raw, exist_ok=True)
    labels = []
    for name, word, ks in (('greatblade', '처음·대검', (0.08, 0.2, 0.3, 0.6)), ('burst', '두 번째·오버로드', (0.15, 0.25))):
        if name == 'burst':
            b.self_gauge = 100.0
        b.start_pattern(name)
        total = effects.hit_stop_left
        for kk in ks:
            N1._until(s, lambda: 1.0 - effects.hit_stop_left / max(total, 1e-3) >= kk or effects.hit_stop_left <= 0, 120)
            k = 1.0 - effects.hit_stop_left / max(total, 1e-3)
            s.grab().save(os.path.join(a.raw, f'{a.tag}_cutin_{len(labels)}.png'))
            labels.append(f'{word} 멈춤 {k * 100:.0f}% ({total:.2f}초)')
        N1._until(s, lambda: b.state != 'ATTACK', 900)
        s.step(30)
    json.dump(labels, open(os.path.join(a.raw, f'{a.tag}_cutin.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    s.close()


def cutin_board(a):
    """N2fix_cutin.png: 띠 둘레 원래 크기(화면 위쪽 1920x600), 윗줄 전·아랫줄 후.
    N2fix_cutin_screen.png: 화면 전체 반 크기, 눈이 다 뜬 장 (노란 기둥 예고의 바닥 쪽·주인공이 보이는지)."""
    import json
    from PIL import Image
    from x4_shots import label, sheet
    rows = {}
    for tag in ('before', 'after'):
        labels = json.load(open(os.path.join(a.raw, f'{tag}_cutin.json'), encoding='utf-8'))
        rows[tag] = [(Image.open(os.path.join(a.raw, f'{tag}_cutin_{i}.png')).convert('RGB'), t) for i, t in enumerate(labels)]
    word = {'before': '전(N2)', 'after': '후(N2-fix)'}
    tiles = []
    for tag in ('before', 'after'):
        for img, t in rows[tag][:4]:
            tiles.append(label(img.crop((0, 0, img.width, 600)), f'{word[tag]} {t}'))
    sheet(tiles, 4, os.path.join(a.review, 'N2fix_cutin.png'))
    tiles = []
    for tag in ('before', 'after'):
        for i in (2, 5):
            img, t = rows[tag][i]
            tiles.append(label(img.resize((img.width // 2, img.height // 2), Image.NEAREST), f'{word[tag]} {t} · 화면 전체 반 크기'))
    sheet(tiles, 2, os.path.join(a.review, 'N2fix_cutin_screen.png'))


def edge(a):
    """붉은 가장자리 헷갈림: 화면 전체를 찍어 --raw에 <tag>_edge_<i>.png.
    0 주인공 체력 낮음(20%)만 (보스 1페이즈, 공격 없음) / 1 보스 3페이즈 서 있음, 주인공 멀쩡 /
    2 보스 3페이즈 서 있음 + 주인공 체력 낮음 / 3 주인공 체력 낮음 + 게이지 페이드(10%) 상태에서 대검이 닿은 직후 +0.05s /
    4 같은 상황 +0.3s."""
    import json
    s = _shooter(a.display)
    step = s.step
    s.step = lambda n=1, god=False: step(n, god=False)   # 촬영기는 매 프레임 체력을 채운다: 이 장면만 끈다 (테스트 모드라 맞아도 줄지 않음)
    os.makedirs(a.raw, exist_ok=True)
    labels = []

    def low(p, k=0.2):
        p.hp = max(1, int(p.max_hp * k))

    def snap(text):
        s.grab().save(os.path.join(a.raw, f'{a.tag}_edge_{len(labels)}.png'))
        labels.append(text)
    random.seed(11)
    st, b = N1._origin_setup(s, 1, 470)
    low(s.p)
    s.step(40)
    snap('주인공 체력 20% (보스 1페이즈, 공격 없음)')
    st, b = N1._origin_setup(s, 3, 470)
    s.step(40)
    snap('보스 3페이즈 서 있음 (주인공 체력 가득)')
    low(s.p)
    s.step(40)
    snap('보스 3페이즈 + 주인공 체력 20%')
    st, b = N1._origin_setup(s, 3, 430, gauge=10)
    low(s.p)
    b.start_pattern('greatblade')
    N1._until(s, lambda: any(g.stage == 'stuck' for g in N1._hz('GreatBlade')), 600)
    s.step(3)
    snap('체력 20% + 게이지 10%(페이드), 대검 닿음 +0.05s')
    s.step(15)
    snap('같은 상황 +0.3s')
    json.dump(labels, open(os.path.join(a.raw, f'{a.tag}_edge.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    s.close()


def edge_board(a):
    """N2fix_edge.png: 화면 전체 반 크기. 윗줄 전(N2), 아랫줄 후."""
    import json
    from PIL import Image
    from x4_shots import label, sheet
    tiles = []
    for tag, word in (('before', '전(N2)'), ('after', '후(N2-fix)')):
        labels = json.load(open(os.path.join(a.raw, f'{tag}_edge.json'), encoding='utf-8'))
        for i, t in enumerate(labels):
            img = Image.open(os.path.join(a.raw, f'{tag}_edge_{i}.png')).convert('RGB')
            tiles.append(label(img.resize((img.width // 2, img.height // 2), Image.NEAREST), f'{word} {t}'))
    sheet(tiles, len(tiles) // 2, os.path.join(a.review, 'N2fix_edge.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('burst', 'cutin', 'cutin_board', 'edge', 'edge_board'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--raw', default=os.path.join(REVIEW, 'n2_raw'))
    ap.add_argument('--old', help='N2 커밋의 시트를 꺼내 둔 폴더 (effects/, light/)')
    ap.add_argument('--review', default=REVIEW)
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    globals()[a.what](a)


if __name__ == '__main__':
    main()
