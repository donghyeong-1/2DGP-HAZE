"""효과음 v4 ① 전투: 휘두르기, 무기 타격, 총, 사슬, 적 재질 (S4, 2026-11-29).

한 번 칠 때 세 소리가 겹친다(weapon.py): 휘두르기(swing_*) -> 무기 쪽 타격(impact_*) + 적 쪽 재질(hit_<재질>).
그래서 휘두르기는 바람만(타격 순간 소리 없음), 무기 쪽은 '무엇으로 쳤나'(쇠파이프 울림·주먹 에너지·총알),
재질 쪽은 '무엇을 쳤나'(살·갑옷·기계·결정)만 맡는다. 각성·위험 구간의 색은 accent_* 를 위에 겹친다.
"""
import numpy as np

from . import dsp as D
from .kit import (CRYSTAL_HZ, HAZE_HZ, PIPE_HZ, VK, boom, burst, click, crystal_ring, debris, haze_tone, link_clink,
                  pipe_ring, plate_ring, rattle, semi, sound, thump, whoosh, zap)


# ======================= 휘두르기 (철파이프가 주인, 다른 무기도 구간 소리로 쓴다) =======================
def _pipe_swing(rng, v, sec, lo, hi, peak, body, q=1.5, end=None, bright=1.0):
    k = VK[v]
    x = whoosh(rng, sec, lo * k, hi * k, peak=peak, q=q, body=body * 0.5, body_hz=95 * k, end_f=end)
    return D.lowpass(x, 5200 * bright) if bright < 1.5 else x


@sound('swing', 'swing', -16.0, 0.24, variants=3, note='쇠파이프를 가볍게 휘두르는 바람(기본 구간)')
def swing(rng, v):
    """분홍 잡음 띠 필터 쓸기 380->1700Hz(40% 자리 꼭대기) + 낮은 '부웅'(95Hz) 조금."""
    return _pipe_swing(rng, v, 0.24, 380, 1700, 0.4, 0.25)


@sound('swing_1', 'swing', -16.0, 0.24, variants=3, note='철파이프 1타: 앞으로 내려치는 바람')
def swing_1(rng, v):
    """띠 필터 쓸기 350->1600Hz, 꼭대기 38% + 부웅 0.3."""
    return _pipe_swing(rng, v, 0.24, 350, 1600, 0.38, 0.3)


@sound('swing_2', 'swing', -16.0, 0.27, variants=3, note='철파이프 2타: 되돌려 치는 바람(1타보다 조금 길고 높다)')
def swing_2(rng, v):
    """띠 필터 쓸기 420->1900Hz, 꼭대기 45% + 부웅 0.25. 1타와 반대로 끝이 길게 끌린다."""
    return _pipe_swing(rng, v, 0.27, 420, 1900, 0.45, 0.25, end=600)


@sound('swing_3', 'swing', -14.5, 0.34, variants=3, note='철파이프 3타(마무리 올려베기): 크고 무거운 바람')
def swing_3(rng, v):
    """낮은 쓸기 220->1100Hz(꼭대기 50%) + 부웅 0.6(파이프가 공기를 민다) + 앞 끌림 바람 한 겹."""
    x = _pipe_swing(rng, v, 0.34, 220, 1100, 0.5, 0.6, q=1.2)
    pre = whoosh(rng, 0.34, 600 * VK[v], 2400 * VK[v], peak=0.3, q=2.5) * 0.35
    return x + pre


@sound('swing_air', 'swing', -16.0, 0.26, variants=3, note='공중 베기: 몸을 돌리며 휘두름(밝고 둥근 바람)')
def swing_air(rng, v):
    """쓸기 500->2300Hz가 한 번 더 일렁인다(돌면서 두 번 지나가는 바람)."""
    a = _pipe_swing(rng, v, 0.26, 500, 2300, 0.35, 0.15)
    b = whoosh(rng, 0.26, 700 * VK[v], 1800 * VK[v], peak=0.7, q=1.8) * 0.5
    return a + b


@sound('swing_dash', 'swing', -16.0, 0.22, variants=3, note='대시 베기: 빠르게 지나가며 베는 바람(짧고 날카롭다)')
def swing_dash(rng, v):
    """빠른 쓸기 700->3200Hz(꼭대기 25%), 높은 띠(q 2.2)로 '쉭'."""
    return _pipe_swing(rng, v, 0.22, 700, 3200, 0.25, 0.1, q=2.2, end=900, bright=1.6)


@sound('swing_plunge', 'swing', -14.5, 0.34, note='찍기: 공중에서 아래로 내리꽂는 바람(음이 내려간다)')
def swing_plunge(rng, v):
    """쓸기 1800->260Hz로 내려가는 바람 + 부웅이 120->55Hz로 떨어진다."""
    sec = 0.34
    x = whoosh(rng, sec, 1800, 900, peak=0.2, q=1.4, end_f=260)
    dive = D.sine_f(D.curve(sec, 120, 55, 'lin')) * D.env_points(sec, [(0, 0.2), (0.22, 1.0), (0.34, 0)])
    return x + 0.6 * dive


