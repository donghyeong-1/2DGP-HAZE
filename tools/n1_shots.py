"""N1 촬영 (2026-12-11): 보스 공격 예고(노랑)와 N-00 공격 연출의 전·후 비교판.

실제 창(--display 또는 HAZE_DISPLAY 모니터)에서 찍는다. 설정·저장은 임시 폴더(x4_shots.Shooter). 주인공은 테스트 모드(무적).
그림은 원래 크기(1배)로 자른다. '전'은 이 파일을 예전 커밋(a30f7ecd)의 작업 폴더에 복사해 그 폴더에서 --tag before로 돌린다
(새 속성에 기대지 않게 getattr로만 읽는다). 결과는 shots/review/ (커밋하지 않는다).

  python tools/n1_shots.py shoot --tag after --display 2 [--scene warn_crasher origin_fan ...]
  (예전 커밋 폴더에서) python tools/n1_shots.py shoot --tag before --out <이 저장소>/shots/review/n1_raw
  python tools/n1_shots.py compose      # N1_warn_<보스>.png, N1_origin_<패턴>.png, N1_ult_*.png, ... (위 전, 아래 후)
  python tools/n1_shots.py shoot --tag after --scene overlap   # N1_overlap.png: 새 예고 그림 위에 실제 판정 테두리(초록)
장면: warn_crasher warn_gatekeeper warn_ark warn_normal / origin_<패턴> (thrust rain fan prison volley pillar chunk greatblade
      meteor burst qi) / idle / ult_great ult_burst / phase / complex / bright / reduce_flash / overlap
"""
import argparse
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

DT = 1 / 60
TW, TH = 760, 470                        # 한 칸 (원래 크기)
T = 60
NOTES = {}


def _until(s, cond, limit=600):
    n = 0
    while not cond() and n < limit:
        s.step()
        n += 1
    return n < limit


def _crop(s, img, cx, cy, w=TW, h=TH, up=0.74):
    from x4_shots import crop_around
    return crop_around(s, img, cx, cy, w, h, up=up)


def _clock():
    import e3_shots
    return e3_shots


# ----- 1. 보스 셋의 예고: 시작 / 진행 / 끝(잠김) / 닿음 -----
def _warn_moments(hit=0.12):
    return [('예고 시작', lambda b: b.attack_time >= 0.06, 0),
            ('예고 진행 55%', lambda b: b.attack_time >= b._windup_time() * 0.55, 0),
            ('예고 끝 -0.05s', lambda b: b.attack_time >= b._windup_time() - 0.05, 0),
            (f'닿음 +{hit:.2f}s', lambda b: b.attack_time >= b._windup_time() + hit, 0)]


def _boss_rows(s, kind, plan, gauge=30):
    import e3_shots as E3
    out = []
    for pattern, phase, dist, hit in plan:
        def setup(s, st, b, gauge=gauge):
            s.p.gauge.value = gauge
            s.p.gauge.zone = s.p.gauge._zone_of(gauge)
        tiles = E3._attack_row(s, kind, pattern, phase, dist, _warn_moments(hit), setup=setup)
        out += [(im, t) for im, t in tiles]
    return out


def scene_warn_crasher(s):
    return _boss_rows(s, 'crasher', [('smash', 1, 200, 0.1), ('combo', 1, 230, 0.1), ('slam', 1, 450, 0.3), ('leap', 1, 500, 0.4),
                                     ('toss', 1, 450, 0.3), ('rubble', 1, 450, 0.5), ('charge', 1, 750, 0.3), ('pillars', 2, 450, 0.5)])


def scene_warn_gatekeeper(s):
    return _boss_rows(s, 'gatekeeper', [('slam', 1, 220, 0.25), ('shove', 1, 150, 0.1), ('charge', 1, 700, 0.3),
                                        ('vault', 1, 500, 0.4), ('call', 1, 500, 0.4)])


