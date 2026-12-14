"""N2 (2026-12-11) 최종보스 N-00 원형의 검 세 번째 손질: 그림과 소리만 더한다 (판정·피해·예고 시간·패턴 고르기는 그대로).

사용자(12/11): "그리고 이펙트도 좀더 있어야할듯 보스의 원형의검이랑 일반 원형의검". 앞선 말: "현재 너무 그냥 무기 픽셀만 움직이는 느낌이다.
최종보스 다운 그런 포스가 없음. 이펙트가 너무 적음." N1·N1-fix는 사건이 일어나는 순간에 시트를 더했다. N2는 각도를 바꾼다:
  ① 검 자체: 늘 켜진 진홍 불길(n2-blade-aura, 페이즈마다 길고 짙게) + 심의 박동(n2-blade-core) + 속도만큼 길어지는 끊기지 않는 리본(n2-ribbon).
     공격에 쓰일 검은 예고보다 먼저 'hot' 줄로 밝아진다(노랑이 아니라 진홍·흰색 안에서).
  ② 사이: 나는 검 앞머리의 공기 원뿔(n2-bow)과 옆 불티(n2-sparks), 돌아갈 때 빛줄기로 접혔다가(n2-fold) 제자리에서 맺힘(n2-reform),
     꽂힌 자리의 금과 새는 빛(n2-stuck), 뽑힐 때 파편(n2-pull). 패턴마다 하나씩(검 비 세로 빛줄기·가시 다발, 감옥 번개, 관통 나선 꼬리,
     기둥·조각 먼지 기둥, 낙하 불길 꼬리).
  ③ 남음: 닿은 자리의 그을음·잔불·연기(n2-scorch) 3초, 그 뒤 어두운 자국으로 남아 방이 싸운 흔적으로 덮인다(최대 SCAR_CAP개).
     주인공이 N-00에게 맞으면 몸 위로 진홍 베인 줄(n2-hero-cut).
  ④ 방: 큰 공격에 천장 먼지·조각(n2-ceiling), 닿은 자리에서 번지는 빛(n2-flare, N2-fix: 화면 가장자리는 주인공 신호라 쓰지 않음), 방 빛의 깜빡임, 방향이 있는 카메라 킥.
     3페이즈는 서 있을 때도 가장자리에 옅은 진홍과 재.
  ⑤ 약점 넷: 검기 예고(warn_fx.draw_run), 오버로드 폭발(n2-burst + 남는 불 n2-fire), 궁극기 컷인(n2-cutin, 멈춤 안에서만), 페이즈 전환.
모든 그림은 구운 시트(tools/fx_n2.py). 실행 중 사각형·선 이펙트 없음(컷인 띠는 cut_in과 같은 UI 띠). 난수는 이 모듈의 RNG만 쓴다
(게임의 패턴 고르기 난수를 건드리지 않는다). 번쩍임 줄이기면 흰 번쩍임·컷인 섬광을 빼고 가장자리 빛을 절반으로.
"""
import math
import random

import assets
import config
import effects
import game_world
import options

RNG = random.Random(20261211)          # 그리기·연출 전용 (보스 rng·전역 random과 따로)
AURA_ROWS = 4                           # n2-blade-aura 줄 = 방향 x 4 (1·2·3페이즈, hot)
CORE_ALPHA = (0.28, 0.4, 0.55)          # 심 박동의 세기 (페이즈)
RIB_LIFE = (0.07, 0.22)                 # 리본 길이(초): 천천히 돌 때 ~ 쏘아질 때
RIB_FAST = 1400.0                       # 이 빠르기에서 리본이 가장 길다
RIB_STEP = 16.0                         # 리본 조각 간격(px). 조각은 80px라 이만큼 띄워도 겹쳐 이어진다 (프레임 시간)
RIB_MAX = 18                            # 검 하나의 리본 조각 상한 (프레임 시간: 검 여섯 x 18)
BOW_V = 900.0                           # 이보다 빠르면 앞머리 공기 원뿔
SPARK_EVERY = 0.07
SCAR_CAP = 40                           # 방에 남는 자국 상한 (오래된 것부터 지운다)
SCAR_LIVE = 3.0                         # 그을음 시트(n2-scorch) 길이: 그 뒤는 마지막 장(어두운 자국)만
TAIL = 30.0                             # 검 가운데에서 꼬리(코등이 뒤)까지


