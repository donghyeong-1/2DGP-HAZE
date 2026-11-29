"""효과음 v5 ① 무기: 휘두르기, 무기 쪽 타격, 철파이프·쌍권총·건틀릿·사슬의 새 사건, 공통 차징 (W-F, 2026-11-29).

짜임(docs/sfx_reference.md 2절): 한 번 칠 때 휘두르기(바람) -> 무기 쪽 타격(무엇으로) + 맞는 쪽 재질(무엇을)이 겹친다.
무기 쪽 타격은 '앞소리 팍 + 몸통 + 무게 쿵 + 짧은 꼬리'를 같은 순간에 맞추고, 몸통 꼭대기를 타격 정지(45ms) 안에 둔다.
"""
import numpy as np

from sfx_v4 import dsp as D
from .kit import (HAZE_HZ, VK, bell, boom, bubbles, burst, chain_body, cloth, crack, debris, haze_tone, knuckle, leather,
                  link_clink, nz, pipe_ring, rattle, rise_hum, semi, sound, sub, thread, thump, tick, whip, whoosh, zap)

PIPE_REF = '하데스 둔기·창(묵직한 몸통+짧은 꼬리), 메이플 둔기 전사(짧고 밝은 첫소리)'
FIST_REF = '하데스 말포의 쌍주먹(빠른 잽, 짧고 건조), 스컬 파이터(가득 모은 훅), 메이플 너클 해적'
GUN_REF = '하데스 아다만트 레일(탄창·장전이 있는 총), 메이플 건슬링거(가볍고 빠른 연사음)'
CHAIN_REF = '메이플 카데나(체인 아츠: 앞으로 채찍처럼 뻗었다 내려친다, 갈고리로 붙잡기), 실크송 호넷(실을 던져 당김)'


# ======================= 휘두르기 =======================
def _swing(rng, v, sec, lo, hi, peak, body=0.2, q=1.6, end=None, fabric=0.35, dark=None):
    """바람 쓸기(띠 잡음) + 옷자락 펄럭임(폴리 질감) + 무거우면 낮은 부웅. 첫소리가 빨리 서게 start를 높였다."""
    k = VK[v]
    x = whoosh(rng, sec, lo * k, hi * k, peak=peak, q=q, start=0.3, body=body, body_hz=90 * k, end_f=end)
    x = nz(x) + fabric * cloth(rng, sec, peak * 0.9, 600 * k, 3800 * k)
    return D.lowpass(x, dark) if dark else x


@sound('swing', 'swing', -16.0, 0.20, variants=3, ref=PIPE_REF, note='쇠파이프를 가볍게 휘두르는 바람(기본 구간)')
def swing(rng, v):
    """바람 400->1900Hz(꼭대기 35%) + 옷자락 0.35 + 부웅 0.2. v4보다 짧게(0.20초): 자주 나는 소리라 꼬리를 줄였다."""
    return _swing(rng, v, 0.20, 400, 1900, 0.35)


@sound('swing_1', 'swing', -16.0, 0.20, variants=3, ref=PIPE_REF, note='철파이프 1타: 앞으로 내려치는 바람')
def swing_1(rng, v):
    """바람 360->1700Hz(꼭대기 33%) + 옷자락 + 부웅 0.25."""
    return _swing(rng, v, 0.20, 360, 1700, 0.33, 0.25)


@sound('swing_2', 'swing', -16.0, 0.22, variants=3, ref=PIPE_REF, note='철파이프 2타: 되돌려 치는 바람(1타보다 높고 끝이 끌린다)')
def swing_2(rng, v):
    """바람 460->2100Hz(꼭대기 40%), 끝 650Hz로 끌림 + 옷자락 0.4."""
    return _swing(rng, v, 0.22, 460, 2100, 0.4, 0.2, end=650, fabric=0.4)


@sound('swing_3', 'swing', -14.5, 0.30, variants=3, ref=PIPE_REF, note='철파이프 3타(마무리): 크게 젖혔다 휘두르는 무거운 바람')
def swing_3(rng, v):
    """앞에 짧은 젖힘 바람(가늘게) -> 낮은 큰 쓸기 220->1200Hz(꼭대기 50%) + 부웅 0.6 + 옷자락 크게."""
    pre = whoosh(rng, 0.30, 900 * VK[v], 2600 * VK[v], peak=0.15, q=2.6) * 0.3
    return _swing(rng, v, 0.30, 220, 1200, 0.5, 0.6, q=1.2, fabric=0.5) + pre


@sound('swing_air', 'swing', -16.0, 0.24, variants=3, ref=PIPE_REF + ', 실크송 공중 베기(몸을 돌리는 천 소리)',
       note='공중 베기: 몸을 돌리며 휘두름')
def swing_air(rng, v):
    """바람 두 번(돌며 두 번 지나감: 35%·70%) + 옷자락이 길게 펄럭인다."""
    a = _swing(rng, v, 0.24, 520, 2300, 0.32, 0.12, fabric=0.5)
    b = whoosh(rng, 0.24, 700 * VK[v], 1900 * VK[v], peak=0.72, q=1.8) * 0.45
    return a + b


@sound('swing_dash', 'swing', -16.0, 0.20, variants=3, ref='스컬 사무라이(앞으로 나가며 한 번 베고 칼집), ' + PIPE_REF,
       note='대시 베기: 빠르게 지나가며 베는 바람(짧고 날카롭다)')
def swing_dash(rng, v):
    """빠른 쓸기 800->3600Hz(꼭대기 22%, q 2.4) + 실처럼 가는 쓸림 한 겹 + 옷자락 조금."""
    x = _swing(rng, v, 0.20, 800, 3600, 0.22, 0.1, q=2.4, end=900, fabric=0.25)
    return x + 0.35 * thread(rng, 0.20, 2500 * VK[v], 7000, 0.25, 5)


@sound('swing_plunge', 'swing', -14.5, 0.30, ref=PIPE_REF, note='찍기: 공중에서 아래로 내리꽂는 바람(음이 내려간다)')
def swing_plunge(rng, v):
    """쓸기 2000->280Hz로 떨어지는 바람 + 부웅 130->55Hz + 옷자락."""
    sec = 0.30
    x = whoosh(rng, sec, 2000, 1000, peak=0.18, q=1.4, start=0.4, end_f=280)
    dive = D.sine_f(D.curve(sec, 130, 55, 'lin')) * D.env_points(sec, [(0, 0.2), (0.2, 1.0), (sec, 0)])
    return nz(x) + 0.5 * dive + 0.3 * cloth(rng, sec, 0.3)


@sound('swing_fade', 'swing', -18.0, 0.20, variants=3, ref='하데스(약할 때 소리도 힘이 빠진다: 상황 인지)',
       note='페이드 구간(1~19%): 힘 빠진 휘두르기(먹먹하고 느리다)')
def swing_fade(rng, v):
    """낮은 쓸기 260->950Hz, 꼭대기 늦게(55%), 1.3kHz 저역 통과로 먹먹하게."""
    return _swing(rng, v, 0.20, 260, 950, 0.55, 0.15, q=1.1, fabric=0.25, dark=1300)


@sound('swing_awake', 'swing', -16.0, 0.24, variants=3, ref='메이플(구간·버프가 켜지면 반짝이는 높은 음이 붙는다)',
       note='각성 구간(50~89%): 빠르고 밝은 휘두르기 + 청록 반짝임')
def swing_awake(rng, v):
    """밝은 쓸기 520->2700Hz + 헤이즈 음 A5 근처가 살짝 오르며 스친다."""
    x = _swing(rng, v, 0.24, 520, 2700, 0.34, 0.15, q=1.8)
    t = haze_tone(0.24, semi(HAZE_HZ * 4, 3 * v), rng, 0.4, rise=0.15) * D.env_points(0.24, [(0, 0), (0.08, 1), (0.24, 0)])
    return x + 0.14 * t


@sound('swing_critical', 'swing', -15.0, 0.26, variants=3, ref='하데스(위험할수록 거칠고 큰 소리)', note='위험 구간(90~99%): 거칠고 찢어지는 휘두르기')
def swing_critical(rng, v):
    """쓸기 460->2500Hz를 포화(3)로 거칠게 + 낮은 부웅 + 전기 지직."""
    x = D.saturate(_swing(rng, v, 0.26, 460, 2500, 0.32, 0.35, q=1.6), 3.0)
    return x + 0.25 * zap(rng, 0.26, 150, 70, 500, 0.07)


def _enh_swing(rng, level, sec):
    x = nz(whoosh(rng, sec, 240, 1500 + 300 * level, peak=0.38, q=1.3, start=0.3, body=0.5, body_hz=80))
    root = semi(HAZE_HZ, [0, 0, 3, 7][level])
    tone = haze_tone(sec, root, rng, 0.35 + 0.15 * level, rise=0.1)
    if level >= 2:
        tone += 0.6 * haze_tone(sec, root * 1.5, rng, 0.3, rise=0.1)
    if level >= 3:
        tone += 0.5 * haze_tone(sec, root * 0.5, rng, 0.2)
    env = D.env_points(sec, [(0, 0.15), (sec * 0.35, 1.0), (sec, 0)])
    x = x + (0.24 + 0.05 * level) * nz(tone) * env + 0.3 * cloth(rng, sec, 0.35)
    x += 0.12 * bubbles(rng, sec, 5, sec * 0.4, sec * 0.4, 900, 2400)
    return D.saturate(x, 1.5 + 0.8 * level)


