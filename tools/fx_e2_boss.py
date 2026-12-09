"""E2 보스 개편 이펙트 (2026-12-09): tools/make_fx2.py에 레시피를 더한다 (haze-fx 절차, code-drawn, 이미지 모델 없음).

  python tools/make_fx2.py --look crasher-crash ark-slash     # 모아 보기 (shots/fx/<이름>.png)
  python tools/make_fx2.py --e2                               # E2 이펙트 전부를 게임 파일로 굽는다

색 규칙 (조사 6절·DECISIONS 11/25 색 언어·아크 손 빛을 따른다):
- 게이지를 내리는 것 = 보라(violet): 크래셔 충격파(-20), 아크 흡수 파동(-25), 맑은 농도 띠.
- 게이지를 올리는 것 = 헤이즈 초록·청록(toxic): 아크 탄(+5), 짙은 농도 띠 / 크게 밀어 넣는 것 = 노란 흰빛(solar): 과충전 파동(+25).
- 보스의 몸 공격(피해) = 불길(blaze·ember): 크래셔 타격·돌진·벽 충돌. 아크의 베기 = 서리(frost, 손에 맺히는 흰빛과 같은 계열).
- 낙하 예고 = 노랑 하나(config.FALL_WARN_COLOR), 증원 예고 = 붉은 주황.
주인공의 청록 타격(hit-*)·초승달과 헷갈리지 않게 보스 쪽은 청록 흰 십자를 쓰지 않는다.
"""
import math

M = None          # make_fx2 모듈 (register에서 받는다)

E2_NAMES = ('crasher-dust', 'crasher-crash', 'crasher-slam-1', 'crasher-slam-2', 'crasher-slam-3', 'rubble-mark', 'dust-fall',
            'shockwave-drain', 'boss-hit', 'orb-ark', 'ark-hand', 'wave-absorb-2', 'wave-overcharge-2', 'band-dense',
            'band-clear', 'ark-vanish', 'ark-appear', 'ark-slash', 'pillar-impact', 'crystal-rise', 'summon-mark', 'summon-burst',
            'gk-vault-land', 'gk-shove', 'scrap-toss')                 # E2-fx: 문지기 착지·밀쳐내기, 크래셔 던진 고철


