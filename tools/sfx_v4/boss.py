"""효과음 v4 ⑥ 메뉴, ⑦ 보스·궁극기, ⑧ 환경 (S4, 2026-11-29)."""
import numpy as np

from . import dsp as D
from .kit import (HAZE_HZ, LINK_HZ, PIPE_HZ, bell, boom, burst, click, crystal_ring, debris, haze_tone, pipe_ring,
                  rattle, semi, sound, thump, whoosh, zap)


# ======================= ⑥ 메뉴 (감시 단말: 짧고 깨끗한 전자음) =======================
def _blip(sec, f, tau, ratio=1.0, index=0.8, f1=None):
    return D.fm(sec, f, ratio, index, tau * 0.5, fc1=f1) * D.env_exp(sec, tau, 0.0004)


@sound('ui_move', 'ui', -21.0, 0.07, room='dry', note='메뉴 줄 이동(가장 자주): 부드러운 톡')
def ui_move(rng, v):
    """FM 음 620Hz(변조 비 1, 깊이 0.8 -> 빨리 줄어 둥근 소리) 감쇠 18ms + 아주 작은 앞소리."""
    return _blip(0.07, 620, 0.018) + 0.08 * click(rng, 0.002, 3000, 9000)


@sound('ui_title_move', 'ui', -22.0, 0.09, room='dry', note='타이틀(감시 단말) 줄 이동: 낮은 단말 틱 + 주사선 지직')
def ui_title_move(rng, v):
    """사각에 가까운 FM 음 440Hz 감쇠 22ms + 높은 지직(2ms 딱딱 몇 개, 브라운관 느낌)."""
    return _blip(0.09, 440, 0.022, 1.0, 1.6) + 0.12 * D.crackle(0.09, rng, 120 * np.exp(-D.tvec(0.09) / 0.03), 0.0008, 5000)


@sound('ui_value', 'ui', -21.0, 0.06, room='dry', note='값 변경(설정·키 설정): 가장 높고 짧은 틱')
def ui_value(rng, v):
    """FM 음 2.8kHz 감쇠 8ms + 앞소리."""
    return _blip(0.06, 2800, 0.008, 2.0, 0.6) + 0.15 * click(rng, 0.002, 4000, 12000)


@sound('ui_select', 'ui', -18.0, 0.13, room='dry', note='확인: 위로 가는 두 음 (E5 -> B5)')
def ui_select(rng, v):
    """FM 벨 E5(0초) -> B5(45ms), 각 감쇠 35ms."""
    a = _blip(0.1, semi(HAZE_HZ * 2, 7), 0.035, 2.0, 1.0)
    b = _blip(0.085, semi(HAZE_HZ * 2, 14), 0.035, 2.0, 1.0)
    return D.mix(0.13, (a, 0, 1.0), (b, 0.045, 0.9))


@sound('ui_start', 'ui', -17.0, 0.15, room='dry', note='타이틀 시작: 낮은 쿵 + 위로 가는 화음 (무게 있는 확인)')
def ui_start(rng, v):
    """사인 120->60Hz 쿵(40ms) + FM 벨 A4·E5 동시 -> A5(50ms 뒤)."""
    low = thump(0.15, 120, 60, 0.04, attack=0.0005)
    a = _blip(0.12, semi(HAZE_HZ * 2, 0), 0.05, 2.0, 1.0) + 0.7 * _blip(0.12, semi(HAZE_HZ * 2, 7), 0.05, 2.0, 1.0)
    b = _blip(0.1, semi(HAZE_HZ * 2, 12), 0.04, 2.0, 1.0)
    return D.mix(0.15, (low, 0, 0.8), (a, 0, 0.6), (b, 0.05, 0.6))


@sound('ui_back', 'ui', -20.0, 0.10, room='dry', note='뒤로·닫기: 아래로 가는 두 음 (B4 -> E4)')
def ui_back(rng, v):
    """FM 음 B4(0초) -> E4(40ms), 감쇠 28ms."""
    a = _blip(0.07, semi(HAZE_HZ * 2, 2), 0.028, 1.0, 0.9)
    b = _blip(0.06, semi(HAZE_HZ, 7), 0.028, 1.0, 0.9)
    return D.mix(0.10, (a, 0, 1.0), (b, 0.04, 0.9))