ENH_REF = '하데스 신의 축복(기운이 실린 공격: 무기 소리 위에 그 기운의 음색을 겹친다)'


@sound('swing_enhanced', 'swing', -13.0, 0.38, ref=ENH_REF, note='강화(예전 공통 이름): 1단계와 같은 설계')
def swing_enhanced(rng, v):
    """무거운 바람 + 헤이즈 음 A3 + 옷자락 + 흩어지는 방울."""
    return _enh_swing(rng, 1, 0.38)


@sound('swing_enh1', 'swing', -13.0, 0.38, ref=ENH_REF, note='E 강화 1단계 휘두르기(보라)')
def swing_enh1(rng, v):
    """무거운 바람 + 헤이즈 음 A3 + 방울 꼬리."""
    return _enh_swing(rng, 1, 0.38)


@sound('swing_enh2', 'swing', -12.5, 0.46, ref=ENH_REF, note='E 강화 2단계(금): 음이 단3도 오르고 5도가 겹친다')
def swing_enh2(rng, v):
    """바람 + 헤이즈 음 C4·G4, 포화 3.1."""
    return _enh_swing(rng, 2, 0.46)


@sound('swing_enh3', 'swing', -12.0, 0.54, ref=ENH_REF, note='E 강화 3단계(진홍): 낮은 옥타브까지, 가장 거칠다')
def swing_enh3(rng, v):
    """바람 + 헤이즈 음 E4·B4·E3, 포화 3.9."""
    return _enh_swing(rng, 3, 0.54)


@sound('accent_awake', 'accent', -21.0, 0.24, ref='메이플(버프 반짝임)', note='각성 구간 색(휘두르기 위에 겹침): 청록 반짝임')
def accent_awake(rng, v):
    """작은 유리 틱 셋이 위로(헤이즈 음계 1760~3500Hz) + 높은 쉬."""
    out = D.zeros(0.24)
    for i in range(3):
        f = semi(HAZE_HZ * 8, [0, 3, 7][i])
        D.place(out, tick(0.12, f, 0.03, 2.01, 1.2), 0.01 + 0.04 * i, 1 - 0.2 * i)
    return D.highpass(out, 900) + 0.12 * D.highpass(D.white(0.24, rng), 6000) * D.env_exp(0.24, 0.05)


@sound('accent_critical', 'accent', -21.0, 0.24, ref='하데스(위험 표시: 낮고 거친 질감)', note='위험 구간 색: 붉은 지직임 + 낮은 으르렁')
def accent_critical(rng, v):
    """전기 지직 + 75Hz 거친 톱니 꼬리."""
    z = zap(rng, 0.24, 120, 75, 1400, 0.08, 2500)
    growl = D.lowpass(D.saw_f(np.full(D.n_of(0.24), 75.0) * (1 + 0.08 * np.sin(D.tvec(0.24) * 2 * np.pi * 31)), 20), 900)
    return D.lowpass(z, 5000) + 0.5 * D.saturate(growl, 3) * D.env_points(0.24, [(0, 0.2), (0.05, 1), (0.24, 0)])


# ======================= 무기 쪽 타격 =======================
def _hit3(rng, v, sec, top, body, weight, tail=None, drive=2.2):
    """세 겹 타격: 앞소리(top) + 몸통(body) + 무게(weight) (+ 꼬리). 모두 0초에 맞춘다(같은 순간에 한 소리로 붙게)."""
    x = top + body + weight
    if tail is not None:
        x = x + tail
    return D.saturate(x, drive)


def _pipe_hit(rng, v, sec, f0, f1, tau, ring_tau, ring_amp, crunch=0.6, drive=2.2, ring_k=1.0, top=1.0):
    k = VK[v]
    t = crack(rng, sec, 1500, 9000, 0.0022, 2600 * k, 0.45) * top
    thw = nz(burst(rng, sec, 150 * k, 1100 * k, 0.028, color='pink'))     # 맞는 순간의 '퍽' (꼭대기 3ms 안)
    ring = nz(pipe_ring(rng, sec, ring_k * k, ring_tau))
    mid = nz(burst(rng, sec, 700, 4200, 0.01 + 0.003 * v))
    body = 0.85 * thw + ring_amp * 1.5 * ring + 0.45 * crunch * mid
    w = sub(sec, f0 * k, f1 * k, tau * 0.6, drive=1.2)
    return _hit3(rng, v, sec, 1.1 * t, body, w, drive=drive)


@sound('impact_pipe', 'impact', -10.0, 0.24, variants=3, ref=PIPE_REF, note='철파이프 1·2타 명중: 또렷한 팍 + 둔탁한 퍽 + 짧은 쇠 울림')
def impact_pipe(rng, v):
    """앞소리 팍(띠 잡음 + 2.6kHz 작은 음 4ms) + 퍽(분홍 잡음 28ms) + 파이프 막대 울림(80ms) + 쿵 150->52Hz. 꼬리 0.24초."""
    return _pipe_hit(rng, v, 0.24, 150, 52, 0.08, 0.08, 0.22)


@sound('impact_pipe_heavy', 'impact', -8.5, 0.46, ref=PIPE_REF, note='철파이프 3타 마무리: 가장 무거운 쿵, 쇠가 길게 운다')
def impact_pipe_heavy(rng, v):
    """세 겹 크게 + 쇠 울림 180ms + 땅울림(갈색 잡음) + 파편 + 흩어지는 방울. 타격 정지 2배(90ms) 안에 몸통 꼭대기."""
    x = _pipe_hit(rng, 0, 0.46, 130, 40, 0.16, 0.18, 0.3, 1.0, 3.0, 0.92)
    x += 0.5 * D.lowpass(D.brown(0.46, rng), 220) * D.env_exp(0.46, 0.16, 0.004)
    return x + 0.22 * debris(rng, 0.46, 10, 1800, 6000, 0.02, 0.18) + 0.12 * bubbles(rng, 0.46, 6, 0.06, 0.2)


@sound('impact_pipe_dash', 'impact', -10.0, 0.26, variants=3, ref=PIPE_REF, note='대시 베기 명중: 지나가며 긁는 쇠 소리')
def impact_pipe_dash(rng, v):
    """세 겹(높은 쇠 울림 1.3배) + 쇠를 긁는 좁은 띠 잡음 쓸기 2.8->1.2kHz."""
    x = _pipe_hit(rng, v, 0.26, 170, 70, 0.06, 0.07, 0.3, 0.5, 2.0, 1.3)
    scrape = D.sweep_bandpass(D.white(0.26, rng), D.curve(0.26, 2800 * VK[v], 1200, 'lin'), 6) * D.env_points(0.26, [(0, 0.3), (0.03, 1), (0.26, 0)])
    return x + 0.5 * nz(scrape)


@sound('impact_pipe_air', 'impact', -10.5, 0.22, variants=3, ref=PIPE_REF, note='공중 베기 명중: 가볍고 밝은 쇠 타격')
def impact_pipe_air(rng, v):
    """세 겹, 쿵은 가볍게(190->75Hz), 쇠 울림 밝게(1.12배)."""
    return _pipe_hit(rng, v, 0.22, 190, 75, 0.06, 0.09, 0.35, 0.6, 2.0, 1.12)


@sound('impact_pipe_plunge', 'impact', -8.5, 0.50, ref=PIPE_REF, note='찍기 명중: 땅까지 내리찍는 쾅 + 돌 부스러기')
def impact_pipe_plunge(rng, v):
    """세 겹(쿵 110->36Hz) + 땅울림 + 돌 부스러기 후드득(0.03~0.3초)."""
    x = _pipe_hit(rng, 0, 0.50, 110, 36, 0.2, 0.14, 0.22, 1.1, 3.2, 0.85)
    x += 0.7 * D.lowpass(D.brown(0.50, rng), 180) * D.env_exp(0.50, 0.2, 0.003)
    return x + 0.32 * debris(rng, 0.50, 18, 700, 4000, 0.03, 0.28, 0.006)


def _enh_impact(rng, level, sec):
    x = _pipe_hit(rng, 0, sec, 140 - 10 * level, 40 - 3 * level, 0.13 + 0.03 * level, 0.15, 0.25, 1.0, 2.6 + 0.4 * level, 0.95)
    x += (0.35 + 0.1 * level) * zap(rng, sec, 200, 60, 700 + 300 * level, 0.07 + 0.03 * level)
    root = semi(HAZE_HZ, [0, 0, 3, 7][level])
    x += 0.25 * haze_tone(sec, root * 2, rng, 0.5, tau=0.1 + 0.06 * level)
    x += 0.15 * bubbles(rng, sec, 6 + 2 * level, 0.05, sec * 0.45, 700, 2600)
    if level >= 2:
        x += 0.5 * D.lowpass(D.brown(sec, rng), 200) * D.env_exp(sec, 0.22, 0.003)
    if level >= 3:
        x += 0.6 * boom(rng, sec, 60, 28, 0.28, 0.4)
    return x