def scene_warn_ark(s):
    return _boss_rows(s, 'ark', [('barrage', 1, 450, 0.25), ('slash', 1, 400, 0.05), ('absorb', 2, 400, 0.5),
                                 ('overcharge', 2, 400, 0.3), ('field', 1, 300, 0.25), ('crystals', 3, 400, 0.3)])


def scene_warn_normal(s):
    """일반 적 셋: 간수 강타, 사냥개 덮치기, 슬럼 휘두르기 (예고 깜빡임을 바꿨는지)."""
    import b0_shots as B
    import enemy_kinds
    import game_world
    import options
    import play_mode
    out = []
    for kind, move, dist in (('guard', 'heavy', 170), ('hound', 'pounce', 350), ('slum', 'swing', 150)):
        p = B.practice_room(s)
        options.test_mode = True
        e = enemy_kinds.make(kind, p.x + dist, p.y, play_mode.room, p)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        e.rng = random.Random(5)
        e._pick_move = lambda d, dy, m=move: m
        e.attacks = 1
        e.cooldown = 0.0
        s.step(4)
        if e.state == 'IDLE':
            e.see()
        if not _until(s, lambda: e.state == 'ATTACK', 360):
            continue
        w = e._windup_time()
        for text, target in (('예고 시작', 0.05), ('예고 55%', w * 0.55), ('예고 끝 -0.05s', w - 0.05)):
            _until(s, lambda: e.attack_time >= target or e.state != 'ATTACK', 200)
            out.append((_crop(s, s.grab(), (e.x + p.x) / 2, p.y, 560, 360), f'{kind} {move} · {text}'))
    return out


# ----- 2. N-00 -----
def _origin_setup(s, phase=1, gap=470, gauge=30, px=None):
    """결전 방(아크 방)에 N-00을 세운다. 주인공은 넓은 바닥, N-00은 오른쪽 gap px."""
    import game_world
    import origin
    import e3_shots as E3
    st, ark = E3._start(s, 'ark', 1, lambda p, b: None)
    if ark in game_world.world[game_world.LAYER_ENEMY]:
        game_world.remove_object(ark)
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    b = origin.spawn(st.room, s.p)
    b.finish_intro()
    st.boss = b
    b.phase = phase
    b.command_done = True
    b.cooldown = 99.0
    room = st.room
    x = px if px is not None else 15 * T
    s.p.x = x
    s.p.y = origin.floor_at(room, x, 2 * T + 4)
    s.p.vx = s.p.vy = 0.0
    s.p.face_dir = 1
    s.p.gauge.value = gauge
    s.p.gauge.zone = s.p.gauge._zone_of(gauge)
    b.x = x + gap
    b.alt = origin.floor_at(room, b.x, s.p.y + 4)
    b.y = b.alt + origin.O['hover']
    b.face_dir = -1
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    b.rng = random.Random(4)
    if phase >= 2:
        b.hp = b.max_hp * (0.6 if phase == 2 else 0.3)
    room.far_mix = 1.0
    s.step(30)
    return st, b


def _hz(name):
    import game_world
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


def _w(k):
    return lambda b: b.attack_time >= b._windup_time() * k


def _after(sec):
    return lambda b: b.attack_time >= b._windup_time() + sec


def _blade_mode(mode):
    return lambda b: any(bl.mode == mode for bl in b.blades)