def _fx_only(default=None):
    """origin.BLADE_FX를 끄면 N2 연출을 부르지 않는다 (예전 그대로: 비교판·프레임 시간 비교용)."""
    def deco(fn):
        def wrap(*a, **k):
            import origin
            if not origin.BLADE_FX:
                return default
            return fn(*a, **k)
        wrap.__name__, wrap.__doc__ = fn.__name__, fn.__doc__
        return wrap
    return deco


def v16(angle_deg):
    return int(round(angle_deg / 22.5)) % 16


def v32(dx, dy):
    return int(round(math.atan2(dy, dx) / (math.tau / 32))) % 32


def _g(x):
    return int(x) // 2 * 2


# ----------------------------------------------------------------------------------------------------------------
# ① 검 자체
def aura_level(blade):
    """0·1·2 = 페이즈, 3 = 공격에 쓰일 검 (예고가 시작되면 먼저 밝아진다)."""
    o = blade.o
    if o.state == 'ATTACK' and blade in (o.pd.get('blades') or ()) and o.attack_time < o._windup_time():
        return 3
    if o.blade_charge(blade) > 0 or blade.mode == 'held':           # 공중에 멈춰 쏘아질 차례를 기다리는 검도 달아올라 있다
        return 3
    return max(0, min(2, o.phase - 1))


def draw_under(blade, x, y):
    """검 그림 뒤: 몸을 감싸는 불길."""
    lv = aura_level(blade)
    effects.draw_loop('n2-blade-aura', _g(x), _g(y), blade.o.time + blade.i * 0.11, variant=v16(blade.angle) * AURA_ROWS + lv)


def draw_over(blade, x, y):
    """검 그림 위: 칼날 가운데 심의 박동 (더하기). 쓰일 검은 더 세게 빨리 뛴다."""
    lv = aura_level(blade)
    a = 0.95 if lv == 3 else CORE_ALPHA[lv]
    rate = 1.0 + 0.35 * blade.o.phase + (0.8 if lv == 3 else 0.0)
    _draw_loop_added_variant('n2-blade-core', _g(x), _g(y), blade.o.time * rate + blade.i * 0.13, v16(blade.angle), a)