@sound('impact_enh1', 'impact', -9.0, 0.55, ref=ENH_REF, note='E 강화 1단계 명중: 쇠 타격 + 보라 기운 방전 + 방울 꼬리')
def impact_enh1(rng, v):
    """세 겹 타격 + 방전 + 헤이즈 음 A4 + 흩어지는 방울(헤이즈가 터져 흩어진다)."""
    return _enh_impact(rng, 1, 0.55)


@sound('impact_enh2', 'impact', -8.5, 0.66, ref=ENH_REF, note='E 강화 2단계 명중(금): 더 낮고 땅이 울린다')
def impact_enh2(rng, v):
    """1단계 + 땅울림 + 기운 음 C5."""
    return _enh_impact(rng, 2, 0.66)


@sound('impact_enh3', 'impact', -8.0, 0.84, room='hall', ref=ENH_REF, note='E 강화 3단계 명중(진홍): 작은 폭발까지')
def impact_enh3(rng, v):
    """2단계 + 폭발 겹 + 기운 음 E5, 보스 방 잔향."""
    return _enh_impact(rng, 3, 0.84)


@sound('impact_gauntlet', 'impact', -10.0, 0.26, variants=3, ref=FIST_REF, note='건틀릿 주먹 명중: 마디가 박히는 단단한 퍽 + 쇠 장갑 탁')
def impact_gauntlet(rng, v):
    """앞소리 팍(어둡게 1.9kHz 음) + 주먹 몸통(분홍 잡음 퍽 + 장갑 탁) + 쿵 150->45Hz(포화 3) + 쇠 장갑 비배음 + 압축."""
    k = VK[v]
    t = crack(rng, 0.26, 1000, 7000, 0.002, 1900 * k, 0.5)
    body = knuckle(rng, 0.26, 1.3 * k, 0.022) + 0.3 * nz(D.strike(0.26, 820 * k, D.PLATE[:4], 0.035, rng, 0.8, 0.7))
    w = sub(0.26, 150 * k, 60 * k, 0.035, drive=3.0)
    x = 1.3 * t + 0.9 * body + 0.5 * w + 0.25 * zap(rng, 0.26, 180 * k, 110, 400, 0.03)
    return D.compress(x, -16, 4, 0.001, 0.05) * 1.5


@sound('impact_knife', 'impact', -11.0, 0.18, variants=3, ref='스컬 사무라이(날이 스치는 쉭 + 높은 쇳소리)', note='(예전 식칼) 베어 맞힘')
def impact_knife(rng, v):
    """앞소리 + 쓸기 6.5->2.5kHz(쉭) + 높은 쇠 울림 3.1kHz + 작은 몸통."""
    k = VK[v]
    slash = D.sweep_bandpass(D.white(0.18, rng), D.curve(0.18, 6500 * k, 2500 * k), 3) * D.env_exp(0.18, 0.03)
    shing = D.modal(0.18, [3100 * k, 4700 * k, 7300 * k], [0.05, 0.035, 0.02], [1, 0.6, 0.4], rng=rng)
    return crack(rng, 0.18, 3000, 10000, 0.0015, 3800 * k, 0.3) + nz(slash) * 1.1 + 0.35 * nz(shing) + 0.4 * thump(0.18, 220, 90, 0.03)


@sound('impact_pistol', 'impact', -14.0, 0.13, variants=3, ref=GUN_REF, note='쌍권총 탄 명중(가장 자주 남): 짧은 톡 + 작은 퍽')
def impact_pistol(rng, v):
    """앞소리 톡(밝은 3.2kHz 작은 음) + 몸통 240->90Hz(22ms) + 작은 퍽. 0.13초로 짧게: 연사에도 뭉치지 않는다."""
    k = VK[v]
    t = crack(rng, 0.13, 2000, 9000, 0.0012, 3200 * k, 0.55)
    body = 0.4 * thump(0.13, 260 * k, 120 * k, 0.015, k=10) + 0.8 * nz(burst(rng, 0.13, 500 * k, 2600 * k, 0.012))
    return D.saturate(t + 0.9 * body, 1.8)


# ======================= 쌍권총 =======================
def _shot(rng, v, sec, color=1.0, weight=0.5, mech=0.5, dark=None, grit=0.0):
    """총 한 발: 앞소리(총구 파열 2~10kHz) + 몸통 '퍽'(400~3k 15ms) + 무게 쿵 + 25ms 뒤 노리쇠 딸깍(기계 동작)."""
    k = VK[v] * color
    t = crack(rng, sec, 2500, 11000, 0.0015, 2900 * k, 0.4)
    body = nz(burst(rng, sec, 420 * k, 3200 * k, 0.014))
    w = sub(sec, 220 * k, 110, 0.02, drive=1.2)
    slide = D.zeros(sec)
    D.place(slide, tick(0.03, 2400 * k, 0.004, 3.1, 2.0) + 0.5 * nz(burst(rng, 0.03, 3000, 9000, 0.003)), 0.025 + 0.004 * v, 1.0)
    x = 1.2 * t + 0.9 * body + 0.5 * weight * w + mech * 0.35 * slide
    if grit:
        x += grit * zap(rng, sec, 160, 80, 900, 0.05)
    x = D.saturate(x, 2.2)
    return D.lowpass(x, dark) if dark else x


@sound('shot', 'shot', -14.0, 0.17, variants=3, ref=GUN_REF, note='쌍권총 한 발(기본): 짧고 단단한 탕 + 노리쇠 딸깍')
def shot(rng, v):
    """총구 파열 + 퍽 15ms + 쿵 180->70Hz + 25ms 뒤 노리쇠 딸깍. 0.17초."""
    return _shot(rng, v, 0.17)


@sound('shot_fade', 'shot', -16.0, 0.17, ref=GUN_REF + ', 하데스(약하면 소리도 작고 먹먹)', note='페이드 구간 사격: 힘 빠진 탕')
def shot_fade(rng, v):
    """한 발을 낮게(0.85배), 1.8kHz 저역 통과로 먹먹하게, 무게 작게."""
    return _shot(rng, 0, 0.17, 0.85, 0.3, 0.3, dark=1800)


@sound('shot_awake', 'shot', -14.0, 0.18, ref=GUN_REF, note='각성 구간 사격: 밝은 탕 + 청록 반짝임')
def shot_awake(rng, v):
    """밝은 한 발(1.1배) + 높은 유리 틱(헤이즈 음 A6)."""
    x = _shot(rng, 0, 0.18, 1.1)
    return x + 0.25 * tick(0.18, semi(HAZE_HZ * 8, 7), 0.05, 2.01, 1.0)


@sound('shot_critical', 'shot', -13.5, 0.18, ref=GUN_REF + ', 하데스(위험할수록 거칠게)', note='위험 구간 사격: 거칠고 지직이는 탕')
def shot_critical(rng, v):
    """한 발 + 전기 지직(0.5) + 무게 크게."""
    return _shot(rng, 0, 0.18, 0.95, 0.8, 0.5, grit=0.5)


@sound('shot_big', 'shot', -10.0, 0.52, room='hall', ref=GUN_REF + ', 하데스 레일 특수 공격(크게 한 방)',
       note='강화 큰 한 발: 두 총을 모은 쾅 + 기운 꼬리')
def shot_big(rng, v):
    """두 발을 4ms 엇갈려 겹침 + 폭발(70->30Hz) + 헤이즈 음 + 흩어지는 방울, 큰 방."""
    sec = 0.52
    a = _shot(rng, 0, sec, 0.9, 1.0, 0.6)
    b = _shot(rng, 1, sec, 0.8, 1.0, 0.0)
    x = a + D.place(D.zeros(sec), b, 0.004, 0.8) + 0.8 * boom(rng, sec, 75, 30, 0.2, 0.5)
    return x + 0.2 * haze_tone(sec, HAZE_HZ * 2, rng, 0.5, tau=0.15) + 0.12 * bubbles(rng, sec, 8, 0.05, 0.25)


@sound('shot_rail', 'shot', -9.5, 0.62, room='hall', ref=GUN_REF + ', 화면 끝까지 꿰뚫는 한 줄(번개처럼 가르는 쉬익)',
       note='강화 2단계 관통 일섬: 큰 한 발 + 화면을 가르는 빛줄기 쉬익')
def shot_rail(rng, v):
    """큰 한 발 + 높은 실 쓸림 3k->10kHz(빛줄기가 화면 끝까지) + 금속 울림 + 낮은 공간 일그러짐(사인 60Hz 떨림)."""
    sec = 0.62
    x = shot_big(rng, 0)
    x = np.concatenate([x, np.zeros(max(0, D.n_of(sec) - len(x)))])[:D.n_of(sec)]
    streak = thread(rng, 0.32, 3000, 10000, 0.15, 7)
    D.place(x, streak, 0.004, 0.5)
    ring = D.modal(sec, [1850, 2900, 4400], [0.18, 0.12, 0.08], [1, 0.6, 0.4], rng=rng, detune=0.01)
    warp = D.sine_f(60 * (1 + 0.2 * np.sin(D.tvec(sec) * 2 * np.pi * 7))) * D.env_points(sec, [(0, 0), (0.03, 1), (sec, 0)])
    return x + 0.2 * nz(ring) + 0.3 * warp