@sound('swing_fade', 'swing', -18.0, 0.22, variants=3, note='페이드 구간(1~19%): 힘 빠진 휘두르기(먹먹하고 느리다)')
def swing_fade(rng, v):
    """낮은 쓸기 260->900Hz를 1.4kHz 저역 통과로 먹먹하게, 꼭대기가 늦다(55%)."""
    x = _pipe_swing(rng, v, 0.22, 260, 900, 0.55, 0.2, q=1.1)
    return D.lowpass(x, 1400)


@sound('swing_awake', 'swing', -16.0, 0.28, variants=3, note='각성 구간(50~89%): 빠르고 밝은 휘두르기 + 청록 기운')
def swing_awake(rng, v):
    """쓸기 500->2600Hz + 헤이즈 음(4배음 880Hz 근처)이 살짝 올라가며 지나간다."""
    x = _pipe_swing(rng, v, 0.28, 500, 2600, 0.36, 0.2, q=1.8, bright=1.6)
    t = haze_tone(0.28, semi(HAZE_HZ * 4, 3 * v), rng, 0.4, rise=0.15) * D.env_points(0.28, [(0, 0), (0.1, 1), (0.28, 0)])
    return x + 0.12 * t


@sound('swing_critical', 'swing', -15.0, 0.30, variants=3, note='위험 구간(90~99%): 거칠고 찢어지는 휘두르기')
def swing_critical(rng, v):
    """쓸기 450->2400Hz를 포화(drive 3)로 거칠게 + 낮은 부웅 + 전기 지직 조금."""
    x = _pipe_swing(rng, v, 0.30, 450, 2400, 0.33, 0.35, q=1.6, bright=1.6)
    x = D.saturate(x, 3.0)
    return x + 0.25 * zap(rng, 0.30, 150, 70, 500, 0.08)


def _enh_swing(rng, level, sec):
    """강화 휘두르기: 무거운 바람 + 헤이즈 기운 음(단계마다 높고 두꺼워진다) + 3단계는 찢어지는 포화."""
    x = whoosh(rng, sec, 240, 1500 + 300 * level, peak=0.4, q=1.3, body=0.5, body_hz=80)
    root = semi(HAZE_HZ, [0, 0, 3, 7][level])
    tone = haze_tone(sec, root, rng, 0.35 + 0.15 * level, rise=0.08)
    if level >= 2:
        tone += 0.6 * haze_tone(sec, root * 1.5, rng, 0.3, rise=0.08)
    if level >= 3:
        tone += 0.5 * haze_tone(sec, root * 0.5, rng, 0.2)
    env = D.env_points(sec, [(0, 0.15), (sec * 0.35, 1.0), (sec, 0)])
    x = x + (0.22 + 0.05 * level) * tone * env
    return D.saturate(x, 1.5 + 0.8 * level)


@sound('swing_enhanced', 'swing', -13.0, 0.42, note='강화(예전 공통 이름): 1단계와 같은 설계')
def swing_enhanced(rng, v):
    """무거운 바람 + 헤이즈 음 A3 일렁임."""
    return _enh_swing(rng, 1, 0.42)


@sound('swing_enh1', 'swing', -13.0, 0.42, note='E 강화 1단계 휘두르기(보라): 바람 + 헤이즈 음 한 줄')
def swing_enh1(rng, v):
    """무거운 바람 + 헤이즈 음 A3(일렁이는 사인 셋 + FM 반짝임)."""
    return _enh_swing(rng, 1, 0.42)


@sound('swing_enh2', 'swing', -12.5, 0.50, note='E 강화 2단계(금): 음이 단3도 오르고 5도가 겹친다')
def swing_enh2(rng, v):
    """바람 + 헤이즈 음 C4 + 5도 G4, 포화 3.1."""
    return _enh_swing(rng, 2, 0.50)


@sound('swing_enh3', 'swing', -12.0, 0.58, note='E 강화 3단계(진홍, 궁극기 준비): 낮은 옥타브까지, 가장 거칠다')
def swing_enh3(rng, v):
    """바람 + 헤이즈 음 E4·B4·E3 세 겹, 포화 3.9."""
    return _enh_swing(rng, 3, 0.58)


@sound('accent_awake', 'accent', -21.0, 0.28, room='room', note='각성 구간 색(휘두르기 위에 겹침): 청록 반짝임')
def accent_awake(rng, v):
    """FM 벨 음 셋이 위로 흩어진다(헤이즈 음계 1760~3500Hz), 작게."""
    out = D.zeros(0.28)
    for i, st in enumerate((0, 2, 4)):
        f = semi(HAZE_HZ * 8, [0, 3, 7][i])
        D.place(out, D.fm(0.2, f, 2.01, 1.2, 0.04) * D.env_exp(0.2, 0.06, 0.002), 0.01 + 0.045 * i, 1 - 0.2 * i)
    return D.highpass(out, 900) + 0.15 * D.highpass(D.white(0.28, rng), 6000) * D.env_exp(0.28, 0.05)


