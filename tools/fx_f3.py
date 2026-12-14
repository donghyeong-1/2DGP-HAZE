"""F3 (2026-12-14) 한 판에 가장 자주 보이는데 약했던 이펙트: tools/make_fx2.py에 레시피를 더한다 (haze-fx 절차, code-drawn).

  python tools/make_fx2.py --look f3-dust-land f3-death    # 모아 보기 (shots/fx/<이름>.png)
  python tools/make_fx2.py --f3                           # F3 이펙트 전부를 게임 파일로 굽는다 (assets/effects/f3-*)

pixelfx(MIT, patch-gg/pixelfx 5294518)의 heavy-landing·ground-slam·disintegrate·poof·heal을 나란히 놓고 기법과 박자만 참고했다
(코드·그림은 가져오지 않았다). 모두 같은 짜임: 짧은 예비(있으면) -> 흰 한두 장 -> 빠르게 퍼지고 천천히 스러짐 -> 2차 움직임(돌·나무 조각·
헤이즈 알갱이·연기)이 조금 더 남는다. 큰 모양은 도형이 아니라 불덩이(FLAME)·조각(CHUNK)·알갱이 입자로만 만든다 (haze-fx 1-2절).
"""
import math

M = None          # make_fx2 모듈 (register에서 받는다)

F3_NAMES = ('f3-dust-land', 'f3-dash-kick', 'f3-puff', 'f3-death', 'f3-crate', 'f3-heal', 'f3-gk-slam', 'f3-surge', 'f3-appear',
            'f3-kill-s', 'f3-kill-m', 'f3-kill-l', 'f3-pillar-s', 'f3-pillar-m', 'f3-pillar-l',
            'f3-burst-in-s', 'f3-burst-in-m', 'f3-burst-in-l', 'f3-gk-slam2',
            'f3-land-1', 'f3-land-2', 'f3-land-3', 'f3-dash-kick2', 'f3-heal2', 'f3-door-v', 'f3-door-h', 'f3-gain', 'f3-elite-tough', 'f3-elite-swift', 'f3-pick', 'f3-pick-done', 'f3-crystal') + tuple(f'f3-dis-{k}' for k in ('slum', 'rat', 'knight', 'hound', 'guard', 'wraith', 'eye', 'shaman', 'thrower'))

TAU = math.tau
WHITE = (255, 255, 255)


def _hex(*cs):
    return [M.fx.hexc(c) for c in cs]


def _K():
    from fxkit import CHUNK, EMBER, FLAME, MOTE, PUFF, SHARD, SPARK, STREAK  # noqa: F401
    return dict(CHUNK=CHUNK, EMBER=EMBER, FLAME=FLAME, MOTE=MOTE, PUFF=PUFF, SHARD=SHARD, SPARK=SPARK, STREAK=STREAK)


def _oe(t):
    return 1 - 2 ** (-10 * max(0.0, min(1.0, t)))


# 색 (불덩이 색 순서: 뜨거움/밝음 -> 식음/어두움)
def _cool_dust():     # 슬럼·탑의 푸른 돌먼지
    return _hex('#eef3f8', '#cdd6e0', '#aab6c4', '#8a98aa', '#6e7c90', '#586478', '#454f62', '#353d4e', '#272d3a')


def _pale():          # 닿는 순간의 흰 덩이
    return _hex('#ffffff', '#ffffff', '#f4f8ff', '#d8e4f0', '#aab6c4', '#7a889a')


def _stone():         # 튀는 돌 (CHUNK: 마지막 두 단 hot/cool)
    return _hex('#1e222c', '#3a4252', '#5e687a', '#8a96a8')


def _haze_hot():      # 헤이즈가 흩어지는 덩이
    return _hex('#ffffff', '#e6fffb', '#a8fff4', '#2ee6d6', '#14b0b0', '#0e7f93', '#0b3f52', '#082a38')


def _ink():           # 부서지는 몸 조각 (어두운 남보라, 적 외곽선 색과 같은 계열)
    return _hex('#14101e', '#2a2438', '#463c5a', '#6a5c84')


def _wood():          # 상자 나무
    return _hex('#24160e', '#4e301a', '#7c522c', '#b07c44', '#d8a868')


def _heal():
    return _hex('#0c3a26', '#178a4e', '#4fdc86', '#c4ffd6', '#ffffff')


def _heal_hot():
    return _hex('#ffffff', '#e8fff0', '#c4ffd6', '#7cf0a6', '#4fdc86', '#22a45e', '#126a3c', '#0a3a22')


def register(mod):
    global M
    M = mod
    E = mod.EFFECTS
    _simple = mod._simple
    E['f3-dust-land'] = (dict(size=[128, 44], origin=[64, 38], duration=0.5, fps=30, options=dict(ramp='dust', seed=811, ground=0)),
                         _simple(_land_setup, _land_draw))
    E['f3-dash-kick'] = (dict(size=[120, 50], origin=[80, 44], duration=0.45, fps=30, options=dict(ramp='dust', seed=812, ground=0)),
                         _simple(_kick_setup, _kick_draw))
    E['f3-puff'] = (dict(size=[84, 84], origin=[42, 48], duration=0.45, fps=30, options=dict(ramp='dust', seed=813, ground=None)),
                    _simple(_puff_setup, _none))
    E['f3-death'] = (dict(size=[150, 130], origin=[75, 84], duration=0.85, fps=30, options=dict(ramp='haze', seed=814, ground=10)),
                     _simple(_death_setup, _death_draw))
    E['f3-crate'] = (dict(size=[160, 124], origin=[80, 106], duration=0.95, fps=30, options=dict(ramp='dust', seed=815, ground=0)),
                     _simple(_crate_setup, _crate_draw))
    E['f3-heal'] = (dict(size=[104, 140], origin=[52, 122], duration=0.9, fps=30, options=dict(ramp='haze', seed=816, ground=None)),
                    _simple(_heal_setup, _heal_draw))
    E['f3-gk-slam'] = (dict(size=[300, 170], origin=[130, 150], duration=0.85, fps=30,
                            options=dict(ramp='ember', seed=817, ground=0)), _simple(_gk_setup, _gk_draw))
    E['f3-surge'] = (dict(size=[96, 120], origin=[48, 108], duration=0.6, fps=30, options=dict(ramp='haze', seed=818, ground=None)),
                     _simple(_surge_setup, _surge_draw))
    E['f3-appear'] = (dict(size=[110, 110], origin=[55, 98], duration=0.5, fps=30, options=dict(ramp='haze', seed=819, ground=0)),
                      _simple(_appear_setup, _none))
    register_fix(mod)


def _none(p, u, R, o, x):
    pass


# ----- 1. 착지 먼지 (기준점 = 발밑 바닥) -----
#   닿는 순간 바닥에 흰 줄 한 장 -> 흰 덩이가 양옆으로 짧게 튄다 -> 푸른 돌먼지가 양옆으로 말려 나가며 조금 솟는다
#   -> 작은 돌 두셋이 튀어 바닥에서 한 번 더 튄다 -> 늦은 먼지 덩이가 천천히 퍼지며 옅어진다.
def _land_setup(ps, lights, rng, R, o):
    k = _K()
    dust, pale = _cool_dust(), _pale()
    ps.cool_pow = 1.3
    for side in (-1, 1):
        for _ in range(3):
            ps.spawn(k['FLAME'], side * rng.range(1, 6), -rng.range(0.5, 2), side * rng.range(150, 330), -rng.range(0, 25),
                     rng.range(0.06, 0.11), rng.range(1.3, 2.1), ramp=pale)
        for _ in range(int(rng.range(13, 16))):                    # 말려 나가는 먼지 띠 (빠른 것은 낮게, 느린 것은 조금 솟는다)
            sp = rng.range(0.25, 1.0)
            ps.spawn(k['FLAME'], side * rng.range(2, 10), -rng.range(0.5, 4), side * 290 * sp, -rng.range(15, 80) * (1.1 - sp),
                     rng.range(0.3, 0.48), rng.range(2.2, 3.8), delay=rng.range(0.0, 0.05), ramp=dust[1:6])
        for _ in range(3):                                         # 늦게 퍼지는 큰 덩이
            ps.spawn(k['FLAME'], side * rng.range(4, 14), -rng.range(2, 6), side * rng.range(25, 80), -rng.range(20, 50),
                     rng.range(0.34, 0.48), rng.range(3.4, 4.8), delay=rng.range(0.04, 0.1), ramp=dust[2:7])
        n = 1 + int(rng.range(0, 2.2))
        for _ in range(n):
            a = -math.pi / 2 + side * rng.range(0.5, 1.1)
            sp = rng.range(110, 200)
            ps.spawn(k['CHUNK'], side * rng.range(2, 8), -1, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.34, 0.48), 1.0,
                     ramp=_stone()[1:])
        ps.burst(k['MOTE'], side * 5, -2, 4, (70, 220), (0.12, 0.24), spread=0.7, aim=0 if side > 0 else math.pi, up=40,
                 ramp=dust[:4])
    lights.add(0, -2, 26, (210, 225, 240), 60, 0.14)


def _land_draw(p, u, R, o, x):
    if u < 0.07:                                                   # 바닥에 닿은 흰 줄 (가운데가 밝고 양끝이 식는다)
        w = 6 + 20 * _oe(u / 0.06)
        p.line(-w, 0, w, 0, (170, 186, 204))
        p.line(-w * 0.55, 0, w * 0.55, 0, WHITE)


# ----- 2. 대시 출발 먼지 (오른쪽으로 대시, 기준점 = 발밑 바닥) -----
#   박찬 발 뒤로 흰 덩이 -> 흙먼지가 뒤(왼쪽)로 비스듬히 차여 오르며 퍼진다 -> 돌 두셋이 뒤로 튀어 떨어진다 -> 앞쪽엔 아주 작은 먼지만.
def _kick_setup(ps, lights, rng, R, o):
    k = _K()
    dust, pale = _cool_dust(), _pale()
    ps.cool_pow = 1.3
    for _ in range(4):
        ps.spawn(k['FLAME'], -rng.range(0, 6), -rng.range(0.5, 3), -rng.range(150, 300), -rng.range(10, 60), rng.range(0.06, 0.1),
                 rng.range(1.4, 2.2), ramp=pale)
    for i in range(17):
        a = math.pi + 0.05 + 0.55 * (i + rng.range(0, 1)) / 17         # 뒤로, 바닥에서 비스듬히 위까지 (고르게 나눈 뒤 흔든다)
        sp = rng.range(120, 360)
        ps.spawn(k['FLAME'], -rng.range(0, 8), -rng.range(0.5, 3), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.24, 0.42),
                 rng.range(2.0, 3.4), delay=rng.range(0.0, 0.05), ramp=dust[1:6])
    for _ in range(4):
        ps.spawn(k['FLAME'], -rng.range(8, 16), -rng.range(3, 6), -rng.range(20, 60), -rng.range(20, 40), rng.range(0.3, 0.42),
                 rng.range(3.0, 4.2), delay=rng.range(0.04, 0.09), ramp=dust[2:7])
    for _ in range(2):
        ps.spawn(k['FLAME'], rng.range(2, 6), -1, rng.range(40, 110), -rng.range(5, 20), rng.range(0.16, 0.24), rng.range(1.2, 1.8),
                 ramp=dust[2:])
    for _ in range(3):
        a = math.pi + rng.range(0.35, 0.9)
        sp = rng.range(140, 260)
        ps.spawn(k['CHUNK'], -rng.range(0, 6), -1, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.3, 0.44), 1.0, ramp=_stone()[1:])
    ps.burst(k['MOTE'], -4, -2, 6, (80, 260), (0.12, 0.26), spread=0.6, aim=math.pi + 0.25, up=30, ramp=dust[:5])
    lights.add(-4, -2, 18, (210, 225, 240), 35, 0.1)


