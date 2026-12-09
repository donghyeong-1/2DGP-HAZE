"""O3 최종 보스 '실험체 N-00 원형' 이펙트 (2026-12-09): tools/make_fx2.py에 레시피를 더한다 (haze-fx 절차, code-drawn, 이미지 모델 없음).

  python tools/make_fx2.py --look origin-burst origin-aura-3     # 모아 보기 (shots/fx/<이름>.png)
  python tools/make_fx2.py --o3                                  # O3 이펙트 전부를 게임 파일로 굽는다

색 규칙 (사용자 2026-12-09 "N-00 원형의 무기랑 이펙트를 빨간색으로 가자 주인공의 각성 상태를 항상 유지하는 듯한 느낌"):
- 보스의 빛·궤적·폭발 = 보석 같은 진홍(ruby): 어두운 와인 -> 루비 -> 장밋빛 붉음 -> 분홍 흰 심 -> 흰색.
  위험 레드(critical, 주황 기운의 #ec3a48)·저주·피격 붉음과 갈리게 푸른 기운이 도는 붉음에 밝은 심을 둔다.
- 결정 조각 = 석류(garnet): 더 어둡고 탁한 붉음. 빛나는 진홍과 부서지는 덩이가 한눈에 갈린다.
- 예고 = 노랑 하나(config.FALL_WARN_COLOR, E2와 같은 warn 띠): 표시(origin-mark)·대검 기둥(origin-column).
주인공의 청록 타격(hit-*)·초승달·대시 줄과 헷갈리지 않게 십자 별빛 대신 비스듬한 X 반짝임과 마름모 결정을 쓴다.
덩이(보이는 면)는 원·고리로 칠하지 않는다: 불덩이(FLAME)·결정 조각(SHARD)·바늘(needle)을 겹쳐 만든다 (빛 층의 둥근 빛은 괜찮다).
"""
import math
import os
import random

M = None          # make_fx2 모듈 (register에서 받는다)

O3_NAMES = ('origin-trail', 'origin-blade-hit', 'origin-vanish', 'origin-appear', 'origin-rain-impact', 'origin-fan',
            'origin-block', 'origin-prison-close', 'origin-gather', 'origin-burst', 'origin-pillar-rise', 'origin-pillar-break',
            'origin-chunk-impact', 'origin-great-impact', 'origin-meteor-impact', 'origin-absorb', 'origin-phase', 'origin-death',
            'origin-summon', 'origin-aura-1', 'origin-aura-2', 'origin-aura-3', 'origin-aura-low', 'origin-mark', 'origin-column',
            'origin-aim', 'origin-prison-ring', 'origin-burst-ring', 'origin-fan-warn')

TAU = math.tau
WHITE = (255, 255, 255)
BUILDERS = {}     # 이름 -> build(look): make_fx2.main이 먼저 찾는다 (방향 시트·보스를 세운 반복 시트)
LOOPS = {}        # 보스 몸 뒤에 도는 반복 시트 (오라): 모아 보기에 N-00을 세워 본다
DIRS = {}         # 16방향 한 번 재생 시트 (검 궤적)


def register(mod):
    global M
    M = mod
    fx = mod.fx
    R = mod.RAMPS
    R.setdefault('ruby', [fx.hexc(c) for c in ('#2c0418', '#8c0c38', '#ff2a5a', '#ffa2bc', '#ffffff')])     # 보석 진홍 (빛)
    R.setdefault('garnet', [fx.hexc(c) for c in ('#1c0410', '#4c0a26', '#981840', '#e2507c', '#ffd2de')])   # 결정 조각
    R.setdefault('warn', [fx.hexc(c) for c in ('#4a3606', '#a87e10', '#fad25a', '#fff0b4', '#ffffff')])     # 예고 노랑 (E2와 같다)
    _simple = mod._simple
    P = mod.PLAIN_LOOPS
    E = mod.EFFECTS
    DIRS['origin-trail'] = (dict(size=[48, 48], origin=[24, 24], duration=0.22, fps=30, options=dict(ramp='ruby', seed=601)),
                            _simple(_trail_setup, _trail_draw))
    E['origin-blade-hit'] = (dict(size=[72, 72], origin=[36, 36], duration=0.3, fps=30, options=dict(ramp='ruby', seed=602)),
                             _simple(_bhit_setup, _bhit_draw))
    E['origin-vanish'] = (dict(size=[100, 130], origin=[50, 124], duration=0.36, fps=30, options=dict(ramp='ruby', seed=603)),
                          _simple(_vanish_setup, _vanish_draw))
    E['origin-appear'] = (dict(size=[100, 130], origin=[50, 124], duration=0.4, fps=30, options=dict(ramp='ruby', seed=604)),
                          _simple(_appear_setup, _appear_draw))
    E['origin-rain-impact'] = (dict(size=[96, 64], origin=[48, 58], duration=0.4, fps=30, options=dict(ramp='ruby', seed=605, ground=0)),
                               _simple(_rain_setup, _rain_draw))
    E['origin-fan'] = (dict(size=[170, 250], origin=[22, 125], duration=0.4, fps=30, options=dict(ramp='ruby', seed=606)),
                       _simple(_fan_setup, _fan_draw))
    E['origin-block'] = (dict(size=[70, 90], origin=[30, 45], duration=0.3, fps=30, options=dict(ramp='ruby', seed=607)),
                         _simple(_block_setup, _block_draw))
    E['origin-prison-close'] = (dict(size=[240, 240], origin=[120, 120], duration=0.45, fps=30, options=dict(ramp='ruby', seed=608)),
                                _simple(_prison_setup, _prison_draw))
    P['origin-gather'] = (dict(size=[200, 200], origin=[100, 100], duration=0.6, fps=30, options=dict(ramp='ruby', seed=609, period=0.6)),
                          mod._periodic(_gather_draw))
    E['origin-burst'] = (dict(size=[440, 440], origin=[220, 220], duration=0.72, fps=30, options=dict(ramp='ruby', seed=610)),
                         _simple(_burst_setup, _burst_draw))
    E['origin-pillar-rise'] = (dict(size=[120, 90], origin=[60, 84], duration=0.4, fps=30, options=dict(ramp='ruby', seed=611, ground=0)),
                               _simple(_prise_setup, _prise_draw))
    E['origin-pillar-break'] = (dict(size=[160, 170], origin=[80, 85], duration=0.42, fps=30,
                                     options=dict(ramp='ruby', seed=612, ground=60)), _simple(_pbreak_setup, _pbreak_draw))
    E['origin-chunk-impact'] = (dict(size=[90, 64], origin=[45, 58], duration=0.4, fps=30, options=dict(ramp='ruby', seed=613, ground=0)),
                                _simple(_chunk_setup, _chunk_draw))
    E['origin-great-impact'] = (dict(size=[340, 240], origin=[170, 228], duration=0.66, fps=30,
                                     options=dict(ramp='ruby', seed=614, ground=0)), _simple(_great_setup, _great_draw))
    E['origin-meteor-impact'] = (dict(size=[160, 120], origin=[80, 112], duration=0.6, fps=30,
                                      options=dict(ramp='ruby', seed=615, ground=0)), _simple(_meteor_setup, _meteor_draw))
    P['origin-absorb'] = (dict(size=[24, 24], origin=[12, 12], duration=0.4, fps=30, options=dict(ramp='ruby', seed=616, period=0.4)),
                          mod._periodic(_absorb_draw))
    E['origin-phase'] = (dict(size=[340, 340], origin=[170, 170], duration=0.6, fps=30, options=dict(ramp='ruby', seed=617)),
                         _simple(_phase_setup, _phase_draw))
    E['origin-death'] = (dict(size=[300, 300], origin=[150, 200], duration=0.9, fps=30, options=dict(ramp='ruby', seed=618, ground=30)),
                         _simple(_death_setup, _death_draw))
    E['origin-summon'] = (dict(size=[110, 170], origin=[55, 162], duration=0.5, fps=30, options=dict(ramp='ruby', seed=619, ground=0)),
                          _simple(_summon_setup, _summon_draw))
    for lv, (r0, n, ln, shards) in {1: (26, 5, 16, 0), 2: (30, 8, 24, 3), 3: (34, 11, 36, 5)}.items():
        LOOPS[f'origin-aura-{lv}'] = (dict(size=[220, 220], origin=[110, 206], duration=1.2, fps=30,
                                           options=dict(ramp='ruby', seed=620 + lv, period=1.2, r0=r0, n=n, ln=ln, shards=shards, lv=lv)),
                                      mod._periodic(_aura_draw))
    LOOPS['origin-aura-low'] = (dict(size=[220, 220], origin=[110, 206], duration=1.2, fps=30,
                                     options=dict(ramp='ruby', seed=624, period=1.2)), mod._periodic(_aura_low_draw))
    P['origin-mark'] = (dict(size=[76, 24], origin=[38, 17], duration=0.5, fps=30, options=dict(ramp='warn', seed=625, period=0.5)),
                        mod._periodic(_mark_draw))
    P['origin-column'] = (dict(size=[70, 60], origin=[35, 60], duration=0.5, fps=30,
                               options=dict(ramp='warn', seed=626, period=0.5, tile=60)), mod._periodic(_column_draw))
    for name in DIRS:
        BUILDERS[name] = _build_dir16
    for name in LOOPS:
        BUILDERS[name] = _build_aura
    _register_states()
    register_o4(mod)


def _K():
    from fxkit import CHUNK, EMBER, FLAME, MOTE, PUFF, SHARD, SPARK, STREAK, TWINKLE  # noqa: F401
    return dict(CHUNK=CHUNK, EMBER=EMBER, FLAME=FLAME, MOTE=MOTE, PUFF=PUFF, SHARD=SHARD, SPARK=SPARK, STREAK=STREAK, TWINKLE=TWINKLE)


def _frac(x):
    return x - math.floor(x)


def _oe(t):
    return 1 - 2 ** (-10 * max(0.0, min(1.0, t)))


def _G():
    return M.RAMPS['garnet']


def _hot(R):
    """터지는 순간의 불덩이 색: 흰 심 -> 분홍 흰 -> 장밋빛 -> 루비 (진홍 띠로 식는다)."""
    return [WHITE] * 3 + [(255, 230, 236), R[3], R[2], R[1]]


def _glint(p, x, y, arm, color, w=1.0):
    """비스듬한 X 반짝임 (주인공 쪽의 + 십자와 갈린다): 긴 대각 하나 + 짧은 대각 하나."""
    a = arm * 0.707
    p.line(x - a, y - a, x + a, y + a, color, w)
    b = arm * 0.42
    p.line(x - b, y + b, x + b, y - b, color, w)


def _gem(p, x, y, r, R, a=1.0, tall=1.6):
    """세로로 긴 마름모 결정 하나: 어두운 테 -> 몸 -> 빛 받은 한 면 -> 흰 끝."""
    pts = [(x, y - r * tall), (x + r, y), (x, y + r * tall), (x - r, y)]
    p.poly(pts, R[1], a)
    inner = [(x, y - r * tall * 0.72), (x + r * 0.62, y), (x, y + r * tall * 0.72), (x - r * 0.62, y)]
    p.poly(inner, R[2], a)
    p.line(x - r * 0.5, y - r * 0.2, x, y - r * tall * 0.7, R[3], 1.0, a=a)
    p.px(x, y - r * tall * 0.55, WHITE)


