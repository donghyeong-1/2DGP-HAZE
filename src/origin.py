"""최종 보스 '실험체 N-00 원형' (O3, 2026-12-09). 헤이즈 심장을 대신한다.

사용자(2026-12-09): "최종 보스 헤이즈 심장? 이거 없애고 좀 강력한 보스를 구상하자", 무기 "떠다니는 결정 검",
"N-00 원형의 무기랑 이펙트를 빨간색으로 가자 주인공의 각성 상태를 항상 유지하는 듯한 느낌을 주기 위해",
"몸 - 가안으로 하고 페이즈가 증가할수록 결정이 증가하여 나안처럼 변하도록", "검 - 가로 하고 페이즈가 증가하면 결정덩어리들도
활용해서 공격하자", "특정 페이즈에서 보스와 비슷하게 생긴 애들 성별 다르게 해서 총 3 ~ 4명도 등장시켜서 같이 싸우게".
아래 패턴·수치·흐름은 지휘 쪽 설계(docs/opus/TASKS.md 'O3')를 코드로 옮긴 것이다.

흐름: 구역 3 끝방(stage3의 final: origin)에서 아크가 쓰러지면 방 위에서 천천히 내려온다(intro_left). 다 내려오면 등장씬(boss_intro).
몸: 바닥 위 ORIGIN['hover']px에 떠서 미끄러지듯 난다(중력 없음). 자리를 옮기는 것(이동·순간이동·지휘 자리)은 모두 body.fits로
몸이 들어가는지 본다. 높이는 늘 주인공이 선 바닥 높이에 맞춘다(닿지 않는 높이에 머물지 않는다).
검: 결정 검 여섯 자루(Blade)가 몸 뒤에서 돈다. 패턴에 쓰인 검은 자리를 비웠다가 돌아온다(남은 검 수가 화면에서 보인다).
   실행 중 회전 금지라 16방향 그림(sprites.origin_blade)을 고른다.
페이즈: 1(100~70%) 검 / 2(70~40%) 검 + 결정 덩어리, 시작할 때 동료 넷(origin_allies)을 2+2로 부르고 위에서 지휘 /
        3(40% 아래) + 대검·결정 낙하. 전환은 phase 동작(0.8초) 뒤 그림 접두가 바뀐다.
자기 게이지(self_gauge): 패턴을 시작할 때·방벽 동안 오른다. 100%면 오버로드 폭발(burst) 뒤 무릎(KNEEL, 받는 피해 증가), 그 뒤 0%.
패턴 고르기: boss_brain.BossBrain(2연속 상한, 헛친 패턴 피하기, 3초 막힘이면 순간이동 베기, 닿는 패턴 우선).
예고는 적 공격 예고색 노랑(config.FALL_WARN_COLOR, 구운 시트·점), 보스 쪽 빛·궤적·폭발만 진홍.
"""
import math
import random

import assets
import config
import effects
import game_world
import projectile
import room as room_module
import sprites
import options
import origin_fx
import n2_fx
import warn_fx
from body import fit_body, fits
from boss_brain import LEVEL_DY, STALL_LIMIT, BossBrain
from enemy import Enemy

O = config.ORIGIN
T = config.TILE
WARN = config.FALL_WARN_COLOR          # 적 공격 예고 노랑
GAUGE_NAME = '헤이즈 게이지'          # 보스 체력 막대 아래 자기 게이지 이름 (O4 사용자 "헤이즈 게이지로 하자")
BURST_WORD = '오버로드'               # 100%에서 터질 때 뜨는 글: 주인공의 100%와 같은 말 (N-00도 같은 실험체, O4 지휘 쪽 판단)
DEATH_SCENE = 5.0                      # 쓰러지는 장면(마지막 말·결정이 깨짐·몸이 사라짐) 길이. 끝나야 안내와 엔딩 (O3-fix, stage.final_scene_left)
ULT_FREEZE = 0.45                      # N1: 대검·오버로드 시작의 멈춤(초). 멈춘 동안 예고 시간이 흐르지 않아 피할 시간은 줄지 않는다
LIGHT_COLOR = (255, 42, 90)            # 움직이는 빛(L2) 번쩍임 색: 진홍 띠의 밝은 붉음 (tools/fx_o3_origin.py ruby #ff2a5a)
CRIMSON = (255, 58, 84)                # 보스 빛 (밝은 심이 있는 보석 진홍)
PREFIX = {1: 'v6_origin', 2: 'v6_origin_p2', 3: 'v6_origin_p3'}
FRAME_T = {'idle': 0.15, 'move': 0.10, 'hurt': 0.08, 'phase': 0.10, 'kneel': 0.12, 'death': 0.12}
GESTURE_T = 0.08                       # 손동작 한 장 (휘두르기 sweep은 0.06)

# 패턴: 손동작(예고 그림), 처음 쓰는 페이즈, 쓰는 검 수 (돌아와 있어야 고를 수 있다)
PATTERNS = {
    'thrust':     dict(gesture='point',  phase=1, blades=1, name='찌르기'),
    'rain':       dict(gesture='raise',  phase=1, blades=6, name='검 비'),
    'fan':        dict(gesture='sweep',  phase=1, blades=6, name='순간이동 부채 베기'),
    'guard':      dict(gesture='cross',  phase=1, blades=6, name='검 방벽'),
    'prison':     dict(gesture='clench', phase=1, blades=6, name='검 감옥'),
    'volley':     dict(gesture='spread', phase=1, blades=6, name='일제 관통'),
    'pillar':     dict(gesture='clench', phase=2, blades=0, name='결정 기둥'),
    'chunk':      dict(gesture='point',  phase=2, blades=0, name='조각 던지기'),
    'greatblade': dict(gesture='spread', phase=3, blades=0, name='대검'),
    'meteor':     dict(gesture='raise',  phase=3, blades=0, name='결정 낙하'),
    'burst':      dict(gesture='cross',  phase=1, blades=0, name='오버로드 폭발'),
    'qi':         dict(gesture='sweep',  phase=2, blades=6, name='검기 날리기'),     # N1 (2026-12-11) 새 기술
}
WEIGHTS = {1: dict(thrust=3, rain=2, fan=2, guard=1, prison=2, volley=2),
           2: dict(thrust=2, rain=2, fan=2, guard=1, prison=2, volley=2, pillar=3, chunk=3, qi=2),
           3: dict(thrust=2, rain=1, fan=2, guard=1, prison=2, volley=2, pillar=2, chunk=2, greatblade=3, meteor=3, qi=2)}
QI_NEAR, QI_FAR, QI_STEP, QI_EDGE, QI_KEEP = 70, 640, 24, 28, 24   # 검기를 꽂을 자리 찾기 (qi_launch). KEEP: 주인공 바로 위(24px 안)에는 꽂지 않는다
DRAINS = ('fan', 'greatblade', 'qi')         # 게이지를 더 깎는 패턴 (주인공 게이지가 낮으면 덜 고른다)
FX = ('origin-blade-ghost', 'origin-blade-smear', 'origin-blade-launch', 'origin-wake', 'origin-shard-hit', 'origin-blade-dock',
      'origin-great-ghost', 'origin-trail', 'origin-blade-hit', 'origin-vanish', 'origin-appear', 'origin-rain-impact', 'origin-fan',
      'origin-block', 'origin-prison-close', 'origin-gather', 'origin-burst', 'origin-pillar-rise', 'origin-pillar-break',
      'origin-chunk-impact', 'origin-great-impact', 'origin-meteor-impact', 'origin-absorb', 'origin-phase', 'origin-death',
      'origin-summon', 'origin-aura-1', 'origin-aura-2', 'origin-aura-3', 'origin-aura-low',
      'n1-mark', 'n1-column', 'n1-aim', 'n1-prison-warn', 'n1-burst-warn', 'n1-fan-warn', 'n1-charge',   # N1: 예고 시트 (tools/fx_n1.py)
      'n1-qi', 'n1-fan-qi', 'n1-crack', 'n1-dust', 'n1-blade-glow', 'n1-floor-glow', 'n1-pillar', 'n1-burst-ring', 'n1-ash',
      'n1-qi-wave', 'n1-qi-slam', 'n1-qi-scar', 'n1-orbit-glow', 'n1-arc',
      'n2-blade-aura', 'n2-blade-core', 'n2-ribbon', 'n2-bow', 'n2-sparks', 'n2-fold', 'n2-reform', 'n2-stuck', 'n2-pull',   # N2 (tools/fx_n2.py)
      'n2-thorns', 'n2-shaft', 'n2-rise-dust', 'n2-meteor-tail', 'n2-scorch', 'n2-hero-cut', 'n2-ceiling', 'n2-flare', 'n2-cast',
      'n2-qi-warn', 'n2-burst', 'n2-fire', 'n2-cutin', 'n2-cutin-fx')                                                                                    # N1: 공격 연출 (tools/fx_n1_atk.py)


def phase_sets(phase):
    """그 페이즈 몸 그림 세트 이름들."""
    pre = PREFIX[phase]
    return [f'{pre}_{m}' for m in sprites.ORIGIN_MOTIONS if f'{pre}_{m}' in sprites.FRAMES]


def floor_at(room, x, y):
    """(x, y)에서 아래로 처음 만나는 바닥 윗면 (없으면 방 바닥 칸 윗면)."""
    f = projectile.floor_below(room, x, y)
    return f if f is not None else T


def spawn(room, player, prev=None):
    """N-00을 world에 넣고 돌려준다 (stage가 보스로 삼는다). 원경을 어둡고 차가운 결전 방으로 천천히 바꾼다.
    prev: 같은 방에서 먼저 쓰러진 보스(아크). N-00이 내려오는 동안 그 몸을 거둔다 (O4, PrevRemains)."""
    b = Origin(room, player)
    b.prev = prev
    room.set_far(FAR)
    game_world.add_object(b, game_world.LAYER_ENEMY)
    return b


PREV_CLEAR_AT = 1.0      # O4: 내려오기 시작하고 이만큼 뒤 아크의 몸을 거둔다 (아크가 쓰러지는 그림 0.6초를 다 본 뒤)