def _kick_draw(p, u, R, o, x):
    if u < 0.06:
        w = 4 + 14 * _oe(u / 0.05)
        p.line(-w, 0, 2, 0, (170, 186, 204))
        p.line(-w * 0.5, 0, 1, 0, WHITE)


# ----- 3. 연기 한 줌 (기준점 = 가운데): 작은 흰 터짐 -> 울퉁불퉁한 연기 덩이가 퍼지며 솟고 식는다 -> 알갱이 -----
def _puff_setup(ps, lights, rng, R, o):
    k = _K()
    dust, pale = _cool_dust(), _pale()
    ps.cool_pow = 1.2
    for _ in range(4):
        ps.spawn(k['FLAME'], rng.range(-3, 3), rng.range(-3, 3), rng.range(-90, 90), rng.range(-90, 60), rng.range(0.05, 0.09),
                 rng.range(1.8, 2.8), ramp=pale)
    for i in range(12):
        a = TAU * (i + rng.range(0, 0.8)) / 12
        sp = rng.range(40, 150)
        ps.spawn(k['FLAME'], math.cos(a) * 3, math.sin(a) * 3, math.cos(a) * sp, math.sin(a) * sp * 0.8 - 25, rng.range(0.24, 0.42),
                 rng.range(2.2, 3.8), delay=rng.range(0.0, 0.04), ramp=dust[1:6])
    for _ in range(3):
        ps.spawn(k['FLAME'], rng.range(-6, 6), rng.range(-6, 2), rng.range(-30, 30), -rng.range(20, 50), rng.range(0.3, 0.44),
                 rng.range(3.2, 4.6), delay=rng.range(0.04, 0.09), ramp=dust[2:7])
    ps.burst(k['MOTE'], 0, 0, 8, (60, 200), (0.14, 0.3), ramp=dust[:5])
    lights.add(0, 0, 20, (210, 225, 240), 40, 0.12)