def register(mod):
    global M
    M = mod
    fx = mod.fx
    R = mod.RAMPS
    R.setdefault('solar', [fx.hexc(c) for c in ('#5a3e0a', '#c08a1c', '#ffd75a', '#fff6c8', '#ffffff')])    # 과충전 (노란 흰빛)
    R.setdefault('frost', [fx.hexc(c) for c in ('#1c2452', '#3c56a8', '#8eb2f2', '#dfeaff', '#ffffff')])    # 아크 베기 (서리 흰빛)
    R.setdefault('warn', [fx.hexc(c) for c in ('#4a3606', '#a87e10', '#fad25a', '#fff0b4', '#ffffff')])     # 낙하 예고 노랑
    R.setdefault('alarm', [fx.hexc(c) for c in ('#4a1206', '#a8341a', '#ff7a3c', '#ffd0a0', '#ffffff')])    # 증원 예고 붉은 주황
    _simple = mod._simple
    P = mod.PLAIN_LOOPS
    E = mod.EFFECTS
    D = mod.DIR_SHEETS
    E['crasher-dust'] = (dict(size=[80, 44], origin=[52, 42], duration=0.3, fps=30, options=dict(ramp='ember', seed=301)),
                         _simple(_dust_setup, _dust_draw))
    E['crasher-crash'] = (dict(size=[180, 160], origin=[120, 96], duration=0.6, fps=30, options=dict(ramp='blaze', seed=302)),
                          _simple(_crash_setup, _crash_draw))
    for k, (w, h, sc) in enumerate(((180, 120, 1.18), (210, 150, 1.22), (280, 200, 1.4)), start=1):   # E2-fx: 덩어리 폭이 몸 폭 95도트의 0.8·1.1·1.4배
        E[f'crasher-slam-{k}'] = (dict(size=[w, h], origin=[w // 2, h - 8], duration=0.4 + 0.1 * k, fps=30,
                                       options=dict(ramp='blaze', seed=310 + k, k=sc, crack=k == 3, ground=0,
                                                    reach=(47, 47, 56)[k - 1])),   # E3: 바닥 불길(95%)이 판정 상자 반폭(82·82·92px)+10px을 넘지 않게
                                  _simple(_slam_setup, _slam_draw))
    E['boss-hit'] = (dict(size=[120, 120], origin=[60, 60], duration=0.34, fps=30, options=dict(ramp='blaze', seed=320)),
                     _simple(_bosshit_setup, _bosshit_draw))
    P['rubble-mark'] = (dict(size=[64, 18], origin=[32, 14], duration=0.4, fps=30, options=dict(ramp='warn', seed=330, period=0.4)),
                        mod._periodic(_mark_draw))
    P['dust-fall'] = (dict(size=[36, 150], origin=[18, 2], duration=0.6, fps=30, options=dict(ramp='dust', seed=331, period=0.6)),
                      mod._periodic(_dustfall_draw))
    P['shockwave-drain'] = (dict(size=[80, 62], origin=[48, 58], duration=0.4, fps=30,
                                 options=dict(ramp='violet', seed=332, period=0.4, height=50)), mod._periodic(_drain_draw))
    D['orb-ark'] = (dict(size=[64, 64], origin=[32, 32], duration=4 / 30, fps=30,
                         options=dict(ramp='toxic', seed=340, period=4 / 30, r=7.0, length=22)), mod._periodic(_orb_ark_draw), True)
    E['ark-hand'] = (dict(size=[70, 70], origin=[35, 35], duration=0.24, fps=30, options=dict(ramp='toxic', seed=341)),
                     _simple(_hand_setup, _hand_draw))
    P['wave-absorb-2'] = (dict(size=[92, 70], origin=[52, 66], duration=0.4, fps=30,
                               options=dict(ramp='violet', seed=342, period=0.4, height=48)), mod._periodic(_absorb_draw))
    P['wave-overcharge-2'] = (dict(size=[92, 70], origin=[40, 66], duration=0.4, fps=30,
                                   options=dict(ramp='solar', seed=343, period=0.4, height=48)), mod._periodic(_burst_draw))
    P['band-dense'] = (dict(size=[120, 60], origin=[0, 60], duration=0.8, fps=30,
                            options=dict(ramp='toxic', seed=344, period=0.8, tile=60, dense=True)), mod._periodic(_band_draw))
    P['band-clear'] = (dict(size=[120, 60], origin=[0, 60], duration=0.8, fps=30,
                            options=dict(ramp='violet', seed=345, period=0.8, tile=60, dense=False)), mod._periodic(_band_draw))
    E['ark-vanish'] = (dict(size=[110, 130], origin=[55, 122], duration=0.4, fps=30, options=dict(ramp='frost', seed=350)),
                       _simple(_vanish_setup, _vanish_draw))
    E['ark-appear'] = (dict(size=[110, 130], origin=[55, 122], duration=0.36, fps=30, options=dict(ramp='frost', seed=351)),
                       _simple(_appear_setup, _appear_draw))
    E['ark-slash'] = (dict(size=[130, 110], origin=[16, 64], duration=0.34, fps=30, options=dict(ramp='frost', seed=352)),
                      _simple(_slash_setup, _slash_draw))
    E['pillar-impact'] = (dict(size=[170, 90], origin=[85, 84], duration=0.46, fps=30, options=dict(ramp='ember', seed=360, ground=0)),
                          _simple(_pillar_setup, _pillar_draw))
    E['crystal-rise'] = (dict(size=[120, 190], origin=[60, 184], duration=0.46, fps=30, options=dict(ramp='frost', seed=361, ground=0)),
                         _simple(_crystal_setup, _crystal_draw))
    P['summon-mark'] = (dict(size=[100, 110], origin=[50, 100], duration=0.8, fps=30, options=dict(ramp='warn', seed=370, period=0.8)),
                        mod._periodic(_summon_mark_draw))
    E['summon-burst'] = (dict(size=[150, 190], origin=[75, 182], duration=0.5, fps=30, options=dict(ramp='alarm', seed=371, ground=0)),
                         _simple(_summon_setup, _summon_draw))
    E['gk-vault-land'] = (dict(size=[210, 130], origin=[105, 122], duration=0.6, fps=30, options=dict(ramp='ember', seed=380, ground=0)),
                          _simple(_gkland_setup, _gkland_draw))
    E['gk-shove'] = (dict(size=[130, 120], origin=[10, 60], duration=0.34, fps=30, options=dict(ramp='blaze', seed=381)),
                     _simple(_shove_setup, _shove_draw))
    D['scrap-toss'] = (dict(size=[80, 80], origin=[40, 40], duration=4 / 30, fps=30, options=dict(ramp='ember', seed=382, period=4 / 30)),
                       mod._periodic(_scrap_toss_draw), True)


def _fx():
    return M.fx


def _K():
    from fxkit import CHUNK, EMBER, FLAME, MOTE, PUFF, SHARD, SPARK, STREAK, TAU, WHITE  # noqa: F401
    return dict(CHUNK=CHUNK, EMBER=EMBER, FLAME=FLAME, MOTE=MOTE, PUFF=PUFF, SHARD=SHARD, SPARK=SPARK, STREAK=STREAK, TAU=TAU, WHITE=WHITE)


TAU = math.tau
WHITE = (255, 255, 255)


def _frac(x):
    return x - math.floor(x)


def _oe(t):
    return 1 - 2 ** (-10 * max(0.0, min(1.0, t)))


def _torn(p, x, y, r, w, color, a=1.0, sy=1.0, a0=None, a1=None, gaps=5, phase=0.0):
    """E3: 끊어진 고리를 고른 점선 대신 찢긴 호 몇 개로 (사용자 12/10 '파이썬 코드로 쭈욱 이은 듯한 이펙트').
    호마다 길이·틈·굵기가 다르고 양끝은 가늘다. 같은 phase면 같은 모양 (장마다 r만 커진다)."""
    n = max(3, gaps or 5)
    lo = a0 if a0 is not None else 0.0
    span = ((a1 - a0) % TAU) if a0 is not None else TAU
    k = phase * 7.13 + n * 1.7
    t = 0.0
    arcs = []
    for i in range(n):
        h1 = _frac(math.sin(k + i * 12.9898) * 43758.5)
        h2 = _frac(math.sin(k + i * 78.233) * 24634.6)
        ln = span / n * (0.45 + 0.7 * h1)
        arcs.append((t + span / n * 0.15 * h2, ln, 0.6 + 0.7 * h2, 1 + 0.12 * (h1 - 0.5)))
        t += span / n
    for st, ln, wk, rk in arcs:                                    # 호마다 반지름도 조금씩 달라 완전한 원으로 안 보인다
        s0 = lo + st
        ww = max(1.0, w * wk)
        p.ring(x, y, r * rk, max(1.0, ww * 0.45), color, a=a, sy=sy, a0=s0, a1=s0 + ln)
        p.ring(x, y, r * rk, ww, color, a=a, sy=sy, a0=s0 + ln * 0.22, a1=s0 + ln * 0.78)


# ----- 크래셔 돌진 먼지: 오른쪽으로 달릴 때 발밑 뒤(왼쪽)로 흙먼지가 낮게 밀려나고, 달궈진 불티가 튀며, 몸 뒤로 짧은 속도 줄이 남는다 -----
def _dust_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    for _ in range(3):
        ps.spawn(k['PUFF'], rng.range(-6, 2), rng.range(-4, -1), -rng.range(120, 240), -rng.range(10, 40), rng.range(0.14, 0.22),
                 rng.range(0.4, 0.7), ramp=D)
    ps.burst(k['MOTE'], -4, -2, 8, (60, 200), (0.14, 0.26), spread=0.6, aim=math.pi + 0.2, up=30, ramp=D)
    ps.burst(k['SPARK'], 0, -2, 6, (160, 380), (0.12, 0.26), spread=0.9, aim=math.pi + 0.35, up=60)
    ps.burst(k['CHUNK'], 0, -2, 3, (90, 200), (0.2, 0.3), spread=0.8, aim=math.pi + 0.5, up=90, ramp=D)
    lights.add(0, -6, 18, R[2], 60, 0.16)
    return dict(lines=[(rng.range(-14, -6), -rng.range(18, 70), rng.range(18, 34)) for _ in range(3)])


def _dust_draw(p, u, R, o, x):
    if u < 0.16:                                                  # 몸 뒤 속도 줄 (짧게 남았다가 끊어진다)
        a = 1.0 - u / 0.16
        for x0, y0, ln in x['lines']:
            p.line(x0 - ln, y0, x0, y0, R[2] if a > 0.5 else R[1], 1.0, a=a)


# ----- 크래셔 벽 충돌 (오른쪽 벽에 부딪힌 그림, 기준점 = 부딪힌 자리): 흰 불덩이 무더기 -> 불길이 왼쪽으로 크게 튀어나오고
#       고철 조각·불티가 쏟아지며, 벽을 따라 위아래로 금이 간 것처럼 불티 줄이 뻗고, 먼지가 바닥으로 내려앉는다 -----
def _crash_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    heat = [WHITE] * 4 + [(255, 236, 200), (255, 196, 110), R[2], R[1]]
    ps.burst(k['FLAME'], -2, 0, 14, (60, 260), (0.12, 0.24), spread=1.8, aim=math.pi, size=(2.6, 4.4), ramp=heat)
    ps.burst(k['FLAME'], -4, 0, 46, (120, 520), (0.2, 0.46), spread=2.2, aim=math.pi, size=(1.4, 3.2))
    ps.burst(k['FLAME'], 0, 0, 16, (200, 420), (0.12, 0.3), spread=0.5, aim=-math.pi / 2, size=(1.0, 2.2))     # 벽을 타고 위로
    ps.burst(k['FLAME'], 0, 0, 12, (160, 360), (0.12, 0.26), spread=0.5, aim=math.pi / 2, size=(1.0, 2.0))     # 아래로
    ps.burst(k['CHUNK'], -4, 0, 16, (180, 460), (0.4, 0.6), spread=2.0, aim=math.pi, up=140, ramp=D)
    ps.burst(k['SPARK'], -4, 0, 22, (240, 640), (0.2, 0.5), spread=2.4, aim=math.pi, up=80)
    for _ in range(4):
        ps.spawn(k['PUFF'], rng.range(-24, -6), rng.range(14, 40), -rng.range(40, 120), rng.range(-10, 20), rng.range(0.26, 0.36),
                 rng.range(0.6, 1.0), delay=rng.range(0.04, 0.12), ramp=D)
    lights.add(-10, 0, 90, R[2], 150, 0.34)
    lights.add(-4, 0, 40, R[3], 120, 0.18)
    cracks = []                                                    # E3: 벽 면 안쪽(오른쪽)으로 꺾여 들어가는 금 (곧은 세로 가시 둘은 선으로 읽혔다)
    for i in range(5):
        sgn = 1 if i % 2 else -1
        pts, xx, yy = [(0.0, 0.0)], 0.0, 0.0
        for _ in range(int(rng.range(3, 7))):
            xx = min(18.0, xx + rng.range(0.5, 5.0))
            yy += sgn * rng.range(3, 10)
            pts.append((xx, yy))
        cracks.append(pts)
    return dict(cracks=cracks)


def _crash_draw(p, u, R, o, x):
    if u < 0.06:
        p.blob(-6, 0, 22 if u < 0.035 else 15, WHITE, seed=1.3, rough=0.25)
    v = u / 0.22
    if v < 1:
        for pts in x['cracks']:                                    # 벽 안으로 꺾여 퍼지는 금: 마디마다 가늘어지고 틈에서 불빛이 샌다
            m = max(2, int(len(pts) * _oe(v * 1.6) + 0.999))
            n = len(pts) - 1
            for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts[:m - 1], pts[1:m])):
                ww = max(1.0, (3.0 * (1 - i / max(1, n)) + 0.6) * (1 - 0.5 * v))
                p.line(x0, y0, x1, y1, R[0], ww + 1.4)
                p.line(x0, y0, x1, y1, R[3] if v < 0.4 else R[2], max(1.0, ww - 0.4))
        _torn(p, -8, 0, 10 + 70 * _oe(v), 3.4 * (1 - v) + 0.8, WHITE if v < 0.18 else R[3], a=1.0 if v < 0.5 else 2 - 2 * v,
               a0=math.pi * 0.5, a1=math.pi * 1.5, gaps=5, phase=o['seed'] * 0.1)