@sound('ult_ki_shot', 'shot', -11.0, 0.40, room='hall', ref='하데스 레일·스컬 마법형(기운을 쏘는 굵은 탄: 총성보다 기운의 음이 크다)',
       note='쌍권총 궁극기 에너지 기 탄 한 발: 굵은 기운이 뿜어져 나가는 슉-웅')
def ult_ki_shot(rng, v):
    """짧은 총구 파열 + 기운 음(헤이즈 음 A3의 배음 셋, 위로 휘었다 내려옴) + 넓은 바람 + 낮은 웅."""
    sec = 0.40
    t = crack(rng, sec, 1500, 8000, 0.002, 1400, 0.6)
    f = D.curve(sec, HAZE_HZ * 3, HAZE_HZ * 2, 'exp', 5)
    tone = (D.sine_f(f) + 0.5 * D.sine_f(f * 1.5) + 0.3 * D.saw_f(f * 0.5, 8)) * D.env_exp(sec, 0.12, 0.003)
    air = nz(whoosh(rng, sec, 1200, 3200, peak=0.1, q=1.3, start=0.8, end_f=500))
    return t + 0.7 * nz(tone) + 0.5 * air + 0.6 * sub(sec, 110, 50, 0.08, 1.5)


@sound('pistol_reload', 'mech', -17.0, 0.30, ref='하데스 아다만트 레일(탄창 12발, 장전이 있다): 탄창 빠짐 + 손에 감기는 천',
       note='장전 시작(탄을 다 쐈거나 탄창을 갈 때): 탄창이 빠지는 철컥 + 떨어지는 탄창 툭')
def pistol_reload(rng, v):
    """노리쇠 뒤로 철컥(금속 틱 두 개 8ms 간격) + 탄창 빠지는 마찰 쓸림 + 0.2초에 빈 탄창이 바닥에 툭 + 옷 스침."""
    sec = 0.30
    out = D.zeros(sec)
    D.place(out, tick(0.04, 2100, 0.006, 3.1, 2.2), 0.0, 1.0)
    D.place(out, tick(0.04, 1500, 0.008, 2.4, 1.8), 0.009, 0.8)
    slide = D.sweep_bandpass(D.white(0.07, rng), D.curve(0.07, 3500, 1800, 'lin'), 4) * D.env_points(0.07, [(0, 0), (0.01, 1), (0.07, 0)])
    D.place(out, nz(slide), 0.03, 0.5)
    drop = thump(0.06, 420, 200, 0.012) + 0.5 * nz(burst(rng, 0.06, 900, 4000, 0.006))
    D.place(out, drop, 0.2, 0.45)
    D.place(out, cloth(rng, 0.12, 0.4), 0.06, 0.25)
    return out


@sound('pistol_reload_done', 'mech', -15.0, 0.22, ref='하데스 아다만트 레일(장전 끝: 짧고 확실한 착 소리가 다시 쏠 수 있음을 알린다)',
       note='장전 끝: 탄창 끼움 착 + 노리쇠를 당겨 놓는 찰칵 + 작은 준비 음')
def pistol_reload_done(rng, v):
    """탄창이 끼는 낮은 착(쿵 300->140Hz + 띠 잡음) -> 60ms 뒤 노리쇠 찰칵(밝은 틱 둘) + 작은 헤이즈 음 E6(준비됨)."""
    sec = 0.22
    out = D.zeros(sec)
    seat = thump(0.05, 300, 140, 0.012, drive=1.5) + 0.7 * nz(burst(rng, 0.05, 700, 3500, 0.006))
    D.place(out, seat, 0.0, 1.0)
    D.place(out, tick(0.04, 2600, 0.005, 3.1, 2.4), 0.06, 0.9)
    D.place(out, tick(0.04, 1900, 0.006, 2.7, 2.0), 0.072, 0.8)
    D.place(out, tick(0.12, semi(HAZE_HZ * 8, 7), 0.04, 2.0, 0.6), 0.09, 0.25)
    return out


@sound('pistol_shell', 'mech', -27.0, 0.16, variants=3, ref='실크송·하데스(작은 소품 소리는 아주 작게, 장면 질감으로만)',
       note='탄피가 땅에 떨어짐(매 발): 놋쇠 팅 + 한 번 더 튀는 팅')
def pistol_shell(rng, v):
    """놋쇠 비배음 셋(4.6kHz 근처, 40ms) + 50~70ms 뒤 더 작게 한 번 더(튐)."""
    k = VK[v]
    sec = 0.16
    out = D.zeros(sec)
    f = 4600 * k
    ting = D.modal(0.08, [f, f * 1.47, f * 2.09], [0.03, 0.02, 0.014], [1, 0.6, 0.4], rng=rng, detune=0.02)
    D.place(out, nz(ting), 0.0, 1.0)
    D.place(out, nz(D.modal(0.06, [f * 1.05, f * 1.52], [0.018, 0.012], [1, 0.5], rng=rng)), 0.05 + 0.01 * v, 0.45)
    return out


@sound('charge_pistol', 'shot', -9.5, 0.56, room='hall', ref=GUN_REF + ', 스컬(모은 공격은 평타와 다른 큰 음색)',
       note='쌍권총 지상 차징: 두 총을 모은 관통 한 발')
def charge_pistol(rng, v):
    """큰 한 발 + 앞에 아주 짧은 '흡' 들이쉼(음이 오르는 바람 30ms) + 길게 꿰뚫는 쉬익."""
    sec = 0.56
    x = shot_big(rng, 1)
    x = np.concatenate([x, np.zeros(max(0, D.n_of(sec) - len(x)))])[:D.n_of(sec)]
    D.place(x, thread(rng, 0.28, 2500, 8000, 0.2, 6), 0.006, 0.4)
    return x


@sound('charge_land_pistol', 'shot', -11.0, 0.42, room='hall', ref=GUN_REF, note='쌍권총 점프 차징 착지: 반원으로 퍼지는 연사 다섯 발')
def charge_land_pistol(rng, v):
    """짧은 한 발 다섯을 25ms 간격으로(점점 작게, 음 높이 조금씩 다름)."""
    sec = 0.42
    out = D.zeros(sec)
    for i in range(5):
        D.place(out, _shot(rng, i % 3, 0.17, 1.0 + 0.04 * i, 0.4, 0.0), 0.025 * i, 1 - 0.12 * i)
    return out


# ======================= 건틀릿 =======================
def _punch(rng, v, sec, lo, hi, peak, weight=0.3, creak=0.3):
    """주먹 뻗기: 짧은 압축 바람(꼭대기가 빠르다) + 가죽 장갑 삐걱 + 작은 낮은 밀림. 맞는 소리는 impact_gauntlet이 따로."""
    k = VK[v]
    air = nz(whoosh(rng, sec, lo * k, hi * k, peak=peak, q=1.9, start=0.45, end_f=lo * 0.9 * k))
    sq = leather(rng, sec, 60 * k, 1100 * k, tau=0.05)
    push = D.sine_f(D.curve(sec, 120 * k, 70 * k, 'lin')) * D.env_points(sec, [(0, 0), (sec * peak, 1), (sec, 0)])
    return air + creak * sq + weight * push


@sound('punch_1', 'swing', -16.5, 0.14, variants=3, ref=FIST_REF, note='건틀릿 평타 1타(잽): 짧고 마른 휙')
def punch_1(rng, v):
    """압축 바람 700->2400Hz(꼭대기 25%) + 장갑 삐걱 + 작은 밀림. 0.14초: 빠른 잽이 겹쳐도 뭉치지 않게."""
    return _punch(rng, v, 0.14, 700, 2400, 0.25)


@sound('punch_2', 'swing', -16.5, 0.14, variants=3, ref=FIST_REF, note='건틀릿 평타 2타(반대손 잽): 1타보다 조금 높다')
def punch_2(rng, v):
    """1타와 같은 짜임을 1.12배 높게, 꼭대기 22%."""
    return _punch(rng, v, 0.14, 800, 2700, 0.22)


@sound('punch_3', 'swing', -14.5, 0.24, ref=FIST_REF, note='건틀릿 평타 3타(스트레이트): 허리를 넣은 무거운 휙')
def punch_3(rng, v):
    """앞에 짧은 당김(가죽 삐걱) -> 낮은 큰 바람 380->1800Hz + 밀림 크게 + 옷자락."""
    x = _punch(rng, 0, 0.24, 380, 1800, 0.35, 0.6, 0.5)
    return x + 0.35 * cloth(rng, 0.24, 0.3)


@sound('gauntlet_rush', 'swing', -13.5, 0.30, ref=FIST_REF + ', 스컬 미노타우로스(앞으로 나가며 올려치기)',
       note='건틀릿 돌진(대시·공중·E 강화): 박차는 쿵 + 몸째 날아가는 바람 + 헤이즈 불꽃')