# ======================= ⑦ 보스 (아크·헤이즈 심장) =======================
@sound('ark_bullet', 'boss', -14.0, 0.25, room='hall', note='아크 탄막(세 발): 에너지 탄 퓽퓽퓽')
def ark_bullet(rng, v):
    """FM 음이 1.9k->650Hz로 떨어지는 짧은 퓽 셋(0, 70, 140ms, 조금씩 다른 음) + 탄마다 작은 앞소리."""
    out = D.zeros(0.25)
    for i in range(3):
        p = D.fm(0.09, 1900 - 120 * i, 1.5, 2.0, 0.03, fc1=650 - 30 * i, shape='log') * D.env_exp(0.09, 0.03, 0.0005)
        D.place(out, p + 0.3 * click(rng, 0.002, 3000, 10000, total=0.09), 0.07 * i, 1.0 - 0.1 * i)
    return out


@sound('ark_teleport', 'boss', -11.0, 0.49, room='hall', note='아크 순간이동: 빨려 들었다(뒤집힌 잡음) 훅 터짐')
def ark_teleport(rng, v):
    """앞 딸깍 + 빨아들임(띠 잡음 400->4000Hz, 크기가 커지는 뒤집힌 모양 0~0.3초) + 0.3초에 펑(사인 150->45Hz + 파열)."""
    sec = 0.49
    n = D.n_of(0.3)
    suck = D.sweep_bandpass(D.pink(0.3, rng), D.curve(0.3, 400, 4000, 'log'), 2.0)
    suck = suck / (np.abs(suck).max() + 1e-9) * (0.15 + 0.85 * (np.arange(n) / n) ** 2.5)
    pop = thump(0.19, 150, 45, 0.05, drive=2.0) + 0.7 * burst(rng, 0.19, 500, 5000, 0.02)
    return D.mix(sec, (click(rng, 0.004, 2000, 9000), 0, 0.5), (suck, 0, 0.9), (pop, 0.3, 1.0))


@sound('ark_roar', 'boss', -9.0, 0.90, room='hall', note='아크 포효(페이즈·등장): 기계 섞인 짐승 울부짖음')
def ark_roar(rng, v):
    """두 목소리(톱니 72Hz·108Hz, 모음 '아'->'오', 거친 떨림) + 포화 3 + 땅울림(갈색 잡음) + 금속성 고리 변조(390Hz 곱하기 조금)."""
    sec = 0.90
    from .body import _voice
    a = _voice(rng, sec, 70, 62, ('a', 'o'), rough=0.8, breath=0.4, jitter=0.05)
    b = _voice(rng, sec, 108, 96, ('a', 'uh'), rough=0.5, breath=0.2, jitter=0.04)
    x = D.saturate(a + 0.7 * b, 3.0)
    ringmod = x * np.sin(2 * np.pi * 390 * D.tvec(sec))
    env = D.env_points(sec, [(0, 0.4), (0.06, 1), (0.6, 0.85), (sec, 0)])
    rum = D.lowpass(D.brown(sec, rng), 200)
    return (x + 0.3 * ringmod) * env + 0.5 * rum * env


@sound('ark_absorb', 'boss', -10.5, 0.80, room='hall', note='흡수 파동(아크·심장, 게이지 -25): 방의 헤이즈를 빨아들이는 깊은 웅-')
def ark_absorb(rng, v):
    """낮은 사인 55Hz가 8Hz로 고동 + 띠 잡음이 3k->250Hz로 빨려 내려감(커지는 모양) + 헤이즈 음 A3이 내려감 + 앞 쿵."""
    sec = 0.80
    t = D.tvec(sec)
    pulse = D.sine_f(np.full(len(t), 55.0)) * (0.6 + 0.4 * np.sin(2 * np.pi * D.curve(sec, 6, 11, 'lin') * t))
    pull = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 3000, 250, 'log'), 2.0)
    pull = pull / (np.abs(pull).max() + 1e-9) * D.env_points(sec, [(0, 0.3), (0.55, 1), (sec, 0)])
    tone = haze_tone(sec, HAZE_HZ, rng, 0.4, rise=-0.5)
    env = D.env_points(sec, [(0, 0.5), (0.1, 1), (0.7, 0.8), (sec, 0)])
    return (0.8 * pulse + 0.6 * pull + 0.3 * tone) * env + 0.8 * thump(sec, 100, 40, 0.08, attack=0.001)