# ----- 크래셔 세 번 내리치기 (k = 크기, 기준점 = 바닥): 흰 덩이 -> 바닥을 따라 양옆으로 퍼지는 불길 + 위로 솟는 짧은 가시 + 누운 고리,
#       세 번째는 바닥 균열(갈라진 금이 양옆으로 달리고 틈에서 불빛이 샌다) -----
def _slam_setup(ps, lights, rng, R, o):
    """E2-fx: 2.5m 기계의 쇠망치가 바닥을 때린다 (크기 = 크래셔 몸 폭 95도트의 0.85·1.05·1.4배, 판정 상자 82~92도트 안에 밝은 심).
    흰 불덩이 무더기가 바닥에서 납작하게 부푼다 -> 진한 주황 불길 몸통이 위로 솟는다 -> 바닥을 따라 불길·흙먼지 띠가 양옆으로 구른다
    -> 큰 고철 조각·불티가 튀어 올라 떨어진다. 마지막 타(crack)는 불기둥이 한 번 더 솟고 바닥이 갈라진다."""
    k = _K()
    s = o['k']
    D = M.RAMPS['dust']
    METAL = [M.fx.hexc(c) for c in ('#1a1e24', '#323a44', '#545e6a', '#7e8a96', '#a4aeb8')]   # 고철 조각 (흰 점처럼 안 보이게 어둡게)
    hot = [WHITE] * 3 + [(255, 240, 210), (255, 206, 130), R[3], R[2]]
    half = 50 * s                                                  # 몸통 반폭 (도트)
    reach = o.get('reach', half)                                   # E3: 가로로 퍼지는 끝 = 판정 상자 반폭 (예전엔 35px쯤 넘었다)
    hs = min(1.0, reach / half)
    ps.cool_pow = 1.7                                              # 오래 뜨겁다 (금방 검붉어지면 탁하다)
    for _ in range(int(24 * s)):                                   # 1) 흰 심: 망치 밑에서 꽉 찬 흰 불덩이가 부푼다 (첫 두세 장)
        ps.spawn(k['FLAME'], rng.range(-12, 12) * s, rng.range(-10, -1), rng.range(-1, 1) * 260 * s, -rng.range(60, 320) * s,
                 rng.range(0.08, 0.16), rng.range(4.5, 8.0) * s, ramp=hot)
    for _ in range(int(20 * s)):                                   # 1-2) 위로 솟구치는 불기둥 (망치가 위에서 내리꽂힌 반동, 몸 키의 절반 남짓)
        ps.spawn(k['FLAME'], rng.range(-7, 7) * s, -4, rng.range(-50, 50) * s, -rng.range(200, 470) * s, rng.range(0.16, 0.3),
                 rng.range(3.0, 5.2) * s, delay=rng.range(0.0, 0.04), ramp=hot[2:] + [R[1]])
    for _ in range(int(34 * s)):                                   # 2) 몸통: 위로 솟는 진한 불길 (돔)
        a = -math.pi / 2 + rng.range(-1.0, 1.0)
        sp = rng.range(0.35, 1.0) * 5 * half * 0.95
        ps.spawn(k['FLAME'], rng.range(-12, 12) * s, -3, math.cos(a) * sp * hs * 0.95, math.sin(a) * sp * 1.6, rng.range(0.22, 0.42),
                 rng.range(3.0, 5.6) * s, delay=rng.range(0.0, 0.05))
    for side in (-1, 1):                                           # 3) 바닥을 구르는 불길 띠와 흙먼지
        for _ in range(int(16 * s)):
            ps.spawn(k['FLAME'], side * rng.range(4, 14) * s, -rng.range(1, 5), side * rng.range(0.45, 1.0) * 5 * reach * 0.98,
                     -rng.range(0, 40), rng.range(0.16, 0.32), rng.range(1.8, 3.6) * s, delay=rng.range(0.01, 0.06))
        for _ in range(int(1 + s)):
            ps.spawn(k['PUFF'], side * rng.range(10, 24) * s, -3, side * rng.range(0.5, 1.0) * 4.5 * reach * 0.6, -rng.range(10, 40),
                     rng.range(0.2, 0.32), rng.range(0.45, 0.7), delay=rng.range(0.04, 0.1), ramp=D)
        ps.burst(k['MOTE'], side * 10 * s, -2, int(8 * s), (120, 5.5 * reach * 0.8), (0.2, 0.4), spread=0.5, aim=0 if side > 0 else math.pi, up=60,
                 ramp=D)
    ps.burst(k['CHUNK'], 0, -6, int(9 * s), (180, 420 * s), (0.4, 0.7), spread=2.2, aim=-math.pi / 2, up=80, size=(2.0, 3.0), ramp=METAL)
    ps.burst(k['CHUNK'], 0, -6, int(6 * s), (160, 360 * s), (0.35, 0.6), spread=2.4, aim=-math.pi / 2, up=60, size=(1.5, 2.5))
    ps.burst(k['SPARK'], 0, -6, int(18 * s), (260, 640 * s), (0.2, 0.45), spread=2.4, aim=-math.pi / 2)
    if o.get('crack'):                                             # 마지막 타: 0.07초 뒤 불기둥이 한 번 더 솟는다
        for _ in range(30):
            ps.spawn(k['FLAME'], rng.range(-9, 9), -4, rng.range(-40, 40), -rng.range(280, 560), rng.range(0.16, 0.28),
                     rng.range(3.5, 6.0), delay=rng.range(0.06, 0.12), ramp=hot[2:] + [R[1]])
        for _ in range(8):
            ps.spawn(k['FLAME'], rng.range(-8, 8), -4, rng.range(-30, 30), -rng.range(60, 240), rng.range(0.06, 0.12),
                     rng.range(4.0, 7.0), delay=0.06, ramp=hot)
        ps.burst(k['SPARK'], 0, -20, 16, (300, 700), (0.25, 0.5), spread=1.2, aim=-math.pi / 2, delay=(0.06, 0.1))
        ps.burst(k['EMBER'], 0, -30, 14, (20, 90), (0.5, 0.9), spread=TAU, delay=(0.1, 0.2))
    lights.add(0, -10 * s, 34 * s, R[3], 150, 0.12)                # 터지는 심
    lights.add(0, -14 * s, 60 * s, R[2], 95, 0.34)                 # 넓은 바탕 빛
    cracks = []
    if o.get('crack'):
        for side in (-1, 1):
            for branch in range(2):
                pts = [(side * 4.0, 0.0)]
                xx, yy = side * 4.0, 0.0
                for i in range(11 if branch == 0 else 6):
                    if abs(xx) > reach * 0.8:                      # E3: 금도 판정 상자 안에서 멈춘다
                        break
                    xx += side * rng.range(5, 9)
                    yy = max(-3.0, min(3.0, yy + rng.range(-1.6, 1.6)))
                    pts.append((xx, yy))
                cracks.append(pts)
    return dict(cracks=cracks)


def _slam_draw(p, u, R, o, x):
    s = o['k']
    half = 50 * s
    v = u / 0.3
    # E3: 바닥에 누운 끊어진 흰 점선 고리는 뺐다 (사용자 12/10 '파이썬 코드로 쭈욱 이은 듯한 이펙트': 같은 굵기·같은 간격의 타원이었다).
    # 바닥을 구르는 불길 띠가 그 자리를 맡는다.
    if x['cracks']:                                                # 바닥 균열: 금이 달려 나가고 틈에서 불빛이 샌다, 끝에 식는다
        grow = _oe(u / 0.16)
        if u < 0.5:
            heat = R[4] if u < 0.12 else R[3] if u < 0.24 else R[2] if u < 0.36 else R[1]
            for pts in x['cracks']:
                m = max(2, int(len(pts) * grow))
                for (x0, y0), (x1, y1) in zip(pts[:m], pts[1:m]):
                    p.line(x0, y0, x1, y1, R[0], 3.0)
                    p.line(x0, y0, x1, y1, heat, 1.4)
                    if u < 0.34:
                        p.glow_line(x0, y0, x1, y1, 8, R[2], 80 * (1 - u / 0.34))

def _bosshit_setup(ps, lights, rng, R, o):
    k = _K()
    heat = [WHITE] * 4 + [(255, 236, 200), (255, 196, 110), R[2]]
    ps.burst(k['FLAME'], 0, 0, 12, (30, 160), (0.08, 0.16), size=(2.4, 3.6), ramp=heat)
    ps.burst(k['FLAME'], 0, 0, 34, (110, 360), (0.14, 0.3), size=(1.2, 2.6))
    ps.burst(k['SPARK'], 0, 0, 14, (220, 560), (0.14, 0.32))
    ps.burst(k['CHUNK'], 0, 0, 6, (140, 320), (0.24, 0.34), up=40, ramp=M.RAMPS['dust'])
    lights.add(0, 0, 50, R[2], 150, 0.24)


def _bosshit_draw(p, u, R, o, x):
    if u < 0.05:
        p.blob(0, 0, 16 if u < 0.03 else 10, WHITE, seed=2.1, rough=0.24)
    v = (u - 0.02) / 0.24
    if 0 < v < 1:
        _torn(p, 0, 0, 10 + 40 * _oe(v), 3.6 * (1 - v) + 1.0, WHITE if v < 0.2 else R[3], a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=4, phase=o['seed'] * 0.2 + v)


# ----- 낙하 예고 (반복): 바닥의 노란 표시. 양끝에서 꺾쇠가 가운데로 조여 들고, 가운데 점이 숨 쉰다 -----
def _mark_draw(p, ph, R, o):
    w = 26
    p.glow(0, -2, 22, R[2], 110)
    p.line(-w, 0, w, 0, R[1], 2.0)
    p.line(-w + 2, -1, w - 2, -1, R[2], 1.0)
    for side in (-1, 1):
        for i in range(2):
            f = _frac(ph + i * 0.5)
            cx = side * (w - 2 - 18 * f)
            col = R[3] if f > 0.5 else R[2]
            p.line(cx, -1, cx + side * 4, -5, col, 1.4)
            p.line(cx, -1, cx + side * 4, 3, col, 1.4)
    r = 2.6 + 1.0 * math.sin(TAU * ph)
    p.disc(0, -1, r, R[3])
    p.disc(0, -1, r * 0.5, WHITE)