def gauntlet_rush(rng, v):
    """발 구름(쿵 90->45Hz) + 빠른 넓은 바람 500->2600Hz + 헤이즈 지직 조금. (예전 묶음은 대시 + 구간 소리 둘을 겹쳤다)"""
    sec = 0.30
    kick = sub(sec, 95, 45, 0.04, 2.0)
    air = nz(whoosh(rng, sec, 500, 2600, peak=0.25, q=1.5, start=0.5, end_f=600, body=0.3, body_hz=85))
    return kick + air + 0.25 * zap(rng, sec, 140, 90, 500, 0.08) + 0.3 * cloth(rng, sec, 0.25)


@sound('gauntlet_burst', 'impact', -11.0, 0.40, variants=3, ref='하데스 쌍주먹 특수(땅을 찍으면 둘레가 터진다), 스컬 파이터 훅',
       note='건틀릿이 부딪힌 자리의 헤이즈 폭발(돌진 명중·내리꽂기 착지)')
def gauntlet_burst(rng, v):
    """앞소리 + 폭발(80->32Hz, 중음 파열) + 헤이즈 기운이 퍼지는 쉬익(분홍 잡음 띠 3k->600Hz) + 방울 꼬리."""
    k = VK[v]
    sec = 0.40
    t = crack(rng, sec, 1200, 8000, 0.002, 1700 * k, 0.4)
    b = boom(rng, sec, 80 * k, 32, 0.14, 0.7, 0.05, 2.2)
    puff = nz(whoosh(rng, sec, 3000 * k, 2500 * k, peak=0.08, q=1.2, start=0.9, end_f=600))
    return t + b + 0.4 * puff + 0.15 * bubbles(rng, sec, 7, 0.04, 0.2, 800, 2400)


@sound('gauntlet_wall', 'impact', -12.0, 0.28, ref='하데스(벽에 부딪히면 둔한 몸 소리 + 돌 부스러기)', note='건틀릿 돌진이 벽에 막힘: 둔한 쿵 + 부스러기')
def gauntlet_wall(rng, v):
    """앞소리(어둡게) + 둔한 쿵 120->50Hz + 돌 마찰 + 작은 부스러기. (예전 묶음은 착지 소리)"""
    sec = 0.28
    t = crack(rng, sec, 700, 5000, 0.002, 1200, 0.3)
    return t + 0.6 * sub(sec, 120, 50, 0.04, 2.4) + 0.8 * nz(burst(rng, sec, 250, 1800, 0.03, color='pink')) + 0.4 * debris(rng, sec, 8, 900, 4000, 0.02, 0.12)


# ======================= 철파이프 새 사건 =======================
@sound('charge_pipe', 'swing', -13.0, 0.34, ref=PIPE_REF + ', 스컬 전사(그레이트소드로 뛰어올라 내려친다)',
       note='철파이프 지상 차징: 두 손으로 머리 위로 들어 올리는 무거운 바람 (내리치는 순간은 charge_pipe_smash)')
def charge_pipe(rng, v):
    """가죽 손잡이 삐걱(쥐는 소리) -> 위로 들어 올리는 느린 바람 260->900Hz(꼭대기 70%) + 부웅. 내려치기 전 '모으는' 숨."""
    sec = 0.34
    grip = leather(rng, sec, 45, 800, tau=0.06)
    lift = nz(whoosh(rng, sec, 260, 900, peak=0.7, q=1.2, start=0.15, body=0.5, body_hz=75))
    return 0.4 * grip + lift + 0.4 * cloth(rng, sec, 0.6)


@sound('charge_pipe_smash', 'impact', -8.0, 0.62, room='hall', ref=PIPE_REF + ', 하데스(큰 일격은 땅이 울리고 꼬리가 길다)',
       note='철파이프 지상 차징 내려찍기: 바닥을 강타하는 쾅 + 돌 파편 + 쇠 울림')
def charge_pipe_smash(rng, v):
    """세 겹(쿵 100->32Hz) + 폭발 겹 + 쇠 울림 + 돌 파편 0.3초 + 땅울림. 화면 흔들림과 같이 가장 무겁게."""
    sec = 0.62
    x = _pipe_hit(rng, 0, sec, 100, 32, 0.22, 0.2, 0.25, 1.1, 3.0, 0.8)
    x += 0.7 * boom(rng, sec, 60, 26, 0.3, 0.5)
    return x + 0.3 * debris(rng, sec, 20, 600, 3800, 0.03, 0.3, 0.006)


@sound('pipe_enh2_blur', 'accent', -15.0, 0.40, ref='하데스(큰 마무리에 시간이 늘어나는 듯한 쉬익), 실크송(실이 번지는 가는 소리)',
       note='철파이프 강화 2단계 명중 블러: 맞은 적이 가로로 번졌다 모이는 쉬이익-')
def pipe_enh2_blur(rng, v):
    """금빛 기운 음 C5·G5가 아주 짧게 위로 휘었다 내려옴 + 좌우로 번지는 넓은 바람(꼭대기 30%) + 가는 실 쓸림. 타격음 위에 얹히게 작게."""
    sec = 0.40
    root = semi(HAZE_HZ * 2, 3)
    f = root * (1 + 0.06 * np.sin(np.linspace(0, np.pi, D.n_of(sec))))
    tone = (D.sine_f(f) + 0.6 * D.sine_f(f * 1.5)) * D.env_points(sec, [(0, 0), (0.04, 1), (sec, 0)])
    smear = nz(whoosh(rng, sec, 900, 3500, peak=0.3, q=1.1, start=0.2, end_f=1200))
    return 0.6 * smear + 0.35 * tone + 0.25 * thread(rng, sec, 3500, 9000, 0.4, 6)


# ======================= 공통 차징 =======================
@sound('charge_start', 'charge', -21.0, 0.55, ref='스컬 파이터(건틀릿을 모으는 소리), 하데스(모으기 공격은 오르는 음으로 남은 시간을 알린다)',
       note='차징 게이지가 차오르기 시작: 쥐는 소리 + 오르는 낮은 기운 (가득 차기 전에 저절로 사라진다)')
def charge_start(rng, v):
    """가죽 삐걱(쥐기) + 헤이즈 음이 A2->A3로 오르며 커짐 + 가는 쉬. 0.55초 안에 줄어든다(떼서 취소돼도 남지 않게)."""
    sec = 0.55
    grip = leather(rng, 0.12, 50, 900, tau=0.04)
    hum = rise_hum(rng, sec, HAZE_HZ / 2, HAZE_HZ, 0.25, 0.08) * D.env_points(sec, [(0, 1), (0.4, 1), (sec, 0)])
    air = D.highpass(D.pink(sec, rng), 3000) * np.linspace(0, 1, D.n_of(sec)) ** 2 * D.env_points(sec, [(0, 1), (0.45, 1), (sec, 0)])
    snap = tick(0.04, 1800, 0.006, 2.4, 1.6)                              # 쥐는 순간 장갑 딸깍 (첫소리)
    return D.mix(sec, (snap, 0, 0.5), (grip, 0, 0.6), (nz(hum), 0, 1.0), (nz(air), 0, 0.15))


@sound('charge_full', 'charge', -15.0, 0.34, ref='메이플(준비됨을 알리는 밝은 두 음), 스컬(모으기 끝의 번쩍)',
       note='차징 게이지가 가득 참(곧 차징 공격): 밝은 반짝 두 음 + 짧은 바람')
def charge_full(rng, v):
    """FM 벨 E5 -> A5(30ms 간격, 위로) + 높은 반짝 + 짧은 부웅. 흰 번쩍(0.22초)과 함께 끝난다."""
    sec = 0.34
    out = D.zeros(sec)
    D.place(out, bell(0.25, semi(HAZE_HZ * 4, 7), 0.09, 3.5, 2.2), 0.0, 0.9)
    D.place(out, bell(0.25, semi(HAZE_HZ * 4, 12), 0.1, 3.5, 2.2), 0.03, 1.0)
    D.place(out, tick(0.1, semi(HAZE_HZ * 16, 0), 0.02, 2.0, 1.0), 0.035, 0.3)
    return out + 0.2 * nz(whoosh(rng, sec, 900, 2600, peak=0.15, q=1.5, start=0.5))


@sound('charge_dive', 'swing', -13.5, 0.32, ref='하데스(내려찍기 전 떨어지는 바람), 실크송 호넷 아래 찍기',
       note='점프 차징: 공중에서 곧장 아래로 꽂히는 바람(음이 빠르게 떨어진다)')
def charge_dive(rng, v):
    """높은 바람 2600->300Hz로 빠르게 떨어짐 + 부웅 160->50Hz + 헤이즈 지직. (예전 묶음은 찍기 바람)"""
    sec = 0.32
    x = nz(whoosh(rng, sec, 2600, 1400, peak=0.12, q=1.5, start=0.6, end_f=300))
    dive = D.sine_f(D.curve(sec, 160, 50, 'lin')) * D.env_points(sec, [(0, 0.3), (0.15, 1), (sec, 0)])
    return x + 0.6 * dive + 0.2 * zap(rng, sec, 130, 70, 400, 0.1) + 0.3 * cloth(rng, sec, 0.2)


