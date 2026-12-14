"""W1 (2026-12-10) 원형의 검: 최종 보스 N-00을 쓰러뜨리면 가져갈 수 있는 무기 (내부 이름 'blades').
사용자 (12/9) "최종보스 죽이면 해당 무기 들고 갈 수 있다. 대신에 죽거나 하면 잃음". 얻고 잃는 규칙은 src/meta.py·src/relic.py.

주인공은 손이 비어 있고 진홍 결정 검 여섯 자루가 등 뒤에 부채꼴로 떠서 천천히 흔들린다 (몸을 가리지 않게 앞으로는 돌지 않는다).
공격하면 검이 날아가 찌르고 베고 돌아와 제자리에 꽂힌다. 판정은 철파이프처럼 누르는 순간에 정하고 (균형 봇·테스트가 같은 규칙),
검은 그 판정 자리를 따라 빠르게 날아 보인다. 그림은 주인공 크기의 검 16방향(tools/make_blades_art.py)과
구운 잔상·스미어·출발 터짐·빛줄기·파편 시트(tools/fx_w1_blades.py, N-00 검 날리기 O4의 말을 주인공 크기로)뿐이다.
회전·확대 없이 가장 가까운 방향 그림을 정수 좌표에 그린다.

칸 (철파이프가 가진 칸을 모두 채운다):
- 평타 3연타: 1타 한 자루 찌르기 -> 2타 두 자루 엇갈려 베기 -> 3타 여섯 자루 부채꼴 쓸기 (중거리)
- 강화 1단계 '모여 터지기'(보라): 조준점 둘레로 흩어졌다 0.13초에 한가운데로 꽂혀 한 번 터진다 /
  2단계 '검 폭풍'(금): 조준점 둘레를 두 바퀴 돌며 네 번 베고(가벼운 적은 끌린다) 끝에 모여 꽂힌다 (B1, 땅·공중 같은 기술)
- 지상 차징: 여섯 자루가 일렬로 꿰뚫고 나갔다가 돌아오며 한 번 더 벤다
- 공중 평타 '검 쏘기': 조준한 쪽으로 여섯 자루가 좁은 부채로 쏘아진다 (B1, 예전 '검 비'는 몸 아래만 쳤다) /
  가파르게 아래 조준(내려찍기): 한 줄로 모아 곧장 아래로 (맞으면 튕겨 오름)
- 점프 차징: 검을 앞세워 떨어져 착지 둘레 땅에 여섯 자루가 꽂힌다
- 대시 평타: 검이 먼저 지나가고 몸이 따라간다 (판정은 철파이프와 같은 지나온 길)
- 대시 처형: 여섯 자루가 적을 둘러싸 꽂힌다 (진홍)
- 교체기 '검 날리기': 가장 가까운 적에게 여섯 자루가 차례로 날아가 꽂힌다
- 격발 '검 꽂기' (각인 격발은 combo의 공통 한 방)
- 궁극기 '진홍 심판'(B1): 머리 위 하늘에 서른여섯 자루가 맺혀 화면 안 적 모두에게 네 번 쏟아지고, 주인공의 대검이 떨어진다
  (다른 궁극기와 같은 피해 합)
N-00의 막기(검 방패)는 넣지 않는다. 소리는 N-00 검이 쓰는 이름(hit_crystal·throw_critical·chain_throw·swing_critical 등).
"""
import math
import random

import assets
import config
import effects
import game_world
import sprites
import weapon as wp
from weapon import DashExecution, Pipe, Ultimate

WID = 'blades'
NAME = '원형의 검'
ULT_NAME = '진홍 심판'
COLOR = (255, 58, 84)          # 진홍 (N-00 빛과 같은 색)
DEEP = (190, 8, 46)            # 마무리 연출의 진한 면
PALE = (255, 168, 196)

# ----- 수치 (균형: tools/balance_sim.py --weapon blades, docs/opus/TASKS.md W1에 표) -----
DAMAGE = 23                    # 기본 피해 (철파이프 20의 1.15배: 균형 봇 처치 시간이 가장 센 무기보다 10~15% 빠르게)
REACH = (320, 320, 340)        # 1·2·3타 사거리 = 칼끝 = 판정 끝 (px, 몸 가운데에서). W2 12/10 사용자 "너무 짧음": 예전 칼끝 250·244·267,
                               # 판정 끝 280·286·250 (반폭만큼 칼끝보다 멀리 맞거나 덜 맞았다) -> 둘을 같게, 칼끝 기준 +28%
HALF = (30, 46)                # 1타 찌르기·2타 엇갈림 판정 반폭
FAN_DEG = 62                   # 3타 부채꼴 반각
MULT = (1.0, 1.0, 1.5)         # 1·2·3타 배율
COOLDOWN = (0.30, 0.30, 0.55)  # 1·2·3타 뒤 기다림 (철파이프와 같다)
CHARGE = dict(length=560, half=46, out=1.9, back=1.3, back_delay=0.3)   # 지상 차징: 꿰뚫기 + 돌아오며 한 번 더
RAIN = dict(length=540, half=90, mult=1.0)                              # 공중 평타 '검 쏘기': 조준선 띠 길이·반폭 (B1, 예전 몸 아래 상자 340x430)
# B1 균형 (지휘 결정, 사용자 확인 필요): 조준한 적을 맞히게 되자 봇 처치 시간이 줄어 배율을 1.25 -> 1.0(평타 1타와 같다)으로 내렸다.
# 1.0에서도 보스·게이트키퍼 dodge가 3%를 넘게 빠르다. 1.25~1.0 사이에서 처치 시간이 거의 안 움직여 배율 몫이 아니다 (DECISIONS 2026-12-11 B1)
PLUNGE = dict(length=400, half=70, mult=1.6)                             # 내려찍기
LAND = dict(radius=230, mult=2.6)                                        # 점프 차징 착지
SWAP = dict(mult=1.3, range=520, whiff=340)                              # 교체기 '검 날리기' (whiff: 적이 없을 때 날아가는 거리)

# ----- 떠 있는 모습 -----
SLOTS = 6
FAN_FROM, FAN_TO = 158.0, 22.0   # 등 뒤 부채꼴: 왼쪽 위 -> 오른쪽 위 (도, 수학 방향)
RING_R = 82                      # 몸 가운데에서 검 가운데까지 (px)
RING_LIFT = 62                   # 부채꼴 가운데 = 발 + 이만큼 (가슴 높이)
SWAY_DEG, SWAY_T = 7.0, 4.2      # 천천히 흔들림 (도, 한 번 오가는 초)
BOB_PX, BOB_T = 4.0, 2.6         # 숨쉬듯 오르내림
RETURN_V = 2600.0                # 돌아오는 빠르기 (px/s)

# ----- 날아가는 연출 (N-00 O4와 같은 방법, 주인공 크기) -----
GHOST_EVERY = 0.02
GHOST_LIFE = 0.26
GHOST_ALPHA = (0.6, 0.36)        # 한두 자루 / 셋 이상
RAIN_RISE = 70                   # W3 검 비: 날아가기 전에 모이는 높이 (주인공 머리 위 px)
OVER_GLOW = 0.55                 # W3 섬광 위에 그리는 검(검 비·검 감옥) 뒤 주인공 색 빛의 세기
GHOST_V = 700.0
SMEAR_V = 1400.0
SMEAR_TIME = 0.08
WAKE_V = 1000.0
WAKE_GAP = (44.0, 80.0)
WARP_STEP = 150.0
WAKE_STRAIGHT = 0.985
CROWD_SPARSE = 2.0
TIP = 28                         # 검 가운데에서 칼끝까지 (px)
AURA_ALPHA = (0.0, 0.34, 0.42, 0.5)   # B1 떠 있는 검의 강화 단계 색 기운 세기 (0 = 없음)
TIP_ALPHA = (0.38, 0.6)              # B1 칼끝 잔광 세기 (보통 / 강화)
FX = ('blades-ghost', 'blades-smear', 'blades-launch', 'blades-wake', 'blades-shard', 'blades-dock', 'blades-pierce')


def v16(angle):
    return int(round(angle / 22.5)) % 16


WHIRL_RY, WHIRL_STEPS = 62, 16               # 휘도는 검 타원의 세로 반지름, 한 바퀴를 나눈 토막 수


def _ease_out(t):
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out(t):
    return t * t * (3 - 2 * t)


def _deg(dx, dy):
    return math.degrees(math.atan2(dy, dx))