# ----- 천장에서 흘러내리는 가루 (반복, 기준점 = 위): 흙 알갱이와 작은 쇳가루가 세로로 흘러내린다 -----
def _dustfall_draw(p, ph, R, o):
    H = 140
    W = M.RAMPS['warn']
    for i in range(14):
        f = _frac(ph + i * 0.137)
        y = f * H
        x = math.sin(i * 2.3) * 7 + math.sin(TAU * (ph + i * 0.3)) * 1.2
        col = R[3] if i % 3 == 0 else R[2] if i % 3 == 1 else W[2]
        p.px(x, y, col)
        if i % 2 == 0:
            p.px(x, y - 1, R[1])
        if i % 4 == 0:
            p.px(x + 1, y + 2, R[2])
    p.glow(0, 4, 14, W[2], 70)


# ----- 크래셔 충격파 (게이지 -20, 보라): 바닥을 달리는 보라 물결. 불길 대신 안쪽이 어두운 '빨아들이는' 결이 뒤로 흐르고,
#       뾰족한 혀 위로 보라 알갱이가 앞쪽(달리는 쪽)에서 뒤로 빨려 든다. 간수·문지기 불길 충격파보다 높고 색이 다르다 -----
def _drain_draw(p, ph, R, o):
    M._shock_draw(p, ph, R, o)
    Hh = o['height']
    for i in range(7):                                             # 빨려 드는 알갱이: 앞 위에서 뒤 아래로
        f = _frac(ph * (1 + i % 2) + i * 0.21)
        x = 24 - 46 * f
        y = -Hh * (0.9 - 0.5 * f) - 3 * math.sin(i)
        if f < 0.85:
            p.px(x, y, WHITE if f < 0.2 else R[3])
            p.px(x + 1, y, R[2])
    p.glow(0, -Hh * 0.5, Hh * 0.6, R[1], 70)


# ----- 아크 탄 (32방향, 기준점 = 머리): 어두운 테를 두른 초록·청록 덩이, 밝은 심, 나는 반대쪽으로 끌리는 꼬리 -----
def _orb_ark_draw(p, ph, R, o):
    dx, dy = M._dir(o)
    r, L = o['r'], o['length']
    wob = math.sin(TAU * ph)
    p.glow(0, 0, r * 2.6, R[2], 150)
    p.glow_line(-dx * 2, -dy * 2, -dx * L, -dy * L, r * 1.4, R[2], 80)
    for i, (w, c) in enumerate(((r * 1.5, R[0]), (r * 1.15, R[1]), (r * 0.8, R[2]))):     # 꼬리: 굵게 시작해 가늘어진다
        p.needle(0, 0, -dx * L * (1 - 0.18 * i) * (1 + 0.06 * wob), -dy * L * (1 - 0.18 * i) * (1 + 0.06 * wob), c, w)
    p.disc(0, 0, r + 0.9, R[0])                                    # 어두운 테 (주인공 탄과 구별)
    p.blob(0, 0, r, R[1], seed=ph * 3, rough=0.12)
    p.blob(-dx * 0.6, -dy * 0.6, r * 0.78, R[2], seed=ph * 5 + 1, rough=0.12)
    p.disc(dx * 0.8, dy * 0.8, r * 0.48 + 0.3 * wob, R[3])
    p.disc(dx * 1.2, dy * 1.2, r * 0.26, WHITE)
    for i in range(2):                                             # 꼬리에서 떨어지는 알갱이
        s = _frac(ph + i * 0.5)
        nx, ny = -dy, dx
        side = (r * 0.7 + 2 * s) * (1 if i else -1)
        p.px(-dx * L * (0.4 + 0.5 * s) + nx * side, -dy * L * (0.4 + 0.5 * s) + ny * side, R[3] if s < 0.5 else R[2])


# ----- 아크 손 빛 (탄을 쏘는 순간): 손에서 흰 덩이가 터지고 초록 가시 여섯이 짧게 뻗었다 사라진다 -----
def _hand_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['SPARK'], 0, 0, 10, (160, 360), (0.1, 0.2))
    ps.burst(k['MOTE'], 0, 0, 8, (60, 160), (0.12, 0.22))
    lights.add(0, 0, 30, R[2], 150, 0.2)
    return dict(sp=[(TAU * i / 6 + rng.range(-0.2, 0.2), rng.range(0.7, 1.2)) for i in range(6)])


def _hand_draw(p, u, R, o, x):
    if u < 0.06:
        p.blob(0, 0, 9 if u < 0.035 else 6, WHITE, seed=0.4, rough=0.2)
    v = u / 0.18
    if v < 1:
        for a, ln in x['sp']:
            head = (8 + 18 * _oe(v)) * ln
            tail = 3 + 14 * v * ln
            if head > tail + 1:
                p.needle(math.cos(a) * tail, math.sin(a) * tail, math.cos(a) * head, math.sin(a) * head, R[3] if v < 0.4 else R[2],
                         2.6 * (1 - v) + 0.8, tip=WHITE)


# ----- 아크 흡수 파동 (게이지 -25, 보라, 오른쪽으로 달린다): 앞이 높고 뒤로 기운 어두운 벽. 벽 둘레의 알갱이가 바깥에서
#       벽 안쪽 어두운 심으로 소용돌이치며 빨려 들고, 앞쪽에 '안으로' 꺾인 꺾쇠 셋이 겹친다 (게이지를 빨아들인다) -----
def _absorb_draw(p, ph, R, o):
    Hh = o['height']

    def fn(X, Y):
        np = _fx().np
        u = -Y
        best = np.full(X.shape, 9.0)
        for cx, hk, hw0, off in ((4.0, 1.0, 12.0, 0.0), (15.0, 0.62, 8.0, 0.4), (-8.0, 0.5, 7.0, 0.7)):
            top = Hh * hk * (0.88 + 0.12 * math.sin(TAU * (ph - off)))
            k = np.clip(u / top, 0, 1)
            xc = X - cx + 12 * k ** 1.5 + 1.2 * np.sin(TAU * (u / 12 + 2 * ph + off)) * k   # 뒤로 말려 든다 (끌어당긴다)
            hw = hw0 * (1 - k) ** 0.6 + 1
            ax = np.where((u >= 0) & (u <= top), np.abs(xc) / hw, 9.0)
            best = np.minimum(best, ax)
        idx = np.full(X.shape, -1)
        idx[best < 1.0] = 3                                        # 밝은 가장자리
        idx[best < 0.8] = 2
        idx[best < 0.55] = 1
        idx[best < 0.3] = 0                                        # 어두운 심 (빨아들이는 구멍)
        return idx
    p.glow(4, -Hh * 0.45, Hh * 0.9, R[2], 110)
    p.shade(-30, -Hh - 2, 34, 0, fn, R)
    for i in range(5):                                             # 앞에서 심으로 빨려 드는 줄 (짧은 꼬리를 끌고 뒤로)
        f = _frac(ph * 1.5 + i / 5)
        y = -Hh * (0.18 + 0.15 * i)
        x1 = 38 - 34 * _oe(f)
        if f < 0.9:
            p.line(x1, y, x1 + 7 * (1 - f) + 2, y, WHITE if f > 0.6 else R[3], 1.0)
    for i in range(10):                                            # 바깥 알갱이가 소용돌이치며 심으로
        f = _frac(ph + i / 10)
        ang = TAU * (i * 0.37 + f * 0.9)
        rad = 30 * (1 - f) + 3
        x = 4 + math.cos(ang) * rad * 0.8
        y = -Hh * 0.45 + math.sin(ang) * rad * 0.9
        if y < -1:
            p.px(x, y, WHITE if f > 0.8 else R[3] if f > 0.4 else R[2])
    p.glow(4, -Hh * 0.4, Hh * 0.3, R[1], 60)