@sound('charge_land', 'impact', -8.5, 0.56, room='hall', ref='하데스 쌍주먹 착지 충격(땅을 찍는 원형 충격), 스컬 전사 내려치기',
       note='점프 차징 착지(네 무기 공통): 땅을 찍는 쾅 + 퍼지는 충격 + 부스러기')
def charge_land(rng, v):
    """앞소리 + 쿵 110->34Hz(포화 3) + 폭발 겹 + 퍼지는 쉬익(3k->500Hz) + 부스러기. 무기별 덧붙임은 따로(쌍권총·사슬)."""
    sec = 0.56
    t = crack(rng, sec, 900, 7000, 0.002, 1500, 0.4)
    x = t + sub(sec, 110, 34, 0.14, 3.0) + 0.6 * boom(rng, sec, 65, 28, 0.25, 0.6)
    ring = nz(whoosh(rng, sec, 3000, 2600, peak=0.06, q=1.2, start=0.9, end_f=500))
    return x + 0.35 * ring + 0.3 * debris(rng, sec, 16, 700, 4000, 0.03, 0.25, 0.006)


@sound('charge_gauntlet', 'swing', -12.5, 0.42, ref=FIST_REF + ', 스컬 파이터(모은 주먹의 훅: 가득 찬 기운을 터뜨리며 나간다)',
       note='건틀릿 지상 차징: 모은 기운을 터뜨리며 돌진하는 강타')
def charge_gauntlet(rng, v):
    """기운 터짐(헤이즈 음 A3+E4 30ms 솟음) + 박차는 쿵 + 큰 바람 450->2400Hz + 지직. 맞으면 impact_gauntlet·gauntlet_burst가 겹친다."""
    sec = 0.42
    x = gauntlet_rush(rng, 0)
    x = np.concatenate([x, np.zeros(max(0, D.n_of(sec) - len(x)))])[:D.n_of(sec)]
    pop = (haze_tone(sec, HAZE_HZ, rng, 0.5) + 0.6 * haze_tone(sec, HAZE_HZ * 1.5, rng, 0.4)) * D.env_exp(sec, 0.12, 0.002)
    return x + 0.4 * nz(pop) + 0.3 * zap(rng, sec, 200, 80, 900, 0.1)


@sound('charge_chain', 'chain', -12.0, 0.50, ref=CHAIN_REF, note='사슬 지상 차징: 몸 둘레를 한 바퀴 크게 휘두름(사슬이 원을 그리며 운다)')
def charge_chain(rng, v):
    """원을 그리는 바람 두 번(25%·65%) + 고리 짤랑이 계속 + 끝에 채찍 짝 + 쇠 몸통."""
    sec = 0.50
    a = nz(whoosh(rng, sec, 500, 2200, peak=0.25, q=1.6, start=0.3))
    b = nz(whoosh(rng, sec, 600, 2400, peak=0.65, q=1.6, start=0.2))
    links = rattle(rng, sec, 22, 1.0, 0.01, spread=sec * 0.8, decay=2.0)
    return 0.7 * a + 0.6 * b + 0.5 * links + whip(rng, sec, 0.36, 3000) * 0.8 + chain_body(rng, sec, 0.37, 1.0, 0.4)


@sound('charge_land_chain', 'chain', -13.0, 0.40, ref=CHAIN_REF, note='사슬 점프 차징 착지 덧붙임: 사슬이 바닥에 흩어져 묶는 짤랑')
def charge_land_chain(rng, v):
    """고리가 바닥에 쏟아지는 짤랑 넷 묶음(0~0.2초) + 쇠가 땅에 닿는 낮은 울림."""
    sec = 0.40
    out = rattle(rng, sec, 26, 0.9, 0.014, spread=0.22, decay=0.8)
    return nz(out) + 0.5 * nz(pipe_ring(rng, sec, 1.5, 0.08, 0.8))


# ======================= 사슬 =======================
def _chain_lash(rng, v, sec, lo, hi, crack_at, back=0.6):
    """K2 (H2 채찍 1·2타): 감긴 사슬이 풀려 앞으로 뻗는 소리. 바람·실 쓸림이 '딱'(crack_at초, chain_crack이 따로 낸다)으로 빨라지며
    오르고, 풀리는 고리 짤랑이 그때까지 이어진 뒤, 되감기는 작은 쉬(back배). 채찍 짝·쇠 몸통은 넣지 않는다(딱과 겹치지 않게)."""
    k = VK[v]
    n = D.n_of(sec)
    t = D.tvec(n)
    u = np.clip(t / crack_at, 0, 1)
    fc = (lo + (hi - lo) * u ** 1.6) * k
    env = np.where(t < crack_at, 0.3 + 0.7 * u ** 1.8, np.exp(-(t - crack_at) / 0.03))   # 0.3: 누른 순간부터 들린다
    air = D.sweep_bandpass(D.pink(sec, rng), fc, 1.8) * env
    zipx = thread(rng, sec, 1800 * k, 7000 * k, crack_at / sec, 5)
    links = rattle(rng, sec, 12, k, 0.01, spread=crack_at, decay=3.0)
    recoil = whoosh(rng, sec, 900 * k, 1600 * k, peak=min(0.95, (crack_at + 0.08) / sec), q=2.2, start=0.1) * back
    first = D.place(D.zeros(sec), link_clink(rng, 0.05, 0.95 * k, 0.01), 0.0, 1.0)      # 풀리기 시작하는 첫 고리
    return nz(air) + 0.4 * zipx + 0.5 * nz(links + first) + 0.3 * nz(recoil)


@sound('chain_swing_1', 'chain', -16.0, 0.26, variants=3, ref=CHAIN_REF, note='사슬 1타: 감긴 사슬이 앞으로 뻗음 (0.10초의 딱은 chain_crack)')
def chain_swing_1(rng, v):
    """K2: 풀려 뻗는 바람 500->2600Hz가 0.10초(CHAIN_LASH_TIME 0.26 x CRACK 0.40)로 빨라지며 오름 + 실 쓸림 + 풀리는 짤랑 -> 되감기 쉬."""
    return _chain_lash(rng, v, 0.26, 500, 2600, 0.104)


@sound('chain_swing_2', 'chain', -16.0, 0.26, variants=3, ref=CHAIN_REF, note='사슬 2타: 아래로 감았다 뻗음 (0.11·0.20초의 딱 둘은 chain_crack)')
def chain_swing_2(rng, v):
    """K2: 1타와 같은 짜임을 조금 높게(600->3000Hz), 0.11초(0.30 x 0.36)로 뻗고 되감기가 짧다(둘째 딱이 이어진다)."""
    return _chain_lash(rng, v, 0.26, 600, 3000, 0.108, 0.35)


@sound('chain_swing_3', 'chain', -14.5, 0.44, ref=CHAIN_REF, note='사슬 3타 회오리: 0.42초 동안 한 바퀴 반, 천천히 돌기 시작해 빨라짐 (끝의 조임은 chain_cinch)')
def chain_swing_3(rng, v):
    """K2: 회오리 - 도는 바람(가까워질 때 크고 높게)이 ChainSwing의 k^1.5 각도처럼 점점 빨라지며 한 바퀴 반 + 낮은 부웅 +
    고리 짤랑이 끝으로 갈수록 빽빽해짐. 채찍 짝은 없다(회오리는 튕기지 않는다)."""
    sec = 0.44
    n = D.n_of(sec)
    u = np.clip(np.linspace(0, sec / 0.42, n), 0, 1)
    swirl = 0.5 - 0.5 * np.cos(2 * np.pi * 1.5 * u ** 1.5 * 2)        # 한 바퀴에 두 번 가까워진다 (사슬 끝과 손잡이 쪽)
    fc = 380 + (1500 + 900 * u) * swirl
    air = D.sweep_bandpass(D.pink(sec, rng), fc, 1.5) * (0.2 + 0.8 * swirl) * (0.4 + 0.6 * u)
    hum = D.sine_f(D.curve(sec, 80, 120, 'lin')) * D.env_points(sec, [(0, 0), (0.1, 0.6), (0.4, 1), (sec, 0)])
    links = D.zeros(sec)
    for i in range(22):
        D.place(links, link_clink(rng, 0.05, 0.9 + 0.01 * i, 0.011), 0.42 * (i / 22) ** 0.7, 0.3 + 0.5 * i / 22)
    return nz(air) + 0.35 * hum + 0.5 * nz(links)


@sound('chain_swing_air', 'chain', -16.0, 0.28, ref=CHAIN_REF + ', 실크송(공중에서 실을 크게 휘두름)', note='사슬 점프 평타: 공중에서 마우스 쪽으로 뻗는 채찍 (딱·땅에 튕김은 chain_crack·chain_crack_ground)')
def chain_swing_air(rng, v):
    """K2 (H3 공중 채찍): 1타와 같은 뻗기(0.10초) + 몸을 돌리는 옷자락. 채찍 짝은 chain_crack이 따로."""
    sec = 0.28
    return _chain_lash(rng, 0, sec, 650, 2800, 0.104, 0.5) + 0.3 * cloth(rng, sec, 0.35)


