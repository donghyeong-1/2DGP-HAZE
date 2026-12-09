"""E2-fx 보스 이펙트 전·후 촬영 (2026-12-09): 같은 순간(예고 · 판정 · +0.1초 · +0.3초)을 실제 창에서 찍어 전·후를 나란히 놓는다.

tools/e2_shots.py(보스 띄우기·패턴 고정)와 b0_shots·x4_shots(Shooter: 설정·저장은 임시 폴더, 창은 --display 모니터)를 쓴다.
'전'은 이 파일을 예전 커밋의 작업 폴더에 복사해 그 폴더에서 --tag before로 돌린다(새 속성에 기대지 않게 getattr로만 읽는다).
그림은 원래 크기(1배)로 자른다. 결과는 shots/review/ (커밋하지 않는다).

  python tools/e2fx_shots.py shoot --tag after --display 2          # shots/review/e2fx_raw/after/<장면>_<n>.png
  (예전 커밋 폴더에서) python tools/e2fx_shots.py shoot --tag before --out <이 저장소>/shots/review/e2fx_raw
  python tools/e2fx_shots.py compose                               # E2fx_<장면>.png (위 전, 아래 후), E2fx_crops.png
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

W, H = 1100, 640                       # 장면 한 칸 (보스와 주인공이 함께 들어간다)
CW, CH = 520, 340                      # 원래 크기 자르기 (E2fx_crops.png 한 칸: 이펙트 하나를 가운데에)
CROPS = []                             # 장면을 찍는 동안 모은 (그림, 글) — shoot가 crops_<장면>_<n>.png로 저장한다
SCENES = ('crasher_combo', 'crasher_charge', 'crasher_toss', 'gatekeeper_call', 'gatekeeper_vault_shove', 'ark_blink',
          'reduce_flash')


def _until(s, cond, limit=600):
    n = 0
    while not cond() and n < limit:
        s.step()
        n += 1
    return n < limit


def _attack(s, b):
    return _until(s, lambda: b.state == 'ATTACK', 400)


def _snap(s, b, label, cx=None, cy=None, crop=None):
    """장면 한 칸. crop=(x, y)면 같은 화면에서 그 자리(이펙트 기준점)를 원래 크기로 따로 잘라 둔다."""
    from x4_shots import crop_around
    p = s.p
    cx = (b.x + p.x) / 2 if cx is None else cx
    cy = min(b.y, p.y) if cy is None else cy
    img = s.grab()
    if crop is not None:
        CROPS.append((crop_around(s, img, crop[0], crop[1], CW, CH, up=0.75), label))
    return crop_around(s, img, cx, cy, W, H, up=0.72), label


def _lobs():
    import game_world
    return [o for layer in game_world.world for o in layer if type(o).__name__ == 'Lob']


def _after(s, sec):
    s.step(max(1, int(round(sec * 60))))


def scene_crasher_combo(s):
    import e2_shots as E
    st, b = E._start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', b.x - 230), setattr(p, 'y', b.y)))
    E._force(b, 'crasher', 'combo')
    out = []
    if not _attack(s, b):
        return out
    _until(s, lambda: b.attack_time >= b._windup_time() * 0.6)
    out.append(_snap(s, b, '예고'))
    _until(s, lambda: getattr(b, 'hits_done', 0) >= 1, 300)
    s.step(2)
    out.append(_snap(s, b, '1타 판정', crop=(b.x - 133, b.y)))
    _until(s, lambda: getattr(b, 'hits_done', 0) >= 3, 300)
    s.step(2)
    out.append(_snap(s, b, '3타(마무리) 판정'))
    _after(s, 0.1)
    out.append(_snap(s, b, '3타 +0.1초', crop=(b.x - 133, b.y)))
    _after(s, 0.2)
    out.append(_snap(s, b, '3타 +0.3초'))
    return out


def scene_crasher_charge(s):
    """보스가 화면 안: 주인공을 벽 가까이, 보스는 방 가운데쯤에서 벽 쪽으로 달린다. 보스를 중심으로 자른다."""
    import e2_shots as E
    st, b = E._start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', 4 * 60), setattr(p, 'y', b.y), setattr(b, 'x', 12 * 60)))
    E._force(b, 'crasher', 'charge')
    out = []
    if not _attack(s, b):
        return out
    _until(s, lambda: b.attack_time >= b._windup_time() * 0.6)
    out.append(_snap(s, b, '예고', cx=b.x - 200))
    _until(s, lambda: getattr(b, 'charging', False), 200)
    _after(s, 0.12)
    out.append(_snap(s, b, '돌진 중', cx=b.x - 150))
    _until(s, lambda: not getattr(b, 'charging', True) or b.state != 'ATTACK', 200)
    s.step(2)
    out.append(_snap(s, b, '충돌(판정)', cx=b.x - 100))
    _after(s, 0.1)
    out.append(_snap(s, b, '+0.1초', cx=b.x - 100))
    _after(s, 0.2)
    out.append(_snap(s, b, '+0.3초', cx=b.x - 100))
    return out


def scene_crasher_toss(s):
    import e2_shots as E
    st, b = E._start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', b.x - 520), setattr(p, 'y', b.y)))
    E._force(b, 'crasher', 'toss')
    out = []
    if not _attack(s, b):
        return out
    _until(s, lambda: b.attack_time >= b._windup_time() * 0.6)
    out.append(_snap(s, b, '예고'))
    _until(s, lambda: b.attack_time >= b._windup_time() + 0.02)
    s.step(2)
    out.append(_snap(s, b, '던짐'))
    _after(s, 0.1)
    out.append(_snap(s, b, '+0.1초'))
    _after(s, 0.2)
    lob = _lobs()
    out.append(_snap(s, b, '+0.3초', crop=(lob[0].x, lob[0].y - 85) if lob else None))
    _after(s, 0.25)
    out.append(_snap(s, b, '+0.55초'))
    return out


def scene_gatekeeper_call(s):
    import e2_shots as E
    import gatekeeper
    st, b = E._start(s, 'gatekeeper', 1, lambda p, b: (setattr(p, 'x', b.x - 520), setattr(p, 'y', b.y)))
    E._force(b, 'gatekeeper', 'call')
    out = []
    if not _attack(s, b):
        return out
    marks = lambda: [o for o in __import__('game_world').world[__import__('game_world').LAYER_EFFECT]
                     if type(o).__name__ == 'SummonMark']
    _until(s, lambda: b.attack_time >= b._windup_time() * 0.6)
    out.append(_snap(s, b, '예고'))
    ok = _until(s, lambda: bool(marks()) or b.state != 'ATTACK', 200)
    warn = getattr(gatekeeper, 'SUMMON_WARN', 0.0)
    if ok and marks():
        cx = sum(m.x for m in marks()) / len(marks())
        cx = (cx + s.p.x) / 2
        s.step(3)
        out.append(_snap(s, b, '표시 +0.05초', cx=cx))
        _after(s, 0.35)
        m0 = marks()[0] if marks() else None
        out.append(_snap(s, b, '표시 +0.4초', cx=cx, crop=(m0.x, m0.y) if m0 else None))
        _until(s, lambda: not marks(), 120)
        s.step(6)
        out.append(_snap(s, b, '등장 +0.1초', cx=cx, crop=(m0.x, m0.y) if m0 else None))
        _after(s, 0.2)
        out.append(_snap(s, b, '등장 +0.3초', cx=cx))
    else:                                                  # 예전: 표시 없이 바로 나온다
        s.step(2)
        out.append(_snap(s, b, '등장 (표시 없음)', cx=s.p.x))
        _after(s, 0.1)
        out.append(_snap(s, b, '+0.1초', cx=s.p.x))
        _after(s, 0.2)
        out.append(_snap(s, b, '+0.3초', cx=s.p.x))
    return out


def scene_gatekeeper_vault_shove(s):
    import e2_shots as E
    out = []
    st, b = E._start(s, 'gatekeeper', 1, lambda p, b: None)
    s.p.x, s.p.y = 9 * 60 + 30, st.room.height - 11 * 60
    E._force(b, 'gatekeeper', 'vault')
    if _attack(s, b):
        _until(s, lambda: b.attack_time >= b._windup_time() * 0.6)
        out.append(_snap(s, b, '뛰어오르기 예고', cx=b.x, cy=b.y))
        _until(s, lambda: not b.on_ground, 200)
        landed = _until(s, lambda: b.on_ground or b.state != 'ATTACK', 300)
        s.step(2)
        out.append(_snap(s, b, '착지 판정', cx=b.x, cy=b.y))
        _after(s, 0.1)
        out.append(_snap(s, b, '착지 +0.1초', cx=b.x, cy=b.y, crop=(b.x, b.y)))
        _after(s, 0.2)
        out.append(_snap(s, b, '착지 +0.3초', cx=b.x, cy=b.y))
    st, b = E._start(s, 'gatekeeper', 1, lambda p, b: (setattr(p, 'x', b.x - 150), setattr(p, 'y', b.y)))
    E._force(b, 'gatekeeper', 'shove')
    if _attack(s, b):
        _until(s, lambda: b.attack_time >= b._windup_time() * 0.6)
        out.append(_snap(s, b, '밀쳐내기 예고'))
        _until(s, lambda: getattr(b, 'struck', False) or b.state != 'ATTACK', 200)
        s.step(2)
        out.append(_snap(s, b, '밀쳐내기 판정', crop=(b.x - 90, b.y)))
        _after(s, 0.1)
        out.append(_snap(s, b, '+0.1초'))
        _after(s, 0.2)
        out.append(_snap(s, b, '+0.3초'))
    return out


def scene_ark_blink(s):
    import config
    import e2_shots as E
    st, b = E._start(s, 'ark', 1, lambda p, b: (setattr(p, 'x', b.x - 420), setattr(p, 'y', b.y)))
    E._force(b, 'ark', 'slash')
    out = []
    if not _attack(s, b):
        return out
    v = config.ARK_VANISH_TIME
    x0 = b.x
    _until(s, lambda: b.attack_time >= v * 0.2)
    out.append(_snap(s, b, '예고 (흩어지기 전)', cx=(x0 + s.p.x) / 2))
    _until(s, lambda: b.attack_time >= v * 0.7)
    out.append(_snap(s, b, '흩어짐', cx=(x0 + s.p.x) / 2, crop=(x0, b.y)))
    _until(s, lambda: b.teleported, 120)
    s.step(4)
    out.append(_snap(s, b, '나타남 +0.07초', cx=(x0 + s.p.x) / 2, crop=(b.x, b.y)))
    _until(s, lambda: b.attack_time >= b._windup_time() + 0.02, 200)
    out.append(_snap(s, b, '베기 판정', cx=(x0 + s.p.x) / 2))
    _after(s, 0.1)
    out.append(_snap(s, b, '+0.1초', cx=(x0 + s.p.x) / 2))
    return out


def scene_reduce_flash(s):
    """같은 순간(크래셔 마무리 타격 +2프레임, 문지기 착지 +2프레임)을 번쩍임 줄이기 끔/켬으로."""
    import e2_shots as E
    import options
    out = []
    for flag in (False, True):
        options.reduce_flash = flag
        st, b = E._start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', b.x - 230), setattr(p, 'y', b.y)))
        E._force(b, 'crasher', 'combo')
        _attack(s, b)
        _until(s, lambda: getattr(b, 'hits_done', 0) >= 3, 400)
        s.step(2)
        out.append(_snap(s, b, f'크래셔 마무리 · 번쩍임 줄이기 {"켬" if flag else "끔"}'))
        st, b = E._start(s, 'gatekeeper', 1, lambda p, b: None)
        s.p.x, s.p.y = 9 * 60 + 30, st.room.height - 11 * 60
        E._force(b, 'gatekeeper', 'vault')
        if _attack(s, b):
            _until(s, lambda: not b.on_ground, 200)
            _until(s, lambda: b.on_ground or b.state != 'ATTACK', 300)
            s.step(2)
            out.append(_snap(s, b, f'문지기 착지 · 번쩍임 줄이기 {"켬" if flag else "끔"}', cx=b.x, cy=b.y))
    options.reduce_flash = False
    return out


def shoot(a):
    import options
    from x4_shots import Shooter
    s = Shooter(a.display)
    options.test_mode = True
    out = os.path.join(a.out, a.tag)
    os.makedirs(out, exist_ok=True)
    for name in a.scene or SCENES:
        CROPS.clear()
        tiles = globals()['scene_' + name](s)
        for i, (img, text) in enumerate(CROPS):
            img.save(os.path.join(out, f'crops_{name}_{i}.png'))
        json.dump([t for _, t in CROPS], open(os.path.join(out, f'crops_{name}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        labels = []
        for i, (img, text) in enumerate(tiles):
            img.save(os.path.join(out, f'{name}_{i}.png'))
            labels.append(text)
        json.dump(labels, open(os.path.join(out, f'{name}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print(a.tag, name, len(tiles), '장')
    s.close()


def compose(a):
    from PIL import Image
    from x4_shots import label, sheet
    for name in SCENES:
        rows = []
        for tag, word in (('before', '전'), ('after', '후')):
            jp = os.path.join(a.out, tag, f'{name}.json')
            if not os.path.exists(jp):
                continue
            labels = json.load(open(jp, encoding='utf-8'))
            rows.append([label(Image.open(os.path.join(a.out, tag, f'{name}_{i}.png')).convert('RGB'), f'{word} · {t}')
                         for i, t in enumerate(labels)])
        if not rows:
            continue
        cols = max(len(r) for r in rows)
        tiles = []
        blank = Image.new('RGB', rows[0][0].size, (24, 24, 24))
        for r in rows:
            tiles += r + [blank] * (cols - len(r))
        path = os.path.join(a.review, f'E2fx_{name}.png')
        sheet(tiles, cols, path)
    crops = []                                             # 원래 크기 자르기 (후만)
    for name in SCENES:
        jp = os.path.join(a.out, 'after', f'crops_{name}.json')
        if os.path.exists(jp):
            crops += [label(Image.open(os.path.join(a.out, 'after', f'crops_{name}_{i}.png')).convert('RGB'), f'{name} · {t}')
                      for i, t in enumerate(json.load(open(jp, encoding='utf-8')))]
    if crops:
        sheet(crops, 4, os.path.join(a.review, 'E2fx_crops.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'e2fx_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    a = ap.parse_args()
    if a.what == 'shoot':
        shoot(a)
    else:
        compose(a)


if __name__ == '__main__':
    main()