# ----- 아크 과충전 파동 (게이지 +25, 노란 흰빛, 오른쪽으로 달린다): 밝은 심에서 앞·위로 가시가 터져 나가고, 불티가 밖으로 튄다 -----
def _burst_draw(p, ph, R, o):
    Hh = o['height']

    def fn(X, Y):
        np = _fx().np
        u = -Y
        best = np.full(X.shape, 9.0)
        for cx, hk, hw0, off in ((2.0, 1.0, 10.0, 0.0), (-9.0, 0.66, 7.0, 0.33), (11.0, 0.55, 6.0, 0.66)):
            top = Hh * hk * (0.85 + 0.15 * math.sin(TAU * (ph - off)))
            k = np.clip(u / top, 0, 1)
            xc = X - cx - 6 * k ** 1.6                              # 앞으로 기운다 (밖으로 밀어낸다)
            hw = hw0 * (1 - k) ** 0.7
            ax = np.where((u >= 0) & (u <= top), np.abs(xc) / np.maximum(hw, 0.01), 9.0)
            best = np.minimum(best, ax)
        idx = np.full(X.shape, -1)
        idx[best < 1.0] = 1
        idx[best < 0.75] = 2
        idx[best < 0.48] = 3
        idx[best < 0.22] = 4
        return idx
    p.shade(-26, -Hh - 2, 34, 0, fn, R)
    for i in range(8):                                             # 밖으로 터지는 가시 (심에서 앞·위로)
        f = _frac(ph * 2 + i / 8)
        a = -math.pi * (0.12 + 0.68 * (i / 7))
        r0 = 6 + 26 * f
        x0, y0 = 4 + math.cos(a) * r0, -Hh * 0.45 + math.sin(a) * r0
        if f < 0.8:
            p.needle(x0, y0, x0 + math.cos(a) * 7, y0 + math.sin(a) * 7, WHITE if f < 0.25 else R[3], 2.0 * (1 - f) + 0.6)
    for i in range(6):                                             # 밖으로 튀는 불티
        f = _frac(ph + i / 6)
        x = 10 + 26 * f
        y = -Hh * (0.2 + 0.12 * i) - 10 * f + 18 * f * f
        if y < -1:
            p.px(x, y, R[4] if f < 0.3 else R[3])
    p.glow(6, -Hh * 0.45, Hh * 0.95, R[2], 150)
    p.glow(4, -Hh * 0.4, Hh * 0.4, R[3], 110)


# ----- 농도 띠 (세로로 이어 붙이는 타일, 너비 = 띠 폭): 짙은 띠는 초록 안개가 위로 피어오르는 덩이와 굵은 결,
#       맑은 띠는 옅은 보라 반짝임이 아래로 내려앉는다. 면은 빛 층(더하기)으로만 칠한다 -----
def _band_draw(p, ph, R, o):
    W, Ht = 120, o['tile']
    dense = o['dense']
    for i in range(6 if dense else 4):                             # 결 (세로로 흐르는 긴 물결선)
        x = 10 + i * (W - 20) / ((6 if dense else 4) - 1)
        for y in range(0, Ht, 2):
            yy = y - Ht
            wob = 3.0 * math.sin(TAU * (y / Ht * (2 if i % 2 else 1) + (ph if dense else -ph) + i * 0.3))
            if (math.sin(TAU * (y / Ht * 3 - (ph * 2 if dense else -ph * 2)) + i) > (0.2 if dense else 0.55)):
                p.px(x + wob, yy, R[2] if dense else R[3])
    for i in range(10 if dense else 7):                            # 떠다니는 알갱이 (짙은 띠는 위로, 맑은 띠는 아래로)
        f = _frac((ph if dense else -ph) + i * 0.173)
        y = -f * Ht if dense else -(1 - f) * Ht
        x = 8 + _frac(i * 0.618) * (W - 16) + 3 * math.sin(TAU * (f + i * 0.2))
        p.px(x, y, R[3] if dense else WHITE)
        if dense and i % 2 == 0:
            p.px(x + 1, y, R[2])
    for yy in (-Ht * 0.25, -Ht * 0.75):                            # 면: 빛 층의 부드러운 띠 (위아래 타일과 이어진다)
        p.glow(W * 0.5, yy, W * 0.55, R[2] if dense else R[3], 70 if dense else 26)
    p.glow(W * 0.5, -Ht * 0.5, W * 0.4, R[1] if dense else R[2], 40 if dense else 14)


# ----- 아크 순간이동 (E2-fx, 기준점 = 발, 아크 키 82도트에 맞춤. 전에는 틈이 146도트로 몸의 두 배였다)
#   흩어짐: 몸 자리에 서리빛 실루엣(몸 폭 24도트)이 한 장 번쩍이고, 위에서부터 서리 불덩이·조각으로 부서져 위·옆으로 흩날리며 세로 틈이 닫힌다.
#           게임은 이 순간부터 몸을 그리지 않는다 (PixelLab 몸 조각 그림 v6_ark_vanish가 '겹친 잎'처럼 읽혀 쓰지 않는다).
#   나타남: 사방의 줄기가 몸 높이의 세로 틈으로 빨려 들고, 틈이 열리며 흰빛이 번지고 발밑에 누운 고리가 퍼진다 -----
ARK_H = 82


def _vanish_setup(ps, lights, rng, R, o):
    k = _K()
    frost = [WHITE, WHITE, R[3], R[3], R[2], R[2], R[1], R[1], R[0]]
    ps.cool_pow = 1.2
    for _ in range(46):                                            # 몸 실루엣을 채운 서리 덩이가 위에서부터 부서져 흩날린다
        yy = -rng.range(4, ARK_H)
        wid = 7 + 5 * math.sin(math.pi * min(1.0, -yy / ARK_H * 1.1))  # 어깨가 넓고 발·머리가 좁다
        delay = 0.012 + (ARK_H + yy) / ARK_H * 0.1                  # 머리부터
        ps.spawn(k['FLAME'], rng.range(-wid, wid), yy, rng.range(-70, 70), -rng.range(30, 150), rng.range(0.16, 0.3),
                 rng.range(2.2, 3.6), delay=delay, ramp=frost)
    for _ in range(18):
        yy = -rng.range(8, ARK_H)
        ps.spawn(k['SHARD'], rng.range(-10, 10), yy, rng.range(-170, 170), -rng.range(40, 200), rng.range(0.22, 0.36),
                 rng.range(1.0, 1.8), delay=(ARK_H + yy) / ARK_H * 0.1)
    for _ in range(20):
        ps.spawn(k['MOTE'], rng.range(-14, 14), -rng.range(6, ARK_H), rng.range(-90, 90), -rng.range(40, 140), rng.range(0.24, 0.4), 1.4,
                 delay=rng.range(0.0, 0.12))
    lights.add(0, -ARK_H * 0.5, 44, R[2], 120, 0.3)


def _vanish_draw(p, u, R, o, x):
    if u < 0.045:                                                  # 몸 자리의 서리빛 실루엣 한 장 (몸이 빛으로 바뀌는 순간)
        for i in range(9):
            yy = -6 - i * (ARK_H - 10) / 8
            wid = 6 + 5 * math.sin(math.pi * min(1.0, (i + 1) / 9 * 1.1))
            p.blob(0, yy, wid, R[3] if i % 3 else WHITE, seed=i * 1.7, rough=0.25)
    v = u / 0.24
    if v < 1:                                                      # 세로 틈이 닫힌다 (몸 높이)
        w = 6 * (1 - v)
        p.line(0, -ARK_H - 4, 0, -2, R[3] if v < 0.5 else R[2], max(0.8, w))
        p.line(0, -ARK_H + 20 * v, 0, -6 - 20 * v, WHITE, max(0.6, w * 0.4))
        p.glow_line(0, -ARK_H - 4, 0, -2, 14 * (1 - v) + 4, R[2], 100)


def _appear_setup(ps, lights, rng, R, o):
    k = _K()
    frost = [WHITE, WHITE, R[3], R[3], R[2], R[2], R[1], R[0]]
    for _ in range(30):                                            # 사방의 줄기가 몸 높이의 틈으로 빨려 든다 (점점 빨라진다)
        a = rng.range(0, TAU)
        d = rng.range(34, 60)
        y = -rng.range(10, ARK_H)
        sp = rng.range(110, 170)
        ps.spawn(k['STREAK'], math.cos(a) * d, y + math.sin(a) * d * 0.4, -math.cos(a) * sp, -math.sin(a) * sp * 0.4,
                 rng.range(0.13, 0.17), rng.range(1.2, 1.8), delay=rng.range(0.0, 0.03))
    for _ in range(26):                                            # 틈이 열리는 순간 옆으로 터지는 서리 덩이
        yy = -rng.range(6, ARK_H)
        side = 1 if rng.range(0, 1) > 0.5 else -1
        ps.spawn(k['FLAME'], side * rng.range(1, 4), yy, side * rng.range(60, 200), -rng.range(0, 60), rng.range(0.12, 0.22),
                 rng.range(1.8, 3.0), delay=rng.range(0.15, 0.19), ramp=frost)
    ps.burst(k['SHARD'], 0, -ARK_H * 0.5, 10, (60, 180), (0.16, 0.26), spread=TAU, delay=(0.15, 0.19))
    lights.add(0, -ARK_H * 0.5, 50, R[2], 120, 0.3)
    return dict(jag=[rng.range(-1.6, 1.6) for _ in range(12)])