@sound('chain_sweep', 'chain', -14.5, 0.30, ref=CHAIN_REF + ' (갈고리로 붙잡기)', note='사슬 대시 평타: 지나가며 사슬을 바닥에 쓸어 거는 쉬익-짤랑')
def chain_sweep(rng, v):
    """낮게 깔리는 긴 쓸림(띠 잡음 1.8k->900Hz) + 바닥을 끄는 고리 짤랑 열 + 실 쓸림."""
    sec = 0.30
    drag = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 1800, 900, 'lin'), 3) * D.env_points(sec, [(0, 0.2), (0.05, 1), (sec, 0)])
    links = rattle(rng, sec, 16, 0.85, 0.01, spread=sec * 0.8, decay=3.0)
    return 0.6 * nz(drag) + 0.7 * nz(links) + 0.35 * thread(rng, sec, 2200, 6000, 0.3, 5)


@sound('chain_reel', 'chain', -11.5, 0.40, ref=CHAIN_REF + ', 실크송(실로 당겨 끌어옴)', note='사슬 대시 평타 끌어오기: 건 적을 한꺼번에 당겨 오는 철컥-좌르륵')
def chain_reel(rng, v):
    """팽팽해지는 철컥(쇠 울림 + 앞소리) -> 감기는 좌르륵(고리 짤랑 빽빽, 음이 조금씩 높아짐) + 끌려오는 낮은 쓸림."""
    sec = 0.40
    out = D.zeros(sec)
    D.place(out, crack(rng, sec, 1500, 8000, 0.002, 2200, 0.5), 0, 0.8)
    D.place(out, nz(pipe_ring(rng, 0.2, 1.9, 0.05, 1.0)), 0, 0.6)
    for i in range(14):
        D.place(out, link_clink(rng, 0.05, 0.85 + 0.02 * i, 0.01), 0.04 + 0.018 * i, 0.5 + 0.3 * (i / 14))
    drag = D.bandpass(D.pink(sec, rng), 200, 900) * D.env_points(sec, [(0, 0), (0.05, 1), (0.3, 0.6), (sec, 0)])
    return out + 0.5 * nz(drag)


def _hook_throw(rng, sec, k=1.0, dark=None, grit=0.0, glow=0.0):
    """갈고리 던지기: 손에서 풀리는 짤랑(앞) + 사슬이 공기를 가르는 가는 쓸림(실) + 바람."""
    links = rattle(rng, sec, 14, k, 0.01, spread=sec * 0.45, decay=1.0)
    zipx = thread(rng, sec, 1500 * k, 6500 * k, 0.35, 5)
    air = nz(whoosh(rng, sec, 700 * k, 2600 * k, peak=0.3, q=1.8, start=0.4))
    x = 0.6 * nz(links) + 0.6 * zipx + 0.5 * air
    if grit:
        x = D.saturate(x, 2.5) + grit * zap(rng, sec, 150, 70, 600, 0.08)
    if glow:
        x += glow * haze_tone(sec, HAZE_HZ * 2, rng, 0.5, tau=0.15)
    return D.lowpass(x, dark) if dark else x


@sound('chain_throw', 'chain', -14.0, 0.30, ref=CHAIN_REF, note='사슬 갈고리 던지기(3타·E 강화): 풀리는 짤랑 + 가르는 쉬익')
def chain_throw(rng, v):
    """고리 짤랑(앞쪽) + 실 쓸림 1.5->6.5kHz + 바람."""
    return _hook_throw(rng, 0.30)


@sound('chain_throw_fade', 'chain', -16.0, 0.30, ref=CHAIN_REF, note='페이드 구간 갈고리: 먹먹하고 느리다')
def chain_throw_fade(rng, v):
    """낮게(0.85배), 1.6kHz 저역 통과."""
    return _hook_throw(rng, 0.30, 0.85, dark=1600)


@sound('chain_throw_awake', 'chain', -14.0, 0.30, ref=CHAIN_REF, note='각성 구간 갈고리: 밝게 + 청록 반짝')
def chain_throw_awake(rng, v):
    """밝게(1.1배) + 헤이즈 음 조금."""
    return _hook_throw(rng, 0.30, 1.1, glow=0.15)


@sound('chain_throw_critical', 'chain', -13.5, 0.30, ref=CHAIN_REF, note='위험 구간 갈고리: 거칠게')
def chain_throw_critical(rng, v):
    """포화 + 지직."""
    return _hook_throw(rng, 0.30, 0.95, grit=0.3)


@sound('chain_throw_enhanced', 'chain', -13.0, 0.34, ref=CHAIN_REF + ', ' + ENH_REF, note='E 강화 갈고리: 무겁고 기운이 실린다')
def chain_throw_enhanced(rng, v):
    """낮게(0.9배) + 헤이즈 음 크게 + 부웅."""
    x = _hook_throw(rng, 0.34, 0.9, glow=0.35)
    return x + 0.3 * D.sine_f(D.curve(0.34, 110, 70, 'lin')) * D.env_points(0.34, [(0, 0), (0.1, 1), (0.34, 0)])


@sound('chain_latch', 'chain', -12.0, 0.22, ref=CHAIN_REF + ' (붙잡는 순간 쇠가 물린다)', note='사슬이 적을 처음 물음: 철컥 + 짧은 쇠 울림')
def chain_latch(rng, v):
    """앞소리 + 높은 쇠 울림(파이프 1.9배, 60ms) + 고리 짤랑 넷."""
    sec = 0.22
    return crack(rng, sec, 1500, 9000, 0.002, 2400, 0.5) + 0.8 * nz(pipe_ring(rng, sec, 1.9, 0.06, 1.1)) + 0.5 * nz(rattle(rng, sec, 4, 1.0, 0.01, spread=0.05))


@sound('chain_latch_heavy', 'chain', -10.5, 0.32, ref=CHAIN_REF, note='위험·강화 갈고리가 물음: 묵직한 철컹')
def chain_latch_heavy(rng, v):
    """앞소리 + 낮은 쇠 울림(1.3배, 120ms) + 쿵 + 짤랑."""
    sec = 0.32
    return (crack(rng, sec, 1200, 8000, 0.002, 1900, 0.5) + nz(pipe_ring(rng, sec, 1.3, 0.12, 1.0)) + sub(sec, 130, 55, 0.05, 2.0)
            + 0.5 * nz(rattle(rng, sec, 6, 0.9, 0.012, spread=0.08)))


@sound('chain_clash', 'chain', -10.0, 0.36, ref=CHAIN_REF, note='사슬이 부딪힘·끌려온 적이 부딪힘: 쇠끼리 쨍 + 쿵')
def chain_clash(rng, v):
    """앞소리 + 쇠 울림 둘(파이프 1.6배 + 철판) + 쿵 + 짤랑 흩어짐."""
    sec = 0.36
    return (crack(rng, sec, 1300, 9000, 0.002, 2600, 0.5) + 0.8 * nz(pipe_ring(rng, sec, 1.6, 0.1, 1.1))
            + 0.5 * nz(D.strike(sec, 700, D.PLATE[:5], 0.06, rng, 0.8, 0.8)) + sub(sec, 140, 55, 0.05, 2.0)
            + 0.4 * nz(rattle(rng, sec, 9, 1.0, 0.012, spread=0.15)))


# ======================= 궁극기 (무기별 새 사건) =======================
@sound('ult_gauntlet_gather', 'gauge', -11.0, 0.56, room='hall', ref='스컬 파이터(건틀릿을 모은다), 하데스(궁극 기술 전 짧은 들이쉼)',
       note='건틀릿 궁극기 모으기(X4 0.5초): 제자리에 떠서 주먹을 당긴다 (박동 셋은 ult_gauntlet_pulse_1~3)')
def ult_gauntlet_gather(rng, v):
    """K2: X4가 모으기를 0.3 -> 0.5초로 늘려 맞췄다. 가죽 삐걱 + 헤이즈 음 A2->E4로 오름(0.48초에 꼭대기 = 돌진 직전) +
    빨려드는 바람(높은 쪽이 점점 커짐) + 지직. 박동 셋(0.1·0.25·0.4초)이 위에 얹힌다."""
    sec = 0.56
    hum = rise_hum(rng, sec, HAZE_HZ / 2, HAZE_HZ * 1.5, 0.4, 0.2) * D.env_points(sec, [(0, 1), (0.48, 1), (sec, 0)])
    suck = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 600, 4000, 'log'), 2) * D.env_points(sec, [(0, 0), (0.48, 1), (sec, 0)])
    snap = D.place(D.zeros(sec), tick(0.04, 1500, 0.008, 2.4, 1.6) + 0.5 * nz(burst(rng, 0.04, 800, 4000, 0.006)), 0.0, 1.0)
    return nz(hum) + 0.5 * nz(suck) + 0.4 * leather(rng, sec, 50, 900, tau=0.08) + 0.5 * snap