# =====================================================================================================
class HeroBlade:
    """검 한 자루. 할 일(script)이 없으면 등 뒤 자기 자리에 떠 있고, 있으면 차례로 한다.
    할 일: ('to', x, y, 각도|None, 시간, 늦춤 모양) 날아가기 (각도 None = 나는 쪽), ('arc', cx, cy, r, a0, a1, 시간) 둘레를 쓸기
    (칼끝이 바깥), ('wait', 시간), ('stick', x, 땅 y, 시간) 땅에 꽂혀 있기, ('call', 함수), ('home',) 자리로 돌아오기."""

    def __init__(self, rig, i):
        self.rig, self.i = rig, i
        self.x, self.y = rig.slot(i)
        self.angle = rig.slot_angle(i)
        self.script = []
        self.step = None
        self.ghosts = []
        self.ghost_t = 0.0
        self.speed_now = 0.0
        self.smear = 0.0
        self.wake_d = 0.0
        self.rng = random.Random(311 + i)
        self.wake_gap = self.rng.uniform(*WAKE_GAP)
        self.mv = (1.0, 0.0)
        self.stuck = None            # (x, 땅 y): 땅에 꽂혀 있다
        self.host = None             # W2 박힌 검: 박혀 있는 적 (그 적을 따라 다닌다)
        self.over = False            # W3: 이 일을 하는 동안 섬광 위(세계 층 맨 위)에 주인공 빛과 함께 그린다 (검 비·검 감옥)
        self.glow = None             # B1: over일 때 뒤에 받치는 빛 색 (None = 주인공 구간 색, 강화 기술은 단계 색)
        self.hidden = False          # B1-fix 궁극기: 하늘의 검 무리로 녹아든 동안 그리지 않는다 ('hide' 할 일)

    @property
    def home(self):
        return self.step is None and not self.script

    def tip(self):
        a = math.radians(self.angle)
        return self.x + math.cos(a) * TIP, self.y + math.sin(a) * TIP

    def order(self, *steps, over=False, glow=None):
        """새 할 일 (하던 일은 버린다). over면 자리로 돌아올 때까지 섬광 위에 그린다 (glow: 뒤에 받치는 빛 색)."""
        self.script = list(steps)
        self.step = None
        self.stuck = None
        self.host = None
        self.over = over
        self.glow = glow
        self.hidden = False

    def then(self, *steps):
        self.script.extend(steps)

    def snap_home(self):
        self.script, self.step, self.stuck, self.host = [], None, None, None
        self.over = False
        self.glow = None
        self.hidden = False
        self.x, self.y = self.rig.slot(self.i)
        self.angle = self.rig.slot_angle(self.i)
        self.ghosts.clear()
        self.smear = 0.0
        self.speed_now = 0.0

    # ----- 갱신 -----
    def update(self, dt):
        px, py = self.x, self.y
        self._run(dt)
        self._fx(dt, px, py)

    def _next(self):
        if not self.script:
            self.step = None
            self.over = False                                      # W3: 일을 다 했으면 다시 몸 뒤·앞 층으로
            self.glow = None
            return
        s = self.script.pop(0)
        kind = s[0]
        self.hidden = False
        if kind == 'to':
            _, x, y, ang, dur, ease = s
            self.step = dict(kind='to', x0=self.x, y0=self.y, x=x, y=y, ang=ang, dur=max(dur, 1e-3), t=0.0, ease=ease)
        elif kind == 'arc':
            _, cx, cy, r, a0, a1, dur = s
            self.step = dict(kind='arc', cx=cx, cy=cy, r=r, a0=a0, a1=a1, dur=max(dur, 1e-3), t=0.0)
        elif kind == 'wait':
            self.step = dict(kind='wait', left=s[1])
        elif kind == 'hide':                                        # B1-fix 궁극기: 그 자리에서 보이지 않게 기다린다
            self.hidden = True
            self.ghosts.clear()
            self.step = dict(kind='wait', left=s[1])
        elif kind == 'stick':
            _, x, gy, dur = s
            self.stuck = (x, gy)
            self.step = dict(kind='stick', left=dur)
        elif kind == 'lodge':                                       # W2 박힌 검: 적 가운데 + (ox, oy)에 박혀 따라 다닌다
            _, enemy, ox, oy, ang, dur = s
            self.host = enemy
            self.step = dict(kind='lodge', e=enemy, ox=ox, oy=oy, ang=ang, left=dur)
            self.rig.events.append(('lodge', enemy))
        elif kind == 'relodge':                                     # W3: 3타 쓸기에 나갔던 박힌 검이 그 적에게 돌아가 다시 박힌다 (소리·효과 없이)
            _, enemy, ox, oy, ang, dur = s
            if not getattr(enemy, 'alive', False):
                self.host = None
                self._next()
                return
            self.host = enemy
            self.step = dict(kind='lodge', e=enemy, ox=ox, oy=oy, ang=ang, left=dur)
        elif kind == 'drive':                                       # B1 검 폭풍: 시간 -> (x, y, 각도) 함수가 자리를 정한다
            _, fn, dur = s
            self.step = dict(kind='drive', fn=fn, dur=dur, t=0.0)
        elif kind == 'call':
            s[1]()
            self._next()
        else:
            self.step = dict(kind='home')

    def _run(self, dt):
        if self.step is None:
            if self.script:
                self._next()
            else:
                self._orbit(dt)
                return
        st = self.step
        if st is None:
            self._orbit(dt)
            return
        k = st['kind']
        if k == 'to':
            st['t'] += dt
            u = min(1.0, st['t'] / st['dur'])
            e = _ease_out(u) if st['ease'] == 'out' else _ease_in_out(u) if st['ease'] == 'io' else u * u if st['ease'] == 'in' else u
            nx = st['x0'] + (st['x'] - st['x0']) * e
            ny = st['y0'] + (st['y'] - st['y0']) * e
            if st['ang'] is None and math.hypot(nx - self.x, ny - self.y) > 0.5:
                self.angle = _deg(nx - self.x, ny - self.y)
            elif st['ang'] is not None:
                self.angle = st['ang']
            self.x, self.y = nx, ny
            if u >= 1.0:
                self._next()
        elif k == 'arc':
            st['t'] += dt
            u = min(1.0, st['t'] / st['dur'])
            a = math.radians(st['a0'] + (st['a1'] - st['a0']) * _ease_in_out(u))
            self.x = st['cx'] + math.cos(a) * st['r']
            self.y = st['cy'] + math.sin(a) * st['r']
            self.angle = math.degrees(a)
            if u >= 1.0:
                self._next()
        elif k == 'lodge':
            e = st['e']
            st['left'] -= dt
            if st['left'] <= 0 or not getattr(e, 'alive', False) or self.host is not e:
                self.host = None
                self._next()
                return
            ex, ey = e.center
            self.x, self.y, self.angle = ex + st['ox'], ey + st['oy'], st['ang']
        elif k == 'drive':
            st['t'] += dt
            self.x, self.y, self.angle = st['fn'](min(st['t'], st['dur']))
            if st['t'] >= st['dur']:
                self._next()
        elif k in ('wait', 'stick'):
            st['left'] -= dt
            if st['left'] <= 0:
                self.stuck = None
                self._next()
        else:                                                     # home: 칼끝을 앞세워 자기 자리로
            hx, hy = self.rig.slot(self.i)
            dx, dy = hx - self.x, hy - self.y
            d = math.hypot(dx, dy)
            step = RETURN_V * dt
            if d <= step or d < 1.0:
                self.x, self.y = hx, hy
                self.angle = self.rig.slot_angle(self.i)
                self.step = None
                self.over = False
                if self.rig.visible():
                    effects.spawn('blades-dock', int(hx), int(hy), duration=0.2)
                return
            self.x += dx / d * step
            self.y += dy / d * step
            self.angle = _deg(dx, dy) if d > 60 else self.rig.slot_angle(self.i)

    def _orbit(self, dt):
        hx, hy = self.rig.slot(self.i)
        k = min(1.0, 14.0 * dt)
        self.x += (hx - self.x) * k
        self.y += (hy - self.y) * k
        self.angle = self.rig.slot_angle(self.i)

    # ----- 연출: 실제로 움직인 만큼 잔상·출발 터짐·스미어·빛줄기 (origin.Blade._fx와 같은 규칙) -----
    def _fx(self, dt, px, py):
        for g in self.ghosts:
            g[3] += dt
        if self.ghosts and self.ghosts[0][3] >= GHOST_LIFE:
            self.ghosts = [g for g in self.ghosts if g[3] < GHOST_LIFE]
        self.smear = max(0.0, self.smear - dt)
        if dt <= 0:
            return
        mx, my = self.x - px, self.y - py
        step = math.hypot(mx, my)
        was, self.speed_now = self.speed_now, step / dt
        if self.home or step > WARP_STEP or not self.rig.visible():
            self.ghost_t = 0.0
            if step > WARP_STEP:
                self.speed_now = 0.0
            return
        bend = 1.0
        if step > 1e-6:
            nx, ny = mx / step, my / step
            bend = nx * self.mv[0] + ny * self.mv[1]
            self.mv = (nx, ny)
        v = self.speed_now
        if v >= SMEAR_V and was < SMEAR_V * 0.45 and (self.step or {}).get('kind') != 'home':
            self._launch(px, py)
        crowded = self.rig.crowded()
        every = GHOST_EVERY * (CROWD_SPARSE if crowded else 1.0)
        if v >= GHOST_V:
            self.ghost_t += dt
            n = 0
            while self.ghost_t >= every and n < 3:
                self.ghost_t -= every
                n += 1
                f = 1.0 - (n - 1) * 0.5
                self.ghosts.append([px + mx * f * 0.5, py + my * f * 0.5, self.angle, 0.0])
        if v >= WAKE_V and bend < WAKE_STRAIGHT:
            self.wake_d = 0.0
        elif v >= WAKE_V:
            self.wake_d += step
            if self.wake_d >= self.wake_gap:
                self.wake_d = 0.0
                self.wake_gap = self.rng.uniform(*WAKE_GAP) * (CROWD_SPARSE if crowded else 1.0)
                ux, uy = self.mv
                side = self.rng.uniform(-5, 5)
                x = self.x - ux * 24 - uy * side
                y = self.y - uy * 24 + ux * side
                effects.spawn('blades-wake', int(x), int(y), duration=self.rng.uniform(0.2, 0.3),
                              variant=v16(_deg(ux, uy)) * 3 + self.rng.randrange(3))

    def _launch(self, px, py):
        if not self.rig.burst_ok():
            self.smear = SMEAR_TIME
            return
        self.smear = SMEAR_TIME
        ux, uy = self.mv
        effects.spawn('blades-launch', int(px - ux * 22), int(py - uy * 22), duration=0.26, variant=v16(_deg(ux, uy)))

    def draw_ghosts(self, base):
        import origin
        for x, y, ang, age in self.ghosts:
            k = age / GHOST_LIFE
            origin.draw_fx_alpha('blades-ghost', x, y, 0 if k < 0.34 else 1 if k < 0.67 else 2, v16(ang), base * (1.0 - k) ** 1.2)

    def draw(self):
        if self.hidden:
            return
        x, y = int(self.x) // 2 * 2, int(self.y) // 2 * 2
        if self.stuck is not None:
            sx, gy = self.stuck
            sprites.draw('blades_blade_stuck', 1, int(sx) // 2 * 2, int(gy) // 2 * 2, 1)
            return
        if self.smear > 0:
            k = 0.25 if self.smear > SMEAR_TIME * 0.5 else 0.75
            effects.draw_sheet_frame('blades-smear', x, y, k, variant=v16(self.angle))
        sprites.draw(f'blades_blade_{v16(self.angle):02d}', 1, x, y, 1)


class Rig:
    """여섯 자루 한 벌 (무기 하나에 하나). 무기를 든 동안만 보이고, 넣어 두면 모두 제자리로 돌아간 것으로 친다."""

    def __init__(self, weapon):
        self.weapon = weapon
        self.time = 0.0
        self.blades = [HeroBlade(self, i) for i in range(SLOTS)]
        self.next = 0                         # 1타 찌르기에 나갈 다음 자루 (돌려 가며)
        self._burst_t, self._burst_n = None, 0
        self.events = []                      # W2: 검이 막 박혔다 [('lodge', 적)] (검 갱신이 끝난 뒤 무기가 처리한다)

    @property
    def owner(self):
        return self.weapon.owner

    def visible(self):
        p = self.owner
        return p is not None and getattr(p, 'weapon', None) is self.weapon and p.state != 'DEAD'

    def slot_angle(self, i):
        sway = math.sin(self.time * math.tau / SWAY_T) * SWAY_DEG
        return FAN_FROM + (FAN_TO - FAN_FROM) * i / (SLOTS - 1) + sway

    def slot(self, i):
        p = self.owner
        a = math.radians(self.slot_angle(i))
        bob = math.sin(self.time * math.tau / BOB_T + i * 0.9) * BOB_PX
        return p.x + math.cos(a) * RING_R, p.y + RING_LIFT + math.sin(a) * RING_R * 0.82 + bob

    def crowded(self):
        return sum(1 for b in self.blades if b.speed_now >= GHOST_V) > 2

    def burst_ok(self):
        if self._burst_t != self.time:
            self._burst_t, self._burst_n = self.time, 0
        self._burst_n += 1
        return self._burst_n <= 3

    def take(self, n=1):
        """다음 n자루 (돌려 가며: 같은 자루만 날지 않게). W2: 적에 박힌 검은 다른 검이 모자랄 때만 뽑아 쓴다."""
        ring = [self.blades[(self.next + k) % SLOTS] for k in range(SLOTS)]
        out = ([b for b in ring if b.host is None] + [b for b in ring if b.host is not None])[:n]
        self.next = (self.blades.index(out[-1]) + 1) % SLOTS
        return out

    def free(self):
        """적에 박혀 있지 않은 검."""
        return [b for b in self.blades if b.host is None]

    def lodged(self, enemy):
        """이 적에 박힌 검 수 (W2 박힌 검)."""
        return sum(1 for b in self.blades if b.host is enemy)

    def update(self, dt):
        self.time += dt
        for b in self.blades:
            b.update(dt)
        while self.events:
            kind, enemy = self.events.pop(0)
            self.weapon.on_lodged(enemy)

    def reset(self):
        self.events.clear()
        for b in self.blades:
            b.snap_home()

    def fade_trails(self, dt):
        """X1: 세계가 멈춘 동안 검 잔상·스미어만 수명대로 사라진다 (검은 그 자리에)."""
        for b in self.blades:
            for g in b.ghosts:
                g[3] += dt
            if b.ghosts:
                b.ghosts = [g for g in b.ghosts if g[3] < GHOST_LIFE]
            b.smear = max(0.0, b.smear - dt)

    def draw_back(self):
        """몸 뒤: 제자리에 떠 있는 검. B1: 칼끝에 옅은 잔광, 강화를 쌓아 두면 단계 색 기운(1 보라·2 금·3 진홍)이 맺힌다."""
        import blades_fx
        g = getattr(self.owner, 'gauge', None)
        level = min(3, g.enhance_level) if g is not None and g.enhanced else 0
        color = config.ENHANCE_LEVEL_COLOR.get(level, COLOR)
        for b in self.blades:
            if b.home:
                if level:
                    blades_fx.aura_glow(b, color, AURA_ALPHA[level])
                blades_fx.tip_glow(b, color, TIP_ALPHA[1 if level else 0])
                b.draw()

    def draw_front(self):
        """몸 앞: 잔상(먼저) -> 날아가는 검. 섬광 위에 그릴 검(over)은 draw_over가 맡는다."""
        base = GHOST_ALPHA[1] if self.crowded() else GHOST_ALPHA[0]
        for b in self.blades:
            if b.ghosts and not b.over:
                b.draw_ghosts(base)
        for b in self.blades:
            if not b.home and not b.over:
                b.draw()

    def draw_over(self):
        """W3 검 비·검 감옥: 이펙트 층 다음(세계 층 맨 위)에 그린다. 타격 섬광에 가리지 않고, 검마다 주인공 게이지 구간 색
        빛을 받쳐 '주인공이 부린 검'으로 읽히게 한다 (N-00의 붉은 검 비와 갈린다)."""
        over = [b for b in self.blades if b.over and not b.home and not b.hidden]
        if not over or not self.visible():
            return
        import effects
        color = effects.zone_glow(self.owner)
        glow = assets.image('light/bloom_128.png')
        glow.opacify(OVER_GLOW)
        for b in over:
            x, y = (b.stuck[0], b.stuck[1] + 30) if b.stuck is not None else (b.x, b.y)
            assets.draw_image_added(glow, int(x) // 2 * 2, int(y) // 2 * 2 - glow.h // 2, color=b.glow or color, times=1)
        glow.opacify(1.0)
        base = GHOST_ALPHA[0]
        for b in over:
            if b.ghosts:
                b.draw_ghosts(base)
        for b in over:
            b.draw()


# =====================================================================================================
class Blades(Pipe):
    IMPACT = None                    # 무기 쪽 타격음은 따로 (hit_crystal)
    name = NAME
    weapon_id = WID
    base_damage = DAMAGE

    def __init__(self, owner):
        super().__init__(owner)
        register_late()
        self.rig = Rig(self)
        self.guard_left = 0.0                # W2 검 방패: 다시 쳐낼 수 있을 때까지
        self.prison_left = 0.0               # W2 검 감옥: 다시 가둘 수 있을 때까지
        self.epoch = 0                       # B1: 넣어 두기·방 옮기기마다 하나씩 (도중의 강화 기술은 이 값이 바뀌면 멈춘다)
        import blades_fx
        blades_fx.warm()                     # B1: 빛 시트를 미리 (처음 쓰는 기술 프레임이 끊기지 않게)

    # ----- 공통 -----
    def update(self, dt):
        super().update(dt)
        self.rig.update(dt)
        self.guard_left = max(0.0, self.guard_left - dt)
        self.prison_left = max(0.0, self.prison_left - dt)
        if self.guard_left <= 0 and self._has('borbit_guard') and self.rig.visible():
            self._guard()

    def _has(self, mid):
        import mutations
        return self.owner is not None and mutations.has(self.owner, mid)

    def _sticks(self):
        """W2 박힌 검 갈래가 하나라도 있으면 찌르기가 검을 박는다."""
        import mutations
        return self.owner is not None and mutations.family_count(self.owner, 'blades_stick') > 0

    def on_put_away(self):
        super().on_put_away()
        self.epoch += 1
        self.rig.reset()

    def on_room_change(self):
        super().on_room_change()
        self.epoch += 1
        self.rig.reset()

    def on_room_placed(self):
        self.rig.reset()                                           # X1: 주인공이 새 방 입구에 놓인 뒤 그 둘레로 (앞 방 자리에 남지 않게)

    def fade_trails(self, dt):
        self.rig.fade_trails(dt)

    def draw_back(self):
        self.rig.draw_back()

    def draw_front(self):
        self.rig.draw_front()

    def draw_over(self):
        self.rig.draw_over()

    def _hit(self, enemy, damage, gain, fx, big=False, color=None, shake=1.0, stop=1.0, blast=False, extra=True, quiet=False):
        import mutations as mu
        if self._has('bstick_wound'):                              # W2 상처 벌리기: 박힌 검 하나마다
            damage *= 1 + mu.STICK_WOUND * min(mu.STICK_MAX, self.rig.lodged(enemy))
        if gain > 0 and self._has('borbit_pulse'):                 # W2 진홍 호흡: 게이지를 가운데로 당긴다
            hi, lo, up, down = mu.ORBIT_PULSE
            v = self.owner.gauge.value
            gain = max(0, gain + up) if v >= hi else gain + down if v <= lo else gain
        killed = super()._hit(enemy, damage, gain, fx, big=big, color=color or COLOR, shake=shake, stop=stop, blast=blast,
                              extra=extra, quiet=quiet)
        assets.play_new('origin_blade_hit', 'hit_crystal')     # S5 N-00 전용 소리 (없으면 예전에 빌리던 소리)
        return killed

    # ----- HUD (ui.py·weapon_panel.py가 부른다) -----
    def volley(self):
        """무기 칸 표시: 지금까지 이어 친 수만큼 칸 (셋째 = 부채꼴 쓸기, 빨강). 쌍권총과 같은 (개수, _, 강조) 모양."""
        return max(1, self.combo), 0, self.combo == 3

    def attack_text(self, kind, g):
        """지금 나가는 공격 설명 (짧게)."""
        hot = (255, 225, 120)
        if kind == 'dash':
            return '대시 공격: 앞서 베기 · 표식 3개 처형', hot
        if kind == 'spin':
            return '공중 공격: 검 쏘기', (170, 225, 255)
        if kind == 'plunge':
            return '내려찍기: 모아 찍기', (170, 225, 255)
        nxt = self.combo % 3 + 1 if self.combo_left > 0 else 1
        return ('찌르기', '엇갈려 베기', '부채꼴 쓸기')[nxt - 1], (hot if nxt == 3 else (150, 165, 190))   # ui.DIM

    def _pose(self):
        """손을 뻗어 검을 부리는 자세 (맨손 hero6_punch: 모음 -> 뻗음 -> 회수). 공중에서는 점프 그림 그대로."""
        p = self.owner
        if p.on_ground:
            p.start_punch('blast')

    def _shard(self, x, y, angle):
        """맞은 자리: 베인 줄 + 결정 파편 (B1 b1-hit, 예전 blades-shard)."""
        import blades_fx
        blades_fx.hit(x, y, angle)

    @staticmethod
    def _seg(e, x0, y0, dx, dy, length, half):
        return Pipe._segment_hit(e, x0, y0, dx, dy, length, half)

    def _aim(self):
        p = self.owner
        ax, ay = p.aim_vector()
        d = math.hypot(ax, ay) or 1.0
        return ax / d, ay / d

    def _reach_px(self, i):
        import mutations
        return REACH[i] * self._reach() * (mutations.RETURN_REACH if self._has('bret_reach') else 1.0)   # W2 '긴 궤도'

    # ----- 평타 3연타 / 강화 -----
    def _attack_pipe(self, enhanced):
        p = self.owner
        ax, ay = self._aim()
        cx, cy = p.center
        fx = self._fx(enhanced)
        self._pose()
        if enhanced:
            self._enh_skill(ax, ay)
            return
        import mutations as mu
        self.combo = self.combo % 3 + 1
        i = self.combo - 1
        finisher = self.combo == 3
        self.return_hit = set()                                    # W3: 되돌아 베기는 한 번 휘두를 때 적마다 한 번
        self.hit_kind = 'finisher' if finisher else 'normal'
        self.cooldown = self.cooldown_max = COOLDOWN[i]          # W2: 철파이프 갈래(손목 풀기·마무리·낙차)는 원형의 검에 걸지 않는다
        self.combo_left = self.cooldown + config.PIPE_COMBO_WINDOW
        reach = self._reach_px(i)
        damage = self._damage(MULT[i])
        gain = config.PIPE_FINISHER_GAIN if finisher else config.GAIN_HIT
        ang = _deg(ax, ay)
        import blades_fx
        blades_fx.flow(cx + ax * 26, cy + ay * 26, ang)                # 세 겹 (B1): 출발 -> 지나간 자리 -> 닿음(_shard)
        if self.combo == 1:
            assets.play_new('origin_blade_fly', 'throw_critical')
            blades_fx.slash(cx + ax * 30, cy + ay * 30, cx + ax * reach, cy + ay * reach, delay=0.04)
            half = HALF[0] * self._reach()
            struck = self._targets(lambda e: self._seg(e, cx, cy, ax, ay, reach - half, half))   # 넓힌 판정 끝 = 칼끝
            b, = self.rig.take(1)
            tx, ty = cx + ax * (reach - TIP), cy + ay * (reach - TIP)
            host = self._lodge_target(struck, cx, cy)
            if host is not None:                                   # W2 박힌 검: 맞은 가장 가까운 적의 몸에 꽂혀 남는다
                ex, ey = host.center
                n = self.rig.lodged(host)
                jit = (0, -16, 14)[n % 3]                           # 둘째·셋째 자루는 위아래(세로로 찌르면 옆)로 비켜 꽂힌다
                ox, oy = -ax * (TIP - 8), -ay * (TIP - 8)
                if abs(ax) >= abs(ay):
                    oy += jit
                else:
                    ox += jit
                b.order(('to', cx + ax * 30, cy + ay * 30 + 6, ang, 0.03, 'io'), ('to', ex + ox, ey + oy, ang, 0.07, 'out'),
                        ('call', lambda: self._shard(ex, ey, ang)),
                        ('lodge', host, ox, oy, ang, mu.STICK_TIME), ('call', lambda b=b: self._return_cut(b, damage, i)), ('home',))
            else:
                b.order(('to', cx + ax * 30, cy + ay * 30 + 6, ang, 0.03, 'io'), ('to', tx, ty, ang, 0.07, 'out'),
                        ('call', lambda: self._shard(tx + ax * TIP, ty + ay * TIP, ang) if struck else None),
                        ('wait', 0.07), ('call', lambda b=b: self._return_cut(b, damage, i)), ('home',))
        elif self.combo == 2:
            assets.play_new('origin_blade_fly', 'chain_throw')
            nx, ny = -ay, ax
            quad = self._has('bret_quad')                          # W2 '네 자루': 바깥 둘 + 안쪽 둘
            half = HALF[1] * self._reach() * (mu.QUAD_WIDE if quad else 1.0)
            if quad:
                damage *= mu.QUAD_MULT
            struck = self._targets(lambda e: self._seg(e, cx, cy, ax, ay, reach - half, half))
            lanes = ((1, 70, 54), (-1, 70, 54), (1, 34, 26), (-1, 34, 26)) if quad else ((1, 70, 54), (-1, 70, 54))
            for k, (b, (s, w0, w1)) in enumerate(zip(self.rig.take(len(lanes)), lanes)):
                x0, y0 = cx + ax * 20 + nx * w0 * s, cy + ay * 20 + ny * w0 * s
                fwd = reach - TIP + 4 - (26 if k >= 2 else 0)
                x1, y1 = cx + ax * fwd - nx * w1 * s, cy + ay * fwd - ny * w1 * s   # 칼끝 = 사거리 끝
                if k < 2:                                          # 엇갈린 두 줄이 X로 남는다
                    blades_fx.slash(x0, y0, x1, y1, delay=0.05 + 0.03 * (k // 2))
                b.order(('wait', 0.03 * (k // 2)), ('to', x0, y0, _deg(x1 - x0, y1 - y0), 0.04, 'io'), ('to', x1, y1, None, 0.08, 'out'),
                        ('wait', 0.06), ('call', lambda b=b: self._return_cut(b, damage, i)), ('home',))
            for e in struck:
                ex, ey = e.center
                self._shard(ex, ey, ang)
        else:
            assets.play_new('origin_fan', 'swing_critical')
            blades_fx.fan(cx, cy, ax, ay, delay=0.04)
            side = 1 if ax >= 0 else -1
            half = FAN_DEG + 8
            struck = self._targets(lambda e: self._in_fan(e, cx, cy, ax, ay, reach, FAN_DEG))
            start, end = ang + half * side, ang - half * side
            burst = self._has('bstick_burst')
            popped = self._burst_lodged() if burst else []    # W2 터뜨리기: 박힌 검을 뽑아 터뜨린다
            for k, b in enumerate(self.rig.blades):            # W3: 여섯 자루 모두 쓴다. 터뜨리기가 없으면 박힌 검은 쓸고 나서 그 적에게 다시 박힌다
                st = b.step if b.host is not None and b.step and b.step.get('kind') == 'lodge' else None
                host = b.host
                r = (reach - TIP) * (0.55 + 0.09 * k)              # 가장 바깥 자루의 칼끝 = 사거리 끝
                a0 = start + side * 6 * k
                sweep = [('to', cx + math.cos(math.radians(a0)) * r, cy + math.sin(math.radians(a0)) * r, a0, 0.05 + 0.012 * k, 'io'),
                         ('arc', cx, cy, r, a0, end - side * 4 * (SLOTS - k), 0.13), ('wait', 0.04 + 0.01 * k)]
                if st is not None and not burst and getattr(host, 'alive', False):
                    hx, hy = host.center
                    b.order(*sweep, ('to', hx + st['ox'], hy + st['oy'], st['ang'], 0.08, 'io'),
                            ('relodge', host, st['ox'], st['oy'], st['ang'], max(0.5, st['left'] - 0.35)))
                    b.host = host                                  # 쓸러 나가 있는 동안에도 박힌 수로 센다 (상처 벌리기·검 비)
                else:
                    b.order(*sweep, ('home',))
            effects.add_trauma(config.SHAKE_FINISHER * 0.8)
            if self._has('bret_evo'):                              # W2 진화 '부채 베기': 조금 뒤 반대로 더 넓게 한 번 더
                self.followup = (mu.FAN_BACK[0], lambda: self._fan_back(cx, cy, ax, ay, side))
        for e in struck:
            self._hit(e, damage, gain, fx, big=finisher,
                      shake=config.SHAKE_FINISHER / config.SHAKE_HIT if finisher else 1.0, stop=2 if finisher else 1)
            if finisher and p.on_ground and getattr(e, 'alive', False) and not getattr(e, 'BOSS', False):
                import combo
                combo.launch(e, config.JUGGLE_RISE * 0.7)          # 3타 쓸기는 조금 띄운다 (공중 연타의 시작)
        if finisher:
            for e, n in popped:
                if e.alive:
                    self._pop(e, n, fx)

    # ----- W2 증강 (갈래: 박힌 검 / 돌아오는 검 / 맴도는 검, 수치는 mutations.py) -----
    def _lodge_target(self, struck, cx, cy):
        """찌르기에 맞은 적 가운데 검이 박힐 적 (가까운 순, 이미 STICK_MAX자루면 다음). 박힌 검 갈래가 없으면 None."""
        import mutations as mu
        if not self._sticks():
            return None
        for e in sorted(struck, key=lambda e: math.hypot(e.center[0] - cx, e.center[1] - cy)):
            if getattr(e, 'alive', False) and self.rig.lodged(e) < mu.STICK_MAX:
                return e
        return None

    def on_lodged(self, enemy):
        """검이 막 박혔다 (Rig.update가 검 갱신 뒤에 부른다): 표식 검, 진화 검 비."""
        import mutations as mu
        if not getattr(enemy, 'alive', False):
            return
        assets.play_new('origin_blade_stick', 'chain_latch')
        if self._has('bstick_mark'):
            self._add_mark(enemy)
        if self._has('bstick_evo') and self.rig.lodged(enemy) >= mu.STICK_MAX:
            self._rain(enemy)

    def _add_mark(self, enemy):
        """표식 검: 대시 공격과 같은 표식 한 칸 (셋이면 처형). weapon.dash_mark의 쌓는 부분과 같다."""
        enemy.dash_marks = min(config.DASH_MARKS, getattr(enemy, 'dash_marks', 0) + 1)
        enemy.dash_mark_left = config.DASH_MARK_TIME
        tag = getattr(enemy, 'mark_tag', None)
        if tag is None or tag.gone:
            enemy.mark_tag = wp.MarkTag(enemy)
            game_world.add_object(enemy.mark_tag, game_world.LAYER_EFFECT)
        enemy.mark_tag.pop = 0.12
        assets.play_new(f'mark_{enemy.dash_marks}')
        if enemy.dash_marks >= config.DASH_MARKS:
            enemy.dash_marks = 0
            game_world.add_object(self.dash_execution(enemy), game_world.LAYER_EFFECT)

    def _burst_lodged(self):
        """터뜨리기: 박힌 검이 있는 적과 그 수 [(적, 수)] (3타 쓸기가 검을 뽑아 가기 전에 센다)."""
        out = {}
        for b in self.rig.blades:
            if b.host is not None and getattr(b.host, 'alive', False):
                out.setdefault(id(b.host), [b.host, 0])[1] += 1
        return [tuple(v) for v in out.values()]

    def _pop(self, enemy, n, fx):
        import mutations as mu
        ex, ey = enemy.center
        self._hit(enemy, self._damage(mu.STICK_BURST * n), config.GAIN_HIT, fx, big=True, shake=1.4, stop=1.2, extra=False)
        effects.spawn('blades-pierce', int(ex), int(ey), duration=0.4)
        for k in range(n):
            self._shard(ex, ey, 60 + 120 * k)
        assets.play_new('origin_blade_hit', 'hit_crystal')

    def _rain(self, enemy):
        """진화 '검 비' (N-00 검 비를 주인공 크기로): 박힌 검이 빠져 오르고 여섯 자루가 그 적 둘레에 차례로 꽂힌다."""
        import mutations as mu
        ex, ey = enemy.center
        floor = enemy.y
        fx = self._fx(False)
        share = self._damage(mu.RAIN_MULT / SLOTS)
        assets.play_new('mut_rain', 'chain_throw')                 # W3 주인공 쪽 소리 (N-00 검 비와 갈린다)
        rng = random.Random(int(ex) * 7 + int(floor))
        order = sorted(range(SLOTS), key=lambda k: rng.random())
        p = self.owner
        hx, hy = p.x, p.y + config.PLAYER_HB_H + RAIN_RISE         # W3: 먼저 주인공 머리 위로 모였다가 (주인공이 부른 검)
        effects.spawn_ring(int(p.x), int(p.center[1]), effects.zone_glow(p))

        def land(x):
            effects.spawn('blades-rain', int(x), int(floor), duration=0.34)
            assets.play_new('mut_rain_land')
            effects.add_trauma(0.18)
            for e in self._targets(lambda e: self._within(e, x, floor + 40, mu.RAIN_RADIUS), origin=(x, floor + 60)):
                self._hit(e, share, 1, fx, shake=0.8, extra=False, quiet=True)   # W3: 섬광을 줄여 꽂힌 검이 보이게
        for slot, b in enumerate(self.rig.blades):
            k = order.index(slot)
            x = ex + (k - 2.5) * 30 + rng.uniform(-6, 6)
            top = floor + 300 + (k % 3) * 34
            b.order(('to', hx + (slot - 2.5) * 16, hy + (slot % 2) * 14, 90, 0.07, 'out'),
                    ('to', x, top, 270, 0.1 + 0.015 * k, 'io'), ('wait', 0.05 * k), ('to', x, floor + 26, 270, 0.07, 'out'),
                    ('call', lambda x=x: land(x)), ('stick', x, floor, 0.22), ('home',), over=True)

    def _return_cut(self, b, damage, i):
        """되돌아 베기: 돌아오는 검이 지나는 길(검 자리 -> 등 뒤 제자리)의 적을 그 타 피해의 RETURN_CUT만큼 한 번 더."""
        import mutations as mu
        if not self._has('bret_cut') or not self.rig.visible():
            return
        hx, hy = self.rig.slot(b.i)
        dx, dy = hx - b.x, hy - b.y
        d = math.hypot(dx, dy)
        if d < 40:
            return
        ux, uy = dx / d, dy / d
        fx = self._fx(False)
        done = getattr(self, 'return_hit', set())
        for e in self._targets(lambda e: self._seg(e, b.x, b.y, ux, uy, d, HALF[i]), origin=(b.x, b.y)):
            if id(e) in done:
                continue
            done.add(id(e))
            self._hit(e, damage * mu.RETURN_CUT, 1, fx, extra=False)
            ex, ey = e.center
            self._shard(ex, ey, _deg(ux, uy))

    def _fan_back(self, cx, cy, ax, ay, side):
        """진화 '부채 베기' (N-00 부채 베기): 3타 쓸기 끝에서 여섯 자루가 반대로 더 넓게 되쓸며 맞은 적을 밀어낸다."""
        import mutations as mu
        p = self.owner
        if p.state == 'DEAD' or p.weapon is not self:
            return
        reach = REACH[2] * self._reach() * mu.FAN_BACK[1]
        ang = _deg(ax, ay)
        half = FAN_DEG + 14
        start, end = ang - half * side, ang + half * side
        fx = self._fx(False)
        assets.play_new('mut_fan', 'swing_critical')
        for k, b in enumerate(self.rig.blades):
            r = (reach - TIP) * (0.64 + 0.072 * k)
            a0 = start - side * 5 * k
            b.order(('to', cx + math.cos(math.radians(a0)) * r, cy + math.sin(math.radians(a0)) * r, a0, 0.04 + 0.008 * k, 'io'),
                    ('arc', cx, cy, r, a0, end + side * 3 * (SLOTS - k), 0.12), ('wait', 0.03 + 0.01 * k), ('home',))
        for e in self._targets(lambda e: self._in_fan(e, cx, cy, ax, ay, reach, FAN_DEG + 8)):
            self._hit(e, self._damage(mu.FAN_BACK[2]), config.GAIN_HIT, fx, big=True, shake=1.6, stop=1.3, extra=False)
            ex, ey = e.center
            self._shard(ex, ey, ang)
        effects.add_trauma(config.SHAKE_FINISHER)

    def _guard(self):
        """검 방패: 주인공을 노리고 ORBIT_GUARD[0] 안에 온 적 투사체 하나를 제자리의 검이 날아가 쳐낸다. 그 뒤 ORBIT_GUARD[1]초 쉰다."""
        import mutations as mu
        p = self.owner
        cx, cy = p.center
        shots = [o for o in game_world.world[game_world.LAYER_EFFECT]
                 if type(o).__name__ in wp.PARRY_KINDS and getattr(o, 'player', None) is p and getattr(o, 'y', None) is not None
                 and math.hypot(o.x - cx, o.y - cy) <= mu.ORBIT_GUARD[0]]
        if not shots:
            return
        o = min(shots, key=lambda o: math.hypot(o.x - cx, o.y - cy))
        game_world.remove_object(o)
        homes = [b for b in self.rig.blades if b.home] or self.rig.free() or self.rig.blades
        b = min(homes, key=lambda b: math.hypot(b.x - o.x, b.y - o.y))
        ang = _deg(o.x - b.x, o.y - b.y)
        b.order(('to', o.x - math.cos(math.radians(ang)) * (TIP - 6), o.y - math.sin(math.radians(ang)) * (TIP - 6), ang, 0.05, 'out'),
                ('wait', 0.05), ('home',))
        self._shard(o.x, o.y, ang)
        effects.spawn_flare(o.x, o.y, COLOR, small=True)
        assets.play_new('mut_guard', 'hit_crystal')
        self.guard_left = mu.ORBIT_GUARD[1]

    def recall(self):
        """W3 '검 거두기' (대시를 시작했다, mutations.on_dash_start): 박힌 검이 모두 뽑혀 주인공에게 돌아오며 박혔던 적과
        돌아오는 길의 적을 벤다 (자루마다 RECALL, 한 적은 한 번 거둘 때 자루 수만큼까지)."""
        import mutations as mu
        p = self.owner
        if p.weapon is not self or p.state == 'DEAD':
            return
        lodged = [b for b in self.rig.blades if b.host is not None and getattr(b.host, 'alive', False)]
        if not lodged:
            return
        cx, cy = p.center
        fx = self._fx(False)
        assets.play_new('mut_recall', 'chain_throw')
        for b in lodged:
            host = b.host
            hx, hy = b.x, b.y
            dx, dy = cx - hx, cy - hy
            d = math.hypot(dx, dy) or 1.0
            ux, uy = dx / d, dy / d
            b.order(('to', hx - ux * 24, hy - uy * 24, _deg(-ux, -uy), 0.04, 'io'), ('to', cx, cy, _deg(ux, uy), 0.12, 'out'), ('home',))
            for e in self._targets(lambda e: e is host or self._seg(e, hx, hy, ux, uy, d, HALF[0]), origin=(hx, hy)):
                self._hit(e, self._damage(mu.RECALL), 1, fx, extra=False)
                ex, ey = e.center
                self._shard(ex, ey, _deg(ux, uy))
            effects.spawn('blades-pierce', int(hx), int(hy), duration=0.3)

    def raise_veil(self):
        """W3 '검 장막' (E를 켰다): 여섯 자루가 몸 앞에 한 번 모였다 제자리로 (막을 준비가 됐다는 표시)."""
        p = self.owner
        cx, cy = p.center
        side = p.face_dir or 1
        for k, b in enumerate(self.rig.blades):
            if b.host is not None:
                continue
            y = cy - 60 + 24 * k
            b.order(('to', cx + side * 56, y, 90, 0.08 + 0.01 * k, 'io'), ('wait', 0.16), ('home',))
        assets.play_new('mut_veil_up', 'swing_critical')

    def veil_block(self, source):
        """W3 '검 장막'이 한 대를 막았다: 맞은 쪽에 검이 벽처럼 서서 튕겨 낸다."""
        import mutations as mu
        p = self.owner
        cx, cy = p.center
        sx = getattr(source, 'x', None)
        side = (1 if sx >= p.x else -1) if sx is not None else (p.face_dir or 1)
        x = cx + side * 50
        for k, b in enumerate(self.rig.blades):
            if b.host is not None:
                continue
            y = cy - 70 + 28 * k
            b.order(('to', x, y, 90 if k % 2 else 270, 0.03, 'out'), ('wait', 0.22), ('home',))
        effects.spawn_flare(x, cy, COLOR)
        effects.spawn_ring(x, cy, mu.FAMILIES['blades_orbit']['color'], radius_max=90, life=0.2)
        effects.add_trauma(config.SHAKE_HIT * 2)
        effects.request_hit_stop(config.HIT_STOP)
        effects.float_text(cx, cy + 110, '막음', mu.FAMILIES['blades_orbit']['color'], life=0.6)
        assets.play_new('mut_veil_block', 'hit_crystal')

    def whirl(self):
        """휘도는 검 (대시가 끝났다, mutations.on_dash_end가 부른다): 여섯 자루가 몸 둘레를 한 바퀴 돌며 둘레의 적을 벤다."""
        import mutations as mu
        p = self.owner
        if p.weapon is not self or p.state == 'DEAD':
            return
        cx, cy = p.center
        radius, mult = mu.ORBIT_DASH
        side = p.face_dir or 1
        # 가로로 긴 타원 (가로 반지름 = 판정 거리, 세로는 낮게): 원이면 아래쪽 검이 바닥 속으로 들어간다. 땅에서는 타원 아래 끝이 발밑
        ry = WHIRL_RY
        oy = p.y + ry if p.on_ground else cy
        for k, b in enumerate(self.rig.blades):
            a0 = 90 + 60 * k
            rx = radius - 24 + 6 * (k % 2)
            pts = [(cx + math.cos(math.radians(a)) * rx, oy + math.sin(math.radians(a)) * ry)
                   for a in (a0 - side * 360 * i / WHIRL_STEPS for i in range(WHIRL_STEPS + 1))]
            steps = [('to', pts[0][0], pts[0][1], a0 - 90 * side, 0.04, 'io')]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                steps.append(('to', x1, y1, _deg(x1 - x0, y1 - y0), 0.24 / WHIRL_STEPS, 'lin'))
            b.order(*steps, ('home',))
        fx = self._fx(False)
        for e in self._targets(lambda e: self._within(e, cx, cy, radius)):
            self._hit(e, self._damage(mult), config.GAIN_HIT, fx, shake=1.1, extra=False)
            ex, ey = e.center
            self._shard(ex, ey, _deg(ex - cx, ey - cy))
        assets.play_new('mut_fan', 'swing_critical')

    def _in_fan(self, e, cx, cy, ax, ay, reach, deg):
        left, bottom, right, top = e.rect()
        nx_, ny_ = min(max(cx, left), right), min(max(cy, bottom), top)
        if math.hypot(nx_ - cx, ny_ - cy) > reach:
            return False
        ex, ey = e.center
        dx, dy = ex - cx, ey - cy
        d = math.hypot(dx, dy)
        if d < 1.0 or (left <= cx <= right and bottom <= cy <= top):
            return True
        return (dx * ax + dy * ay) / d >= math.cos(math.radians(deg))

    def _enh_skill(self, ax, ay):
        """강화 (땅·공중 같은 기술, B1): 1단계 '모여 터지기'(BladesBurst), 2단계 '검 폭풍'(BladesStorm).
        조준점 = 사거리 끝 쪽 부채꼴 안의 가장 가까운 적 (없으면 조준선 위 사거리 0.7). 맞을 적은 누르는 순간 정한다."""
        p = self.owner
        cx, cy = p.center
        level = max(1, min(self.level, 2))
        self.combo = 0
        self.cooldown = self.cooldown_max = config.ENHANCE_STRIKE_COOLDOWN
        self.hit_kind = 'finisher'
        reach = REACH[2] * self._reach() * self._enh('reach') / config.ENHANCE_REACH_MULT
        foes = self._targets(lambda e: self._in_fan(e, cx, cy, ax, ay, reach, FAN_DEG + 10))
        if foes:
            tx, ty = min(foes, key=lambda e: math.hypot(e.center[0] - cx, e.center[1] - cy)).center
        else:
            tx, ty = cx + ax * reach * 0.7, cy + ay * reach * 0.7
        kind = BladesBurst if level == 1 else BladesStorm
        game_world.add_object(kind(self, tx, ty), game_world.LAYER_EFFECT)
        self._finish(True)

    # ----- 지상 차징: 일렬로 꿰뚫고 돌아오며 한 번 더 -----
    def charge_attack(self):
        p = self.owner
        ax, ay = self._aim()
        if abs(ay) > 0.5:                                  # 땅에서는 앞쪽 수평에 가깝게 (위아래로 곧게 쏘면 바닥·천장에 박힌다)
            ay = 0.5 if ay > 0 else -0.5
            d = math.hypot(ax, ay)
            ax, ay = ax / d, ay / d
        cx, cy = p.center
        self.combo = 0
        self._pose()
        p.punch_total = p.punch_left = CHARGE['back_delay'] + 0.2
        self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN + CHARGE['back_delay']
        length = CHARGE['length'] * self._reach()
        half = CHARGE['half']
        fx = self._fx(False)
        self.hit_kind = 'finisher'
        ang = _deg(ax, ay)
        assets.play_new('origin_volley_out', 'throw_critical')
        assets.play_new('charge_pipe_smash', 'swing_critical')
        nx, ny = -ay, ax
        for k, b in enumerate(self.rig.blades):
            off = (k - 2.5) * 7
            x0, y0 = cx - ax * 30 + nx * off, cy - ay * 30 + ny * off
            x1, y1 = cx + ax * (length - TIP - k * 22) + nx * off * 0.4, cy + ay * (length - TIP - k * 22) + ny * off * 0.4
            b.order(('to', x0, y0, ang, 0.05, 'io'), ('wait', 0.015 * k), ('to', x1, y1, ang, 0.12, 'out'),
                    ('wait', CHARGE['back_delay'] - 0.12 - 0.015 * k), ('to', x0 + ax * 40, y0 + ay * 40, ang + 180, 0.12, 'out'),
                    ('home',))
        game_world.add_object(effects.BlurSmear(cx + ax * 80, cy + ay * 80, COLOR, None, life=0.2, reach=220, lines=False,
                                                along=(-ax, -ay)), game_world.LAYER_EFFECT)
        import blades_fx
        blades_fx.flow(cx + ax * 26, cy + ay * 26, ang)                  # 나갈 때 굵은 꿰뚫기, 돌아올 때 가는 베기 (B1)
        blades_fx.slash(cx, cy, cx + ax * length, cy + ay * length, 'b1-pierce', delay=0.05)

        def sweep(mult, gain, back):
            for e in self._targets(lambda e: self._seg(e, cx, cy, ax, ay, length, half)):
                self._hit(e, self._damage(mult), gain, fx, big=True, shake=1.6, stop=1.5, extra=False)
                ex, ey = e.center
                self._shard(ex, ey, ang + (180 if back else 0))
            effects.add_trauma(config.SHAKE_FINISHER * (0.8 if back else 1.0))
        sweep(CHARGE['out'], config.PIPE_FINISHER_GAIN, False)

        def back():
            if p.state == 'DEAD' or p.weapon is not self:
                return
            assets.play_new('origin_volley_back', 'chain_latch')
            import blades_fx
            blades_fx.slash(cx + ax * (length - 60), cy + ay * (length - 60), cx + ax * 40, cy + ay * 40)
            sweep(CHARGE['back'], config.GAIN_HIT, True)
        self.followup = (CHARGE['back_delay'], back)

    # ----- 공중 평타 '검 쏘기': 조준선을 따라 여섯 자루가 띠 폭에 나란히 차례로 쏘아져 나간다 -----
    # B1 (12/11 사용자 "공중 공격시 항상 아래로만 공격"): 예전 '검 비'는 마우스와 상관없이 몸 아래 상자만 쳤다.
    # 판정은 누르는 순간 조준선 위 길쭉한 띠(길이 RAIN['length'], 반폭 RAIN['half']). B1-fix: 그림(폭 30쯤 한 줄기)보다 판정(폭 240)이
    # 훨씬 넓어 빗나간 듯한 공격이 맞았다 -> 띠를 좁고 길게(460x120 -> 540x90, 넓이 88%) 하고, 여섯 자루가 띠 폭에 나란히 나간다.
    # 가파르게 아래(config.PLUNGE_AIM)면 current_kind가 내려찍기를 고른다 (무기 공통 규칙). 강화 1·2단계는 땅과 같은 기술.
    def _attack_spin(self, enhanced):
        p = self.owner
        ax, ay = self._aim()
        if enhanced:
            p.vy = max(p.vy, config.AIR_HOP * 0.6)
            self._enh_skill(ax, ay)
            return
        self.cooldown = config.AIR_COOLDOWN
        cx, cy = p.center
        fx = self._fx(False)
        self.hit_kind = 'air'
        assets.play_new('b1_air_shot', 'origin_blade_fly')
        p.vy = max(p.vy, config.AIR_HOP)
        k = self._reach()
        length, half = RAIN['length'] * k, RAIN['half'] * k
        damage = self._damage(self._special(RAIN['mult']))
        struck = self._targets(lambda e: self._seg(e, cx, cy, ax, ay, length - half, half))
        ang = _deg(ax, ay)
        nx, ny = -ay, ax
        lanes = [(j - 2.5) * half * 2 / SLOTS for j in range(SLOTS)]   # B1-fix: 여섯 자루가 띠 폭에 나란히 (보이는 곳 = 맞는 곳)
        order = (2, 3, 1, 4, 0, 5)                                   # 가운데 자루부터 바깥으로
        delays = [0.0] * SLOTS
        for n, j in enumerate(order):
            b = self.rig.blades[j]
            off = lanes[j]
            delays[j] = 0.018 * n
            sx, sy = cx + nx * off, cy + ny * off
            d = length - TIP - abs(j - 2.5) * 10
            b.order(('wait', 0.018 * n), ('to', sx + ax * 34, sy + ay * 34, ang, 0.03, 'io'),
                    ('to', sx + ax * d, sy + ay * d, ang, 0.08, 'out'), ('wait', 0.05), ('home',))
        import blades_fx
        blades_fx.air_shot(self, cx, cy, ax, ay, length, lanes, delays)
        for e in struck:
            self._hit(e, damage, config.GAIN_HIT, fx, shake=1.1)
            ex, ey = e.center
            self._shard(ex, ey, ang)
        if struck and not p.on_ground:
            import mutations
            mutations.on_air_hit(p)                                  # '체공' 같은 공중 적중 연결 (철파이프 회전 베기와 같다)

    def _floor_below(self, x, y, length):
        """(x, y) 아래 length 안의 바닥 윗면 y (없으면 y - length)."""
        room = self.owner.room
        if room is None:
            return y - length
        import room as room_module
        step = config.TILE // 2
        yy = y
        while yy > y - length:
            yy -= step
            if room.tile_at_world(x, yy) == room_module.SOLID:
                return (int(yy) // config.TILE + 1) * config.TILE
        return y - length

    # ----- 내려찍기: 한 줄로 모아 곧장 아래로 -----
    def _attack_plunge(self, enhanced):
        p = self.owner
        self.cooldown = config.ENHANCE_STRIKE_COOLDOWN if enhanced else config.PLUNGE_COOLDOWN
        cx, cy = p.center
        fx = self._fx(enhanced)
        self.hit_kind = 'plunge'
        assets.play_new('origin_blade_fly', 'swing_enh3' if enhanced else 'throw_critical')
        k = (self._enh('plunge') if enhanced else 1.0) * self._reach()
        length, half = PLUNGE['length'] * k, PLUNGE['half'] * k
        damage = self._damage(self._enh('damage') if enhanced else self._special(PLUNGE['mult']))
        targets = self._targets(lambda e: self._seg(e, cx, cy, 0.0, -1.0, length, half))
        floor = self._floor_below(cx, cy, length)
        glow = config.ENHANCE_LEVEL_COLOR.get(self.level) if enhanced else None
        for j, b in enumerate(self.rig.blades):
            y_end = max(floor + 30, cy - length + j * 26)
            b.order(('to', cx + (j - 2.5) * 6, cy - 30 - j * 4, 270, 0.03 + 0.008 * j, 'io'),
                    ('to', cx + (j - 2.5) * 4, y_end, 270, 0.08, 'out'), ('wait', 0.05), ('home',), over=enhanced, glow=glow)
        import blades_fx                                                   # B1 세 겹: 출발 -> 한 줄 자국 -> 바닥에 꽂힌 자리
        bottom = max(floor, cy - length)
        blades_fx.flow(cx, cy - 24, 270)
        blades_fx.slash(cx, cy, cx, bottom, 'b1-lance', delay=0.03)
        if enhanced and self.level >= 2:                                   # 2단계: 조금 늦게 한 번 더 내리긋는다 (그림만, 판정은 그대로)
            blades_fx.slash(cx + 10, cy + 40, cx + 10, bottom, 'b1-pierce', delay=0.15)
        if floor > cy - length:
            blades_fx.later(0.1, lambda: blades_fx.stick(cx, floor, 0))
        effects.spawn('blades-pierce', int(cx), int(max(floor, cy - length * 0.6)), duration=0.4)
        for enemy in targets:
            self._hit(enemy, damage, config.PIPE_FINISHER_GAIN if enhanced else config.GAIN_HIT, fx, big=enhanced,
                      shake=1.9 if enhanced else 1.5, stop=1.3, blast=enhanced)
        if targets:
            p.vy = config.PLUNGE_BOUNCE
            p.jump_count = min(p.jump_count, 1)
        self._finish(enhanced)

    # ----- 점프 차징: 검을 앞세워 떨어지고 착지 둘레에 꽂힌다 -----
    def charge_plunge(self):
        super().charge_plunge()
        p = self.owner
        for j, b in enumerate(self.rig.blades):
            b.order(('to', p.x + (j - 2.5) * 16, p.y - 10 - abs(j - 2.5) * 8, 270, 0.06, 'io'), ('wait', 2.0))

    def dive_tick(self, t, dt):
        p = self.owner
        for j, b in enumerate(self.rig.blades):                  # 떨어지는 동안 발아래 쐐기 모양으로 따라온다
            if b.step is not None and b.step['kind'] == 'wait':
                b.x, b.y, b.angle = p.x + (j - 2.5) * 16, p.y - 10 - abs(j - 2.5) * 8, 270

    def charge_land(self, x, y):
        p = self.owner
        fx = self._fx(False)
        self.hit_kind = 'plunge'
        radius = LAND['radius'] * self._reach()
        damage = self._damage(LAND['mult'])
        cy = y + config.PLAYER_HB_H / 2
        hit = []
        for e in self._targets(lambda e: self._within(e, x, cy, radius), origin=(x, cy)):
            self._hit(e, damage, config.GAIN_HIT, fx, big=True, shake=1.4, stop=1.4, extra=False)
            hit.append(e)
        import blades_fx
        offs = (-radius * 0.95, -radius * 0.6, -radius * 0.25, radius * 0.25, radius * 0.6, radius * 0.95)
        for j, b in enumerate(self.rig.blades):
            gx = x + offs[j]
            gy = self._ground_y(gx, y)
            b.order(('to', gx, gy + 26, 270, 0.05 + 0.01 * abs(j - 2.5), 'out'),
                    ('call', lambda gx=gx, gy=gy: blades_fx.stick(gx, gy, 0)),
                    ('stick', gx, gy, 0.42 + 0.03 * j), ('home',))
        effects.spawn('blades-pierce', int(x), int(y + 20), duration=0.4)
        effects.ground_slam(x, y, power=1.2, color=COLOR)
        effects.spawn_bloom(x, cy, COLOR, big=True, life=0.2, strength=0.8)
        effects.add_trauma(config.SHAKE_FINISHER)
        assets.play_new('charge_land', 'swing_critical')
        assets.play_new('origin_blade_stick', 'impact_pipe_plunge')
        return hit

    def _ground_y(self, x, y):
        """착지 높이 y 근처의 땅 윗면 (그 자리 아래가 비었으면 착지 높이 그대로)."""
        room = self.owner.room
        if room is None:
            return y
        import room as room_module
        for d in (0, -config.TILE, config.TILE):
            if room.tile_at_world(x, y + d - 4) == room_module.SOLID and room.tile_at_world(x, y + d + 4) != room_module.SOLID:
                return y + d
        return y

    # ----- 대시 평타: 검이 먼저 지나가고 몸이 따라간다 -----
    def _attack_dash(self, enhanced):
        p = self.owner
        self.cooldown = config.ENHANCE_STRIKE_COOLDOWN if enhanced else config.DASH_STRIKE_COOLDOWN
        self.hit_kind = 'dash'
        assets.play_new('origin_blade_fly', 'swing_enh3' if enhanced else 'throw_critical')
        self.enh2_blurred = False
        self.pass_hit = set()
        self._dash_blades(enhanced)
        if p.state == 'DASH':
            p.dash_strike_queued = True
            p.dash_strike_enhanced = enhanced
            self._dash_pass()
            if enhanced:
                p.gauge.consume_enhance()
            return
        self.resolve_dash_strike(enhanced)

    def _dash_blades(self, enhanced=False):
        import blades_fx
        p = self.owner
        cx, cy = p.center
        vx = getattr(p, 'vx', 0.0)
        side = (1 if vx > 0 else -1) if abs(vx) > 1 else p.face_dir
        path = p.last_dash_path if p.state != 'DASH' else None
        second = enhanced and self.level >= 2                    # B1: 강화 2단계는 조금 늦게 한 줄 더 (그림만)
        if path is not None:                                    # 막 끝난 대시: 지나온 길을 검이 거슬러 훑는다
            x0, y0, x1, y1 = path
            blades_fx.slash(x0, y0 + 40, x1, y1 + 40, 'b1-lance', delay=0.04)
            if second:
                blades_fx.slash(x1, y1 + 60, x0, y0 + 60, 'b1-pierce', delay=0.16)
            for j, b in enumerate(self.rig.blades):
                b.order(('to', x0, y0 + (j - 2.5) * 10, 0 if x1 >= x0 else 180, 0.03 + 0.01 * j, 'io'),
                        ('to', x1 + (x1 - x0) * 0.1, y1 + (j - 2.5) * 6, None, 0.1, 'out'), ('wait', 0.04), ('home',))
            return
        blades_fx.slash(cx + side * 40, cy, cx + side * 500, cy, 'b1-lance', delay=0.05)
        if second:
            blades_fx.slash(cx + side * 60, cy + 16, cx + side * 520, cy + 16, 'b1-pierce', delay=0.17)
        for j, b in enumerate(self.rig.blades):                 # 대시 중: 몸보다 앞서 달려 나간다
            ahead = 300 + 40 * j
            b.order(('to', cx + side * 40, cy + (j - 2.5) * 12, 0 if side > 0 else 180, 0.02 + 0.006 * j, 'io'),
                    ('to', cx + side * ahead, cy + (j - 2.5) * 8, None, 0.11, 'out'), ('wait', 0.06), ('home',))

    def resolve_dash_strike(self, enhanced, path=None):
        p = self.owner
        pose = p.start_dash_cut
        p.start_dash_cut = lambda: None              # 철파이프 돌진 베기 자세 대신 대시 몸 그대로 (검이 벤다). 끝나면 되돌린다
        try:
            super().resolve_dash_strike(enhanced, path)
        finally:
            p.start_dash_cut = pose

    def _dash_cut_one(self, enemy, x0, y0, dx, dy, length, damage, fx, enhanced):
        ex, ey = enemy.center
        t = max(0.0, min(length, (ex - x0) * dx + (ey - y0) * dy))
        if not self._visible(enemy, x0 + dx * t, y0 + dy * t):
            return False
        self.pass_hit.add(id(enemy))
        self._hit(enemy, damage, config.PIPE_FINISHER_GAIN if enhanced else config.GAIN_HIT, fx, big=enhanced,
                  shake=1.8 if enhanced else 1.2, blast=enhanced)
        self._shard(ex, ey, _deg(dx, dy))
        effects.spawn_flare(ex, ey, COLOR)
        if self._has('borbit_evo') and self.prison_left <= 0 and getattr(enemy, 'alive', False):   # W2 진화 '검 감옥'
            import mutations as mu
            self.prison_left = mu.PRISON[2]
            game_world.add_object(BladesPrison(self, enemy), game_world.LAYER_EFFECT)
        return True

    def dash_execution(self, enemy):
        return BladesExecution(self, enemy)

    def charge_ready(self):
        return self.ready


# =====================================================================================================
# B1 (2026-12-11) 강화 기술 (사용자 "궁극기랑 강화단계에 따른 스킬들의 차별점", 참고 docs/reference/B1_blades.md).
# 1단계 '모여 터지기': 한 점, 짧게(0.13초), 한 방, 보라.   2단계 '검 폭풍': 넓게, 0.6초 머물며 다섯 번, 끌어당김, 금.
# 피해 합은 예전 모여 꽂힘과 같다 (_enh('damage') + 추가 타격). 땅과 공중이 같은 기술이다.
# =====================================================================================================
BURST = dict(radius=150, at=0.13, gather=190, life=0.5)
STORM = dict(radius=190, hits=(0.10, 0.22, 0.34, 0.46, 0.60), shares=(0.12, 0.12, 0.12, 0.14, 0.50), gain=1.5,
             pull=220.0, pull_max=70.0, rx=170.0, ry=70.0, turns=2.0, life=0.9, dim=0.35)


class _EnhSkill:
    """강화 기술 공통. 무기를 넣어 두거나 방을 옮기거나 주인공이 죽으면 그 자리에서 멈춘다 (검은 Rig.reset이 제자리로).
    시전 정지 중(update 전)에 그려도 되게 모든 값에 클래스 기본값을 둔다."""
    t = 0.0
    tx = ty = 0.0
    level = 1
    color = COLOR
    struck = ()
    total = 0.0
    extra = 0
    epoch = -1
    room = None
    fx = None
    MERGE = False                    # 여러 번 맞는 기술(폭풍)은 피해 숫자를 적마다 하나로 합친다

    def __init__(self, weapon, tx, ty, radius):
        self.weapon = weapon
        p = weapon.owner
        self.tx, self.ty = tx, ty
        self.level = max(1, min(weapon.level, 2))
        self.color = config.ENHANCE_LEVEL_COLOR.get(self.level, COLOR)
        self.total = weapon._enh('damage')
        self.extra = weapon._enh('extra')
        self.epoch = weapon.epoch
        self.fx = weapon._fx(True)
        self.room = p.room
        self.struck = list(weapon._targets(lambda e: weapon._within(e, tx, ty, radius)))

    def live(self):
        w = self.weapon
        p = w.owner
        return p is not None and p.state != 'DEAD' and p.weapon is w and w.epoch == self.epoch and p.room is self.room

    def update(self, dt):
        if not self.live():
            game_world.remove_object(self)
            return
        self.t += dt
        self._step(dt)

    def _step(self, dt):
        pass

    def _deal(self, share, gain, big, last, extra=True, quiet=False):
        """맞을 적 모두에게 몫(share)만큼. 이 기술의 강화 단계로 친다 (도중에 다른 공격이 단계를 바꿔도)."""
        w = self.weapon
        keep_level, keep_frame, keep_blast, keep_ring = w.level, w.quiet_frame, w.blast_sheet, w.quiet_ring
        w.level = self.level
        w.quiet_frame = not big
        if quiet:
            w.blast_sheet = None                                    # B1-fix: 청록 안개 폭발 대신 이 기술의 시트 (피해는 같다)
            w.quiet_ring = self.color                               # 고리도 단계 색 (1 보라 · 2 금)
        hit = []
        import drama
        try:
            with drama.hit_style(merge=self.MERGE or None):
                for e in self.struck:
                    if not e.alive:
                        continue
                    killed = w._hit(e, w._damage(self.total * share), gain, self.fx, big=big, shake=2.0 if last else 0.6,
                                    stop=2 if last else 0.4, blast=last, extra=extra, quiet=quiet)
                    hit.append((e, killed))
        finally:
            w.level, w.quiet_frame, w.blast_sheet, w.quiet_ring = keep_level, keep_frame, keep_blast, keep_ring
        return hit

    def _blades(self):
        rig = self.weapon.rig
        return rig.blades if rig.visible() else []

    def draw(self):
        pass


class BladesBurst(_EnhSkill):
    """1단계 '모여 터지기' (Adele 게더링 + 마커): 여섯 자루가 조준점 둘레로 흩어졌다가 BURST['at']초에 한가운데로 모여 꽂히고,
    한 번 터지며 꽃잎 쪽으로 튕겨 나간다 (b1-burst, 보라 테)."""
    fired = False

    def __init__(self, weapon, tx, ty):
        super().__init__(weapon, tx, ty, BURST['radius'])
        import blades_fx
        at, r = BURST['at'], BURST['gather']
        for k, b in enumerate(self._blades()):
            a = 90 + 60 * k + 15
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            sx, sy = tx + ca * r, ty + sa * r * 0.8
            go = at - 0.045 - 0.004 * k
            b.order(('to', sx, sy, a + 180, go, 'io'), ('wait', 0.004 * k), ('to', tx + ca * 24, ty + sa * 20, a + 180, 0.045, 'in'),
                    ('wait', 0.05), ('to', tx + ca * (r + 30), ty + sa * (r + 30) * 0.8, a, 0.09, 'out'), ('wait', 0.04), ('home',),
                    over=True, glow=self.color)
        p = weapon.owner
        blades_fx.flow(p.center[0], p.center[1], _deg(tx - p.center[0], ty - p.center[1]))
        blades_fx.sheet('b1-burst', tx, ty)
        assets.play_new('b1_enh1_gather', 'origin_volley_out')

    def _step(self, dt):
        if not self.fired and self.t >= BURST['at']:
            self.fired = True
            # B1-fix: 흰 별 섬광·충격 방사선·큰 빛 번짐을 빼고(quiet) 시트의 보라 가시가 실루엣이 되게 한다 (임팩트 프레임은 그대로)
            self._deal(1.0, config.PIPE_FINISHER_GAIN, big=True, last=True, quiet=True)
            effects.add_trauma(config.SHAKE_FINISHER)
            effects.spawn_ring(int(self.tx), int(self.ty), self.color, radius_max=BURST['radius'] + 40, life=0.3)   # 보라 고리: 한 점 한 방
            assets.play_new('b1_enh1_burst', 'swing_critical')
        if self.t >= BURST['life']:
            game_world.remove_object(self)


class BladesStorm(_EnhSkill):
    """2단계 '검 폭풍' (Adele 블로섬 + 스톰): 여섯 자루가 조준점 둘레 타원을 두 바퀴 돌며 네 번 베고(가벼운 적은 가운데로 조금 끌린다),
    STORM['hits'][-1]초에 한가운데로 모여 꽂혀 크게 한 번 (b1-storm, 금빛 바람 + 진홍 끝). 배경이 잠깐 어두워진다."""
    hits = 0
    pulled = None
    MERGE = True

    def __init__(self, weapon, tx, ty):
        super().__init__(weapon, tx, ty, STORM['radius'])
        import blades_fx
        self.pulled = {}
        p = weapon.owner
        side = 1 if tx >= p.center[0] else -1
        hit_at = STORM['hits']
        rx, ry, turns = STORM['rx'], STORM['ry'], STORM['turns']
        arrive, spin = 0.08, hit_at[-1] - 0.05 - 0.08

        def ring(phase):
            def at(t):
                u = t / spin
                a = phase + side * turns * math.tau * u
                k = 1.0 - 0.25 * u                                  # 끝으로 갈수록 조금 좁혀 든다
                return (tx + math.cos(a) * rx * k, ty + math.sin(a) * ry * k,
                        _deg(-math.sin(a) * rx * side, math.cos(a) * ry * side))
            return at
        for k, b in enumerate(self._blades()):
            fn = ring(math.tau * k / SLOTS)
            x0, y0, a0 = fn(0.0)
            ca, sa = (x0 - tx) / rx, (y0 - ty) / ry
            a_in = _deg(-ca, -sa)
            b.order(('to', x0, y0, a0, arrive, 'io'), ('drive', fn, spin),
                    ('to', tx + ca * 26, ty + sa * 20, a_in, 0.05, 'in'), ('wait', 0.05),
                    ('to', tx + ca * (rx + 50), ty + sa * (ry + 50), a_in + 180, 0.1, 'out'), ('wait', 0.04), ('home',),
                    over=True, glow=self.color)
        blades_fx.flow(p.center[0], p.center[1], _deg(tx - p.center[0], ty - p.center[1]))
        blades_fx.sheet('b1-storm', tx, ty)
        game_world.add_object(wp.ExecDim(color=(22, 14, 2), strength=STORM['dim'], life=0.75), game_world.LAYER_TILES)
        assets.play_new('b1_storm_spin', 'swing_enh3')

    def _step(self, dt):
        hit_at, shares = STORM['hits'], STORM['shares']
        if self.t < hit_at[-1]:
            self._pull(dt)
        while self.hits < len(hit_at) and self.t >= hit_at[self.hits]:
            n = self.hits
            self.hits += 1
            if n < len(hit_at) - 1:
                for e, _ in self._deal(shares[n], 0, big=False, last=False, extra=False, quiet=True):
                    self.weapon.owner.gauge.add(STORM['gain'], 'hit')
                    import blades_fx
                    ex, ey = e.center
                    blades_fx.hit(ex, ey, (n * 67 + 20) % 360)
                assets.play_new('b1_storm_cut', 'origin_blade_fly')
            else:
                self._last(shares[n])
        if self.t >= STORM['life']:
            game_world.remove_object(self)

    def _last(self, share):
        """마지막 한가운데 꽂힘: 큰 타격 + 폭발. 추가 타격은 기술 전체 피해로 한 번 (예전 두 번 꽂힘의 추가 타격 합과 같다)."""
        w = self.weapon
        p = w.owner
        for e, killed in self._deal(share, config.PIPE_FINISHER_GAIN, big=True, last=True, extra=False, quiet=True):   # B1-fix: 가운데 흰 덩이를 줄인다
            count = max(config.EXTRA_HITS.get(p.gauge.zone, 0), self.extra)
            if count and not killed and e.alive:
                keep = w.level
                w.level = self.level
                dmg = w._damage(self.total)
                w.level = keep
                game_world.add_object(wp.ExtraHits(p, e, dmg * config.EXTRA_HIT_RATIO, self.fx, count, True), game_world.LAYER_EFFECT)
        effects.add_trauma(config.SHAKE_FINISHER * 1.1)
        effects.spawn_bloom(self.tx, self.ty, self.color, big=False, life=0.16, strength=0.5)
        assets.play_new('b1_storm_end', 'swing_critical')

    def _pull(self, dt):
        """가벼운 적은 가운데로 조금 (STORM['pull_max']까지, 벽에 막히면 멈춘다). 보스·끌 수 없는 적은 그대로."""
        for e in self.struck:
            if not e.alive or not getattr(e, 'pullable', True) or getattr(e, 'BOSS', False):
                continue
            done = self.pulled.get(id(e), 0.0)
            gap = self.tx - e.center[0]
            room = STORM['pull_max'] - done
            if abs(gap) <= 24 or room <= 0:
                continue
            step = math.copysign(min(STORM['pull'] * dt, room, abs(gap) - 24), gap)
            self.pulled[id(e)] = done + abs(e.pull_step(step))


class BladesExecution(DashExecution):
    """대시 처형: 진홍. 예고 동안 여섯 자루가 적을 둘러싸고, 둘째 일격에서 한꺼번에 꽂힌다."""
    START_SOUND = 'exec_start'

    def __init__(self, weapon, enemy):
        super().__init__(weapon, enemy, color=COLOR)
        ex, ey = enemy.center
        self.spots = []
        for k, b in enumerate(weapon.rig.blades):
            a = 90 + 360.0 * k / SLOTS
            sx, sy = ex + math.cos(math.radians(a)) * 120, ey + math.sin(math.radians(a)) * 100
            self.spots.append((a, sx, sy))
            b.order(('to', sx, sy, a + 180, 0.1, 'io'), ('wait', 2.0))

    def on_hit(self):
        super().on_hit()
        ex, ey = self.ex, self.ey
        import blades_fx
        for k, ((a, sx, sy), b) in enumerate(zip(self.spots, self.weapon.rig.blades)):
            b.order(('to', ex + math.cos(math.radians(a)) * 22, ey + math.sin(math.radians(a)) * 22, a + 180, 0.05, 'out'),
                    ('wait', 0.12), ('home',))
            if k % 2 == 0:                                         # 둘레에서 꽂힌 자리 셋 (닿음 층)
                blades_fx.later(0.05, lambda a=a: blades_fx.hit(ex + math.cos(math.radians(a)) * 30, ey + math.sin(math.radians(a)) * 26, a + 180))
        assets.play_new('origin_blade_stick', 'chain_latch_heavy')
        assets.play_new('origin_blade_hit', 'hit_crystal')


class BladesPrison:
    """W2 진화 '검 감옥' (N-00 검 감옥을 주인공 크기로): 대시 공격에 맞은 적을 여섯 자루가 둘러싸 묶고(PRISON[0]초),
    한꺼번에 안쪽으로 꽂힌다 (blades-prison). 그리는 것은 검(Rig)과 시트뿐이다.
    B1: 대시 처형(둘레 고리로 둘러쌈)과 헷갈리지 않게, 위에서 떨어져 적 양옆 바닥에 세로 창살로 꽂혔다가 안쪽으로 뽑혀 꽂힌다."""

    def __init__(self, weapon, enemy):
        import mutations as mu
        self.weapon, self.enemy = weapon, enemy
        self.t = 0.0
        self.done = False
        self.wait = mu.PRISON[0]
        enemy.hold(self.wait + 0.25)
        import blades_fx
        ex, ey = enemy.center
        fy = enemy.y
        self.spots = []
        for k, b in enumerate(weapon.rig.blades):
            side, j = (-1 if k < 3 else 1), k % 3
            x = ex + side * (50 + 22 * j)
            self.spots.append(x)
            if weapon.rig.visible():
                b.order(('wait', 0.025 * j), ('to', x, fy + 250, 270, 0.07, 'io'), ('to', x, fy + 26, 270, 0.05, 'in'),
                        ('call', lambda x=x: blades_fx.stick(x, fy, 0)), ('stick', x, fy, 2.0), over=True)
        p = weapon.owner
        if p is not None:                                          # W3: 주인공 쪽에서 나간다 (구간 색 고리)
            effects.spawn_ring(int(p.x), int(p.center[1]), effects.zone_glow(p))
        assets.play_new('mut_rain', 'chain_latch')                # W3: 여섯 자루가 둘러싸러 날아간다

    def update(self, dt):
        import mutations as mu
        self.t += dt
        e, w = self.enemy, self.weapon
        if not self.done and self.t >= self.wait:
            self.done = True
            ex, ey = e.center
            if w.rig.visible():
                for k, (x, b) in enumerate(zip(self.spots, w.rig.blades)):
                    y = e.y + 40 + (k % 3) * 22
                    a = _deg(ex - x, ey - y)
                    b.order(('to', x, y, a, 0.03, 'io'), ('to', ex + (x - ex) * 0.25, ey + (y - ey) * 0.25, a, 0.05, 'out'),
                            ('wait', 0.14), ('home',), over=True)
            if getattr(e, 'alive', False):
                effects.spawn('blades-prison', int(ex), int(ey), duration=0.42)
                w._hit(e, w._damage(mu.PRISON[1]), config.GAIN_HIT, w._fx(False), big=True, shake=1.8, stop=1.5, extra=False,
                       quiet=True)                                 # W3: 큰 별 섬광 대신 주인공 색 고리 (꽂힌 검이 보이게)
                assets.play_new('mut_prison', 'chain_latch_heavy')
        if self.done and self.t >= self.wait + 0.1:
            game_world.remove_object(self)

    def draw(self):
        pass


# =====================================================================================================
# 궁극기 '진홍 심판' (B1 다시, 참고 docs/reference/B1_blades.md: Adele 테리토리·인피니트·루인, Kaiser 블레이드폴).
# B1-fix (12/11 지휘 쪽이 원래 크기 사진을 보고 "아직 검 그림만 움직인다"):
#   0.0 시전(정지·어둠) -> 여섯 자루가 머리 위 한 점으로 올라가 갈라져 나가며, 화면 가로 전체의 활 꼴 세 줄(36자루)로 그 점에서
#   먼 쪽으로 차례로 맺힌다(배경은 대검이 꽂힐 때까지 어둡다) -> 0.38~0.74 네 박자, 박자마다 다른 각도로 겨눴다가 쏟아진다
#   (검마다 하늘에서 적까지 빛줄기 b1-ult-ray, 꽂힌 자리 터짐, 검은 적 몸에 꽂혀 남는다) -> 0.80 대상이 몰린 곳(보스가 있으면 보스)에
#   화면 위에서 아래까지 세로 빛(b1-ult-mark) -> 0.84~0.98 화면 높이에 가까운 대검이 떨어져 -> 닿기 직전 ULT['hush']초 멈춤 ->
#   꽂힘(0.4, 반지름 great_r 안 적도): 굵은 빛기둥 b1-ult-great + 다른 대상에 빛기둥 + 바닥 윗면을 따라 좌우로 번지는 금.
# 적 하나가 받는 합은 다른 궁극기와 같다 (Ultimate._deal). 1단계(한 점)·2단계(한 자리 폭풍)와 달리 화면 전체다.
# =====================================================================================================
ULT = dict(targets=8, sky=36, rows=3, swell=0.32, gather=0.10, born=0.20, settle=0.10, rain=(0.38, 0.50, 0.62, 0.74),
           fall=0.09, aim=0.07, share=0.15, tilt=((22.5, 1), (22.5, -1), (45.0, 1), (0.0, 0)),
           mark=0.80, great=(0.84, 0.98), hush=0.07, great_share=0.4, great_r=260, end=1.6, sink=0.4)
SKY_MARGIN = 90                     # 하늘 줄 양끝이 화면 가장자리에서 떨어진 거리 (px)
SKY_TOP = 210                       # 가장 높은 줄(가운데)이 화면 위에서 내려온 거리 (px)
SKY_ROW_GAP = 64                    # 줄 사이 (px)
SKY_BOW = 150                       # 양끝이 가운데보다 낮은 정도 (활 꼴, px)
SKY_ROW_ALPHA = (0.62, 0.8, 1.0)    # 뒤 줄일수록 옅게 (깊이)
ULT_DIM = 0.62                      # 하늘의 검이 맺히고 쏟아지는 동안의 배경 어둠 (config.ULT_CAST_DIM과 같은 급)
ULT_COLOR = (255, 96, 110)          # 3단계 색 (config.ENHANCE_LEVEL_COLOR[3])
GREAT_SPRITE_H = 908                # 대검 그림 높이 (b1_greatblade, 화면 높이 1080에 가깝다)


class UltDim(wp.ExecDim):
    """궁극기 동안 배경(타일 층)을 어둡게 붙잡아 둔다: hold초까지 가장 어둡고, 그 뒤 fade초에 걷힌다."""

    def __init__(self, hold, fade=0.45):
        super().__init__(color=(10, 2, 10), strength=ULT_DIM, life=hold + fade)
        self.hold, self.fade = hold, fade

    def alpha(self):
        if self.t < self.hold:
            return self.strength * min(1.0, 0.6 + self.t / 0.1)
        return self.strength * max(0.0, 1.0 - (self.t - self.hold) / self.fade)


class BladesUlt(Ultimate):
    # 시전 정지 동안(_start 전)에도 draw가 불린다: 그때 쓸 값 (12/10 사용자 "궁극기 사용시 게임이 꺼진다")
    great_y = None
    fell = False
    waves = 0
    targets = ()
    great = None                     # 대검이 떨어질 적 (없으면 None)
    sky = ()                         # 하늘의 검 (dict, _sky_blades)
    rays = 0                         # 빛줄기를 띄운 검 수 (sky를 떨어질 시각 순으로)
    swelled = False
    marked = False
    gx = gy = 0.0                    # 여섯 자루가 모였다가 갈라져 나가는 점
    cx = cy = 0.0
    floor = 0.0
    top = 0.0
    epoch = -1

    def _cast_fx(self, p):
        """시전 순간: 철파이프·건틀릿 K3와 같은 짧은 정지 + 어둠 + 진홍 폭발 (N-00 페이즈 폭발 시트)."""
        self.nova_name = 'origin-phase'
        self._cast_stop(p)

    def _screen_rect(self):
        """화면 칸 (왼쪽, 아래, 너비, 높이): 카메라가 주인공을 보고 있으면 카메라 칸, 아니면 주인공 둘레 화면 크기."""
        import camera
        left, bottom = camera.to_world(0, 0)
        w, h = config.SCREEN_W, config.SCREEN_H
        if not (left <= self.x0 <= left + w and bottom <= self.y0 <= bottom + h):
            left, bottom = self.x0 - w / 2, self.y0 - h / 2
        return left, bottom, w, h

    def _screen_targets(self):
        """화면 안의 살아 있는 적, 가까운 순 ULT['targets']까지."""
        left, bottom, w, h = self._screen_rect()
        found = []
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            ex, ey = e.center
            if e.alive and left <= ex <= left + w and bottom - 60 <= ey <= bottom + h + 60:
                found.append((math.hypot(ex - self.x0, ey - self.y0), id(e), e))
        return [e for _, _, e in sorted(found)][:ULT['targets']]

    def _great_target(self):
        """대검이 떨어질 적: 보스가 있으면 보스, 아니면 둘레 great_r 안에 다른 대상이 가장 많은 적 (같으면 가까운 쪽)."""
        if not self.targets:
            return None
        boss = [e for e in self.targets if getattr(e, 'BOSS', False)]
        if boss:
            return boss[0]

        def crowd(e):
            ex, ey = e.center
            return sum(1 for o in self.targets if math.hypot(o.center[0] - ex, o.center[1] - ey) <= ULT['great_r'])
        return max(self.targets, key=lambda e: (crowd(e), -math.hypot(e.center[0] - self.x0, e.center[1] - self.y0)))

    def _start(self):
        assets.play_new('b1_ult_swell', 'origin_prison')
        self.epoch = self.weapon.epoch
        self.targets = self._screen_targets()
        self.great = self._great_target()
        left, bottom, w, h = self._screen_rect()
        self.top = bottom + h
        if self.great is not None:
            self.cx, self.cy = self.great.center
            self.floor = self.great.y
        else:
            self.cx, self.cy = self.x0 + self.side * 260, self.y0
            self.floor = self.floor_y
        self.waves = 0
        self.rays = 0
        self.fell = False
        self.swelled = self.marked = False
        self.great_y = None
        self.gx = min(max(self.x0 + (self.side * 120 if self.kind == 'dash' else 0), left + 240), left + w - 240)
        self.gy = self._bow_y(self.gx, left, w, 1) + 10
        self.sky = self._sky_blades(left, w)
        game_world.add_object(UltDim(ULT['great'][1] + ULT['hush'] + 0.1), game_world.LAYER_TILES)
        rig = self.weapon.rig
        if rig.visible():                                           # 여섯 자루가 머리 위 한 점으로 올라가 하늘의 검 무리로 녹아든다
            for k, b in enumerate(rig.blades):
                b.order(('wait', 0.01 * k), ('to', self.gx + (k - 2.5) * 14, self.gy + abs(k - 2.5) * 6, 270, ULT['gather'] - 0.01 * k, 'io'),
                        ('hide', ULT['end'] - ULT['gather'] - 0.12), ('home',), over=True, glow=ULT_COLOR)

    def _bow_y(self, x, left, w, row):
        """하늘 줄 row(0 = 가장 뒤·높은 줄)의 x 자리 높이: 가운데가 높고 양끝이 낮은 활 꼴."""
        s = ((x - left) / w) * 2.0 - 1.0
        return self.top - SKY_TOP - row * SKY_ROW_GAP - s * s * SKY_BOW

    def _sky_blades(self, left, w):
        """하늘의 검 36자루: 화면 가로 전체 활 꼴 세 줄. 모이는 점(gx)에서 가까운 것부터 맺힌다.
        쏟아질 때는 박자마다 정한 기울기(ULT['tilt'])로 대상에 닿도록, 그 기울기에 맞는 자리의 검을 고른다 (자리에서 겨누는 점까지 조금 비켜 난다)."""
        n, rows = ULT['sky'], ULT['rows']
        per = n // rows
        rng = random.Random(int(self.x0) * 31 + int(self.y0))
        slots = []
        for r in range(rows):
            for c in range(per):
                u = (c + (0.5 if r % 2 else 0.0)) / (per - 0.5)
                x = left + SKY_MARGIN + u * (w - 2 * SKY_MARGIN) + rng.uniform(-10, 10)
                slots.append(dict(x=x, y=self._bow_y(x, left, w, r) + rng.uniform(-8, 8), row=r))
        order = sorted(range(n), key=lambda k: abs(slots[k]['x'] - self.gx))
        born0, span = ULT['gather'], ULT['born']
        for rank, k in enumerate(order):
            slots[k]['born'] = born0 + span * rank / max(1, n - 1)
        free = set(range(n))
        waves = len(ULT['rain'])
        per_wave = n // waves
        lo, hi = left + 40, left + w - 40
        for wave in range(waves):
            tilt, sign = ULT['tilt'][wave]
            for j in range(per_wave):
                if self.targets:
                    e = self.targets[(j + wave) % len(self.targets)]
                    ex, ey = e.center
                    bw = max(24.0, e.rect()[2] - e.rect()[0])
                    ox, oy = rng.uniform(-0.28, 0.28) * bw, rng.uniform(-0.15, 0.3) * (ey - e.y)
                    ix, iy = ex + ox, ey + oy
                else:
                    e, ox, oy = None, 0.0, 0.0
                    ix = self.x0 + self.side * (160 + 70 * j) + rng.uniform(-20, 20)
                    iy = self.floor_y + 18
                sg = sign
                for _ in range(2):                                  # 그 기울기로는 화면 밖에서 와야 하면 반대로 기울인다
                    ang = math.radians(270.0 + sg * tilt)
                    dx = math.cos(ang) / -math.sin(ang)
                    if lo <= ix - dx * (self.top - SKY_TOP - iy) <= hi:
                        break
                    sg = -sg
                ang = math.radians(270.0 + sg * tilt)
                dx = math.cos(ang) / -math.sin(ang)                 # 한 칸 내려올 때 옆으로 가는 양
                k = min(free, key=lambda q: abs(slots[q]['x'] - (ix - dx * (slots[q]['y'] - iy))))
                free.discard(k)
                sl = slots[k]
                sl.update(go=ULT['rain'][wave] - ULT['fall'], lx=ix - dx * (sl['y'] - iy), ly=sl['y'], ix=ix, iy=iy,
                          ang=270.0 + sg * tilt, tilt=tilt, sign=sg, e=e, ox=ox, oy=oy, last=None)
        for k in free:                                              # 남는 자루(36이 박자 수로 나누어떨어지지 않을 때): 맺힌 채 대검과 함께 사라진다
            slots[k].update(go=None)
        return sorted(slots, key=lambda b: (b['go'] is None, b['go'] or 0.0))

    def _live(self):
        p = self.weapon.owner
        return p is not None and p.state != 'DEAD' and self.weapon.epoch == self.epoch

    def _step(self, dt):
        import blades_fx
        t = self.time
        if not self._live():
            self._end()
            return
        if not self.swelled and t >= ULT['gather']:
            self.swelled = True
            blades_fx.sheet('b1-ult-swell', self.gx, self.gy)
        while self.rays < len(self.sky) and self.sky[self.rays]['go'] is not None and t >= self.sky[self.rays]['go']:
            b = self.sky[self.rays]
            self.rays += 1
            v = (0.0, 22.5, 45.0).index(b['tilt'])
            blades_fx.sheet('b1-ult-ray', b['ix'], b['iy'], v, flip=b['sign'] > 0)
        rain = ULT['rain']
        while self.waves < len(rain) and t >= rain[self.waves]:
            n = self.waves
            self.waves += 1
            for e in self.targets:
                if e.alive:
                    self._deal(e, ULT['share'], knock=0.0, merge=True, quiet=True)   # 숫자는 적마다 하나로 합쳐 오른다
                    ex, ey = e.center
                    blades_fx.hit(ex, ey, 260 + n * 13)
            assets.play_new('b1_ult_rain', 'origin_blade_hit')
            effects.add_trauma(0.22)
        if not self.marked and t >= ULT['mark']:
            self.marked = True
            blades_fx.sheet('b1-ult-mark', self.cx, self.floor)
            assets.play_new('origin_great_fall', 'throw_critical')
        g0, g1 = ULT['great']
        if t >= g0 and self.great_y is None:
            self.great_y = self.top + 40
        if self.great_y is not None and not self.fell:
            u = min(1.0, (t - g0) / (g1 - g0))
            land = self.floor + 36                                   # 닿기 직전에 멈추는 높이
            self.great_y = land + (self.top + 40 - land) * (1.0 - u * u)
            if t >= g1 + ULT['hush']:
                self.fell = True
                self.great_y = self.floor - GREAT_SPRITE_H * 0.05
                self._great_hit()
        if t >= ULT['end']:
            self._end()

    def impact_time(self):
        return ULT['great'][1] + ULT['hush']

    def _great_hit(self):
        import blades_fx
        import impact_frame
        import postfx
        p = self.weapon.owner
        hit = [e for e in self.targets if e.alive]
        hit += [e for e in self._in_reach_of(self.cx, self.cy, ULT['great_r']) if e not in hit]
        for e in hit:
            if e.alive:
                impact_frame.trigger(p, e, self.cx, slash=False)
                self._deal(e, ULT['great_share'], last=True, knock=config.KNOCK_BIG)
        blades_fx.sheet('b1-ult-great', self.cx, self.floor)
        for e in self.targets:                                      # 다른 대상에도 빛기둥 (화면 전체 심판, 대검보다 가늘다)
            if e is not self.great:
                blades_fx.sheet('b1-ult-beam', e.center[0], e.y)
        blades_fx.sheet('b1-ult-crack', self.cx, self.floor)
        for b in self.sky[::3]:                                     # 몸에 꽂혀 있던 검이 함께 부서진다 (셋에 하나만: 화면이 덮이지 않게)
            if b['go'] is not None:
                x, y = self._stuck_at(b)
                blades_fx.hit(x, y, b['ang'])
        effects.ground_slam(self.cx, self.floor, power=1.8, color=COLOR)
        effects.request_hit_stop(0.1)
        sx, sy = camera_screen(self.cx, self.cy)
        postfx.pulse(sx, sy, strength=1.0, life=0.5)
        self._finale(self.cx, self.cy)

    def _in_reach_of(self, x, y, radius):
        return [e for e in list(game_world.world[game_world.LAYER_ENEMY])
                if e.alive and math.hypot(e.center[0] - x, e.center[1] - y) <= radius]

    def _finale(self, cx, cy):
        effects.add_trauma(0.9)
        self._nova(cx, cy)
        game_world.add_object(wp.FinisherCut(cx, cy, DEEP, self.weapon.owner, start=wp.FinisherCut.T1, slow=(0.36, 0.2),
                                             victims=list(self.struck.values()), ghosts=False, lines=False, speed_lines=False),
                              game_world.LAYER_EFFECT)
        assets.play_new('b1_ult_great', 'origin_great_impact', 'impact_pipe_heavy')    # 대검이 꽂히는 소리
        assets.play_sound('hit_boss_crystal')

    def draw(self):
        if not self.started:
            return
        t = self.time
        self._draw_sky(t)
        if self.great_y is None or (self.fell and t > self.impact_time() + 0.3):
            return
        x, y = int(self.cx) // 2 * 2, int(self.great_y) // 2 * 2
        if not self.fell and t < ULT['great'][1]:                    # 떨어지는 동안 위로 남는 잔상 둘
            for k, a in ((1, 0.34), (2, 0.16)):
                sprites.draw('b1_greatblade', 1, x, y + k * 70 // 2 * 2, 1, alpha=a, outline=False)
        sprites.draw('b1_greatblade', 1, x, y, 1)

    def _stuck_at(self, b):
        """꽂힌 검의 가운데: 적 몸의 맞은 자리에서 칼끝이 조금 더 들어간 곳 (적을 따라 다닌다. 적이 없어지면 마지막 자리)."""
        e = b['e']
        if e is not None and getattr(e, 'alive', False):
            ex, ey = e.center
            ix, iy = ex + b['ox'], ey + b['oy']
        elif b['last'] is not None:
            return b['last']
        else:
            ix, iy = b['ix'], b['iy']
        a = math.radians(b['ang'])
        b['last'] = (ix - math.cos(a) * TIP * 0.55, iy - math.sin(a) * TIP * 0.55)
        return b['last']

    def _draw_sky(self, t):
        """하늘의 검: 모이는 점에서 갈라져 나와 제자리로 -> 그 자리에 떠 있다 -> 겨누는 점으로 비켜 나며 돌아선다 ->
        fall초 안에 대상으로 -> 적 몸(없으면 바닥)에 꽂혀 대검이 꽂힐 때까지 남는다."""
        if not self.sky:
            return
        settle, aim, fall = ULT['settle'], ULT['aim'], ULT['fall']
        gone = self.impact_time() + 0.06
        for b in self.sky:
            born = b['born']
            if t < born or t >= gone:
                continue
            alpha = SKY_ROW_ALPHA[b['row']]
            go = b['go']
            if t < born + settle:
                u = _ease_out((t - born) / settle)
                x, y, ang = self.gx + (b['x'] - self.gx) * u, self.gy + (b['y'] - self.gy) * u, 270.0
                alpha = 1.0
            elif go is None or t < go - aim:
                x, y, ang = b['x'], b['y'], 270.0
            elif t < go:
                u = (t - (go - aim)) / aim
                u = u * u * (3 - 2 * u)
                x, y = b['x'] + (b['lx'] - b['x']) * u, b['y'] + (b['ly'] - b['y']) * u
                ang = 270.0 + (b['ang'] - 270.0) * u
                alpha = alpha + (1.0 - alpha) * u
            elif t < go + fall:
                u = (t - go) / fall
                u = u * u
                a = math.radians(b['ang'])
                ex, ey = b['ix'] - math.cos(a) * TIP, b['iy'] - math.sin(a) * TIP
                x, y, ang = b['lx'] + (ex - b['lx']) * u, b['ly'] + (ey - b['ly']) * u, b['ang']
                alpha = 1.0
            else:
                x, y = self._stuck_at(b)
                ang, alpha = b['ang'], 1.0
            name = f'blades_blade_{v16(ang):02d}'
            if alpha >= 0.99:
                sprites.draw(name, 1, int(x) // 2 * 2, int(y) // 2 * 2, 1)
            else:
                sprites.draw(name, 1, int(x) // 2 * 2, int(y) // 2 * 2, 1, alpha=alpha)


def camera_screen(x, y):
    import camera
    return camera.to_screen(x, y)


def _ult(weapon, kind, ax, ay):
    return BladesUlt(weapon, kind, ax, ay)


# ----- 교체기 '검 날리기' -----
def _strike(p, w):
    import combo
    cx, cy = p.center
    w._pose()
    boost = combo._boost[0]

    def reach(e):
        ex, ey = e.center
        return math.hypot(ex - cx, ey - cy) <= SWAP['range'] * boost
    found = w._targets(reach)
    assets.play_new('origin_volley_out', 'throw_critical')
    if not found:
        ax, ay = w._aim()
        for j, b in enumerate(w.rig.blades):
            a = _deg(ax, ay) + (j - 2.5) * 9
            d = SWAP['whiff'] - TIP
            b.order(('to', cx + math.cos(math.radians(a)) * d, cy + math.sin(math.radians(a)) * d, a, 0.1 + 0.02 * j, 'out'),
                    ('wait', 0.05), ('home',))
        return
    target = min(found, key=lambda e: math.hypot(e.center[0] - cx, e.center[1] - cy))
    ex, ey = target.center
    for j, b in enumerate(w.rig.blades):
        a = _deg(ex - cx, ey - cy) + (j - 2.5) * 14
        sx, sy = ex - math.cos(math.radians(a)) * 30, ey - math.sin(math.radians(a)) * 30
        b.order(('wait', 0.025 * j), ('to', sx, sy, a, 0.09, 'out'), ('wait', 0.08), ('home',))
    w._hit(target, w._damage(SWAP['mult']) * boost, config.GAIN_HIT, w._fx(False), big=True)
    w._shard(ex, ey, _deg(ex - cx, ey - cy))


# ----- 등록 -----
# weapon.py가 끝에서 이 파일을 부를 때 무기 표만 넣는다 (register). player·combo 등은 weapon을 부르는 쪽이라 그때는 아직 덜 읽혔을 수
# 있어서, 그쪽 표는 원형의 검을 처음 만들 때 넣는다 (register_late, 여러 번 불러도 같다).
def register():
    wp.WEAPONS[WID] = Blades
    wp.ULTIMATES[WID] = _ult
    wp.ULT_NAMES[WID] = ULT_NAME
    wp.ULT_COLORS[WID] = COLOR
    wp.ULT_DEEP[WID] = DEEP
    config.CHARGE_PLUNGE.setdefault(WID, dict(mult=LAND['mult'], radius=LAND['radius']))


def register_late():
    import charge
    import combo
    import mutations
    import player
    combo.COLORS[WID] = COLOR
    combo.NAMES[WID] = '검 꽂기'
    combo.STRIKE_NAMES[WID] = '검 날리기'
    combo._STRIKES[WID] = _strike
    charge.CHARGE_POSES[WID] = ('n09_punch', 2)
    getattr(mutations, 'WEAPON_NAMES', {})[WID] = NAME
    # 몸: 맨손 이동 그림이 아직 없어 건틀릿 몸(검은 장갑)을 빌린다. 공격은 맨손 hero6_punch, 궁극기는 hero6_ult
    player.WEAPON_SKIN[WID] = player.WEAPON_SKIN['gauntlet']


register()