def _appear_draw(p, u, R, o, x):
    v = (u - 0.14) / 0.2
    if 0 <= v < 1:                                                  # 틈이 열리며 흰빛 -> 서리색으로 식는다 (가장자리가 들쭉날쭉한 세로 틈)
        w = 9 * math.sin(math.pi * min(1.0, v * 1.3)) + 1
        n = len(x['jag'])
        for i in range(n - 1):
            y0 = -2 - i * (ARK_H + 2) / (n - 1)
            y1 = -2 - (i + 1) * (ARK_H + 2) / (n - 1)
            taper = 0.45 + 0.55 * math.sin(math.pi * (i + 0.5) / (n - 1))    # 위아래 끝이 가늘다
            x0, x1 = x['jag'][i], x['jag'][i + 1]
            p.line(x0, y0, x1, y1, R[2], w * taper)
            p.line(x0 * 0.6, y0, x1 * 0.6, y1, R[3], w * taper * 0.6)
            p.line(x0 * 0.3, y0, x1 * 0.3, y1, WHITE, max(0.8, w * taper * 0.3))
        p.glow_line(0, -ARK_H - 4, 0, -2, 22 * (1 - v) + 6, R[2], 140)
        if v < 0.4:
            _torn(p, 0, -3, 8 + 30 * _oe(v / 0.4), 2.2, WHITE if v < 0.15 else R[3], sy=0.22, gaps=4)


# ----- 아크 순간이동 베기 (기준점 = 손, 오른쪽을 벤다, 앞 190px = 도트 95): 손에서 앞으로 길게 뻗는 얇은 손날 자국.
#       흰 심 -> 서리색 면이 앞으로 가늘어지는 긴 쐐기, 위아래 가장자리에서 서리 조각이 흩어지고 뒤로 끊어진 잔줄이 남는다 -----
def _slash_setup(ps, lights, rng, R, o):
    k = _K()
    for _ in range(22):
        xx = rng.range(6, 92)
        ps.spawn(k['SHARD'], xx, rng.range(-6, 6), rng.range(40, 160), rng.range(-120, 120), rng.range(0.16, 0.3), rng.range(0.8, 1.6),
                 delay=xx / 92 * 0.05)
    ps.burst(k['SPARK'], 92, 0, 10, (160, 420), (0.12, 0.24), spread=1.4, aim=0.0)
    lights.add(50, 0, 60, R[2], 120, 0.22)


def _slash_draw(p, u, R, o, x):
    L = 96                                                     # 판정 190px(ARK_SLASH_RANGE) = 95도트에 맞춘다
    grow = _oe(u / 0.06)
    fade = 1.0 if u < 0.12 else max(0.0, 1 - (u - 0.12) / 0.2)
    if fade <= 0:
        return
    head = L * grow

    def fn(X, Y):
        np = _fx().np
        s = np.clip(X / max(head, 1), 0, 1)
        half = (11.0 * np.sin(np.pi * np.clip(s * 0.9 + 0.1, 0, 1)) ** 0.7 + 0.8) * fade
        curve = 16 * (s - 0.45) ** 2 - 3                          # 휜 날 (가운데가 위로 솟는 초승달)
        d = np.abs(Y - curve) / np.maximum(half, 0.3)
        idx = np.full(X.shape, -1)
        ok = (X >= 0) & (X <= head)
        idx[ok & (d < 1.0)] = 1
        idx[ok & (d < 0.75)] = 2
        idx[ok & (d < 0.45)] = 3
        idx[ok & (d < 0.2) & (s < 0.7)] = 4
        return idx
    if fade > 0.15:                                               # 끝에는 흐려지지 않고 가늘어지며 사라진다
        p.shade(0, -24, head + 2, 22, fn, R)
    if u > 0.08:                                                   # 뒤로 끊어진 잔줄
        for yy, off in ((-7, 0.3), (6, 0.6)):
            x0 = 10 + 30 * off
            p.line(x0, yy, x0 + 30 * fade, yy + 1, R[2], 1.0, a=fade)
    p.glow_line(0, 2, head, 0, 18 * fade + 4, R[2], 120 * fade)


# ----- 고철 기둥이 박힐 때 (기준점 = 바닥): 흙먼지가 양옆으로 크게 밀려나고 쇳조각·불티가 튀며 바닥에 누운 고리 -----
def _pillar_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    for side in (-1, 1):
        for _ in range(3):
            ps.spawn(k['PUFF'], side * rng.range(20, 34), -rng.range(2, 8), side * rng.range(140, 300), -rng.range(10, 40),
                     rng.range(0.22, 0.32), rng.range(0.6, 1.0), ramp=D)
        ps.burst(k['MOTE'], side * 24, -4, 8, (80, 260), (0.2, 0.34), spread=0.5, aim=math.pi if side < 0 else 0.0, up=40, ramp=D)
    ps.burst(k['CHUNK'], 0, -4, 18, (160, 420), (0.34, 0.46), spread=2.4, aim=-math.pi / 2, up=120, ramp=D)
    ps.burst(k['SPARK'], 0, -4, 18, (200, 520), (0.2, 0.4), spread=2.6, aim=-math.pi / 2)
    lights.add(0, -6, 60, R[2], 120, 0.26)


def _pillar_draw(p, u, R, o, x):
    v = u / 0.34
    if v < 1:
        _torn(p, 0, -2, 30 + 60 * _oe(v), 3.0 * (1 - v) + 0.8, R[3] if v < 0.3 else R[2], sy=0.18, a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=5, phase=o['seed'] * 0.1)


# ----- 결정 벽이 솟을 때 (기준점 = 바닥): 바닥에서 서리 결정 조각이 위로 솟구쳐 흩어지고, 세로 빛줄기가 번쩍했다 식으며, 누운 고리 -----
def _crystal_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['SHARD'], 0, -4, 22, (220, 560), (0.3, 0.44), spread=1.0, aim=-math.pi / 2, size=(1.2, 2.4))
    ps.burst(k['SPARK'], 0, -4, 14, (260, 600), (0.2, 0.36), spread=1.2, aim=-math.pi / 2)
    ps.burst(k['MOTE'], 0, -20, 16, (40, 140), (0.2, 0.4), delay=(0.04, 0.14))
    for yy in (-40, -90, -140):                                     # 부서질 때 위에서부터 떨어지는 조각
        ps.burst(k['SHARD'], 0, yy, 6, (60, 200), (0.24, 0.36), spread=3.0, size=(1.0, 1.8), delay=(0.13 + yy / -2000, 0.2 + yy / -2000))
    lights.add(0, -80, 70, R[2], 120, 0.3)


def _crystal_draw(p, u, R, o, x):
    v = u / 0.24
    if v < 1:                                                      # 결정 쐐기 셋 (가운데가 가장 높다): 솟았다가 위에서부터 빛이 빠진다
        grow = _oe(v * 2.4) * (1.0 if v < 0.55 else max(0.0, 1 - (v - 0.55) / 0.45) ** 0.7)   # 끝에는 위에서부터 부서져 낮아진다
        for dx, hh, ww, lean in ((-12, 0.55, 8, -0.16), (12, 0.65, 8, 0.14), (0, 1.0, 11, 0.0)):
            h = 170 * hh * grow
            tip = (dx + lean * h, -2 - h)
            base = [(dx - ww, -2), (dx + ww, -2)]
            body = R[1] if v > 0.6 else R[2]
            p.poly([base[0], base[1], (dx + ww * 0.55 + lean * h * 0.8, -2 - h * 0.8), tip, (dx - ww * 0.55 + lean * h * 0.8, -2 - h * 0.8)],
                   body)
            p.line(dx, -2, tip[0], tip[1], WHITE if v < 0.4 else R[3], 1.4 if v < 0.4 else 1.0)    # 빛 받은 모서리
            p.line(dx + ww * 0.6, -2, tip[0], tip[1], R[3], 0.8, a=0.8)
        if v < 0.3:
            p.glow_line(0, -2, 0, -170 * grow, 20, R[2], 120 * (1 - v / 0.3))
    v = u / 0.32
    if v < 1:
        _torn(p, 0, -2, 14 + 44 * _oe(v), 2.6 * (1 - v) + 0.7, R[3] if v < 0.3 else R[2], sy=0.2, a=1.0 if v < 0.5 else 2 - 2 * v, gaps=5)