@sound('ark_burst', 'boss', -10.0, 0.70, room='hall', note='과충전 파동(아크·심장, 게이지 +25): 전기 섞인 폭발')
def ark_burst(rng, v):
    """폭발(땅울림 65->28Hz) + 강한 방전(딱딱 초당 1800) + 결정이 깨지는 높은 울림 + 퍼지는 바람."""
    sec = 0.70
    x = boom(rng, sec, 65, 28, 0.28, 0.7, 0.07, 2.6) + 0.6 * zap(rng, sec, 200, 60, 1800, 0.14)
    x += 0.3 * crystal_ring(rng, sec, 0.6, 0.25) + 0.3 * whoosh(rng, sec, 3000, 2000, peak=0.1, end_f=400, start=0.7)
    return x + click(rng, 0.005, 1000, 9000)


@sound('ark_field', 'boss', -12.0, 0.80, room='hall', note='오염 장판(아크·심장): 바닥에 퍼지는 헤이즈가 끓는 쉬이 + 거품')
def ark_field(rng, v):
    """퍼지는 쉬익(띠 잡음 600~3kHz, 앞 15ms에 솟음) + 거품(오르는 사인 짧게 18개) + 낮은 웅(헤이즈 음 A2)."""
    sec = 0.80
    hiss = D.bandpass(D.pink(sec, rng), 600, 3000)
    hiss = hiss / (np.abs(hiss).max() + 1e-9) * D.env_points(sec, [(0, 0.3), (0.015, 1), (0.5, 0.7), (sec, 0)])
    out = 0.6 * hiss
    for _ in range(18):
        f = rng.uniform(300, 900)
        bub = D.sine_sweep(0.03, f, f * 1.8, 'lin') * D.env_ad(0.03, 0.003, 0.027)
        D.place(out, bub, rng.uniform(0.02, 0.65), rng.uniform(0.15, 0.4))
    drone = haze_tone(sec, HAZE_HZ / 2, rng, 0.3) * D.env_points(sec, [(0, 0.2), (0.1, 1), (sec, 0)])
    return out + 0.4 * drone + 0.4 * thump(sec, 90, 45, 0.06, attack=0.001)


# ======================= ⑦ 궁극기 (E 3단계에서 한 번 더) =======================
@sound('ult_cast', 'boss', -10.0, 0.90, room='hall', note='궁극기 시전: 0.3초 정지 동안 차오름 -> 깨지며 터짐 + 떨어지는 저음 + 쇠 울림')
def ult_cast(rng, v):
    """앞 딸깍 + 0~0.3초 차오름(헤이즈 음 셋 + 빨려 드는 띠 잡음, 커지는 모양) -> 0.3초 깨짐(파열 + 앞소리) +
    떨어지는 저음(사인 160->30Hz) + 쇠 모드(파이프 0.5배, 길게) + 큰 방 잔향."""
    sec = 0.90
    n = D.n_of(0.3)
    grow = (0.1 + 0.9 * (np.arange(n) / n) ** 2)
    riser = (haze_tone(0.3, HAZE_HZ, rng, 0.5, rise=1.0) + 0.6 * haze_tone(0.3, HAZE_HZ * 1.5, rng, 0.4, rise=1.0)) * grow
    suck = D.sweep_bandpass(D.pink(0.3, rng), D.curve(0.3, 500, 5000, 'log'), 2.0)
    suck = suck / (np.abs(suck).max() + 1e-9) * grow
    br = boom(rng, 0.6, 80, 30, 0.25, 0.9, 0.05, 3.0) + 0.5 * zap(rng, 0.6, 220, 60, 1500, 0.1)
    fall = D.sine_sweep(0.6, 160, 30, 'log') * D.env_exp(0.6, 0.3)
    ring = pipe_ring(rng, 0.6, 0.5, 0.35)
    return D.mix(sec, (click(rng, 0.004, 1500, 8000), 0, 0.4), (riser, 0, 0.35), (suck, 0, 0.4), (br, 0.3, 1.0),
                 (fall, 0.3, 0.6), (ring, 0.3, 0.3), (click(rng, 0.006, 800, 9000, 0.002), 0.3, 1.0))