def _shard(p, x0, y0, x1, y1, w, R, k=0.0, tip=WHITE):
    """결정 가시 하나: 뿌리(x0, y0) 폭 w에서 끝(x1, y1)으로 좁아지는 삼각 결정. 어두운 몸 -> 진홍 속 -> 빛 받은 한 변 -> 흰 끝.
    k(0~1)가 커지면 식는다 (색이 내려가고 조각나며 사라진다). 빛줄기(바늘)처럼 보이지 않게 뿌리가 넓다."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    if ln < 2:
        return
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    a = 1.0 if k < 0.55 else max(0.0, 1 - (k - 0.55) / 0.45)
    p.poly([(x0 + nx, y0 + ny), (x1, y1), (x0 - nx, y0 - ny)], R[1] if k < 0.6 else R[0], a)
    p.poly([(x0 + nx * 0.45, y0 + ny * 0.45), (x0 + dx * 0.86, y0 + dy * 0.86), (x0 - nx * 0.3, y0 - ny * 0.3)],
           R[2] if k < 0.5 else R[1], a)
    p.line(x0 + nx, y0 + ny, x1, y1, R[3] if k < 0.35 else R[2], 1.0, a=a)
    if tip is not None and k < 0.4:
        p.px(x1, y1, tip)


def _spikes(p, cx, cy, n, r0, r1, w, R, k, seed=0.0, a0=0.0, spread=TAU, tip=WHITE):
    """결정 가시 n개: (cx, cy)에서 r0~r1로 뻗는 삼각 결정 (길이·각도가 조금씩 다르다)."""
    for i in range(n):
        a = a0 + spread * (i + 0.5) / n + 0.12 * math.sin(i * 2.7 + seed)
        ln = r1 * (0.5 + 0.5 * _frac(math.sin(i * 12.9898 + seed) * 43758.5453))
        if ln <= r0 + 2:
            continue
        c, s = math.cos(a), math.sin(a)
        _shard(p, cx + c * r0, cy + s * r0, cx + c * ln, cy + s * ln, w * (0.7 + 0.5 * _frac(i * 0.618 + seed)), R, k, tip)


# ----- 검 궤적 (16방향, 0번 = 오른쪽, 반시계로 22.5도): 날아가는 결정 검 뒤에 남는 진홍 실선 한 토막 + 흩어지는 알갱이 -----
def _trail_setup(ps, lights, rng, R, o):
    k = _K()
    a = math.radians(o.get('dir', 0.0))
    dx, dy = math.cos(a), -math.sin(a)                       # 그림 좌표 (y 아래)
    for _ in range(4):
        s = rng.range(2, 14)
        ps.spawn(k['MOTE'], -dx * s + rng.range(-1.5, 1.5), -dy * s + rng.range(-1.5, 1.5), -dx * rng.range(10, 50) + rng.range(-20, 20),
                 -dy * rng.range(10, 50) + rng.range(-20, 20), rng.range(0.12, 0.22), rng.range(1.0, 1.6))
    return dict(d=(dx, dy))


def _trail_draw(p, u, R, o, x):
    dx, dy = x['d']
    v = min(1.0, u / 0.2)
    ln = 18 * (1 - 0.55 * v)
    head = 2 + 6 * v                                          # 토막이 뒤로 처지며 가늘어진다
    if v < 1:
        x0, y0 = -dx * head, -dy * head
        x1, y1 = -dx * (head + ln), -dy * (head + ln)
        p.needle(x0, y0, x1, y1, R[2] if v < 0.5 else R[1], 2.6 * (1 - v) + 0.6)
        if v < 0.45:
            p.line(x0, y0, x0 - dx * ln * 0.45, y0 - dy * ln * 0.45, R[3], 1.0)
        p.glow_line(x0, y0, x1, y1, 6, R[2], 60 * (1 - v))


# ----- 검 적중 (주인공을 베거나 기둥을 깰 때): 비스듬한 X 반짝임 -> 루비 결정 조각이 튀고 진홍 불티가 흩어진다 -----
def _bhit_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['FLAME'], 0, 0, 8, (40, 160), (0.08, 0.16), size=(1.6, 2.6), ramp=_hot(R))
    ps.burst(k['SHARD'], 0, 0, 9, (120, 300), (0.2, 0.3), size=(0.6, 1.2), ramp=_G())
    ps.burst(k['SPARK'], 0, 0, 10, (180, 420), (0.12, 0.26))
    lights.add(0, 0, 34, R[2], 140, 0.2)
    return {}


def _bhit_draw(p, u, R, o, x):
    if u < 0.12:
        arm = 16 * (1 - u / 0.12) + 4
        _glint(p, 0, 0, arm, WHITE if u < 0.06 else R[3], 1.6)
        p.glow(0, 0, 18, R[3], 120 * (1 - u / 0.12))


# ----- 순간이동: 사라짐 (몸 높이의 세로 틈이 좁아지며 결정 조각이 옆으로 흩어지고 알갱이가 솟는다) / 나타남 (틈이 열리며 조각이 모인다) -----
def _vanish_setup(ps, lights, rng, R, o):
    k = _K()
    for i in range(16):
        y = -rng.range(8, 84)
        side = -1 if i % 2 else 1
        ps.spawn(k['SHARD'], side * rng.range(2, 10), y, side * rng.range(80, 220), -rng.range(20, 90), rng.range(0.2, 0.34),
                 rng.range(0.6, 1.2), ramp=_G())
    for _ in range(14):
        ps.spawn(k['EMBER'], rng.range(-14, 14), -rng.range(10, 80), rng.range(-20, 20), -rng.range(60, 140), rng.range(0.24, 0.36))
    lights.add(0, -44, 44, R[2], 120, 0.26)
    return {}


def _crack(p, top, bot, wob, w, R, hot, seed=0.0, a=1.0):
    """몸 높이의 세로 금: 지그재그로 꺾인 가는 줄 (어두운 테 + 밝은 심)."""
    pts = []
    n = 9
    for i in range(n + 1):
        y = top + (bot - top) * i / n
        x = wob * math.sin(i * 2.3 + seed) * (0.4 + 0.6 * (i % 2))
        pts.append((x, y))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        p.line(x0, y0, x1, y1, R[1], w + 1.6, a=a)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        p.line(x0, y0, x1, y1, hot, w, a=a)
    return pts


def _vanish_draw(p, u, R, o, x):
    v = u / 0.24
    if v < 1:
        top, bot = -86 + 40 * _oe(v), -4 - 30 * _oe(v)          # 금이 위아래에서 가운데로 닫힌다
        _crack(p, top, bot, 3 + 3 * (1 - v), 2.2 * (1 - v) + 0.8, R, WHITE if v < 0.35 else R[3], seed=1.0, a=1.0 if v < 0.6 else 2.5 - 2.5 * v)
        p.glow_line(0, top, 0, bot, 14, R[2], 110 * (1 - v))
        if v < 0.25:
            _glint(p, 0, (top + bot) / 2, 18, WHITE, 1.6)


def _appear_setup(ps, lights, rng, R, o):
    k = _K()
    for _ in range(18):                                      # 바깥에서 몸쪽으로 빨려드는 줄기 (점점 빨라진다)
        a = rng.range(0, TAU)
        r = rng.range(30, 46)
        cy = -44
        ps.spawn(k['STREAK'], math.cos(a) * r, cy + math.sin(a) * r * 1.2, -math.cos(a) * rng.range(40, 70),
                 -math.sin(a) * rng.range(40, 80), rng.range(0.16, 0.22), 1.0)
    ps.burst(k['SHARD'], 0, -44, 10, (90, 220), (0.22, 0.3), size=(0.6, 1.1), delay=(0.2, 0.22), ramp=_G())
    ps.burst(k['SPARK'], 0, -44, 10, (140, 320), (0.14, 0.24), delay=(0.2, 0.22))
    lights.add(0, -44, 54, R[2], 150, 0.36)
    return {}


def _appear_draw(p, u, R, o, x):
    v = (u - 0.18) / 0.22
    if 0 < v < 1:
        g = _oe(v * 1.6)
        top, bot = -44 - 46 * g, -44 + 42 * g                    # 가운데에서 위아래로 금이 열린다
        _crack(p, top, bot, 2 + 4 * v, 2.6 * (1 - v) + 0.8, R, WHITE if v < 0.3 else R[3], seed=2.0, a=1.0 if v < 0.6 else 2.5 - 2.5 * v)
        if v < 0.35:
            _glint(p, 0, -44, 26 * (1 - v / 0.35) + 6, WHITE, 2.0)
        p.glow_line(0, top, 0, bot, 16, R[2], 130 * (1 - v))


# ----- 검비 착지 (기준점 = 바닥, 검이 꽂힌 자리): 흰 점 -> 위로 V자로 튀는 결정 조각 + 바닥을 따라 짧게 달리는 금 + 낮은 먼지 -----
def _rain_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    for side in (-1, 1):
        ps.burst(k['SHARD'], side * 2, -2, 6, (120, 260), (0.24, 0.36), spread=0.6, aim=-math.pi / 2 + side * 0.55, size=(0.6, 1.2),
                 ramp=_G())
        ps.burst(k['FLAME'], side * 3, -2, 6, (120, 260), (0.12, 0.22), spread=0.25, aim=math.pi if side < 0 else 0.0, size=(1.0, 2.0),
                 up=10)
        ps.spawn(k['PUFF'], side * rng.range(6, 14), -2, side * rng.range(60, 130), -rng.range(6, 20), rng.range(0.22, 0.3),
                 rng.range(0.5, 0.7), ramp=D)
    ps.burst(k['SPARK'], 0, -3, 12, (160, 420), (0.16, 0.32), spread=1.6, aim=-math.pi / 2)
    lights.add(0, -6, 30, R[2], 150, 0.24)
    cracks = []
    for side in (-1, 1):
        pts, xx, yy = [(0.0, 0.0)], 0.0, 0.0
        for _ in range(4):
            xx += side * rng.range(5, 8)
            yy = max(-1.5, min(1.5, yy + rng.range(-1.2, 1.2)))
            pts.append((xx, yy))
        cracks.append(pts)
    return dict(cracks=cracks)


def _rain_draw(p, u, R, o, x):
    if u < 0.06:
        _glint(p, 0, -6, 14, WHITE, 1.6)
    if u < 0.32:
        grow = _oe(u / 0.12)
        hot = R[3] if u < 0.14 else R[2] if u < 0.24 else R[1]
        for pts in x['cracks']:
            m = max(2, int(len(pts) * grow))
            for (x0, y0), (x1, y1) in zip(pts[:m], pts[1:m]):
                p.line(x0, y0, x1, y1, R[0], 2.4)
                p.line(x0, y0, x1, y1, hot, 1.0)
                p.glow_line(x0, y0, x1, y1, 6, R[2], 60 * (1 - u / 0.32))


# ----- 부채 베기 (기준점 = 몸 가운데, 오른쪽을 본다): 몸 앞으로 큰 진홍 초승달이 위에서 아래로 쓸고, 안쪽에 가는 잔상 두 줄,
#       끝에서 결정 가루가 바깥으로 흩날린다. 가운데가 굵고 끝이 가늘다 -----
FAN_R = 108


def _fan_setup(ps, lights, rng, R, o):
    k = _K()
    for i in range(16):
        a = math.radians(-95 + 170 * i / 15)
        r = FAN_R + rng.range(-6, 8)
        ps.spawn(k['SHARD'], math.cos(a) * r, math.sin(a) * r, math.cos(a) * rng.range(60, 160) - math.sin(a) * 80,
                 math.sin(a) * rng.range(60, 160) + math.cos(a) * 80, rng.range(0.22, 0.32), rng.range(0.6, 1.1),
                 delay=0.02 + 0.1 * i / 15, ramp=_G())
        ps.spawn(k['MOTE'], math.cos(a) * r, math.sin(a) * r, math.cos(a) * rng.range(40, 120), math.sin(a) * rng.range(40, 120),
                 rng.range(0.2, 0.3), 1.4, delay=0.02 + 0.1 * i / 15)
    lights.add(60, 0, 80, R[2], 110, 0.3)
    return {}


def _fan_draw(p, u, R, o, x):
    import numpy as np
    sweep = _oe(u / 0.14)                                    # 머리: 위(-100도)에서 아래(+80도)로
    tail = _oe(max(0.0, u - 0.08) / 0.3)
    a_head = math.radians(-100 + 180 * sweep)
    a_tail = math.radians(-100 + 180 * tail)
    if a_head - a_tail < 0.04:
        return
    mid = (a_head + a_tail) / 2
    half = (a_head - a_tail) / 2
    fade = 1.0 if u < 0.24 else max(0.0, 1 - (u - 0.24) / 0.14)

    def fn(X, Y):
        r = np.hypot(X, Y)
        ang = np.arctan2(Y, X)
        s = np.clip(1 - np.abs(ang - mid) / max(0.01, half), 0, 1)           # 가운데 1, 끝 0
        w = 1.0 + 11.0 * s ** 0.7                                            # 가운데가 굵다
        d = (r - FAN_R) / w
        inside = (ang >= a_tail) & (ang <= a_head) & (d > -1.0) & (d < 0.35)
        idx = np.full(r.shape, -1, np.int64)
        idx = np.where(inside, 1, idx)
        idx = np.where(inside & (d > -0.75), 2, idx)
        idx = np.where(inside & (d > -0.35) & (s > 0.25), 3, idx)
        idx = np.where(inside & (d > -0.12) & (s > 0.5), 4, idx)
        return idx
    p.shade(-20, -FAN_R - 14, FAN_R + 14, FAN_R + 14, fn, [R[0], R[1], R[2], R[3], WHITE], a=fade)
    for k_, rr in ((0.55, FAN_R - 22), (0.8, FAN_R - 38)):                 # 안쪽 잔상 두 줄 (가늘고 늦다)
        a1 = math.radians(-100 + 180 * _oe(max(0.0, u - 0.02) / 0.16) * k_ + 180 * (1 - k_) * sweep * 0.4)
        a0 = max(a_tail, a1 - 1.2)
        if a1 > a0:
            p.ring(0, 0, rr, 1.0, R[2], a=fade * 0.9, a0=a0, a1=a1)
    p.glow(math.cos(mid) * FAN_R, math.sin(mid) * FAN_R, 40, R[2], 110 * fade)
    if u < 0.12:
        hx, hy = math.cos(a_head) * FAN_R, math.sin(a_head) * FAN_R
        _glint(p, hx, hy, 10, WHITE, 1.4)


# ----- 방벽 막기 (오른쪽이 앞): 몸 앞에 세로 결정판이 번쩍 서고 불티가 앞쪽으로 튕겨 나간다 -----
def _block_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['SPARK'], 8, 0, 12, (160, 380), (0.12, 0.24), spread=1.4, aim=0.0, up=40)
    ps.burst(k['SHARD'], 8, 0, 5, (80, 200), (0.18, 0.26), spread=1.2, aim=0.0, size=(0.5, 0.9), ramp=_G())
    lights.add(8, 0, 36, R[2], 130, 0.2)
    return {}


def _block_draw(p, u, R, o, x):
    v = u / 0.26
    if v >= 1:
        return
    a = 1.0 if v < 0.5 else 2 - 2 * v
    s = 1 + 0.18 * _oe(v * 2)
    for dy, h, ww in ((0, 30, 9), (-20, 14, 5), (18, 16, 5)):               # 판 셋 (가운데 큰 것, 위아래 작은 것)
        cx = 6 + (0 if dy == 0 else 3)
        pts = [(cx, dy - h * s), (cx + ww * s, dy), (cx, dy + h * s), (cx - ww * 0.6 * s, dy)]
        p.poly(pts, R[1], a)
        p.line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], R[3] if v < 0.4 else R[2], 1.2, a=a)
        p.line(pts[1][0], pts[1][1], pts[2][0], pts[2][1], R[2], 1.0, a=a)
    if v < 0.25:
        _glint(p, 10, -4, 16, WHITE, 1.6)


# ----- 감옥 닫힘 (기준점 = 고리 가운데): 둘레의 검 그림자 열둘이 가운데로 꽂히고 -> 흰 점 -> 결정 조각이 바깥으로 터진다 -----
def _prison_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['FLAME'], 0, 0, 14, (60, 220), (0.12, 0.24), size=(1.6, 3.0), delay=(0.15, 0.17), ramp=_hot(R))
    ps.burst(k['SHARD'], 0, 0, 22, (160, 360), (0.24, 0.36), size=(0.7, 1.3), delay=(0.15, 0.17), ramp=_G())
    ps.burst(k['SPARK'], 0, 0, 16, (200, 480), (0.16, 0.3), delay=(0.15, 0.17))
    lights.add(0, 0, 70, R[2], 160, 0.42)
    return {}


def _prison_draw(p, u, R, o, x):
    n = 12
    v = u / 0.15
    if v < 1:
        r_out = 96 * (1 - _oe(v) * 0.85)
        for i in range(n):
            a = TAU * i / n + 0.13
            c, s = math.cos(a), math.sin(a)
            _shard(p, c * (r_out + 26), s * (r_out + 26), c * r_out, s * r_out, 6, R, 0.0)
            p.glow_line(c * (r_out + 22), s * (r_out + 22), c * r_out, s * r_out, 6, R[2], 50)
    w = (u - 0.15) / 0.2
    if 0 <= w < 1:
        if w < 0.2:
            _glint(p, 0, 0, 30 * (1 - w / 0.2) + 8, WHITE, 2.2)
        _spikes(p, 0, 0, 8, 4 + 20 * w, 30 + 60 * _oe(w), 11 * (1 - 0.4 * w), R, w, seed=3.0)


# ----- 오버로드 모으기 (반복, 기준점 = 몸 가운데): 진홍 알갱이가 세 갈래 소용돌이로 가운데로 빨려들고, 가운데 결정이 숨 쉰다 -----
def _gather_draw(p, ph, R, o):
    n = 30
    for i in range(n):
        f = _frac(ph * 1.0 + i / n)                           # 0 바깥 -> 1 가운데
        arm = i % 3
        a = arm * TAU / 3 + f * 2.2 + (i // 3) * 0.21
        r = 92 * (1 - f) ** 1.3 + 4
        x, y = math.cos(a) * r, math.sin(a) * r
        col = R[3] if f > 0.7 else R[2] if f > 0.35 else R[1]
        p.px(x, y, col)
        if f > 0.4:
            p.px(x - math.cos(a + 1.2) * 1.5, y - math.sin(a + 1.2) * 1.5, R[1])
        p.glow(x, y, 4, R[2], 26 * f)
    pulse = 0.5 + 0.5 * math.sin(ph * TAU)
    _gem(p, 0, 0, 4 + 2 * pulse, R, tall=1.7)
    p.glow(0, 0, 26 + 8 * pulse, R[2], 90 + 50 * pulse)


# ----- 오버로드 폭발 (기준점 = 몸 가운데, 반지름 ~200): 흰 덩이 -> 진홍 불덩이 무더기가 사방으로 밀려나며 몸통을 이루고, 결정 가시 열여섯이
#       뻗었다 부러지고, 끊어진 굵은 고리가 퍼지며, 석류 조각이 떨어진다 -----
def _burst_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['FLAME'], 0, 0, 40, (40, 300), (0.14, 0.3), size=(3.4, 6.4), ramp=_hot(R))
    ps.burst(k['FLAME'], 0, 0, 120, (260, 900), (0.26, 0.5), size=(2.0, 4.4))
    ps.burst(k['SHARD'], 0, 0, 46, (260, 640), (0.4, 0.7), size=(0.8, 1.6), ramp=_G())
    ps.burst(k['SPARK'], 0, 0, 40, (320, 860), (0.26, 0.6))
    ps.burst(k['EMBER'], 0, 0, 30, (40, 200), (0.5, 0.86), delay=(0.15, 0.3))
    lights.add(0, 0, 200, R[2], 170, 0.7)
    lights.add(0, 0, 80, R[3], 160, 0.3)
    return {}


def _burst_draw(p, u, R, o, x):
    if u < 0.06:
        p.blob(0, 0, 34 if u < 0.035 else 24, WHITE, seed=1.7, rough=0.22)
    v = u / 0.36
    if v < 1:
        _spikes(p, 0, 0, 11, 10 + 40 * v, 60 + 110 * _oe(v * 1.3), 16 * (1 - 0.5 * v), R, v, seed=7.0)
    v = u / 0.5
    if v < 1:
        p.ring(0, 0, 30 + 170 * _oe(v), 6 * (1 - v) + 1.0, WHITE if v < 0.16 else R[3] if v < 0.4 else R[2],
               a=0.85 if v < 0.5 else 1.7 - 1.7 * v, gaps=5, phase=1.1)
        p.glow_ring(0, 0, 30 + 170 * _oe(v), 18, R[2], 90 * (1 - v))


# ----- 기둥 솟음 (기준점 = 바닥): 바닥이 갈라지며 결정 조각이 위로 솟고 먼지가 양옆으로 -----
def _prise_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    ps.burst(k['SHARD'], 0, -2, 14, (160, 360), (0.26, 0.38), spread=1.1, aim=-math.pi / 2, size=(0.7, 1.3), ramp=_G())
    ps.burst(k['SPARK'], 0, -2, 12, (180, 420), (0.16, 0.3), spread=1.2, aim=-math.pi / 2)
    ps.burst(k['CHUNK'], 0, -2, 6, (120, 260), (0.3, 0.4), spread=1.6, aim=-math.pi / 2, up=40, ramp=D)
    for side in (-1, 1):
        ps.spawn(k['PUFF'], side * 14, -2, side * rng.range(80, 150), -10, 0.3, rng.range(0.6, 0.8), ramp=D)
    lights.add(0, -10, 40, R[2], 130, 0.3)
    return {}


def _prise_draw(p, u, R, o, x):
    v = u / 0.22
    if v < 1:
        _spikes(p, 0, -1, 5, 2, 30 + 40 * _oe(v), 10 * (1 - 0.4 * v), R, v, seed=2.0, a0=-math.pi * 0.8, spread=math.pi * 0.6)
        p.line(-24 * _oe(v), 0, 24 * _oe(v), 0, R[3] if v < 0.5 else R[2], 1.4)
        p.glow_line(-24, 0, 24, 0, 8, R[2], 80 * (1 - v))


# ----- 기둥 부서짐 (기준점 = 기둥 가운데, 바닥 = +60): 석류 조각이 사방으로 쏟아져 바닥에서 튀고, 흰 금이 번쩍인다 -----
def _pbreak_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    for _ in range(22):
        ps.spawn(k['SHARD'], rng.range(-14, 14), rng.range(-50, 50), rng.range(-200, 200), rng.range(-260, 40), rng.range(0.3, 0.42),
                 rng.range(0.8, 1.5), ramp=_G())
    ps.burst(k['CHUNK'], 0, 0, 10, (100, 260), (0.3, 0.42), up=80, ramp=_G())
    ps.burst(k['SPARK'], 0, 0, 14, (200, 460), (0.18, 0.32))
    for side in (-1, 1):
        ps.spawn(k['PUFF'], side * 10, 56, side * rng.range(60, 120), -14, 0.32, 0.8, ramp=D)
    lights.add(0, 0, 60, R[2], 140, 0.3)
    return {}


def _pbreak_draw(p, u, R, o, x):
    if u < 0.1:
        for i, (a, ln) in enumerate(((-1.2, 40), (1.9, 34), (0.4, 28), (-2.4, 30))):
            p.needle(0, 0, math.cos(a) * ln, math.sin(a) * ln, WHITE if u < 0.05 else R[3], 2.2)


# ----- 결정 덩이 착지 (기준점 = 바닥): 작은 결정 조각 + 먼지 + 불티 -----
def _chunk_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    ps.burst(k['SHARD'], 0, -2, 10, (120, 280), (0.24, 0.34), spread=2.2, aim=-math.pi / 2, size=(0.6, 1.1), ramp=_G())
    ps.burst(k['SPARK'], 0, -2, 8, (140, 320), (0.14, 0.26), spread=2.0, aim=-math.pi / 2)
    for side in (-1, 1):
        ps.spawn(k['PUFF'], side * 8, -2, side * rng.range(60, 120), -8, 0.28, 0.6, ramp=D)
    lights.add(0, -6, 30, R[2], 120, 0.22)
    return {}


def _chunk_draw(p, u, R, o, x):
    if u < 0.08:
        _glint(p, 0, -6, 12, WHITE, 1.4)
    v = u / 0.22
    if v < 1:
        p.ring(0, -1, 6 + 26 * _oe(v), 2.2 * (1 - v) + 0.6, R[3] if v < 0.3 else R[2], sy=0.22, a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=5, phase=0.4)


# ----- 대검 착지 (기준점 = 바닥, 가장 무거운 한 방): 흰 기둥 -> 바닥을 따라 양옆으로 달리는 진홍 불길과 누운 고리 ->
#       위로 부채꼴로 솟는 결정 가시 -> 바닥 균열 -> 석류 조각과 먼지가 내려앉는다 -----
def _great_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    ps.burst(k['FLAME'], 0, -6, 24, (40, 220), (0.12, 0.24), spread=2.4, aim=-math.pi / 2, size=(2.6, 4.6), ramp=_hot(R))
    for side in (-1, 1):
        ps.burst(k['FLAME'], side * 6, -4, 40, (240, 640), (0.2, 0.42), spread=0.3, aim=math.pi if side < 0 else 0.0, size=(1.6, 3.4),
                 up=30)
        for _ in range(3):
            ps.spawn(k['PUFF'], side * rng.range(10, 40), -3, side * rng.range(160, 320), -rng.range(10, 40), rng.range(0.3, 0.42),
                     rng.range(0.8, 1.2), ramp=D)
    ps.burst(k['SHARD'], 0, -6, 30, (220, 560), (0.4, 0.62), spread=2.2, aim=-math.pi / 2, size=(0.8, 1.6), ramp=_G())
    ps.burst(k['SPARK'], 0, -6, 34, (300, 760), (0.24, 0.5), spread=2.4, aim=-math.pi / 2)
    ps.burst(k['CHUNK'], 0, -4, 14, (160, 400), (0.4, 0.6), spread=2.0, aim=-math.pi / 2, up=80, ramp=D)
    lights.add(0, -20, 140, R[2], 170, 0.6)
    lights.add(0, -10, 50, R[3], 160, 0.26)
    cracks = []
    for side in (-1, 1):
        for branch in range(2):
            pts, xx, yy = [(0.0, 0.0)], 0.0, 0.0
            for _ in range(10 - branch * 4):
                xx += side * rng.range(8, 14)
                yy = max(-3.0, min(3.0, yy + rng.range(-1.8, 1.8)))
                pts.append((xx, yy))
            cracks.append(pts)
    return dict(cracks=cracks)


def _great_draw(p, u, R, o, x):
    if u < 0.07:
        w = 22 if u < 0.035 else 12
        p.needle(0, 0, 0, -200, WHITE, w)
        p.blob(0, -6, 26 if u < 0.035 else 16, WHITE, seed=0.9, rough=0.2)
    v = u / 0.3
    if v < 1:
        _spikes(p, 0, -2, 9, 4, 50 + 90 * _oe(v * 1.4), 16 * (1 - 0.4 * v), R, v, seed=5.0, a0=-math.pi * 0.94,
                spread=math.pi * 0.88)
    v = u / 0.42
    if v < 1:
        p.ring(0, -2, 16 + 150 * _oe(v), 4 * (1 - v) + 1.0, WHITE if v < 0.16 else R[3], sy=0.18, a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=8, phase=0.6)
    if u < 0.6:
        grow = _oe(u / 0.2)
        hot = R[3] if u < 0.22 else R[2] if u < 0.4 else R[1]
        for pts in x['cracks']:
            m = max(2, int(len(pts) * grow))
            for (x0, y0), (x1, y1) in zip(pts[:m], pts[1:m]):
                p.line(x0, y0, x1, y1, R[0], 3.0)
                p.line(x0, y0, x1, y1, hot, 1.2)
                if u < 0.4:
                    p.glow_line(x0, y0, x1, y1, 8, R[2], 70 * (1 - u / 0.4))


# ----- 결정 낙하 착지 (기준점 = 바닥): 대검보다 작게, 위로 튀는 결정 + 누운 고리 + 짧은 금 -----
def _meteor_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    ps.burst(k['FLAME'], 0, -4, 14, (40, 180), (0.1, 0.2), spread=2.4, aim=-math.pi / 2, size=(2.0, 3.4), ramp=_hot(R))
    ps.burst(k['SHARD'], 0, -4, 18, (180, 420), (0.3, 0.46), spread=2.0, aim=-math.pi / 2, size=(0.7, 1.3), ramp=_G())
    ps.burst(k['SPARK'], 0, -4, 16, (220, 520), (0.18, 0.36), spread=2.2, aim=-math.pi / 2)
    for side in (-1, 1):
        ps.spawn(k['PUFF'], side * 12, -3, side * rng.range(100, 200), -14, 0.34, 0.9, ramp=D)
    lights.add(0, -10, 70, R[2], 150, 0.4)
    return {}


def _meteor_draw(p, u, R, o, x):
    if u < 0.06:
        p.blob(0, -6, 16 if u < 0.03 else 10, WHITE, seed=2.6, rough=0.24)
    v = u / 0.24
    if v < 1:
        _spikes(p, 0, -2, 6, 3, 30 + 40 * _oe(v), 10 * (1 - 0.4 * v), R, v, seed=8.0, a0=-math.pi * 0.92, spread=math.pi * 0.84)
    v = u / 0.34
    if v < 1:
        p.ring(0, -2, 10 + 64 * _oe(v), 3 * (1 - v) + 0.8, WHITE if v < 0.2 else R[3], sy=0.2, a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=6, phase=0.2)


# ----- 흡수 줄기의 알갱이 하나 (반복, 길을 따라 여러 개를 늘어놓는다): 작은 마름모 결정이 숨 쉬며 빛난다 -----
def _absorb_draw(p, ph, R, o):
    pulse = 0.5 + 0.5 * math.sin(ph * TAU)
    _gem(p, 0, 0, 2.2 + 0.8 * pulse, R, tall=1.5)
    p.glow(0, 0, 9, R[2], 80 + 60 * pulse)
    a = ph * TAU
    p.px(math.cos(a) * 6, math.sin(a) * 6, R[3])


# ----- 페이즈 전환 (기준점 = 몸 가운데): 흰 점 -> 굵게 끊어진 고리가 퍼지고 결정 가시가 둘레로 뻗으며 진홍 불덩이가 밀려난다 -----
def _phase_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['FLAME'], 0, 0, 40, (160, 520), (0.2, 0.4), size=(1.6, 3.2))
    ps.burst(k['SHARD'], 0, 0, 28, (200, 520), (0.34, 0.52), size=(0.8, 1.5), ramp=_G())
    ps.burst(k['SPARK'], 0, 0, 24, (260, 640), (0.2, 0.42))
    lights.add(0, 0, 120, R[2], 160, 0.5)
    return {}


def _phase_draw(p, u, R, o, x):
    if u < 0.06:
        _glint(p, 0, 0, 40, WHITE, 3.0)
    v = u / 0.3
    if v < 1:
        _spikes(p, 0, 0, 10, 16 + 40 * v, 60 + 70 * _oe(v), 13 * (1 - 0.4 * v), R, v, seed=4.0)
    v = u / 0.44
    if v < 1:
        p.ring(0, 0, 20 + 140 * _oe(v), 5 * (1 - v) + 1.0, WHITE if v < 0.16 else R[3], a=1.0 if v < 0.5 else 2 - 2 * v, gaps=7,
               phase=0.3)
        p.glow_ring(0, 0, 20 + 140 * _oe(v), 14, R[2], 80 * (1 - v))


# ----- 죽음 (기준점 = 발 위 30, 바닥 = +30): 몸이 결정으로 부서진다. 흰 금 -> 석류·루비 조각 수십이 터져 바닥에서 튀고, 진홍 알갱이가
#       흩어지며 천천히 식는다 -----
def _death_setup(ps, lights, rng, R, o):
    k = _K()
    for _ in range(44):
        ps.spawn(k['SHARD'], rng.range(-16, 16), rng.range(-60, 20), rng.range(-260, 260), rng.range(-360, 20), rng.range(0.5, 0.86),
                 rng.range(0.8, 1.8), delay=rng.range(0.04, 0.1), ramp=_G() if rng.chance(0.6) else None)
    ps.burst(k['CHUNK'], 0, -20, 16, (120, 340), (0.5, 0.8), up=120, delay=(0.04, 0.1), ramp=_G())
    ps.burst(k['FLAME'], 0, -20, 30, (80, 360), (0.2, 0.4), size=(1.6, 3.2), delay=(0.04, 0.08), ramp=_hot(R))
    ps.burst(k['EMBER'], 0, -20, 30, (40, 160), (0.6, 0.86), delay=(0.1, 0.3))
    ps.burst(k['SPARK'], 0, -20, 26, (200, 560), (0.3, 0.6), delay=(0.04, 0.08))
    lights.add(0, -20, 110, R[2], 170, 0.8)
    return dict(cracks=[(rng.range(0, TAU), rng.range(20, 44)) for _ in range(9)])


def _death_draw(p, u, R, o, x):
    if u < 0.09:                                             # 몸에 흰 금이 달린다
        g = _oe(u / 0.06)
        for a, ln in x['cracks']:
            p.needle(0, -24, math.cos(a) * ln * g, -24 + math.sin(a) * ln * g * 1.6, WHITE, 2.4)
    elif u < 0.14:
        _glint(p, 0, -24, 40, WHITE, 3.0)
    v = (u - 0.08) / 0.4
    if 0 < v < 1:
        _spikes(p, 0, -24, 9, 6 + 30 * v, 50 + 60 * _oe(v), 12 * (1 - 0.4 * v), R, v, seed=9.0)


# ----- 동료 등장 (기준점 = 발밑): 위에서 진홍 빛줄기가 꽂히고, 바닥에 누운 고리가 퍼지며 결정 조각이 솟는다 -----
def _summon_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['SHARD'], 0, -2, 14, (120, 300), (0.26, 0.4), spread=1.4, aim=-math.pi / 2, size=(0.6, 1.2), delay=(0.1, 0.12), ramp=_G())
    ps.burst(k['SPARK'], 0, -2, 12, (160, 380), (0.16, 0.3), spread=1.6, aim=-math.pi / 2, delay=(0.1, 0.12))
    ps.burst(k['EMBER'], 0, -20, 16, (20, 80), (0.3, 0.4), delay=(0.12, 0.2))
    lights.add(0, -40, 60, R[2], 130, 0.46)
    return {}


def _summon_draw(p, u, R, o, x):
    v = u / 0.12
    if v < 1:                                                # 빛줄기가 위에서 내려꽂힌다
        y1 = -150 + 150 * _oe(v)
        p.needle(0, -160, 0, y1, R[2], 6, tip=WHITE)
        p.glow_line(0, -160, 0, y1, 12, R[2], 90)
    w = (u - 0.1) / 0.3
    if 0 < w < 1:
        p.needle(0, 0, 0, -150 * (1 - w), R[3] if w < 0.3 else R[2], 8 * (1 - w) + 1, tip=WHITE)
        p.ring(0, -1, 8 + 40 * _oe(w), 2.4 * (1 - w) + 0.6, R[3] if w < 0.3 else R[2], sy=0.24, a=1.0 if w < 0.5 else 2 - 2 * w,
               gaps=5, phase=0.5)


# ----- 오라 (반복, 기준점 = 발밑, 몸 뒤에 그린다): 가슴 높이를 가운데로 결정 가시가 둘러선 진홍 후광. 주인공의 청록 아지랑이(위로 솟는
#       불꽃 모양)와 모양·크기가 다르다: 가시 + 끊어진 테 + (2·3페이즈) 둘레를 도는 결정 조각, 3페이즈는 가시가 길고 위로 불티가 솟는다 -----
AURA_CY = -62
AURA_SPAN = {1: 150, 2: 220, 3: 290}         # 후광이 덮는 각도 (도, 위가 가운데). 페이즈마다 넓어져 몸을 감싼다


def _aura_draw(p, ph, R, o):
    """머리·어깨 뒤의 결정 후광: 위쪽 반원에 삼각 결정이 둘러서고(위가 가장 길다), 뿌리를 잇는 가는 테가 빛난다.
    1페이즈 = 좁은 왕관, 2페이즈 = 어깨까지 + 떠도는 결정, 3페이즈 = 몸을 거의 감싸고 길게 숨 쉬며 불티가 솟는다."""
    r0, n, ln, lv = o['r0'], o['n'], o['ln'], o['lv']
    cy = AURA_CY
    span = math.radians(AURA_SPAN[lv])
    start = -math.pi / 2 - span / 2
    for j in range(12):                                   # 빛은 후광 호(위쪽)를 따라서만 (아래로 동그라미가 닫히지 않게)
        aa = start + span * (j + 0.5) / 12
        p.glow(math.cos(aa) * r0, cy + math.sin(aa) * r0, 10 + 2 * lv, R[2], 16 + 6 * lv)
    for i in range(n):
        f = (i + 0.5) / n
        a = start + span * f + 0.05 * math.sin(i * 3.3 + lv)
        rnd = _frac(math.sin(i * 12.9898 + lv) * 43758.5453)
        top = math.cos((f - 0.5) * math.pi)                # 가운데(위) 1, 끝 0
        pulse = 0.5 + 0.5 * math.sin(ph * TAU * (1 if lv < 3 else 2) + i * 2.1)
        length = ln * (0.35 + 0.65 * top) * (0.7 + 0.3 * rnd) * (0.82 + 0.18 * pulse)
        c, s = math.cos(a), math.sin(a)
        x0, y0 = c * (r0 - 2), cy + s * (r0 - 2)
        x1, y1 = c * (r0 + length), cy + s * (r0 + length)
        _shard(p, x0, y0, x1, y1, 3.6 + 1.6 * lv * (0.5 + 0.5 * top), R, 0.0 if pulse > 0.3 else 0.2,
               tip=WHITE if (lv == 3 or pulse > 0.8) else R[3])
    p.ring(0, cy, r0 - 3, 1.0, R[2], a0=start, a1=start + span, gaps=n, phase=ph * TAU / n)
    k = o['shards']
    for j in range(k):                                    # 후광 둘레를 떠도는 결정 (한 주기에 한 칸 돈다: 이음매 없음)
        a = TAU * (j + ph) / k
        rr = r0 + ln * 0.75
        x, y = math.cos(a) * rr, cy + math.sin(a) * rr * 0.5 - 6
        _gem(p, x, y, 1.8 + (lv - 2) * 0.6, R, tall=1.8)
        p.glow(x, y, 6, R[2], 36)
    if lv >= 3:                                           # 위로 솟는 불티
        for j in range(9):
            f = _frac(ph + j / 9)
            x = (j - 4) * 8 + 3 * math.sin(f * TAU + j)
            y = cy - r0 * 0.6 - f * 64
            if f < 0.85:
                p.px(x, y, R[3] if f < 0.4 else R[2])
                p.glow(x, y, 3, R[2], 22 * (1 - f))


def _aura_low_draw(p, ph, R, o):
    """무릎 꿇음·죽음: 빛이 가라앉는다 (짧고 어두운 가시, 아래로 떨어지는 불씨)."""
    cy = AURA_CY + 18
    p.glow(0, cy, 34, R[1], 40)
    for i in range(7):
        a = -math.pi / 2 + TAU * i / 7
        c, s = math.cos(a), math.sin(a)
        pulse = 0.5 + 0.5 * math.sin(ph * TAU + i * 2.1)
        p.needle(c * 24, cy + s * 24, c * (28 + 4 * pulse), cy + s * (28 + 4 * pulse), R[1], 1.6)
    for j in range(5):
        f = _frac(ph + j / 5)
        x = (j - 2) * 9
        y = cy + f * 40
        if f < 0.8:
            p.px(x, y, R[2] if f < 0.3 else R[1])


# ----- 낙하 표시 (반복, 노랑, 기준점 = 바닥): 납작한 마름모 테 + 양끝에서 가운데로 조여 드는 꺾쇠, 가운데 점이 숨 쉰다 -----
def _mark_draw(p, ph, R, o):
    w = 30
    p.glow(0, -2, 26, R[2], 100)
    pts = [(-w, 0), (0, -5), (w, 0), (0, 5)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        p.line(x0, y0, x1, y1, R[1], 2.0)
        p.line(x0, y0, x1, y1, R[2], 1.0)
    for side in (-1, 1):
        for i in range(2):
            f = _frac(ph + i * 0.5)
            cx = side * (w + 2 - 22 * f)
            col = R[3] if f > 0.5 else R[2]
            p.line(cx, 0, cx + side * 4, -4, col, 1.4)
            p.line(cx, 0, cx + side * 4, 4, col, 1.4)
    pulse = 0.5 + 0.5 * math.sin(ph * TAU)
    p.px(0, 0, WHITE if pulse > 0.5 else R[3])
    p.glow(0, 0, 6, R[3], 60 + 50 * pulse)


# ----- 대검 기둥 예고 (세로 타일, 노랑, 길이는 게임이 draw_beam으로 이어 붙인다): 양옆 테 두 줄 + 아래로 흐르는 꺾쇠 -----
def _column_draw(p, ph, R, o):
    h = o['tile']
    half = 27
    for side in (-1, 1):
        p.line(side * half, -h, side * half, 0, R[2], 1.6)
        p.line(side * (half - 2), -h, side * (half - 2), 0, R[1], 1.0)
        p.glow_line(side * half, -h, side * half, 0, 5, R[2], 30)
    for i in range(2):
        y = -h + _frac(ph + i * 0.5) * h                       # 위에서 아래로 (한 주기에 반 타일씩: 이어 붙여도 맞는다)
        for dx in (-1, 1):
            p.line(0, y + 6, dx * 12, y - 2, R[2], 1.6)
        p.px(0, y + 6, R[3])
    p.glow_line(0, -h, 0, 0, 22, R[1], 26)


# ----- 굽기: 16방향 한 번 재생 시트 / 보스를 세워 보는 반복 오라 -----
def _build_dir16(name, look):
    fx = M.fx
    meta, create = DIRS[name]
    variants = [fx.render(meta, create, dir=v * 22.5) for v in range(16)]
    show = [f for v in (0, 2, 4, 6, 8, 12) for f in variants[v][:4]]
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), cols=8, origin=meta['origin'],
                      label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(variants[0])}f x 16 dirs")
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta), variants)
    print('구움', name, info['frames'], '프레임 16방향')


def _build_aura(name, look):
    import json
    fx = M.fx
    meta, create = LOOPS[name]
    frames = fx.render(meta, create)
    w, h = meta['size']
    ox, oy = meta['origin']
    lv = meta['options'].get('lv', 1)
    body = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', f"v6_origin{'' if lv == 1 else f'_p{lv}'}_idle_1.png")
    if 'low' in name:
        body = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'v6_origin_kneel_1.png')
    hero = fx.Image.open(body).convert('RGBA') if os.path.exists(body) else None
    if hero is not None:                                     # 게임 크기(2배)의 반 = 시트 크기. 발(캔버스 248)을 기준점에
        hero = hero.resize((hero.width // 2, hero.height // 2), fx.Image.NEAREST)
    cols = 6
    pick = frames[::3]
    out = fx.Image.new('RGB', (cols * w * 2, ((len(pick) + cols - 1) // cols) * h * 2), (14, 16, 26))
    for i, (color, light) in enumerate(pick):
        cell = fx.Image.new('RGB', (w, h), (14, 16, 26))
        la = fx.np.asarray(light, fx.np.float32)
        base = fx.np.clip(fx.np.asarray(cell, fx.np.float32) + la[..., :3] * (la[..., 3:4] / 255.0) * 0.85, 0, 255)
        cell = fx.Image.fromarray(base.astype(fx.np.uint8), 'RGB')
        cell.paste(color, (0, 0), color)
        if hero is not None and i % 2 == 0:
            cell.paste(hero, (ox - hero.width // 2, oy - 124), hero)
        out.paste(cell.resize((w * 2, h * 2), fx.Image.NEAREST), ((i % cols) * w * 2, (i // cols) * h * 2))
    path = os.path.join(fx.ROOT, 'shots', 'fx', name + '.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta), [frames])
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(id='aura/' + name, loop=True)
    data.pop('duration', None)
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움', name, info['frames'], '프레임 (반복)')


# ===== O3-fix (2026-12-09): 점선 예고를 구운 결정 그림으로 (지휘 검토 "어두운 배경에서 약하고 모두 같은 점이라 기계적") =====
# 색은 적 공격 예고 노랑(warn) 그대로, 진홍은 실제 공격(판정)의 색이다. 상태(밝기 단계·잠김·진행)마다 한 장씩 굽고 게임이 고른다:
#   origin-aim         줄 예고 조각 (32방향 x [보통 밝기 4단계 + 잠김 4단계]). 게임이 줄 따라 늘어놓고 검 -> 과녁 쪽으로 흘린다
#   origin-prison-ring 감옥 고리 (진행 12장: 검이 선 자리 230px에서 판정 경계 190px로 조여 든다, 결정 가시는 안쪽을 겨눈다)
#   origin-burst-ring  오버로드 고리 (진행 12장: 닿는 거리 400px 고리가 처음부터 흐리게 보이고, 위에서 시계 방향으로 밝게 차오른다)
#   origin-fan-warn    부채 호 (진행 8장: 몸 앞 반원 220px, 결정 가시가 바깥을 겨눈다. 왼쪽은 게임이 뒤집는다)
STATES = {}       # 이름 -> (meta, 상태 목록(줄마다), draw(p, R, **상태))
AIM_DIRS = 32
AIM_LEVELS = 4


def _paint(meta, fn, state):
    fx = M.fx
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=meta['options']['seed'])
    fn(p, M.RAMPS['warn'], **state)
    return p.images()


def _aim_piece(p, R, deg, level, locked):
    """줄 예고 조각 하나: 앞이 뾰족한 결정 파편(어두운 테 -> 노란 몸 -> 밝은 심). level이 클수록(과녁 쪽) 작고 어둡다.
    잠김은 한 단계 굵고 밝다(흰 심)."""
    a = math.radians(deg)
    dx, dy = math.cos(a), -math.sin(a)                       # 그림 좌표 (y 아래)
    nx, ny = -dy, dx
    s = 1.0 - 0.12 * level
    ln = (16.0 if locked else 13.5) * s
    w = (4.2 if locked else 3.4) * s

    def pt(f, side):
        return (dx * ln * f + nx * side, dy * ln * f + ny * side)
    p.glow_line(*pt(0.45, 0), *pt(-0.4, 0), 8 if locked else 6, R[2], 150 if locked else (95, 72, 50, 32)[level])
    outer = R[2] if locked else (R[1] if level < 3 else R[0])                   # 연 하나: 앞이 짧고 뒤가 길게 가늘어진다
    p.poly([pt(0.62, 0), pt(0.12, w / 2 + 0.6), pt(-0.58, 0), pt(0.12, -w / 2 - 0.6)], outer)
    body = R[3] if locked else (R[2] if level < 3 else R[1])
    p.poly([pt(0.54, 0), pt(0.14, w / 2 - 0.2), pt(-0.22, 0), pt(0.14, -w / 2 + 0.2)], body)   # 빛 받은 앞쪽
    core = WHITE if locked else (R[3] if level < 2 else R[2])
    p.line(*pt(0.46, 0), *pt(0.16, 0), core, 1.0)


def _crystal_arc(p, R, cx, cy, r, a0, a1, w, col, edge, seed, n_spk, spk_len, spk_dir, spk_col, tip, sy=1.0, gap=0.16):
    """끊어진 결정 고리 한 구간: a0~a1(라디안, 그림 좌표)을 길이가 다른 토막으로 나누고, 토막 사이마다 결정 가시를 박는다.
    spk_dir 1 = 바깥, -1 = 안쪽. 매끈한 원으로 보이지 않게 토막 길이·가시 길이·각도를 조금씩 흔든다."""
    span = a1 - a0
    if span <= 0.01:
        return
    n = max(1, int(round(n_spk * span / TAU)))
    cuts = [0.0]
    for i in range(1, n):
        cuts.append((i + 0.32 * math.sin(i * 2.31 + seed)) / n)
    cuts.append(1.0)
    for i in range(n):
        u0, u1 = cuts[i], cuts[i + 1]
        g = gap * (u1 - u0) * (0.6 + 0.8 * _frac(math.sin(i * 7.7 + seed) * 91.3))
        b0, b1 = a0 + span * (u0 + g), a0 + span * (u1 - g)
        if b1 - b0 < 0.01:
            continue
        p.ring(cx, cy, r, w + 1.2, edge, sy=sy, a0=b0, a1=b1)
        p.ring(cx, cy, r, w, col, sy=sy, a0=b0, a1=b1)
        if spk_len > 0:                                       # 토막 가운데에 결정 가시 (연 모양, 토막마다 길이가 다르다)
            am = (b0 + b1) / 2 + 0.05 * math.sin(i * 3.3 + seed)
            c, s = math.cos(am), math.sin(am) * sy
            ln = spk_len * (0.65 + 0.6 * _frac(math.sin(i * 12.99 + seed) * 437.5))
            x0, y0 = cx + c * r, cy + s * r
            ux, uy = c * spk_dir, s * spk_dir
            nx, ny = -uy, ux
            hw = 2.2 + 0.5 * _frac(i * 0.618 + seed)

            def q(f, side):
                return (x0 + ux * ln * f + nx * side, y0 + uy * ln * f + ny * side)
            p.poly([q(-0.12, 0), q(0.22, hw + 0.6), q(1.0, 0), q(0.22, -hw - 0.6)], edge)
            p.poly([q(-0.02, 0), q(0.24, hw), q(0.9, 0), q(0.24, -hw)], col)
            p.line(*q(0.15, 0), *q(0.78, 0), spk_col, 1.0)
            if tip is not None:
                p.px(*q(0.86, 0), tip)


def _ring_glow(p, R, cx, cy, r, a0, a1, k, sy=1.0, step=None):
    """고리를 따라 이어진 빛 (점처럼 보이지 않게 빛 반지름보다 촘촘히)."""
    step = 4.0 / r
    a = a0
    while a < a1:
        p.glow(cx + math.cos(a) * r, cy + math.sin(a) * r * sy, 9, R[2], k * 0.45)
        a += step


def _prison_ring(p, R, k):
    """감옥: 검이 선 자리(115)에서 판정 경계(95, 게임 190px)로 조여 든다. 가시는 안쪽(가운데의 주인공)을 겨눈다. 끝 25%는 밝게."""
    r = 115 - 20 * min(1.0, k / 0.8) ** 0.8
    hot = k >= 0.75
    col = R[3] if hot else (R[2] if k > 0.3 else R[1])
    _ring_glow(p, R, 0, 0, r, -math.pi, math.pi, 60 + 70 * k + (40 if hot else 0))
    _crystal_arc(p, R, 0, 0, r, -math.pi + 0.1, math.pi + 0.1, 3.0 if hot else 2.4, col, R[0], 11.0, 12, 9 + 5 * k, -1,
                 WHITE if hot else R[3], WHITE if hot else None)


def _burst_ring(p, R, k):
    """오버로드 폭발: 닿는 거리 200(게임 400px) 고리. 처음부터 흐린 고리 전체가 보이고, 위에서 시계 방향으로 밝은 결정 고리가 차오른다.
    다 차면(끝 20%) 고리 전체가 밝아지고 가시 끝이 하얗다. 가시는 바깥(밀려 나가는 폭발)을 겨눈다."""
    top = -math.pi / 2
    _crystal_arc(p, R, 0, 0, 200, top, top + TAU, 1.8, R[1], R[0], 23.0, 26, 7, 1, R[1], None)
    hot = k >= 0.8
    fill = min(1.0, k / 0.8)
    if fill > 0.02:
        _ring_glow(p, R, 0, 0, 200, top, top + TAU * fill, 70 + (60 if hot else 0), step=0.08)
        _crystal_arc(p, R, 0, 0, 200, top, top + TAU * fill, 3.0 if hot else 2.6, R[3] if hot else R[2], R[0], 23.0,
                     26 * fill, 13 + (4 if hot else 0), 1, WHITE if hot else R[3], WHITE if hot else None)


def _fan_warn(p, R, k):
    """부채 호: 몸 앞 반원(반지름 110 = 게임 220px, 세로 0.9). 위 뒤쪽(-100도)에서 앞 아래(+70도)까지. 가시는 바깥(베어 나갈 쪽).
    진행에 따라 호가 위에서 아래로 그어지고(앞쪽 40%), 끝 30%는 밝다."""
    a0, a1 = math.radians(-100), math.radians(70)
    draw = min(1.0, k / 0.4)
    hot = k >= 0.7
    end = a0 + (a1 - a0) * draw
    _ring_glow(p, R, 0, 0, 110, a0, end, 70 + (60 if hot else 0), sy=0.9, step=0.1)
    _crystal_arc(p, R, 0, 0, 110, a0, end, 3.0 if hot else 2.6, R[3] if hot else R[2], R[0], 5.0, 16, 11 + (3 if hot else 0), 1,
                 WHITE if hot else R[3], WHITE if hot else None, sy=0.9)
    if draw < 1.0:                                            # 그어 가는 끝의 밝은 점
        p.glow(math.cos(end) * 110, math.sin(end) * 99, 10, R[3], 140)
        p.px(math.cos(end) * 110, math.sin(end) * 99, WHITE)


def _register_states():
    rows = []
    for v in range(AIM_DIRS):
        rows.append([dict(deg=v * 360 / AIM_DIRS, level=lv, locked=lk) for lk in (False, True) for lv in range(AIM_LEVELS)])
    STATES['origin-aim'] = (dict(size=[24, 24], origin=[12, 12], duration=8 / 30, fps=30, options=dict(seed=631)), rows, _aim_piece)
    STATES['origin-prison-ring'] = (dict(size=[250, 250], origin=[125, 125], duration=12 / 30, fps=30, options=dict(seed=632)),
                                    [[dict(k=i / 11) for i in range(12)]], _prison_ring)
    STATES['origin-burst-ring'] = (dict(size=[424, 424], origin=[212, 212], duration=12 / 30, fps=30, options=dict(seed=633)),
                                   [[dict(k=i / 11) for i in range(12)]], _burst_ring)
    STATES['origin-fan-warn'] = (dict(size=[150, 240], origin=[24, 120], duration=8 / 30, fps=30, options=dict(seed=634)),
                                 [[dict(k=i / 7) for i in range(8)]], _fan_warn)
    for name in STATES:
        BUILDERS[name] = _build_states


def _build_states(name, look):
    fx = M.fx
    meta, rows, fn = STATES[name]
    variants = [[_paint(meta, fn, st) for st in row] for row in rows]
    if name == 'origin-aim':
        show = [f for v in (0, 2, 4, 6, 8, 12, 16, 20) for f in variants[v]]
        zoom, cols = 4, 8
    else:
        show = variants[0]
        zoom, cols = (1 if meta['size'][0] > 300 else 2), (4 if meta['size'][0] > 300 else 6)
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=cols, origin=meta['origin'],
                      label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(variants[0])}f x {len(variants)}")
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta), variants)
    print('구움', name, info['frames'], '프레임')


# ================================================================================================================
# O4 (2026-12-09) 검 날리기를 화려하게: 사용자 "최종 보스 검 날리는거 빨간색 반투명한 잔상이 남는, 블러효과, 이펙트 등으로 조금더 화려하게".
#   origin-blade-ghost  검 잔상 (검 그림 16방향을 진홍으로 다시 칠한 것, 가까움 -> 멂 3단계. 게임이 그릴 때 불투명도를 준다)
#   origin-blade-smear  출발 직후의 스미어 프레임 (검이 진행 반대쪽으로 늘어난 그림 2장, 16방향)
#   origin-blade-launch 출발 터짐 (검 꼬리에서 결정 가루가 뒤로 뿜고 진행 방향에 수직인 붉은 고리 조각이 퍼진다, 16방향)
#   origin-wake         지나간 길의 진홍 빛줄기 한 토막 (16방향 x 모양 3가지. 뒤로 가늘어지고 고르지 않게 끊긴다)
#   origin-shard-hit    벽·바닥·주인공에 닿는 순간의 결정 파편 (진행 반대쪽 부채꼴로 튄다, 16방향)
#   origin-blade-dock   돌아온 검이 몸 둘레 자리에 꽂힐 때의 짧은 반짝임
#   origin-great-ghost  대검 잔상 (칼날 양옆의 끊어진 진홍 테두리와 세로 속도선, 2단계: 축을 따라 떨어져 뒤쪽 잔상은 칼몸에 가린다)
# 같은 굵기의 곧은 선·같은 모양을 같은 간격으로 늘어놓기를 피한다 (사용자: "파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임").
O4_NAMES = ('origin-blade-ghost', 'origin-blade-smear', 'origin-blade-launch', 'origin-wake', 'origin-shard-hit',
            'origin-blade-dock', 'origin-great-ghost')
WAKE_SHAPES = 3


def _blade_px(k, scale=2):
    """검 그림 k(0~15, 0 = 오른쪽 반시계 22.5도)를 시트 크기(게임의 반)로: (RGBA 배열 64x64)."""
    fx = M.fx
    path = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', f'origin_blade_{k:02d}_1.png')
    im = fx.Image.open(path).convert('RGBA')
    im = im.resize((im.width // scale, im.height // scale), fx.Image.NEAREST)
    return fx.np.asarray(im).copy()


def _recolor(arr, ramp, shift=0):
    """그림의 밝기를 색 띠로 바꾼다: 밝은 칸은 밝은 단, 어두운 칸은 어두운 단. 가장자리 칸은 한 단 밝게(윤곽이 남게).
    shift가 크면 전체를 어둡게(먼 잔상)."""
    np = M.fx.np
    a = arr[..., 3] > 0
    lum = arr[..., :3].astype(np.float32) @ np.array([0.3, 0.55, 0.15], np.float32)
    idx = np.where(lum > 190, 3, np.where(lum > 120, 2, np.where(lum > 60, 2, 1)))
    pad = np.pad(a, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    edge = a & ~inner
    idx = np.where(edge, np.maximum(idx, 2), idx)
    idx = np.clip(idx - shift, 0, 4)
    out = np.zeros(arr.shape[:2] + (3,), np.uint8)
    for i in range(5):
        out[idx == i] = ramp[i]
    return out, a, edge


def _erode(a):
    np = M.fx.np
    pad = np.pad(a, 1)
    return a & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]


def _blade_axis(k):
    a = math.radians(k * 22.5)
    return math.cos(a), -math.sin(a)                         # 그림 좌표 (y 아래)


def _ghost_frame(meta, k, level):
    """잔상 한 장: 가까운 것(0)은 장밋빛 몸 + 밝은 윤곽, 먼 것(2)은 한 칸 깎여 가늘고 어둡다. 빛은 칼날 축을 따라 약하게."""
    fx = M.fx
    R, G = M.RAMPS['ruby'], _G()
    arr = _blade_px(k)
    ramp = [G[0], G[1], R[1], R[2], R[3]]
    rgb, a, edge = _recolor(arr, ramp, shift=(0, 1, 1)[level])
    if level == 2:
        a = _erode(a)
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=640 + k)
    p.rgb[a] = rgb[a]
    p.on |= a
    dx, dy = _blade_axis(k)
    p.glow_line(dx * 18, dy * 18, -dx * 16, -dy * 16, 7, R[2], (46, 30, 18)[level])
    return p.images()


def _smear_frame(meta, k, step):
    """스미어 한 장: 검의 칸마다 진행 반대쪽으로 꼬리를 끈다. 꼬리 길이는 칼 가운데 줄이 가장 길고 가장자리로 갈수록 짧다
    (+ 칸마다 조금씩 다르게) -> 끝이 뾰족하고 고르지 않은 번짐. 검 자체는 그 위에 밝게. step 1은 꼬리가 짧고 어둡다."""
    fx = M.fx
    np = fx.np
    R = M.RAMPS['ruby']
    arr = _blade_px(k)
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=650 + k)
    dx, dy = _blade_axis(k)
    nx, ny = -dy, dx
    bw, bh = arr.shape[1], arr.shape[0]
    ys, xs = np.nonzero(arr[..., 3] > 0)
    rng = random.Random(660 + k * 7 + step)
    tail = (40.0, 22.0)[step]
    pts = []
    for y, x in zip(ys, xs):
        cx, cy = x - bw / 2 + 0.5, y - bh / 2 + 0.5
        side = cx * nx + cy * ny                             # 칼 가운데 줄에서 떨어진 거리
        along = cx * dx + cy * dy                            # 칼끝 쪽이 +
        ln = tail * max(0.2, 1.0 - abs(side) / 9.0) * (0.75 + 0.5 * rng.random()) * (0.7 + 0.3 * (along + 21) / 42)
        pts.append((cx, cy, ln))
    for cx, cy, ln in sorted(pts, key=lambda t: -t[2]):     # 긴 꼬리부터 (짧은 것이 위에)
        n = int(ln)
        for s in range(n, 0, -1):
            u = s / max(ln, 1)
            c = R[3] if u < 0.18 else R[2] if u < 0.45 else R[1] if u < 0.8 else _G()[1]
            if step == 1:
                c = R[2] if u < 0.25 else R[1] if u < 0.6 else _G()[1]
            p.px(cx - dx * s, cy - dy * s, c)
    rgb, a, edge = _recolor(arr, [R[1], R[2], R[3], R[4], R[4]], shift=0 if step == 0 else 1)
    y0, x0 = oy - bh // 2, ox - bw // 2
    for back, col in ((14, _G()[2]), (7, R[1])) if step == 0 else ((7, _G()[2]),):   # 검 모양이 뒤로 두 겹 늘어진다
        sx, sy = int(round(-dx * back)), int(round(-dy * back))
        ys2, xs2 = np.nonzero(a)
        for yy, xx in zip(ys2, xs2):
            p.px(xx - bw / 2 + 0.5 + sx, yy - bh / 2 + 0.5 + sy, col)
    a0 = np.zeros((h, w), bool)
    a0[y0:y0 + bh, x0:x0 + bw] = a
    p.rgb[y0:y0 + bh, x0:x0 + bw][a] = rgb[a]
    p.on |= a0
    p.glow_line(dx * 16, dy * 16, -dx * (tail + 8), -dy * (tail + 8), 9, R[2], (110, 60)[step])
    p.glow(dx * 10, dy * 10, 10, R[3], (90, 40)[step])
    return p.images()


def _great_ghost_frame(meta, level):
    """대검 잔상: 대검은 칼날 축을 따라 떨어지므로 지나온 자리가 칼몸 뒤에 가린다. 그래서 칼날 바깥 양옆에 속도선을 남긴다.
    칼날 둘레의 끊어진 진홍 테두리 + 양옆으로 길이·간격·굵기가 다른 세로 줄기(가장자리에서 멀수록 어둡고 짧다).
    level 1(먼 것)은 줄기가 줄고 짧아진다. 가운데(칼몸 자리)는 비워 둔다: 게임이 칼 그림 뒤에 그린다."""
    fx = M.fx
    np = fx.np
    R, G = M.RAMPS['ruby'], _G()
    path = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'origin_greatblade_1.png')
    im = fx.Image.open(path).convert('RGBA')
    im = im.resize((im.width // 2, im.height // 2), fx.Image.NEAREST)
    src = np.asarray(im)[..., 3] > 0
    w, h = meta['size']
    pad = (w - src.shape[1]) // 2
    a = np.zeros((h, w), bool)
    a[:src.shape[0], pad:pad + src.shape[1]] = src[:h]
    p = fx.Painter(w, h, *meta['origin'], seed=670 + level)
    import random as _r
    rnd = _r.Random(670 + level)
    rows = [r for r in range(int(h * 0.35), int(h * 0.9)) if a[r].any()]
    left = int(np.median([np.where(a[r])[0].min() for r in rows]))       # 칼몸 폭 (코등이는 빼고)
    right = int(np.median([np.where(a[r])[0].max() for r in rows]))
    grow = a.copy()                                           # 테두리: 두 칸 바깥 (끊어진다)
    for _ in range(2):
        g = np.pad(grow, 1)
        grow = grow | g[:-2, 1:-1] | g[2:, 1:-1] | g[1:-1, :-2] | g[1:-1, 2:]
    rim = grow & ~a
    y = 0
    while y < h:                                              # 끊는 자리: 길이가 다른 토막
        seg, gap = rnd.randint(14, 50), rnd.randint(8, 24) + level * 14
        rim[y + seg:y + seg + gap] = False
        y += seg + gap
    p.rgb[rim] = R[2 - level]
    p.on |= rim
    n = (5, 3)[level]
    for side in (-1, 1):
        for k in range(n):
            far = k / max(1, n - 1)
            x = (left - 4 - k * 3 - rnd.randint(0, 1)) if side < 0 else (right + 4 + k * 3 + rnd.randint(0, 1))
            y = rnd.randint(0, 60)
            while y < h:
                seg = int(rnd.randint(24, 120) * (1.0 - 0.55 * far) * (1.0 - 0.3 * level))
                y0, y1 = y, min(h, y + max(8, seg))
                L = y1 - y0
                for yy in range(y0, y1):                      # 아래(떨어지는 쪽) 끝이 밝고 굵다 -> 위로 어둡고 가늘어진다
                    u = (yy - y0) / max(1, L - 1)
                    if a[yy, x] or grow[yy, x]:
                        continue
                    lv = 3 - level if u > 0.8 else (2 if u > 0.35 else 1)
                    lv = max(0, lv - (1 if far > 0.6 else 0))
                    p.rgb[yy, x] = R[lv]
                    p.on[yy, x] = True
                    if u > 0.55 and far < 0.5:
                        xx = x - side
                        if not (a[yy, xx] or grow[yy, xx]):
                            p.rgb[yy, xx] = R[max(0, lv - 1)]
                            p.on[yy, xx] = True
                y = y1 + rnd.randint(14, 60) + int(far * 50)
    ox = meta['origin'][0]
    p.glow_line(left - ox - 6, -h * 0.05, left - ox - 6, -h * 0.95, 10, R[2], (36, 20)[level])
    p.glow_line(right - ox + 6, -h * 0.05, right - ox + 6, -h * 0.95, 10, R[2], (36, 20)[level])
    return p.images()


# ----- 출발 터짐 (기준점 = 검 꼬리): 흰 점 -> 진행에 수직인 끊어진 고리 조각이 퍼지며 가늘어지고, 꼬리 뒤로 결정 가루·덩어리가 뿜는다 -----
def _launch_setup(ps, lights, rng, R, o):
    k = _K()
    a = math.radians(o.get('dir', 0.0))
    dx, dy = math.cos(a), -math.sin(a)
    nx, ny = -dy, dx
    for i in range(14):                                       # 뒤쪽 부채꼴 (가운데가 빠르고 옆이 느리다)
        s = rng.range(-1, 1)
        sp = rng.range(70, 220) * (1 - 0.5 * abs(s))
        ps.spawn(k['MOTE'], -dx * 2, -dy * 2, (-dx + nx * s * 0.9) * sp, (-dy + ny * s * 0.9) * sp, rng.range(0.14, 0.28),
                 rng.range(1.0, 1.8))
    for i in range(5):
        s = rng.range(-1, 1)
        sp = rng.range(60, 150)
        ps.spawn(k['CHUNK'], 0, 0, (-dx + nx * s) * sp, (-dy + ny * s) * sp, rng.range(0.18, 0.3), rng.range(0.6, 1.0), ramp=_G())
    lights.add(0, 0, 20, R[2], 110, 0.16)
    arcs = []
    for j in range(5):                                        # 고리 조각: 각도는 고르게 나눈 뒤 흔들고, 길이를 다르게
        c = (j + rng.range(-0.3, 0.3)) / 5 * TAU
        arcs.append((c, rng.range(0.35, 0.8), rng.range(0.0, 0.06)))
    return dict(d=(dx, dy), n=(nx, ny), arcs=arcs)


def _launch_draw(p, u, R, o, x):
    dx, dy = x['d']
    nx, ny = x['n']
    if u < 0.07:
        p.glow(0, 0, 10, WHITE, 150)
        _glint(p, 0, 0, 7, WHITE, 1.2)
    r = 4 + 15 * _oe(u / 0.26)
    for c, span, delay in x['arcs']:                          # 진행 방향으로 납작한 고리 (옆에서 본 원판)
        v = (u - delay) / 0.26
        if not 0 <= v < 1:
            continue
        pts = []
        for i in range(7):
            t = c + (i / 6 - 0.5) * span
            ex, ey = math.cos(t) * r * 0.32, math.sin(t) * r
            pts.append((-dx * (3 + 4 * v) + dx * ex + nx * ey, -dy * (3 + 4 * v) + dy * ex + ny * ey))
        col = R[3] if v < 0.3 else R[2] if v < 0.65 else R[1]
        for j, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            mid = 1.0 - abs((j + 0.5) / 6 - 0.5) * 2          # 가운데가 굵고 양끝이 가늘다 (같은 굵기 선 금지)
            wid = (2.6 * (1 - v) + 0.5) * (0.35 + 0.65 * mid)
            p.line(x0, y0, x1, y1, col, wid, a=1.0 - max(0.0, v - 0.6) / 0.4)
        p.glow(*pts[3], 6, R[2], 50 * (1 - v))


# ----- 지나간 길의 빛줄기 한 토막 (기준점 = 머리, 뒤로 뻗는다): 머리가 굵고 꼬리로 가늘어지며 한두 군데 끊긴다. 시간이 지나면
#        꼬리부터 사라지고 가늘어지며 식는다 -----
def _wake_paint(meta, k, shape, u):
    fx = M.fx
    R = M.RAMPS['ruby']
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=680 + k * 5 + shape)
    rng = random.Random(690 + shape * 13)                      # 모양은 방향과 무관하게 같은 모양 (방향만 돌린다)
    a = math.radians(k * 22.5)
    dx, dy = math.cos(a), -math.sin(a)
    nx, ny = -dy, dx
    ln = (40.0, 52.0, 30.0)[shape]
    w0 = (5.2, 4.4, 5.8)[shape]
    cuts = sorted(rng.uniform(0.3, 0.85) for _ in range((1, 2, 1)[shape]))
    wob = [rng.uniform(-1.2, 1.2) for _ in range(6)]
    keep = 1.0 - 0.8 * u ** 1.6                               # 꼬리부터 천천히 사라진다
    thin = (1.0 - u) ** 0.9
    n = 14
    prev = None
    for i in range(n + 1):
        s = i / n
        if s > keep:
            break
        off = wob[min(5, int(s * 5))] * s * (1 - s) * 3
        pt = (-dx * ln * s + nx * off, -dy * ln * s + ny * off)
        cut = any(abs(s - c) < 0.045 for c in cuts) or (u > 0.45 and any(abs(s - c - 0.12) < 0.05 for c in cuts))
        if prev is not None and not cut:
            head = min(1.0, s / 0.12)                         # 머리는 뾰족하게 시작해 굵어졌다가 꼬리로 가늘어진다
            wid = max(0.6, w0 * (0.35 + 0.65 * head) * (1 - s) ** 0.8 * thin * (0.75 + 0.25 * math.sin(s * 9 + shape)))
            col = R[3] if (s < 0.14 and u < 0.3) else R[2] if s < 0.55 and u < 0.65 else R[1]
            p.line(prev[0], prev[1], pt[0], pt[1], col, wid)
        prev = pt
    if u < 0.6:
        p.glow_line(0, 0, -dx * ln * keep * 0.8, -dy * ln * keep * 0.8, 8, R[2], 80 * (1 - u / 0.6))
    return p.images()


# ----- 닿는 순간의 결정 파편 (기준점 = 칼끝, dir = 검이 날던 방향): 흰 X -> 진행 반대쪽 부채꼴로 결정 조각·덩어리가 튀고 떨어진다 -----
def _shit_setup(ps, lights, rng, R, o):
    k = _K()
    a = math.radians(o.get('dir', 0.0))
    dx, dy = math.cos(a), -math.sin(a)
    back = math.atan2(-dy, -dx)
    for i in range(12):
        t = back + (i / 11 - 0.5) * math.radians(150) + rng.range(-0.12, 0.12)
        sp = rng.range(140, 330)
        ps.spawn(k['SHARD'], 0, 0, math.cos(t) * sp, math.sin(t) * sp - 40, rng.range(0.22, 0.38), rng.range(0.7, 1.3), ramp=_G())
    for i in range(5):
        t = back + rng.range(-1.1, 1.1)
        sp = rng.range(80, 200)
        ps.spawn(k['CHUNK'], 0, 0, math.cos(t) * sp, math.sin(t) * sp - 60, rng.range(0.28, 0.4), rng.range(0.7, 1.1), ramp=_G())
    ps.burst(k['FLAME'], 0, 0, 7, (30, 120), (0.07, 0.14), size=(1.4, 2.4), ramp=_hot(R))
    ps.burst(k['SPARK'], 0, 0, 8, (160, 380), (0.1, 0.22))
    lights.add(0, 0, 30, R[2], 130, 0.2)
    return {}


def _shit_draw(p, u, R, o, x):
    if u < 0.1:
        arm = 13 * (1 - u / 0.1) + 4
        _glint(p, 0, 0, arm, WHITE if u < 0.05 else R[3], 1.6)
        p.glow(0, 0, 16, R[3], 110 * (1 - u / 0.1))


# ----- 돌아온 검이 자리에 꽂힘: 작은 비스듬한 반짝임 + 알갱이 셋 -----
def _dock_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['MOTE'], 0, 0, 4, (20, 60), (0.1, 0.18))
    lights.add(0, 0, 12, R[3], 90, 0.12)
    return {}


def _dock_draw(p, u, R, o, x):
    if u < 0.55:
        v = u / 0.55
        _glint(p, 0, 0, 7 * (1 - v) + 2, WHITE if v < 0.3 else R[3], 1.0)


O4_SIMPLE = {}
O4_STATES = {}


def register_o4(mod):
    """register()가 부른다: O4 시트를 BUILDERS에 넣는다."""
    _simple = mod._simple
    O4_SIMPLE['origin-blade-launch'] = (dict(size=[80, 80], origin=[40, 40], duration=0.3, fps=30, options=dict(ramp='ruby', seed=641)),
                                        _simple(_launch_setup, _launch_draw))
    O4_SIMPLE['origin-shard-hit'] = (dict(size=[120, 110], origin=[60, 55], duration=0.4, fps=30, options=dict(ramp='ruby', seed=642, ground=40)),
                                     _simple(_shit_setup, _shit_draw))
    mod.EFFECTS['origin-blade-dock'] = (dict(size=[28, 28], origin=[14, 14], duration=0.2, fps=30, options=dict(ramp='ruby', seed=643)),
                                        _simple(_dock_setup, _dock_draw))
    O4_STATES['origin-blade-ghost'] = dict(size=[64, 64], origin=[32, 32], duration=3 / 30, fps=30, glow=True)
    O4_STATES['origin-blade-smear'] = dict(size=[112, 112], origin=[56, 56], duration=2 / 30, fps=30, glow=True)
    O4_STATES['origin-wake'] = dict(size=[128, 128], origin=[64, 64], duration=0.3, fps=30, glow=True)
    O4_STATES['origin-great-ghost'] = dict(size=[100, 267], origin=[50, 267], duration=2 / 30, fps=30, glow=True)
    for name in O4_SIMPLE:
        BUILDERS[name] = _build_o4_dir
    for name in O4_STATES:
        BUILDERS[name] = _build_o4_states


def _build_o4_dir(name, look):
    fx = M.fx
    meta, create = O4_SIMPLE[name]
    variants = [fx.render(meta, create, dir=v * 22.5) for v in range(16)]
    show = [f for v in (0, 2, 4, 6, 8, 12) for f in variants[v][::2]]
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=3, cols=len(variants[0][::2]),
                      origin=meta['origin'], label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(variants[0])}f x 16 dirs")
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta), variants)
    print('구움', name, info['frames'], '프레임 16방향')


def _build_o4_states(name, look):
    fx = M.fx
    meta = O4_STATES[name]
    if name == 'origin-blade-ghost':
        variants = [[_ghost_frame(meta, k, lv) for lv in range(3)] for k in range(16)]
        show = [f for k in (0, 2, 4, 6, 8, 12) for f in variants[k]]
        zoom, cols = 4, 6
    elif name == 'origin-blade-smear':
        variants = [[_smear_frame(meta, k, s) for s in range(2)] for k in range(16)]
        show = [f for k in (0, 2, 4, 6, 8, 12) for f in variants[k]]
        zoom, cols = 3, 6
    elif name == 'origin-great-ghost':
        variants = [[_great_ghost_frame(meta, lv) for lv in range(2)]]
        show = variants[0]
        zoom, cols = 2, 2
    else:
        n = int(round(meta['duration'] * meta['fps']))
        variants = [[_wake_paint(meta, k, s, i / max(1, n - 1)) for i in range(n)] for k in range(16) for s in range(WAKE_SHAPES)]
        show = [f for v in (0, 1, 2, 6, 13, 25) for f in variants[v][::2]]
        zoom, cols = 3, len(variants[0][::2])
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=cols, origin=meta['origin'],
                      label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(variants[0])}f x {len(variants)}")
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta, options={}), variants)
    print('구움', name, info['frames'], '프레임')


O3_NAMES = O3_NAMES + O4_NAMES     # --o3 으로 함께 굽는다