@sound('accent_critical', 'accent', -21.0, 0.28, note='위험 구간 색: 붉은 지직임 + 낮은 으르렁')
def accent_critical(rng, v):
    """전기 지직(빽빽한 딱딱 소리 + 낮은 톱니) + 75Hz 거친 톱니 꼬리."""
    z = zap(rng, 0.28, 120, 75, 1400, 0.09, 2500)
    growl = D.lowpass(D.saw_f(np.full(D.n_of(0.28), 75.0) * (1 + 0.08 * np.sin(D.tvec(0.28) * 2 * np.pi * 31)), 20), 900)
    return D.lowpass(z, 5000) + 0.5 * D.saturate(growl, 3) * D.env_points(0.28, [(0, 0.2), (0.05, 1), (0.28, 0)])


# ======================= 무기 쪽 타격 =======================
def _pipe_hit(rng, v, sec, f0, f1, tau, ring_tau, ring_amp, crunch, drive=2.2, ring_k=1.0):
    k = VK[v]
    body = thump(sec, f0 * k, f1 * k, tau * 0.7, k=14)                          # 낮은 쿵은 짧게 (길면 '부웅' 사인으로 들린다)
    thwack = burst(rng, sec, 140 * k, 900 * k, 0.035, color='pink')             # 중음 몸통: 맞는 순간의 '퍽'
    thwack = thwack / (np.abs(thwack).max() + 1e-9)
    tick = click(rng, 0.005, 1200, 8000, 0.0015)
    mid = burst(rng, sec, 600, 4000, 0.012 + 0.003 * v)
    mid = mid / (np.abs(mid).max() + 1e-9)
    ring = pipe_ring(rng, sec, ring_k * k, ring_tau)
    ring = ring / (np.abs(ring).max() + 1e-9)
    x = body * 1.0 + thwack * 0.8 + tick * 1.2 + mid * 0.5 * crunch + ring * ring_amp * 1.6
    return D.saturate(x, drive)


@sound('impact_pipe', 'impact', -10.0, 0.30, variants=3, note='철파이프 1·2타 명중: 둔탁한 쿵 + 짧은 쇠 울림')
def impact_pipe(rng, v):
    """앞소리 띠 잡음(5ms) + 몸통 사인 150->52Hz(시간 상수 90ms) + 중음 잡음 파열 + 파이프 막대 모드(312Hz, 120ms) + 포화."""
    return _pipe_hit(rng, v, 0.30, 150, 52, 0.09, 0.11, 0.22, 0.7)


@sound('impact_pipe_heavy', 'impact', -8.5, 0.50, note='철파이프 3타 마무리: 가장 무거운 쿵, 쇠가 길게 운다')
def impact_pipe_heavy(rng, v):
    """몸통 130->42Hz(160ms) + 낮은 땅울림 + 파열 크게 + 파이프 울림 200ms + 작은 파편 + 포화 3."""
    x = _pipe_hit(rng, 0, 0.50, 130, 42, 0.16, 0.2, 0.3, 1.0, 3.0, 0.92)
    x += 0.5 * D.lowpass(D.brown(0.5, rng), 220) * D.env_exp(0.5, 0.18, 0.004)
    return x + 0.25 * debris(rng, 0.5, 10, 1800, 6000, 0.02, 0.2)


@sound('impact_pipe_dash', 'impact', -10.0, 0.30, variants=3, note='대시 베기 명중: 지나가며 긁는 쇠 소리')
def impact_pipe_dash(rng, v):
    """몸통 170->70Hz + 파이프 울림(높게 1.3배) + 쇠를 긁는 띠 잡음 쓸기(2.6->1.2kHz)."""
    x = _pipe_hit(rng, v, 0.30, 170, 70, 0.06, 0.08, 0.3, 0.5, 2.0, 1.3)
    scrape = D.sweep_bandpass(D.white(0.30, rng), D.curve(0.30, 2600 * VK[v], 1200, 'lin'), 6) * D.env_points(0.30, [(0, 0.3), (0.03, 1), (0.3, 0)])
    return x + 0.6 * scrape


@sound('impact_pipe_air', 'impact', -10.5, 0.28, variants=3, note='공중 베기 명중: 가볍고 밝은 쇠 타격')
def impact_pipe_air(rng, v):
    """몸통 190->75Hz(70ms) + 파이프 울림을 밝게(높은 부분음 1.4배)."""
    return _pipe_hit(rng, v, 0.28, 190, 75, 0.07, 0.1, 0.35, 0.6, 2.0, 1.12)