class PrevRemains:
    """O4 (2026-12-09 사용자 "최종보스 죽고 나면 이전 보스 시체가 나옴"): 앞 보스(아크)의 쓰러진 몸.
    예전에는 아크가 world에 쓰러진 채 남아 N-00 싸움 내내 그려졌고, N-00이 사라진 뒤 그 몸만 보였다.
    이제 N-00이 내려오는 동안 서리처럼 흩어지며(ark-vanish) 진홍 줄기(origin-absorb)로 N-00에게 빨려 들어가고 사라진다.
    아크 자신은 이때 world에서 빠진다."""
    TIME = 1.1

    def __init__(self, body, owner):
        name, n = body._body_frame()
        self.name, self.n = name or 'boss_ark_death', n or 2
        self.x, self.y, self.face = body.x, body.y, body.face_dir
        self.top = body.y + getattr(body, 'hb_h', 150) * 0.5
        self.owner = owner
        self.time = 0.0
        effects.spawn('ark-vanish', self.x, self.y, flip=self.face < 0, duration=0.4)
        effects.spawn('origin-phase', self.x, self.top, duration=0.6)

    def update(self, dt):
        self.time += dt
        if self.time >= self.TIME:
            game_world.remove_object(self)

    def draw(self):
        k = self.time / self.TIME
        alpha = max(0.0, 1.0 - k / 0.45)
        if alpha > 0:
            sprites.draw(self.name, self.n, int(self.x), int(self.y), self.face, alpha=alpha)
        cx, cy = self.owner.body_center()
        x0, y0 = self.x, self.top
        for i in range(9):                               # 몸에서 N-00 가슴까지 휘는 길 위로 진홍 알갱이 (동료 흡수와 같은 줄기)
            u = k * 1.5 - i * 0.07
            if not 0.0 <= u <= 1.0:
                continue
            e = u * u * (3 - 2 * u)
            lift = math.sin(u * math.pi) * (90 + 16 * i)
            x = x0 + (cx - x0) * e + math.sin(u * 6 + i) * 12
            y = y0 + (cy - y0) * e + lift
            effects.draw_loop('origin-absorb', int(x) // 2 * 2, int(y) // 2 * 2, self.time + i * 0.05)


# ----- O4 (2026-12-09) 검 날리기 연출: 사용자 "검 날리는거 빨간색 반투명한 잔상이 남는, 블러효과, 이펙트 등으로 조금더 화려하게" -----
# 검의 실제 움직임(앞 프레임과의 거리)으로 정한다: 날기(fly)·패턴이 쥔 채 휘두름(held: 부채·관통)·돌아옴(return).
# 잔상·빛줄기·출발 터짐은 늘 검이 이미 지나간 자리(검 꼬리 뒤)에만 놓는다: 예고와 판정은 전과 같고, 살아 있는 검은 불투명·밝은 원래 그림,
# 잔상은 진홍 반투명이라 밝기로 갈린다. 시트는 tools/fx_o3_origin.py(O4 절), 그리기는 구운 그림 + 그릴 때의 불투명도만(회전·확대 없음).
BLADE_FX = True                    # 끄면 예전 그대로 (origin-trail 토막만). 비교판·프레임 시간 비교용
GHOST_EVERY = 0.022                # 잔상을 남기는 간격(초)
GHOST_LIFE = 0.3                   # 잔상이 사라지는 데까지 (가까운 것은 진하고 먼 것은 옅고 가늘다)
GHOST_ALPHA = (0.55, 0.34)         # 잔상의 처음 불투명도: 한두 자루가 날 때 / 셋 이상이 함께 날 때 (여섯이 붉은 덩어리가 되지 않게)
GHOST_V = 900.0                    # 이 빠르기(px/s) 넘게 움직일 때 잔상
SMEAR_V = 1500.0                   # 멈춰 있던 검이 이 빠르기를 넘으면 출발: 터짐 + 스미어 프레임
SMEAR_TIME = 0.09                  # 출발 직후 검 대신 늘어난 스미어 그림을 그리는 시간
WAKE_V = 1100.0                    # 이 빠르기 넘게 움직이면 지나간 길에 빛줄기 토막
WAKE_GAP = (58.0, 104.0)           # 빛줄기 토막 사이 거리(px): 고르지 않게
WARP_STEP = 160.0                  # 한 프레임에 이보다 멀리 옮겨지면 순간 자리 옮김(패턴이 자리를 정함): 연출 없음
BURSTS_PER_FRAME = 3               # 한 프레임에 출발 터짐은 이만큼만 (여섯이 한꺼번에 날 때)
WAKE_STRAIGHT = 0.985             # 빛줄기는 거의 곧게 날 때만 (지난 프레임 방향과의 cos, 약 10도 안쪽)
CROWD_SPARSE = 2.2                # 셋 이상이 함께 빠를 때 잔상·빛줄기 간격을 이만큼 넓힌다


def v16(angle_deg):
    return int(round(angle_deg / 22.5)) % 16


def draw_fx_alpha(name, x, y, frame, variant, alpha, glow=0.6):
    """구운 시트의 한 장(variant 줄, frame 번째)을 불투명도 alpha로 그린다 (잔상). 빛 시트는 alpha x glow로 더한다."""
    if alpha <= 0.01:
        return
    import options
    info = effects.sheet_info(name)
    fw, fh = info['frameSize']
    cols, (px, py) = info['columns'], info['pivot']
    sc = info.get('scale', 2)
    i = variant * cols + frame
    img = assets.image(f'effects/{name}.png')
    left, bottom = (i % cols) * fw, img.h - (i // cols + 1) * fh
    dx = int(x - px * sc) // 2 * 2
    dy = int(y - (fh - py) * sc) // 2 * 2
    g = effects.glow_of(name) if glow > 0 else None
    if g is not None:
        gi = assets.image(g)
        k = max(1, img.w // gi.w)
        assets.draw_clip_added(gi, left // k, bottom // k, fw // k, fh // k, dx, dy, '', sc * k,
                               effects.GLOW_ALPHA * glow * alpha * (0.5 if options.reduce_flash else 1.0))
    img.opacify(alpha)
    try:
        assets.draw_clip(img, left, bottom, fw, fh, dx, dy, '', sc)
    finally:
        img.opacify(1.0)


FAR = 'backgrounds/far_origin_core.png'   # 결전 방 원경: 깨진 봉인실 (UX1-2 pixelcore). 그 전 임시 그림은 far_origin.png


# ----------------------------------------------------------------------------------------------------------------
class Blade:
    """떠 있는 결정 검 한 자루. 평소에는 몸 뒤에서 돌고(orbit), 패턴이 자리(move)·날기(fly)·꽂힘(stuck)·돌아옴(return)을 시킨다.
    hurt가 있으면 닿은 주인공이 맞는다 (한 번 날 때 한 번)."""

    def __init__(self, owner, i):
        self.o, self.i = owner, i
        self.x, self.y = owner.orbit_pos(i)
        self.angle = owner.orbit_angle(i)
        self.mode = 'orbit'
        self.tx = self.ty = 0.0
        self.speed = 0.0
        self.vx = self.vy = 0.0
        self.dist = self.range = 0.0
        self.hurt = None
        self.hit_done = False
        self.trail = 0.0
        self.wait = 0.0
        self.on_stop = None
        self.ghosts = []                   # O4: [x, y, 각도, 나이] 지나간 자리의 잔상
        self.ghost_t = 0.0
        self.speed_now = 0.0               # 지난 프레임에 실제로 움직인 빠르기 (px/s)
        self.smear = 0.0                   # 출발 직후 스미어 그림이 남은 시간
        self.wake_d = 0.0
        self.fx_rng = random.Random(97 + i)
        self.wake_gap = self.fx_rng.uniform(*WAKE_GAP)
        self.mv = (1.0, 0.0)               # 지난 프레임의 움직인 방향
        self.last = (self.x, self.y)       # O4: 지난 갱신이 끝난 자리
        self.qis = []                      # N1: 곧게 빨리 난 길마다 검기 꼬리 (origin_fx.QiPath)
        self.tips = []                     # N1-fix: 맴도는 동안 칼끝이 지나온 자리 [(x, y, 시각)] (짧은 잔광)
        self.tip_t = 0.0
        self.rib = []                      # N2: 리본 꼬리 점 [(x, y, 시각, 빠르기)]
        self.folded = False                # N2: 돌아가는 동안 빛줄기로 접혀 있다
        self.spark_t = 0.0

    @property
    def home(self):
        return self.mode == 'orbit'

    def tip(self):
        a = math.radians(self.angle)
        return self.x + math.cos(a) * 42, self.y + math.sin(a) * 42

    def box(self):
        tx, ty = self.tip()
        return (min(self.x, tx) - 16, min(self.y, ty) - 16, max(self.x, tx) + 16, max(self.y, ty) + 16)

    # ----- 명령 -----
    def go(self, x, y, speed, angle=None):
        self.mode, self.tx, self.ty, self.speed = 'move', x, y, speed
        if angle is not None:
            self.angle = angle

    def fly(self, angle, speed, reach, hurt, on_stop=None):
        a = math.radians(angle)
        self.mode, self.angle = 'fly', angle
        self.vx, self.vy = math.cos(a) * speed, math.sin(a) * speed
        self.dist, self.range = 0.0, reach
        self.hurt, self.hit_done, self.on_stop = hurt, False, on_stop

    def back(self, after=0.0):
        self.mode, self.hurt, self.wait = 'return', None, after
        self.folded = False

    def place(self, x, y, angle):
        """패턴이 매 프레임 자리를 정한다 (부채 베기·일제 관통)."""
        self.mode, self.x, self.y, self.angle = 'held', x, y, angle

    # ----- 갱신 -----
    def update(self, dt):
        px, py = self.last                 # 지난 갱신 뒤의 자리: 패턴이 place()로 옮긴 것(일제 관통·부채 베기)까지 움직임으로 친다
        self._move(dt)
        self._fx(dt, px, py)
        self._tip_track(dt)
        if BLADE_FX:
            n2_fx.track(self, dt)                          # N2: 리본 꼬리 점·옆 불티
        self.last = (self.x, self.y)

    def _tip_track(self, dt):
        """N1-fix 서 있을 때의 존재감: 맴도는 검의 칼끝이 지나온 자리를 짧게 남긴다 (페이즈가 오를수록 길다)."""
        if not self.home:
            self.tips = []
            return
        now = self.o.time
        self.tip_t += dt
        if self.tip_t >= origin_fx.TIP_EVERY:
            self.tip_t = 0.0
            self.tips.append((*self.tip(), now))
        life = origin_fx.TIP_LIFE[self.o.phase - 1]
        while self.tips and now - self.tips[0][2] > life:
            self.tips.pop(0)

    def _move(self, dt):
        o = self.o
        if self.mode == 'orbit':
            hx, hy = o.orbit_pos(self.i)
            k = min(1.0, 12.0 * dt)
            self.x += (hx - self.x) * k
            self.y += (hy - self.y) * k
            self.angle = o.orbit_angle(self.i)
        elif self.mode == 'move':
            self._toward(self.tx, self.ty, self.speed * dt)
        elif self.mode == 'return':
            if self.wait > 0:
                self.wait -= dt
                return
            if BLADE_FX and not self.folded:                   # N2: 돌아가기 시작하면 빛줄기로 접힌다
                self.folded = True
                n2_fx.fold(self)
                assets.play_new('z2_blade_return')                 # Z2: 빛줄기로 접혀 돌아가는 소리
                if getattr(self, 'pull_at', None):             # 바닥에 꽂혀 있던 검: 뽑힐 때 파편이 딸려 올라온다
                    n2_fx.pull(*self.pull_at)
                    assets.play_new('z2_blade_pull')               # Z2: 돌에서 뽑히는 소리
                    self.pull_at = None
            hx, hy = o.orbit_pos(self.i)
            self.angle = math.degrees(math.atan2(hy - self.y, hx - self.x)) + 180.0
            if self._toward(hx, hy, O['blade_return'] * dt):
                self.mode = 'orbit'
                self.folded = False
                if BLADE_FX:
                    effects.spawn('origin-blade-dock', self.x, self.y, duration=0.2)     # O4: 몸 둘레 자리에 꽂히는 반짝임
                    n2_fx.reform(self.x, self.y)                                        # N2: 제자리에서 다시 맺힌다
                    assets.play_new('z2_blade_dock')                                    # Z2: 제자리에 끼워지는 작은 소리
            self._trail(dt, O['blade_return'])
        elif self.mode == 'fly':
            step = math.hypot(self.vx, self.vy) * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.dist += step
            self._trail(dt, step / max(dt, 1e-6))
            tx, ty = self.tip()
            if o.break_pillar_at(tx, ty):
                self._stop(tx, ty)
            elif self.dist >= self.range or o.room.tile_at_world(tx, ty) == room_module.SOLID or not (
                    0 <= tx <= o.room.width and 0 <= ty <= o.room.height):
                self._stop(tx, ty)
        if self.hurt is not None and not self.hit_done:
            p = o.player
            if o._player_alive() and p.hit_test(self.box(), o):
                self.hit_done = True
                o.hit_player(self.hurt['damage'], self.hurt.get('net', config.LOSS_DAMAGED), self.hurt.get('tag'))
                self.hit_fx(*self.tip())

    def _stop(self, tx, ty):
        self.vx = self.vy = 0.0
        self.hurt = None
        if self.on_stop is not None:
            cb, self.on_stop = self.on_stop, None
            cb(self, tx, ty)
            return
        self.hit_fx(tx, ty)
        o = self.o
        if o.room.tile_at_world(tx, ty - 10) == room_module.SOLID and o.room.tile_at_world(tx, ty + 14) != room_module.SOLID:
            fy = floor_at(o.room, tx, ty + 14)
            origin_fx.impact(tx, fy, 'small')                                # N1: 바닥에 꽂히면 금·먼지
            n2_fx.stuck(tx, fy, 0.35)                                        # N2: 꽂힌 자리에서 금이 번지고 빛이 샌다
            self.pull_at = (tx, fy)
        assets.play_new('origin_blade_hit', 'hit_crystal')     # S5: N-00 전용 소리 (v6에 없으면 예전에 빌리던 소리)
        self.back(0.12)

    def _toward(self, x, y, step):
        dx, dy = x - self.x, y - self.y
        d = math.hypot(dx, dy)
        if d <= step or d < 1e-6:
            self.x, self.y = x, y
            return True
        self.x += dx / d * step
        self.y += dy / d * step
        return False

    def hit_fx(self, x, y):
        """닿는 순간: O4는 날던 반대쪽으로 튀는 결정 파편(방향 시트), 예전은 X 반짝임."""
        if BLADE_FX:
            effects.spawn('origin-shard-hit', x, y, duration=0.4, variant=v16(math.degrees(math.atan2(self.mv[1], self.mv[0]))))
        else:
            effects.spawn('origin-blade-hit', x, y, duration=0.3)

    def _qi_track(self, dt, px, py):
        """N1: 곧게 빨리 나는 동안(날기·쥔 채 곧게: 찌르기·검 비·관통) 지나간 길에 검기 꼬리. 휘면(부채) 새 길, 느려지면 끝."""
        now = self.o.time
        cur = self.qis[-1] if self.qis and self.qis[-1].end_t is None else None
        mx, my = self.x - px, self.y - py
        step = math.hypot(mx, my)
        v = step / dt if dt > 0 else 0.0
        straight = self.mode == 'fly' or (self.mode == 'held' and self.o.pattern == 'volley')   # 휘두르는 부채는 겹 검기가 맡는다
        if BLADE_FX and straight and v >= origin_fx.QI_MIN_SPEED and step <= WARP_STEP:
            ang = math.degrees(math.atan2(my, mx))
            if cur is not None and abs((ang - cur.ang + 180.0) % 360.0 - 180.0) > 5.0:
                cur.end_t, cur = now, None
            if cur is None:
                flash = self.mode == 'fly' and (self.hurt or {}).get('tag') == 'thrust'
                cur = origin_fx.QiPath(px, py, ang, v, now - dt, flash=flash, faint=self.hurt is None)
                self.qis.append(cur)
            run = math.hypot(self.x - cur.x0, self.y - cur.y0)
            cur.length = max(0.0, run - 18.0)                  # 검 몸 아래까지 (검 그림이 꼬리 끝을 덮는다)
            cur.speed = run / max(now - cur.t0, 1e-3)
        elif cur is not None and dt > 0:
            cur.end_t = now
        if self.qis and self.qis[0].done(now):
            self.qis = [q for q in self.qis if not q.done(now)]

    def _fx(self, dt, px, py):
        """O4: 실제로 움직인 만큼 잔상·출발 터짐·스미어·지나간 길 빛줄기를 남긴다."""
        self._qi_track(dt, px, py)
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
        if self.mode == 'return' and self.folded:          # N2: 접힌 빛은 리본만 (검 그림 잔상·빛줄기 없음)
            self.ghost_t = 0.0
            return
        if not BLADE_FX or self.mode not in ('fly', 'held', 'return') or step > WARP_STEP:
            self.ghost_t = 0.0
            if step > WARP_STEP:
                self.speed_now = 0.0
            return
        bend = 1.0
        if step > 1e-6:
            nx, ny = mx / step, my / step
            bend = nx * self.mv[0] + ny * self.mv[1]       # 지난 프레임 방향과의 cos (휘는 궤적이면 작다)
            self.mv = (nx, ny)
        v = self.speed_now
        if v >= SMEAR_V and was < SMEAR_V * 0.45 and self.mode != 'return':
            self._launch(px, py)
        crowded = self.ghost_alpha() < GHOST_ALPHA[0]          # 셋 이상이 함께 빠르면 잔상·빛줄기를 성기게 (붉은 덩어리가 되지 않게)
        every = GHOST_EVERY * (CROWD_SPARSE if crowded else 1.0)
        if v >= GHOST_V:
            self.ghost_t += dt
            n = 0
            while self.ghost_t >= every and n < 3:
                self.ghost_t -= every
                n += 1
                f = 1.0 - (n - 1) * 0.5                     # 이 프레임 안에서 지나온 자리
                self.ghosts.append([px + mx * f * 0.5, py + my * f * 0.5, self.angle, 0.0])
        if v >= WAKE_V and bend < WAKE_STRAIGHT:
            self.wake_d = 0.0                              # 휘며 도는 검(부채 베기)은 곧은 빛줄기 대신 잔상만
        elif v >= WAKE_V:
            self.wake_d += step
            if self.wake_d >= self.wake_gap:
                self.wake_d = 0.0
                self.wake_gap = self.fx_rng.uniform(*WAKE_GAP) * (CROWD_SPARSE if crowded else 1.0)
                ux, uy = self.mv
                side = self.fx_rng.uniform(-7, 7)
                x = self.x - ux * 34 - uy * side                # 검 꼬리 뒤 (지나간 자리)에서 뒤로 뻗는다
                y = self.y - uy * 34 + ux * side
                shape = self.fx_rng.randrange(3)
                effects.spawn('origin-wake', x, y, duration=self.fx_rng.uniform(0.22, 0.34),
                              variant=v16(math.degrees(math.atan2(uy, ux))) * 3 + shape)

    def _launch(self, px, py):
        """출발: 검 꼬리에서 터짐(한 프레임에 BURSTS_PER_FRAME개까지) + 스미어 프레임. 찌르기는 지나온 쪽으로 번지는 블러도."""
        o = self.o
        self.smear = SMEAR_TIME
        if getattr(o, '_burst_frame', None) != o.time:
            o._burst_frame, o._burst_n = o.time, 0
        if o._burst_n >= BURSTS_PER_FRAME:
            return
        o._burst_n += 1
        ux, uy = self.mv
        tx, ty = px - ux * 30, py - uy * 30
        effects.spawn('origin-blade-launch', tx, ty, duration=0.3, variant=v16(math.degrees(math.atan2(uy, ux))))
        if self.mode == 'fly' and (self.hurt or {}).get('tag') == 'thrust':
            game_world.add_object(effects.BlurSmear(tx, ty, CRIMSON, None, life=0.2, reach=180, lines=False, along=(-ux, -uy)),
                                  game_world.LAYER_EFFECT)

    def ghost_alpha(self):
        fast = sum(1 for b in self.o.blades if b.speed_now >= GHOST_V)
        return GHOST_ALPHA[0] if fast <= 2 else GHOST_ALPHA[1]

    def draw_ghosts(self):
        if BLADE_FX:
            if self.o.pattern == 'rain' and self.mode == 'fly' and self.o.state == 'ATTACK':
                n2_fx.draw_shaft(self.x, self.y + 30, self.y + 520, self.o.time)   # N2 검 비: 떨어지는 검 위 세로 빛줄기
            n2_fx.draw_ribbon(self)                        # N2: 끊기지 않는 리본 꼬리 (검기 꼬리·잔상보다 뒤)
        for q in self.qis:                                 # N1: 검기 꼬리는 잔상보다도 뒤
            origin_fx.draw_qi(q, self.o.time)
        if not self.ghosts:
            return
        base = self.ghost_alpha()
        for x, y, ang, age in self.ghosts:
            k = age / GHOST_LIFE
            draw_fx_alpha('origin-blade-ghost', x, y, 0 if k < 0.34 else 1 if k < 0.67 else 2, v16(ang), base * (1.0 - k) ** 1.2)

    def _trail(self, dt, speed):
        if BLADE_FX:
            return                                         # O4: 같은 토막을 같은 간격으로 놓던 궤적 대신 _fx의 빛줄기
        if speed < 700:
            return
        self.trail += speed * dt
        while self.trail >= 34:
            self.trail -= 34
            v = int(round(self.angle / 22.5)) % 16
            effects.spawn('origin-trail', self.x, self.y, duration=0.22, variant=v)

    def draw(self):
        if self.mode in ('stuck', 'gone'):
            return
        if self.smear > 0 and BLADE_FX:                    # O4: 출발 직후는 진행 반대쪽으로 늘어난 스미어 그림
            k = 0.25 if self.smear > SMEAR_TIME * 0.5 else 0.75
            effects.draw_sheet_frame('origin-blade-smear', int(self.x) // 2 * 2, int(self.y) // 2 * 2, k, variant=v16(self.angle))
            # 검 그림은 그 위에 그대로: 여럿이 한꺼번에 날아도 살아 있는 검은 파란 윤곽으로 늘 가장 또렷하다
        if self.home:
            origin_fx.draw_tip_glow(self, self.o.time)       # N1-fix: 칼끝 잔광 (움직인 만큼) / 서 있으면 칼끝의 희미한 빛
        if BLADE_FX and self.mode == 'return' and self.folded:
            n2_fx.draw_folded(self)                        # N2: 빛줄기로 접혀 돌아가는 중 (검 그림 없음)
            return
        k = self.o.blade_charge(self)
        dx = dy = 0
        if k > 0:                                          # N1 모음: 예고 동안 검이 달아오르고 막바지에 떤다
            origin_fx.blade_gather(self, k, self.o.time)
            dx, dy = origin_fx.tremble(k, self.o.time, self.i)
        x, y = int(self.x) // 2 * 2 + dx, int(self.y) // 2 * 2 + dy
        if BLADE_FX:
            n2_fx.draw_under(self, x, y)                   # N2: 검 몸을 감싸는 진홍 불길 (늘 켜져 있다)
        sprites.draw(sprites.origin_blade(self.angle), 1, x, y, 1)
        if BLADE_FX:
            n2_fx.draw_over(self, x, y)                    # N2: 심의 박동
            n2_fx.draw_bow(self)                           # N2: 나는 검 앞머리의 공기 원뿔


# ----------------------------------------------------------------------------------------------------------------
class Origin(BossBrain, Enemy):
    BOSS, SPREAD, FLOATS = True, False, True
    title = '실험체 N-00 원형'
    pullable = False
    MUSIC = 'ark'                                   # 전용 곡이 꺼졌거나 없을 때 (Z1)
    MUSIC_PHASES = ('origin_p1', 'origin_p2', 'origin_p3')   # Z1: 페이즈마다 한 판 (같은 자리에서 넘어간다, play_mode.music_for)
    MUSIC_END = 'origin_end'                        # Z1: 쓰러지면 끝 곡 (한 번만)

    def __init__(self, room, player, x=None):
        x = room.width / 2 if x is None else x
        super().__init__('origin', x, 0.0, room, player)
        self.machine.add_states(['SHIFT', 'KNEEL', 'COMMAND'])
        self.floor_y = floor_at(room, x, room.height - T)
        self.y = self.floor_y + O['hover'] + O['intro_drop']
        self.intro_left = O['intro']
        self.face_dir = -1 if player.x < x else 1
        self.phase = 1
        self.qi_owed = False                     # N1-fix: 2·3페이즈에 들어서면 검기 한 번을 꼭 쓴다 (페이즈를 여는 기술)
        self.time = self.anim_time = self.state_time = self.dead_time = 0.0
        self.hurt_t = 9.0
        self.self_gauge = 0.0
        self.pattern = 'thrust'
        self.pd = {}
        self.count = 0
        self.cooldown = 1.0
        self.hidden = False
        self.commanding = False
        self.command_done = False
        self.command_left = O['command_every']
        self.command_next = 'thrust'
        self.allies = []
        self.wave = 0                    # 지금 나와 있는 동료 무리 (O['ally_waves'])
        self.wave_wait = 0.0
        self.revive_used = False
        self.alt = self.floor_y            # 떠 있을 바닥 높이 (주인공이 선 바닥을 천천히 따라간다)
        self.next_phase = None
        self.rng = random.Random(23)
        self.blades = [Blade(self, i) for i in range(6)]
        self.pillars = []                  # 서 있는 결정 기둥 (origin_hazards.Pillar)
        self.warmed = 0
        self.prev = None                   # O4: 거둘 앞 보스의 몸 (spawn이 넣는다)
        self.brain_init()

    # ----- 조회 -----
    @property
    def prefix(self):
        return PREFIX[self.phase]

    def body_center(self):
        return self.x, self.y + self.hb_h * 0.55

    def orbit_angle(self, i):
        """검 i가 몸 둘레에서 놓인 각도 = 칼끝이 바깥을 향하는 각도(도)."""
        spin = O['orbit_speed'] * (6.0 if self.state == 'ATTACK' and self.pattern == 'guard' else 1.0)
        if self.commanding:
            spin *= 3.0
        return (90.0 + i * 60.0 + self.time * spin) % 360.0

    def orbit_pos(self, i):
        a = math.radians(self.orbit_angle(i))
        guard = self.commanding or (self.state == 'ATTACK' and self.pattern == 'guard')
        r = O['orbit_r'] * (0.62 if guard else 1.0) + 6 * math.sin(self.time * 1.7 + i)
        if self.state == 'SHIFT' and BLADE_FX:            # N2 페이즈 전환: 검이 한꺼번에 펼쳐진다 (그림만, 패턴은 쉬는 동안)
            r *= n2_fx.shift_radius(self.state_time)
        cx, cy = self.x, self.y + O['orbit_cy']
        return cx + math.cos(a) * r, cy + math.sin(a) * r * 0.82

    def blades_ready(self):
        return sum(1 for b in self.blades if b.home)

    def ready_blades(self, n):
        return [b for b in self.blades if b.home][:n]

    def _player_alive(self):
        return self.player.state != 'DEAD'

    def player_floor(self):
        p = self.player
        return floor_at(self.room, p.x, p.y + 4)

    def hover_y(self, x=None):
        return self.alt + O['hover']

    def dmg_mult(self):
        if self.commanding:
            return O['command_mult']
        if self.state == 'KNEEL':
            return O['kneel_mult']
        return 1.0

    def guarding(self):
        return self.state == 'ATTACK' and self.pattern == 'guard'

    def _blocks(self, from_x):
        """검 방벽이 이 공격을 막는가: 앞에서 오고 위가 아니면 막는다 (등 뒤·위에서는 맞는다)."""
        if not self.guarding():
            return False
        p = self.player
        if p.y - self.y >= O['guard_above']:
            return False
        sx = from_x if from_x is not None else p.x
        return (sx - self.x) * self.face_dir > 0

    # ----- 피해 -----
    def take_damage(self, damage, from_x=None, knock=1.0):
        if not self.alive or self.intro_left > 0 or self.hidden:
            return False
        if self._blocks(from_x):
            cx, cy = self.body_center()
            effects.spawn('origin-block', cx + self.face_dir * 40, cy, flip=self.face_dir < 0, duration=0.3)
            assets.play_new('origin_guard_block', 'chain_clash')
            self.self_gauge = min(100.0, self.self_gauge + O['guard_block_gain'])
            return False
        dealt = damage * self.dmg_mult()
        floor_hp = 0.0                                            # 페이즈 경계에서 멈춘다: 한 방으로 페이즈(동료)를 건너뛰지 않는다
        if self.phase < 3:
            floor_hp = self.max_hp * O['phases'][self.phase - 1]
        self.hp = max(floor_hp, self.hp - dealt)
        self.flash = config.ENEMY_HIT_FLASH
        self.hurt_t = 0.0
        if self.state != 'KNEEL':
            self.self_gauge = min(100.0, self.self_gauge + dealt * O['self_hit_gain'])
        import drama
        drama.damage_number(self, max(1, round(dealt)), self.player)
        if self.hp <= 0 and self.phase == 3:
            self._die()
            return True
        assets.play_new('z2_hurt', 'hit_boss_crystal')               # Z2: N-00 전용 맞는 소리 (다른 보스는 hit_boss_crystal 그대로)
        return False

    def hold(self, seconds):              # 사슬에 걸려도 묶이지 않는다
        pass

    def pull_step(self, dx):
        return 0.0

    def hit_player(self, damage, net=config.LOSS_DAMAGED, tag=None):
        """주인공을 때린다. net = 맞았을 때 최종 게이지 변화. 게이지를 더 깎는 것은 주인공 게이지가 drain_floor 이상일 때만
        (E2 '게이지 처형 막기'), 올리는 것은 burst_cap을 넘기지 않는다 (N-00의 공격으로 주인공이 오버로드되지 않는다)."""
        p = self.player
        g = p.gauge.value
        if net < config.LOSS_DAMAGED and g < O['drain_floor']:
            net = config.LOSS_DAMAGED
        if net > config.LOSS_DAMAGED:
            net = max(config.LOSS_DAMAGED, min(net, O['burst_cap'] - g))
        open_ = p.state != 'DEAD' and p.invuln_left <= 0
        hp0 = p.hp
        p.take_hit(damage, gauge_delta=projectile._gauge_delta(net), source=self)
        if BLADE_FX and open_ and (options.test_mode or p.invuln_left > 0 or p.hp < hp0):
            n2_fx.hero_cut(p, self.x)                                    # N2: 몸 위로 진홍 베인 줄
            assets.play_new('z2_hero_cut')                               # Z2: 진홍 칼에 베이는 소리 (주인공 맞음 소리 위에)

    # ----- 갱신 -----
    def update(self, dt):
        self.time += dt
        self.anim_time += dt
        self.state_time += dt
        self.hurt_t += dt
        self.flash = max(0.0, self.flash - dt)
        self.cooldown = max(0.0, self.cooldown - dt)
        if not self.alive:
            self.dead_time += dt
            self._st_dead(dt)
            for b in self.blades:
                b.update(dt)
            return
        self.room.step_far(dt)
        if self.intro_left > 0:
            if self.intro_left >= O['intro']:
                assets.play_new('z2_descend')                     # Z2: 방 위에서 내려오는 2.5초 (끝에 origin_roar)
            self.intro_left = max(0.0, self.intro_left - dt)
            if self.prev is not None and O['intro'] - self.intro_left >= PREV_CLEAR_AT:
                self._clear_prev()
            k = self.intro_left / O['intro']
            self.y = self.floor_y + O['hover'] + O['intro_drop'] * k * k
            for b in self.blades:
                b.update(dt)
            if self.intro_left <= 0:
                self._arrived()
            return
        if BLADE_FX and self.phase >= 3 and getattr(self, '_n2_edge', None) is None:
            self._n2_edge = n2_fx.edge(self)                   # N2: 3페이즈는 재가 날리고 배경 쪽 빛이 숨 쉰다 (N2-fix: 가장자리 아님)
        self._track_alt(dt)
        self.brain_tick(dt)
        getattr(self, '_st_' + self.state.lower())(dt)
        for b in self.blades:
            b.update(dt)
        self._tick_allies(dt)

    def _clear_prev(self):
        """앞 보스의 몸을 거둔다: world에서 빼고 흩어져 빨려 드는 자리(PrevRemains)를 둔다."""
        prev, self.prev = self.prev, None
        if prev in game_world.world[game_world.LAYER_ENEMY]:
            game_world.remove_object(prev)
            game_world.add_object(PrevRemains(prev, self), game_world.LAYER_EFFECT)

    def finish_intro(self):
        """테스트·촬영용: 내려오기를 바로 끝낸다."""
        if self.prev is not None:
            self._clear_prev()
        self.intro_left = 0.0
        self.y = self.floor_y + O['hover']
        for bl in self.blades:
            bl.x, bl.y = self.orbit_pos(bl.i)
        self._arrived()

    def _arrived(self):
        assets.play_new('origin_roar', 'ark_roar')
        effects.add_trauma(0.6)
        effects.spawn('origin-appear', self.x, self.y, duration=0.4)
        self.see()
        self.state_time = 0.0
        self.alt = self.floor_y

    def brain_tick(self, dt):
        """떠 있는 몸의 막힘: 쫓는 중 쿨다운이 끝났는데 고를 패턴이 없어 3초 넘게 서성였다."""
        if self.state == 'CHASE' and self.cooldown <= 0 and abs(self.x - self._stall_x) < 2.0:
            self.stall_time += dt
        elif self.state != 'CHASE' or self.cooldown > 0:
            self.stall_time = 0.0
        self._stall_x = self.x

    def _track_alt(self, dt):
        """떠 있을 높이: 주인공이 선 바닥을 따라간다 (뛰는 동안은 그대로). 지휘 중에는 쓰지 않는다."""
        p = self.player
        if getattr(p, 'on_ground', True):
            self.alt = self.player_floor()

    # ----- 상태: 쫓기 (패턴 사이) -----
    def _st_idle(self, dt):
        self.see()

    def _st_chase(self, dt):
        p = self.player
        if not self._player_alive():
            self._glide(self.x, self.hover_y(), dt, 0.4)
            return
        self._check_phase()
        if self.next_phase is not None:
            self._begin_shift()
            return
        self.face_dir = 1 if p.x >= self.x else -1
        tx = self._keep_x()
        self._glide(tx, self.hover_y(), dt)
        if self.cooldown <= 0:
            name = self._choose_pattern()
            if name is not None:
                self.start_pattern(name)

    def _keep_x(self):
        p = self.player
        lo, hi = O['keep']
        d = self.x - p.x
        side = 1 if d >= 0 else -1
        if abs(d) > hi:
            tx = p.x + side * hi
        elif abs(d) < lo:
            tx = p.x + side * lo
            if not (2 * T <= tx <= self.room.width - 2 * T):
                tx = p.x - side * lo
        else:
            tx = self.x
        tx += math.sin(self.time * 0.9) * 26                       # 숨 쉬듯 조금씩 흔들린다
        return min(max(tx, 2 * T), self.room.width - 2 * T)

    def _glide(self, tx, ty, dt, speed_k=1.0):
        """(tx, ty)로 미끄러진다. 몸이 들어가지 않는 쪽으로는 가지 않는다 (fits)."""
        speed, acc = O['speed'] * speed_k, O['accel']
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        want = (dx / d * min(speed, d * 5), dy / d * min(speed * 1.6, d * 6)) if d > 1e-3 else (0.0, 0.0)
        self.vx += max(-acc * dt, min(acc * dt, want[0] - self.vx))
        self.vy += max(-acc * 1.6 * dt, min(acc * 1.6 * dt, want[1] - self.vy))
        self._move(self.vx * dt, self.vy * dt)

    def _move(self, mx, my):
        w, h = self.hb_w, self.hb_h
        if not fits(self.room, self.x, self.y, w, h):
            spot = fit_body(self.room, self.x, self.y, w, h, grounded=False, max_dist=400)
            if spot is not None:
                self.x, self.y = spot
            return
        if mx and fits(self.room, self.x + mx, self.y, w, h):
            self.x += mx
        else:
            self.vx = 0.0
        if my and fits(self.room, self.x, self.y + my, w, h):
            self.y += my
        else:
            self.vy = 0.0

    # ----- 패턴 고르기 -----
    def _choose_pattern(self):
        if self.self_gauge >= 100:
            return 'burst'
        if self.commanding:
            return None
        if self.count == 0:
            return 'thrust' if not self.sight_blocked() else 'rain'      # 첫 패턴: 검 한 자루씩 (무엇을 하는 보스인지)
        return self._pick(self._options())

    def _options(self):
        if self.stall_time >= STALL_LIMIT and self.fan_spot() is not None and self.blades_ready() >= 6:
            return {'fan': 1}
        ready = self.blades_ready()
        if (self.qi_owed and ready >= PATTERNS['qi']['blades'] and self.history[-1:] != ['qi']
                and self._reaches('qi')):                            # 페이즈를 여는 검기: 자리가 없거나 검이 덜 돌아왔으면 다음 고르기로 미룬다
            return {'qi': 1}
        opts = {}
        for name, w in WEIGHTS[self.phase].items():
            if PATTERNS[name]['blades'] <= ready:
                opts[name] = w
        if not opts:
            opts = {n: w for n, w in WEIGHTS[self.phase].items() if PATTERNS[n]['blades'] == 0} or {'thrust': 1}
        if ready < len(self.blades) and set(opts) <= set(self.history[-1:]):
            return {}                                                # 검이 덜 돌아와 같은 패턴밖에 없다: 돌아올 때까지 기다린다 (찌르기만 잇달지 않게)
        d, dy = self.rel()
        if d < O['near'] and abs(dy) < LEVEL_DY:                     # 바짝 붙었다: 순간이동 베기·방벽·감옥
            for n, k in (('fan', 2), ('guard', 1), ('prison', 1)):
                if n in opts:
                    opts[n] += k
        if self.sight_blocked():                                     # 벽 너머: 곧게 나는 것은 빼고 위에서 떨어지는 것
            for n in ('thrust', 'volley', 'chunk'):
                opts.pop(n, None)
            for n in ('rain', 'meteor', 'pillar'):
                if n in opts:
                    opts[n] += 2
        if self.player.gauge.value <= O['low_gauge']:                # 게이지가 낮다: 깎는 패턴을 덜
            for n in DRAINS:
                if n in opts:
                    opts[n] *= 0.3
        if 'fan' in opts and self.fan_spot() is None:
            opts.pop('fan')
        if 'guard' in opts and self.history[-1:] == ['guard']:
            opts.pop('guard')
        if 'qi' in opts and not self._reaches('qi'):                 # 검기는 주인공 바닥을 탄다: 꽂을 자리가 없으면 뺀다
            opts.pop('qi')
        return self._balanced(opts)

    def _reaches(self, name):
        if name in ('thrust', 'volley', 'chunk'):
            return not self.sight_blocked()
        if name == 'fan':
            return self.fan_spot() is not None
        if name in ('rain', 'meteor', 'greatblade', 'pillar', 'prison'):
            return True
        if name == 'qi':
            return self.qi_launch() is not None
        if name == 'burst':
            cx, cy = self.body_center()
            px, py = self.player.center
            return math.hypot(px - cx, py - cy) <= O['burst_r']
        return False                                                 # 방벽은 막기만 한다

    def sight_blocked(self):
        cx, cy = self.body_center()
        px, py = self.player.center
        return self.room.line_blocked(cx, cy, px, py)

    def rel(self):
        return abs(self.player.x - self.x), self.player.y - self.y

    # ----- 자리 -----
    def fan_spot(self):
        """순간이동 부채 베기 자리: 주인공 등 뒤(없으면 앞) fan_gap, 주인공이 선 바닥 높이에 떠서, 몸이 들어가고(fits)
        주인공 몸과 겹치지 않으며 주인공 사이에 벽이 없는 곳. 없으면 None."""
        p = self.player
        pf = self.player_floor()
        y = pf + O['hover']
        w, h = self.hb_w, self.hb_h
        prect = p.rect()
        for side in (-(p.face_dir or 1), p.face_dir or 1):
            for extra in (0, 30, -30, 60):
                x = p.x + side * (O['fan_gap'] + extra)
                if not (1.5 * T <= x <= self.room.width - 1.5 * T):
                    continue
                if not fits(self.room, x, y, w, h):
                    continue
                if abs(floor_at(self.room, x, y) - pf) > 4:          # 발판 끝 너머 허공에 나타나지 않는다
                    continue
                if projectile.overlap((x - w / 2, y, x + w / 2, y + h), prect):
                    continue
                if self.room.line_blocked(x, y + h * 0.5, p.x, p.y + 54):
                    continue
                return x, y
        return None

    def command_spot(self):
        """지휘 자리: 방 가운데, 방 아래 바닥에서 command_height 위. 몸이 들어가는 가장 가까운 곳.
        (처음에는 위에서 처음 만나는 바닥(가운데 높은 발판) 기준이라 천장에 붙어 화면 위 끝에 잘렸다)"""
        x = self.room.width / 2
        y = floor_at(self.room, x, 2 * T + 4) + O['command_height']
        return fit_body(self.room, x, y, self.hb_w, self.hb_h, grounded=False, max_dist=600) or (self.x, self.y)

    # ----- 패턴 실행 -----
    def _n2_ghost(self, life, delay=0.0):
        """N2: 순간 이동·큰 동작의 몸 잔상 (진홍 실루엣, 그림만)."""
        if not BLADE_FX:
            return
        game_world.add_object(effects.BodyGhost(self._frame(), int(self.x) // 2 * 2, int(self.y) // 2 * 2, self.face_dir,
                                                CRIMSON, 0.55, life=life, delay=delay), game_world.LAYER_EFFECT)

    def start_pattern(self, name):
        """패턴을 시작한다 (ATTACK). 테스트는 이것으로 패턴을 강제한다."""
        self.pattern = name
        self.pd = {}
        self.count += 1
        self.vx = self.vy = 0.0
        if self.state != 'CHASE':
            self.to_CHASE()
        self.engage()
        if name != 'burst':
            self.self_gauge = min(100.0, self.self_gauge + O['self_gain'].get(name, 0))
        getattr(self, '_start_' + name)()
        if BLADE_FX and not self.hidden and name != 'fan':
            n2_fx.cast(self, floor_at(self.room, self.x, self.y + 4))     # N2: 기술을 쓸 때 발밑에서 치솟는 기운

    def on_attack_start(self):
        super().on_attack_start()
        self.state_time = 0.0
        self.attack_time = 0.0
        if self.player.x != self.x:
            self.face_dir = 1 if self.player.x > self.x else -1

    def _wm(self):
        return O['windup_mult'][self.phase]

    def blade_charge(self, blade):
        """N1 모음: 이 검이 지금 예고 중인 공격에 쓰이면 그 예고의 진행 0~1, 아니면 0."""
        if self.state != 'ATTACK' or not self.alive:
            return 0.0
        t, wm, pd, name = self.attack_time, self._wm(), self.pd, self.pattern

        def k(a, d):
            return max(0.0, min(1.0, (t - a) / max(d, 1e-3))) if t >= a else 0.0
        if name == 'thrust':
            gap, aim = O['thrust_gap'] * wm, O['thrust_aim'] * wm
            for i, b in enumerate(pd.get('blades', ())):
                if b is blade and i >= pd['launched']:
                    t0 = 0.2 + i * gap
                    return k(t0, aim) if t < t0 + aim else 0.0
            return 0.0
        if name in ('rain', 'prison', 'volley', 'qi') and blade not in pd.get('blades', ()):
            return 0.0
        if name == 'rain':
            end = O['rain_rise'] + O['rain_warn'] * wm
            return k(0.0, end) if t < end else 0.0
        if name == 'prison':
            return k(O['prison_form'], O['prison_warn'] * wm) if not pd.get('closed') else 0.0
        if name == 'volley':
            if 't0' not in pd:
                return 0.0
            st, kk = self.volley_phase(t)
            return kk if st == 'align' else 0.0
        if name == 'fan':
            if not blade.home or pd.get('struck'):
                return 0.0
            return k(O['fan_vanish'], O['fan_appear'] * wm)
        if name == 'qi':
            return k(0.0, O['qi_warn'] * wm) if not pd.get('fired') else 0.0
        return 0.0

    def _windup_time(self):
        """지금 패턴의 예고 시간 = 시작부터 처음 맞을 수 있는 때까지(초). 일반 적처럼 이 값을 읽는 것(봇의 피하기 등)이 쓴다."""
        wm = self._wm()
        name = self.pattern
        return {'thrust': 0.2 + O['thrust_aim'] * wm, 'rain': O['rain_rise'] + O['rain_warn'] * wm,
                'fan': O['fan_vanish'] + O['fan_appear'] * wm, 'prison': O['prison_form'] + O['prison_warn'] * wm,
                'volley': O['volley_align'] * wm, 'pillar': O['pillar_warn'] * wm, 'chunk': O['chunk_flight'] + 0.2,
                'greatblade': O['great_warn'] * wm + 0.25, 'meteor': O['meteor_warn'] * wm + 0.3,
                'burst': O['burst_warn'], 'qi': O['qi_warn'] * wm}.get(name, 99.0)

    def _st_attack(self, dt):
        self.attack_time += dt
        if getattr(self, '_run_' + self.pattern)(self.attack_time, dt):
            self._end_pattern()

    def _end_pattern(self, whiff=None):
        name = self.pattern
        if whiff is None:
            whiff = self.pd.get('whiff', False)
        self.note_end(name, whiff)
        self.hidden = False
        self.cooldown = O['cooldown'][self.phase] * self.rng.uniform(0.9, 1.15)
        if name == 'burst':
            self._begin_kneel()
            return
        self.recover()
        if self.commanding:
            self.to_COMMAND()
            self.state_time = 0.0
        self._check_phase()

    # 1. 찌르기: 검이 한 자루씩 주인공을 겨눈다 (끝 lock초는 방향 고정, 점선이 빨리 깜빡인다) -> 곧게 날아간다
    def _start_thrust(self):
        n = 1 if self.commanding else O['thrust_count'][self.phase - 1]
        self.pd = dict(blades=self.ready_blades(n), aims=[None] * n, launched=0)
        assets.play_sound('warn_low')

    def _thrust_station(self, k):
        cx, cy = self.body_center()
        return cx + self.face_dir * (70 + 26 * (k % 2)), cy + 60 + 46 * ((k % 3) - 1)

    def _run_thrust(self, t, dt):
        pd = self.pd
        aim, lock, gap = O['thrust_aim'] * self._wm(), O['thrust_lock'], O['thrust_gap'] * self._wm()
        px, py = self.player.center
        for k, b in enumerate(pd['blades']):
            t0 = 0.2 + k * gap
            if t < t0 or k < pd['launched']:
                continue
            sx, sy = self._thrust_station(k)
            if t < t0 + aim:
                if t < t0 + aim - lock or pd['aims'][k] is None:
                    pd['aims'][k] = math.degrees(math.atan2(py - sy, px - sx))
                    if t >= t0 + aim - lock:
                        assets.play_sound('warn_high')
                b.go(sx, sy, 1800.0, pd['aims'][k])
                continue
            if k == pd['launched']:
                pd['launched'] += 1
                b.x, b.y = sx, sy
                b.fly(pd['aims'][k], O['thrust_speed'], O['thrust_range'], dict(damage=O['thrust_damage'], tag='thrust'))
                origin_fx.line_flash(sx, sy, pd['aims'][k], self._ray(sx, sy, pd['aims'][k], O['thrust_range']))   # N1
                assets.play_new('origin_blade_fly', 'swing_critical')
                effects.add_trauma(0.12)
        return pd['launched'] >= len(pd['blades']) and t >= 0.2 + (len(pd['blades']) - 1) * gap + aim + 0.25

    def _ray(self, x, y, ang, reach):
        """(x, y)에서 ang 방향으로 벽 칸·방 밖까지의 거리 (최대 reach)."""
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        d = 0.0
        while d < reach:
            tx, ty = x + ca * d, y + sa * d
            if not (0 <= tx <= self.room.width and 0 <= ty <= self.room.height) or self.room.tile_at_world(tx, ty) == room_module.SOLID:
                break
            d += 16.0
        return d

    def thrust_aims(self):
        """그리기·테스트: 지금 겨누는 (검, 각도, 고정됐나) 목록."""
        out = []
        if self.state != 'ATTACK' or self.pattern != 'thrust':
            return out
        t = self.attack_time
        aim, lock, gap = O['thrust_aim'] * self._wm(), O['thrust_lock'], O['thrust_gap'] * self._wm()
        for k, b in enumerate(self.pd['blades']):
            t0 = 0.2 + k * gap
            if t0 <= t < t0 + aim and self.pd['aims'][k] is not None and k >= self.pd['launched']:
                out.append((b, self.pd['aims'][k], t >= t0 + aim - lock))
        return out

    # 2. 검 비: 검이 위로 올라 표시된 자리 위에 선다 -> 차례로 내리꽂힌다 -> 꽂힌 검은 잠시 남는다
    def _start_rain(self):
        import origin_hazards as hz
        p = self.player
        xs = self._spread_xs(p.x, 6, O['rain_spacing'], self.rng.choice((-1, 1)))
        top = min(self.room.height - 1.2 * T, max(p.y, self.y) + 620)
        drops = []
        for x in xs:
            land = floor_at(self.room, x, p.y + 40)            # 주인공 발 높이의 바닥 (위의 한쪽 발판은 뚫고 떨어진다)
            drops.append((x, land))
            game_world.add_object(hz.Mark(x, land, O['rain_rise'] + O['rain_warn'] * self._wm() + 0.1, kind='blade'), game_world.LAYER_EFFECT)
        order = list(range(len(drops)))
        self.rng.shuffle(order)
        self.pd = dict(drops=drops, order=order, top=top, blades=self.ready_blades(len(drops)), fallen=0)
        assets.play_sound('warn_low')

    def _spread_xs(self, px, n, spacing, side):
        """px부터 좌우로 spacing씩 n자리 (방 안·벽 칸이 아닌 곳). 둘 사이 빈틈으로 피한다."""
        out = []
        k = 0
        while len(out) < n and k < 4 * n:
            off = ((k + 1) // 2) * spacing * (side if k % 2 else -side) if k else 0
            k += 1
            x = px + off
            if not (1.5 * T <= x <= self.room.width - 1.5 * T):
                continue
            if self.room.tile_at_world(x, floor_at(self.room, x, self.room.height - T) + 4) == room_module.SOLID:
                continue
            out.append(x)
        return out

    def _run_rain(self, t, dt):
        pd = self.pd
        rise, warn, gap = O['rain_rise'], O['rain_warn'] * self._wm(), O['rain_gap']
        for k, b in enumerate(pd['blades']):
            x, land = pd['drops'][k]
            if t < rise + warn + pd['order'].index(k) * gap:
                if b.mode != 'fly':
                    b.go(x, pd['top'], 2200.0, 270.0)
                continue
            if b.mode in ('move', 'held') or (b.mode == 'orbit' and not pd.get(('fell', k))):
                pd[('fell', k)] = True
                pd['fallen'] += 1
                if pd['fallen'] == 1:
                    assets.play_new('origin_rain_fall')               # S5: 첫 자루가 내리꽂히기 시작 (예전 묶음은 조용히)
                b.x, b.y = x, pd['top']
                b.fly(270.0, O['rain_speed'], pd['top'] - land - 30, dict(damage=O['rain_damage'], tag='rain'),
                      on_stop=self._blade_stuck)
        return pd['fallen'] >= len(pd['blades']) and t >= rise + warn + len(pd['blades']) * gap + 0.25

    def _blade_stuck(self, blade, tx, ty):
        import origin_hazards as hz
        land = floor_at(self.room, blade.x, ty + 20)
        blade.mode = 'stuck'
        effects.spawn('origin-rain-impact', blade.x, land, duration=0.4)
        if BLADE_FX:                                                 # O4: 꽂히는 자리에서 결정 파편이 위로 튄다
            blade.hit_fx(blade.x, land)
        origin_fx.impact(blade.x, land, 'small')                     # N1: 바닥 금·먼지·불티 (흔들림 포함)
        n2_fx.thorns(blade.x, land)                                  # N2 검 비: 꽂힌 자리의 결정 가시 다발
        assets.play_new('origin_blade_stick', 'hit_crystal')
        assets.play_new('z2_blade_hum')                              # Z2: 꽂힌 칼이 떨며 우는 낮은 울림
        game_world.add_object(hz.StuckBlade(self, blade, blade.x, land, O['rain_stay'][self.phase - 1]), game_world.LAYER_EFFECT)

    # 3. 순간이동 부채 베기: 흩어짐 -> 주인공 곁에 나타남 -> 팔을 뒤로 (부채꼴 예고) -> 여섯 자루가 앞을 쓸어 벤다
    def _start_fan(self):
        self.pd = dict(moved=False, struck=False, spot=None)
        effects.spawn('origin-vanish', self.x, self.y, duration=0.36)
        self._n2_ghost(0.32)                                          # N2: 사라지는 자리에 몸 잔상
        assets.play_new('origin_blink', 'ark_teleport')

    def _run_fan(self, t, dt):
        pd = self.pd
        vanish, appear = O['fan_vanish'], O['fan_appear'] * self._wm()
        if t < vanish:
            self.hidden = t > vanish * 0.5
            return False
        if not pd['moved']:
            pd['moved'] = True
            spot = self.fan_spot()
            self.hidden = False
            if spot is None:
                pd['whiff'] = True
            else:
                self.x, self.y = spot
                self.vx = self.vy = 0.0
                for b in self.blades:
                    if b.home:
                        b.x, b.y = self.orbit_pos(b.i)
            self.face_dir = 1 if self.player.x >= self.x else -1
            effects.spawn('origin-appear', self.x, self.y, duration=0.36)
            self._n2_ghost(0.22, delay=0.0)
            assets.play_new('origin_appear')                         # S5: 곁에 나타나 칼을 뒤로 뺀다 (예전 묶음은 조용히)
        if t < vanish + appear:
            return False
        if not pd['struck']:
            pd['struck'] = True
            self._fan_strike()
        k = min(1.0, (t - vanish - appear) / 0.18)
        self._fan_blades(k)
        if t >= vanish + appear + 0.4:
            for b in self.blades:
                if b.mode == 'held':
                    b.back()
            return True
        return False

    def fan_box(self):
        x0 = self.x + self.face_dir * self.hb_w * 0.3
        x1 = self.x + self.face_dir * O['fan_reach']
        return (min(x0, x1), self.y - 30, max(x0, x1), self.y + self.hb_h + 60)

    def _fan_strike(self):
        cx, cy = self.body_center()
        effects.spawn('origin-fan', cx, cy, flip=self.face_dir < 0, duration=0.4)
        origin_fx.fan_layers(cx, cy, self.face_dir < 0)               # N1: 어긋난 겹 검기 셋
        effects.add_trauma(0.4)
        effects.add_kick(self.face_dir, 0.0, 8)                       # N2: 가로 베기는 옆으로 민다
        effects.request_hit_stop(0.03)
        assets.play_new('origin_fan', 'swing_enh3')
        p = self.player
        if self._player_alive() and p.hit_test(self.fan_box(), self):
            self.hit_player(O['fan_damage'], O['fan_net'], 'fan')
        elif not self._player_alive() or abs(p.x - self.x) > O['fan_reach'] + 80:
            self.pd['whiff'] = True

    def _fan_blades(self, k):
        """여섯 자루가 몸 뒤 위에서 앞 아래로 부채꼴을 그린다 (그림만, 판정은 _fan_strike)."""
        cx, cy = self.body_center()
        for i, b in enumerate(self.blades):
            if not (b.home or b.mode == 'held'):
                continue
            a = 110 - 170 * min(1.0, k * (1.0 + i * 0.08))
            r = 120 + 22 * i
            ang = a if self.face_dir > 0 else 180 - a
            b.place(cx + math.cos(math.radians(ang)) * r, cy + math.sin(math.radians(ang)) * r, ang)

    # 4. 검 방벽: 검이 몸 둘레를 빠르게 돈다. 앞에서 오는 공격을 막고 자기 게이지가 오른다
    def _start_guard(self):
        self.pd = dict(face=self.face_dir)
        assets.play_new('origin_guard', 'chain_throw')

    def _run_guard(self, t, dt):
        self.face_dir = self.pd['face']
        self.self_gauge = min(100.0, self.self_gauge + O['guard_gain'] * dt)
        self._glide(self.x, self.hover_y(), dt, 0.3)
        return t >= O['guard_time']

    # 5. 검 감옥: 주인공 둘레에 검이 둥글게 선다 (가운데는 시작 때 고정) -> 예고 -> 한꺼번에 안으로 찌른다
    def _start_prison(self):
        cx, cy = self.player.center
        rot = self.rng.uniform(0, 60)
        spots = []
        for k in range(6):
            a = rot + k * 60
            r = O['prison_r']
            while r > 90:
                x = cx + math.cos(math.radians(a)) * r
                y = cy + math.sin(math.radians(a)) * r
                if self.room.tile_at_world(x, y) != room_module.SOLID and 0 < x < self.room.width and 0 < y < self.room.height:
                    break
                r -= 20
            spots.append((x, y, a + 180))
        self.pd = dict(center=(cx, cy), spots=spots, blades=self.ready_blades(6), closed=False)
        assets.play_sound('warn_low')

    def _run_prison(self, t, dt):
        pd = self.pd
        form, warn = O['prison_form'], O['prison_warn'] * self._wm()
        cx, cy = pd['center']
        if t < form + warn:
            for b, (x, y, a) in zip(pd['blades'], pd['spots']):
                jit = 2 if t > form + warn - 0.3 and int(t * 30) % 2 else 0
                b.go(x + jit, y, 2400.0, a)
            return False
        k = min(1.0, (t - form - warn) / 0.1)
        if not pd.get('converge'):                                   # Z2: 모여들기 시작할 때 부른다 (맞물리는 '차장'이 파일 0.1초에)
            pd['converge'] = True
            assets.play_new('origin_prison', 'chain_latch_heavy')
        for b, (x, y, a) in zip(pd['blades'], pd['spots']):
            b.place(x + (cx - x) * k * 0.82, y + (cy - y) * k * 0.82, a)
        if k >= 1.0 and not pd['closed']:
            pd['closed'] = True
            effects.spawn('origin-prison-close', cx, cy, duration=0.45)
            effects.add_trauma(0.35)
            p = self.player
            px, py = p.center
            inside = math.hypot(px - cx, py - cy) <= O['prison_r'] - 40
            if self._player_alive() and inside and p.invuln_left <= 0:
                self.hit_player(O['prison_damage'], O['prison_net'], 'prison')
            elif inside:
                p.hit_test(p.rect(), self)                           # 대시 무적으로 버텼다: 저스트 대시
            else:
                pd['whiff'] = True
        if t >= form + warn + 0.32:
            for b in pd['blades']:
                b.back(0.05)
            return True
        return False

    def prison_ring(self):
        """그리기·테스트: (가운데, 반지름, 예고 진행 0~1) 또는 None."""
        if self.state != 'ATTACK' or self.pattern != 'prison' or self.pd.get('closed'):
            return None
        t = self.attack_time
        warn = O['prison_warn'] * self._wm()
        return self.pd['center'], O['prison_r'], max(0.0, min(1.0, (t - O['prison_form']) / warn))

    # 6. 일제 관통: 검이 몸 둘레로 퍼져 바깥을 겨눈다(한 줄은 주인공) -> 뻗었다가 돌아온다 (두 번 판정). 2페이즈부터 두 번
    def _start_volley(self):
        waves = 1 if self.phase == 1 else 2
        self.pd = dict(waves=waves, wave=0, blades=self.ready_blades(6))
        self._volley_wave()
        assets.play_sound('warn_low')

    def _volley_wave(self):
        cx, cy = self.body_center()
        px, py = self.player.center
        base = math.degrees(math.atan2(py - cy, px - cx)) + (30.0 if self.pd['wave'] % 2 else 0.0)
        lines = []
        for k in range(6):
            a = base + k * 60
            reach = O['volley_range']
            step = 30
            d = 90
            while d < reach:
                x = cx + math.cos(math.radians(a)) * d
                y = cy + math.sin(math.radians(a)) * d
                if self.room.tile_at_world(x, y) == room_module.SOLID or not (0 < x < self.room.width and 0 < y < self.room.height):
                    break
                d += step
            lines.append((a, max(90, d - 20)))
        self.pd['lines'] = lines
        self.pd['t0'] = self.attack_time
        self.pd['hit_out'] = self.pd['hit_back'] = False

    def volley_phase(self, t):
        """(단계, 진행 0~1): align / out / hold / back / done."""
        a = O['volley_align'] * self._wm()
        s = t - self.pd['t0']
        for name, d in (('align', a), ('out', O['volley_out']), ('hold', O['volley_hold']), ('back', O['volley_back'])):
            if s < d:
                return name, s / d
            s -= d
        return 'done', 1.0

    def _run_volley(self, t, dt):
        pd = self.pd
        cx, cy = self.body_center()
        stage, k = self.volley_phase(t)
        for b, (a, reach) in zip(pd['blades'], pd['lines']):
            if stage == 'align':
                d = 90
            elif stage == 'out':
                d = 90 + (reach - 90) * (1 - (1 - k) ** 2)
            elif stage == 'hold':
                d = reach
            elif stage == 'back':
                d = reach - (reach - 90) * k * k
            else:
                d = 90
            ang = a if stage != 'back' else a + 180
            b.place(cx + math.cos(math.radians(a)) * d, cy + math.sin(math.radians(a)) * d, ang)
            if stage in ('out', 'back') and not pd['hit_' + stage]:
                if self._player_alive() and self.player.hit_test(b.box(), self):
                    pd['hit_' + stage] = True
                    self.hit_player(O['volley_damage'], config.LOSS_DAMAGED, 'volley')
                    b.hit_fx(*b.tip())
        if stage == 'out' and not pd.get('snd_out'):
            pd['snd_out'] = True
            assets.play_new('origin_volley_out', 'swing_critical')
            effects.add_trauma(0.25)
        if stage == 'back' and not pd.get('snd_back'):
            pd['snd_back'] = True
            assets.play_new('origin_volley_back', 'chain_latch')
        if stage == 'done':
            pd['wave'] += 1
            pd['snd_out'] = pd['snd_back'] = False
            if pd['wave'] < pd['waves']:
                self._volley_wave()
                return False
            for b in pd['blades']:
                b.back()
            return True
        return False

    # 7. 결정 기둥 (2페이즈~): 발밑과 양옆에 표시 -> 솟는다. 발밑 것은 솟자마자 깨지고, 옆 것은 잠깐 벽이 된다
    def _start_pillar(self):
        import origin_hazards as hz
        p = self.player
        pf = self.player_floor()
        spots = [(p.x, pf, 'low', False)]
        if not self.commanding:
            sides = (-1, 1) if self.phase >= 2 else ()
            for s in sides:
                x = p.x + s * O['pillar_side']
                if 1.5 * T <= x <= self.room.width - 1.5 * T:
                    f = floor_at(self.room, x, pf + 30)
                    if abs(f - pf) < 2 * T:
                        spots.append((x, f, 'high', True))
        for x, f, _k, _w in spots:
            game_world.add_object(hz.Mark(x, f, O['pillar_warn'] * self._wm()), game_world.LAYER_EFFECT)
        self.pd = dict(spots=spots, risen=False)
        assets.play_sound('warn_low')

    def _run_pillar(self, t, dt):
        import origin_hazards as hz
        pd = self.pd
        if not pd['risen'] and t >= O['pillar_warn'] * self._wm():
            pd['risen'] = True
            for x, f, kind, wall in pd['spots']:
                pil = hz.Pillar(self, x, f, kind, O['pillar_stand'] if wall else 0.0)
                game_world.add_object(pil, game_world.LAYER_EFFECT)
            effects.add_trauma(0.3)
            assets.play_new('origin_pillar', 'impact_pipe_plunge')
        return t >= O['pillar_warn'] * self._wm() + 0.4

    def break_pillar_at(self, x, y):
        """검이 기둥에 닿으면 기둥이 깨진다 (그 검은 멈춘다)."""
        for pil in list(self.pillars):
            if pil.solid and projectile.overlap((x - 2, y - 2, x + 2, y + 2), pil.rect()):
                pil.shatter()
                return True
        return False

    # 8. 조각 던지기 (2페이즈~): 손에 결정이 맺혔다가 포물선으로 (떨어질 자리 노랑 표시). 땅에 닿으면 작은 기둥
    def _start_chunk(self):
        self.pd = dict(thrown=0, n=O['chunk_count'][self.phase - 1])
        assets.play_sound('warn_low')

    def _run_chunk(self, t, dt):
        import origin_hazards as hz
        pd = self.pd
        t0, gap = 0.45 * self._wm(), O['chunk_gap']
        while pd['thrown'] < pd['n'] and t >= t0 + pd['thrown'] * gap:
            p = self.player
            lead = p.vx * 0.35 if hasattr(p, 'vx') else 0.0
            tx = min(max(p.x + lead + (pd['thrown'] - 1) * 90 * self.rng.uniform(0.6, 1.2), 1.5 * T), self.room.width - 1.5 * T)
            ty = floor_at(self.room, tx, p.y + 40)
            hx, hy = self.x + self.face_dir * 46, self.y + 150
            game_world.add_object(hz.Chunk(self, hx, hy, tx, ty, pd['thrown'] % 3 + 1), game_world.LAYER_EFFECT)
            pd['thrown'] += 1
            assets.play_new('origin_chunk_throw', 'throw_critical')
        return pd['thrown'] >= pd['n'] and t >= t0 + pd['n'] * gap + 0.3

    # 9. 대검 (3페이즈): 화면 높이 절반짜리 대검이 표시된 세로 줄에 내리꽂힌다 (줄은 track초 동안 주인공을 따라간 뒤 고정)
    def _start_greatblade(self):
        self.pd = dict(x=self.player.x, dropped=False)
        cx, cy = self.body_center()
        origin_fx.ult_start(cx, cy, freeze=ULT_FREEZE, dim_life=O['great_warn'] * self._wm() + 0.6)   # N1 궁극기: 멈춤 + 어둠
        assets.music_dip(0.4, hold=ULT_FREEZE, release=0.7)                # Z1: 궁극기 멈춤 동안 음악이 가라앉는다
        n2_fx.ult_cutin(self, ULT_FREEZE)                                # N2: 멈춤 안에 N-00의 눈 띠
        n2_fx.pull_cam(0.0, -1.0, 6)                                     # N2: 내려꽂기 전에 위로 살짝 당김
        effects.spawn('origin-phase', cx, cy, duration=0.6)
        assets.play_new('origin_great_warn', 'ark_field')
        assets.play_new('n1_ult_start')

    def _run_greatblade(self, t, dt):
        import origin_hazards as hz
        pd = self.pd
        warn = O['great_warn'] * self._wm()
        if t < O['great_track'] * self._wm():
            k = min(1.0, 6.0 * dt)
            pd['x'] = min(max(pd['x'] + (self.player.x - pd['x']) * k, 1.5 * T), self.room.width - 1.5 * T)
            pd['floor'] = floor_at(self.room, pd['x'], self.player.y + 40)     # 주인공 발 높이의 바닥까지 (위 발판은 뚫는다)
        elif not pd.get('locked'):
            pd['locked'] = True
            assets.play_sound('warn_high')
        if not pd['dropped'] and t >= warn:
            pd['dropped'] = True
            game_world.add_object(hz.GreatBlade(self, pd['x'], pd.get('floor')), game_world.LAYER_EFFECT)
        return pd['dropped'] and t >= warn + 0.5

    def great_column(self):
        """그리기·테스트: (x, 바닥, 고정됐나, 진행 0~1) 또는 None."""
        if self.state != 'ATTACK' or self.pattern != 'greatblade' or self.pd.get('dropped'):
            return None
        x = self.pd['x']
        return x, self.pd.get('floor') or floor_at(self.room, x, self.player.y + 40), bool(self.pd.get('locked')), \
            min(1.0, self.attack_time / (O['great_warn'] * self._wm()))

    # 10. 결정 낙하 (3페이즈): 여러 곳에 표시 -> 큰 결정이 차례로 떨어진다
    def _start_meteor(self):
        import origin_hazards as hz
        p = self.player
        xs = self._spread_xs(p.x, O['meteor_count'], O['meteor_spacing'], self.rng.choice((-1, 1)))
        self.rng.shuffle(xs)
        if p.x in xs:
            xs.remove(p.x)
            xs.insert(0, p.x)                                        # 주인공 자리부터
        warn = O['meteor_warn'] * self._wm()
        drops = []
        for k, x in enumerate(xs):
            f = floor_at(self.room, x, p.y + 40)                # E3: 주인공 발 높이의 바닥 (위 발판은 뚫는다: 발판 밑이 안전하지 않게)
            delay = warn + k * O['meteor_gap']
            game_world.add_object(hz.Mark(x, f, delay, big=True), game_world.LAYER_EFFECT)
            game_world.add_object(hz.Meteor(self, x, f, delay), game_world.LAYER_EFFECT)
            drops.append(x)
        self.pd = dict(n=len(drops))
        assets.play_sound('warn_low')

    def _run_meteor(self, t, dt):
        return t >= O['meteor_warn'] * self._wm() + self.pd['n'] * O['meteor_gap'] + 0.5

    # 11. 검기 날리기 (N1, 2페이즈~): 검 여섯이 앞 위에 모여 떨며 달아오른다(바닥에 노란 화살 띠) -> 한꺼번에 바닥을 내리찍고
    #     진홍 검기 물결(origin_hazards.QiWave)이 바닥을 타고 주인공 쪽으로 달린다. 높이 qi_h라 뛰어넘거나 대시로 지나칠 수 있다.
    def qi_launch(self):
        """검기를 내리꽂을 자리 (x0, 바닥 높이) 또는 None. N1-fix(지휘 결정 C): 보스 발밑이 아니라 주인공이 선 바닥에 꽂는다.
        보스 앞 QI_NEAR px부터 주인공 쪽으로 QI_STEP씩 옮기며, 그 자리 바닥이 주인공 바닥(높이 차 40px 안)이고
        양옆 QI_EDGE px도 같은 바닥(단 끝에 걸치지 않게), 위가 트여 있고(검이 날아와 꽂힌다), 주인공까지 바닥이 막히지 않은 첫 자리.
        주인공 바닥은 뛰는 중이면 그 아래 바닥 (실제 창 싸움에서 고르는 순간 주인공이 자주 공중이라 늘 빠졌다).
        주인공 앞 QI_KEEP px까지만 (주인공을 지나쳐 꽂으면 검기가 등을 지고 달린다). 붙어 있으면 부채·방벽 쪽이 고른다."""
        p = self.player
        d = 1 if p.x >= self.x else -1
        pf = p.y if p.on_ground else floor_at(self.room, p.x, p.y + 4)    # 뛰는 중이면 내려설 바닥 (검기는 qi_warn초 뒤에 온다)
        probe = max(self.y, pf) + 4
        k = QI_NEAR
        while k <= QI_FAR:
            x0 = self.x + d * k
            if d * (p.x - x0) < QI_KEEP:
                break
            f = floor_at(self.room, x0, probe)
            if (abs(pf - f) < 40 and all(abs(floor_at(self.room, x0 + e, probe) - f) < 2 for e in (-QI_EDGE, QI_EDGE))
                    and not self.room.line_blocked(x0, f + 24, x0, max(self.y, f + 24) + 60)
                    and not self.room.line_blocked(x0, f + 24, p.x, f + 24)):
                return x0, f
            k += QI_STEP
        return None

    def _start_qi(self):
        self.qi_owed = False
        d = 1 if self.player.x >= self.x else -1
        self.face_dir = d
        spot = self.qi_launch()
        x0, f = spot if spot is not None else (self.x + d * QI_NEAR, floor_at(self.room, self.x, self.y + 4))
        self.pd = dict(floor=f, dir=d, x0=x0, fired=False, blades=self.ready_blades(6))
        assets.play_sound('warn_low')
        assets.play_new('n1_qi_charge')

    def _run_qi(self, t, dt):
        import origin_hazards as hz
        pd = self.pd
        warn = O['qi_warn'] * self._wm()
        x0, f, d = pd['x0'], pd['floor'], pd['dir']
        if not pd['fired']:
            n = len(pd['blades'])
            for i, b in enumerate(pd['blades']):                      # 모음: 내리찍을 자리 위로 부채꼴로 모인다 (칼끝이 바닥 쪽)
                a = math.radians(90 + d * (-50 + 100 * i / max(1, n - 1)) * 0.6)
                r = 150 + 18 * (i % 2)
                b.go(x0 + math.cos(a) * r * 0.8, f + 40 + math.sin(a) * r, 2000.0,
                     math.degrees(math.atan2(-(math.sin(a) * r + 40), -math.cos(a) * r * 0.8)))
            if t >= warn:
                pd['fired'] = True
                for b in pd['blades']:
                    ang = math.degrees(math.atan2(f + 6 - b.y, x0 - b.x))
                    b.fly(ang, 2600.0, max(20.0, math.hypot(x0 - b.x, f + 6 - b.y) - 30), None)
                game_world.add_object(hz.QiWave(self, x0, f, d), game_world.LAYER_EFFECT)
                origin_fx.qi_slam(x0, f, d)                          # N1-fix: 여섯 자루가 한꺼번에 떨어지는 무게
                n2_fx.scar(x0, f, big=True)
                if self.phase >= 3:
                    n2_fx.room_hit(self, 'big', (0.0, -1.0), x0, f)  # N2: 3페이즈 검기는 방이 반응한다
                else:
                    effects.add_kick(0.0, -1.0, 7)
                assets.play_new('n1_qi_slash', 'swing_enh3')
                pd['second'] = self.phase < 3                        # 3페이즈: 같은 쪽으로 하나 더 (qi_gap초 뒤)
        elif not pd.get('second') and t >= warn + O['qi_gap']:
            pd['second'] = True
            game_world.add_object(hz.QiWave(self, x0, f, d), game_world.LAYER_EFFECT)
            origin_fx.impact(x0, f, 'mid', crack=False)
            assets.play_new('n1_qi_slash', 'swing_enh3')
        return pd['fired'] and pd.get('second') and t >= warn + 0.45

    # 오버로드 폭발: 자기 게이지 100%. 웅크려 기운을 모은다(노란 점 고리 = 닿는 거리) -> 큰 폭발 -> 무릎
    def _start_burst(self):
        self.pd = dict(done=False)
        cx, cy = self.body_center()
        origin_fx.ult_start(cx, cy, freeze=ULT_FREEZE * 0.8, dim_life=O['burst_warn'] + 0.8)       # N1 궁극기: 멈춤 + 어둠
        assets.music_dip(0.4, hold=ULT_FREEZE * 0.8, release=0.7)          # Z1
        n2_fx.ult_cutin(self, ULT_FREEZE * 0.8)                          # N2: 멈춤 안에 N-00의 눈 띠
        assets.play_new('origin_burst_charge', 'ark_field')
        assets.play_new('n1_burst_suck')
        effects.float_text(self.x, self.y + self.hb_h + 90, BURST_WORD, CRIMSON, big=True, life=1.2)

    def _run_burst(self, t, dt):
        pd = self.pd
        self._glide(self.x, self.hover_y(), dt, 0.2)
        if not pd['done'] and t >= O['burst_warn']:
            pd['done'] = True
            cx, cy = self.body_center()
            if BLADE_FX:                                                 # N2: 고리 대신 찢어진 불길 덩어리가 겹으로 밀려 나가고 불이 남는다
                n2_fx.burst(self, cx, cy, O['burst_r'])
                game_world.add_object(origin_fx.Ash(cx, cy), game_world.LAYER_EFFECT)
                assets.play_new('n2_burst')
            else:
                effects.spawn('origin-burst', cx, cy, duration=0.9)
                origin_fx.burst_rings(cx, cy)                            # N1: 겹 고리 셋 + 재
            effects.add_trauma(1.0)
            effects.request_flash(0.18)
            effects.request_hit_stop(0.09 if not options.reduce_flash else 0.05)
            assets.play_new('origin_burst', 'overload')
            p = self.player
            px, py = p.center
            if self._player_alive() and math.hypot(px - cx, py - cy) <= O['burst_r'] and not self.room.line_blocked(cx, cy, px, py):
                if p.invuln_left <= 0:
                    self.hit_player(O['burst_damage'], O['burst_net'], 'burst')
                else:
                    p.hit_test(p.rect(), self)
            else:
                pd['whiff'] = True
        return pd['done'] and t >= O['burst_warn'] + 0.35

    # ----- 무릎 (오버로드 뒤 빈틈) -----
    def _begin_kneel(self):
        self.to_KNEEL()
        self.state_time = 0.0
        self.vx = self.vy = 0.0
        assets.play_new('origin_kneel')                              # S5: 무릎 꿇는 빈틈 (예전 묶음은 조용히)
        effects.float_text(self.x, self.y + self.hb_h + 60, '빈틈', (255, 230, 140), big=True, life=1.0)

    def _st_kneel(self, dt):
        f = floor_at(self.room, self.x, self.y + 4)
        t = self.state_time
        if t < O['kneel_time'] - 0.35:
            self.y = max(f + O['kneel_lift'], self.y - 900 * dt)
            return
        self._glide(self.x, self.hover_y(), dt, 0.8)
        if t >= O['kneel_time']:
            self.self_gauge = 0.0
            self.to_CHASE()
            self.state_time = 0.0
            self.cooldown = max(self.cooldown, O['kneel_recover'])      # 일어나 숨 고르는 틈
            self._check_phase()

    # ----- 페이즈 -----
    def _check_phase(self):
        a, b = O['phases']
        if self.phase == 1 and self.hp <= self.max_hp * a:
            self.next_phase = 2
        elif self.phase == 2 and self.command_done and self.hp <= self.max_hp * b:
            self.next_phase = 3

    def _begin_shift(self):
        self.to_SHIFT()
        self.state_time = 0.0
        self.vx = self.vy = 0.0
        for b in self.blades:
            if b.mode in ('held', 'move'):
                b.back()
        assets.play_new('origin_roar', 'ark_roar')
        assets.music_dip(0.25, hold=0.8, release=0.5)                     # Z1: 페이즈 전환의 정적 동안 음악이 가라앉는다
        if BLADE_FX:
            n2_fx.shift_begin(self)                                      # N2: 방이 어두워지는 정적 (검은 펼쳐진다: orbit_pos)
            self._n2_ghost(0.5)

    def _st_shift(self, dt):
        if self.state_time < 0.8:
            return
        nxt, self.next_phase = self.next_phase, None
        self.phase = nxt
        self.qi_owed = nxt >= PATTERNS['qi']['phase']
        cx, cy = self.body_center()
        effects.spawn('origin-phase', cx, cy, duration=0.6)
        if BLADE_FX:
            n2_fx.shift_burst(self, cx, cy)                              # N2: 정적 뒤 터짐 (검마다 다시 맺힘, 방이 반응)
            if BLADE_FX:
                n2_fx.edge(self)
        else:
            origin_fx.burst_rings(cx, cy)                                # N1: 페이즈가 바뀌는 순간도 겹 고리 + 재
        effects.add_trauma(0.8)
        word = '공명' if nxt == 2 else '해방'
        effects.float_text(self.x, self.y + self.hb_h + 90, word, CRIMSON, big=True, life=1.2)
        import boss_intro
        boss_intro.bark(self, f'phase{nxt}')
        import cut_in
        cut_in.boss_phase(self, nxt, word)
        self.cooldown = max(self.cooldown, 1.0)
        self.state_time = 0.0
        if nxt == 2:
            self._begin_command()
        else:
            self.to_CHASE()

    # ----- 동료 (2페이즈 시작) -----
    def _begin_command(self):
        import origin_allies
        self.commanding = True
        self.to_COMMAND()
        self.wave, self.wave_wait = 0, 0.0
        self.allies = origin_allies.summon(self, O['ally_waves'][0])
        self.command_left = O['command_every']

    def _st_command(self, dt):
        sx, sy = self.command_spot()
        self.face_dir = 1 if self.player.x >= self.x else -1
        self._glide(sx, sy, dt, 0.8)
        if not self.commanding:
            self.to_CHASE()
            return
        self.command_left -= dt
        if self.command_left <= 0 and self._player_alive():
            self.command_left = O['command_every']
            name = self.command_next if self.blades_ready() >= 1 or self.command_next == 'pillar' else 'pillar'
            self.command_next = 'pillar' if name == 'thrust' else 'thrust'
            self.to_CHASE()
            self.start_pattern(name)

    def _tick_allies(self, dt):
        """동료 무리가 모두 쓰러져 흡수되면 wave_gap초 뒤 다음 무리를 부르고, 마지막 무리까지 끝나면 지휘를 끝내고 내려온다."""
        if not self.commanding:
            return
        import origin_allies
        if not origin_allies.all_absorbed(self):
            return
        if self.wave + 1 < len(O['ally_waves']):
            self.wave_wait += dt
            if self.wave_wait >= O['wave_gap']:
                self.wave, self.wave_wait = self.wave + 1, 0.0
                self.allies = self.allies + origin_allies.summon(self, O['ally_waves'][self.wave])
            return
        self.commanding = False
        self.command_done = True
        effects.add_trauma(0.5)
        assets.play_new('origin_roar', 'ark_roar')
        if self.state == 'COMMAND':
            self.to_CHASE()
        self.cooldown = max(self.cooldown, 0.8)
        self._check_phase()

    def absorb(self, gain):
        """쓰러진 동료의 결정이 빨려 들어왔다."""
        self.self_gauge = min(100.0, self.self_gauge + gain)
        cx, cy = self.body_center()
        effects.spawn('origin-phase', cx, cy, duration=0.6)
        effects.add_trauma(0.2)
        assets.play_new('origin_absorb', 'ark_absorb')

    # ----- 쓰러짐 -----
    def _die(self):
        self.alive = False
        self.die()
        self.vx = self.vy = 0.0
        p = self.player
        p.run_kills = getattr(p, 'run_kills', 0) + 1
        p.shards += O['shards']
        import origin_hazards as hz
        hz.clear(self)
        if self.prev is not None:
            self._clear_prev()
        for a in self.allies:                         # O4: 남은 동료는 결정으로 흩어진다 (N-00이 쓰러지면 N-00의 몸만 남는다)
            if a.alive:
                a.alive = False
                effects.spawn('death-burst', a.x, a.y + 30, duration=0.45)
                game_world.remove_object(a)
        import relic                                  # W1: 아직 갖지 않았으면 검 여섯이 흩어지지 않고 떠서 남는다 (가져갈지 고른다)
        self.relic = relic.drop(self) if relic.wanted(p) else None
        for b in self.blades:
            if b.mode != 'gone':
                if self.relic is None:
                    effects.spawn('origin-blade-hit', b.x, b.y, duration=0.3)
                b.mode = 'gone'
        effects.add_trauma(1.0)
        effects.request_flash(0.3)
        assets.play_new('origin_death', 'enemy_die')
        import boss_intro
        boss_intro.bark(self, 'death')
        import postfx
        postfx.boss_kill(self)

    def _st_dead(self, dt):
        f = floor_at(self.room, self.x, self.y + 4)
        self.y = max(f + O['kneel_lift'], self.y - 700 * dt)
        if self.dead_time >= 0.62 and not getattr(self, '_shattered', False):
            self._shattered = True
            cx, cy = self.body_center()
            effects.spawn('origin-death', self.x, self.y + 60, duration=0.9)
            effects.add_trauma(0.7)
            assets.play_new('origin_shatter', 'hit_crystal')
        if self.dead_time >= DEATH_SCENE:
            game_world.remove_object(self)

    @property
    def death_scene_left(self):
        """쓰러지는 장면의 남은 시간(초). 살아 있으면 0 (stage가 안내·엔딩을 이만큼 미룬다).
        W1: 남은 검(relic)을 아직 고르지 않았으면 끝나지 않은 것으로 본다 (고를 때까지 최종 안내·엔딩이 기다린다)."""
        if self.alive:
            return 0.0
        left = max(0.0, DEATH_SCENE - self.dead_time)
        r = getattr(self, 'relic', None)
        return max(left, 0.01) if r is not None and r.pending else left

    def _st_hit(self, dt):                       # 경직 없음 (안전장치)
        self.to_CHASE()

    def _st_open(self, dt):
        self.to_CHASE()

    # ----- 그리기 -----
    def _frame(self):
        """(세트 이름, 번호)."""
        pre = self.prefix
        if self.state == 'DEAD':
            return f'{pre}_death', min(8, 1 + int(self.dead_time / FRAME_T['death']))
        if self.state == 'KNEEL':
            t = self.state_time
            left = O['kneel_time'] - t
            n = 1 + int(t / FRAME_T['kneel']) if left > 0.35 else 1 + int(left / 0.06)
            return f'{pre}_kneel', max(1, min(6, n))
        if self.state == 'SHIFT' and self.phase < 3:
            return f'{pre}_phase', min(8, 1 + int(self.state_time / FRAME_T['phase']))
        if self.state == 'ATTACK':
            g = PATTERNS[self.pattern]['gesture']
            ft = 0.06 if g == 'sweep' else GESTURE_T
            t = self.attack_time
            if self.pattern == 'fan':
                t = max(0.0, t - O['fan_vanish'] - O['fan_appear'] * self._wm() + 3 * ft)
            if self.pattern == 'burst' and t >= O['burst_warn'] - 0.15:
                g, t = 'spread', t - O['burst_warn'] + 0.15
            name = f'{pre}_{g}'
            return name, max(1, min(sprites.count(name), 1 + int(t / ft)))
        if self.hurt_t < 0.16:
            return f'{pre}_hurt', 1 if self.hurt_t < 0.08 else 2
        if abs(self.vx) > 70:
            return f'{pre}_move', 1 + int(self.anim_time / FRAME_T['move']) % 4
        return f'{pre}_idle', 1 + int(self.anim_time / FRAME_T['idle']) % 4

    def _body_frame(self):
        """처형·강타 실루엣과 컷인이 고르는 그림 (weapon.enemy_frame)."""
        return self._frame()

    def aura_name(self):
        if self.state in ('KNEEL', 'DEAD'):
            return 'origin-aura-low'
        return f'origin-aura-{self.phase}'

    def draw(self):
        if self.warmed != self.phase:                 # X1: 이 페이즈 그림을 미리 읽기 대기열 맨 앞으로 (예전에는 여기서 70장 남짓의
            self.warmed = self.phase                  # 테두리 판을 한 프레임에 만들어 전환 직전 0.5~0.8초 멈췄다. 그리는 두께와도 달랐다)
            import boss_warm
            boss_warm.queue_phase(self, self.phase)
        x, y = int(self.x) // 2 * 2, int(self.y) // 2 * 2
        alive_or_fading = self.alive or self.dead_time < DEATH_SCENE
        if not alive_or_fading:
            return
        alpha = 1.0 if self.alive else max(0.0, 1.0 - max(0.0, self.dead_time - 3.5) / 1.5)
        if not self.hidden and self.alive:                # N1: 발밑 진홍 바닥 빛 (평소 숨 쉬고, 예고 중에는 짙어진다)
            boost = 0.0
            if self.state == 'ATTACK':
                wt = self._windup_time()
                boost = min(1.0, self.attack_time / wt) if wt < 90 and self.attack_time < wt else 0.0
            origin_fx.floor_glow(self, floor_at(self.room, self.x, self.y + 4), boost)
        if not self.hidden and (self.alive or self.dead_time < 0.62):
            effects.draw_loop(self.aura_name(), x, y, self.time, flip=self.face_dir < 0)
        for b in self.blades:
            b.draw_ghosts()                                # O4: 잔상은 몸·살아 있는 검보다 뒤
        if (BLADE_FX and self.alive and self.state == 'ATTACK' and self.pattern == 'prison' and
                O['prison_form'] <= self.attack_time < O['prison_form'] + O['prison_warn'] * self._wm() + 0.32):
            n2_fx.prison_bolts(self)                       # N2 검 감옥: 좁혀 드는 동안 검 사이 번개
        if not self.hidden and self.alive:
            origin_fx.draw_arcs(self)                      # N1-fix: 맴도는 검과 검 사이를 가끔 잇는 진홍 불꽃 (2페이즈부터)
        for b in self.blades:
            if b.home:
                b.draw()
        if not self.hidden:
            name, n = self._frame()
            sprites.draw(name, n, x, y, self.face_dir, alpha=alpha)
            if self.flash > 0 and self.alive:
                sprites.draw_white(name, n, x, y, self.face_dir)
        for b in self.blades:
            if not b.home:
                b.draw()
        if self.alive:
            self._draw_telegraphs()

    def _draw_telegraphs(self):
        """노란 예고 (N1: 맞는 곳이 면으로 보이고 세 박자로 읽힌다. src/warn_fx.py, 시트 tools/fx_n1.py).
        줄(찌르기·관통) = 판정 폭의 띠가 검 쪽부터 차오른다 / 고리(감옥·오버로드)·부채 = 판정 그대로의 면 / 대검 = 하늘에서 내려오는 기둥.
        검에는 같은 노란 기운(n1-charge)이 맺힌다(기운이 보스 쪽에서 나온다)."""
        t = self.attack_time
        if self.state != 'ATTACK':
            return
        wm = self._wm()
        if self.pattern == 'thrust':
            aim, gap = O['thrust_aim'] * wm, O['thrust_gap'] * wm
            for k, (b, ang) in enumerate(zip(self.pd['blades'], self.pd['aims'])):
                t0 = 0.2 + k * gap
                if ang is None or not (t0 <= t < t0 + aim) or k < self.pd['launched']:
                    continue
                warn_fx.draw_line(b.x, b.y, ang, 900, t - t0, aim, self.room, start=24)
                tx, ty = b.tip()
                warn_fx.draw('n1-charge', tx, ty, t - t0, aim)
        elif self.pattern == 'volley':
            stage, k = self.volley_phase(t)
            if stage == 'align':
                cx, cy = self.body_center()
                tt, total = t - self.pd['t0'], O['volley_align'] * wm
                for a, reach in self.pd['lines']:
                    warn_fx.draw_line(cx, cy, a, reach + 36, tt, total, self.room, start=100)
                for b in self.pd['blades']:
                    tx, ty = b.tip()
                    warn_fx.draw('n1-charge', tx, ty, tt, total)
        elif self.pattern == 'prison':
            ring = self.prison_ring()
            if ring is not None:
                (cx, cy), r, _k = ring
                total = O['prison_warn'] * wm
                warn_fx.draw('n1-prison-warn', cx, cy, max(0.0, t - O['prison_form']), total)
                for b in self.pd['blades']:
                    tx, ty = b.tip()
                    warn_fx.draw('n1-charge', tx, ty, max(0.0, t - O['prison_form']), total)
        elif self.pattern == 'burst' and not self.pd.get('done'):
            cx, cy = self.body_center()
            warn_fx.draw('n1-burst-warn', cx, cy, t, O['burst_warn'])
            effects.draw_loop('origin-gather', cx, cy, t)
        elif self.pattern == 'greatblade':
            col = self.great_column()
            if col is not None:
                x, f, locked, _k = col
                warn_fx.draw_column(x, f, min(self.room.height, f + 1100), t, O['great_warn'] * wm)
        elif self.pattern == 'fan' and self.pd.get('moved') and not self.pd.get('struck'):
            cx, cy = self.body_center()
            total = O['fan_appear'] * wm
            warn_fx.draw('n1-fan-warn', cx, cy, t - O['fan_vanish'], total,
                         flip=self.face_dir < 0)        # N1: 판정 상자 그대로의 면, 칼길을 휩쓸며 차오른다
            for b in self.blades:
                if b.home:
                    tx, ty = b.tip()
                    warn_fx.draw('n1-charge', tx, ty, t - O['fan_vanish'], total)
        elif self.pattern == 'qi' and not self.pd.get('fired'):
            total = O['qi_warn'] * wm
            k = min(1.0, t / max(total, 1e-3))
            import enemy_fx
            d, x0, f = self.pd['dir'], self.pd['x0'], self.pd['floor']
            reach = self._ray(x0, f + 24, 0.0 if d > 0 else 180.0, O['qi_range'])
            if BLADE_FX:
                warn_fx.draw_run(x0, f, reach, d, t, total)                  # N2: 달려올 길의 빛 장막 (높이 = 판정 높이)
            else:
                enemy_fx.draw_rush(x0, f, reach * min(1.0, k * 1.4), d, t)   # 바닥을 타고 달려올 길 (노란 화살 띠)
            warn_fx.draw('n1-mark', x0, f, t, total, row=1)                  # 내리찍을 자리
            for b in self.pd['blades']:
                tx, ty = b.tip()
                warn_fx.draw('n1-charge', tx, ty, t, total)
        elif self.pattern == 'rain':
            rise = O['rain_rise'] + O['rain_warn'] * wm
            for b in self.pd['blades']:
                if b.mode == 'move' and t < rise:
                    tx, ty = b.tip()
                    warn_fx.draw('n1-charge', tx, ty, t, rise)

    def _draw_hp_bar(self):
        pass

    def draw_bar_extra(self, x, y, w):
        """보스 체력 막대 아래: 자기 게이지(헤이즈 게이지). ui._draw_boss_bar가 부른다."""
        import hud_kit as kit
        gy = y - 20
        kit.hud_fill('empty', x, gy, w, 8)
        ratio = self.self_gauge / 100.0
        hot = ratio >= 0.85 and int(self.time * 8) % 2 == 0
        kit.hud_fill('white' if hot else 'red', x, gy, int(w * ratio), 8)
        if self.state == 'KNEEL':
            kit.text(x, gy - 28, '빈틈 · 받는 피해 증가', (255, 230, 140), small=True)
        else:
            kit.text(x, gy - 28, GAUGE_NAME, (255, 140, 150), small=True)