ORIGIN_PLAN = {
    # 패턴: (페이즈, 거리, [(글, 조건, 더 돌릴 프레임), ...])  조건은 패턴 시작부터
    'thrust': (1, 470, [('날아감', _blade_mode('fly'), 3), ('닿음', lambda b: _blade_mode('return')(b) or b.state != 'ATTACK', 0),
                        ('남음 +0.4s', None, 24)]),
    'rain': (1, 300, [('날아감(내리꽂힘)', _blade_mode('fly'), 2), ('닿음(꽂힘)', lambda b: bool(_hz('StuckBlade')), 1),
                      ('남음 +0.4s', None, 24)]),
    'fan': (1, 470, [('날아감(벰)', _after(0.05), 0), ('닿음', _after(0.12), 0), ('남음 +0.4s', _after(0.5), 0)]),
    'prison': (1, 470, [('날아감(조임)', _after(0.04), 0), ('닿음', lambda b: b.pd.get('closed'), 1), ('남음 +0.3s', None, 18)]),
    'volley': (1, 380, [('날아감(뻗음)', lambda b: b.volley_phase(b.attack_time)[0] == 'out', 6),
                        ('닿음(다 뻗음)', lambda b: b.volley_phase(b.attack_time)[0] == 'hold', 2),
                        ('남음(돌아옴)', lambda b: b.volley_phase(b.attack_time)[0] == 'back', 8)]),
    'pillar': (2, 470, [('솟음', lambda b: bool(_hz('Pillar')), 2), ('닿음', None, 5), ('남음 +0.5s', None, 30)]),
    'chunk': (2, 470, [('날아감', lambda b: bool(_hz('Chunk')), 12), ('닿음', lambda b: bool(_hz('Pillar')), 1),
                       ('남음 +0.4s', None, 24)]),
    'greatblade': (3, 470, [('날아감(내리꽂힘)', lambda b: bool(_hz('GreatBlade')), 5),
                            ('닿음', lambda b: any(g.stage == 'stuck' for g in _hz('GreatBlade')), 1), ('남음 +0.5s', None, 30)]),
    'meteor': (3, 470, [('날아감', lambda b: any(m.stage == 'fall' for m in _hz('Meteor')), 6),
                        ('닿음', lambda b: any(m.stage == 'rest' for m in _hz('Meteor')), 1), ('남음 +0.4s', None, 24)]),
    'burst': (1, 300, [('터짐', lambda b: b.pd.get('done'), 1), ('퍼짐 +0.15s', None, 9), ('남음 +0.5s', None, 21)]),
    'qi': (2, -420, [('날아감', lambda b: bool(_hz('QiWave')), 6), ('닿음/지나감', lambda b: bool(_hz('QiWave')), 22),
                    ('남음', lambda b: not _hz('QiWave'), 4)]),
}


def _origin_row(s, pattern, gauge=30, crop=(TW, TH), extra_full=False):
    phase, gap, moments = ORIGIN_PLAN[pattern]
    st, b = _origin_setup(s, phase, gap, gauge)
    import origin
    if pattern not in origin.PATTERNS and pattern != 'qi':
        return []
    if pattern == 'burst':
        b.self_gauge = 100.0
    try:
        b.start_pattern(pattern)
    except Exception as ex:                       # 예전 코드에 없는 패턴
        print('패턴 없음', pattern, ex)
        return []
    out = []

    def cxy():
        return (b.x + s.p.x) / 2, min(b.y, s.p.y)
    w = b._windup_time()
    for text, k in (('예고 시작', 0.06), ('예고 진행 55%', 0.55), ('예고 끝 -0.05s', None)):
        target = 0.06 if k == 0.06 else (w * k if k else w - 0.05)
        _until(s, lambda: b.attack_time >= target or b.state != 'ATTACK', 600)
        out.append((_crop(s, s.grab(), *cxy(), *crop), f'N-00 {pattern} {phase}P · {text}'))
    for text, cond, extra in moments:
        if cond is not None:
            _until(s, lambda: bool(cond(b)), 500)
        if extra:
            s.step(extra)
        out.append((_crop(s, s.grab(), *cxy(), *crop), f'N-00 {pattern} {phase}P · {text}'))
    return out


def _mk_origin_scene(pattern):
    def f(s):
        return _origin_row(s, pattern)
    return f


for _p in ORIGIN_PLAN:
    globals()['scene_origin_' + _p] = _mk_origin_scene(_p)


def scene_idle(s):
    out = []
    for phase in (1, 2, 3):
        st, b = _origin_setup(s, phase, 420)
        for i in range(2):
            s.step(13)
            out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, s.p.y, TW, TH), f'N-00 {phase}P 서 있음 +{i * 0.22:.2f}s'))
    st, b = _origin_setup(s, 3, 420)
    out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, s.p.y, 1500, 760, up=0.8), 'N-00 3P 서 있음 · 넓게'))
    return out