@sound('impact_pipe_plunge', 'impact', -8.5, 0.55, note='찍기 명중: 땅까지 내리찍는 쾅 + 돌 부스러기')
def impact_pipe_plunge(rng, v):
    """몸통 110->36Hz(200ms) + 갈색 잡음 땅울림 + 파이프 울림 + 파편 후드득(0.03~0.3초)."""
    x = _pipe_hit(rng, 0, 0.55, 110, 36, 0.2, 0.15, 0.22, 1.1, 3.2, 0.85)
    x += 0.7 * D.lowpass(D.brown(0.55, rng), 180) * D.env_exp(0.55, 0.22, 0.003)
    return x + 0.35 * debris(rng, 0.55, 18, 700, 4000, 0.03, 0.3, 0.006)


def _enh_impact(rng, level, sec):
    """강화 타격: 쇠파이프 타격 + 헤이즈 방전(지직) + 기운 음이 터져 퍼진다. 단계마다 낮고 길고 겹이 많다."""
    x = _pipe_hit(rng, 0, sec, 140 - 10 * level, 40 - 3 * level, 0.13 + 0.03 * level, 0.16, 0.25, 1.0, 2.6 + 0.4 * level, 0.95)
    x += (0.35 + 0.1 * level) * zap(rng, sec, 200, 60, 700 + 300 * level, 0.08 + 0.03 * level)
    root = semi(HAZE_HZ, [0, 0, 3, 7][level])
    x += 0.25 * haze_tone(sec, root * 2, rng, 0.5, tau=0.12 + 0.06 * level)
    if level >= 2:
        x += 0.5 * D.lowpass(D.brown(sec, rng), 200) * D.env_exp(sec, 0.25, 0.003)
    if level >= 3:
        x += 0.6 * boom(rng, sec, 60, 28, 0.3, 0.4)
    return x


@sound('impact_enh1', 'impact', -9.0, 0.60, note='E 강화 1단계 명중: 쇠 타격 + 보라 기운 방전')
def impact_enh1(rng, v):
    """파이프 타격(130->37Hz) + 전기 방전(톱니 200->60Hz + 딱딱 1000/초) + 헤이즈 음 A4."""
    return _enh_impact(rng, 1, 0.60)


@sound('impact_enh2', 'impact', -8.5, 0.72, note='E 강화 2단계 명중(금): 더 낮고 땅이 울린다')
def impact_enh2(rng, v):
    """1단계 + 땅울림(갈색 잡음) + 기운 음 C5, 방전 1300/초."""
    return _enh_impact(rng, 2, 0.72)


@sound('impact_enh3', 'impact', -8.0, 0.88, room='hall', note='E 강화 3단계 명중(진홍): 작은 폭발까지')
def impact_enh3(rng, v):
    """2단계 + 폭발 겹(땅울림 60->28Hz, 파열) + 기운 음 E5, 보스 방 잔향."""
    return _enh_impact(rng, 3, 0.88)


@sound('impact_gauntlet', 'impact', -10.0, 0.32, variants=3, note='건틀릿 주먹 명중: 쇠 주먹의 압축된 쿵 + 헤이즈 에너지 탁')
def impact_gauntlet(rng, v):
    """몸통 140->40Hz(110ms, 포화 3) + 압축기로 눌러 펀치감 + 에너지 파열(띠 잡음 1~4kHz 15ms) + 낮은 방전."""
    k = VK[v]
    body = thump(0.32, 140 * k, 45 * k, 0.07, k=14, drive=3.0)
    thwack = burst(rng, 0.32, 150 * k, 1000 * k, 0.04, color='pink')
    body = body + 0.9 * thwack / (np.abs(thwack).max() + 1e-9)
    crack = burst(rng, 0.32, 1000, 4500, 0.015)
    crack = crack / (np.abs(crack).max() + 1e-9) * 0.5
    knuckle = D.strike(0.32, 820 * k, D.PLATE[:4], 0.04, rng, 0.8, 0.7)
    e = zap(rng, 0.32, 180 * k, 110, 500, 0.04)
    x = body + 0.55 * crack + 0.25 * knuckle + 0.35 * e + 0.8 * click(rng, 0.004, 800, 6000)
    return D.compress(x, -16, 4, 0.001, 0.06) * 1.5


@sound('impact_knife', 'impact', -11.0, 0.20, variants=3, note='(예전 식칼) 베어 맞힘: 날이 스치는 쉭 + 높은 쇳소리')
def impact_knife(rng, v):
    """띠 잡음 쓸기 6->2.5kHz(쉭) + 높은 비배음 쇠 울림 3.1kHz + 작은 몸통."""
    k = VK[v]
    slash = D.sweep_bandpass(D.white(0.2, rng), D.curve(0.2, 6500 * k, 2500 * k), 3) * D.env_exp(0.2, 0.035)
    shing = D.modal(0.2, [3100 * k, 4700 * k, 7300 * k], [0.06, 0.04, 0.025], [1, 0.6, 0.4], rng=rng)
    return slash * 1.2 + 0.35 * shing + 0.4 * thump(0.2, 220, 90, 0.03)