# ----- 증원 예고 (반복): 바닥에 붉은 주황 표시. 갈라진 틈이 두 겹으로 열렸다 닫히고 불씨가 위로 피어오른다 -----
def _summon_mark_draw(p, ph, R, o):
    """E2-fx 증원 표시 (0.8초 한 번, ph = 차오름 0~1, 기준점 = 바닥): 노랑 예고. 바닥에 누운 고리가 돌며 짙어지고, 고리 안에서
    빛 알갱이가 솟으며 기둥 빛이 차오르고, 그 위에서 아래를 가리키는 꺾쇠 셋이 '여기서 나온다'를 말한다. 마지막 0.15초는 흰빛으로 달아오른다."""
    rise = _oe(min(1.0, ph / 0.55))
    hot = ph > 0.8
    r = 22 + 12 * rise                                             # 고리 반지름 (사냥개 몸 폭 40도트 남짓)
    p.glow(0, -4, r + 14, R[2], 70 + 60 * rise)                    # 바닥 빛 웅덩이
    p.glow_line(0, -4, 0, -4 - 70 * rise, 14, R[2], 40 + 50 * rise)   # 차오르는 기둥 빛 (빛 층)
    p.ring(0, -2, r + 3, 2.6, R[0], sy=0.24)                        # 어두운 테두리 (밝은 배경에서도 읽히게)
    p.ring(0, -2, r, 1.4 + 1.2 * rise, WHITE if hot else R[3], sy=0.24, gaps=6, phase=ph * 2.0)
    p.ring(0, -2, r * 0.62, 1.0, R[2], sy=0.24, gaps=4, phase=-ph * 3.0)
    for i in range(12):                                            # 고리 안에서 솟는 빛 알갱이 (높이가 차오름을 따라간다)
        f = _frac(ph * 2.2 + i / 12)
        xx = (((i * 7) % 12) / 11 - 0.5) * r * 1.5 + 1.5 * math.sin(TAU * (f + i * 0.37))
        yy = -3 - f * 64 * rise
        if f < 0.9:
            c = WHITE if f < 0.25 else R[3] if f < 0.55 else R[2]
            p.px(xx, yy, c)
            if f < 0.4:
                p.px(xx, yy + 1, R[2])
    top = -84 - 4 * math.sin(TAU * ph * 4)                         # 위에서 아래를 가리키는 꺾쇠 셋 (통통 뛴다)
    for i in range(3):
        y0 = top + i * 7
        on = (int(ph * 12) + i) % 3 != 0 or hot
        col = (WHITE if hot else R[3]) if on else R[2]
        w = 9 - i * 1.5
        p.line(-w - 1, y0 - 1, 0, y0 + w * 0.7 - 1, R[0], 3.4)    # 어두운 테두리
        p.line(w + 1, y0 - 1, 0, y0 + w * 0.7 - 1, R[0], 3.4)
        p.line(-w, y0, 0, y0 + w * 0.7, col, 2.0)
        p.line(w, y0, 0, y0 + w * 0.7, col, 2.0)
    p.glow(0, top + 8, 16, R[2], 60 + 40 * rise)
    for side in (-1, 1):                                           # 바닥 금: 고리 가장자리에서 짧게 달아오른다
        p.line(side * (r - 3), -1, side * (r + 2 + 3 * rise), 0, R[3] if rise > 0.5 else R[1], 1.2)
        p.line(side * (r * 0.4), -1, side * (r * 0.4 + 3), 1, R[2], 1.0)


# ----- 증원 등장 (기준점 = 바닥, E2-fx): 노랑 표시가 흰빛으로 터지며 고리가 퍼지고, 바닥 틈에서 붉은 불길 기둥(적 키만큼)이 솟는다.
#       불길은 위로 혀 일곱 가닥 + 불덩이 몸통, 바닥을 따라 양옆으로 불길이 구르고 흙먼지·쇳조각이 튄다 -----
def _summon_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    hot = [WHITE] * 3 + [(255, 236, 200), R[3], R[2]]
    ps.cool_pow = 1.5
    for _ in range(12):                                            # 터지는 흰 덩이 (바닥)
        ps.spawn(k['FLAME'], rng.range(-10, 10), rng.range(-8, -2), rng.range(-120, 120), -rng.range(40, 200), rng.range(0.06, 0.13),
                 rng.range(3.5, 6.0), ramp=hot)
    for i in range(7):                                             # 불길 혀 일곱 가닥: 한 방향으로 불덩이를 촘촘히 줄지어 쏜다 (적 키 60도트 남짓)
        a = -math.pi / 2 + (i - 3) * 0.13 + rng.range(-0.05, 0.05)
        reach = (1 - abs(i - 3) * 0.13) * rng.range(0.85, 1.1)
        for j in range(11):
            sp = (160 + 62 * j) * reach
            ps.spawn(k['FLAME'], (i - 3) * 3.0 + rng.range(-1.5, 1.5), -4, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.22, 0.34) * (1 - 0.035 * j),
                     (4.6 - 0.16 * j) * rng.range(0.85, 1.1), delay=0.008 * j + rng.range(0.0, 0.02))
    for _ in range(18):                                            # 뿌리의 불덩이 몸통 (바닥에 머문다)
        ps.spawn(k['FLAME'], rng.range(-16, 16), -rng.range(2, 10), rng.range(-50, 50), -rng.range(20, 120), rng.range(0.22, 0.4),
                 rng.range(2.8, 4.6), delay=rng.range(0.02, 0.1))
    for side in (-1, 1):                                           # 바닥을 구르는 불길
        for _ in range(12):
            ps.spawn(k['FLAME'], side * rng.range(4, 12), -rng.range(1, 4), side * rng.range(140, 300), -rng.range(0, 30),
                     rng.range(0.14, 0.28), rng.range(1.6, 3.0), delay=rng.range(0.0, 0.05))
        ps.spawn(k['PUFF'], side * rng.range(10, 20), -3, side * rng.range(120, 220), -rng.range(10, 30), rng.range(0.2, 0.3),
                 rng.range(0.45, 0.65), delay=0.05, ramp=D)
    ps.burst(k['CHUNK'], 0, -4, 12, (140, 360), (0.35, 0.55), spread=2.0, aim=-math.pi / 2, up=80, size=(1.5, 2.5), ramp=D)
    ps.burst(k['SPARK'], 0, -10, 20, (280, 680), (0.22, 0.42), spread=0.9, aim=-math.pi / 2)
    ps.burst(k['EMBER'], 0, -30, 16, (40, 140), (0.4, 0.7), spread=1.6, aim=-math.pi / 2, delay=(0.06, 0.2))
    lights.add(0, -10, 40, R[3], 150, 0.12)
    lights.add(0, -46, 70, R[2], 110, 0.36)


def _summon_draw(p, u, R, o, x):
    W = M.RAMPS['warn']
    v = u / 0.22
    if v < 1:                                                      # 노랑 표시가 흰빛으로 터지며 퍼지는 누운 고리 (표시에서 이어진다)
        _torn(p, 0, -2, 30 + 40 * _oe(v), 3.4 * (1 - v) + 0.9, WHITE if v < 0.3 else W[3], sy=0.22, a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=6, phase=0.4)
    if u < 0.3:
        p.glow_line(0, -2, 0, -80, 20, R[2], 110 * (1 - u / 0.3))   # 기둥 빛 (빛 층)


# ----- E2-fx 문지기 뛰어올라 내려찍기 착지 (기준점 = 발, 직격 반경 ±75도트 = VAULT_RADIUS 150px, 문지기 몸 폭 92도트):
#   발밑에 흰 충격 띠가 납작하게 번쩍 -> 바닥을 따라 흙먼지 벽이 양옆으로 치솟으며 밀려난다 -> 돌·쇳조각이 포물선으로 튀어 바닥에서 튄다
#   -> 바닥 균열에서 주황 불빛이 새다 식는다. 크래셔의 불덩이 폭발과 달리 흙먼지·돌이 주인공이다 -----
def _gkland_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    METAL = [M.fx.hexc(c) for c in ('#1a1e24', '#323a44', '#545e6a', '#7e8a96', '#a4aeb8')]
    dusty = [M.fx.hexc(c) for c in ('#fff4e0', '#e8d6b8', '#c4ae90', '#9e8a70', '#7c6c58', '#5e5244', '#463e34', '#322c26', '#221e1a')]   # 흙먼지 (따뜻한 회갈색)
    hot = [WHITE] * 3 + [(255, 236, 200), R[3], R[2]]
    ps.cool_pow = 1.3
    for _ in range(16):                                            # 발밑 흰 충격 띠 (납작)
        ps.spawn(k['FLAME'], rng.range(-30, 30), rng.range(-5, -1), rng.range(-160, 160), -rng.range(10, 60), rng.range(0.06, 0.11),
                 rng.range(3.0, 5.0), ramp=hot)
    for _ in range(22):                                            # 발밑에서 위로 치솟는 흰 흙먼지 기둥 (몸 키의 절반까지)
        ps.spawn(k['FLAME'], rng.range(-16, 16), -rng.range(2, 8), rng.range(-110, 110), -rng.range(260, 560), rng.range(0.16, 0.32),
                 rng.range(3.4, 6.0), delay=rng.range(0.0, 0.03), ramp=hot if rng.chance(0.45) else dusty)
    for side in (-1, 1):                                           # 흙먼지 벽: 바닥을 따라 밀려나며 치솟는다
        for _ in range(34):
            x0 = side * rng.range(6, 30)
            sp = rng.range(140, 420)
            ps.spawn(k['FLAME'], x0, -rng.range(1, 4), side * sp, -rng.range(180, 480) * (1 - 0.6 * (sp - 140) / 280), rng.range(0.26, 0.46),
                     rng.range(2.6, 4.6), delay=rng.range(0.0, 0.06), ramp=dusty)
        ps.burst(k['MOTE'], side * 14, -2, 10, (160, 380), (0.25, 0.45), spread=0.6, aim=0 if side > 0 else math.pi, up=80, ramp=D)
    ps.burst(k['CHUNK'], 0, -6, 18, (160, 420), (0.45, 0.75), spread=2.4, aim=-math.pi / 2, up=90, size=(2.0, 3.0), ramp=METAL)
    ps.burst(k['SPARK'], 0, -6, 14, (220, 520), (0.18, 0.36), spread=2.6, aim=-math.pi / 2)
    lights.add(0, -8, 40, R[3], 140, 0.12)
    lights.add(0, -16, 80, R[2], 90, 0.36)
    cracks = []
    for side in (-1, 1):
        for branch in range(2):
            pts = [(side * 5.0, 0.0)]
            xx, yy = side * 5.0, 0.0
            for i in range(10 if branch == 0 else 5):
                xx += side * rng.range(5, 8)
                yy = max(-2.0, min(3.0, yy + rng.range(-1.4, 1.4)))
                pts.append((xx, yy))
            cracks.append(pts)
    return dict(cracks=cracks)