def _seq(s, b, n, every, w=1300, h=760, center=None, label=''):
    out = []
    for i in range(n):
        s.step(every)
        cx, cy = center() if center else ((b.x + s.p.x) / 2, s.p.y)
        out.append((_crop(s, s.grab(), cx, cy, w, h, up=0.8), f'{label} +{(i + 1) * every / 60:.2f}s'))
    return out


def scene_ult_great(s):
    st, b = _origin_setup(s, 3, 430)
    b.start_pattern('greatblade')
    return _seq(s, b, 16, 9, label='대검')            # N1: 시작 멈춤(0.45초)만큼 길게 (떨어짐·닿음까지)


def scene_ult_burst(s):
    st, b = _origin_setup(s, 1, 300)
    b.self_gauge = 100.0
    b.start_pattern('burst')
    return _seq(s, b, 16, 9, label='오버로드 폭발')


def scene_phase(s):
    out = []
    import cut_in
    for nxt in (2, 3):
        st, b = _origin_setup(s, nxt - 1, 430)
        if nxt == 3:
            b.command_done = True
        b.hp = b.max_hp * ((0.69 if nxt == 2 else 0.39))
        b.cooldown = 0.0
        b._check_phase()
        b._begin_shift()
        for i in range(6):
            s.step(9 if i < 5 else 30)
            if cut_in.running():
                img = s.grab()
            else:
                img = s.grab()
            out.append((_crop(s, img, (b.x + s.p.x) / 2, s.p.y, 1100, 640, up=0.8), f'{nxt}페이즈로 +{(i + 1) * 0.15:.2f}s'))
    return out


def scene_complex(s):
    """가장 복잡한 순간 (화면 전체): 3P 대검 닿음, 3P 낙하 + 관통, 오버로드 폭발."""
    out = []
    st, b = _origin_setup(s, 3, 430)
    b.start_pattern('greatblade')
    _until(s, lambda: any(g.stage == 'stuck' for g in _hz('GreatBlade')), 400)
    s.step(2)
    out.append((s.grab(), '3P 대검 닿은 직후 (화면 전체)'))
    st, b = _origin_setup(s, 3, 430)
    b.start_pattern('meteor')
    s.step(20)
    b.start_pattern('volley')
    _until(s, lambda: b.volley_phase(b.attack_time)[0] == 'out', 300)
    s.step(4)
    out.append((s.grab(), '3P 낙하 예고 + 관통 뻗음 (화면 전체)'))
    st, b = _origin_setup(s, 1, 300)
    b.self_gauge = 100.0
    b.start_pattern('burst')
    _until(s, lambda: b.pd.get('done'), 300)
    s.step(6)
    out.append((s.grab(), '오버로드 폭발 +0.1s (화면 전체)'))
    return out


def scene_bright(s):
    """밝은 방(주인공 게이지 75%, 각성 빛)에서 예고 진행 55%."""
    import e3_shots as E3
    out = []
    for kind, pattern, phase, dist in (('crasher', 'slam', 1, 450), ('gatekeeper', 'charge', 1, 700), ('ark', 'barrage', 1, 450)):
        def setup(s, st, b):
            s.p.gauge.value = 75
            s.p.gauge.zone = s.p.gauge._zone_of(75)
        out += E3._attack_row(s, kind, pattern, phase, dist, [('밝은 방 · 예고 55%', lambda b: b.attack_time >= b._windup_time() * 0.55, 0),
                                                            ('밝은 방 · 예고 끝', lambda b: b.attack_time >= b._windup_time() - 0.05, 0)],
                              setup=setup)
    for pattern in ('fan', 'prison', 'rain', 'thrust'):
        phase, gap, _m = ORIGIN_PLAN[pattern]
        st, b = _origin_setup(s, phase, gap, 75)
        b.start_pattern(pattern)
        w = b._windup_time()
        for text, target in (('밝은 방 · 예고 55%', w * 0.55), ('밝은 방 · 예고 끝', w - 0.05)):
            _until(s, lambda: b.attack_time >= target, 300)
            out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, s.p.y), f'N-00 {pattern} · {text}'))
    return out