@sound('impact_pistol', 'impact', -14.0, 0.16, variants=3, note='쌍권총 탄 명중(가장 자주 남 11%): 짧은 톡 + 작은 퍽')
def impact_pistol(rng, v):
    """앞소리(2~9kHz 3ms) + 몸통 240->90Hz(25ms) + 작은 중음 파열. 짧게 끝나 연사에도 뭉치지 않는다."""
    k = VK[v]
    tick = click(rng, 0.004, 2000, 9000, 0.001)
    body = thump(0.16, 240 * k, 90 * k, 0.025, k=10)
    mid = burst(rng, 0.16, 400, 2500, 0.012)
    return tick * 0.9 + body + 0.5 * mid


# ======================= 총 =======================
def _gun(rng, v, sec, crack=1.0, body_lp=2600, body_tau=0.03, sub=0.35, mech=0.35, drive=2.5, bright=1.0):
    k = VK[v]
    cr = D.highpass(D.white(0.006, rng), 1800) * D.env_exp(0.006, 0.0012, 0.0001)        # 탄이 터지는 '탁'
    body = D.lowpass(D.white(sec, rng), body_lp * k) * D.env_exp(sec, body_tau, 0.0003)  # 화약 가스 '팡'
    low = thump(sec, 200 * k, 70, body_tau * 0.8, k=10)
    mech_x = D.modal(0.04, [2900 * k, 4300 * k, 6400 * k], [0.008, 0.006, 0.004], [1, 0.7, 0.5], rng=rng)  # 노리쇠 찰칵
    mid = burst(rng, sec, 500, 3500, body_tau * 0.6)                                    # 총구 압력의 중음 '팡'
    mid = mid / (np.abs(mid).max() + 1e-9)
    body = body / (np.abs(body).max() + 1e-9)
    x = D.mix(sec, (cr / (np.abs(cr).max() + 1e-9), 0.0, 1.2 * crack), (body, 0.0, 0.9), (mid, 0.0, 0.8), (low, 0.0, sub), (mech_x, 0.022, mech))
    if bright > 1.0:
        x += 0.3 * D.highpass(D.white(sec, rng), 4500) * D.env_exp(sec, 0.012)
    return D.saturate(x, drive)


@sound('shot', 'shot', -14.0, 0.20, variants=3, note='쌍권총 한 발(노멀): 날카로운 탕 + 화약 팡 + 노리쇠 찰칵 + 방 울림')
def shot(rng, v):
    """앞소리(흰 잡음 6ms, 1.8kHz 위) + 몸통(저역 잡음 2.6kHz, 30ms) + 중음 팡(0.5~3.5kHz) + 짧은 200->70Hz 사인 + 22ms 뒤 쇠 모드 셋(찰칵) + 포화 + 작은 방 잔향."""
    return _gun(rng, v, 0.20)


@sound('shot_fade', 'shot', -16.0, 0.20, note='페이드 구간 사격: 힘 빠진 퍽(먹먹하게)')
def shot_fade(rng, v):
    """같은 총을 900Hz 저역 통과, 앞소리 작게, 포화 약하게."""
    return D.lowpass(_gun(rng, 0, 0.20, crack=0.4, body_lp=900, sub=0.6, mech=0.2, drive=1.5), 1500)


@sound('shot_awake', 'shot', -14.0, 0.20, note='각성 구간 사격: 더 밝고 빠른 탕 + 청록 쉿')
def shot_awake(rng, v):
    """총 + 높은 잡음 겹(4.5kHz 위 12ms) + 헤이즈 음 짧은 위 미끄럼."""
    x = _gun(rng, 1, 0.20, crack=1.2, body_lp=2400, bright=1.5)
    zip_ = D.fm(0.08, 1760, 2.0, 1.5, 0.02, fc1=2640) * D.env_exp(0.08, 0.025)
    return x + D.mix(0.20, (zip_, 0.004, 0.15))


@sound('shot_critical', 'shot', -13.5, 0.20, note='위험 구간 사격: 거칠고 무거운 탕')
def shot_critical(rng, v):
    """총(낮은 몸통 크게, 포화 4) + 작은 지직."""
    return _gun(rng, 2, 0.20, crack=1.3, body_lp=2000, sub=1.3, drive=4.0) + 0.15 * zap(rng, 0.2, 150, 60, 600, 0.04)


@sound('shot_big', 'shot', -10.0, 0.60, room='hall', note='쌍권총 E 강화 큰 한 발(관통·반동): 대포 같은 쾅 + 긴 울림')
def shot_big(rng, v):
    """앞소리 크게 + 몸통 60ms + 땅울림 사인 120->32Hz(200ms) + 압력파(갈색 잡음) + 헤이즈 방전 + 큰 방 잔향."""
    x = _gun(rng, 0, 0.60, crack=1.6, body_lp=2200, body_tau=0.06, sub=0.0, mech=0.5, drive=3.0)
    x += 1.2 * thump(0.6, 120, 32, 0.2, k=6)
    x += 0.6 * D.lowpass(D.brown(0.6, rng), 300) * D.env_exp(0.6, 0.18, 0.002)
    return x + 0.3 * zap(rng, 0.6, 220, 70, 500, 0.12)