def _gkland_draw(p, u, R, o, x):
    v = u / 0.32
    if v < 1:                                                      # 바닥에 누운 끊어진 충격 고리 (직격 반경까지)
        _torn(p, 0, -2, 20 + 56 * _oe(v), 3.4 * (1 - v) + 0.9, WHITE if v < 0.2 else R[3], sy=0.16, a=1.0 if v < 0.5 else 2 - 2 * v,
               gaps=8, phase=0.7)
    if u < 0.45:                                                   # 균열: 달려 나가고 틈에서 불빛이 샌다, 식는다
        grow = _oe(u / 0.14)
        heat = R[4] if u < 0.1 else R[3] if u < 0.22 else R[2] if u < 0.38 else R[1]
        for pts in x['cracks']:
            m = max(2, int(len(pts) * grow))
            for (x0, y0), (x1, y1) in zip(pts[:m], pts[1:m]):
                p.line(x0, y0, x1, y1, R[0], 3.0)
                p.line(x0, y0, x1, y1, heat, 1.3)
                if u < 0.3:
                    p.glow_line(x0, y0, x1, y1, 7, R[2], 70 * (1 - u / 0.3))


# ----- E2-fx 문지기 방패 밀쳐내기 (기준점 = 방패 면 가운데, 오른쪽으로 민다, 판정은 앞 81도트·몸 키):
#   방패 면에서 세로 흰 충격 면이 한 장 번쩍 -> 불덩이 줄이 앞으로 휘어 밀려 나가는 압력 벽(가운데가 앞서는 활 모양, 키 70도트)
#   -> 앞쪽 끝에서 불티가 튀고, 발치의 흙먼지가 앞으로 쓸려 간다 -----
def _shove_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    hot = [WHITE] * 3 + [(255, 236, 200), R[3], R[2], R[1]]
    ps.cool_pow = 1.4
    for row, lag in ((0, 0.0), (1, 0.03)):                         # 압력 벽 두 겹: 키를 따라 촘촘히 줄지은 불덩이, 가운데가 더 빨리 (활 모양)
        for i in range(46):
            t = (i + rng.range(0, 1)) / 46
            yy = (t - 0.5) * 68
            bow = 1 - (2 * t - 1) ** 2
            sp = (250 + 400 * bow) * rng.range(0.92, 1.08) * (1 - 0.25 * row)
            ps.spawn(k['FLAME'], rng.range(0, 4), yy, sp, yy * 0.25, rng.range(0.14, 0.24),
                     rng.range(2.6, 4.0) * (0.75 + 0.25 * bow) * (1 - 0.25 * row), delay=lag + rng.range(0.0, 0.015), ramp=hot)
    for _ in range(18):                                            # 방패 면의 흰 번쩍임
        ps.spawn(k['FLAME'], rng.range(-2, 4), rng.range(-34, 34), rng.range(40, 120), 0, rng.range(0.05, 0.09), rng.range(3.5, 5.0),
                 ramp=[WHITE] * 4 + [R[3]])
    for _ in range(14):                                            # 앞으로 밀리는 공기 줄기 (점점 빨라진다)
        ps.spawn(k['STREAK'], rng.range(10, 30), rng.range(-36, 36), rng.range(160, 240), 0, rng.range(0.12, 0.2), rng.range(1.0, 1.6),
                 delay=rng.range(0.02, 0.06))
    ps.burst(k['SPARK'], 74, 0, 16, (220, 560), (0.14, 0.3), spread=1.6, aim=0.0, delay=(0.05, 0.08))
    for _ in range(4):                                             # 발치 흙먼지가 앞으로 쓸린다 (작게)
        ps.spawn(k['PUFF'], rng.range(0, 10), 44, rng.range(160, 320), -rng.range(0, 20), rng.range(0.18, 0.28), rng.range(0.4, 0.6), ramp=D)
    ps.burst(k['MOTE'], 10, 44, 10, (160, 380), (0.2, 0.36), spread=0.5, aim=0.0, up=40, ramp=D)
    lights.add(30, 0, 54, R[2], 120, 0.22)


def _shove_draw(p, u, R, o, x):
    pass


# ----- E2-fx 크래셔가 던진 고철 (32방향 반복, 기준점 = 고철 가운데, 판정 30x18px = 15x9도트):
#   몸은 판정만 한 달군 철판 덩이(18x12도트, 어두운 테두리·녹 면·앞쪽 가장자리가 주황으로 달아오름)가 한 주기에 반 바퀴 돈다.
#   뒤로 길게(30도트) 불티 꼬리와 회색 연기 알갱이가 끌리고 둘레에 빛. 투척병의 scrap-spin(14도트, 어두운 녹)보다 멀리서도 읽힌다 -----
def _scrap_toss_draw(p, ph, R, o):
    dx, dy = M._dir(o)
    ang = TAU * ph * 0.5
    fx = M.fx
    rust = [fx.hexc(c) for c in ('#1c1210', '#4a3024', '#7a5a44', '#b08a6a', '#f0dcc0')]
    D = M.RAMPS['dust']
    p.glow(0, 0, 20, R[2], 110)
    p.glow_line(-dx * 3, -dy * 3, -dx * 28, -dy * 28, 7, R[2], 70)
    for i in range(9):                                             # 불티 꼬리: 끊어진 알갱이 줄, 뒤로 갈수록 작고 어둡다
        t = 6 + i * 3.0
        wob = math.sin(TAU * (ph * 2 + i * 0.23)) * (0.5 + 0.3 * i)
        x, y = -dx * t - dy * wob, -dy * t + dx * wob
        if (i + int(ph * 4)) % 3 == 2:
            continue
        r = max(0.7, 2.4 - i * 0.22)
        p.disc(x, y, r, R[3] if i < 2 else R[2] if i < 5 else R[1])
    for i in range(4):                                             # 꼬리 끝의 회색 연기 알갱이
        f = _frac(ph + i / 4)
        t = 26 + f * 10
        x, y = -dx * t + math.sin(i * 2.1) * 2, -dy * t + math.cos(i * 1.7) * 2
        if f < 0.8:
            p.px(x, y, D[2] if f < 0.4 else D[1])
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(x, y):
        return x * ca - y * sa, (x * sa + y * ca) * 0.8
    plate = [rot(x, y) for x, y in ((-8, -5), (7, -6), (9, 1), (5, 6), (-7, 5), (-9, 0))]    # 찢긴 철판 (네모에 가깝게)
    p.poly([(x * 1.2, y * 1.2) for x, y in plate], rust[0])        # 어두운 테두리
    p.poly(plate, rust[1])
    p.poly([rot(x, y) for x, y in ((-5, -3), (4, -3.5), (5, 1), (-4, 3))], rust[2])
    x0, y0 = rot(-3, -1)                                           # 볼트 구멍과 휜 파이프 토막
    p.px(x0, y0, rust[0])
    x1, y1 = rot(2, 3)
    x2, y2 = rot(11, 7)
    p.line(x1, y1, x2, y2, rust[0], 3.0)
    p.line(x1, y1, x2, y2, rust[3], 1.4)
    best, edge = -9.0, None                                        # 날아가는 쪽 가장자리 하나만 달아오른다
    for (ax, ay), (bx, by) in zip(plate, plate[1:] + plate[:1]):
        m = (ax + bx) / 2 * dx + (ay + by) / 2 * dy
        if m > best:
            best, edge = m, (ax, ay, bx, by)
    p.line(edge[0], edge[1], edge[2], edge[3], R[3], 1.4)
    p.px((edge[0] + edge[2]) / 2, (edge[1] + edge[3]) / 2, WHITE)