def _draw_loop_added_variant(name, x, y, t, variant, alpha):
    info = effects.sheet_info(name)
    fw, fh = info['frameSize']
    px, py = info['pivot']
    per = info['frames'] // info.get('variants', 1)
    i = variant * per + int(t * info['fps']) % per
    cols = info['columns']
    img = assets.image(f'effects/{name}.png')
    s = info.get('scale', 1)
    left, bottom = (i % cols) * fw, img.h - (i // cols + 1) * fh
    assets.draw_clip_added(img, left, bottom, fw, fh, x - px * s, y - (fh - py) * s, '', s, alpha * (0.6 if options.reduce_flash else 1.0))


def track(blade, dt):
    """갱신마다: 리본 점(꼬리 자리, 시각, 빠르기)을 남기고 오래된 것을 버린다. 나는 동안 옆 불티."""
    now = blade.o.time
    if blade.mode in ('stuck', 'gone') or blade.speed_now > 4000:       # 순간 자리 옮김은 리본을 끊는다
        blade.rib = []
        return
    a = math.radians(blade.angle)
    if blade.mode == 'return' and getattr(blade, 'folded', False):
        tx, ty = blade.x, blade.y                                   # 접힌 빛: 점 하나가 끈다
    else:
        tx, ty = blade.x - math.cos(a) * TAIL, blade.y - math.sin(a) * TAIL
    v = blade.speed_now
    rib = blade.rib
    if not rib or math.hypot(rib[-1][0] - tx, rib[-1][1] - ty) >= 4 or now - rib[-1][2] > 0.05:
        rib.append((tx, ty, now, v))
    life = RIB_LIFE[0] + (RIB_LIFE[1] - RIB_LIFE[0]) * min(1.0, v / RIB_FAST)
    while rib and now - rib[0][2] > life:
        rib.pop(0)
    if v >= BOW_V and blade.mode in ('fly', 'held', 'return'):
        blade.spark_t = getattr(blade, 'spark_t', 0.0) + dt
        if blade.spark_t >= SPARK_EVERY:
            blade.spark_t = 0.0
            effects.spawn('n2-sparks', _g(tx), _g(ty), duration=0.35, variant=RNG.randrange(3))


def draw_ribbon(blade):
    """지나온 길(꼬리 자리)을 따라 리본 조각을 겹쳐 잇는다: 머리는 굵고 밝고, 뒤로 갈수록 가늘고 찢긴다."""
    rib = blade.rib
    if len(rib) < 2:
        return
    a = math.radians(blade.angle)
    head = (blade.x - math.cos(a) * (0 if getattr(blade, 'folded', False) and blade.mode == 'return' else TAIL - 6),
            blade.y - math.sin(a) * (0 if getattr(blade, 'folded', False) and blade.mode == 'return' else TAIL - 6))
    pts = [head] + [(x, y) for x, y, _t, _v in reversed(rib)]
    total = 0.0
    segs = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        if d > 1e-3:
            segs.append((x0, y0, x1, y1, d))
            total += d
    if total < 8:
        return
    volley = blade.o.state == 'ATTACK' and blade.o.pattern == 'volley' and blade.mode in ('held', 'fly')
    n = min(RIB_MAX, int(total / RIB_STEP) + 1)
    step = total / n
    k, run = 0, 0.0
    out = []
    for j in range(n):
        want = j * step
        while k < len(segs) - 1 and run + segs[k][4] < want:
            run += segs[k][4]
            k += 1
        x0, y0, x1, y1, d = segs[k]
        u = min(1.0, max(0.0, (want - run) / d))
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        f = j / max(1, n - 1)
        lv = min(4, int(f * 5))
        dx, dy = x0 - x1, y0 - y1
        if volley:                                                  # 일제 관통: 꼬리가 나선으로 감긴다 (두 가닥이 꼬인다)
            nx, ny = -dy / d, dx / d
            w = math.sin(want * 0.06 - blade.o.time * 18 + blade.i) * 9 * (0.4 + f)
            out.append((x + nx * w, y + ny * w, v32(dx, -dy), min(4, lv + 1)))
            out.append((x - nx * w, y - ny * w, v32(dx, -dy), min(4, lv + 1)))
        else:
            out.append((x, y, v32(dx, -dy), lv))
    for x, y, v, lv in reversed(out):                               # 꼬리부터 (머리가 위)
        effects.draw_sheet_frame('n2-ribbon', _g(x), _g(y), (lv + 0.5) / 5, variant=v, glow=0.7 if lv == 0 else 0.0)


def draw_bow(blade):
    if blade.speed_now < BOW_V or blade.mode not in ('fly', 'held') or blade.hurt is None:
        return
    tx, ty = blade.tip()
    effects.draw_loop('n2-bow', _g(tx), _g(ty), blade.o.time + blade.i * 0.05, variant=v16(blade.angle))


def draw_folded(blade):
    """빛줄기로 접힌 채 돌아가는 검: 리본이 몸이고, 머리에 작은 빛 점."""
    effects.draw_sheet_frame('n1-orbit-glow', _g(blade.x), _g(blade.y), 0.05, variant=2)


def fold(blade):
    """돌아가기 시작: 검이 빛줄기로 접힌다."""
    effects.spawn('n2-fold', _g(blade.x), _g(blade.y), duration=0.2, variant=v16(blade.angle))


def reform(x, y):
    effects.spawn('n2-reform', _g(x), _g(y), duration=0.28)


# ----------------------------------------------------------------------------------------------------------------
# ② 사이: 꽂힘·뽑힘, 패턴마다 하나
class StuckGlow:
    """꽂힌 자리에서 번지는 금과 새는 빛 (짧게 꽂혔다 돌아가는 검: 0.12~0.5초)."""

    def __init__(self, x, y, life=0.45):
        self.x, self.y, self.life, self.t = _g(x), _g(y), life, 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.life:
            game_world.remove_object(self)

    def draw(self):
        effects.draw_loop('n2-stuck', self.x, self.y, self.t)


@_fx_only()
def stuck(x, floor_y, life=0.45):
    game_world.add_object(StuckGlow(x, floor_y, life), game_world.LAYER_EFFECT)


STUCK_UP = 4                             # 꽂힌 검의 불길은 위(+90도) 방향 줄로: 혀가 바닥에서 솟아 손잡이 위로 찢겨 오른다
STUCK_MID = 14                           # 그 줄의 기운 띠 아래 끝(u -7 논리 px)이 바닥에 닿는 높이 (꽂힌 검 그림 34x54, 발 = 바닥)
STUCK_WARN = 0.2                         # 뽑히기 전 이만큼은 밝아진다 (곧 돌아간다는 신호)


def _stuck_hot(sb):
    return sb.life - sb.time < STUCK_WARN


@_fx_only()
def stuck_under(sb):
    """검 비로 오래 꽂힌 검(StuckBlade) 그림 아래: 꽂힌 자리의 금·새는 빛 + 검 몸을 감싸는 불길(꽂혀 있는 내내).
    뽑히기 직전 STUCK_WARN초는 hot 줄."""
    o = sb.owner
    lv = 3 if _stuck_hot(sb) else max(0, min(2, o.phase - 1))
    effects.draw_loop('n2-stuck', _g(sb.x), _g(sb.y), sb.time)
    effects.draw_loop('n2-blade-aura', _g(sb.x), _g(sb.y + STUCK_MID), sb.time + sb.x * 0.003,
                      variant=STUCK_UP * AURA_ROWS + lv)


@_fx_only()
def stuck_over(sb):
    """꽂힌 검 그림 위: 칼날의 심이 박동한다 (새는 빛이 뛰는 박자). 뽑히기 직전엔 세고 빠르게."""
    hot = _stuck_hot(sb)
    beat = 0.5 + 0.5 * math.sin(sb.time * (14.0 if hot else 5.0))
    a = 0.95 if hot else 0.25 + 0.35 * beat
    _draw_loop_added_variant('n2-blade-core', _g(sb.x), _g(sb.y + STUCK_MID), sb.time * (2.5 if hot else 1.0), STUCK_UP, a)


@_fx_only()
def chunk_glow(chunk):
    """던진 결정 조각: 날아가는 동안 둘레의 진홍 빛 (조각 그림 아래)."""
    effects.draw_loop('n1-blade-glow', _g(chunk.x), _g(chunk.y), chunk.time)


@_fx_only()
def chunk_trail(chunk, dt):
    """던진 결정 조각: 지나온 자리에 불티 (0.06초마다)."""
    chunk.spark_t = getattr(chunk, 'spark_t', 0.0) + dt
    if chunk.spark_t >= 0.06:
        chunk.spark_t = 0.0
        effects.spawn('n2-sparks', _g(chunk.x - chunk.vx * 0.02), _g(chunk.y - chunk.vy * 0.02), duration=0.3,
                      variant=RNG.randrange(3))


@_fx_only()
def pull(x, floor_y):
    effects.spawn('n2-pull', _g(x), _g(floor_y), duration=0.45)


@_fx_only()
def thorns(x, floor_y):
    effects.spawn('n2-thorns', _g(x), _g(floor_y), duration=0.5)


def draw_shaft(x, y_bottom, y_top, t):
    """검 비: 떨어지는 검 위로 하늘에서 내려온 세로 빛줄기 (n2-shaft 타일)."""
    info = effects.sheet_info('n2-shaft')
    names = info['beam_frames']
    nm = 'full0' if int(t * 30) % 2 == 0 else 'full1'
    _draw_beam_frame('n2-shaft', names.index(nm), x, y_bottom, y_top)


def _draw_beam_frame(name, f, cx, y_bottom, y_top, alpha=1.0):
    info = effects.sheet_info(name)
    fw, fh = info['frameSize']
    s = info.get('scale', config.EFFECT_SCALE)
    img = assets.image(f'effects/{name}.png')
    g = effects.glow_of(name)
    gi = assets.image(g) if g else None
    x = _g(cx) - info['pivot'][0] * s
    y, top = _g(y_bottom), _g(y_top)
    ga = effects.GLOW_ALPHA * alpha * (0.5 if options.reduce_flash else 1.0)
    while y < top:
        rows = min(fh, (top - y) // s)
        if rows <= 0:
            break
        if gi is not None:
            assets.draw_clip_added(gi, f * fw, 0, fw, rows, x, y, '', s, ga)
        assets.draw_clip(img, f * fw, 0, fw, rows, x, y, '', s)
        y += rows * s


def prison_bolts(owner):
    """검 감옥이 좁혀 드는 동안 이웃한 검 사이를 잇는 번개 (n1-arc 마디, 두 칼끝에서 가운데로)."""
    import enemy_fx
    bl = owner.pd.get('blades') or []
    if len(bl) < 2:
        return
    frame = ('arc0', 'arc1', 'arc2')[int(owner.time * 30) % 3]
    for i, a in enumerate(bl):
        if (i + int(owner.time * 15)) % 3 == 2:                   # 몇 줄은 꺼진다 (깜빡이는 번개)
            continue
        b = bl[(i + 1) % len(bl)]
        (x0, y0), (x1, y1) = (a.x, a.y), (b.x, b.y)
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln < 24 or ln > 420:
            continue
        ang = math.atan2(y1 - y0, x1 - x0)
        enemy_fx.draw_segments('n1-arc', frame, x0, y0, ang, ln * 0.5)
        enemy_fx.draw_segments('n1-arc', frame, x1, y1, ang + math.pi, ln * 0.5)


@_fx_only()
def rise_dust(x, floor_y):
    effects.spawn('n2-rise-dust', _g(x), _g(floor_y), duration=0.7)


@_fx_only()
def meteor_tail(x, y, t):
    effects.draw_loop('n2-meteor-tail', _g(x), _g(y), t)


@_fx_only()
def cast(owner, floor_y):
    """기술을 쓸 때 발밑에서 치솟는 기운."""
    effects.spawn('n2-cast', _g(owner.x), _g(floor_y), duration=0.5)


# ----------------------------------------------------------------------------------------------------------------
# ③ 남음: 그을음·잔불·연기 -> 어두운 자국
class Scars:
    """방에 남는 싸운 흔적. 타일 층(주인공·적·노란 예고 아래)에 그린다. 처음 3초는 n2-scorch 재생, 그 뒤 마지막 장(어둡고 낮다)."""

    def __init__(self):
        self.items = []                 # [x, y, 줄, 나이]

    def add(self, x, y, big):
        for it in self.items:            # 같은 자리에 겹치면 새로 쓰지 않고 다시 달군다
            if abs(it[0] - x) < 24 and abs(it[1] - y) < 8:
                it[3] = 0.0
                it[2] = max(it[2], 1 if big else 0)
                return
        self.items.append([_g(x), _g(y), 1 if big else 0, 0.0])
        if len(self.items) > SCAR_CAP:
            self.items.pop(0)

    def update(self, dt):
        for it in self.items:
            it[3] += dt

    def draw(self):
        for x, y, v, age in self.items:
            k = min(0.999, age / SCAR_LIVE)
            effects.draw_sheet_frame('n2-scorch', x, y, k, variant=v, glow=1.0 if age < 1.0 else 0.0)


def _scars():
    for o in game_world.world[game_world.LAYER_TILES]:
        if isinstance(o, Scars):
            return o
    s = Scars()
    game_world.add_object(s, game_world.LAYER_TILES)
    return s


@_fx_only()
def scar(x, floor_y, big=False):
    _scars().add(x, floor_y, big)
    assets.play_new('z2_scorch')                                         # Z2: 뜨거운 자국이 바닥을 지지는 소리 (SFX_LIMIT)


@_fx_only()
def hero_cut(player, from_x):
    """주인공이 N-00에게 맞았다: 몸 위로 진홍 베인 줄 한 번 (주인공 공통 피격 연출 위에 겹친다)."""
    import config as c
    cx, cy = player.x, player.y + c.PLAYER_HB_H * 0.5
    flip = from_x is not None and from_x > player.x
    effects.spawn('n2-hero-cut', _g(cx), _g(cy), flip=flip, duration=0.22, variant=RNG.randrange(2))


# ----------------------------------------------------------------------------------------------------------------
# ④ 방
FLARE_LIFE = 0.35                       # N2-fix 4: 큰 공격의 빛은 닿은 자리에서 번지고 이만큼만 (예전: 화면 가장자리 전체, 0.6초)


class Edge:
    """방의 반응 (이펙트 층의 맨 끝에 한 번만). 이름은 N2 그대로지만 N2-fix부터 화면 가장자리는 붉히지 않는다:
    붉은 가장자리가 심장 박자로 뛰는 것은 주인공의 체력 낮음·기절 신호(atmosphere·ui의 붉은 비네트 그림)라서.
    - 큰 공격: 내려친 자리에서 바닥을 따라 번지는 빛(n2-flare, FLARE_LIFE초).
    - 3페이즈: 재가 화면을 가로질러 날리고, N-00 뒤 배경 쪽에 진홍 빛이 천천히 숨 쉰다(BackGlow, 캐릭터 아래).
    base() = 그 배경 빛의 세기."""

    def __init__(self, owner):
        self.owner = owner
        self.flares = []                # [x, y, 지난 시간, 세기]
        self.t = 0.0
        self.back = BackGlow(self)
        game_world.add_object(self.back, game_world.LAYER_BACKGROUND)

    def flare(self, x, y, k):
        self.flares.append([x, y, 0.0, k])
        del self.flares[:-4]

    def update(self, dt):
        self.t += dt
        for f in self.flares:
            f[2] += dt
        self.flares = [f for f in self.flares if f[2] < FLARE_LIFE]
        o = self.owner
        if not o.alive and o.dead_time > 2.0:
            game_world.remove_object(self)

    def base(self):
        o = self.owner
        if not o.alive:
            return 0.0
        return 0.3 + 0.06 * math.sin(self.t * 2.2) if o.phase >= 3 else 0.0

    def draw(self):
        import camera
        for x, y, t, k in self.flares:
            a = k * (1 - t / FLARE_LIFE) ** 1.5
            if a > 0.02:
                effects.draw_sheet_frame('n2-flare', _g(x), _g(y), 0.0, glow=a)
        if self.owner.alive and self.owner.phase >= 3:                 # 재가 날린다 (화면 좌표에 묶인 몇 자리)
            left, bottom = camera.to_world(0, 0)
            sx, sy = effects.shake_offset()
            left, bottom = left - sx, bottom - sy
            for i, (fx_, fy_) in enumerate(((0.12, 0.8), (0.36, 0.55), (0.62, 0.85), (0.85, 0.4), (0.5, 0.2))):
                x = left + (fx_ * config.SCREEN_W + self.t * (22 + i * 5)) % config.SCREEN_W
                y = bottom + (fy_ * config.SCREEN_H - self.t * (14 + i * 3)) % config.SCREEN_H
                effects.draw_loop('n1-ash', _g(x), _g(y), self.t + i * 0.4)


class BackGlow:
    """3페이즈: N-00 뒤 바닥에서 배경 벽으로 번지는 옅은 진홍 빛 (배경 층, 방 그림 바로 뒤 = 캐릭터·이펙트 아래)."""

    def __init__(self, edge):
        self.edge = edge

    def update(self, dt):
        if self.edge not in game_world.world[game_world.LAYER_EFFECT]:
            game_world.remove_object(self)

    def draw(self):
        a = self.edge.base()
        o = self.edge.owner
        if a <= 0.02 or not o.alive:
            return
        import origin
        f = origin.floor_at(o.room, o.x, o.y)
        effects.draw_sheet_frame('n2-flare', _g(o.x), _g(f), 0.0, glow=a * 1.4)


def edge(owner):
    for o in game_world.world[game_world.LAYER_EFFECT]:
        if isinstance(o, Edge) and o.owner is owner:
            return o
    e = Edge(owner)
    game_world.add_object(e, game_world.LAYER_EFFECT)
    return e


@_fx_only()
def ceiling(owner, n=4, spread=900.0):
    """천장에서 먼지·조각이 떨어진다: 화면 위쪽 가장자리(천장 칸이 보이면 그 아랫면)에서."""
    import camera
    left, bottom = camera.to_world(0, 0)
    top = bottom + config.SCREEN_H
    room = owner.room
    for i in range(n):
        x = owner.x + (i - (n - 1) / 2) * spread / max(1, n - 1) + RNG.uniform(-60, 60)
        x = max(left + 40, min(left + config.SCREEN_W - 40, x))
        y = min(top, room.height - config.TILE)
        effects.spawn('n2-ceiling', _g(x), _g(y), duration=1.1, variant=RNG.randrange(2))


@_fx_only()
def flicker(strength=0.35):
    """방 빛의 깜빡임: 아주 짧은 어둠 (타일 층, 보스·주인공·이펙트는 밝게 남는다)."""
    import weapon
    game_world.add_object(weapon.ExecDim(color=(20, 0, 6), strength=strength * (0.6 if options.reduce_flash else 1.0), life=0.22),
                          game_world.LAYER_TILES)


@_fx_only()
def room_hit(owner, weight, kick=(0.0, -1.0), x=None, y=None):
    """큰 공격이 닿았을 때 방이 반응한다. weight: 'big' / 'ult'. kick = 카메라를 미는 방향 (아래로 꽂히면 (0, -1)).
    (x, y) = 닿은 자리(바닥): 거기서 빛이 번진다 (없으면 N-00 발밑)."""
    big = weight == 'ult'
    if x is None:
        import origin
        x, y = owner.x, origin.floor_at(owner.room, owner.x, owner.y)
    edge(owner).flare(x, y, 1.0 if big else 0.7)
    ceiling(owner, 5 if big else 3)
    flicker(0.4 if big else 0.25)
    effects.add_kick(kick[0], kick[1], 14 if big else 9)
    assets.play_new('z2_room_quake')                                     # Z2: 방이 흔들리고 천장 흙이 떨어지는 꼬리 (SFX_LIMIT)


@_fx_only()
def pull_cam(dx, dy, px=6):
    """큰 것 직전의 아주 짧은 당김 (반대쪽으로 살짝)."""
    effects.add_kick(-dx, -dy, px)


# ----------------------------------------------------------------------------------------------------------------
# ⑤ 오버로드 폭발·남는 불
class Fires:
    """폭발이 지나간 자리의 불 (판정 없음): 바닥 위 몇 자리에서 2초 동안 타다 꺼진다."""
    LIFE = 2.2

    def __init__(self, spots):
        self.spots = spots              # [(x, y, 시작 지연)]
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.LIFE + 0.4:
            game_world.remove_object(self)

    def draw(self):
        for i, (x, y, d) in enumerate(self.spots):
            age = self.t - d
            if 0 <= age < self.LIFE - (i % 3) * 0.3:
                effects.draw_loop('n2-fire', x, y, self.t + i * 0.13)


@_fx_only()
def burst(owner, cx, cy, radius):
    """오버로드 폭발: 찢어진 불길 덩어리가 겹으로 밀려 나가고(n2-burst), 지나간 바닥에 불이 남고, 바닥은 그을린다."""
    import origin
    t0 = 0.25 if options.reduce_flash else 0.0
    e = effects.SheetEffect('n2-burst', _g(cx), _g(cy), duration=0.9)
    e.time = e.duration * t0 * 0.5
    game_world.add_object(e, game_world.LAYER_EFFECT)
    spots = []
    room = owner.room
    for i in range(9):
        x = cx + (i - 4) * radius / 4.4 + RNG.uniform(-24, 24)
        if not 0 < x < room.width:
            continue
        f = origin.floor_at(room, x, cy + 20)
        if abs(f - cy) > radius:
            continue
        spots.append((_g(x), _g(f), 0.12 + abs(i - 4) * 0.04))
        if i % 2 == 0:
            scar(x, f, big=abs(i - 4) < 2)
    game_world.add_object(Fires(spots), game_world.LAYER_EFFECT)
    room_hit(owner, 'ult', (0.0, 0.0), cx, origin.floor_at(room, cx, cy + 20))


# ----------------------------------------------------------------------------------------------------------------
# ⑤ 궁극기 컷인 (멈춤 안에서만: 세계가 서 있는 hit stop 동안 effects.hit_stop_left로 시간을 잰다)
class UltCutIn:
    """대검·오버로드 시작의 멈춤(0.45·0.36초) 안에 N-00의 눈 띠. 처음 한 번은 온전히(띠가 열리고, 눈이 미끄러지고, 닫힘),
    그 뒤로는 짧게(띠가 얇고 눈만 한 번 번쩍). 멈춤이 끝나면 사라진다: 예고 시간은 멈춘 동안 흐르지 않는다(지금 규칙 그대로)."""
    SCALE = 2                                   # N2-fix: PixelLab 눈 가까이 그림(1배 396x112)을 점 2px로 (예전: 얼굴 초상을 4~5배)
    IRIS = ((135, 57), (252, 57))               # 1배 그림의 두 눈동자 (tools/fx_n2.py CUT_IRIS)
    TOP = 30                                    # 띠는 화면 위 1/4 (위에서 30~270px): 노란 기둥 예고의 바닥 쪽·주인공 자리를 가리지 않는다

    def __init__(self, phase, total, full):
        self.row = 1 if phase >= 3 else 0
        self.total = max(0.05, total)
        self.full = full
        self.done = False

    def progress(self):
        return 1.0 - effects.hit_stop_left / self.total

    def update(self, dt):
        game_world.remove_object(self)              # 세계가 다시 움직이면 (멈춤이 끝나면) 사라진다

    def _fill(self, k, cy, cut_px):
        """띠를 채우는 시트(n2-cutin-fx): 찢긴 가장자리 빛·양옆 빛줄기·눈 뜰 때 번쩍임. 띠가 열린 만큼 가운데만."""
        info = effects.sheet_info('n2-cutin-fx')
        fw, fh = info['frameSize']
        n = info['columns']
        if options.reduce_flash and 0.12 < k < 0.4:                       # 번쩍임 줄이기: 흰 빛줄기 장을 건너뛴다
            k = 0.45
        i = min(n - 1, int(k * n))
        img = assets.image('effects/n2-cutin-fx.png')
        cut = min(fh, max(2, cut_px // self.SCALE))
        top = (fh - cut) // 2
        left, bottom = i * fw, img.h - (self.row + 1) * fh + top
        x, y = config.SCREEN_W // 2 - fw * self.SCALE // 2, cy - cut * self.SCALE // 2
        g = effects.glow_of('n2-cutin-fx')
        if g is not None:
            assets.draw_clip_added(assets.image(g), left, bottom, fw, cut, x, y, '', self.SCALE,
                                   effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0))
        assets.draw_clip(img, left, bottom, fw, cut, x, y, '', self.SCALE)

    def draw(self):
        if effects.hit_stop_left <= 0:
            return
        k = max(0.0, min(1.0, self.progress()))
        W, H = config.SCREEN_W, config.SCREEN_H
        info = effects.sheet_info('n2-cutin')
        fw, fh = info['frameSize']
        s = self.SCALE
        band = (effects.sheet_info('n2-cutin-fx')['frameSize'][1] * s) if self.full else 150
        if self.full:
            open_k = min(1.0, k / 0.16) if k < 0.82 else max(0.0, (1.0 - k) / 0.18)
        else:
            open_k = min(1.0, k / 0.12) if k < 0.6 else max(0.0, (1.0 - k) / 0.4)
        h = int(band * open_k) // 2 * 2
        if h < 4:
            return
        off = assets.draw_offset
        assets.draw_offset = (0, 0)
        try:
            cy = H - self.TOP - band // 2
            y0 = cy - h // 2
            assets.draw_rect_color(-16, y0, W + 32, h, (8, 2, 6))                   # 띠 (cut_in의 닫히는 띠와 같은 UI)
            self._fill(k, cy, h)
            slide = (1 - (1 - min(1.0, k / 0.7)) ** 3) * 60 if self.full else 0
            x = W // 2 - fw * s // 2 + int(90 - slide) // 2 * 2
            img = assets.image('effects/n2-cutin.png')
            cut = min(fh, max(1, (h - 8) // s))                                     # 열리는 동안은 가운데 줄만 (눈꺼풀이 열리듯)
            top = (fh - cut) // 2
            assets.draw_clip(img, 0, img.h - fh + top, fw, cut, x, cy - cut * s // 2, '', s)
            lo, hi = (0.14, 0.36) if self.full else (0.1, 0.3)
            if not options.reduce_flash and lo < k < hi and h >= 60:              # 눈을 뜨는 순간 두 눈동자가 번쩍 (진홍 빛)
                fy = cy - fh * s // 2
                for ix, iy in self.IRIS:
                    effects.draw_sheet_frame('n1-orbit-glow', x + ix * s, fy + (fh - iy) * s, 0.0, variant=2)
        finally:
            assets.draw_offset = off


@_fx_only(False)
def ult_cutin(owner, total):
    """멈춤과 함께 부른다 (origin_fx.ult_start 바로 뒤). 한 싸움에서 처음 한 번은 온전히."""
    full = not getattr(owner, '_n2_cut_seen', False)
    owner._n2_cut_seen = True
    stop = total * (0.6 if options.reduce_flash else 1.0)
    game_world.add_object(UltCutIn(owner.phase, stop, full), game_world.LAYER_UI)
    assets.play_new('n2_cutin' if full else 'n2_cutin_short')
    return full


# ----------------------------------------------------------------------------------------------------------------
# ⑤ 페이즈 전환: 검이 한꺼번에 펼쳐지고 -> 방이 어두워지는 정적 -> 터짐
SHIFT_SPREAD = 2.1                      # 전환 중 검이 펼쳐지는 반지름 배율


@_fx_only(1.0)
def shift_radius(state_time):
    """SHIFT(0.8초) 동안 맴도는 반지름 배율: 0~0.35 펼쳐짐, 0.35~0.75 멈춘 듯 떨림(정적), 그 뒤 터지며 돌아온다."""
    if state_time < 0.35:
        e = state_time / 0.35
        return 1.0 + (SHIFT_SPREAD - 1.0) * (1 - (1 - e) ** 3)
    return SHIFT_SPREAD


@_fx_only()
def shift_begin(owner):
    import weapon
    game_world.add_object(weapon.ExecDim(color=(14, 0, 4), strength=0.55 if not options.reduce_flash else 0.4, life=1.1),
                          game_world.LAYER_TILES)
    assets.play_new('n2_phase')


@_fx_only()
def shift_burst(owner, cx, cy):
    """정적 뒤 터짐: 폭발(작게) + 가장자리 빛 + 천장 + 검마다 맺힘."""
    e = effects.SheetEffect('n2-burst', _g(cx), _g(cy), duration=0.9)
    if options.reduce_flash:
        e.time = 0.12
    game_world.add_object(e, game_world.LAYER_EFFECT)
    for b in owner.blades:
        reform(b.x, b.y)
    assets.play_new('z2_phase_burst')                                    # Z2: 정적 뒤 터짐 (검마다 다시 맺힘)
    room_hit(owner, 'ult', (0.0, 0.0))