# ======================= 사슬 =======================
def _chain_throw(rng, sec, lo, hi, count, k_link, tau=0.012, lp=None, drive=0.0, energy=0.0, energy_hz=HAZE_HZ):
    air = whoosh(rng, sec, lo, hi, peak=0.3, q=1.6, end_f=lo)
    links = rattle(rng, sec, count, k_link, tau, spread=sec * 0.75, decay=0.6)
    x = 0.55 * air + links
    if energy:
        x += energy * haze_tone(sec, energy_hz, rng, 0.4) * D.env_points(sec, [(0, 0.2), (0.08, 1), (sec, 0)])
    if lp:
        x = D.lowpass(x, lp)
    return D.saturate(x, drive) if drive else x


@sound('chain_throw', 'chain', -14.0, 0.34, note='사슬 던지기(노멀): 휙 + 고리 짤랑임')
def chain_throw(rng, v):
    """바람 쓸기 500->2200Hz + 고리 딸깍 16번(2.35kHz 둘레 비배음 셋, 앞쪽에 몰림)."""
    return _chain_throw(rng, 0.34, 500, 2200, 16, 1.0)


@sound('chain_throw_fade', 'chain', -16.0, 0.34, note='페이드 구간 사슬: 늘어진 짤랑임(먹먹)')
def chain_throw_fade(rng, v):
    """고리 8번, 낮게(0.8배), 2.4kHz 저역 통과."""
    return _chain_throw(rng, 0.34, 350, 1200, 8, 0.8, lp=2400)


@sound('chain_throw_awake', 'chain', -14.0, 0.34, note='각성 구간 사슬: 빠르고 밝은 짤랑임 + 청록 기운')
def chain_throw_awake(rng, v):
    """고리 22번(1.1배 높게) + 헤이즈 음 A5 일렁임."""
    return _chain_throw(rng, 0.34, 600, 2800, 22, 1.1, energy=0.12, energy_hz=HAZE_HZ * 4)


@sound('chain_throw_critical', 'chain', -13.5, 0.34, note='위험 구간 사슬: 거칠게 부딪는 고리')
def chain_throw_critical(rng, v):
    """고리 24번 + 포화 2.5 + 낮은 바람."""
    return _chain_throw(rng, 0.34, 450, 2400, 24, 0.95, drive=2.5)


@sound('chain_throw_enhanced', 'chain', -13.0, 0.34, note='E 강화 사슬: 굵은 사슬(낮은 고리) + 기운 음')
def chain_throw_enhanced(rng, v):
    """낮은 고리(0.45배, 울림 길게 25ms) 14번 + 무거운 바람 + 헤이즈 음 A3."""
    return _chain_throw(rng, 0.34, 260, 1300, 14, 0.45, tau=0.025, energy=0.25, drive=1.8)


def _latch(rng, sec, k, tau, rattle_n, weight):
    hook = D.strike(sec, 900 * k, D.PLATE, tau, rng, 0.8, 0.8, 0.02)
    x = hook + 0.9 * click(rng, 0.004, 2000, 10000) + weight * thump(sec, 160 * k, 60, 0.05)
    x += 0.6 * rattle(rng, sec, rattle_n, 0.9 * k, 0.012, spread=sec * 0.6, start=0.02)
    return D.saturate(x, 2.0)


@sound('chain_latch', 'chain', -12.0, 0.25, note='사슬 갈고리가 적에 박힘: 쇠 철컥 + 짧은 짤랑')
def chain_latch(rng, v):
    """판 모드 900Hz(80ms) + 앞소리 + 작은 몸통 + 고리 8번."""
    return _latch(rng, 0.25, 1.0, 0.08, 8, 0.6)


@sound('chain_latch_heavy', 'chain', -10.5, 0.35, note='위험·강화 갈고리: 묵직한 철컥(낮고 길다)')
def chain_latch_heavy(rng, v):
    """판 모드 600Hz(140ms) + 몸통 크게 + 고리 12번."""
    return _latch(rng, 0.35, 0.67, 0.14, 12, 1.2)