# ----- 4. 일반 적이 헤이즈로 흩어진다 (기준점 = 쓰러진 몸 가운데, 바닥은 +10) -----
#   흰 청록 덩이가 몸 자리에서 번쩍(두 장) -> 몸이 어두운 조각으로 깨져 튀고 바닥에서 튄다 -> 청록 헤이즈 알갱이·작은 불씨가
#   위로 흩날리며 식는다 (몸이 위에서부터 날려 가는 느낌, pixelfx disintegrate의 박자) -> 마지막 알갱이가 깜빡이며 사라진다.
def _death_setup(ps, lights, rng, R, o):
    k = _K()
    hot, ink = _haze_hot(), _ink()
    ps.cool_pow = 0.75
    for _ in range(20):                                            # 몸 자리의 흰 청록 덩이 (가로로 누운 몸 모양으로 흩는다)
        ps.spawn(k['FLAME'], rng.range(-30, 30), rng.range(-9, 5), rng.range(-50, 50), -rng.range(10, 70), rng.range(0.09, 0.17),
                 rng.range(2.8, 4.6), ramp=hot)
    for _ in range(11):                                            # 몸 조각
        a = -math.pi / 2 + rng.range(-1.2, 1.2)
        sp = rng.range(70, 210)
        ps.spawn(k['CHUNK'], rng.range(-26, 26), rng.range(-6, 2), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.45, 0.72),
                 rng.range(1.4, 2.4), delay=rng.range(0.0, 0.04), ramp=ink[1:])
    for _ in range(34):                                            # 헤이즈로 날리는 덩이 (위로 솟으며 식는다)
        ps.spawn(k['FLAME'], rng.range(-30, 30), rng.range(-10, 6), rng.range(-40, 40), -rng.range(40, 130), rng.range(0.3, 0.6),
                 rng.range(1.6, 3.0), delay=rng.range(0.02, 0.2), ramp=hot[1:7])
    for _ in range(40):                                            # 헤이즈 알갱이·불씨 (흔들리며 오른다)
        ps.spawn(k['EMBER'], rng.range(-30, 30), rng.range(-12, 6), rng.range(-50, 50), -rng.range(40, 150), rng.range(0.4, 0.8),
                 1.0, delay=rng.range(0.0, 0.25), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    ps.burst(k['MOTE'], 0, -2, 14, (80, 240), (0.2, 0.45), up=60, ramp=_hex('#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    lights.add(-14, -4, 26, (168, 255, 244), 110, 0.14)
    lights.add(14, -4, 26, (168, 255, 244), 110, 0.14)
    lights.add(0, -16, 50, (46, 230, 214), 55, 0.55)


def _death_draw(p, u, R, o, x):
    pass


# ----- 5. 상자가 부서진다 (기준점 = 상자 바닥 가운데) -----
#   흰 덩이가 상자 자리에서 터짐 -> 나무 판자 조각이 돌며 위로 흩어지고 바닥에서 튄다 -> 가는 나뭇조각이 비스듬히 날아감
#   -> 흙먼지가 양옆으로 낮게 퍼짐 -> 안에 든 청록 조각(재화) 알갱이 몇이 위로 솟는다.
def _crate_setup(ps, lights, rng, R, o):
    k = _K()
    wood, pale = _wood(), _pale()
    dusty = _hex('#f2e6cc', '#dcc8a4', '#bea886', '#9c886c', '#7c6c56', '#5e5244', '#463e34', '#322c26')
    ps.cool_pow = 0.85
    for _ in range(7):
        ps.spawn(k['FLAME'], rng.range(-8, 8), -rng.range(6, 18), rng.range(-120, 120), -rng.range(20, 110), rng.range(0.06, 0.1),
                 rng.range(2.2, 3.4), ramp=pale)
    for _ in range(10):                                            # 판자 조각 (굵다, 낮게 흩어져 바닥에서 튄다)
        a = -math.pi / 2 + rng.range(-1.25, 1.25)
        sp = rng.range(90, 210)
        ps.spawn(k['CHUNK'], rng.range(-9, 9), -rng.range(4, 18), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.5, 0.8),
                 rng.range(2.0, 3.0), delay=rng.range(0.0, 0.03), ramp=wood[1:4])
    for _ in range(8):                                             # 가는 나뭇조각 (돌며 날아간다)
        a = -math.pi / 2 + rng.range(-1.4, 1.4)
        sp = rng.range(120, 250)
        ps.spawn(k['SHARD'], rng.range(-8, 8), -rng.range(6, 18), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.3, 0.5),
                 rng.range(0.5, 1.0), ramp=wood[2:])
    ps.cool_pow = 1.2
    for side in (-1, 1):
        for _ in range(8):
            ps.spawn(k['FLAME'], side * rng.range(2, 12), -rng.range(1, 8), side * rng.range(50, 220), -rng.range(10, 60),
                     rng.range(0.3, 0.5), rng.range(2.4, 3.8), delay=rng.range(0.0, 0.05), ramp=dusty[1:6])
    for _ in range(7):                                             # 조각(재화) 알갱이
        ps.spawn(k['EMBER'], rng.range(-8, 8), -rng.range(8, 18), rng.range(-40, 40), -rng.range(60, 150), rng.range(0.5, 0.85),
                 1.0, delay=rng.range(0.04, 0.16), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    ps.burst(k['MOTE'], 0, -8, 10, (80, 240), (0.18, 0.36), up=60, ramp=dusty[:5])
    lights.add(0, -10, 30, (255, 236, 200), 90, 0.12)
    lights.add(0, -16, 30, (46, 230, 214), 40, 0.5)


def _crate_draw(p, u, R, o, x):
    pass


# ----- 6. 회복 (물약·회복 보상, 기준점 = 발밑) -----
#   발밑에 초록 빛이 납작한 고리로 번진다 -> 몸을 따라 초록 알갱이가 솟아오른다 -> 작은 + 표가 둘셋 떠올라 사라진다.
PLUS = ((-24, -30, 0.08), (23, -46, 0.2), (-20, -62, 0.32), (26, -74, 0.44))     # (x, 시작 y, 시작 시간)


def _heal_setup(ps, lights, rng, R, o):
    k = _K()
    hot, H = _heal_hot(), _heal()
    ps.cool_pow = 0.8
    ps.cool_pow = 1.2
    for i in range(30):                                            # 발밑의 납작한 고리 (불덩이 입자로)
        a = TAU * (i + rng.range(0, 0.9)) / 30
        sp = rng.range(120, 190)
        ps.spawn(k['FLAME'], math.cos(a) * 3, -1, math.cos(a) * sp, math.sin(a) * sp * 0.22, rng.range(0.2, 0.34),
                 rng.range(1.4, 2.4), ramp=hot[:6])
    for side in (-1, 1):                                           # 몸 양옆으로 솟는 초록 불길 (혀 둘)
        for j in range(7):
            ps.spawn(k['FLAME'], side * rng.range(12, 18), -rng.range(0, 6), side * rng.range(-10, 10), -rng.range(120, 260),
                     rng.range(0.22, 0.36), 2.6 - j * 0.2, delay=0.03 + j * 0.025, ramp=hot[:6])
    for _ in range(34):                                            # 몸을 따라 솟는 알갱이
        ps.spawn(k['EMBER'], rng.range(-26, 26), -rng.range(2, 50), rng.range(-20, 20), -rng.range(60, 170), rng.range(0.45, 0.8),
                 1.0, delay=rng.range(0.0, 0.34), ramp=[H[1], H[2], H[3], WHITE, WHITE])
    for _ in range(12):
        ps.spawn(k['FLAME'], rng.range(-14, 14), -rng.range(4, 44), rng.range(-15, 15), -rng.range(40, 100), rng.range(0.25, 0.45),
                 rng.range(1.6, 2.8), delay=rng.range(0.02, 0.24), ramp=hot[:6])
    lights.add(0, -2, 34, (124, 240, 166), 90, 0.3)
    lights.add(0, -30, 44, (79, 220, 134), 50, 0.7)


def _heal_draw(p, u, R, o, x):
    H = _heal()
    for px0, py0, t0 in PLUS:
        t = (u - t0) / 0.5
        if t < 0 or t > 1:
            continue
        y = py0 - 26 * _oe(t)
        c = WHITE if t < 0.2 else H[3] if t < 0.6 else H[2]
        arm = 3 if t < 0.7 else 2
        if t > 0.85 and int(u * 30) % 2:
            continue
        p.line(px0 - arm, y, px0 + arm, y, c, 2)
        p.line(px0, y - arm, px0, y + arm, c, 2)
        p.glow(px0, y, 5, H[2], 40 * (1 - t))
    if u < 0.12:                                                   # 발밑 빛 줄
        w = 6 + 16 * _oe(u / 0.1)
        p.line(-w, 0, w, 0, H[3])


# ----- 7. 문지기 내려찍기 (기준점 = 방패 끝이 닿은 바닥, 오른쪽을 본다) -----
#   E3 레시피(흙먼지 벽·쇠 불티·금)를 바탕으로 닿는 순간을 키운다: 큰 흰 덩이 + 위로 부채처럼 솟는 흰 불덩이 가시 다섯(예전 별 모양의 힘)
#   -> 바닥을 따라 양옆으로 달려 나가는 흙먼지 충격 -> 늦게 솟는 큰 흙먼지 구름 (pixelfx ground-slam의 박자).
def _gk_setup(ps, lights, rng, R, o):
    import fx_e3
    k = _K()
    extra = fx_e3._gkslam_setup(ps, lights, rng, R, o)
    pale = [WHITE] * 3 + [(255, 246, 220), (255, 222, 160), R[3], R[2], R[1]]
    dusty = fx_e3._dusty()
    for i in range(5):                                             # 위로 솟는 흰 가시 (한 방향으로 촘촘히 줄지은 불덩이)
        a = -math.pi / 2 + (-1.1 + 2.2 * (i + rng.range(0.2, 0.8)) / 5)
        ln = rng.range(0.7, 1.0) * (1.0 if abs(a + math.pi / 2) < 0.6 else 0.7)
        for j in range(12):
            sp = 140 + 75 * j * ln
            ps.spawn(k['FLAME'], 4 + rng.range(-1, 1), -4, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.13, 0.2),
                     (3.4 - j * 0.22) * (0.8 + 0.2 * ln), ramp=pale)
    for side, n in ((1, 16), (-1, 12)):                            # 바닥을 따라 달리는 흙먼지 충격
        for _ in range(n):
            ps.spawn(k['FLAME'], side * rng.range(6, 16), -rng.range(1, 4), side * rng.range(320, 640), -rng.range(0, 40),
                     rng.range(0.24, 0.42), rng.range(2.0, 3.6), delay=rng.range(0.02, 0.07), ramp=dusty[1:])
        ps.burst(k['SPARK'], side * 10, -1, 5, (380, 620), (0.12, 0.22), spread=0.25, aim=0 if side > 0 else math.pi, up=10,
                 ramp=pale[2:])
    for _ in range(6):                                             # 늦게 솟는 큰 흙먼지 구름
        ps.spawn(k['FLAME'], rng.range(-10, 30), -rng.range(10, 24), rng.range(-20, 40), -rng.range(40, 90), rng.range(0.5, 0.75),
                 rng.range(5.0, 7.5), delay=rng.range(0.12, 0.22), ramp=dusty[3:])
    lights.add(4, -12, 60, (255, 240, 210), 170, 0.1)
    return extra


def _gk_draw(p, u, R, o, x):
    import fx_e3
    if u < 0.07:                                                   # 닿는 순간 큰 흰 덩이 (두 장)
        f = 1.0 if u < 0.04 else 0.7
        p.blob(4, -7, 13 * f, WHITE, seed=0.4, rough=0.32)
        p.blob(-6, -3, 7 * f, (255, 246, 220), seed=2.3, rough=0.4)
        p.blob(16, -3, 8 * f, (255, 246, 220), seed=4.1, rough=0.4)
    fx_e3._gkslam_draw(p, u, R, o, x)


# ----- 8. 물결 전투: 다음 적이 나올 자리 (기준점 = 발밑, 0.6초 = config.WAVE_WARN) -----
#   바닥의 작은 헤이즈 조각들이 납작한 자리를 그리며 가운데로 기어 모인다 -> 그 위로 어두운 청록 기운과 알갱이가 몸 높이만큼 솟는다
#   -> 끝에서 가운데가 밝아진다 (곧 f3-appear가 이어진다). 예고 색(노랑)은 쓰지 않는다: 공격 예고가 아니라 나올 자리.
def _surge_setup(ps, lights, rng, R, o):
    k = _K()
    hot = _haze_hot()
    ps.cool_pow = 0.9
    for i in range(26):                                            # 바닥에서 가운데로 기어 모이는 조각 (납작)
        a = TAU * (i + rng.range(0, 0.9)) / 26
        r = rng.range(20, 30)
        x0, y0 = math.cos(a) * r, math.sin(a) * r * 0.22 - 1
        t = rng.range(0.25, 0.5)
        ps.spawn(k['FLAME'], x0, y0, -x0 / t * 0.8, -y0 / t * 0.8, t, rng.range(1.0, 1.8), delay=rng.range(0.0, 0.12), ramp=hot[2:7])
    for _ in range(24):                                            # 솟는 기운 (몸 높이까지)
        ps.spawn(k['FLAME'], rng.range(-12, 12), -rng.range(0, 4), rng.range(-10, 10), -rng.range(120, 240), rng.range(0.25, 0.42),
                 rng.range(1.4, 2.6), delay=rng.range(0.05, 0.4), ramp=hot[2:7])
    for _ in range(32):
        ps.spawn(k['EMBER'], rng.range(-16, 16), -rng.range(0, 10), rng.range(-20, 20), -rng.range(90, 220), rng.range(0.3, 0.55),
                 1.0, delay=rng.range(0.0, 0.4), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    lights.add(0, -4, 26, (46, 230, 214), 60, 0.6)


def _surge_draw(p, u, R, o, x):
    if u > 0.42:                                                   # 끝: 가운데가 밝아진다 (작은 흰 덩이가 커진다)
        f = (u - 0.42) / 0.18
        p.blob(0, -3, 1.5 + 3 * f, (168, 255, 244), seed=1.2, rough=0.35)
        p.blob(0, -3, 0.8 + 1.6 * f, WHITE, seed=2.5, rough=0.35)
        p.glow(0, -4, 10 + 10 * f, (46, 230, 214), 60 * f)


# ----- 9. 물결 전투: 적이 나타난다 (기준점 = 발밑) -----
#   몸 가운데에서 흰 청록 덩이가 터짐(두 장) -> 어두운 헤이즈 연기가 몸 둘레로 부풀며 흩어진다 -> 바닥 먼지가 양옆으로 -> 알갱이가 오른다.
def _appear_setup(ps, lights, rng, R, o):
    k = _K()
    hot = _haze_hot()
    smoke = _hex('#a8d8dc', '#78aab4', '#5a8a96', '#43707e', '#335a68', '#26485a', '#1c3848')
    dust = _cool_dust()
    ps.cool_pow = 0.8
    for _ in range(14):
        ps.spawn(k['FLAME'], rng.range(-10, 10), -rng.range(8, 34), rng.range(-60, 60), rng.range(-60, 40), rng.range(0.08, 0.14),
                 rng.range(3.0, 4.6), ramp=hot)
    for i in range(18):                                            # 몸 둘레로 부푸는 헤이즈 연기 (고른 고리가 되지 않게 각도·속도·높이를 흩는다)
        a = rng.range(0, TAU)
        sp = rng.range(15, 140)
        ps.spawn(k['FLAME'], rng.range(-8, 8), -rng.range(6, 34), math.cos(a) * sp, math.sin(a) * sp * 0.7 - 25,
                 rng.range(0.26, 0.46), rng.range(2.2, 4.2), delay=rng.range(0.02, 0.08), ramp=smoke)
    for side in (-1, 1):
        for _ in range(5):
            ps.spawn(k['FLAME'], side * rng.range(2, 10), -rng.range(0.5, 3), side * rng.range(80, 240), -rng.range(10, 50),
                     rng.range(0.24, 0.4), rng.range(1.8, 3.0), delay=rng.range(0.0, 0.04), ramp=dust[1:6])
    for _ in range(16):
        ps.spawn(k['EMBER'], rng.range(-14, 14), -rng.range(4, 36), rng.range(-40, 40), -rng.range(40, 120), rng.range(0.3, 0.5),
                 1.0, delay=rng.range(0.0, 0.12), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    lights.add(0, -20, 30, (168, 255, 244), 110, 0.14)


# =====================================================================================================
# F3-fix (2026-12-15): 지휘 쪽이 원래 크기 사진으로 본 뒤 "전보다 작고 조용하다"고 짚은 것.
# =====================================================================================================
F3FIX_KINDS = ('slum', 'rat', 'knight', 'hound', 'guard', 'wraith', 'eye', 'shaman', 'thrower')
KILL_SIZES = {'s': 0.62, 'm': 1.0, 'l': 1.45}


def register_fix(mod):
    E = mod.EFFECTS
    _simple = mod._simple
    for key, k in KILL_SIZES.items():
        R = int(70 * k) + 40
        E[f'f3-kill-{key}'] = (dict(size=[R * 2, R * 2], origin=[R - int(16 * k), R], duration=0.7, fps=30,
                                    options=dict(ramp='haze', seed=830 + int(k * 10), k=k, ground=None)),
                               _simple(_kill_setup, _kill_draw))
    for kind in F3FIX_KINDS:
        meta, create = _dissolve_entry(kind)
        E[f'f3-dis-{kind}'] = (meta, create)
    for mod in ELITE_LOOK:
        E[f'f3-elite-{mod}'] = (dict(size=[300, 260], origin=[150, 140], duration=0.7, fps=30,
                                     options=dict(ramp='haze', seed=890 + len(mod), mod=mod, ground=None)),
                                _simple(_elite_setup, _elite_draw))
    E['f3-pick'] = (dict(size=[40, 40], origin=[20, 20], duration=0.2, fps=60, options=dict(ramp='haze', seed=895, ground=None)),
                    _simple(_pick_setup, _pick_draw))
    E['f3-pick-done'] = (dict(size=[90, 110], origin=[45, 90], duration=0.4, fps=30, options=dict(ramp='haze', seed=896, ground=None)),
                         _simple(_pick_done_setup, _pick_done_draw))
    E['f3-crystal'] = (dict(size=[120, 170], origin=[60, 150], duration=0.9, fps=30, options=dict(ramp='haze', seed=897, ground=None)),
                       _simple(_crystal_setup, _crystal_draw))
    E['f3-gk-slam2'] = (dict(size=[440, 230], origin=[220, 200], duration=0.95, fps=30,
                             options=dict(ramp='ember', seed=817, ground=0)), _simple(_gk2_setup, _gk2_draw))
    for key, sc in LAND_STEPS.items():
        w, h = int(128 * sc) // 2 * 2, int(44 * sc) // 2 * 2
        E[f'f3-land-{key}'] = (dict(size=[w, h], origin=[w // 2, h - 6], duration=0.5, fps=30,
                                    options=dict(ramp='dust', seed=811, ground=0, sc=sc)),
                               _post(_simple(_land2_setup, _land2_draw), _break_edges))
    E['f3-dash-kick2'] = (dict(size=[180, 76], origin=[120, 68], duration=0.45, fps=30, options=dict(ramp='dust', seed=812, ground=0, sc=1.5)),
                          _post(_simple(_kick2_setup, _kick2_draw), _break_edges))
    E['f3-heal2'] = (dict(size=[124, 160], origin=[62, 140], duration=1.0, fps=30, options=dict(ramp='haze', seed=816, ground=None)),
                     _simple(_heal2_setup, _heal2_draw))
    E['f3-door-v'] = (dict(size=[110, 140], origin=[55, 120], duration=0.9, fps=30, options=dict(ramp='haze', seed=870, ground=0, v=True)),
                      _simple(_door_setup, _door_draw))
    E['f3-door-h'] = (dict(size=[150, 160], origin=[75, 50], duration=0.9, fps=30, options=dict(ramp='haze', seed=871, ground=None, v=False)),
                      _simple(_door_setup, _door_draw))
    E['f3-gain'] = (dict(size=[240, 200], origin=[120, 150], duration=0.8, fps=30, options=dict(ramp='haze', seed=880, ground=None)),
                    _simple(_gain_setup, _gain_draw))
    for key, (H, W) in WAVE_SIZES.items():
        E[f'f3-pillar-{key}'] = (dict(size=[W * 4 + 8, H + 40], origin=[W * 2 + 4, H + 28], duration=0.6, fps=30,
                                      options=dict(ramp='haze', seed=850 + H, h=H, w=W, ground=None)),
                                 _simple(_pillar_setup, _pillar_draw))
        E[f'f3-burst-in-{key}'] = (dict(size=[W * 4 + 120, H + 90], origin=[W * 2 + 60, H + 60], duration=0.55, fps=30,
                                        options=dict(ramp='haze', seed=860 + H, h=H, w=W, ground=0)),
                                   _simple(_burst_in_setup, _burst_in_draw))


# ----- 10. 마지막 타가 닿은 순간 (기준점 = 몸 가운데, 오른쪽으로 맞아 날아간다. 게임이 맞은 방향으로 뒤집는다) -----
#   몸 크기만 한 흰 덩이 한두 장 -> 몸 색(어두운 남보라)·헤이즈 색 조각이 맞은 쪽으로 부채처럼 튄다 -> 헤이즈 불티가 같은 쪽으로 긴 줄을 긋고
#   -> 몸 자리에서 청록 헤이즈가 새어 올라온다. 흰 것은 가운데 작게만 (주인공 타격 불꽃을 가리지 않게, 빛깔 있는 조각이 주인공).
def _kill_setup(ps, lights, rng, R, o):
    k_ = _K()
    k = o['k']
    hot, ink = _haze_hot(), _ink()
    ps.cool_pow = 0.8
    for _ in range(int(7 * k) + 3):                                # 흰 덩이 (몸 가운데)
        ps.spawn(k_['FLAME'], rng.range(-6, 6) * k, rng.range(-8, 8) * k, rng.range(-30, 90), rng.range(-50, 50),
                 rng.range(0.05, 0.1), rng.range(2.2, 3.6) * (0.7 + 0.3 * k), ramp=hot)
    for _ in range(int(14 * k) + 4):                               # 몸 조각 (맞은 쪽으로)
        a = rng.range(-0.9, 0.6)
        sp = rng.range(140, 360) * (0.8 + 0.2 * k)
        ps.spawn(k_['CHUNK'], rng.range(-6, 6) * k, rng.range(-10, 10) * k, math.cos(a) * sp, math.sin(a) * sp - 60,
                 rng.range(0.4, 0.7), rng.range(2.0, 3.4) * (0.8 + 0.25 * k), delay=rng.range(0.0, 0.03), ramp=ink[1:])
    for _ in range(int(10 * k) + 3):                               # 헤이즈 결정 조각 (돌며 날아감)
        a = rng.range(-1.0, 0.7)
        sp = rng.range(160, 380)
        ps.spawn(k_['SHARD'], rng.range(-4, 4) * k, rng.range(-8, 8) * k, math.cos(a) * sp, math.sin(a) * sp - 40,
                 rng.range(0.3, 0.55), rng.range(0.6, 1.2) * (0.8 + 0.2 * k), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4'))
    for _ in range(int(14 * k) + 4):                               # 헤이즈 불티 (맞은 쪽으로 긴 줄)
        a = rng.range(-0.7, 0.45)
        sp = rng.range(260, 620)
        ps.spawn(k_['SPARK'], 0, rng.range(-6, 6) * k, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.14, 0.32), 1.0,
                 ramp=_hex('#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    for _ in range(int(16 * k) + 4):                               # 새어 나오는 헤이즈 (몸 자리에서 오른다)
        ps.spawn(k_['FLAME'], rng.range(-12, 14) * k, rng.range(-12, 8) * k, rng.range(-10, 60), -rng.range(40, 110),
                 rng.range(0.4, 0.7), rng.range(2.2, 3.6) * (0.8 + 0.2 * k), delay=rng.range(0.02, 0.22), ramp=hot[2:7])
    for _ in range(int(10 * k) + 3):                               # 늦게까지 떠도는 헤이즈 불씨 (오르며 흔들린다)
        ps.spawn(k_['EMBER'], rng.range(-10, 20) * k, rng.range(-10, 6) * k, rng.range(10, 70), -rng.range(30, 80),
                 rng.range(0.45, 0.7), 1.0, delay=rng.range(0.05, 0.25), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4'))
    lights.add(0, 0, 22 + 16 * k, (168, 255, 244), 130, 0.12)
    lights.add(10 * k, -4, 34 + 20 * k, (46, 230, 214), 60, 0.4)


def _kill_draw(p, u, R, o, x):
    k = o['k']
    if u < 0.075:                                                  # 맞은 쪽으로 길게 찢긴 흰 심 (두 장)
        p.blob(2 * k, 0, 6 * k, WHITE, seed=0.6, rough=0.4)
        p.blob(12 * k, -2 * k, 3.5 * k, (230, 255, 251), seed=1.4, rough=0.45)


# ----- 10b. F3-fix2: 정예가 쓰러진 순간에 덧붙는 한 장 (기준점 = 몸 가운데) -----
#   일반 적과 나란히 놓으면 한 단계 큰 터짐만으로는 크기 차이가 읽히지 않았다(사진 F3fix2_elite).
#   그래서 정예의 수식어 색으로 '껍데기가 깨지는' 한 장을 더한다: 몸보다 넓게 퍼지는 끊긴 고리(색 덩이 + 빛),
#   강철은 무거운 철판 조각이 양쪽으로 튀어 떨어지고, 질주는 양옆으로 긴 빛줄이 찢겨 나간다. 노랑은 쓰지 않는다.
#   폭발 정예는 자기 예고 고리·폭발이 있으므로 덧붙이지 않는다.
ELITE_LOOK = {
    'tough': dict(c=(150, 180, 230), hot=('#ffffff', '#e4ecff', '#b8cdf0', '#7d92b8', '#4c5b78', '#2a3346'),
                  plate=('#151b27', '#2c374c', '#56678a', '#9fb2d4')),
    'swift': dict(c=(90, 235, 220), hot=('#ffffff', '#e0fffb', '#a0fff0', '#5aebdc', '#1fa89c', '#0d5a55'),
                  plate=('#0d3b3a', '#16706a', '#5aebdc', '#d0fff8')),
}


def _elite_setup(ps, lights, rng, R, o):
    k = _K()
    look = ELITE_LOOK[o['mod']]
    hot, plate = _hex(*look['hot']), _hex(*look['plate'])
    ps.cool_pow = 0.9
    for i in range(30):                                            # 끊긴 고리: 몸 바깥으로 퍼지는 수식어 색 덩이
        a = TAU * (i + rng.range(0, 0.6)) / 30
        sp = rng.range(240, 300)
        ps.spawn(k['FLAME'], math.cos(a) * 10, math.sin(a) * 10, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.18, 0.26),
                 rng.range(1.6, 2.4), ramp=hot[0:5])
    if o['mod'] == 'tough':
        for _ in range(10):                                        # 무거운 철판 (양쪽으로 튀어 올랐다 떨어진다)
            a = -math.pi / 2 + rng.pick((-1, 1)) * rng.range(0.35, 1.2)
            sp = rng.range(170, 290)
            ps.spawn(k['CHUNK'], rng.range(-8, 8), rng.range(-12, 8), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.55, 0.7),
                     rng.range(4.2, 5.8), delay=rng.range(0.0, 0.04), ramp=plate)
        for _ in range(18):                                        # 철 불티
            a = rng.range(0, TAU)
            sp = rng.range(260, 460)
            ps.spawn(k['SPARK'], 0, 0, math.cos(a) * sp, math.sin(a) * sp - 80, rng.range(0.16, 0.3), 1.0, ramp=hot[0:4][::-1])
    else:
        for _ in range(22):                                        # 양옆으로 찢겨 나가는 긴 빛줄 (질주)
            side = rng.pick((-1, 1))
            a = rng.range(-0.12, 0.12)
            sp = rng.range(760, 1150)
            ps.spawn(k['SPARK'], side * rng.range(0, 10), rng.range(-24, 18), side * math.cos(a) * sp, math.sin(a) * sp,
                     rng.range(0.18, 0.3), 1.0, delay=rng.range(0.0, 0.05), ramp=hot[0:4][::-1])
        for _ in range(12):                                        # 가벼운 결정 조각
            a = rng.range(0, TAU)
            sp = rng.range(180, 320)
            ps.spawn(k['SHARD'], 0, 0, math.cos(a) * sp, math.sin(a) * sp - 60, rng.range(0.35, 0.55), rng.range(1.0, 1.5), ramp=plate)
    for _ in range(10):                                            # 늦게 떠오르는 수식어 색 불씨
        ps.spawn(k['EMBER'], rng.range(-24, 24), rng.range(-20, 10), rng.range(-20, 20), -rng.range(30, 70), rng.range(0.4, 0.6), 1.0,
                 delay=rng.range(0.1, 0.25), ramp=hot[1:6][::-1])
    lights.add(0, 0, 60, look['c'], 90, 0.25)


def _elite_draw(p, u, R, o, x):
    c = ELITE_LOOK[o['mod']]['c']
    if u < 0.3:                                                    # 퍼지는 빛 고리 (색 덩이 고리를 받친다)
        g = _oe(u / 0.3)
        p.glow_ring(0, 0, 14 + 62 * g, 5, c, 120 * (1 - g))
    if u < 0.07:                                                   # 수식어 색 심 한 장 (흰 심 위)
        p.blob(0, 0, 9, c, seed=2.2, rough=0.5)
        p.blob(0, 0, 5, WHITE, seed=0.3, rough=0.4)


# ----- 11. 쓰러진 몸이 흩어진다: 그 적의 쓰러진 그림 픽셀로 굽는다 (기준점 = 발밑, 그림과 같은 자리) -----
#   흩어지는 앞줄이 머리(위)에서 발(아래)로 내려간다. 앞줄에 닿은 픽셀은 한 장 희게 달았다가 청록 헤이즈 알갱이가 되어 위로 말려 올라가며
#   (점점 빨라지고 좌우로 흔들림) 식어 사라진다. 일부는 재가 되어 아래로 떨어진다. 앞줄을 따라 청록 빛이 흐른다. (pixelfx disintegrate의 박자)
def _dissolve_entry(kind):
    import os
    import sys
    from PIL import Image
    import numpy as np
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, 'src'))
    import sprites
    nm, _ = sprites.resolve(f'enemy_{kind}_death', 3)
    n = sprites.FRAMES[nm][0]
    im = Image.open(os.path.join(root, 'assets', sprites.path(nm, n))).convert('RGBA')
    W, H = im.size
    dx, foot = sprites.place(nm, n, W, H, 1)
    pvx, pvy = W // 2 - dx, H - foot                               # 화면 px, 그림 왼쪽 위 기준 (발밑)
    a = np.array(im)[::2, ::2]                                     # 도트 2px -> 1칸
    m = a[:, :, 3] > 128
    ys, xs = np.nonzero(m)
    cols = a[ys, xs, :3].astype(int)
    # 게임은 시체 밑에 테두리를 깐다 (sprites.draw_outline: 테두리를 가진 v6 그림은 밝은 선 1칸, 아니면 검은 테두리 1칸).
    # 흩어지기 시작할 때 윤곽이 갑자기 사라지지 않게 같이 굽는다
    edge = sprites.RIM_COLOR if nm in getattr(sprites, 'OWN_OUTLINE', ()) else sprites.OUTLINE_COLOR
    if True:
        mp = np.pad(m, 1)
        ring = (mp[:-2, 1:-1] | mp[2:, 1:-1] | mp[1:-1, :-2] | mp[1:-1, 2:]) & ~m
        oy, ox = np.nonzero(ring)
        ys, xs = np.concatenate([ys, oy]), np.concatenate([xs, ox])
        cols = np.concatenate([cols, np.tile(np.array(edge[:3]), (len(oy), 1))])
    lx, ly = xs - pvx // 2, ys - pvy // 2                          # 발밑 기준 논리 좌표 (y 아래)
    x0, x1, y0, y1 = lx.min(), lx.max(), ly.min(), ly.max()
    ml, mr, mt, mb = 18, 34, 76, 6
    size = [int(x1 - x0 + 1 + ml + mr), int(y1 - y0 + 1 + mt + mb)]
    origin = [int(-x0 + ml), int(-y0 + mt)]
    pix = dict(x=lx.astype(float), y=ly.astype(float), c=cols, top=float(y0), bot=float(y1))
    meta = dict(size=size, origin=origin, duration=1.0, fps=30, options=dict(ramp='haze', seed=840 + len(kind), kind=kind))

    def create(o):
        return _Dissolve(pix, o['seed'])
    return meta, create


class _Dissolve:
    SWEEP = 0.42                                                   # 앞줄이 머리에서 발까지 내려가는 시간

    def __init__(self, pix, seed):
        import numpy as np
        rs = np.random.RandomState(seed)
        self.np = np
        self.x0, self.y0, self.c = pix['x'], pix['y'], pix['c']
        n = len(self.x0)
        span = max(1.0, pix['bot'] - pix['top'])
        self.t0 = 0.04 + self.SWEEP * (self.y0 - pix['top']) / span + rs.uniform(-0.05, 0.05, n)   # 들쭉날쭉한 앞줄
        self.life = rs.uniform(0.35, 0.62, n)
        self.v0 = rs.uniform(10, 40, n)
        self.acc = rs.uniform(150, 290, n)
        self.wind = rs.uniform(-12, 34, n)
        self.amp = rs.uniform(2, 7, n)
        self.freq = rs.uniform(7, 13, n)
        self.ph = rs.uniform(0, 6.3, n)
        self.ash = rs.uniform(0, 1, n) < 0.1                       # 재: 아래로 떨어진다
        self.flash = rs.uniform(0, 1, n) < 0.35                    # 앞줄에서 희게 다는 것 (전부 달면 흰 띠가 된다)
        self.keep = rs.uniform(0, 1, n) < 0.72                     # 알갱이가 되어 보이는 것 (나머지는 바로 사라짐: 너무 빽빽하지 않게)
        self.t = 0.0
        self.top, self.bot = pix['top'], pix['bot']
        self.ramp = np.array([(255, 255, 255), (168, 255, 244), (46, 230, 214), (20, 176, 176), (14, 127, 147), (11, 63, 82)])

    def update(self, dt):
        self.t += dt

    def draw(self, p):
        np = self.np
        t = self.t
        body = t < self.t0
        hot = (t >= self.t0) & (t < self.t0 + 0.035) & self.flash
        age = t - self.t0
        fly = (age >= 0.035) & (age < self.life) & self.keep
        # 남은 몸
        self._put(p, self.x0[body], self.y0[body], self.c[body])
        # 앞줄: 흰 한 장
        self._put(p, self.x0[hot], self.y0[hot], np.full((hot.sum(), 3), 255))
        # 날아가는 알갱이
        g = age[fly] - 0.035
        up = np.where(self.ash[fly], -1.0, 1.0)
        yy = self.y0[fly] - up * (self.v0[fly] * g + 0.5 * self.acc[fly] * g * g) * np.where(self.ash[fly], 0.35, 1.0)
        xx = self.x0[fly] + self.wind[fly] * g + self.amp[fly] * np.sin(self.freq[fly] * g + self.ph[fly]) * np.minimum(1, g * 6)
        u = g / (self.life[fly] - 0.035)
        idx = np.minimum(len(self.ramp) - 1, 1 + (u * (len(self.ramp) - 1)).astype(int))
        cols = self.ramp[idx]
        ashc = np.array([(70, 60, 90)])
        cols = np.where(self.ash[fly][:, None], ashc, cols)
        self._put(p, xx, yy, cols)
        # 앞줄을 따라 흐르는 빛
        f = (t - 0.04) / self.SWEEP
        if 0 <= f <= 1.05:
            fy = self.top + f * (self.bot - self.top)
            row = self.x0[np.abs(self.y0 - fy) < 1.5]
            if len(row):
                for gx in np.linspace(row.min(), row.max(), max(2, int((row.max() - row.min()) / 14) + 1)):
                    p.glow(gx, fy, 12, (46, 230, 214), 55)
        if 0.04 < t < 0.6:
            for gx, gy in zip(xx[::18], yy[::18]):
                p.glow(gx, gy, 4, (46, 230, 214), 18)

    def _put(self, p, xs, ys, cols):
        np = self.np
        if len(xs) == 0:
            return
        c = np.floor(xs + p.ox).astype(int)
        r = np.floor(ys + p.oy).astype(int)
        ok = (c >= 0) & (c < p.w) & (r >= 0) & (r < p.h)
        p.rgb[r[ok], c[ok]] = np.asarray(cols)[ok]
        p.on[r[ok], c[ok]] = True


# ----- 12. 물결 예고: 다음 적이 설 자리에 그 적 키만 한 헤이즈 기둥이 아래에서부터 찬다 (기준점 = 발밑, 0.6초) -----
#   바닥에 적 너비만 한 표식(붉은 기 도는 헤이즈 조각이 납작하게 깜박이며 모인다) -> 기둥이 발에서 머리 높이까지 차오른다
#   (덩이를 쌓아 테두리가 울퉁불퉁, 꼭대기가 가장 밝다, 옆으로 혀가 날름) -> 끝 무렵 기둥 심이 하얘진다. 노랑은 쓰지 않는다 (노랑은 적 공격 예고).
WAVE_SIZES = {'s': (22, 18), 'm': (54, 22), 'l': (66, 26)}      # (기둥 높이, 바닥 표식 반너비) 논리 px


def _pillar_setup(ps, lights, rng, R, o):
    k = _K()
    H, W = o['h'], o['w']
    hot = _haze_hot()
    ps.cool_pow = 0.9
    for i in range(int(W * 0.9)):                                  # 바닥 표식으로 기어 모이는 조각 (납작, 붉은 기)
        a = TAU * (i + rng.range(0, 0.9)) / int(W * 0.9)
        r = rng.range(W * 1.1, W * 1.6)
        x0, y0 = math.cos(a) * r, math.sin(a) * r * 0.16 - 1
        t = rng.range(0.25, 0.45)
        ps.spawn(k['FLAME'], x0, y0, -x0 / t * 0.55, -y0 / t * 0.55, t, rng.range(1.0, 1.7), delay=rng.range(0.0, 0.15),
                 ramp=_hex('#ffd8d8', '#ff8a8a', '#e0485a', '#2ee6d6', '#0e7f93', '#0b3f52') if i % 3 == 0 else hot[2:7])
    for _ in range(int(H * 0.9)):                                  # 기둥을 타고 오르는 불씨
        ps.spawn(k['EMBER'], rng.range(-W * 0.4, W * 0.4), -rng.range(0, H * 0.4), rng.range(-14, 14), -rng.range(60, 160),
                 rng.range(0.3, 0.55), 1.0, delay=rng.range(0.0, 0.45), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    lights.add(0, -H * 0.5, H * 0.6 + 14, (46, 230, 214), 55, 0.6)


def _pillar_draw(p, u, R, o, x):
    import random as _r
    H, W = o['h'], o['w']
    T = 0.6
    f = _oe(min(1.0, u / (T * 0.8)))                               # 찬 높이 (빨리 오르다 머리에서 멎는다)
    top = H * f
    rr = _r.Random(int(u * 30) * 7919 + o['seed'])                 # 프레임마다 다른 일렁임 (구운 시트라 그대로 남는다)
    cw = max(4.0, W * 0.34)                                        # 기둥 반너비
    # 바닥 표식: 납작한 고리 모양으로 놓인 덩이들 (고른 원이 되지 않게 흩는다)
    n = int(W * 0.7)
    for i in range(n):
        a = TAU * (i + rr.uniform(0, 0.6)) / n
        r = W * (0.9 + rr.uniform(-0.12, 0.12))
        c = (224, 72, 90) if i % 4 == 0 else (46, 230, 214) if i % 2 else (14, 127, 147)
        p.blob(math.cos(a) * r, math.sin(a) * r * 0.18 - 1, 1.1 + rr.uniform(0, 0.8), c, seed=rr.uniform(0, 9), rough=0.5)
    p.glow_ring(0, -1, W * 0.9, 3, (46, 230, 214), 40 + 40 * f, sy=0.18)
    # 기둥: 아래에서 위로 덩이를 쌓는다 (어두운 바깥 -> 밝은 심). 바깥 덩이는 듬성듬성 (속이 비치는 아지랑이)
    g = min(1.0, max(0.0, (u - T * 0.6) / (T * 0.35)))             # 끝 무렵 심이 밝아지는 정도
    y = 0.0
    while y < top:
        w = cw * (0.7 + 0.45 * rr.random())
        xo = rr.uniform(-2.0, 2.0) + math.sin(y * 0.35 + u * 14) * 1.2
        if rr.random() < 0.75:
            p.blob(xo, -y, w, (11, 63, 82), seed=rr.uniform(0, 9), rough=0.65)
        p.blob(xo * 0.6, -y, w * 0.62, (14, 127, 147), seed=rr.uniform(0, 9), rough=0.6)
        p.blob(xo * 0.3, -y, w * (0.3 + 0.2 * g), (46, 230, 214) if g < 0.5 else (168, 255, 244), seed=rr.uniform(0, 9), rough=0.5)
        if rr.random() < 0.22:                                     # 옆으로 날름이는 혀
            sd = rr.choice((-1, 1))
            p.blob(sd * (w + 1.5), -y - 2, 1.0 + rr.random() * 1.4, (14, 127, 147), seed=rr.uniform(0, 9), rough=0.7)
        y += 2.4 + rr.random() * 1.6
    # 꼭대기: 차오르는 머리가 가장 밝다 (불꽃처럼 일렁, 별 모양이 되지 않게 작고 거칠게)
    for i in range(3):
        p.blob(rr.uniform(-cw * 0.4, cw * 0.4), -top - rr.uniform(0, 3), cw * 0.32, (168, 255, 244), seed=rr.uniform(0, 9), rough=0.7)
    p.blob(0, -top + 1, cw * 0.2, WHITE, seed=rr.uniform(0, 9), rough=0.6)
    p.glow_line(0, 0, 0, -top, cw + 6, (46, 230, 214), 40 + 40 * g)
    p.glow(0, -top, cw + 8, (168, 255, 244), 55)


# ----- 13. 물결 등장: 기둥 자리에서 적이 나타난다 (기준점 = 발밑, 0.55초) -----
#   몸 크기 흰 기둥 한 장 -> 몸 조각·헤이즈 조각이 바깥으로 터진다 -> 바닥 먼지가 양옆으로 -> 헤이즈 연기가 몸 둘레로 부풀며 흩어진다.
def _burst_in_setup(ps, lights, rng, R, o):
    k = _K()
    H, W = o['h'], o['w']
    s = H / 54
    hot = _haze_hot()
    smoke = _hex('#a8d8dc', '#78aab4', '#5a8a96', '#43707e', '#335a68', '#26485a', '#1c3848')
    dust = _cool_dust()
    ink = _ink()
    ps.cool_pow = 0.8
    for _ in range(int(18 * s) + 6):                               # 바깥으로 터지는 몸 조각
        a = rng.range(0, TAU)
        sp = rng.range(120, 300) * (0.7 + 0.3 * s)
        ps.spawn(k['CHUNK'], rng.range(-W * 0.3, W * 0.3), -rng.range(H * 0.15, H * 0.85), math.cos(a) * sp, math.sin(a) * sp * 0.8 - 70,
                 rng.range(0.35, 0.55), rng.range(1.8, 3.0), ramp=ink[1:])
    for _ in range(int(14 * s) + 4):
        a = rng.range(0, TAU)
        sp = rng.range(150, 340)
        ps.spawn(k['SHARD'], rng.range(-W * 0.3, W * 0.3), -rng.range(H * 0.15, H * 0.85), math.cos(a) * sp, math.sin(a) * sp * 0.8 - 40,
                 rng.range(0.3, 0.5), rng.range(0.7, 1.2), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4'))
    for i in range(int(16 * s) + 6):                               # 몸 둘레로 부푸는 헤이즈 연기
        a = rng.range(0, TAU)
        sp = rng.range(20, 150)
        ps.spawn(k['FLAME'], rng.range(-W * 0.3, W * 0.3), -rng.range(H * 0.1, H * 0.8), math.cos(a) * sp, math.sin(a) * sp * 0.7 - 25,
                 rng.range(0.28, 0.5), rng.range(2.4, 4.2) * (0.75 + 0.25 * s), delay=rng.range(0.02, 0.08), ramp=smoke)
    for side in (-1, 1):                                           # 바닥 먼지
        for _ in range(int(5 * s) + 3):
            ps.spawn(k['FLAME'], side * rng.range(2, W * 0.6), -rng.range(0.5, 3), side * rng.range(90, 260), -rng.range(10, 50),
                     rng.range(0.26, 0.42), rng.range(2.0, 3.2), delay=rng.range(0.0, 0.04), ramp=dust[1:6])
        ps.burst(k['MOTE'], side * W * 0.4, -2, int(5 * s) + 2, (80, 220), (0.15, 0.3), spread=0.5, aim=0 if side > 0 else math.pi, up=40)
    for _ in range(int(14 * s) + 4):
        ps.spawn(k['EMBER'], rng.range(-W * 0.5, W * 0.5), -rng.range(4, H), rng.range(-40, 40), -rng.range(40, 120), rng.range(0.3, 0.55),
                 1.0, delay=rng.range(0.0, 0.12), ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4', '#ffffff'))
    lights.add(0, -H * 0.5, H * 0.6 + 20, (168, 255, 244), 120, 0.14)


def _burst_in_draw(p, u, R, o, x):
    H, W = o['h'], o['w']
    if u < 0.045:                                                  # 흰 한 장: 몸 크기의 기둥
        cw = max(4.0, W * 0.5)
        y = 0.0
        i = 0
        while y < H:
            p.blob(0, -y, cw * (1 - 0.25 * y / H), WHITE, seed=i * 1.7, rough=0.45)
            y += 4
            i += 1
        p.glow_line(0, 0, 0, -H, cw + 10, (168, 255, 244), 110)


# ----- 14. 문지기 방패 내려찍기 (큰 판, 기준점 = 닿은 바닥) -----
#   F3 판(흰 가시·흰 덩이·흙먼지) 위에, 문지기 몸(주인공 두 배)에 맞춘 것을 더한다:
#   바닥을 따라 양옆으로 달리는 흙먼지 벽(키 20~30px, 앞머리가 가장 진하다) + 그 앞에서 낮게 통통 튀는 돌 조각
#   + 닿은 자리의 바닥 갈라짐(어두운 금이 갈래로 뻗었다가 천천히 옅어진다) + 높이 솟았다 떨어지는 굵은 파편 + 늦게 퍼지는 큰 먼지.
def _gk2_setup(ps, lights, rng, R, o):
    k = _K()
    extra = _gk_setup(ps, lights, rng, R, o)
    import fx_e3
    dusty = fx_e3._dusty()
    stone = _stone()
    for side in (-1, 1):
        for i in range(26):                                        # 달리는 흙먼지 벽: 늦게 날수록 멀리서 일어난다 (벽이 바닥을 따라 간다)
            d = rng.range(0.0, 0.2)
            x0 = side * (10 + 600 * d)
            ps.spawn(k['FLAME'], x0, -rng.range(1, 6), side * rng.range(60, 160), -rng.range(20, 90), rng.range(0.3, 0.5),
                     rng.range(3.0, 5.2) * (1.15 - d * 1.6), delay=d, ramp=dusty[1:])
        for _ in range(10):                                        # 낮게 튀는 돌 (바닥에 닿으면 한 번 더 튄다)
            ps.spawn(k['CHUNK'], side * rng.range(8, 30), -rng.range(2, 6), side * rng.range(160, 420), -rng.range(60, 160),
                     rng.range(0.45, 0.75), rng.range(1.6, 2.8), delay=rng.range(0.0, 0.08), ramp=stone)
        ps.burst(k['MOTE'], side * 14, -2, 10, (200, 480), (0.2, 0.4), spread=0.25, aim=0 if side > 0 else math.pi, up=30)
    for _ in range(9):                                             # 높이 솟는 굵은 파편
        a = -math.pi / 2 + rng.range(-0.7, 0.7)
        sp = rng.range(260, 440)
        ps.spawn(k['CHUNK'], rng.range(-14, 14), -rng.range(2, 8), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.6, 0.85),
                 rng.range(2.8, 4.2), ramp=stone)
    for _ in range(8):                                             # 늦게 퍼지는 큰 먼지 (양옆으로 낮게)
        side = rng.pick((-1, 1))
        ps.spawn(k['FLAME'], side * rng.range(20, 90), -rng.range(6, 18), side * rng.range(20, 60), -rng.range(15, 40),
                 rng.range(0.55, 0.8), rng.range(5.5, 8.0), delay=rng.range(0.15, 0.3), ramp=dusty[4:])
    cracks = []                                                    # 바닥 금: 닿은 자리에서 양옆·아래로 갈래
    for side in (-1, 1):
        for b in range(3):
            pts = [(side * rng.range(2, 6), 0.0)]
            x, y = pts[0]
            ln = rng.range(30, 70) * (1.0 if b == 0 else 0.6)
            while abs(x) < ln:
                x += side * rng.range(4, 9)
                y = max(0.0, min(16.0, y + rng.range(-2, 3.5) + (1.2 if b else 0.3)))
                pts.append((x, y))
            cracks.append(pts)
    extra = dict(extra or {}, cracks=cracks)
    lights.add(0, -6, 90, (255, 230, 190), 120, 0.18)
    return extra


def _gk2_draw(p, u, R, o, x):
    for pts in x['cracks']:                                        # 금: 빨리 뻗었다가 천천히 옅어진다 (밝은 가장자리 한 줄)
        grow = min(1.0, u / 0.08)
        n = max(2, int(len(pts) * grow))
        fade = max(0.0, 1.0 - max(0.0, u - 0.35) / 0.45)
        if fade <= 0:
            continue
        c_in = (int(20 + 60 * (1 - fade)), int(18 + 60 * (1 - fade)), int(26 + 70 * (1 - fade)))
        for (x0, y0), (x1, y1) in zip(pts[:n - 1], pts[1:n]):
            if u < 0.12:
                p.line(x0, y0 - 1, x1, y1 - 1, (255, 236, 200), 1)
            p.line(x0, y0, x1, y1, c_in, 2 if abs(x0) < 20 else 1)
    _gk_draw(p, u, R, o, x)


# ----- 15. 착지·대시 먼지 F3-fix: 1.5배, 첫 장을 더 밝게, 높이 떨어질수록 한 단계씩 크게, 덩이 가장자리를 깨서 낱알을 섞는다 -----
#   솜뭉치처럼 보이던 까닭: 둥근 덩이의 매끈한 테두리. 다 그린 뒤 테두리 픽셀 일부를 지우고 그중 몇을 바깥으로 한두 칸 흩뿌린다.
LAND_STEPS = {'1': 1.5, '2': 1.9, '3': 2.35}                     # 1 = 보통(살짝 뛰어도), 2 = 높이, 3 = 아주 높이 (F3 대비 배율)


def _post(create, post):
    def wrapped(o):
        inner = create(o)
        st = dict(t=0.0)

        class F:
            def update(self, dt):
                st['t'] += dt
                inner.update(dt)

            def draw(self, p):
                inner.draw(p)
                post(p, st['t'], o)
        return F()
    return wrapped


def _break_edges(p, t, o):
    import numpy as np
    on = p.on
    if not on.any():
        return
    rs = np.random.RandomState(int(t * 30 + 0.5) * 131 + o['seed'])
    inner = on.copy()
    inner[1:, :] &= on[:-1, :]
    inner[:-1, :] &= on[1:, :]
    inner[:, 1:] &= on[:, :-1]
    inner[:, :-1] &= on[:, 1:]
    edge = on & ~inner
    ys, xs = np.nonzero(edge)
    if len(ys) == 0:
        return
    kill = rs.uniform(0, 1, len(ys)) < o.get('erode', 0.45)
    ky, kx = ys[kill], xs[kill]
    cols = p.rgb[ky, kx].copy()
    on[ky, kx] = False
    fly = rs.uniform(0, 1, len(ky)) < 0.35                         # 지운 것 일부를 바깥으로 한두 칸 (낱알)
    if fly.any():
        cy, cx = np.nonzero(on)
        my, mx = (cy.mean(), cx.mean()) if len(cy) else (ky.mean(), kx.mean())
        dy, dx = ky[fly] - my, kx[fly] - mx
        n = np.maximum(1e-3, np.hypot(dx, dy))
        step = rs.randint(1, 4, fly.sum())
        ny = np.clip(np.round(ky[fly] + dy / n * step).astype(int), 0, p.h - 1)
        nx = np.clip(np.round(kx[fly] + dx / n * step).astype(int), 0, p.w - 1)
        free = ~on[ny, nx]
        on[ny[free], nx[free]] = True
        p.rgb[ny[free], nx[free]] = cols[fly][free]


def _land2_setup(ps, lights, rng, R, o):
    k = _K()
    s = o['sc']
    dust, pale = _cool_dust(), _pale()
    ps.cool_pow = 1.3
    for side in (-1, 1):
        for _ in range(int(3 * s)):
            ps.spawn(k['FLAME'], side * rng.range(1, 6) * s, -rng.range(0.5, 2), side * rng.range(150, 330) * s, -rng.range(0, 25) * s,
                     rng.range(0.07, 0.12), rng.range(1.4, 2.2) * s ** 0.7, ramp=pale)
        for _ in range(int(rng.range(13, 16) * s)):
            sp = rng.range(0.25, 1.0)
            ps.spawn(k['FLAME'], side * rng.range(2, 10) * s, -rng.range(0.5, 4), side * 290 * sp * s, -rng.range(15, 80) * (1.1 - sp) * s,
                     rng.range(0.3, 0.5), rng.range(2.2, 3.8) * s ** 0.7, delay=rng.range(0.0, 0.05), ramp=dust[1:6])
        for _ in range(int(3 * s)):
            ps.spawn(k['FLAME'], side * rng.range(4, 14) * s, -rng.range(2, 6), side * rng.range(25, 80) * s, -rng.range(20, 50) * s,
                     rng.range(0.34, 0.5), rng.range(3.4, 4.8) * s ** 0.7, delay=rng.range(0.04, 0.1), ramp=dust[2:7])
        for _ in range(1 + int(rng.range(0, 2.2) * s)):
            a = -math.pi / 2 + side * rng.range(0.5, 1.1)
            sp = rng.range(110, 200) * s ** 0.8
            ps.spawn(k['CHUNK'], side * rng.range(2, 8), -1, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.34, 0.5), 1.0 + 0.3 * (s - 1.5),
                     ramp=_stone()[1:])
        ps.burst(k['MOTE'], side * 5, -2, int(6 * s), (70 * s, 220 * s), (0.14, 0.3), spread=0.7, aim=0 if side > 0 else math.pi, up=40,
                 ramp=dust[:4])
    lights.add(0, -2, 26 * s, (210, 225, 240), 75, 0.14)


def _land2_draw(p, u, R, o, x):
    s = o['sc']
    if u < 0.075:                                                  # 닿는 순간: 두꺼운 흰 줄 + 발밑 흰 덩이 (두 장)
        w = (6 + 20 * _oe(u / 0.06)) * s
        p.line(-w, 0, w, 0, (190, 204, 220), 2)
        p.line(-w * 0.6, -1, w * 0.6, -1, WHITE, 2)
        p.blob(0, -2, 3.5 * s * (1.0 if u < 0.04 else 0.7), WHITE, seed=0.7, rough=0.45)


def _kick2_setup(ps, lights, rng, R, o):
    k = _K()
    s = o['sc']
    dust, pale = _cool_dust(), _pale()
    ps.cool_pow = 1.3
    for _ in range(5):
        ps.spawn(k['FLAME'], -rng.range(0, 6), -rng.range(0.5, 3), -rng.range(150, 300) * s, -rng.range(10, 60) * s, rng.range(0.07, 0.11),
                 rng.range(1.5, 2.3) * s ** 0.7, ramp=pale)
    for i in range(int(17 * s)):
        a = math.pi + 0.05 + 0.55 * (i + rng.range(0, 1)) / int(17 * s)
        sp = rng.range(120, 360) * s
        ps.spawn(k['FLAME'], -rng.range(0, 8), -rng.range(0.5, 3), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.24, 0.44),
                 rng.range(2.0, 3.4) * s ** 0.7, delay=rng.range(0.0, 0.05), ramp=dust[1:6])
    for _ in range(5):
        ps.spawn(k['FLAME'], -rng.range(8, 16) * s, -rng.range(3, 6), -rng.range(20, 60) * s, -rng.range(20, 40), rng.range(0.3, 0.44),
                 rng.range(3.0, 4.2) * s ** 0.7, delay=rng.range(0.04, 0.09), ramp=dust[2:7])
    for _ in range(4):
        a = math.pi + rng.range(0.35, 0.9)
        sp = rng.range(140, 260) * s ** 0.8
        ps.spawn(k['CHUNK'], -rng.range(0, 6), -1, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.3, 0.46), 1.0, ramp=_stone()[1:])
    ps.burst(k['MOTE'], -4, -2, 10, (80 * s, 260 * s), (0.12, 0.28), spread=0.6, aim=math.pi + 0.25, up=30, ramp=dust[:5])
    lights.add(-4, -2, 18 * s, (210, 225, 240), 50, 0.1)


def _kick2_draw(p, u, R, o, x):
    s = o['sc']
    if u < 0.07:
        w = (4 + 14 * _oe(u / 0.05)) * s
        p.line(-w, 0, 2, 0, (190, 204, 220), 2)
        p.line(-w * 0.55, -1, 1, -1, WHITE, 2)
        p.blob(-2, -2, 3.0 * s * (1.0 if u < 0.04 else 0.7), WHITE, seed=1.9, rough=0.45)


# ----- 16. 회복 F3-fix: 각성 기운(청록, 몸에 붙은 불길)에 묻히지 않게 몸 바깥에서 읽히도록 (기준점 = 발밑) -----
#   발밑을 도는 고리: 밝은 머리가 납작한 타원을 두 바퀴 돌며 꼬리를 끌고, 머리가 지난 자리에서 굵은 알갱이가 솟는다
#   -> 몸 바깥(기운보다 넓은 자리)으로 굵은 초록 알갱이가 오른다 -> 더하기 표시는 몸 바깥 높이에서 떠오른다.
#   색은 각성 청록과 갈리는 연두·초록 (노랑은 쓰지 않는다).
def _lime():
    return _hex('#ffffff', '#eaffdc', '#b8ff9a', '#7cf06a', '#3cc45a', '#1f8a3c', '#125a28', '#0a3518')


HEAL_RX, HEAL_RY, HEAL_TURNS = 32, 8, 2.0


def _heal_ang(t, T):
    """고리 머리의 각도: 고른 빠르기로 돌다가 끝에서 조금 늦춘다 (한쪽에 멎어 일자로 보이지 않게)."""
    f = min(1.0, t / T)
    return TAU * HEAL_TURNS * (f - 0.15 * f * f) / 0.85 + 0.3


def _heal2_setup(ps, lights, rng, R, o):
    k = _K()
    L = _lime()
    ps.cool_pow = 1.1
    T = 0.75
    for i in range(46):                                            # 고리 머리가 지나는 자리에서 솟는 알갱이
        t = T * i / 46
        a = _heal_ang(t, T)
        x0, y0 = math.cos(a) * HEAL_RX, math.sin(a) * HEAL_RY - 2
        ps.spawn(k['FLAME'], x0, y0, rng.range(-8, 8), -rng.range(50, 130), rng.range(0.3, 0.55), rng.range(1.2, 2.0),
                 delay=t, ramp=L[1:7])
    for side in (-1, 1):                                           # 몸 바깥으로 오르는 굵은 알갱이
        for _ in range(12):
            ps.spawn(k['FLAME'], side * rng.range(20, 34), -rng.range(0, 30), side * rng.range(0, 14), -rng.range(80, 170),
                     rng.range(0.4, 0.7), rng.range(1.3, 2.2), delay=rng.range(0.05, 0.55), ramp=L[1:7])
    for _ in range(30):
        x0 = rng.pick((-1, 1)) * rng.range(18, 38)
        ps.spawn(k['EMBER'], x0, -rng.range(0, 40), rng.range(-14, 14), -rng.range(60, 150), rng.range(0.5, 0.85), 1.0,
                 delay=rng.range(0.0, 0.6), ramp=[L[5], L[4], L[3], L[2], WHITE])
    lights.add(0, -2, 44, (124, 240, 120), 90, 0.5)
    lights.add(0, -40, 50, (100, 220, 110), 45, 0.9)


HEAL_PLUS = ((-36, -40, 0.1), (34, -58, 0.24), (-30, -78, 0.38), (38, -88, 0.5))


def _heal2_draw(p, u, R, o, x):
    L = _lime()
    T = 0.75
    if u < T + 0.2:                                                # 도는 고리 (머리 + 꼬리)
        fade = 1.0 if u < T else max(0.0, 1 - (u - T) / 0.2)
        head = _heal_ang(u, T)
        n = 22
        for i in range(n):
            a = head - i * 0.14
            f = 1 - i / n
            r = (2.2 * f + 0.6) * fade
            if r < 0.5:
                continue
            c = WHITE if i < 2 else L[2] if i < 7 else L[3] if i < 14 else L[4]
            p.blob(math.cos(a) * HEAL_RX, math.sin(a) * HEAL_RY - 2, r, c, seed=i * 1.3 + u, rough=0.5)
        p.glow(math.cos(head) * HEAL_RX, math.sin(head) * HEAL_RY - 2, 10, (184, 255, 154), 70 * fade)
        p.glow_ring(0, -2, HEAL_RX, 3, (124, 240, 106), 35 * fade, sy=HEAL_RY / HEAL_RX)
    for px0, py0, t0 in HEAL_PLUS:                                 # 몸 바깥 높이의 더하기
        t = (u - t0) / 0.5
        if t < 0 or t > 1:
            continue
        y = py0 - 22 * _oe(t)
        c = WHITE if t < 0.25 else L[2] if t < 0.65 else L[3]
        arm = 4 if t < 0.6 else 3
        if t > 0.85 and int(u * 30) % 2:
            continue
        p.line(px0 - arm, y, px0 + arm, y, L[5], 4)                # 어두운 테두리 (밝은 방·기운 위에서도 읽히게)
        p.line(px0, y - arm, px0, y + arm, L[5], 4)
        p.line(px0 - arm, y, px0 + arm, y, c, 2)
        p.line(px0, y - arm, px0, y + arm, c, 2)
        p.glow(px0, y, 7, (124, 240, 106), 50 * (1 - t))


# ----- 17. 방을 깨면 잠긴 문의 붉은 쇠창살이 부서진다 (예전: 그림만 바뀌었다) -----
#   v = 옆문(1칸 x 3칸, 기준점 = 문 아래 가운데), h = 위·아래 문(3칸 x 1칸, 기준점 = 문 칸 아래 가운데).
#   창살 자리에 붉은 흰 빛 한 장 -> 창살이 쇳조각으로 끊겨 떨어지며 바닥에서 튄다(붉게 달았다 식는다) -> 붉은 불티 몇 개
#   -> 문틀에서 흙먼지가 떨어진다 -> 문 너머 청록 빛 알갱이가 새어 든다.
def _bars():
    return _hex('#141016', '#2a2026', '#44303a', '#6a3a46', '#a04a58')       # 쇳조각: 어두운 쇠에 붉은 기 (분홍 종이 조각처럼 보이지 않게)


def _door_setup(ps, lights, rng, R, o):
    k = _K()
    v = o['v']
    dust = _cool_dust()
    bar = _bars()
    ps.cool_pow = 1.0
    xs = (-9, 0, 9) if v else tuple(range(-40, 41, 10))           # 창살 줄 (옆문은 세로 셋, 위아래 문은 가로로 촘촘히)
    for bx in xs:
        n = 7 if v else 2
        for j in range(n):
            y0 = -(j + 0.5) * (90 / n) if v else -rng.range(4, 26)
            ps.spawn(k['CHUNK'], bx + rng.range(-2, 2), y0, rng.range(-50, 50), rng.range(-90, 10), rng.range(0.6, 0.9),
                     rng.range(2.6, 3.8), delay=rng.range(0.0, 0.06), ramp=bar)
    for bx in xs:                                                  # 끊기는 순간 창살 자리의 붉은 흰 덩이 (불덩이라 테두리가 울퉁불퉁)
        for j in range(5 if v else 2):
            y0 = -(j + 0.5) * 18 if v else -rng.range(6, 24)
            ps.spawn(k['FLAME'], bx + rng.range(-1, 1), y0, rng.range(-20, 20), rng.range(-20, 20), rng.range(0.06, 0.1),
                     rng.range(1.6, 2.4), ramp=_hex('#ffffff', '#ffe0e4', '#ffb0b8', '#e05060', '#6a2030'))
    for _ in range(14):                                            # 붉은 불티
        a = rng.range(0, TAU)
        sp = rng.range(120, 300)
        ps.spawn(k['SPARK'], rng.range(-10, 10) if v else rng.range(-40, 40), -rng.range(10, 80) if v else -rng.range(4, 26),
                 math.cos(a) * sp, math.sin(a) * sp, rng.range(0.12, 0.24), 1.0, ramp=_hex('#6a2030', '#e05060', '#ffc0c8', '#ffffff'))
    for _ in range(12):                                            # 문틀에서 부스러지는 돌가루 (떨어진다)
        ps.spawn(k['MOTE'], rng.range(-14, 14) if v else rng.range(-45, 45), -rng.range(60, 92) if v else -rng.range(20, 32),
                 rng.range(-30, 30), rng.range(0, 60), rng.range(0.4, 0.7), 1.0, delay=rng.range(0.0, 0.2), ramp=dust[1:5])
    if v:
        for side in (-1, 1):                                       # 조각이 떨어진 바닥에서 이는 먼지
            for _ in range(4):
                ps.spawn(k['FLAME'], side * rng.range(2, 12), -rng.range(1, 3), side * rng.range(40, 120), -rng.range(5, 30),
                         rng.range(0.3, 0.45), rng.range(2.0, 3.0), delay=rng.range(0.18, 0.3), ramp=dust[1:6])
    for _ in range(16):                                            # 문 너머 청록 빛 알갱이 (새어 든다)
        ps.spawn(k['EMBER'], rng.range(-10, 10) if v else rng.range(-40, 40), -rng.range(5, 85) if v else -rng.range(2, 28),
                 rng.range(-40, 40), -rng.range(10, 60), rng.range(0.5, 0.9), 1.0, delay=rng.range(0.08, 0.4),
                 ramp=_hex('#0b3f52', '#0e7f93', '#2ee6d6', '#a8fff4'))
    lights.add(0, -45 if v else -15, 40, (255, 140, 150), 90, 0.16)
    lights.add(0, -45 if v else -15, 46, (46, 230, 214), 45, 0.8)


def _door_draw(p, u, R, o, x):
    v = o['v']
    if u < 0.07:                                                   # 창살 자리의 붉은 빛 (빛 시트에만: 색 층에 무늬가 생기지 않게)
        if v:
            p.glow_line(0, 0, 0, -90, 16, (255, 150, 160), 90)
        else:
            p.glow_line(-45, -15, 45, -15, 16, (255, 150, 160), 90)

# ----- 18. 증강·물건을 얻었다: 몸에 힘이 든다 (기준점 = 발밑, 0.8초) -----
#   주변에서 청록 빛줄기가 몸 가운데로 빨려 든다 -> 몸 높이의 흰 빛 기둥 한 장 -> 발밑에서 끊긴 고리가 바깥으로 퍼진다
#   -> 몸을 따라 알갱이가 솟고 흩어진다. 노랑은 쓰지 않는다 (적 공격 예고 색).
def _gain_setup(ps, lights, rng, R, o):
    # F3-fix2: 실제 흐름(카드 창 -> 돌아옴, 게이지 50의 각성 기운)에서 찍으니 청록 기운 속에 묻혔다.
    # 빨려 드는 줄기를 더 멀리서(기운 바깥) 희게, 빛 기둥을 기운보다 높게, 발밑 고리를 두 겹으로 넓게 했다.
    k = _K()
    hot = _haze_hot()
    pale = _hex('#ffffff', '#f2fffd', '#c8fff8', '#a8fff4', '#2ee6d6', '#0e7f93')
    ps.cool_pow = 1.0
    for i in range(30):                                            # 빨려 드는 빛줄기 (기운 바깥에서 출발, 점점 빨라진다)
        a = TAU * (i + rng.range(0, 0.8)) / 30
        r = rng.range(70, 98)
        cx, cy = 0, -36
        x0, y0 = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.85
        sp = r * rng.range(2.3, 2.7)                               # 0.25초쯤에 가운데에 닿는다
        ps.spawn(k['STREAK'], x0, y0, -math.cos(a) * sp, -math.sin(a) * sp * 0.85, rng.range(0.22, 0.26), rng.range(1.2, 1.9),
                 delay=rng.range(0.0, 0.06), ramp=_hex('#2ee6d6', '#a8fff4', '#ffffff', '#ffffff'))
    for ring, (lo, hi, d) in enumerate(((300, 380, 0.26), (180, 240, 0.3))):     # 발밑에서 바깥으로 퍼지는 끊긴 고리 두 겹 (납작)
        for i in range(24):
            a = TAU * (i + rng.range(0, 0.7)) / 24
            sp = rng.range(lo, hi)
            ps.spawn(k['FLAME'], math.cos(a) * 4, -1, math.cos(a) * sp, math.sin(a) * sp * 0.2, rng.range(0.24, 0.36),
                     rng.range(1.6, 2.5), delay=d, ramp=pale[0:5] if ring == 0 else hot[1:6])
    for _ in range(44):                                            # 기운 바깥을 따라 솟는 흰 알갱이
        x0 = rng.pick((-1, 1)) * rng.range(28, 56)
        ps.spawn(k['FLAME'], x0, -rng.range(0, 70), rng.range(-20, 20), -rng.range(90, 200), rng.range(0.35, 0.6),
                 rng.range(1.0, 1.7), delay=rng.range(0.26, 0.45), ramp=pale)
    for _ in range(12):
        ps.spawn(k['FLAME'], rng.range(-10, 10), -rng.range(10, 70), rng.range(-30, 30), -rng.range(30, 90), rng.range(0.25, 0.4),
                 rng.range(1.8, 2.8), delay=rng.range(0.26, 0.32), ramp=pale[0:5])
    lights.add(0, -36, 50, (220, 255, 250), 80, 0.3)
    lights.add(0, -30, 70, (46, 230, 214), 110, 0.3)


def _gain_draw(p, u, R, o, x):
    if 0.26 <= u < 0.36:                                           # 빛 기둥 (각성 기운보다 높게. 덩이를 쌓아 테두리가 울퉁불퉁)
        f = 1.0 if u < 0.3 else 0.6
        for j in range(14):
            p.blob(0, -4 - j * 7, 8.5 * f * (1 - j * 0.045), WHITE if f > 0.8 else (200, 255, 248), seed=j * 1.9, rough=0.45)
        p.glow_line(0, 0, 0, -104, 22, (200, 255, 250), 120 * f)
    if 0.26 <= u < 0.6:                                            # 바닥을 훑는 납작한 빛 고리
        g = _oe((u - 0.26) / 0.34)
        p.glow_ring(0, -1, 16 + 80 * g, 4, (200, 255, 250), 110 * (1 - g), sy=0.22)
    if u < 0.26:                                                   # 몸 가운데로 모이는 빛 (점점 밝아진다)
        g = u / 0.26
        p.glow(0, -36, 8 + 10 * g, (200, 255, 250), 30 + 70 * g)
        if g > 0.5:
            p.blob(0, -36, 2 + 4 * (g - 0.5) / 0.5, (240, 255, 253), seed=0.8, rough=0.4)


# ----- F3-fix2: 줍기 (조각 입자가 몸에 닿는 자리 / 마지막 입자 / 헤이즈 결정 보상) -----
#   닿는 자리: 작고 빠르게(0.2초). 여럿이 겹쳐도 하얗게 뜨지 않게 흰 것은 십자 한 장뿐, 나머지는 청록.
#   마지막: 몸 둘레 얇은 청록 고리 + 몸 바깥으로 오르는 알갱이 (흰 덩이 없음).
#   결정: 머리 위에 연보라 결정 셋이 반짝 맺혔다가 몸으로 꽂히고, 발밑에서 연보라 알갱이가 오른다.
def _pick_setup(ps, lights, rng, R, o):
    k = _K()
    for i in range(6):
        a = TAU * (i + rng.range(0, 0.6)) / 6
        sp = rng.range(110, 190)
        ps.spawn(k['FLAME'], 0, 0, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.1, 0.17), rng.range(1.0, 1.4),
                 ramp=_hex('#e6fffb', '#a8fff4', '#2ee6d6', '#0e7f93', '#0b3f52'))
    lights.add(0, 0, 10, (110, 245, 230), 60, 0.12)


def _pick_draw(p, u, R, o, x):
    if u < 0.05:                                                   # 십자 반짝임 한 장
        for d in range(-3, 4):
            p.px(d, 0, (235, 255, 252))
            p.px(0, d, (235, 255, 252))
        p.glow(0, 0, 8, (110, 245, 230), 60)


def _pick_done_setup(ps, lights, rng, R, o):
    k = _K()
    for _ in range(16):                                            # 몸 바깥으로 오르는 청록 알갱이
        x0 = rng.pick((-1, 1)) * rng.range(16, 30)
        ps.spawn(k['FLAME'], x0, -rng.range(4, 50), rng.range(-10, 10), -rng.range(60, 130), rng.range(0.25, 0.4),
                 rng.range(1.0, 1.5), delay=rng.range(0.0, 0.08), ramp=_hex('#a8fff4', '#2ee6d6', '#14b0b0', '#0e7f93', '#0b3f52'))
    lights.add(0, -32, 34, (110, 245, 230), 70, 0.25)


def _pick_done_draw(p, u, R, o, x):
    if u < 0.3:                                                    # 몸 둘레로 벌어지는 얇은 고리 (빛만)
        g = _oe(u / 0.3)
        p.glow_ring(0, -32, 14 + 26 * g, 2.5, (110, 245, 230), 120 * (1 - g), sy=1.3)


CRYSTAL = ('#ffffff', '#e6eaff', '#bec8ff', '#8c96e6', '#5a62b4', '#363b78')


def _crystal_pos(i, u):
    """결정 i의 자리: 머리 위에 맺혀 떠 있다가(0~0.3초) 몸 가운데로 꽂힌다(0.3~0.42초)."""
    hx, hy = (i - 1) * 16, -112 - (8 if i == 1 else 0)          # 보상 글자(머리 위)보다 높게
    if u < 0.3:
        return hx, hy - 6 * _oe(u / 0.3)
    t = min(1.0, (u - 0.3) / 0.12)
    t = t * t
    return hx * (1 - t), (hy - 6) * (1 - t) + (-34) * t


def _crystal_setup(ps, lights, rng, R, o):
    k = _K()
    c = _hex(*CRYSTAL)
    for _ in range(10):                                            # 맺힐 때 튀는 작은 반짝임
        a = rng.range(0, TAU)
        sp = rng.range(60, 130)
        ps.spawn(k['FLAME'], rng.range(-18, 18), -116 + rng.range(-6, 6), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.12, 0.2),
                 rng.range(0.9, 1.3), ramp=c[0:5])
    for _ in range(30):                                            # 꽂힌 뒤 몸 바깥으로 오르는 연보라 알갱이
        x0 = rng.pick((-1, 1)) * rng.range(14, 32)
        ps.spawn(k['FLAME'], x0, -rng.range(0, 50), rng.range(-14, 14), -rng.range(70, 150), rng.range(0.3, 0.5),
                 rng.range(1.0, 1.6), delay=rng.range(0.42, 0.52), ramp=c)
    for i in range(16):                                            # 발밑 고리
        a = TAU * (i + rng.range(0, 0.6)) / 16
        sp = rng.range(150, 210)
        ps.spawn(k['FLAME'], 0, -1, math.cos(a) * sp, math.sin(a) * sp * 0.2, rng.range(0.2, 0.3), rng.range(1.4, 2.0), delay=0.42, ramp=c[0:5])
    lights.add(0, -114, 30, (190, 200, 255), 70, 0.42)