@sound('ult_hit', 'boss', -10.5, 0.45, room='hall', note='궁극기 연타(짧게 여러 번): 묵직한 펀치')
def ult_hit(rng, v):
    """몸통 사인 140->40Hz(90ms, 포화 3) + 압축 + 파열 + 짧은 헤이즈 방전."""
    x = thump(0.45, 140, 40, 0.09, drive=3.0) + 0.7 * burst(rng, 0.45, 400, 3500, 0.02) + click(rng, 0.005, 1000, 9000)
    x += 0.3 * zap(rng, 0.45, 180, 70, 800, 0.06)
    return D.compress(x, -14, 4, 0.001, 0.06)


def _ult_final(rng, weapon):
    """무기별 궁극기 마무리: 공통 큰 폭발(땅울림 + 파열 + 꼬리) 위에 그 무기의 재료를 크게 겹친다."""
    sec = 0.95
    base = boom(rng, sec, 70, 26, 0.4, 0.8, 0.09, 3.0) + 0.35 * debris(rng, sec, 16, 600, 4000, 0.04, 0.45, 0.008)
    base += click(rng, 0.006, 800, 9000, 0.002)
    if weapon == 'pipe':          # 거대한 쇠파이프가 땅을 내려침: 파이프 울림 크게·길게 + 두 번째 쿵
        top = 0.6 * pipe_ring(rng, sec, 0.75, 0.45) + D.mix(sec, (thump(0.8, 110, 30, 0.2, drive=2.5), 0.05, 0.8))
    elif weapon == 'knife':       # (예전 식칼) 큰 베기: 높은 쇳소리 + 날 쉭
        top = 0.5 * D.modal(sec, [2700, 4100, 6300, 8900], [0.4, 0.3, 0.2, 0.1], [1, 0.7, 0.5, 0.3], rng=rng) \
            + 0.8 * D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 8000, 2000), 3) * D.env_exp(sec, 0.08)
    elif weapon == 'pistol':      # 큰 한 발 연사: 총성 셋이 겹치고 마지막에 폭발
        from .combat import _gun
        top = D.zeros(sec)
        for i, at in enumerate((0.0, 0.06, 0.12)):
            D.place(top, _gun(rng, i % 3, 0.3, crack=1.5, sub=1.0, drive=3.0), at, 1.0 - 0.15 * i)
    elif weapon == 'gauntlet':    # 에너지 주먹: 아주 낮은 압축 쿵 + 긴 방전
        top = 1.0 * thump(sec, 120, 24, 0.3, k=12, drive=3.5) + 0.7 * zap(rng, sec, 140, 40, 1600, 0.25)
    else:                         # chain: 사슬이 휘감아 조임: 굵은 고리 짤랑 + 철컥 + 쇠 울림
        top = 1.2 * rattle(rng, sec, 30, 0.6, 0.03, spread=0.5, decay=0.7) + 0.5 * D.strike(sec, 600, D.PLATE, 0.25, rng, 0.85, 0.8)
    return base + top


@sound('ult_final_pipe', 'big', -8.0, 0.95, room='hall', note='철파이프 궁극기 마무리: 큰 폭발 + 길게 우는 쇠파이프')
def ult_final_pipe(rng, v):
    """공통 폭발 + 파이프 막대 모드(0.75배, 감쇠 450ms) + 두 번째 쿵(110->30Hz)."""
    return _ult_final(rng, 'pipe')


@sound('ult_final_knife', 'big', -8.0, 0.95, room='hall', note='(예전 식칼) 궁극기 마무리: 폭발 + 높은 쇳소리')
def ult_final_knife(rng, v):
    """공통 폭발 + 높은 쇠 모드 넷(2.7~8.9kHz) + 날 쉭."""
    return _ult_final(rng, 'knife')


@sound('ult_final_pistol', 'big', -8.0, 0.95, room='hall', note='쌍권총 궁극기 마무리: 총성 셋 + 폭발')
def ult_final_pistol(rng, v):
    """공통 폭발 + 큰 총성 셋(0, 60, 120ms, 총 소리와 같은 재료)."""
    return _ult_final(rng, 'pistol')