def scene_reduce_flash(s):
    import options
    out = []
    for flag in (False, True):
        options.reduce_flash = flag
        word = '켬' if flag else '끔'
        for pattern in ('fan', 'prison'):
            phase, gap, _m = ORIGIN_PLAN[pattern]
            st, b = _origin_setup(s, phase, gap)
            b.start_pattern(pattern)
            w = b._windup_time()
            _until(s, lambda: b.attack_time >= w - 0.04, 300)
            out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, s.p.y), f'{pattern} 잠김 · 번쩍임 줄이기 {word}'))
            _until(s, lambda: b.attack_time >= w + 0.06, 300)
            out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, s.p.y), f'{pattern} 닿음 · 번쩍임 줄이기 {word}'))
        st, b = _origin_setup(s, 3, 430)
        b.start_pattern('greatblade')
        _until(s, lambda: any(g.stage == 'stuck' for g in _hz('GreatBlade')), 400)
        s.step(2)
        out.append((_crop(s, s.grab(), (b.x + s.p.x) / 2, s.p.y), f'대검 닿음 · 번쩍임 줄이기 {word}'))
    options.reduce_flash = False
    return out


def scene_overlap(s):
    """새 예고 그림 위에 실제 판정(초록 테두리)을 겹쳐 그린다 (예고가 판정보다 작거나 크지 않은지)."""
    from PIL import ImageDraw
    import origin
    out = []

    def box(img, rect, color=(60, 255, 90)):
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = rect
        a, b_ = s.screen_of(x0, y1)
        c, e = s.screen_of(x1, y0)
        d.rectangle((a, b_, c, e), outline=color, width=2)

    def circle(img, x, y, r, color=(60, 255, 90)):
        d = ImageDraw.Draw(img)
        cx, cy = s.screen_of(x, y)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=2)

    def line(img, x0, y0, x1, y1, half, color=(60, 255, 90)):
        import math
        d = ImageDraw.Draw(img)
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * half, dx / n * half
        pts = [s.screen_of(x0 + nx, y0 + ny), s.screen_of(x1 + nx, y1 + ny), s.screen_of(x1 - nx, y1 - ny), s.screen_of(x0 - nx, y0 - ny)]
        d.polygon(pts, outline=color)

    for pattern in ('fan', 'prison', 'thrust', 'volley', 'rain', 'pillar', 'meteor', 'greatblade', 'burst', 'chunk', 'qi'):
        if pattern not in ORIGIN_PLAN:
            continue
        phase, gap, _m = ORIGIN_PLAN[pattern]
        st, b = _origin_setup(s, phase, gap)
        if pattern == 'burst':
            b.self_gauge = 100.0
        try:
            b.start_pattern(pattern)
        except Exception:
            continue
        w = b._windup_time()
        _until(s, lambda: b.attack_time >= w * 0.7, 400)
        img = s.grab()
        O = origin.O
        if pattern == 'fan':
            box(img, b.fan_box())
        elif pattern == 'prison':
            ring = b.prison_ring()
            if ring:
                (cx, cy), r, k = ring
                circle(img, cx, cy, O['prison_r'] - 40)
                circle(img, cx, cy, O['prison_r'], (60, 160, 255))
        elif pattern == 'thrust':
            import math
            for bl, ang, locked in b.thrust_aims():
                a = math.radians(ang)
                line(img, bl.x, bl.y, bl.x + math.cos(a) * 900, bl.y + math.sin(a) * 900, 16 + 21)
        elif pattern == 'volley':
            import math
            cx, cy = b.body_center()
            for a, reach in b.pd['lines']:
                r = math.radians(a)
                line(img, cx + math.cos(r) * 90, cy + math.sin(r) * 90, cx + math.cos(r) * (reach + 42), cy + math.sin(r) * (reach + 42), 16 + 21)
        elif pattern == 'rain':
            for x, land in b.pd['drops']:
                box(img, (x - 16, land, x + 16, land + 200))
        elif pattern == 'pillar':
            for x, f, kind, wall in b.pd['spots']:
                col = int(x // T)
                box(img, ((col) * T, f, (col + 1) * T, f + (2 if kind == 'low' else 3) * T))
        elif pattern == 'meteor':
            for m in _hz('Meteor'):
                box(img, (m.x - O['meteor_w'] / 2, m.floor, m.x + O['meteor_w'] / 2, m.floor + 170))
        elif pattern == 'greatblade':
            col = b.great_column()
            if col:
                x, f, locked, k = col
                box(img, (x - O['great_w'] / 2, f - 30, x + O['great_w'] / 2, f + 500))
        elif pattern == 'burst':
            cx, cy = b.body_center()
            circle(img, cx, cy, O['burst_r'])
        elif pattern == 'chunk':
            s.step(20)
            img = s.grab()
            for c in _hz('Chunk'):
                box(img, (c.tx - T / 2, c.ty, c.tx + T / 2, c.ty + 2 * T))
        elif pattern == 'qi':
            for q in _hz('QiWave') + _hz('QiWarn'):
                if hasattr(q, 'rect'):
                    box(img, q.rect())
        if pattern in ('burst', 'meteor', 'rain', 'pillar'):
            out.append((_crop(s, img, (b.x + s.p.x) / 2, s.p.y, 1300, 820, up=0.8), f'{pattern} · 판정(초록) 겹침'))
        else:
            out.append((_crop(s, img, (b.x + s.p.x) / 2, s.p.y, 900, 560), f'{pattern} · 판정(초록) 겹침'))
    return out


def scene_qi_hit(s):
    """N1-fix: 달리는 검기 위에 실제 판정(초록)을 겹친다 (짙은 앞날 = 판정 안, 꼬리·위 불꽃 = 판정 밖). 2P 하나, 3P 둘."""
    from PIL import ImageDraw
    out = []

    def box(img, rect, color=(60, 255, 90)):
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = rect
        a, b_ = s.screen_of(x0, y1)
        c, e = s.screen_of(x1, y0)
        d.rectangle((a, b_, c, e), outline=color, width=2)

    for phase, wait in ((2, 14), (3, 44)):
        st, b = _origin_setup(s, phase, -420)
        b.start_pattern('qi')
        _until(s, lambda: bool(_hz('QiWave')), 400)
        s.step(wait)
        img = s.grab()
        plain = img.copy()
        for q in _hz('QiWave'):
            box(img, q.rect())
        cx = sum(q.x for q in _hz('QiWave')) / max(1, len(_hz('QiWave')))
        out.append((_crop(s, plain, cx - 60, s.p.y, 900, 420), f'{phase}P 검기 (원래 크기)'))
        out.append((_crop(s, img, cx - 60, s.p.y, 900, 420), f'{phase}P 검기 · 판정(초록) 겹침'))
    return out


def scene_qi_step(s):
    """N1-fix(지휘 결정 C): N-00이 높은 단 위에 떠 있고 주인공은 아래 바닥. 검이 주인공 바닥의 출발점까지 날아가 꽂히고
    검기가 그 바닥을 달린다. 예고(띠·내리찍을 자리)도 그 바닥에 있어야 한다."""
    import origin
    out = []
    st, b = _origin_setup(s, 2, 470)
    room = st.room
    sx = None
    for x in range(int(s.p.x) + 200, int(s.p.x) + 900, 16):          # 주인공 오른쪽에서 한 칸 이상 높은 단을 찾아 그 위에 띄운다
        if origin.floor_at(room, x, s.p.y + 300) - s.p.y >= 50 and origin.floor_at(room, x + 60, s.p.y + 300) - s.p.y >= 50:
            sx = x + 60
            break
    if sx is None:
        print('단을 찾지 못함')
        return out
    b.x = sx
    b.alt = origin.floor_at(room, sx, s.p.y + 300)
    b.y = b.alt + origin.O['hover']
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    s.step(10)
    if not hasattr(b, 'qi_launch') or b.qi_launch() is None:
        print('검기 자리 없음 (이 코드는 단 위에서 쏘지 않는다)')
    b.start_pattern('qi')
    shots = [('예고 50%', _w(0.5), 0), ('예고 끝 -0.05s', _w(0.94), 0), ('꽂힘', lambda b: b.pd.get('fired'), 2),
             ('달림 +0.3s', _after(0.3), 0)]
    for text, cond, extra in shots:
        _until(s, lambda: cond(b), 400)
        s.step(extra)
        cx = (b.x + b.pd.get('x0', b.x)) / 2
        out.append((_crop(s, s.grab(), cx - 80, s.p.y + 60, 900, 460), f'2P 단 위에서 검기 · {text}'))
    return out


def scene_qi_phase(s):
    """N1-fix(지휘 결정 A): 3페이즈로 넘어가는 연출(컷인·'해방'·고리·대사) 바로 뒤 첫 고르기가 검기다.
    전환 연출이 검기 예고를 가리지 않는지, 예고 시간이 그대로인지 본다 (전환 -> 예고 시작 시간을 글로 남긴다)."""
    import cut_in
    out = []
    st, b = _origin_setup(s, 2, 470)
    b.cooldown = 0.0
    b.next_phase = 3
    b._begin_shift()
    t_shift = [None]

    def shifted():
        if b.phase == 3 and t_shift[0] is None:
            t_shift[0] = b.time
        return b.phase == 3
    _until(s, shifted, 300)
    s.step(1)
    out.append((_crop(s, s.grab(), b.x - 200, s.p.y + 60, 900, 460), '3P 전환 순간 (컷인)'))
    _until(s, lambda: not cut_in.running(), 200)
    s.step(12)
    out.append((_crop(s, s.grab(), b.x - 200, s.p.y + 60, 900, 460), '컷인 끝 +0.2s'))
    _until(s, lambda: b.pattern == 'qi' and b.state == 'ATTACK', 400)
    s.step(3)
    gap = b.time - (t_shift[0] or b.time)
    out.append((_crop(s, s.grab(), b.x - 200, s.p.y + 60, 900, 460), f'검기 예고 시작 (전환 뒤 {gap:.2f}s)'))
    _until(s, lambda: _w(0.5)(b), 200)
    out.append((_crop(s, s.grab(), b.x - 200, s.p.y + 60, 900, 460), '검기 예고 50%'))
    _until(s, lambda: b.pd.get('fired'), 200)
    s.step(3)
    out.append((_crop(s, s.grab(), b.x - 200, s.p.y + 60, 900, 460), '꽂힘'))
    print('전환 -> 검기 예고 시작', round(gap, 2), 's / 패턴', b.pattern)
    return out


def scene_idle_arc(s):
    """N1-fix: 서 있는 N-00 가까이 (칼끝 잔광, 검 사이 불꽃). 페이즈마다 불꽃이 켜진 순간을 기다려 찍는다."""
    import origin_fx
    out = []
    for phase in (1, 2, 3):
        st, b = _origin_setup(s, phase, 420)
        s.step(20)
        if phase >= 2:
            _until(s, lambda: hasattr(origin_fx, 'arc_now') and origin_fx.arc_now(b) is not None, 400)   # 시각표는 그리기 없이도 돈다
        bx, by = b.body_center()
        out.append((_crop(s, s.grab(), bx, by - 120, 520, 420, up=0.5), f'N-00 {phase}P 서 있음 (가까이)'))
    return out


SCENES = ['warn_crasher', 'warn_gatekeeper', 'warn_ark', 'warn_normal'] + ['origin_' + p for p in ORIGIN_PLAN] + \
         ['idle', 'ult_great', 'ult_burst', 'phase', 'complex', 'bright', 'reduce_flash']
BOARD = {'warn_crasher': ('N1_warn_crasher', 4), 'warn_gatekeeper': ('N1_warn_gatekeeper', 4), 'warn_ark': ('N1_warn_ark', 4),
         'warn_normal': ('N1_warn_normal', 3), 'idle': ('N1_idle', 2), 'ult_great': ('N1_ult_great', 4),
         'ult_burst': ('N1_ult_burst', 4), 'phase': ('N1_phase', 3), 'complex': ('N1_complex', 1), 'bright': ('N1_bright', 2),
         'reduce_flash': ('N1_reduce_flash', 5), 'overlap': ('N1_overlap', 3), 'qi_hit': ('N1_qi_hit', 2), 'idle_arc': ('N1_idle_arc', 3),
         'qi_step': ('N1_qi_step', 4), 'qi_phase': ('N1_qi_phase', 5)}
for _p in ORIGIN_PLAN:
    BOARD['origin_' + _p] = ('N1_origin_' + _p, 6)
ROW_SCENES = ('warn_crasher', 'warn_gatekeeper', 'warn_ark', 'warn_normal', 'bright', 'phase')   # 칸 묶음마다 전 줄 다음 후 줄


def shoot(a):
    import options
    from x4_shots import Shooter
    import e3_shots as E3
    s = Shooter(a.display)
    E3._install_clock(s)
    options.test_mode = True
    out = os.path.join(a.out, a.tag)
    os.makedirs(out, exist_ok=True)
    for name in a.scene or SCENES:
        random.seed(11)
        fn = globals().get('scene_' + name)
        if fn is None:
            print('없는 장면', name)
            continue
        tiles = fn(s)
        labels = []
        for i, (img, text) in enumerate(tiles):
            img.save(os.path.join(out, f'{name}_{i}.png'))
            labels.append(text)
        json.dump(dict(labels=labels, note=NOTES.get(name, '')), open(os.path.join(out, f'{name}.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
        print(a.tag, name, len(tiles), '장')
    s.close()


def compose(a):
    from PIL import Image
    from x4_shots import label, sheet
    names = a.scene or list(BOARD)
    for name in names:
        if name not in BOARD:
            continue
        title, cols = BOARD[name]
        rows = {}
        pair = a.pair.split(',')
        title = title.replace('N1_', a.prefix + '_', 1)
        for tag, word in ((pair[0], '전'), (pair[1], '후')):
            jp = os.path.join(a.out, tag, f'{name}.json')
            if not os.path.exists(jp):
                continue
            meta = json.load(open(jp, encoding='utf-8'))
            rows[tag] = [label(Image.open(os.path.join(a.out, tag, f'{name}_{i}.png')).convert('RGB'), f'{word} · {t}')
                         for i, t in enumerate(meta['labels'])]
        rows = {k: v for k, v in rows.items() if v}
        if not rows:
            continue
        tiles = []
        size = next(iter(rows.values()))[0].size
        blank = Image.new('RGB', size, (24, 24, 24))
        if name in ROW_SCENES:
            n = max(len(r) for r in rows.values())
            for k in range(0, n, cols):
                for tag in pair:
                    r = rows.get(tag, [])[k:k + cols]
                    if not r and tag not in rows:
                        continue
                    tiles += [t if t.size == size else t.resize(size) for t in r] + [blank] * (cols - len(r))
        else:
            for tag in pair:
                r = rows.get(tag, [])
                for k in range(0, len(r), cols):
                    part = r[k:k + cols]
                    tiles += [t if t.size == size else t.resize(size) for t in part] + [blank] * (cols - len(part))
        sheet(tiles, cols, os.path.join(a.review, f'{title}.png'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('shoot', 'compose'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'n1_raw'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    ap.add_argument('--scene', nargs='*')
    ap.add_argument('--pair', default='before,after', help='compose: 전·후 태그 (N1-fix: after,fix)')
    ap.add_argument('--prefix', default='N1', help='compose: 판 이름 앞머리 (N1-fix: N1fix)')
    a = ap.parse_args()
    if a.what == 'shoot':
        shoot(a)
    else:
        compose(a)


if __name__ == '__main__':
    main()
