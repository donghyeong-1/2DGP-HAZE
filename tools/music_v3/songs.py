"""배경음악 v3의 곡 8개 (S5). 음표는 모두 여기에 직접 적었다 (작곡). 설계표는 docs/opus/TASKS.md 'S5' 절.

공통 재료 (헤이즈를 소리로 묶는 것):
- 헤이즈 동기: 1 - b2 - 5 - b3 (뿌리에서 반음 위로 맴돌다 5도로 뜨고 단3도로 내려앉는다). 은신처만 '나은' 형태 1 - 2 - 5 - 3.
- 헤이즈 음색: haze_bell (FM 종 + 느린 음높이 흔들림 + 끝이 처짐) 과 mist (떠도는 잡음 안개).
- 화성의 b2 (나폴리·프리지안 색): 곡마다 한 번씩 반음 위 화음이 끼어든다 (중독의 '어긋남').
"""
from score import Song


# ------------------------------------------------------------------ 공통 도우미
def fill_snare(s, bar, start=2.0, track='snare', vel=0.5, rate=0.25):
    """마디 끝 스네어 몰아치기 (점점 세게)."""
    b = s.bar(bar) + start
    n = int((s.bpb - start) / rate)
    for i in range(n):
        s.hit(track, b + i * rate, vel + (1 - vel) * i / max(1, n - 1))