@sound('ult_gauntlet_rush', 'swing', -11.0, 0.40, room='hall', ref=FIST_REF + ', 하데스 쌍주먹 대시 강타', note='건틀릿 궁극기 유성 돌진: 박차고 나가는 쾅 + 긴 바람')
def ult_gauntlet_rush(rng, v):
    """박차는 쿵(80->35Hz) + 넓고 긴 바람 400->2800Hz + 불길 지직 + 헤이즈 음."""
    sec = 0.40
    air = nz(whoosh(rng, sec, 400, 2800, peak=0.3, q=1.3, start=0.6, end_f=500, body=0.4, body_hz=80))
    return sub(sec, 90, 35, 0.06, 2.5) + air + 0.35 * zap(rng, sec, 160, 70, 900, 0.15) + 0.2 * haze_tone(sec, HAZE_HZ * 2, rng, 0.4, tau=0.15)


@sound('ult_gauntlet_punch', 'impact', -8.0, 0.60, room='hall', ref='스컬 파이터 훅 + 하데스 마무리(타격 정지·블러와 맞춘 큰 일격)',
       note='건틀릿 궁극기 강펀치(처음 만난 적, 블러): 가장 큰 주먹 쾅')
def ult_gauntlet_punch(rng, v):
    """주먹 타격 + 폭발(70->28Hz) + 헤이즈 음 둘 + 긴 방울 꼬리. 몸통 꼭대기는 타격 정지(90ms) 안."""
    sec = 0.60
    x = impact_gauntlet(rng, 0)
    x = np.concatenate([x, np.zeros(max(0, D.n_of(sec) - len(x)))])[:D.n_of(sec)]
    x = x + 0.9 * boom(rng, sec, 70, 28, 0.3, 0.6) + 0.3 * haze_tone(sec, HAZE_HZ * 2, rng, 0.6, tau=0.2)
    return x + 0.15 * bubbles(rng, sec, 10, 0.06, 0.35, 700, 2400)


@sound('ult_gauntlet_crash', 'impact', -10.0, 0.32, variants=3, room='hall', ref='하데스(날아간 적이 다른 적에 부딪히는 둔한 몸 충돌)',
       note='건틀릿 궁극기 연쇄 추돌: 날아가는 적이 다른 적과 부딪힘')
def ult_gauntlet_crash(rng, v):
    """몸끼리 부딪히는 둔한 퍽(분홍 잡음 150~1200Hz) + 쿵 + 앞소리 어둡게 + 뼈가 덜컥(짧은 비배음)."""
    k = VK[v]
    sec = 0.32
    t = crack(rng, sec, 800, 5000, 0.002, 1300 * k, 0.4)
    thud = nz(burst(rng, sec, 150 * k, 1200 * k, 0.04, color='pink'))
    bone = nz(D.modal(sec, [620 * k, 1430 * k, 2400 * k], [0.03, 0.02, 0.012], [1, 0.6, 0.3], rng=rng))
    return D.saturate(t + thud + 0.3 * bone + sub(sec, 120 * k, 45, 0.06, 1.8), 2.0)


@sound('ult_gauntlet_wall', 'impact', -8.5, 0.62, room='hall', ref='하데스(벽꽝: 둔한 큰 충돌 + 돌 부스러기 + 긴 울림)',
       note='건틀릿 궁극기 벽 충돌: 날아간 적들이 벽에 처박힘')
def ult_gauntlet_wall(rng, v):
    """둔한 큰 쿵(100->30Hz) + 돌 깨짐(파편 0.3초) + 벽의 낮은 울림(갈색 잡음) + 앞소리."""
    sec = 0.62
    t = crack(rng, sec, 700, 5000, 0.002, 1100, 0.3)
    x = t + sub(sec, 100, 30, 0.14, 3.0) + 0.8 * nz(burst(rng, sec, 180, 1500, 0.05, color='pink'))
    x += 0.6 * D.lowpass(D.brown(sec, rng), 250) * D.env_exp(sec, 0.2, 0.004)
    return x + 0.45 * debris(rng, sec, 24, 600, 4000, 0.02, 0.32, 0.006)


@sound('ult_chain_release', 'boss', -9.0, 0.60, room='hall', ref=CHAIN_REF + ' (5차 퓨리: 셀 수 없는 사슬이 공간을 감는다)',
       note='사슬 궁극기 첫 방출(블러): 양손으로 사슬을 풀어 사방으로 터뜨림')
def ult_chain_release(rng, v):
    """폭발(70->30Hz) + 사방으로 뻗는 실 쓸림 넷(엇갈려) + 짤랑 폭포 + 채찍 짝 둘 + 헤이즈 음."""
    sec = 0.60
    out = boom(rng, sec, 70, 30, 0.25, 0.5)
    for i in range(4):
        D.place(out, thread(rng, 0.25, 1800 + 500 * i, 7000, 0.3, 5), 0.01 * i, 0.4)
    out += 0.6 * nz(rattle(rng, sec, 36, 1.0, 0.012, spread=0.35, decay=1.2))
    out += 0.6 * whip(rng, sec, 0.07, 3200) + 0.5 * whip(rng, sec, 0.1, 2700)
    return out + 0.25 * haze_tone(sec, HAZE_HZ * 2, rng, 0.5, tau=0.25)


@sound('ult_chain_volley', 'boss', -11.0, 0.30, ref=CHAIN_REF, note='사슬 궁극기 난사(0.09초마다): 사방으로 뻗는 채찍 짝 + 짤랑')
def ult_chain_volley(rng, v):
    """채찍 짝 둘(5ms 엇갈림) + 짤랑 묶음 + 쇠 몸통. 0.09초 간격으로 이어져도 앞소리가 또렷하게 짧다."""
    sec = 0.30
    x = whip(rng, sec, 0.0, 3100) + 0.7 * whip(rng, sec, 0.005, 2600)
    return x + 0.5 * nz(rattle(rng, sec, 10, 1.0, 0.01, spread=0.06)) + chain_body(rng, sec, 0.004, 1.0, 0.4)


@sound('ult_chain_pull', 'boss', -9.5, 0.44, room='hall', ref=CHAIN_REF + ', 실크송(실로 끌어당김)',
       note='사슬 궁극기 회오리 끌어당김: 0.30초 동안 양쪽 땅을 따라 사슬이 감겨 오며 맞은 적들을 양옆으로 끌어옴 (끝의 둘째 블러는 ult_chain_gather)')
def ult_chain_pull(rng, v):
    """K2: 낚아채는 철컹(앞소리 + 낮은 쇠 울림) -> 0.30초 땅을 긁으며 감겨 오는 소리(쇠 긁힘 + 돌 알갱이, 몸에 가까워질수록 높고 크게) +
    빨라지는 좌르륵(고리 딸깍 간격이 줄고 음이 오름) + 헤이즈 음이 오른다. 0.30초에 감기가 끝난다(G1 VORTEX_TIME)."""
    sec = 0.44
    out = D.zeros(sec)
    D.place(out, crack(rng, sec, 1200, 7000, 0.002, 1800, 0.5), 0, 0.8)
    D.place(out, nz(pipe_ring(rng, 0.3, 1.2, 0.12, 1.0)), 0, 0.7)
    for i in range(24):
        D.place(out, link_clink(rng, 0.05, 0.8 + 0.02 * i, 0.01), 0.03 + 0.27 * (i / 24) ** 0.75, 0.35 + 0.35 * (i / 24))
    t = D.tvec(sec)
    env = np.clip(t / 0.03, 0, 1) * np.clip((0.32 - t) / 0.04, 0, 1) * (0.5 + 0.5 * np.clip(t / 0.3, 0, 1))
    fc = 700 + 1800 * np.clip(t / 0.3, 0, 1) ** 1.5
    metal = D.sweep_bandpass(D.white(sec, rng), fc, 5) * env
    grit = D.crackle(sec, rng, 1000, 0.0009, 3500) * env
    drag = D.lowpass(D.brown(sec, rng), 300) * env
    return out + 0.55 * nz(metal) + 0.3 * nz(grit) + 0.3 * nz(drag) + 0.2 * rise_hum(rng, sec, HAZE_HZ, HAZE_HZ * 2, 0.3)


@sound('ult_hit', 'boss', -10.5, 0.40, room='hall', ref='하데스(궁극 기술의 여러 번 타격: 짧고 밝게, 마지막만 크게)', note='궁극기 한 번 타격(철파이프 순간이동 베기·쌍권총 기 탄 명중 등)')
def ult_hit(rng, v):
    """앞소리 + 짧은 베기 쓸기(6->2kHz) + 기운 퍽 + 헤이즈 음 + 쿵. 여러 번 이어지므로 꼬리 짧게."""
    sec = 0.40
    t = crack(rng, sec, 2000, 10000, 0.002, 2800, 0.5)
    slash = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 6000, 2000), 3) * D.env_exp(sec, 0.04)
    return t + 0.8 * nz(slash) + 0.6 * nz(burst(rng, sec, 300, 2500, 0.03)) + sub(sec, 140, 50, 0.06, 2.0) + 0.2 * haze_tone(sec, HAZE_HZ * 4, rng, 0.5, tau=0.08)