@sound('ult_final_gauntlet', 'big', -8.0, 0.95, room='hall', note='건틀릿 궁극기 마무리: 아주 낮은 에너지 쿵 + 긴 방전')
def ult_final_gauntlet(rng, v):
    """공통 폭발 + 사인 120->24Hz(300ms, 포화 3.5) + 방전 250ms."""
    return _ult_final(rng, 'gauntlet')


@sound('ult_final_chain', 'big', -8.0, 0.95, room='hall', note='사슬 궁극기 마무리: 굵은 사슬 조임 + 철컥 + 폭발')
def ult_final_chain(rng, v):
    """공통 폭발 + 굵은 고리 30번(0.6배, 30ms) + 판 모드 600Hz."""
    return _ult_final(rng, 'chain')


# ======================= ⑧ 환경 (구역마다 3~8초에 한 번, 작게) =======================
@sound('amb_drip', 'amb', -24.0, 0.50, room='cave', note='슬럼: 물방울 똑 (동굴 잔향)')
def amb_drip(rng, v):
    """물방울 = 음 높이가 빠르게 오르는 사인(700->1700Hz, 25ms, 거품이 터지는 소리) + 작은 튐 잡음, 큰 젖은 잔향."""
    drop = D.sine_sweep(0.05, 700, 1700, 'log') * D.env_exp(0.05, 0.015, 0.0008)
    splash = burst(rng, 0.03, 1500, 5000, 0.004)
    return D.mix(0.5, (drop, 0, 1.0), (splash, 0, 0.2), (D.sine_sweep(0.03, 1100, 1900, 'log') * D.env_exp(0.03, 0.01), 0.09, 0.25))


@sound('amb_steam', 'amb', -24.0, 0.80, room='room', note='공장: 배관에서 새는 증기 쉬이익')
def amb_steam(rng, v):
    """흰 잡음 띠(2.5~9kHz) + 일렁임(13Hz), 앞에 솟고 천천히 줄어듦 + 낮은 쉭(분홍 잡음 400~1500Hz)."""
    sec = 0.80
    t = D.tvec(sec)
    hi = D.bandpass(D.white(sec, rng), 2500, 9000) * (0.85 + 0.15 * np.sin(2 * np.pi * 13 * t))
    lo = D.bandpass(D.pink(sec, rng), 400, 1500)
    env = D.env_points(sec, [(0, 0.4), (0.04, 1), (0.5, 0.7), (sec, 0)])
    return (hi / (np.abs(hi).max() + 1e-9) + 0.4 * lo / (np.abs(lo).max() + 1e-9)) * env


@sound('amb_wind', 'amb', -24.0, 0.95, room='open', note='탑: 높은 곳의 바람 한 줄기(휘잉)')
def amb_wind(rng, v):
    """분홍 잡음 띠 필터(q 4)가 300->700->350Hz로 느리게 쓸림 + 낮은 우우(갈색 잡음 200Hz 아래)."""
    sec = 0.95
    w = whoosh(rng, sec, 300, 700, peak=0.45, q=4.0, start=0.3, end_f=350)
    low = D.lowpass(D.brown(sec, rng), 200) * D.env_points(sec, [(0, 0.3), (0.4, 1), (sec, 0)])
    return w + 0.4 * low


@sound('amb_forge', 'amb', -25.0, 0.60, room='room', note='은신처: 화로 불이 타닥 + 낮게 타오름')
def amb_forge(rng, v):
    """불티 딱딱(초당 35, 1~6kHz, 크기가 들쭉날쭉) + 불길(갈색 잡음 400Hz 아래 일렁임) + 큰 타닥 둘."""
    sec = 0.60
    t = D.tvec(sec)
    fire = D.lowpass(D.brown(sec, rng), 400) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.5 * t)) * D.env_points(sec, [(0, 0.5), (0.03, 1), (sec, 0)])
    cr = D.crackle(sec, rng, 35, 0.002, 1500, 0.8)
    pops = D.mix(sec, (burst(rng, 0.02, 800, 5000, 0.003), 0.0, 1.0), (burst(rng, 0.02, 600, 4000, 0.003), rng.uniform(0.2, 0.45), 0.8))
    return 0.6 * fire + 0.6 * cr + pops