@sound('chain_clash', 'chain', -10.0, 0.40, note='끌려온 적끼리 쿵 (문지기 방패·닫힌 심장·보스 지형에도)')
def chain_clash(rng, v):
    """짧은 쿵 + 중음 퍽 둘(0, 35ms: 두 몸이 부딪힘) + 판 모드 520Hz + 사슬 짤랑 12번 + 파열 잡음."""
    nz = lambda q: q / (np.abs(q).max() + 1e-9)  # noqa: E731
    a = thump(0.40, 140, 60, 0.05, k=12, drive=2.0) + 0.9 * nz(burst(rng, 0.40, 150, 1100, 0.04, color='pink'))
    b = thump(0.40, 120, 55, 0.06, k=12, drive=2.0) + 0.9 * nz(burst(rng, 0.40, 130, 1000, 0.04, color='pink'))
    ring = plate_ring(rng, 0.40, 1.27, 0.09)
    x = D.mix(0.40, (a, 0, 1.0), (b, 0.035, 0.9), (ring, 0, 0.3), (burst(rng, 0.4, 300, 3000, 0.02), 0, 0.8),
              (click(rng), 0, 0.8))
    return x + 0.5 * rattle(rng, 0.40, 12, 0.9, 0.012, spread=0.25, start=0.01)


# ======================= 적 쪽 재질 (config.HIT_MATERIAL) =======================
def _flesh(rng, v, sec, f0, f1, tau, wet, wet_lo, wet_hi, fur=0.0):
    k = VK[v]
    body = thump(sec, f0 * k, max(f1 * k, 65), tau * 0.6, k=14)                 # 낮은 쿵은 짧게
    thwack = burst(rng, sec, 150 * k, 1200 * k, 0.03, color='pink')             # 살덩이 '퍽' (중음 몸통이 주인)
    slap = burst(rng, sec, 900, 4000, 0.005)
    squish = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, wet_hi * k, wet_lo * k, 'exp', 5), 3) * D.env_exp(sec, 0.045, 0.002)
    nz = lambda a: a / (np.abs(a).max() + 1e-9)  # noqa: E731
    x = 0.8 * body + 0.9 * nz(thwack) + 0.4 * nz(slap) + wet * 0.8 * nz(squish)
    if fur:
        x += fur * nz(burst(rng, sec, 300, 1500, 0.03, color='pink'))
    return D.saturate(x, 1.6)


@sound('enemy_hit', 'material', -13.0, 0.26, variants=3, note='재질 표에 없는 적(예전 공통): 살에 맞는 퍽')
def enemy_hit(rng, v):
    """살 재질과 같은 설계(몸통 120->55Hz + 철썩 + 축축한 띠 잡음 쓸기)."""
    return _flesh(rng, v, 0.26, 125, 55, 0.06, 0.5, 400, 1400)


@sound('hit_flesh', 'material', -13.0, 0.26, variants=3, note='살(죄수·투척병·무당): 둔탁한 퍽 + 축축함')
def hit_flesh(rng, v):
    """짧은 쿵(사인 120->65Hz) + 중음 퍽(분홍 잡음 150~1200Hz 30ms) + 철썩(0.8~3.5kHz 6ms) + 축축한 띠 잡음 1.3k->380Hz 쓸기."""
    return _flesh(rng, v, 0.26, 120, 52, 0.06, 0.6, 380, 1300)


@sound('hit_beast', 'material', -13.0, 0.26, variants=3, note='짐승(사냥개): 더 낮고 털이 스치는 퍽')
def hit_beast(rng, v):
    """몸통 100->45Hz(70ms) + 축축함 적게 + 털 스침(분홍 잡음 0.3~1.5kHz)."""
    return _flesh(rng, v, 0.26, 100, 45, 0.07, 0.35, 300, 1000, fur=0.5)


@sound('hit_small', 'material', -13.0, 0.20, variants=3, note='작은 것(쥐 떼): 가볍고 높은 톡 + 찍')
def hit_small(rng, v):
    """몸통 260->110Hz(30ms) + 높은 축축함 + 아주 짧은 찍(사인 2.4->3.4kHz 20ms)."""
    x = _flesh(rng, v, 0.20, 260, 110, 0.03, 0.5, 900, 2600)
    chirp = D.sine_sweep(0.03, 2400 * VK[v], 3400 * VK[v], 'lin') * D.env_exp(0.03, 0.01, 0.002)
    return x + D.mix(0.20, (chirp, 0.008, 0.12))


@sound('hit_armor', 'material', -13.0, 0.26, variants=3, note='갑옷(간수·문지기): 쇠판이 깡 + 안쪽 몸의 둔탁함')
def hit_armor(rng, v):
    """판 모드 일곱(410Hz 바닥, 감쇠 90ms) + 몸통 150->60Hz + 앞소리."""
    k = VK[v]
    ring = plate_ring(rng, 0.26, k, 0.09)
    x = ring * 0.8 + thump(0.26, 150 * k, 60, 0.05) + 0.8 * click(rng, 0.004, 1500, 9000)
    return D.saturate(x, 1.8)


