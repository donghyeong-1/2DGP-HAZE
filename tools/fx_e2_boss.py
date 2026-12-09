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
            'band-clear', 'ark-vanish', 'ark-appear', 'ark-slash', 'pillar-impact', 'crystal-rise', 'summon-mark', 'summon-burst')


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
    for k, (w, h, sc) in enumerate(((110, 80, 0.7), (150, 100, 1.0), (220, 130, 1.45)), start=1):
        E[f'crasher-slam-{k}'] = (dict(size=[w, h], origin=[w // 2, h - 6], duration=0.32 + 0.08 * k, fps=30,
                                       options=dict(ramp='blaze', seed=310 + k, k=sc, crack=k == 3)),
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
    E['ark-vanish'] = (dict(size=[100, 160], origin=[50, 154], duration=0.36, fps=30, options=dict(ramp='frost', seed=350)),
                       _simple(_vanish_setup, _vanish_draw))
    E['ark-appear'] = (dict(size=[100, 160], origin=[50, 154], duration=0.36, fps=30, options=dict(ramp='frost', seed=351)),
                       _simple(_appear_setup, _appear_draw))
    E['ark-slash'] = (dict(size=[130, 110], origin=[16, 64], duration=0.34, fps=30, options=dict(ramp='frost', seed=352)),
                      _simple(_slash_setup, _slash_draw))
    E['pillar-impact'] = (dict(size=[170, 90], origin=[85, 84], duration=0.46, fps=30, options=dict(ramp='ember', seed=360, ground=0)),
                          _simple(_pillar_setup, _pillar_draw))
    E['crystal-rise'] = (dict(size=[120, 190], origin=[60, 184], duration=0.46, fps=30, options=dict(ramp='frost', seed=361, ground=0)),
                         _simple(_crystal_setup, _crystal_draw))
    P['summon-mark'] = (dict(size=[80, 26], origin=[40, 20], duration=0.4, fps=30, options=dict(ramp='alarm', seed=370, period=0.4)),
                        mod._periodic(_summon_mark_draw))
    E['summon-burst'] = (dict(size=[100, 140], origin=[50, 134], duration=0.42, fps=30, options=dict(ramp='alarm', seed=371, ground=0)),
                         _simple(_summon_setup, _summon_draw))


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
    return dict(cracks=[(rng.range(-0.25, 0.25) + (math.pi / 2 if i % 2 else -math.pi / 2), rng.range(26, 56)) for i in range(5)])


def _crash_draw(p, u, R, o, x):
    if u < 0.06:
        p.blob(-6, 0, 22 if u < 0.035 else 15, WHITE, seed=1.3, rough=0.25)
    v = u / 0.22
    if v < 1:
        for a, ln in x['cracks']:                                  # 벽을 타고 퍼지는 금 (불티 줄)
            head = ln * _oe(v * 1.6)
            c, s = math.cos(a) * 0.35, math.sin(a)
            p.needle(0, 0, c * head, s * head, R[3] if v < 0.4 else R[2], 3.2 * (1 - v) + 0.8, tip=WHITE)
        p.ring(-8, 0, 10 + 70 * _oe(v), 3.4 * (1 - v) + 0.8, WHITE if v < 0.18 else R[3], a=1.0 if v < 0.5 else 2 - 2 * v,
               a0=math.pi * 0.5, a1=math.pi * 1.5, gaps=5, phase=o['seed'] * 0.1)


# ----- 크래셔 세 번 내리치기 (k = 크기, 기준점 = 바닥): 흰 덩이 -> 바닥을 따라 양옆으로 퍼지는 불길 + 위로 솟는 짧은 가시 + 누운 고리,
#       세 번째는 바닥 균열(갈라진 금이 양옆으로 달리고 틈에서 불빛이 샌다) -----
def _slam_setup(ps, lights, rng, R, o):
    k = _K()
    s = o['k']
    D = M.RAMPS['dust']
    heat = [WHITE] * 4 + [(255, 236, 200), (255, 196, 110), R[2]]
    ps.burst(k['FLAME'], 0, -4, int(10 * s), (40, 180 * s), (0.1, 0.2), spread=2.6, aim=-math.pi / 2, size=(2.0 * s, 3.2 * s), ramp=heat)
    for side in (-1, 1):
        ps.burst(k['FLAME'], side * 4, -3, int(16 * s), (180 * s, 420 * s), (0.14, 0.3), spread=0.35, aim=math.pi if side < 0 else 0.0,
                 size=(1.2, 2.4 * s), up=20)
    ps.burst(k['SPARK'], 0, -4, int(12 * s), (200, 520 * s), (0.18, 0.4), spread=2.2, aim=-math.pi / 2)
    ps.burst(k['CHUNK'], 0, -2, int(8 * s), (120, 320 * s), (0.3, 0.5), spread=2.0, aim=-math.pi / 2, up=60, ramp=D)
    for side in (-1, 1):
        for _ in range(int(1 + s)):
            ps.spawn(k['PUFF'], side * rng.range(6, 20 * s), -3, side * rng.range(100, 240 * s), -rng.range(10, 30), rng.range(0.18, 0.28),
                     rng.range(0.5, 0.5 + 0.3 * s), ramp=D)
    lights.add(0, -8, 46 * s, R[2], 140, 0.28)
    cracks = []
    if o.get('crack'):
        for side in (-1, 1):
            pts = [(0.0, 0.0)]
            xx, yy = 0.0, 0.0
            for i in range(9):
                xx += side * rng.range(7, 12)
                yy = max(-3.0, min(2.0, yy + rng.range(-1.6, 1.6)))
                pts.append((xx, yy))
            cracks.append(pts)
    return dict(cracks=cracks)


def _slam_draw(p, u, R, o, x):
    s = o['k']
    if u < 0.06:
        p.blob(0, -6 * s, (14 if u < 0.035 else 9) * s, WHITE, seed=0.7, rough=0.22)
    v = u / 0.24
    if v < 1:
        n = 7
        for i in range(n):                                         # 위로 솟는 짧은 가시 (바닥에서 부채꼴)
            a = -math.pi + math.pi * (i + 0.5) / n + 0.07 * math.sin(i * 3.1 + o['seed'])
            ln = (16 + 40 * _oe(v * 1.4)) * s * (0.7 + 0.3 * math.sin(i * 1.7 + 1))
            tail = 6 * s + 30 * s * v
            if ln > tail + 2:
                c, d = math.cos(a), math.sin(a)
                p.needle(c * tail, -4 + d * tail, c * ln, -4 + d * ln, R[3] if v < 0.4 else R[2], 4.5 * s * (1 - v) + 1.2, tip=WHITE)
    v = u / 0.32
    if v < 1:
        p.ring(0, -2, 10 * s + 74 * s * _oe(v), 3 * (1 - v) + 0.8, WHITE if v < 0.2 else R[3], sy=0.2,
               a=1.0 if v < 0.5 else 2 - 2 * v, gaps=6, phase=o['seed'] * 0.3)
    if x['cracks']:                                                # 바닥 균열: 금이 달려 나가고 틈에서 불빛이 샌다, 끝에 식는다
        grow = _oe(u / 0.18)
        for pts in x['cracks']:
            m = max(2, int(len(pts) * grow))
            if u > 0.42:
                break
            hot = R[3] if u < 0.2 else R[2] if u < 0.32 else R[1]
            for (x0, y0), (x1, y1) in zip(pts[:m], pts[1:m]):
                p.line(x0, y0, x1, y1, R[0], 2.6)
                p.line(x0, y0, x1, y1, hot, 1.2)
                if u < 0.3:
                    p.glow_line(x0, y0, x1, y1, 7, R[2], 70 * (1 - u / 0.3))


# ----- 보스 전용 큰 타격 (크래셔 내리치기·휘두르기): 흰 불덩이 무더기 -> 붉은 불덩이가 사방으로 밀려나며 몸통을 이루고
#       굵은 불티·쇳조각이 튀며, 끊어진 굵은 고리가 퍼진다. 주인공 청록 타격과 겹쳐도 색으로 갈린다 -----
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
        p.ring(0, 0, 10 + 40 * _oe(v), 3.6 * (1 - v) + 1.0, WHITE if v < 0.2 else R[3], a=1.0 if v < 0.5 else 2 - 2 * v,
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


# ----- 아크 순간이동: 흩어짐 (몸이 서리 조각과 알갱이로 위·옆으로 흩어지고 세로 틈이 닫힌다) / 나타남 (사방의 줄기가 한 줄 세로 틈으로
#       빨려 들고 틈이 열리며 흰빛이 번진다). 기준점 = 발 -----
def _vanish_setup(ps, lights, rng, R, o):
    k = _K()
    for _ in range(26):
        y = -rng.range(10, 140)
        ps.spawn(k['SHARD'], rng.range(-14, 14), y, rng.range(-160, 160), rng.range(-200, -40), rng.range(0.2, 0.34), rng.range(1.0, 2.0))
    for _ in range(22):
        ps.spawn(k['MOTE'], rng.range(-16, 16), -rng.range(10, 140), rng.range(-90, 90), rng.range(-120, -20), rng.range(0.2, 0.34), 1.4)
    lights.add(0, -70, 50, R[2], 110, 0.26)


def _vanish_draw(p, u, R, o, x):
    v = u / 0.22
    if v < 1:                                                      # 세로 틈이 닫힌다
        w = 7 * (1 - v)
        p.line(0, -146, 0, -4, R[3] if v < 0.5 else R[2], max(0.8, w))
        p.line(0, -140 + 40 * v, 0, -10 - 40 * v, WHITE, max(0.6, w * 0.4))
        p.glow_line(0, -146, 0, -4, 16 * (1 - v) + 4, R[2], 110)


def _appear_setup(ps, lights, rng, R, o):
    k = _K()
    for _ in range(18):
        a = rng.range(0, TAU)
        d = rng.range(40, 70)
        y = -rng.range(20, 130)
        ps.spawn(k['STREAK'], math.cos(a) * d, y + math.sin(a) * d * 0.5, -math.cos(a) * 30, -math.sin(a) * 15, rng.range(0.14, 0.2), 1.0)
    lights.add(0, -70, 60, R[2], 120, 0.3)
    return dict()


def _appear_draw(p, u, R, o, x):
    v = (u - 0.12) / 0.2
    if 0 <= v < 1:                                                  # 틈이 열리며 흰빛 -> 서리색으로 식는다
        w = 9 * math.sin(math.pi * min(1.0, v * 1.3)) + 1
        p.line(0, -150, 0, -2, R[2], w)
        p.line(0, -146, 0, -6, R[3], w * 0.6)
        p.line(0, -140, 0, -10, WHITE, max(0.8, w * 0.3))
        p.glow_line(0, -150, 0, -2, 24 * (1 - v) + 6, R[2], 140)
        if v < 0.3:
            p.ring(0, -4, 8 + 36 * _oe(v / 0.3), 2.0, WHITE, sy=0.22, gaps=4)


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
        p.ring(0, -2, 30 + 60 * _oe(v), 3.0 * (1 - v) + 0.8, R[3] if v < 0.3 else R[2], sy=0.18, a=1.0 if v < 0.5 else 2 - 2 * v,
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
        p.ring(0, -2, 14 + 44 * _oe(v), 2.6 * (1 - v) + 0.7, R[3] if v < 0.3 else R[2], sy=0.2, a=1.0 if v < 0.5 else 2 - 2 * v, gaps=5)


# ----- 증원 예고 (반복): 바닥에 붉은 주황 표시. 갈라진 틈이 두 겹으로 열렸다 닫히고 불씨가 위로 피어오른다 -----
def _summon_mark_draw(p, ph, R, o):
    w = 30
    p.glow(0, -3, 30, R[2], 120 + 30 * math.sin(TAU * ph))
    p.line(-w, 0, w, 0, R[0], 3.0)
    p.line(-w + 3, -1, w - 3, -1, R[1], 1.6)
    open_ = 0.5 + 0.5 * math.sin(TAU * ph)
    for side in (-1, 1):
        for i in range(3):                                         # 위를 가리키는 꺾쇠 (여기서 나온다)
            x = side * (8 + 8 * i)
            h = 4 + 3 * open_ + (2 - i)
            col = R[3] if (i + int(ph * 6)) % 3 == 0 else R[2]
            p.line(x - 3, -1, x, -1 - h, col, 1.3)
            p.line(x + 3, -1, x, -1 - h, col, 1.3)
    for i in range(6):
        f = _frac(ph * 1.5 + i / 6)
        x = (i - 2.5) * 9 + 2 * math.sin(TAU * (f + i * 0.3))
        y = -2 - 16 * f
        if f < 0.85:
            p.px(x, y, WHITE if f < 0.2 else R[3] if f < 0.5 else R[2])


# ----- 증원 등장 (기준점 = 바닥): 바닥에서 붉은 불길 기둥이 짧게 솟고 흙먼지·쇳조각이 튀며, 누운 고리가 퍼진다 -----
def _summon_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    ps.burst(k['FLAME'], 0, -4, 28, (140, 420), (0.16, 0.34), spread=0.6, aim=-math.pi / 2, size=(1.4, 2.8))
    ps.burst(k['CHUNK'], 0, -4, 10, (120, 300), (0.3, 0.42), spread=2.0, aim=-math.pi / 2, up=60, ramp=D)
    for side in (-1, 1):
        for _ in range(2):
            ps.spawn(k['PUFF'], side * rng.range(6, 18), -4, side * rng.range(100, 220), -rng.range(10, 30), rng.range(0.2, 0.3),
                     rng.range(0.5, 0.8), ramp=D)
    ps.burst(k['SPARK'], 0, -6, 14, (260, 620), (0.2, 0.36), spread=0.7, aim=-math.pi / 2)
    ps.burst(k['EMBER'], 0, -10, 12, (40, 120), (0.3, 0.5), spread=1.4, aim=-math.pi / 2, delay=(0.04, 0.16))
    lights.add(0, -40, 60, R[2], 130, 0.3)


def _summon_draw(p, u, R, o, x):
    if u < 0.05:
        p.blob(0, -8, 12, WHITE, seed=0.9, rough=0.22)
    v = u / 0.26
    if v < 1:                                                      # 바닥 틈에서 위로 솟는 불길 혀 다섯 가닥 (끝부터 사그라든다)
        for i in range(5):
            xx = (i - 2) * 7 + 2 * math.sin(i * 2.3 + o['seed'])
            top = (46 + 18 * math.sin(i * 1.9 + 1)) * (1 - abs(i - 2) * 0.18) * _oe(v * 2.2)
            low = top * max(0.0, v * 1.3 - 0.3)
            if top - low > 2:
                p.needle(xx, -2 - low, xx * 1.2, -2 - top, R[2] if v > 0.4 else R[3], 5.0 * (1 - v) + 1.2, tip=WHITE)
        p.glow_line(0, -2, 0, -50, 16, R[2], 110 * (1 - v))
    v = u / 0.3
    if v < 1:
        p.ring(0, -2, 10 + 44 * _oe(v), 2.6 * (1 - v) + 0.8, R[3] if v < 0.3 else R[2], sy=0.2, a=1.0 if v < 0.5 else 2 - 2 * v, gaps=5)