def _diamond(p, x, y, r, fill, edge):
    for dy in range(-r, r + 1):
        w = r - abs(dy)
        for dx in range(-w // 2, w // 2 + 1):
            p.px(x + dx, y + dy, edge if (abs(dx) == w // 2 or abs(dy) == r) else fill)


def _crystal_draw(p, u, R, o, x):
    if u >= 0.44:
        if u < 0.56:
            p.glow(0, -34, 24, (190, 200, 255), 140 * (1 - (u - 0.44) / 0.12))
        return
    for i in range(3):
        cx, cy = _crystal_pos(i, u)
        cx, cy = int(round(cx)), int(round(cy))
        if u > 0.3:                                                # 꽂히는 꼬리
            px_, py_ = _crystal_pos(i, max(0.3, u - 0.05))
            p.glow_line(px_, py_, cx, cy, 5, (190, 200, 255), 70)
        r = 8 if (u < 0.06 or i == 1) else 7
        _diamond(p, cx, cy, r, (214, 222, 255) if u < 0.06 else (190, 200, 255), (90, 98, 180))
        p.px(cx, cy - r + 2, WHITE)
        p.px(cx, cy - r + 3, WHITE)
        p.glow(cx, cy, 10, (190, 200, 255), 70 if u < 0.06 else 40)