@sound('hit_mech', 'material', -13.0, 0.26, variants=3, note='기계(드론·수레): 빈 쇠상자 텅 + 불꽃 지직')
def hit_mech(rng, v):
    """속이 빈 상자 모드(260·590·1130·1720Hz, 짧게) + 1.8kHz 봉우리 + 전기 딱딱(짧게)."""
    k = VK[v]
    box = D.modal(0.26, [260 * k, 590 * k, 1130 * k, 1720 * k, 2890 * k], [0.05, 0.04, 0.035, 0.03, 0.02], [0.8, 1, 0.7, 0.6, 0.4], rng=rng, detune=0.02)
    tt = D.tvec(0.26)
    spark = D.crackle(0.26, rng, 1500 * np.exp(-tt / 0.03) * (tt < 0.09), 0.001, 3500)
    x = box + 0.9 * click(rng, 0.004, 1500, 9000) + 0.5 * spark + 0.4 * thump(0.26, 180, 80, 0.03)
    return D.saturate(D.peak(x, 1800, 2, 4), 1.8)


@sound('hit_armor_crystal', 'material', -13.0, 0.26, note='결정 갑옷(기사): 쇠판 깡 + 결정 핑')
def hit_armor_crystal(rng, v):
    """판 모드(감쇠 80ms) + 결정 막대 모드(1.48kHz, 0.7배로 낮게, 감쇠 200ms) + 몸통."""
    ring = plate_ring(rng, 0.26, 1.05, 0.08)
    cr = crystal_ring(rng, 0.26, 0.7, 0.07)
    return D.saturate(0.7 * ring + 0.45 * cr + thump(0.26, 150, 60, 0.045) + 0.7 * click(rng), 1.6)


@sound('hit_crystal', 'material', -13.0, 0.26, note='결정(감시 눈): 유리처럼 맑은 핑 + 잔 부스러기')
def hit_crystal(rng, v):
    """결정 막대 모드(1.48kHz 바닥, 유리 비율 1·2.32·4.25·6.63, 감쇠 80ms) + 높은 파편 알갱이 8개."""
    cr = crystal_ring(rng, 0.26, 1.0, 0.08)
    return cr + 0.6 * click(rng, 0.003, 3000, 12000) + 0.3 * debris(rng, 0.26, 8, 4000, 9000, 0.01, 0.12, 0.002) \
        + 0.3 * thump(0.26, 300, 140, 0.02)


@sound('hit_ethereal', 'material', -13.0, 0.32, note='영체(망령): 실체 없는 스침 + 어긋난 울림')
def hit_ethereal(rng, v):
    """띠 잡음이 900->400Hz로 일렁이며 사라짐 + 살짝 어긋난 사인 둘(맥놀이 4Hz) + 앞소리 작게."""
    sec = 0.32
    air = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 900, 400), 2.5) * D.env_points(sec, [(0, 0.5), (0.03, 1), (sec, 0)])
    tone = (D.sine_sweep(sec, 330, 290, 'lin') + D.sine_sweep(sec, 334, 294, 'lin')) * D.env_exp(sec, 0.1, 0.004)
    return 1.2 * air / (np.abs(air).max() + 1e-9) + 0.45 * tone + 0.35 * click(rng, 0.003, 1000, 5000)


@sound('hit_boss_metal', 'material', -13.0, 0.34, room='hall', note='크래셔(고철 보스): 거대한 쇠 덩어리의 텅 (낮고 길다)')
def hit_boss_metal(rng, v):
    """낮은 판 모드(150Hz 바닥, 감쇠 160ms) + 몸통 90->38Hz + 파열 잡음, 보스 방 잔향."""
    ring = D.strike(0.34, 150, D.PLATE, 0.16, rng, 0.85, 0.85, 0.02)
    x = 0.8 * ring + thump(0.34, 90, 38, 0.1, drive=2.0) + 0.5 * burst(rng, 0.34, 300, 2500, 0.02) + 0.6 * click(rng)
    return D.saturate(x, 1.8)


@sound('hit_boss_crystal', 'material', -13.0, 0.34, room='hall', note='아크(결정 보스): 크고 낮은 결정 울림')
def hit_boss_crystal(rng, v):
    """결정 모드 두 겹(0.45배·0.9배, 감쇠 120·70ms) + 몸통 100->45Hz, 보스 방 잔향."""
    a = crystal_ring(rng, 0.34, 0.45, 0.12)
    b = crystal_ring(rng, 0.34, 0.9, 0.07)
    return 0.6 * a + 0.35 * b + thump(0.34, 100, 45, 0.09, drive=1.6) + 0.5 * click(rng, 0.003, 2500, 10000)


@sound('hit_organic', 'material', -13.0, 0.30, room='hall', note='헤이즈 심장·손(살덩이 보스): 젖은 큰 퍽')
def hit_organic(rng, v):
    """몸통 80->35Hz(100ms) + 축축한 띠 잡음 900->200Hz(느리게) + 꿀렁(사인 60Hz 두 번)."""
    x = _flesh(rng, 0, 0.30, 80, 35, 0.1, 0.9, 200, 900)
    gulp = D.sine_sweep(0.30, 70, 50, 'lin') * D.env_points(0.30, [(0, 0), (0.05, 0.6), (0.1, 0.1), (0.15, 0.4), (0.3, 0)])
    return x + 0.5 * gulp