def fill_toms(s, bar, pitches=(196, 165, 131, 98), start=2.0, track='tom', rate=0.25):
    """마디 끝 탐 내려가기."""
    b = s.bar(bar) + start
    n = int((s.bpb - start) / rate)
    for i in range(n):
        p = pitches[min(len(pitches) - 1, i * len(pitches) // n)]
        s.note(track, b + i * rate, 0.2, 0, 0.6 + 0.4 * i / max(1, n - 1), freq_hz=p)


def motif_bell(s, track, bar, root, octave=5, vel=0.7, long=False, healed=False):
    """헤이즈 동기 1-b2-5-b3 (long이면 두 마디). healed면 은신처의 '나은' 형태 1-2-5-3."""
    from score import pitch
    r = pitch(f'{root}{octave}')
    i2, i3 = (2, 4) if healed else (1, 3)
    if long:
        notes = [(0, 1.5, r), (1.5, 0.5, r + i2), (2, 2, r + 7), (4, 4, r + i3)]
    else:
        notes = [(0, 0.75, r), (0.75, 0.75, r + i2), (1.5, 1.0, r + 7), (2.5, 1.5, r + i3)]
    for b, ln, p in notes:
        s.note(track, s.bar(bar) + b, ln, p, vel)


# ================================================================== 1. 타이틀
def title():
    """감시 단말·안개 낀 도시의 쓸쓸함. 70 BPM D 단조. 도입 4 · A 8 · B 8 · A' 8 = 28마디."""
    s = Song('title', bpm=70, bars=28, reverb=3.4, reverb_mix=1.0, target_lufs=-14.5, delay_beats=0.75, delay_fb=0.45)
    s.track('pad', 'supersaw', gain=-10, rev=0.45, cutoff=1500, attack=1.4, release=2.5, detune=12)
    s.track('mist', 'mist', gain=-17, rev=0.3, center=1200)
    s.track('bell', 'haze_bell', gain=-5, pan=0.1, rev=0.55, dly=0.35, decay=3.5)
    s.track('ep', 'epiano', gain=-5, pan=-0.15, rev=0.4, dly=0.15)
    s.track('arp', 'pluck', gain=-13, pan=0.3, rev=0.35, dly=0.4, bright=0.45, damp=0.993)
    s.track('sub', 'sub', gain=-11, rev=0.0, eq=(('lp', 220),), attack=0.4, release=1.0)
    s.track('blip', 'blip', gain=-16, pan=-0.5, rev=0.4, dly=0.6, human=False)
    s.track('kick', 'kick', gain=-12, rev=0.1, f_start=110, f_end=42, decay=0.55, click=0.15, dirt=0.0)
    s.track('hat', 'shaker', gain=-18, pan=0.25, rev=0.2)
    s.track('swell', 'reverse_swell', gain=-15, rev=0.5)
    A = ['Dm', 'Bbmaj7', 'Gm7', 'Asus4 A', 'Dm', 'Bbmaj7', 'Ebmaj7', 'Asus4 A']
    B = ['Gm7', 'Am7', 'Bbmaj7', 'C6', 'Gm7', 'Am7', 'Bbmaj7', 'Asus4 A']
    s.set_chords(['Dm', 'Dm', 'Bbmaj7', 'Bbmaj7'] + A + B + A)
    s.section('도입', 0, 4); s.section('A', 4, 8); s.section('B', 12, 8); s.section("A'", 20, 8)
    for b in range(28):
        s.pad_bar('pad', b, center=62, vel=0.55 if b < 4 else 0.65)
        root = s.chords_in_bar(b)[0][2]
        s.bass_bar('sub', b, [(0, 3.9, 'r')], low=38, vel=0.7)
    for b in range(0, 28, 4):
        s.note('mist', s.bar(b), 4 * 4, 0, 0.6)
    # 감시 단말 신호음: 두 마디마다 두 번 (높은 A·D), 도입과 A'에서는 하나 더
    for b in range(0, 28, 2):
        s.note('blip', s.bar(b) + 0.0, 0.12, 'A6', 0.6)
        s.note('blip', s.bar(b) + 0.5, 0.12, 'D7', 0.45)
        if b < 4 or b >= 20:
            s.note('blip', s.bar(b) + 3.5, 0.1, 'E7', 0.3)
    # A: 헤이즈 종으로 동기
    mel_a = ('D5 1.5 Eb5 .5 A5 2 | F5 4 | G5 1 F5 1 D5 2 | E5 2 C#5 2 | '
             'D5 1.5 Eb5 .5 A5 2 | Bb5 2 A5 1 F5 1 | G5 2 Bb5 1 G5 1 | A5 3 r 1')
    s.seq('bell', s.bar(4), mel_a, vel=0.7)
    # B: 전자 피아노 노래 + 심장 박동 같은 킥
    mel_b = ('Bb4 1 D5 1 F5 2 | E5 1 C5 1 A4 2 | D5 1 F5 1 A5 1.5 G5 .5 | E5 4 | '
             'D5 1 Bb4 1 G4 2 | C5 1 E5 1 A5 2 | F5 2 D5 2 | D5 2 C#5 2')
    s.seq('ep', s.bar(12), mel_b, vel=0.7)
    for b in range(12, 20):
        s.pad_bar('ep', b, center=55, vel=0.35, beats=1.5)
        s.hit('kick', s.bar(b), 0.8); s.hit('kick', s.bar(b) + 0.75, 0.45)
        for k in (1, 3):
            s.hit('hat', s.bar(b) + k, 0.6)
    # A': 종 동기 + 아르페지오 + 낮은 박동, 마지막 두 마디는 비운다 (도입으로 돌아가기)
    s.seq('bell', s.bar(20), mel_a.replace('A5 3 r 1', 'D6 3 r 1'), vel=0.75)
    for b in range(20, 26):
        s.arp_bar('arp', b, [0, 1, 2, 3, 2, 1, 2, 1], rate=0.5, center=69, vel=0.55)
        s.hit('kick', s.bar(b), 0.7)
        s.hit('hat', s.bar(b) + 2, 0.5)
    s.note('swell', s.bar(12) - 2, 2, 'A5', 0.6)
    s.note('swell', s.bar(20) - 2, 2, 'D5', 0.6)
    s.note('swell', s.bar(28) - 2, 2, 'D5', 0.4)
    return s


# ================================================================== 2. 은신처
def hideout():
    """쉬는 곳: 따뜻하고 조용, 화로. 76 BPM F 장조. 도입 4 · A 8 · B 8 · A' 8 · 끝 4 = 32마디."""
    s = Song('hideout', bpm=76, bars=32, reverb=1.8, reverb_mix=0.7, target_lufs=-20.0, swing=0.12)
    s.track('gtr', 'pluck', gain=-7, pan=-0.2, rev=0.25, bright=0.35, damp=0.995)
    s.track('ep', 'epiano', gain=-8, pan=0.15, rev=0.3)
    s.track('pad', 'warm_pad', gain=-13, rev=0.35, cutoff=900)
    s.track('box', 'music_box', gain=-6, pan=0.25, rev=0.45, dly=0.2)
    s.track('sub', 'sub', gain=-13, eq=(('lp', 200),), attack=0.05, release=0.4)
    s.track('fire', 'crackle', gain=-19, pan=-0.35, rev=0.1, human=False)
    s.track('shk', 'shaker', gain=-19, pan=0.35, rev=0.15)
    s.track('rim', 'rim', gain=-18, pan=-0.1, rev=0.2)
    s.track('bell', 'haze_bell', gain=-14, pan=0.4, rev=0.6, dly=0.3, decay=3.0, bright=0.5)
    A = ['Fmaj7', 'Am7', 'Bbmaj7', 'Csus4 C', 'Dm7', 'Am7', 'Bbmaj7', 'Csus4 C']
    B = ['Bbmaj7', 'C6', 'Am7', 'Dm7', 'Gm7', 'Am7', 'Bbmaj7', 'C7sus4 C7']
    s.set_chords(['Fmaj7', 'Fmaj7', 'Bbmaj7', 'Bbmaj7'] + A + B + A + ['Fmaj7', 'Am7', 'Bbmaj7', 'Bbmaj7'])
    s.section('도입', 0, 4); s.section('A', 4, 8); s.section('B', 12, 8); s.section("A'", 20, 8); s.section('끝', 28, 4)
    picks = [[0, 2, 1, 3, 2, 4, 3, 2], [0, 3, 2, 4, 1, 3, 2, 3]]
    for b in range(32):
        s.arp_bar('gtr', b, picks[(b // 4) % 2], rate=0.5, center=60, vel=0.55 if b < 4 else 0.6)
        if b >= 4:
            s.pad_bar('pad', b, center=60, vel=0.5)
            s.bass_bar('sub', b, [(0, 1.8, 'r'), (2.5, 1.4, '5')], low=36, vel=0.6)
        if 12 <= b < 28:
            for k in range(8):
                s.hit('shk', s.bar(b) + k * 0.5, 0.7 if k % 2 else 0.45)
            s.hit('rim', s.bar(b) + 1, 0.5); s.hit('rim', s.bar(b) + 3, 0.6)
    for b in range(0, 32, 2):
        s.note('fire', s.bar(b), 8, 0, 0.7)
    # A: 오르골 노래 (나은 동기 F G C A)
    mel_a = ('F5 1.5 G5 .5 C6 2 A5 2 G5 1 E5 1 F5 1.5 D5 .5 F5 1 A5 1 G5 3 r 1 '
             'F5 1.5 G5 .5 C6 2 C6 1 A5 1 G5 1 E5 1 D5 1 F5 1 A5 1 Bb5 1 G5 2 E5 1 r 1')
    s.seq('box', s.bar(4), mel_a, vel=0.7)
    # B: 전자 피아노 화음 + 노래
    mel_b = ('D5 2 C5 1 Bb4 1 | A4 2 G4 2 | C5 1 E5 1 A5 2 | F5 2 A5 1 D5 1 | '
             'Bb4 1.5 C5 .5 D5 2 | E5 1.5 F5 .5 G5 2 | A5 2 F5 2 | G5 2 E5 2')
    s.seq('ep', s.bar(12), mel_b, vel=0.65)
    for b in range(12, 20):
        s.pad_bar('ep', b, center=57, vel=0.3, beats=1.0)
    # A': 오르골 + 전자 피아노 맞노래 (3도 아래)
    s.seq('box', s.bar(20), mel_a, vel=0.65)
    s.seq('ep', s.bar(20), 'A4 4 | C5 4 | D5 4 | F5 2 E5 2 | A4 4 | E5 4 | F5 4 | F5 2 E5 2', vel=0.45)
    # 멀리서 헤이즈 종 (바깥의 안개)
    motif_bell(s, 'bell', 1, 'F', 5, vel=0.4, long=True, healed=True)
    motif_bell(s, 'bell', 28, 'F', 5, vel=0.35, long=True, healed=True)
    return s


# ================================================================== 3. 탐색 (슬럼)
def explore():
    """슬럼: 젖은 골목을 살금살금. 90 BPM E 단조(+F 프리지안 색), 16분 스윙. 도입 4 · A 8 · B 8 · 쉼 4 · A' 8 · 돌아가기 4 = 36마디."""
    s = Song('explore', bpm=90, bars=36, swing=0.18, swing_grid=0.25, reverb=2.0, reverb_mix=0.8, target_lufs=-20.0,
             delay_beats=0.75, delay_fb=0.42)
    s.track('kick', 'kick', gain=-10, rev=0.05, f_start=120, f_end=48, decay=0.35, click=0.3, dirt=0.4)
    s.track('rim', 'rim', gain=-13, pan=0.1, rev=0.25)
    s.track('snare', 'snare', gain=-12, rev=0.25, tone=200, noise_decay=0.14, snap=0.5)
    s.track('hat', 'hat', gain=-17, pan=0.3, rev=0.1, decay=0.04)
    s.track('bass', 'pluck_bass', gain=-9, duck=0.35, eq=(('lp', 900),))
    s.track('pluck', 'pluck', gain=-12, pan=-0.35, rev=0.2, dly=0.45, bright=0.3, damp=0.985, tail=0.25)
    s.track('pad', 'supersaw', gain=-14, rev=0.4, duck=0.3, cutoff=850, attack=0.8, release=1.5)
    s.track('bell', 'haze_bell', gain=-6, pan=0.2, rev=0.5, dly=0.35)
    s.track('lead', 'lead', gain=-6, pan=0.1, rev=0.35, dly=0.3, cutoff=1500, width=0.25)
    s.track('drip', 'drip', gain=-17, rev=0.6, dly=0.4, human=False)
    s.track('mist', 'mist', gain=-18, rev=0.3, center=700)
    A = ['Em', 'Fmaj7', 'Em', 'D', 'Cmaj7', 'Bm7', 'Am7', 'B7']
    B = ['Cmaj7', 'D', 'Bm7', 'Em', 'Cmaj7', 'D', 'Fmaj7', 'B7']
    s.set_chords(['Em', 'Fmaj7', 'Em', 'Fmaj7'] + A + B + ['Em', 'Fmaj7', 'Em', 'Fmaj7'] + A + ['Am7', 'Bm7', 'Cmaj7', 'B7'])
    s.section('도입', 0, 4); s.section('A', 4, 8); s.section('B', 12, 8); s.section('쉼', 20, 4)
    s.section("A'", 24, 8); s.section('돌아가기', 32, 4)
    grooves = ['X.....x...x.....', 'X.....x...x..x..']
    bass_r = [(0, 0.6, 'r'), (1.5, 0.4, 'r'), (2.5, 0.4, '5'), (3.0, 0.6, 'o'), (3.75, 0.25, 'b3')]
    for b in range(36):
        drums = 4 <= b < 20 or 24 <= b < 36
        s.pad_bar('pad', b, center=59, vel=0.5)
        if drums:
            s.drum('kick', b, grooves[b % 2])
            s.drum('snare' if b % 4 == 3 else 'rim', b, '....x.......x...')
            s.drum('hat', b, 'x.ox x.ox x.ox x.oo' if b >= 12 else 'x.o. x.o. x.o. x.o.')
            s.bass_bar('bass', b, bass_r, low=28, vel=0.8)
            s.arp_bar('pluck', b, [0, 2, None, 1, None, 2, 3, None], rate=0.5, center=64, vel=0.6)
        else:
            s.bass_bar('bass', b, [(0, 3.5, 'r')], low=28, vel=0.6)
        if b % 2 == 0:
            s.note('drip', s.bar(b) + 1.5 + (b % 3) * 0.5, 0.1, 'B6' if b % 4 else 'E7', 0.5)
    for b in (0, 20, 32):
        s.note('mist', s.bar(b), 4 * 4, 0, 0.7)
    for b in (11, 19, 31):
        fill_snare(s, b, start=3.0, vel=0.35)
    # 헤이즈 동기: 도입·쉼
    motif_bell(s, 'bell', 0, 'E', 5, long=True)
    motif_bell(s, 'bell', 2, 'E', 5, vel=0.55, long=True)
    motif_bell(s, 'bell', 20, 'E', 5, long=True)
    s.seq('bell', s.bar(22), 'B5 1.5 C6 .5 G5 2 | E5 4', vel=0.6)
    # B: 리드 (낮게 깔린 사각파)
    mel_b = ('E5 .75 G5 .75 B5 .5 A5 1 G5 1 | F#5 1.5 D5 .5 A4 2 | D5 1 F#5 1 B4 2 | E5 2 B4 2 | '
             'E5 .75 G5 .75 B5 .5 C6 1 B5 1 | A5 1.5 F#5 .5 D5 2 | C5 1 E5 1 A5 2 | D#5 4')
    s.seq('lead', s.bar(12), mel_b, vel=0.7)
    # A': 종이 동기를 이어 받아 노래한다
    mel_a2 = ('E5 1.5 F5 .5 B5 2 | A5 2 C6 2 | G5 2 E5 2 | F#5 2 A5 2 | '
              'G5 1.5 E5 .5 C5 2 | D5 1 F#5 1 B5 2 | C6 1 A5 1 E5 2 | D#5 3 r 1')
    s.seq('bell', s.bar(24), mel_a2, vel=0.6)
    return s


# ================================================================== 4. 공장
def factory():
    """공장: 쇳소리 박자와 피스톤. 112 BPM G 단조. 도입 4 · A 8 · B 8 · A2 8 · 쉼 8 · A3 8 · 끝 4 = 48마디."""
    s = Song('factory', bpm=112, bars=48, reverb=1.6, reverb_mix=0.7, target_lufs=-17.0, delay_beats=0.75, delay_fb=0.35)
    s.track('kick', 'kick', gain=-7, rev=0.05, f_start=140, f_end=44, decay=0.35, click=0.6, dirt=0.6)
    s.track('clap', 'clap', gain=-13, rev=0.3)
    s.track('snare', 'snare', gain=-11, rev=0.25, tone=170, snap=0.8)
    s.track('hat', 'hat', gain=-15, pan=0.25, rev=0.1, decay=0.035)
    s.track('ohat', 'hat', gain=-19, pan=-0.25, rev=0.15, open_=True)
    s.track('anvil', 'anvil', gain=-12, pan=-0.3, rev=0.35, dly=0.25)
    s.track('anvil2', 'anvil', gain=-15, pan=0.35, rev=0.35)
    s.track('piston', 'piston', gain=-14, pan=0.15, rev=0.15)
    s.track('steam', 'steam', gain=-19, rev=0.2, human=False)
    s.track('bass', 'saw_bass', gain=-8, duck=0.55, cutoff=320, env_amt=3.5, decay=0.12, dirt=0.6)
    s.track('arp', 'arp_saw', gain=-13, pan=0.2, rev=0.25, dly=0.35, duck=0.4, cutoff=1200)
    s.track('pad', 'supersaw', gain=-13, rev=0.35, duck=0.5, cutoff=1200, attack=0.5)
    s.track('lead', 'lead', gain=-5, pan=-0.05, rev=0.3, dly=0.3, cutoff=2400)
    s.track('bell', 'haze_bell', gain=-6, pan=0.2, rev=0.5, dly=0.35)
    s.track('riser', 'riser', gain=-15, rev=0.3)
    s.track('crash', 'crash', gain=-15, rev=0.3)
    A = ['Gm', 'Gm', 'Eb', 'F', 'Gm', 'Gm', 'Ab', 'D']
    B = ['Cm', 'Eb', 'Bb', 'F', 'Cm', 'Eb', 'Ab', 'D']
    BR = ['Eb', 'Eb', 'Cm', 'Cm', 'Ab', 'Ab', 'D', 'D']
    s.set_chords(['Gm'] * 4 + A + B + A + BR + A + ['Gm', 'Gm', 'Ab', 'D'])
    secs = [('도입', 0, 4), ('A', 4, 8), ('B', 12, 8), ('A2', 20, 8), ('쉼', 28, 8), ('A3', 36, 8), ('끝', 44, 4)]
    for sec in secs:
        s.section(*sec)
    bass8 = [(i * 0.5, 0.4, 'r' if i not in (3, 7) else 'o') for i in range(8)]
    bass16 = [(i * 0.25, 0.2, ['r', 'r', 'o', 'r', 'r', '5', 'r', 'o'][i % 8]) for i in range(16)]
    for b in range(48):
        intro, brk, outro = b < 4, 28 <= b < 36, b >= 44
        # 쇳소리 박자 (곡 내내, 구간마다 모양이 다르다)
        s.drum('anvil', b, 'x..x ..x. ..x. x...' if not brk else 'x... .... x... ....', freq_hz=None)
        if not brk or b >= 32:
            s.drum('anvil2', b, '..o. .o.. o..o ..o.', vel=0.8)
        for k in (1.5, 3.5):
            s.note('piston', s.bar(b) + k, 0.2, 0, 0.75 if not brk else 0.5)
        if b % 4 == 3:
            s.note('steam', s.bar(b) + 3, 1.2, 0, 0.7)
        if intro:
            s.bass_bar('bass', b, bass8, low=31, vel=0.5 + b * 0.08)
            s.drum('hat', b, 'x.x. x.x. x.x. x.xx', vel=0.5 + b * 0.1)
            continue
        if brk:
            s.pad_bar('pad', b, center=62, vel=0.6)
            s.bass_bar('bass', b, [(0, 3.8, 'r')], low=31, vel=0.6)
            if b >= 32:
                s.drum('kick', b, 'X... X... X... X...', vel=0.7)
                s.drum('hat', b, '..x. ..x. ..x. ..x.', vel=0.7)
            continue
        s.drum('kick', b, 'X..x ..X. X... ..x.' if b % 2 == 0 else 'X..x ..X. X..x ..xx')
        s.drum('clap', b, '.... X... .... X...')
        s.drum('snare', b, '.... x... .... x..o')
        s.drum('hat', b, 'xoxo Xoxo xoxo Xoxx')
        s.drum('ohat', b, '..x. ..x. ..x. ..x.', vel=0.6)
        s.bass_bar('bass', b, bass16 if (12 <= b < 20 or b >= 36) else bass8, low=31, vel=0.85)
        if b >= 20:
            s.arp_bar('arp', b, [0, 1, 2, 3, 2, 1, 2, 3], rate=0.25, center=67, vel=0.5, accent=4)
        if 12 <= b < 20:
            s.pad_bar('pad', b, center=62, vel=0.5)
        if b % 8 == 3 and b > 4:
            fill_snare(s, b + 4, start=3.0, track='snare', vel=0.4)
    for b in (4, 12, 20, 36):
        s.hit('crash', s.bar(b), 0.8)
    for b in (11, 19, 35, 43):
        s.note('riser', s.bar(b), 4, 0, 0.7)
    # 헤이즈 동기: 도입과 쉼에서 종으로, A2·A3에서는 리드가 이어 받는다
    motif_bell(s, 'bell', 0, 'G', 5, long=True)
    motif_bell(s, 'bell', 2, 'G', 5, vel=0.55, long=True)
    s.seq('bell', s.bar(28), 'Bb5 2 G5 2 | Eb5 4 | C5 1.5 Db5 .5 G5 2 | Eb5 4 | C6 2 Eb6 2 | Ab5 4 | F#5 2 A5 2 | D6 4',
          vel=0.6)
    lead_a = ('G5 .75 Ab5 .75 D6 .5 Bb5 2 | r 1 G5 .5 A5 .5 Bb5 1 D6 1 | Eb6 1 Bb5 1 G5 2 | C6 3 r 1 | '
              'G5 .75 Ab5 .75 D6 .5 Bb5 2 | r 1 D6 .5 Eb6 .5 F6 1 D6 1 | Eb6 1 C6 1 Ab5 2 | A5 1 F#5 1 D6 2')
    s.seq('lead', s.bar(20), lead_a, vel=0.7)
    s.seq('lead', s.bar(36), lead_a.replace('A5 1 F#5 1 D6 2', 'A5 1 D6 1 F#6 2'), vel=0.75)
    lead_b = ('Eb5 1 G5 1 C6 2 | Bb5 1 G5 1 Eb5 2 | D5 1 F5 1 Bb5 2 | A5 2 C6 2 | '
              'Eb6 1 C6 1 G5 2 | G5 2 Bb5 2 | C6 2 Eb6 2 | D6 4')
    s.seq('lead', s.bar(12), lead_b, vel=0.55)
    return s


# ================================================================== 5. 탑
def tower():
    """탑: 높고 차가운 공기, 합창과 유리 종. 84 BPM C 단조(화성 단음계). 도입 4 · A 8 · B 8 · A' 8 · 절정 4 · 끝 4 = 36마디."""
    s = Song('tower', bpm=84, bars=36, reverb=3.6, reverb_mix=1.0, target_lufs=-17.5, delay_beats=1.0, delay_fb=0.4)
    s.track('choir', 'choir', gain=-8, rev=0.5, vowel='a', attack=0.8, release=2.0)
    s.track('choir_o', 'choir', gain=-11, rev=0.55, vowel='o', attack=1.2, release=2.5)
    s.track('glass', 'glass', gain=-9, pan=0.35, rev=0.6, dly=0.45)
    s.track('arp', 'pluck', gain=-14, pan=-0.3, rev=0.4, dly=0.5, bright=0.6, damp=0.992)
    s.track('wind', 'wind', gain=-18, rev=0.2)
    s.track('taiko', 'tom', gain=-10, rev=0.4, decay=0.8)
    s.track('timp', 'timpani', gain=-10, rev=0.4)
    s.track('kick', 'kick', gain=-12, rev=0.15, f_start=100, f_end=40, decay=0.6, click=0.2)
    s.track('hat', 'hat', gain=-18, pan=0.2, rev=0.25, decay=0.03)
    s.track('sub', 'sub', gain=-11, eq=(('lp', 200),), attack=0.2, release=1.2)
    s.track('bell', 'haze_bell', gain=-5, pan=-0.1, rev=0.6, dly=0.3, decay=4.0)
    s.track('swell', 'reverse_swell', gain=-15, rev=0.5)
    A = ['Cm', 'Abmaj7', 'Fm', 'G', 'Cm', 'Abmaj7', 'Db', 'G']
    B = ['Abmaj7', 'Bb', 'Gm7', 'Cm', 'Fm7', 'Dbmaj7', 'G7sus4', 'G']
    s.set_chords(['Cm', 'Cm', 'Abmaj7', 'Abmaj7'] + A + B + A + ['Db', 'Db', 'Cm', 'Cm'] + ['Abmaj7', 'Abmaj7', 'G7sus4', 'G'])
    s.section('도입', 0, 4); s.section('A', 4, 8); s.section('B', 12, 8); s.section("A'", 20, 8)
    s.section('절정', 28, 4); s.section('끝', 32, 4)
    for b in range(36):
        s.pad_bar('choir_o', b, center=55, vel=0.55)
        s.bass_bar('sub', b, [(0, 3.9, 'r')], low=36, vel=0.65)
        if b >= 4:
            s.arp_bar('arp', b, [0, 2, 4, 2, 1, 3, 5, 3], rate=0.5, center=72, vel=0.45)
        if 12 <= b < 32:
            s.pad_bar('choir', b, center=67, vel=0.55)
        # 큰북: 느린 행진 (A부터), 절정은 몰아치기
        if 4 <= b < 32:
            s.note('taiko', s.bar(b), 0.5, 0, 0.8, freq_hz=None)
            s.note('taiko', s.bar(b) + 2.5, 0.5, 0, 0.5, freq_hz=None)
        if 20 <= b < 32:
            s.drum('kick', b, 'X... .... X.x. ....', vel=0.7)
            s.drum('hat', b, '..x. ..x. ..x. ..xx', vel=0.7)
        if b in (11, 19, 27, 31):
            s.note('timp', s.bar(b) + 2, 0.5, 'G2', 0.6)
            s.note('timp', s.bar(b) + 3, 0.5, 'G2', 0.8)
            s.note('timp', s.bar(b) + 3.5, 0.5, 'C3', 0.9)
        if b % 2 == 1:
            s.note('glass', s.bar(b) + 3, 0.2, 'G6' if b % 4 == 1 else 'Eb6', 0.5)
    s.note('wind', 0, 9 * 4, 0, 0.7)
    s.note('wind', s.bar(18), 9 * 4, 0, 0.6)
    # 헤이즈 동기: 도입에서 길게, A에서 종 노래
    motif_bell(s, 'bell', 0, 'C', 5, long=True)
    mel_a = ('C5 1.5 Db5 .5 G5 2 | Eb5 4 | F5 1 Ab5 1 C6 2 | B5 2 D6 2 | '
             'C6 1.5 Bb5 .5 G5 2 | Eb5 2 Ab5 2 | F5 1 Ab5 1 Db6 2 | B5 3 r 1')
    s.seq('bell', s.bar(4), mel_a, vel=0.7)
    # B: 높은 합창이 화음, 종은 쉬고 유리 종이 받는다
    s.seq('glass', s.bar(12), 'Eb6 2 C6 2 | D6 2 F6 2 | D6 2 Bb5 2 | G5 4 | Ab5 2 C6 2 | F6 4 | C6 2 F6 2 | D6 2 B5 2', vel=0.55)
    # A': 종 + 합창 한 옥타브 위 노래
    s.seq('bell', s.bar(20), mel_a, vel=0.65)
    s.seq('choir', s.bar(20), 'G5 4 Eb5 4 F5 4 D5 4 G5 4 Ab5 4 F5 4 G5 4', vel=0.4, vowel='u')
    # 절정 (bII Db): 합창이 크게, 종이 동기를 높게
    s.seq('bell', s.bar(28), 'F5 1.5 Ab5 .5 Db6 2 | F6 4', vel=0.6)
    motif_bell(s, 'bell', 30, 'C', 6, vel=0.5, long=True)
    for b in (4, 12, 20, 28):
        s.note('swell', s.bar(b) - 2, 2, 'G5', 0.6)
    return s


# ================================================================== 6. 전투
def combat():
    """전투: 방이 잠겼다. 132 BPM A 단조. 도입 4 · A 8 · B 8 · 반박자 8 · A' 8 · B' 8 · 끝 4 = 48마디."""
    s = Song('combat', bpm=132, bars=48, reverb=1.4, reverb_mix=0.6, target_lufs=-15.5, delay_beats=0.75, delay_fb=0.3)
    s.track('kick', 'kick', gain=-7, rev=0.03, f_start=160, f_end=48, decay=0.3, click=0.6, dirt=0.5)
    s.track('snare', 'snare', gain=-9, rev=0.25, tone=190, snap=0.85)
    s.track('clap', 'clap', gain=-13, rev=0.3)
    s.track('hat', 'hat', gain=-15, pan=0.25, rev=0.08, decay=0.03)
    s.track('ohat', 'hat', gain=-19, pan=-0.2, rev=0.1, open_=True)
    s.track('tom', 'tom', gain=-10, rev=0.25)
    s.track('crash', 'crash', gain=-14, rev=0.25)
    s.track('bass', 'saw_bass', gain=-8, duck=0.6, cutoff=420, env_amt=3.0, decay=0.09, dirt=0.5)
    s.track('stab', 'stab', gain=-11, rev=0.3, duck=0.45, cutoff=3200)
    s.track('arp', 'arp_saw', gain=-14, pan=-0.25, rev=0.2, dly=0.3, duck=0.4)
    s.track('pad', 'supersaw', gain=-15, rev=0.3, duck=0.6, cutoff=1600, attack=0.3)
    s.track('lead', 'lead', gain=-5, rev=0.25, dly=0.25, cutoff=3200, width=0.4)
    s.track('bell', 'haze_bell', gain=-7, pan=0.25, rev=0.5, dly=0.3, decay=2.5)
    s.track('riser', 'riser', gain=-15, rev=0.3)
    A = ['Am', 'F', 'Dm', 'E', 'Am', 'F', 'Bb', 'E']
    B = ['Am', 'G', 'F', 'E', 'Dm', 'F', 'Bb', 'E7']
    C = ['F', 'G', 'Am', 'Am', 'F', 'G', 'Bb', 'E']
    s.set_chords(['Am', 'Am', 'F', 'E'] + A + B + C + A + B + ['Am', 'F', 'Bb', 'E'])
    secs = [('도입', 0, 4), ('A', 4, 8), ('B', 12, 8), ('반박자', 20, 8), ("A'", 28, 8), ("B'", 36, 8), ('끝', 44, 4)]
    for sec in secs:
        s.section(*sec)
    b16 = [(i * 0.25, 0.2, 'r' if i % 4 != 3 else 'o') for i in range(16)]
    b_gallop = [(0, 0.2, 'r'), (0.5, 0.2, 'r'), (0.75, 0.2, 'r'), (1, 0.2, 'r'), (1.5, 0.2, 'o'), (1.75, 0.2, 'r'),
                (2, 0.2, 'r'), (2.5, 0.2, 'r'), (2.75, 0.2, 'r'), (3, 0.2, '5'), (3.5, 0.2, 'o'), (3.75, 0.2, 'b3')]
    for b in range(48):
        half = 20 <= b < 28
        if b < 4:
            s.drum('kick', b, 'X... X... X... X...', vel=0.8)
            s.drum('hat', b, 'x.x. x.x. x.x. x.x.' if b < 2 else 'xxxx xxxx xxxx xxxx', vel=0.6)
            s.bass_bar('bass', b, b16, low=33, vel=0.6 + b * 0.08)
            continue
        if half:
            s.drum('kick', b, 'X... .... .... ..x.')
            s.drum('snare', b, '.... .... X... ....')
            s.drum('hat', b, 'x.x. x.x. x.x. x.xo', vel=0.8)
            s.bass_bar('bass', b, [(0, 1.8, 'r'), (2.5, 0.5, 'r'), (3.0, 0.9, 'b3')], low=33, vel=0.9)
            s.pad_bar('pad', b, center=64, vel=0.6)
            for off, ln, c in s.chords_in_bar(b):
                from score import voicing
                for p in voicing(c, 67):
                    for k in (0, 1.5, 3):
                        s.note('stab', s.bar(b) + k, 0.35, p, 0.6)
        else:
            s.drum('kick', b, 'X..x ..X. X... ..x.' if b % 4 != 3 else 'X..x ..X. X.X. X.X.')
            s.drum('snare', b, '.... X... .... X..o')
            s.drum('clap', b, '.... X... .... X...', vel=0.7)
            s.drum('hat', b, 'xoxo xoxo xoxo xoxx')
            s.drum('ohat', b, '..x. ..x. ..x. ..x.', vel=0.5)
            s.bass_bar('bass', b, b_gallop if b >= 28 else b16, low=33, vel=0.9)
            if b >= 12:
                s.arp_bar('arp', b, [0, 2, 1, 3], rate=0.25, center=72, vel=0.45, accent=4)
            if 4 <= b < 12 or 28 <= b < 36:
                for off, ln, c in s.chords_in_bar(b):
                    from score import voicing
                    for p in voicing(c, 64):
                        s.note('stab', s.bar(b) + 1.5, 0.3, p, 0.55)
                        s.note('stab', s.bar(b) + 3.5, 0.3, p, 0.45)
        if b % 8 == 3:
            fill_toms(s, b, pitches=(220, 175, 140, 110), start=3.0)
    for b in (4, 12, 20, 28, 36):
        s.hit('crash', s.bar(b), 0.8)
    for b in (11, 19, 27, 43):
        s.note('riser', s.bar(b), 4, 0, 0.7)
    # 헤이즈 동기 (A): 리드가 짧게 1-b2-5-b3
    lead_a = ('A5 .75 Bb5 .75 E6 .5 C6 2 | A5 1 C6 .5 A5 .5 F5 2 | D6 1 C6 .5 D6 .5 F6 1 A5 1 | G#5 2 B5 1 E6 1 | '
              'A5 .75 Bb5 .75 E6 .5 C6 2 | C6 1 A5 .5 C6 .5 F6 2 | F6 1 D6 1 Bb5 1 D6 1 | E6 3 r 1')
    s.seq('lead', s.bar(4), lead_a.split(' | A5 .75')[0], vel=0.7)        # A는 앞 네 마디만 (뒤는 끊어치기가 받는다)
    lead_b = ('E6 1 C6 1 A5 1 C6 1 | D6 1.5 B5 .5 G5 2 | A5 1 C6 1 F6 2 | E6 1 D6 .5 C6 .5 B5 2 | '
              'F5 1 A5 1 D6 2 | C6 1 A5 1 F5 2 | D6 1 C6 .5 D6 .5 F6 2 | E6 2 G#5 2')
    s.seq('lead', s.bar(12), lead_b, vel=0.7)
    s.seq('lead', s.bar(28), lead_a, vel=0.75)
    s.seq('lead', s.bar(36), lead_b, transpose=12, vel=0.6)
    s.seq('lead', s.bar(36), lead_b, vel=0.45)
    # 반박자 구간: 헤이즈 종이 동기
    motif_bell(s, 'bell', 22, 'A', 5, long=True)
    s.seq('bell', s.bar(26), 'D6 1.5 F6 .5 Bb5 2 | G#5 4', vel=0.6)
    return s


# ================================================================== 7. 보스 (문지기·크래셔)
def boss():
    """보스: 무겁게 짓누른다. 140 BPM E 단조(F 프리지안 색). 도입 4 · A 8 · B 8 · A2 8 · 쉼 8 · A3 8 · B2 8 · 끝 4 = 56마디."""
    s = Song('boss', bpm=140, bars=56, reverb=1.8, reverb_mix=0.7, target_lufs=-13.5, delay_beats=0.75, delay_fb=0.3)
    s.track('kick', 'kick', gain=-7, rev=0.03, f_start=170, f_end=42, decay=0.32, click=0.7, dirt=0.9)
    s.track('snare', 'snare', gain=-9, rev=0.35, tone=165, decay=0.3, snap=0.9)
    s.track('clap', 'clap', gain=-13, rev=0.35)
    s.track('hat', 'hat', gain=-16, pan=0.25, rev=0.1, decay=0.03)
    s.track('ride', 'hat', gain=-19, pan=-0.25, rev=0.15, open_=True, tone=6000)
    s.track('tom', 'tom', gain=-9, rev=0.3, decay=0.6)
    s.track('boom', 'boom', gain=-9, rev=0.4)
    s.track('anvil', 'anvil', gain=-15, pan=0.3, rev=0.4)
    s.track('crash', 'crash', gain=-14, rev=0.3)
    s.track('bass', 'reese', gain=-8, duck=0.6, cutoff=650, dirt=1.6)
    s.track('brass', 'brass', gain=-9, rev=0.35, duck=0.35, cutoff=800)
    s.track('strings', 'supersaw', gain=-13, rev=0.4, duck=0.5, cutoff=1300, attack=0.25, detune=20)
    s.track('lead', 'lead', gain=-5, pan=0.05, rev=0.3, dly=0.2, cutoff=2200, width=0.5)
    s.track('bell', 'haze_bell', gain=-7, pan=-0.2, rev=0.5, dly=0.3)
    s.track('riser', 'riser', gain=-15, rev=0.3)
    A = ['Em', 'Em', 'C', 'D', 'Em', 'Em', 'F', 'B']
    B = ['Am', 'Em', 'C', 'B', 'Am', 'Em', 'F', 'B7']
    BR = ['C', 'D', 'Em', 'Em', 'C', 'D', 'F', 'F']
    s.set_chords(['Em', 'Em', 'F', 'F'] + A + B + A + BR + A + B + ['Em', 'Em', 'F', 'B'])
    secs = [('도입', 0, 4), ('A', 4, 8), ('B', 12, 8), ('A2', 20, 8), ('쉼', 28, 8), ('A3', 36, 8), ('B2', 44, 8), ('끝', 52, 4)]
    for sec in secs:
        s.section(*sec)
    chug = [(0, 0.2, 'r'), (0.25, 0.2, 'r'), (0.75, 0.2, 'r'), (1.5, 0.2, 'r'), (2, 0.2, 'r'), (2.25, 0.2, 'r'),
            (2.75, 0.2, 'b2'), (3.5, 0.4, 'r')]
    for b in range(56):
        brk = 28 <= b < 36
        if b < 4:
            s.note('boom', s.bar(b), 1, 0, 0.9, freq_hz=None)
            s.drum('tom', b, 'x... ..x. x... x.xx' if b < 3 else 'x.x. x.x. xxxx xxxx', freq_hz=None)
            s.bass_bar('bass', b, [(0, 3.8, 'r')], low=28, vel=0.7)
            continue
        if brk:
            s.pad_bar('strings', b, center=60, vel=0.6)
            s.bass_bar('bass', b, [(0, 1.8, 'r'), (2, 1.8, 'r')], low=28, vel=0.7)
            s.drum('kick', b, 'X... .... X... ....' if b < 32 else 'X... ..X. X... X.X.', vel=0.8)
            if b >= 32:
                s.drum('snare', b, '.... .... X... ....')
            s.drum('ride', b, 'x... x... x... x...', vel=0.6)
            continue
        s.drum('kick', b, 'X.X. ..X. X.X. ..X.' if b % 4 != 3 else 'X.X. ..X. XXXX XXXX')
        s.drum('snare', b, '.... X... .... X...')
        s.drum('clap', b, '.... X... .... X...', vel=0.6)
        s.drum('hat', b, 'xxxx xxxx xxxx xxxx' if b >= 36 else 'x.x. x.x. x.x. x.x.')
        s.drum('ride', b, 'x... x... x... x...', vel=0.5)
        s.bass_bar('bass', b, chug, low=28, vel=0.9)
        if b % 2 == 0:
            s.hit('anvil', s.bar(b) + 2.75, 0.6)
        if b % 8 == 0:
            s.note('boom', s.bar(b), 1, 0, 0.8, freq_hz=None)
        if (12 <= b < 20) or b >= 44:
            s.pad_bar('strings', b, center=64, vel=0.55)
        # 금관 끊어치기: 마디 첫 박과 '한 박 반'
        for off, ln, c in s.chords_in_bar(b):
            from score import voicing
            for p in voicing(c, 55):
                s.note('brass', s.bar(b), 0.4, p, 0.7)
                s.note('brass', s.bar(b) + 1.5, 0.3, p, 0.55)
        if b % 8 == 7:
            fill_toms(s, b, pitches=(196, 147, 110, 82), start=2.0)
    for b in (4, 12, 20, 36, 44):
        s.hit('crash', s.bar(b), 0.9)
    for b in (27, 35, 43):
        s.note('riser', s.bar(b), 4, 0, 0.8)
    # 헤이즈 동기: 도입에서 종, A2·A3에서 리드가 크게
    motif_bell(s, 'bell', 0, 'E', 5, long=True)
    s.seq('bell', s.bar(2), 'F5 1.5 E5 .5 C6 2 | A5 4', vel=0.6)
    lead_a = ('E5 .75 F5 .75 B5 .5 G5 2 | E5 1.5 D5 .5 E5 1 G5 1 | G5 1 E5 1 C6 2 | D6 1 C6 .5 A5 .5 F#5 2 | '
              'E5 .75 F5 .75 B5 .5 G5 2 | B5 1 A5 .5 G5 .5 E5 2 | F5 1 A5 1 C6 1 F6 1 | D#6 3 r 1')
    s.seq('lead', s.bar(20), lead_a, vel=0.7)
    s.seq('lead', s.bar(36), lead_a, transpose=12, vel=0.55)
    s.seq('lead', s.bar(36), lead_a, vel=0.6)
    lead_b = ('A5 2 C6 1 E6 1 | B5 2 G5 2 | G5 1 C6 1 E6 2 | D#6 4 | '
              'A5 2 C6 1 E6 1 | G5 1 B5 1 E6 2 | F6 2 C6 2 | B5 2 D#6 2')
    s.seq('lead', s.bar(44), lead_b, vel=0.65)
    s.seq('bell', s.bar(28), 'E5 1.5 D5 .5 G5 2 | F#5 2 A5 2 | E5 1.5 F5 .5 B5 2 | G5 4 | '
          'E6 1.5 D6 .5 C6 2 | D6 2 F#6 2 | F6 1.5 E6 .5 C6 2 | A5 4', vel=0.6)
    return s


# ================================================================== 8. 아크·헤이즈 심장
def ark():
    """마지막 보스: 헤이즈 전부가 덮쳐 온다. 120 BPM D 프리지안(D-Eb). 64마디:
    도입 4 · A 8 · B 8 · A2 8 · 무너짐 8 · 절정 8 · B2 8 · A3 8 · 끝 4."""
    s = Song('ark', bpm=120, bars=64, reverb=3.0, reverb_mix=0.9, target_lufs=-14.5, delay_beats=0.75, delay_fb=0.35)
    s.track('kick', 'kick', gain=-7, rev=0.05, f_start=160, f_end=40, decay=0.4, click=0.6, dirt=0.8)
    s.track('snare', 'snare', gain=-9, rev=0.45, tone=160, decay=0.35, snap=0.9)
    s.track('hat', 'hat', gain=-16, pan=0.25, rev=0.1, decay=0.03)
    s.track('boom', 'boom', gain=-8, rev=0.5)
    s.track('timp', 'timpani', gain=-10, rev=0.45)
    s.track('tom', 'tom', gain=-10, rev=0.35, decay=0.6)
    s.track('crash', 'crash', gain=-14, rev=0.4)
    s.track('bass', 'reese', gain=-9, duck=0.55, cutoff=550, dirt=1.2)
    s.track('sub', 'sub', gain=-11, duck=0.5, eq=(('lp', 160),))
    s.track('organ', 'organ', gain=-12, rev=0.5, duck=0.3)
    s.track('choir', 'choir', gain=-8, rev=0.55, duck=0.25, vowel='a', attack=0.4)
    s.track('choir_hi', 'choir', gain=-7, rev=0.6, vowel='o', attack=0.3)
    s.track('brass', 'brass', gain=-10, rev=0.4, duck=0.3, cutoff=700)
    s.track('arp', 'arp_saw', gain=-14, pan=0.25, rev=0.3, dly=0.35, duck=0.4, cutoff=1500)
    s.track('bell', 'haze_bell', gain=-5, pan=-0.15, rev=0.6, dly=0.35, decay=3.5)
    s.track('riser', 'riser', gain=-15, rev=0.3)
    s.track('swell', 'reverse_swell', gain=-14, rev=0.5)
    A = ['Dm', 'Eb', 'Dm', 'C', 'Bb', 'C', 'Eb', 'A']
    B = ['Gm', 'Eb', 'Bb', 'C', 'Gm', 'Eb', 'Bb', 'A7']
    COL = ['Bb', 'C', 'Dm', 'Dm', 'Bb', 'C', 'Eb', 'Eb']
    CL = ['Dm', 'Eb', 'Dm', 'Eb', 'Bb', 'C', 'Eb', 'A']
    s.set_chords(['Dm', 'Dm', 'Eb', 'Eb'] + A + B + A + COL + CL + B + A + ['Dm', 'Eb', 'Dm', 'A'])
    secs = [('도입', 0, 4), ('A', 4, 8), ('B', 12, 8), ('A2', 20, 8), ('무너짐', 28, 8), ('절정', 36, 8),
            ('B2', 44, 8), ('A3', 52, 8), ('끝', 60, 4)]
    for sec in secs:
        s.section(*sec)
    for b in range(64):
        col, climax = 28 <= b < 36, 36 <= b < 44
        s.pad_bar('organ', b, center=57, vel=0.6 if not col else 0.75)
        if b >= 4 and not (col and b < 32):
            s.pad_bar('choir', b, center=62, vel=0.6 if not climax else 0.75)
        if b < 4:
            if b % 2 == 0:
                s.note('boom', s.bar(b), 1, 0, 0.9, freq_hz=None)
            s.bass_bar('sub', b, [(0, 3.9, 'r')], low=26, vel=0.7)
            s.note('timp', s.bar(b) + 3, 0.5, 'D2', 0.5 + 0.1 * b)
            s.note('timp', s.bar(b) + 3.5, 0.5, 'D2', 0.6 + 0.1 * b)
            continue
        if col:
            s.bass_bar('sub', b, [(0, 3.9, 'r')], low=26, vel=0.7)
            if b >= 32:
                s.drum('timp', b, 'x... ..x. x... xxxx', vel=0.7, freq_hz=None)
                s.drum('kick', b, 'X... X... X... X...', vel=0.5 + 0.1 * (b - 32))
            continue
        # 반박자 큰 북 (A·B), 절정과 A3는 두 배로
        dense = climax or b >= 52
        s.drum('kick', b, 'X... ...x X.x. ....' if not dense else 'X..x X... X.xX ..X.')
        s.drum('snare', b, '.... .... X... ....' if not dense else '.... X... .... X...')
        s.drum('hat', b, 'x.x. x.x. x.x. x.x.' if not dense else 'xxxx xxxx xxxx xxxx', vel=0.8)
        s.bass_bar('bass', b, [(0, 0.45, 'r'), (0.5, 0.45, 'r'), (1, 0.45, 'o'), (1.5, 0.45, 'r'), (2, 0.45, 'r'),
                               (2.5, 0.45, 'b2'), (3, 0.45, 'r'), (3.5, 0.45, 'o')], low=26, vel=0.85)
        s.bass_bar('sub', b, [(0, 1.9, 'r'), (2, 1.9, 'r')], low=26, vel=0.6)
        if b >= 20:
            s.arp_bar('arp', b, [0, 1, 2, 1, 3, 2, 1, 2], rate=0.25, center=69, vel=0.45, accent=4)
        if b % 8 == 0:
            s.note('boom', s.bar(b), 1, 0, 0.9, freq_hz=None)
        if b % 8 == 7:
            fill_toms(s, b, pitches=(175, 131, 98, 73), start=2.0)
        if climax or (44 <= b < 52):
            for off, ln, c in s.chords_in_bar(b):
                from score import voicing
                for p in voicing(c, 55):
                    s.note('brass', s.bar(b) + off, ln * 0.6, p, 0.6)
    for b in (4, 12, 20, 36, 44, 52):
        s.hit('crash', s.bar(b), 0.9)
    for b in (11, 19, 35, 51):
        s.note('riser', s.bar(b), 4, 0, 0.8)
    s.note('swell', s.bar(28) - 2, 2, 'D5', 0.7)
    # 헤이즈 동기: 처음부터 끝까지 이 곡의 중심
    motif_bell(s, 'bell', 0, 'D', 5, long=True)
    s.seq('bell', s.bar(2), 'Eb5 1.5 D5 .5 Bb5 2 | G5 4', vel=0.6)
    mel_a = ('D5 1.5 Eb5 .5 A5 2 | G5 2 Bb5 2 | A5 1 F5 1 D5 2 | E5 2 G5 2 | '
             'D5 1 F5 1 Bb5 2 | C6 1 G5 1 E5 2 | Eb5 1.5 F5 .5 G5 2 | C#5 4')
    s.seq('bell', s.bar(4), mel_a, vel=0.7)
    s.seq('choir_hi', s.bar(12), 'Bb5 4 G5 4 F5 4 E5 4 D5 4 Eb5 4 F5 4 E5 4', vel=0.55)
    s.seq('bell', s.bar(20), mel_a, transpose=12, vel=0.55)
    s.seq('bell', s.bar(20), mel_a, vel=0.6)
    # 무너짐: 종이 혼자 동기를 낮게, 합창이 숨처럼
    s.seq('bell', s.bar(28), 'D5 1.5 C5 .5 F5 2 | E5 4', vel=0.6)
    motif_bell(s, 'bell', 30, 'D', 4, long=True)
    s.seq('choir_hi', s.bar(32), 'F5 4 | G5 4 | G5 4 | Bb5 4', vel=0.6)
    # 절정: 금관이 동기를 크게, 합창 높게
    s.seq('choir_hi', s.bar(36), 'D6 1.5 Eb6 .5 A6 2 | G6 4 | F6 2 A6 2 | Bb6 4 | F6 4 | G6 4 | G6 2 Bb6 2 | A6 4', vel=0.65)
    s.seq('bell', s.bar(36), 'A5 1.5 Bb5 .5 D6 2 | Bb5 4 | A5 1.5 F5 .5 D6 2 | G5 4 | F5 1.5 D5 .5 Bb5 2 | G5 2 E5 2 | G5 1.5 Bb5 .5 Eb6 2 | C#6 4', transpose=12, vel=0.55)
    s.seq('choir_hi', s.bar(44), 'D6 4 Bb5 4 D6 4 E6 4 D6 4 Bb5 4 F6 4 E6 4', vel=0.5)
    s.seq('bell', s.bar(52), mel_a, vel=0.65)
    return s


SONGS = {'title': title, 'hideout': hideout, 'explore': explore, 'factory': factory, 'tower': tower,
         'combat': combat, 'boss': boss, 'ark': ark}
