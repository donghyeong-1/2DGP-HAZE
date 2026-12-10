"""B1 (2026-12-11) 원형의 검 전용 이펙트 시트 (b1-*). 보스 N-00 시트(origin-*·n1-*)와 따로 굽는다: 보스 쪽을 고쳐도 무기는 흔들리지 않는다.

사용자 (12/11) "이펙트도 좀더 있어야할듯 보스의 원형의검이랑 일반 원형의검". 칸마다 세 겹(모임·출발 / 지나간 자리 / 닿음·남는 것).
haze-fx 절차: 도형이 아니라 입자·칸 계산(shade)으로, 색은 fxkit.RAMPS만, 색 층은 0/255, 빛 층만 부드럽게. 회전은 구울 때(16방향).

  python tools/fx_b1_blades.py --look b1-slash      # 모아 보기 shots/fx/<이름>.png (게임 파일은 그대로)
  python tools/fx_b1_blades.py                      # 전부 굽기 assets/effects/b1-*.png·json, assets/light/glow_b1-*.png
  python tools/fx_b1_blades.py b1-burst b1-storm    # 일부

  b1-slash     두께 있는 진홍 베기 자국 (길이 150도트 = 화면 300px, 16방향, 기준점 = 자국 가운데). 1타·2타(엇갈린 둘 = X)·대시·되돌아옴
  b1-lance     같은 꼴, 길이 230도트 (공중 평타 '검 쏘기'·내려찍기)
  b1-pierce    굵고 긴 꿰뚫기 자국 길이 280도트 (지상 차징 나감)
  b1-fan       3타: 어긋난 세 겹 부채 (오른쪽 반구 9방향, 왼쪽은 좌우 뒤집기, 기준점 = 몸 가운데)
  b1-burst     강화 1단계 '한 점에서 터지는 한 방': 여섯 줄기가 모임 -> 흰 덩이 -> 여섯 갈래 꽃잎 (보라 기운)
  b1-storm     강화 2단계 '검 폭풍': 둘레가 어두운 납작한 소용돌이 + 다섯 번 베임 + 끝에 흩어지며 터짐 (금 기운)
  b1-hit       원형의 검 타격: 베인 줄 + 결정 파편 (16방향)
  b1-stick     검이 바닥·벽에 꽂힌 자리: 금이 가고 붉게 식는다 (바닥·오른벽·왼벽·천장 4가지)
  b1-flow      출발: 손 쪽 번쩍 + 조준 쪽으로 흐르는 기운 (16방향)
  b1-ult-swell 궁극기: 머리 위에서 여섯 자루가 수십 자루로 불어나는 순간의 빛
  b1-ult-beam  궁극기: 화면을 세로로 가르는 빛 (기준점 = 아래 가운데, 높이 380도트 = 화면 760px)
  b1-ult-crack 궁극기: 대검이 꽂힌 자리에서 바닥 윗면을 따라 좌우로 번지는 금 (B1-fix)
  b1-ult-ray   궁극기: 검마다 하늘에서 적까지 빛줄기 + 꽂힌 자리 터짐 (기울기 0·22.5·45도, 반대쪽은 뒤집기, B1-fix)
  b1-ult-mark  궁극기: 대검이 떨어질 자리에 먼저 서는 화면 높이의 가는 세로 빛 (B1-fix)
  b1-ult-great 궁극기: 대검이 꽂힐 때 굵은 빛기둥 + 바닥을 따라 번지는 띠 (B1-fix)
  b1-shot      공중 평타 '검 쏘기'의 줄기 하나 (길이 270도트 = 화면 540px, 가늘다. 여섯 줄기가 띠 폭에 나란히, B1-fix)
  (그림) b1_greatblade: 궁극기 대검. N-00 대검 그림을 읽어 테두리를 밝게 다시 칠한 무기용 사본 (보스 그림은 건드리지 않는다)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_fx2 as M  # noqa: E402
from fxkit import (CHUNK, EMBER, FLAME, MOTE, SHARD, SPARK, STREAK, TAU, WHITE, Lights, Particles, Rng, RAMPS,  # noqa: E402
                   out_expo)

fx = M.fx
np = fx.np
CR, VI, GO = RAMPS['crimson'], RAMPS['violet'], RAMPS['gold']
DEEP = [(26, 4, 12), (48, 8, 22), (78, 12, 32), (120, 18, 44), (168, 30, 60)]        # 소용돌이 둘레의 어두운 띠
PETAL1 = [VI[1], CR[1], CR[2], CR[3], WHITE]          # 1단계 꽃잎: 가장자리가 보라 (단계 색)
PETAL2 = [GO[1], CR[1], CR[2], CR[3], WHITE]          # 2단계: 가장자리가 금
ROSE = [(92, 10, 36), (168, 24, 60), (236, 70, 96), (255, 176, 196), (255, 255, 255)]


def _n1(x, seed=0.0):
    """부드러운 1차원 잡음 0~1 (사인 셋을 섞는다: 같은 간격 무늬가 나오지 않게 진동수를 서로 나누어떨어지지 않게)."""
    return 0.5 + 0.22 * np.sin(x * 1.7 + seed * 3.1) + 0.17 * np.sin(x * 3.9 + seed * 1.3 + 1.1) + 0.11 * np.sin(x * 8.3 + seed * 5.7)


def _rot(p, deg):
    a = math.radians(deg)
    ux, uy = math.cos(a), -math.sin(a)            # 그림판은 y가 아래
    along = p.X * ux + p.Y * uy
    perp = -p.X * uy + p.Y * ux
    return along, perp, ux, uy


def _band(r, cool=0):
    """가운데 거리 비 r(0 = 심)을 색 띠 번호로: 흰 심 -> 밝은 진홍 -> 진홍 -> 어두운 진홍 -> 가장자리 검붉음. cool만큼 식었다."""
    idx = np.where(r < 0.2, 4, np.where(r < 0.42, 3, np.where(r < 0.66, 2, np.where(r < 0.86, 1, 0))))
    return np.where(r < 1.0, np.maximum(idx - cool, 0), -1)


# =====================================================================================================
# 베기 자국 (slash·lance·pierce): 꼬리(몸 쪽) 가늘게 -> 끝 쪽으로 굵게 -> 찢어진 끝. 첫 장은 줄 전체가 한 번 번쩍
# =====================================================================================================
def _streak_create(length, width):
    def create(o):
        rng = Rng(o['seed'])
        ps = Particles(rng, CR)
        lights = Lights()
        d = o.get('dir', 0.0)
        a = math.radians(d)
        ux, uy = math.cos(a), -math.sin(a)
        L = length
        for i in range(9):                                     # 끝 쪽에서 앞으로 튀는 결정 조각과 불티
            s = rng.range(0.55, 1.0)
            x, y = ux * (s - 0.5) * L, uy * (s - 0.5) * L
            sp = rng.range(60, 200)
            t = a + rng.range(-0.7, 0.7)
            ps.spawn(SHARD if i % 3 else CHUNK, x, y, math.cos(t) * sp, -math.sin(t) * sp, rng.range(0.14, 0.3), rng.range(0.6, 1.0),
                     delay=rng.range(0.02, 0.08), ramp=CR)
        ps.burst(SPARK, ux * L * 0.45, uy * L * 0.45, 6, (180, 420), (0.08, 0.18), spread=0.9, aim=math.atan2(uy, ux))
        lights.add(ux * L * 0.3, uy * L * 0.3, width * 3, CR[2], 70, 0.18)
        seed = rng.range(0, 9)
        bow = width * rng.range(0.5, 0.9)                          # 살짝 휜다 (곧은 광선이 아니라 베고 지나간 자국)
        fringe = [(rng.range(0.15, 0.6), rng.range(0.55, 0.95), rng.pick((-1, 1)) * rng.range(1.0, 1.5)) for _ in range(3)]
        t = [0.0]

        class F:
            def update(self, dt):
                t[0] += dt
                ps.update(dt)
                lights.update(dt)

            def draw(self, p):
                u = t[0] / o['dur']
                along, perp, _, _ = _rot(p, d)
                s = along / L + 0.5
                perp = perp - bow * np.sin(np.clip(s, 0, 1) * math.pi)
                sc = np.clip(s, 0, 1)
                prof = (sc ** 0.6) * ((1 - sc) ** 0.3) / 0.564
                rough = 0.8 + 0.4 * _n1(sc * 9.0, seed)
                if u < 0.12:                                       # 줄 전체가 한 번 번쩍 (가늘고 흰 심)
                    w = width * 0.5 * np.maximum(prof, 0.35)
                    r = np.abs(perp) / np.maximum(w, 0.4)
                    idx = np.where(r < 0.5, 4, np.where(r < 1.0, 3, -1))
                    idx = np.where((s >= 0) & (s <= 1.02), idx, -1)
                    p.put_ramp((slice(None), slice(None)), idx, CR)
                    p.glow_line(-ux * L * 0.5, -uy * L * 0.5, ux * L * 0.5, uy * L * 0.5, width * 1.6, CR[3], 150)
                else:
                    v = min(1.0, (u - 0.12) / 0.88)
                    gone = max(0.0, (v - 0.25) / 0.75) * 1.15                  # 꼬리부터 걷힌다
                    w = width * prof * rough * (1.0 - 0.55 * v)
                    r = np.abs(perp) / np.maximum(w, 0.3)
                    cool = 0 if v < 0.3 else 1 if v < 0.7 else 2
                    idx = _band(r, cool)
                    torn = (sc > 0.86) & (_n1(perp * 1.3 + sc * 20, seed + 2) < (sc - 0.86) / 0.14 + 0.15)   # 찢어진 끝
                    ragged = s < gone + 0.08 * (_n1(perp * 0.9, seed + 4) - 0.5) * 2               # 걷히는 자리도 들쭉날쭉
                    idx = np.where(torn | ragged | (s < 0) | (s > 1.0), -1, idx)
                    if v < 0.7:                                                       # 가장자리에서 떨어져 나간 가는 실 (한쪽 가장자리만)
                        for f0, f1, side in fringe:
                            f1v = f1 - 0.3 * v
                            if f1v <= max(f0, gone):
                                continue
                            off = perp - side * width * prof * rough
                            m = (np.abs(off) < 0.7) & (s > max(f0, gone)) & (s < f1v)
                            p.put_ramp((slice(None), slice(None)), np.where(m, 2 if v < 0.35 else 1, -1), CR)
                    p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if v < 0.55 else 1.0 - (v - 0.55) / 0.5)
                    if v < 0.6:
                        p.glow_line(ux * L * (gone - 0.5), uy * L * (gone - 0.5), ux * L * 0.5, uy * L * 0.5, width * 1.4, CR[2],
                                    90 * (1 - v / 0.6))
                ps.draw(p)
                lights.draw(p)
        return F()
    return create


# =====================================================================================================
# 3타 부채: 반지름이 다른 세 겹 초승달이 조금씩 늦게, 서로 어긋난 각도로 쓸고 지나간다 (side +1: 위 -> 아래로 쓸기)
# =====================================================================================================
def _fan_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    d = o.get('dir', 0.0)
    R = 170.0
    half = 70.0
    arcs = [(0.62, 12.0, 0.0, 6), (0.81, 15.0, 0.035, -4), (1.0, 18.0, 0.07, 3)]
    a0 = math.radians(d)
    for k in range(10):                                       # 끝자리에서 바깥으로 튀는 불티
        th = a0 - math.radians(rng.range(-half, half))
        rr = R * rng.range(0.7, 1.0)
        ps.spawn(SPARK, math.cos(th) * rr, -math.sin(th) * rr, math.cos(th) * rng.range(80, 220), -math.sin(th) * rng.range(80, 220),
                 rng.range(0.08, 0.18), delay=rng.range(0.04, 0.16))
    for k in range(6):
        th = a0 + math.radians(rng.range(-half, half))
        ps.spawn(SHARD, math.cos(th) * R * 0.9, -math.sin(th) * R * 0.9, math.cos(th) * 120, -math.sin(th) * 120,
                 rng.range(0.2, 0.32), rng.range(0.6, 1.0), delay=rng.range(0.05, 0.14), ramp=CR)
    seed = rng.range(0, 9)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            tt = t[0]
            rr = np.hypot(p.X, p.Y)
            th = np.degrees(np.arctan2(-p.Y, p.X)) - d
            th = (th + 180) % 360 - 180                                    # 조준에서 잰 각 (위가 +)
            for frac, wid, delay, skew in arcs:
                u = (tt - delay) / 0.2
                if u <= 0:
                    continue
                front = half + 8 - (2 * half + 16) * min(1.0, out_expo(min(u, 1.0)))   # 위(+half)에서 아래로 쓸어 간다
                tail = half + 8 - (2 * half + 16) * max(0.0, (u - 0.45) / 0.9)
                span = (th <= tail) & (th >= front)
                c = (th - skew + half) / (2 * half)                        # 0(아래 끝) ~ 1(위 끝)
                prof = np.clip(np.sin(np.clip(c, 0, 1) * math.pi), 0, 1) ** 0.7
                lead = np.clip(1.0 - (th - front) / 30.0, 0, 1)            # 쓸고 가는 앞쪽이 더 굵고 희다
                w = wid * prof * (0.75 + 0.5 * lead) * (0.85 + 0.3 * _n1(th * 0.2, seed + frac)) * (1.0 - 0.5 * max(0, u - 1.0))
                r = np.abs(rr - R * frac) / np.maximum(w, 0.3)
                cool = 0 if u < 0.8 else 1 if u < 1.3 else 2
                idx = np.where(span, _band(r, cool), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if u < 1.2 else max(0.0, 1.0 - (u - 1.2) / 0.6))
                if u < 1.0:
                    fa = math.radians(d + front + 4)
                    p.glow(math.cos(fa) * R * frac, -math.sin(fa) * R * frac, 22, CR[3], 90 * (1 - u))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# 1단계: 여섯 줄기 모임 (0 ~ 0.13) -> 흰 덩이 -> 여섯 갈래 꽃잎이 바깥으로 터져 나가 부서진다. 보라 기운이 감싼다
# =====================================================================================================
BURST_AT = 0.13                     # 꽂히는 순간 (blades.py의 1단계 타격 시각과 같다)


# (B1-fix: 1단계 시트는 아래 _burst_create로 다시 그렸다)


# =====================================================================================================
# 2단계 검 폭풍: 어두운 둘레 띠가 돌며 좁혀 들고, 금빛 물살 + 다섯 번 베인 줄, 끝에 바깥으로 흩어지며 터진다
# =====================================================================================================
STORM_HITS = (0.10, 0.22, 0.34, 0.46, 0.60)     # blades.py의 2단계 타격 시각과 같다 (마지막이 터짐)
STORM_RX, STORM_RY = 120.0, 52.0                # 소용돌이 타원 반지름 (도트: 화면 240 x 104)


def _storm_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, GO)
    lights = Lights()
    cuts = [(at, rng.range(-50, 50) + (0 if k % 2 else 180), rng.range(0.8, 1.15)) for k, at in enumerate(STORM_HITS[:-1])]
    end = STORM_HITS[-1]
    for k in range(36):                                          # 흩어지며 터짐: 금·진홍 불덩이와 파편이 바깥으로
        a = rng.range(0, TAU)
        sp = rng.range(150, 380)
        ps.spawn(FLAME if k % 3 == 0 else SHARD if k % 3 == 1 else SPARK, math.cos(a) * 30, math.sin(a) * 14,
                 math.cos(a) * sp, math.sin(a) * sp * 0.5, rng.range(0.14, 0.34), rng.range(0.8, 1.6), delay=end + rng.range(0, 0.03),
                 ramp=fx.heat_ramp(GO) if k % 3 == 0 else CR if k % 3 == 1 else GO[:4])      # B1-fix: 불티 머리가 희지 않게 (금)
    for at, ang, ln in cuts:                                     # 베일 때마다 끝에서 튀는 불티
        a = math.radians(ang)
        ps.burst(SPARK, math.cos(a) * 60, -math.sin(a) * 26, 4, (100, 260), (0.06, 0.14), spread=0.8, aim=math.atan2(-math.sin(a), math.cos(a)),
                 delay=(at, at + 0.02), ramp=GO[:4])
    for k in range(24):                                          # 바깥에서 안으로 감겨 드는 금빛 물살 알갱이
        a = rng.range(0, TAU)
        r = rng.range(0.8, 1.15)
        ps.spawn(MOTE, math.cos(a) * STORM_RX * r, math.sin(a) * STORM_RY * r, -math.sin(a) * 160 - math.cos(a) * 60,
                 math.cos(a) * 70 - math.sin(a) * 25, rng.range(0.25, 0.45), delay=rng.range(0.0, 0.45), ramp=GO)
    seed = rng.range(0, 9)
    winds = []
    for k in range(11):
        ramp = GO if k % 3 else CR
        winds.append((rng.range(0.55, 1.08), rng.range(0, TAU), rng.range(0.5, 1.9), rng.range(7.0, 13.0), rng.range(1.2, 2.8),
                      ramp, 2 if k % 4 else 1))
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            if abs(t[0] - end) < dt * 0.6:
                lights.add(0, 0, 60, GO[2], 140, 0.3)
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            tt = t[0]
            if tt < end + 0.05:                                     # 바람 줄기: 반지름·길이·빠르기가 저마다 다른 호가 돌며 좁혀 든다
                k = min(1.0, tt / 0.12)
                shrink = 1.0 - 0.2 * min(1.0, tt / end)
                for (r0, a0, ln, sp, wd, ramp, ci) in winds:
                    a_ = a0 + sp * tt
                    r = r0 * shrink
                    p.ring(0, 0, r * STORM_RX, wd * k, ramp[ci], sy=STORM_RY / STORM_RX, a0=a_, a1=a_ + ln * k)
                    p.ring(0, 0, r * STORM_RX, max(0.8, wd * 0.45) * k, ramp[min(4, ci + 1)], sy=STORM_RY / STORM_RX,
                           a0=a_ + ln * 0.55 * k, a1=a_ + ln * k)                        # 앞쪽 끝이 더 밝다
                p.glow(0, 0, 60, GO[2], 55 * k)
            for at, ang, ln in cuts:                               # 베인 줄: 가운데를 가로질러 번쩍 그어지고 식는다
                v = (tt - at) / 0.16
                if 0 <= v < 1.0:
                    along, perp, ux, uy = _rot(p, ang)
                    L = 130 * ln
                    s = along / L + 0.5
                    sc = np.clip(s, 0, 1)
                    w = 6.0 * np.sin(sc * math.pi) ** 0.6 * (1 - 0.6 * v)
                    r = np.abs(perp / 0.45) / np.maximum(w, 0.3) if False else np.abs(perp) / np.maximum(w, 0.3)
                    idx = np.where((s >= 0.1 * v) & (s <= 1), _band(r, 0 if v < 0.4 else 1), -1)
                    p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if v < 0.6 else 1 - (v - 0.6) / 0.4)
                    p.glow_line(-ux * L * 0.4, -uy * L * 0.4, ux * L * 0.4, uy * L * 0.4, 10, CR[3], 90 * (1 - v))
            v = (tt - end) / 0.1
            if 0 <= v < 1:                                          # 끝: 작은 흰 심을 금이 감싼다 (B1-fix: 흰 덩이를 줄였다)
                p.blob(0, 0, 9 * (1 - v) + 3, GO[2], seed=seed, rough=0.22)
                p.disc(0, 0, 4 * (1 - v) + 1, WHITE)
                p.glow(0, 0, 44, GO[2], 110 * (1 - v))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# 타격: 베인 줄 (공격 방향으로 짧게 그어짐) + 결정 파편 (앞쪽 부채) + 흰 반짝
# =====================================================================================================
def _hit_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, CR, ground=None)
    lights = Lights()
    d = o.get('dir', 0.0)
    a = math.radians(d)
    for k in range(7):
        t = a + rng.range(-0.8, 0.8)
        sp = rng.range(90, 230)
        ps.spawn(SHARD if k % 2 else CHUNK, 0, 0, math.cos(t) * sp, -math.sin(t) * sp - 20, rng.range(0.16, 0.28), rng.range(0.6, 1.0),
                 ramp=CR)
    ps.burst(SPARK, 0, 0, 5, (160, 360), (0.06, 0.14), spread=1.2, aim=math.atan2(-math.sin(a), math.cos(a)))
    lights.add(0, 0, 18, CR[3], 110, 0.14)
    t = [0.0]
    cut = d + 90 + rng.range(-25, 25)                             # 베인 줄은 공격 방향을 비스듬히 가로지른다

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] / o['dur']
            if u < 0.08:
                p.disc(0, 0, 3, WHITE)
                p.glow(0, 0, 12, WHITE, 140)
            if u < 0.6:
                v = u / 0.6
                along, perp, ux, uy = _rot(p, cut)
                L = 44
                s = along / L + 0.5
                sc = np.clip(s, 0, 1)
                w = 2.6 * np.sin(sc * math.pi) ** 0.5 * (1 - 0.6 * v)
                r = np.abs(perp) / np.maximum(w, 0.3)
                idx = np.where((s >= 0) & (s <= 1), _band(r, 0 if v < 0.5 else 1), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR)
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# 꽂힘 자리: 표면을 따라 퍼지는 금 (붉게 달았다가 식는다) + 위로 떠오르는 잿불. 법선: 0 위(바닥), 1 왼쪽(오른벽), 2 오른쪽(왼벽), 3 아래(천장)
# =====================================================================================================
NORMALS = [(0, -1), (-1, 0), (1, 0), (0, 1)]


def _stick_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    nx, ny = NORMALS[o.get('normal', 0)]
    tx, ty = -ny, nx                                              # 표면을 따라
    cracks = []
    for k in range(6):                                            # 표면을 따라 갈래지는 금: 갈래마다 기울기·길이·꺾임이 다르다
        side = -1 if k % 2 else 1
        dip = rng.range(0.05, 0.75)
        pts = [(rng.range(-2, 2) * tx, rng.range(-2, 2) * ty)]
        x, y = pts[0]
        for j in range(rng.int(2, 6)):
            step = rng.range(4, 11)
            along_ = side * (1.0 + rng.range(-0.4, 0.4))
            down = dip + rng.range(-0.45, 0.45)
            x += (tx * along_ - nx * down) * step
            y += (ty * along_ - ny * down) * step
            pts.append((x, y))
        cracks.append(pts)
        if rng.chance(0.5) and len(pts) > 2:                     # 곁가지
            bx, by = pts[rng.int(1, len(pts) - 2)]
            cracks.append([(bx, by), (bx + (tx * side * 0.5 - nx * 0.9) * rng.range(5, 9), by + (ty * side * 0.5 - ny * 0.9) * rng.range(5, 9))])
    for k in range(6):
        ps.spawn(EMBER, rng.range(-12, 12) * abs(tx) + rng.range(-3, 3), rng.range(-12, 12) * abs(ty) + rng.range(-3, 3),
                 nx * rng.range(10, 30) + rng.range(-10, 10), ny * rng.range(10, 40), rng.range(0.4, 0.8), delay=rng.range(0.05, 0.3))
    ps.burst(SPARK, 0, 0, 6, (120, 260), (0.06, 0.14), spread=1.4, aim=math.atan2(ny, nx))
    lights.add(0, 0, 16, CR[3], 120, 0.12)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] / o['dur']
            grow = min(1.0, t[0] / 0.08)
            col = CR[4] if u < 0.06 else CR[3] if u < 0.2 else CR[2] if u < 0.45 else CR[1] if u < 0.7 else CR[0]
            fade = 1.0 if u < 0.7 else max(0.0, 1.0 - (u - 0.7) / 0.3)
            for pts in cracks:
                n = max(1, int(round((len(pts) - 1) * grow)))
                for (x0, y0), (x1, y1) in zip(pts[:n], pts[1:n + 1]):
                    p.line(x0, y0, x1, y1, col, 1.6, a=fade)
                if u < 0.5:
                    x, y = pts[min(n, len(pts) - 1)]
                    p.glow(x * 0.5, y * 0.5, 10, CR[2], 50 * (1 - u / 0.5))
            if u < 0.08:
                p.disc(0, 0, 2.5, WHITE)
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# 출발: 손 쪽 작은 번쩍 + 조준 쪽으로 흐르는 점선 기운
# =====================================================================================================
def _flow_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, ROSE)
    lights = Lights()
    d = o.get('dir', 0.0)
    a = math.radians(d)
    for k in range(9):
        t = a + rng.range(-0.35, 0.35)
        sp = rng.range(260, 520)
        ps.spawn(STREAK, rng.range(-4, 4), rng.range(-4, 4), math.cos(t) * sp, -math.sin(t) * sp, rng.range(0.08, 0.16),
                 delay=rng.range(0, 0.05), ramp=ROSE)
    ps.burst(MOTE, 0, 0, 5, (40, 120), (0.1, 0.2), spread=0.8, aim=math.atan2(-math.sin(a), math.cos(a)), ramp=ROSE)
    lights.add(0, 0, 18, ROSE[3], 90, 0.12)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            if t[0] < 0.05:
                p.blob(0, 0, 3.5 * (1 - t[0] / 0.05) + 1.5, WHITE, seed=1.0, rough=0.12)
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# 궁극기
# =====================================================================================================
def _swell_create(o):
    """머리 위에서 검이 불어나는 빛: 흰 덩이 -> 가로로 넓게 퍼지는 진홍 가시 무리 + 하늘에 번지는 빛."""
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    for k in range(40):
        a = rng.range(0, TAU)
        sp = rng.range(120, 420)
        ps.spawn(SPARK if k % 2 else STREAK, 0, 0, math.cos(a) * sp, math.sin(a) * sp * 0.4, rng.range(0.12, 0.3),
                 delay=rng.range(0, 0.1), ramp=None if k % 2 else ROSE)
    ps.burst(FLAME, 0, 0, 14, (40, 200), (0.1, 0.22), size=(1.4, 2.6), ramp=fx.heat_ramp(CR))
    lights.add(0, 0, 120, CR[2], 110, 0.5)
    lights.add(0, 0, 50, WHITE, 140, 0.16)
    seed = rng.range(0, 9)
    spikes = [(rng.range(0, 360), rng.range(0.6, 1.0)) for _ in range(14)]
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] / o['dur']
            if u < 0.12:
                p.blob(0, 0, 12 * (1 - u / 0.12) + 5, WHITE, seed=seed, rough=0.15)
            if u < 0.6:
                v = u / 0.6
                for ang, ln in spikes:                             # 가로로 납작한 가시 무리 (하늘을 채우는 검의 그림자)
                    a = math.radians(ang)
                    r1 = (40 + 110 * out_expo(v)) * ln
                    p.needle(math.cos(a) * r1 * 0.25, math.sin(a) * r1 * 0.12, math.cos(a) * r1, math.sin(a) * r1 * 0.45,
                             CR[2] if v < 0.5 else CR[1], 3.0 * (1 - v) + 1, tip=CR[3], a=1.0 if v < 0.6 else 1 - (v - 0.6) / 0.4)
            ps.draw(p)
            lights.draw(p)
    return F()


def _beam_create(o):
    """화면을 세로로 가르는 빛 (기준점 = 아래 가운데): 흰 기둥 두 장 -> 진홍 가장자리가 찢어지며 가늘어지고 불티가 솟는다."""
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    H = o['height']
    for k in range(24):
        ps.spawn(SPARK if k % 2 else MOTE, rng.range(-10, 10), -rng.range(0, H * 0.3), rng.range(-50, 50), -rng.range(200, 600),
                 rng.range(0.2, 0.45), delay=rng.range(0, 0.2), ramp=None if k % 2 else ROSE)
    for k in range(8):
        lights.add(0, -H * (k + 0.5) / 8, 40, CR[3], 120, 0.3)
    seed = rng.range(0, 9)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] / o['dur']
            Y = -p.Y                                                # 위로 잰 높이
            inside = (Y >= 0) & (Y <= H)
            if u < 0.1:                                             # 첫 장: 흰 기둥, 가장자리는 찢기고 위로 갈수록 가늘다
                w = (20.0 - 8.0 * Y / H) * (0.75 + 0.5 * _n1(Y * 0.11, seed + 3))
                r = np.abs(p.X) / np.maximum(w, 0.3)
                idx = np.where(inside & (r < 1), np.where(r < 0.6, 4, np.where(r < 0.85, 3, 2)), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR)
            else:
                v = (u - 0.1) / 0.9
                w = (22.0 * (1 - v) ** 1.5 + 2.0) * (0.8 + 0.4 * _n1(Y * 0.08 + v * 6, seed))
                r = np.abs(p.X) / np.maximum(w, 0.3)
                gone = Y < H * max(0.0, v - 0.35) * 1.4                      # 아래부터 걷힌다 (대검이 꽂힌 바닥은 균열이 이어받는다)
                idx = np.where(inside & ~gone, _band(r, 0 if v < 0.3 else 1 if v < 0.65 else 2), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if v < 0.6 else max(0.0, 1 - (v - 0.6) / 0.4))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# B1-fix 궁극기 빛줄기: 하늘에서 적까지 (기준점 = 꽂히는 자리, 줄기는 위로 뻗는다. 기울기 0·22.5·45도, 반대쪽은 좌우 뒤집기).
# 떨어지는 동안: 가는 안내선 + 내려오는 흰 머리 -> 꽂힘: 굵어졌다가 위에서부터 찢기며 걷히고, 꽂힌 자리는 흰 점 + 진홍 가시로 터진다
# =====================================================================================================
RAY_FALL = 0.09                     # blades.py ULT['fall']과 같다
RAY_TILTS = (0.0, 22.5, 45.0)


def _ray_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    tilt = math.radians(o.get('dir', 0.0))
    bx, by = math.sin(tilt), -math.cos(tilt)                    # 꽂힌 자리에서 줄기를 거슬러 올라가는 쪽 (그림판 y는 아래)
    L = 600.0
    H0 = 330.0                                                  # 안내선 머리가 내려오기 시작하는 거리 (도트)
    for k in range(10):                                         # 꽂힌 자리 터짐: 위·옆으로 튀는 불티와 결정 조각
        a = rng.range(math.pi * 0.05, math.pi * 0.95)
        sp = rng.range(90, 240)
        ps.spawn(SPARK if k % 2 else SHARD, 0, 0, math.cos(a) * sp, -math.sin(a) * sp, rng.range(0.1, 0.24), rng.range(0.6, 1.0),
                 delay=RAY_FALL + rng.range(0, 0.02), ramp=None if k % 2 else CR)
    spikes = [(rng.range(0, 180) + (180 if k % 3 == 2 else 0), rng.range(16, 30)) for k in range(6)]   # 위·옆으로 많이
    seed = rng.range(0, 9)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            if abs(t[0] - RAY_FALL) < dt * 0.6:
                lights.add(0, 0, 26, CR[3], 150, 0.16)
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            tt = t[0]
            along = p.X * bx + p.Y * by
            perp = -p.X * by + p.Y * bx
            ap = np.abs(perp)
            if tt < RAY_FALL:                                   # 안내선 (흰 심, 진홍 가장자리) + 내려오는 흰 머리
                u = tt / RAY_FALL
                head = H0 * (1.0 - u * u)
                w = 1.1 + 0.9 * u
                r = ap / w
                vis = (along >= head - 1) & (along <= L)
                top_fade = along < L * (0.55 + 0.45 * u)
                idx = np.where(vis & top_fade & (r < 1.0), np.where(r < 0.5, 4 if u > 0.3 else 3, 2), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR)
                s = (along - head) / 56.0
                hw = 3.6 * np.clip(1.0 - s, 0, 1) ** 0.7
                hr = ap / np.maximum(hw, 0.3)
                hidx = np.where((s >= -0.04) & (s <= 1.0) & (hr < 1.0), np.where(hr < 0.5, 4, 3), -1)
                p.put_ramp((slice(None), slice(None)), hidx, CR)
                p.glow_line(bx * head, by * head, bx * (head + 160), by * (head + 160), 9, CR[2], 70)
                p.glow(bx * head, by * head, 14, CR[3], 120)
            else:
                v = min(1.0, (tt - RAY_FALL) / (o['dur'] - RAY_FALL))
                top = L * max(0.0, 1.0 - v * 1.3)                # 위에서부터 걷힌다
                w = (6.5 * (1.0 - v) ** 1.2 + 1.0) * (0.75 + 0.5 * _n1(along * 0.07 + v * 5, seed))
                r = ap / np.maximum(w, 0.3)
                torn = along > top - 34 * _n1(perp * 0.9 + along * 0.05, seed + 2)   # 찢어진 끝
                cool = 0 if v < 0.25 else 1 if v < 0.6 else 2
                idx = np.where((along >= -2) & ~torn, _band(r, cool), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if v < 0.6 else max(0.0, 1.0 - (v - 0.6) / 0.4))
                if v < 0.45:                                    # 꽂힌 자리: 가시 다섯 갈래
                    k = v / 0.45
                    for ang, ln in spikes:
                        a = math.radians(ang)
                        r1 = ln * (0.5 + 0.8 * out_expo(min(1.0, k * 2)))
                        p.needle(math.cos(a) * 3, -math.sin(a) * 3, math.cos(a) * r1, -math.sin(a) * r1,
                                 CR[3] if k < 0.4 else CR[2], 3.2 * (1 - k) + 1.0, tip=WHITE if k < 0.3 else CR[3])
                if v < 0.16:
                    p.disc(0, 0, 5.5 * (1 - v / 0.16) + 2, WHITE)
                p.glow(0, 0, 22, CR[3], 140 * (1 - v))
                if v < 0.5:
                    p.glow_line(0, 0, bx * top * 0.8, by * top * 0.8, 9, CR[2], 70 * (1 - v / 0.5))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# B1-fix 대검이 떨어질 자리: 화면 위에서 아래까지 먼저 서는 가는 세로 빛 (기준점 = 아래 가운데). 닿기 직전 밝고 굵어진다
# =====================================================================================================
def _mark_create(o):
    H = o['height']
    seed = Rng(o['seed']).range(0, 9)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            tt = t[0]
            Y = -p.Y
            grow = min(1.0, tt / 0.06)
            late = max(0.0, min(1.0, (tt - o['dur'] * 0.62) / (o['dur'] * 0.38)))
            vis = (Y >= H * (1.0 - grow)) & (Y <= H) & (Y >= -1)
            w = (1.0 + 2.6 * late) * (0.8 + 0.4 * _n1(Y * 0.05 + tt * 30, seed))
            r = np.abs(p.X) / np.maximum(w, 0.3)
            idx = np.where(vis & (r < 1.0), np.where(r < 0.5, 4, np.where(r < 0.8, 3, 2)), -1)
            p.put_ramp((slice(None), slice(None)), idx, CR)
            flick = 0.85 + 0.3 * float(_n1(tt * 40.0, seed))
            p.glow_line(0, -H, 0, -H * (1.0 - grow), 6 + 6 * late, CR[2], (40 + 80 * late) * flick)
            if grow >= 1.0:
                p.glow(0, 0, 18 + 22 * late, CR[3], 70 + 90 * late)
    return F()


# =====================================================================================================
# B1-fix 대검 꽂힘: 화면 높이의 굵은 빛기둥 (다른 대상의 b1-ult-beam보다 세 배 굵다) + 바닥을 따라 좌우로 번지는 흰 띠 + 솟는 불티
# =====================================================================================================
def _great_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    H = o['height']
    for k in range(40):
        ps.spawn(SPARK if k % 2 else MOTE, rng.range(-24, 24), -rng.range(0, H * 0.4), rng.range(-90, 90), -rng.range(260, 760),
                 rng.range(0.2, 0.5), delay=rng.range(0, 0.25), ramp=None if k % 2 else ROSE)
    for side in (-1, 1):
        ps.burst(CHUNK, side * 10, -2, 10, (120, 320), (0.3, 0.6), spread=0.7, aim=math.atan2(-0.5, side), ramp=RAMPS['dust'])
    ps.burst(FLAME, 0, -4, 16, (60, 260), (0.12, 0.26), size=(1.6, 3.0), ramp=fx.heat_ramp(CR))
    for k in range(10):
        lights.add(0, -H * (k + 0.5) / 10, 70, CR[3], 150, 0.35)
    lights.add(0, 0, 110, WHITE, 120, 0.18)
    seed = rng.range(0, 9)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] / o['dur']
            Y = -p.Y
            inside = (Y >= 0) & (Y <= H)
            if u < 0.09:                                        # 첫 장면: 굵은 흰 기둥 (위로 갈수록 조금 가늘다, 가장자리는 찢겼다)
                w = (56.0 - 16.0 * Y / H) * (0.8 + 0.4 * _n1(Y * 0.08, seed + 3))
                r = np.abs(p.X) / np.maximum(w, 0.3)
                idx = np.where(inside & (r < 1), np.where(r < 0.62, 4, np.where(r < 0.85, 3, 2)), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR)
            else:
                v = (u - 0.09) / 0.91
                w = (60.0 * (1 - v) ** 1.6 + 3.0) * (0.8 + 0.4 * _n1(Y * 0.06 + v * 6, seed))
                r = np.abs(p.X) / np.maximum(w, 0.3)
                gone = Y > H * max(0.0, 1.0 - v * 1.5) + 30 * (_n1(p.X * 0.3, seed + 5) - 0.5)   # 위에서부터 찢기며 걷힌다
                idx = np.where(inside & ~gone, _band(r, 0 if v < 0.3 else 1 if v < 0.65 else 2), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if v < 0.6 else max(0.0, 1 - (v - 0.6) / 0.4))
            if u < 0.5:                                         # 바닥을 따라 좌우로 번지는 띠
                v = u / 0.5
                ext = 30 + 100 * out_expo(v)
                th = 6.0 * (1 - v) + 1.0
                s = np.abs(p.X) / ext
                r = np.abs(p.Y + th * 0.5) / np.maximum(th * (1 - s ** 2), 0.3)
                idx = np.where((s < 1) & (r < 1), np.where(r < 0.45, 4 if v < 0.4 else 3, 2), -1)
                p.put_ramp((slice(None), slice(None)), idx, CR, a=1.0 if v < 0.6 else 1 - (v - 0.6) / 0.4)
                p.glow_line(-ext, 0, ext, 0, 14, CR[3], 110 * (1 - v))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# B1-fix 대검이 꽂힌 바닥: 꽂힌 자리에서 바닥 윗면을 따라 좌우로 번지는 금 (기준점 = 바닥 윗면, 그림판 y + 는 바닥 속).
# 금은 윗면에서 몇 도트 안을 오르내리며 양쪽으로 뻗고, 짧은 곁가지만 아래로 내려간다. 붉게 달았다가 천천히 식는다
# =====================================================================================================
def _crack_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, CR)
    lights = Lights()
    cracks = []
    for side in (-1, 1):
        for k in range(3):
            x, y = side * rng.range(1, 6), rng.range(1.0, 3.0)
            pts = [(x, y)]
            n = rng.int(12, 16) if k == 0 else rng.int(6, 11)
            for j in range(n):
                x += side * rng.range(7, 14)
                y = min(9.0, max(1.0, y + rng.range(-2.4, 2.4)))
                pts.append((x, y))
                if j > 1 and rng.chance(0.28):                     # 아래로 짧은 곁가지
                    cracks.append(([(x, y), (x + side * rng.range(2, 6), y + rng.range(3, 7))], abs(x)))
            cracks.append((pts, 0.0))
    reach = max(abs(px) for pts, _ in cracks for px, _ in pts)
    for k in range(22):
        ps.spawn(EMBER, rng.range(-reach * 0.8, reach * 0.8), rng.range(-1, 2), rng.range(-12, 12), -rng.range(15, 45),
                 rng.range(0.6, 1.2), delay=rng.range(0.1, 1.0))
    lights.add(0, -2, 60, CR[2], 110, 0.5)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            tt = t[0]
            u = tt / o['dur']
            front = reach * min(1.0, out_expo(min(1.0, tt / 0.22)))     # 가운데에서 바깥으로 번진다
            col = CR[4] if tt < 0.06 else CR[3] if u < 0.2 else CR[2] if u < 0.5 else CR[1] if u < 0.78 else CR[0]
            fade = 1.0 if u < 0.8 else max(0.0, 1 - (u - 0.8) / 0.2)
            if tt < 0.3:                                            # 윗면의 달아오른 솔기
                k = tt / 0.3
                p.line(-front * (1 - 0.5 * k), 0.5, front * (1 - 0.5 * k), 0.5, CR[3] if k < 0.5 else CR[2], 1.4, a=1.0 - k)
            for pts, start in cracks:
                if start > front:
                    continue
                for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
                    if abs(x1) > front:
                        break
                    near = abs(x0) < 50
                    p.line(x0, y0, x1, y1, col if near else (CR[2] if col == CR[4] else col), 2.0 if near else 1.3, a=fade)
                    if u < 0.55 and (int(abs(x0)) // 10) % 2 == 0:
                        p.glow((x0 + x1) / 2, min(y0, y1) - 2, 9, CR[2], 50 * (1 - u / 0.55))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# B1-fix 1단계 '모여 터지기': 여섯 줄기 모임 -> 작은 흰 심(지름 40px 안팎)을 보라 단계 색이 감싸고 ->
# 검이 꽂혀 온 여섯 방향으로 길게 뻗는 보라-진홍 가시가 실루엣이 된다 (2단계의 금 타원과 꼴·색이 갈린다)
# =====================================================================================================
SPIKE1 = [VI[0], VI[1], VI[2], CR[2], CR[3]]           # 가시: 가장자리 어두운 보라 -> 보라 -> 진홍 심


def _burst_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, VI)
    lights = Lights()
    angles = [math.radians(90 + 60 * k + 15) for k in range(6)]     # blades.py BladesBurst: 검이 날아오는 여섯 방향
    for a in angles:                                            # 모이는 기운: 바깥에서 안으로 빨려 드는 점선
        for j in range(3):
            r0 = rng.range(80, 110)
            sp = r0 / BURST_AT
            aa = a + rng.range(-0.25, 0.25)
            ps.spawn(STREAK, math.cos(aa) * r0, -math.sin(aa) * r0, -math.cos(aa) * sp, math.sin(aa) * sp, BURST_AT * 0.95,
                     ramp=VI)
    for a in angles:                                            # 가시 방향으로 보라 불티·진홍 조각
        for j in range(4):
            aa = a + rng.range(-0.14, 0.14)
            sp = rng.range(160, 340)
            ps.spawn(SHARD if j % 2 else SPARK, 0, 0, math.cos(aa) * sp, -math.sin(aa) * sp, rng.range(0.14, 0.3), rng.range(0.6, 1.1),
                     delay=BURST_AT + rng.range(0, 0.03), ramp=CR if j % 2 else VI)
    ps.burst(MOTE, 0, 0, 16, (40, 160), (0.2, 0.4), delay=(BURST_AT, BURST_AT + 0.06), ramp=VI)
    lights.add(0, 0, 44, VI[2], 120, 0.35)
    spikes = [(rng.range(-5, 5), rng.range(0.85, 1.15), rng.range(-0.25, 0.25), rng.range(0.85, 1.15)) for _ in range(6)]
    t = [0.0]
    seed = rng.range(0, 9)

    class F:
        def update(self, dt):
            t[0] += dt
            if abs(t[0] - BURST_AT) < dt * 0.6:
                lights.add(0, 0, 30, VI[3], 140, 0.16)
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            tt = t[0]
            if tt < BURST_AT:                                       # 모임: 여섯 줄기가 바깥에서 가운데로 좁혀 든다
                v = tt / BURST_AT
                for k, a in enumerate(angles):
                    r1 = 100 * (1 - v) + 10
                    r2 = r1 * 0.45 + 4
                    p.needle(math.cos(a) * r1, -math.sin(a) * r1, math.cos(a) * r2, -math.sin(a) * r2, VI[2], 2.0, tip=VI[3])
                p.glow(0, 0, 14 + 14 * v, VI[2], 50 + 70 * v)
            else:
                v = (tt - BURST_AT) / (o['dur'] - BURST_AT)
                ext = 100 * out_expo(min(1.0, v * 2.2))
                for k, a in enumerate(angles):                      # 가시 여섯: 검이 꽂혀 온 방향으로 길고 가늘게, 끝은 찢어진다
                    jit, ln, bend, wd = spikes[k]
                    pa = math.degrees(a) + jit
                    along, perp, ux, uy = _rot(p, pa)
                    e = max(ext * ln, 1.0)
                    s = along / e
                    sc = np.clip(s, 0, 1)
                    perp = perp - bend * e * sc * sc * 0.2
                    w = 7.0 * wd * ((1 - sc) ** 0.9) * np.clip(sc * 6, 0, 1) * (1.0 - 0.55 * v) * (0.8 + 0.4 * _n1(sc * 6, seed + k))
                    r = np.abs(perp) / np.maximum(w, 0.3)
                    cool = 0 if v < 0.35 else 1 if v < 0.7 else 2
                    torn = (sc > 0.78) & (_n1(perp * 1.5 + k, seed + 3) < (sc - 0.78) / 0.22 + 0.1)
                    base = 0.06 + 0.8 * max(0.0, v - 0.45)                    # 뿌리부터 걷힌다
                    idx = np.where((s > base) & (s < 1.0) & ~torn, _band(r, cool), -1)
                    p.put_ramp((slice(None), slice(None)), idx, SPIKE1, a=1.0 if v < 0.55 else max(0.0, 1.0 - (v - 0.55) / 0.45))
                    if v < 0.5:
                        p.glow(ux * ext * 0.55, uy * ext * 0.55, 14, VI[2], 46 * (1 - v / 0.5))
                if v < 0.4:                                         # 보라 테 -> 작은 흰 심 (지름 40px = 20도트 안팎)
                    k = v / 0.4
                    p.blob(0, 0, 17 * (1 - 0.5 * k), VI[1], seed=seed, rough=0.22)
                    p.blob(0, 0, 13 * (1 - 0.5 * k), VI[2], seed=seed + 1, rough=0.2)
                    if k < 0.6:
                        p.blob(0, 0, 9 * (1 - k / 0.6) + 1.5, VI[3], seed=seed + 2, rough=0.15)
                    if k < 0.35:
                        p.disc(0, 0, 5 * (1 - k / 0.35) + 1, WHITE)
                if v < 0.7:                                         # 보라 기운 (빛 층)
                    p.glow(0, 0, 40, VI[2], 90 * (1 - v / 0.7))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
SHEETS = {
    'b1-slash': dict(size=[170, 170], origin=[85, 85], duration=0.26, fps=30, dirs=16, make=_streak_create(150, 12)),
    'b1-lance': dict(size=[250, 250], origin=[125, 125], duration=0.26, fps=30, dirs=16, make=_streak_create(230, 12)),
    'b1-pierce': dict(size=[300, 300], origin=[150, 150], duration=0.32, fps=30, dirs=16, make=_streak_create(280, 18)),
    'b1-fan': dict(size=[380, 380], origin=[190, 190], duration=0.4, fps=30, dirs=9, make=_fan_create),
    'b1-burst': dict(size=[230, 230], origin=[115, 115], duration=0.45, fps=30, make=_burst_create),
    'b1-storm': dict(size=[320, 200], origin=[160, 100], duration=0.85, fps=30, make=_storm_create),
    'b1-hit': dict(size=[96, 96], origin=[48, 48], duration=0.28, fps=30, dirs=16, make=_hit_create),
    'b1-stick': dict(size=[96, 96], origin=[48, 48], duration=0.9, fps=30, normals=4, make=_stick_create),
    'b1-flow': dict(size=[150, 150], origin=[75, 75], duration=0.22, fps=30, dirs=16, make=_flow_create),
    'b1-ult-swell': dict(size=[340, 160], origin=[170, 80], duration=0.55, fps=30, make=_swell_create),
    'b1-ult-beam': dict(size=[150, 380], origin=[75, 380], duration=0.6, fps=30, make=_beam_create, height=380),
    'b1-ult-crack': dict(size=[420, 40], origin=[210, 10], duration=1.6, fps=20, make=_crack_create),   # 30fps면 텍스처 한도(16384)를 넘는다
    'b1-ult-ray': dict(size=[400, 450], origin=[60, 430], duration=0.4, fps=30, tilts=RAY_TILTS, make=_ray_create),
    'b1-ult-mark': dict(size=[64, 560], origin=[32, 548], duration=0.26, fps=30, make=_mark_create, height=545),
    'b1-ult-great': dict(size=[260, 560], origin=[130, 548], duration=0.7, fps=30, make=_great_create, height=545),
    'b1-shot': dict(size=[290, 290], origin=[145, 145], duration=0.26, fps=30, dirs=16, make=_streak_create(270, 7)),
}
NAMES = tuple(SHEETS)
SEEDS = {name: 900 + i * 11 for i, name in enumerate(SHEETS)}


def fan_dir(v):
    """b1-fan 줄 v(0~8)의 조준 각도 (-90 ~ +90도)."""
    return -90.0 + 22.5 * v


def build(name, look):
    m = SHEETS[name]
    meta = dict(size=m['size'], origin=m['origin'], duration=m['duration'], fps=m['fps'],
                options=dict(seed=SEEDS[name], dur=m['duration'], height=m.get('height', 0)))
    make = m['make']
    if m.get('tilts'):
        variants = [fx.render(meta, make, dir=v) for v in m['tilts']]
        show_rows = tuple(range(len(variants)))
    elif m.get('dirs') == 9:
        variants = [fx.render(meta, make, dir=fan_dir(v)) for v in range(9)]
        show_rows = (0, 2, 4, 6, 8)
    elif m.get('dirs'):
        variants = [fx.render(meta, make, dir=v * 22.5) for v in range(16)]
        show_rows = (0, 2, 4, 6, 8, 12)
    elif m.get('normals'):
        variants = [fx.render(meta, make, normal=v) for v in range(4)]
        show_rows = (0, 1, 2, 3)
    else:
        variants = [fx.render(meta, make)]
        show_rows = (0,)
    n = len(variants[0])
    step = 1 if n <= 10 else 2
    show = [f for r in show_rows for f in variants[r][::step]]
    zoom = 2 if m['size'][0] >= 240 or m['size'][1] >= 240 else 3
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=len(variants[0][::step]),
                      actor=M.HERO, origin=m['origin'],
                      label=f"{name}  {m['size'][0]}x{m['size'][1]}  {n}f x {len(variants)}")
    if look:
        print('본다', os.path.relpath(path, fx.ROOT))
        return
    info = fx.export(name, dict(meta, options={}), variants)
    print('구움', name, info['frames'], '프레임', len(variants), '줄')


GREAT_H = 908                       # 대검 높이 (화면 px, blades.py GREAT_SPRITE_H와 같다)


def build_greatblade():
    """궁극기 대검 그림(무기용 사본): N-00 대검을 읽어(파일은 그대로) 가장자리 한 칸을 밝은 장밋빛으로 다시 칠한다.
    주인공 기술이라는 표시로 칼날 가운데 줄에 흰 심을 하나 더 넣는다. 크기·기준점은 그대로."""
    from PIL import Image
    src = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'origin_greatblade_1.png')
    one = Image.open(src).convert('RGBA')
    one = one.resize((one.width // 2, one.height // 2), Image.NEAREST)                     # 1배 원본 (도트 하나 = 1칸)
    k = GREAT_H / one.height / 2
    one = one.resize((int(round(one.width * k)), GREAT_H // 2), Image.NEAREST)            # B1-fix: 화면 높이에 가깝게 (도트 단위로 늘린다)
    im = np.asarray(one.resize((one.width * 2, one.height * 2), Image.NEAREST)).copy()     # 최근접 2배 (도트 2px)
    a = im[..., 3] > 0
    edge = a & ~(np.roll(a, 2, 0) & np.roll(a, -2, 0) & np.roll(a, 2, 1) & np.roll(a, -2, 1))
    im[edge, :3] = (255, 176, 196)
    h, w = a.shape
    cx = w // 2 // 2 * 2
    col = a[:, cx - 2:cx + 2].all(axis=1)
    rows = np.nonzero(col)[0]
    if len(rows):
        top, bot = rows.min(), rows.max()
        y0 = (top + int((bot - top) * 0.18)) // 2 * 2                 # 2px 격자 (docs/pixel_rules.md: 1배 원본을 최근접 2배)
        y1 = (bot - int((bot - top) * 0.1)) // 2 * 2
        for y in range(y0, y1):
            im[y, cx - 2:cx, :3] = (255, 255, 255) if (y // 2) % 9 else (255, 176, 196)
    dst = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'b1_greatblade_1.png')
    Image.fromarray(im, 'RGBA').save(dst)
    with open(os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'skin_origin.json'), encoding='utf-8') as f:
        piv = json.load(f)['frames']['origin_greatblade']
    piv = [piv[0], w // 2, h]                                           # 기준점: 아래 가운데 (칼끝)
    with open(os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'skin_b1.json'), 'w', encoding='utf-8') as f:
        json.dump({'frames': {'b1_greatblade': piv}, 'skin': {}}, f, ensure_ascii=False, indent=1)
    print('구움 b1_greatblade', w, 'x', h)


def main(argv):
    look = '--look' in argv
    names = [a for a in argv if not a.startswith('--')] or list(NAMES) + ['b1_greatblade']
    for name in names:
        if name == 'b1_greatblade':
            if not look:
                build_greatblade()
            continue
        build(name, look)


if __name__ == '__main__':
    main(sys.argv[1:])
