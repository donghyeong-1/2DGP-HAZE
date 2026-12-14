"""최종 보스 실험체 N-00 원형의 곡 《첫 번째 (The First)》 (Z1, 2026-12-14).

한 악보를 세 판으로 굽는다. 조·빠르기·마디가 같고 길이가 표본 단위까지 같아서, 페이즈가 바뀌면 게임이 같은 자리에서
다음 판으로 넘어간다(src/assets.py play_music, 같은 무리의 곡).
- 1페이즈: 낮고 긴장된 바탕. 심장 박동 같은 낮은 북, 첼로가 주제를 낮게, 결정 튕김이 헤이즈 동기, 합창 허밍, 바람.
- 2페이즈(동료를 부르고 위에서 지휘): + 철문 북 합주, 8분음표 베이스, 모루 2·4박, 16분음표 쇳소리, 현악 끊기, 금관이 주제.
- 3페이즈(해방, 한계까지): + 4박 킥, 스네어(갑옷 깨짐), 열린 하이햇, 높은 리드와 합창이 주제, 심벌+유리, 상승음.

C 단조 + 프리지안 b2(Db), 128 BPM, 52마디(97.5초). 동기는 v3 공통의 헤이즈 동기 1-b2-5-b3(C-Db-G-Eb).
N-00은 '첫 번째' 실험체라 동기를 가장 날것 그대로(원형) 쓴다. 끝 곡(쓰러진 뒤)은 같은 동기를 장조 1-2-5-3으로 푼다.
선율은 이 파일에서 새로 썼다(다른 곡에서 따오지 않음).

구간: 도입 4 · A 8 · A2 8 · B 8 · 숨 4 · 절정 C 8 · A3 8 · 넘김 4 (넘김이 도입의 첫 박으로 떨어진다)
"""
import numpy as np

import dsp
import score
from score import Song, chord, voicing, bass_note, seed_of
import instruments as I
import kit as K

BPM = 128
BARS = 52
SECTIONS = [('도입', 0, 4), ('A', 4, 8), ('A2', 12, 8), ('B', 20, 8), ('숨', 28, 4), ('절정', 32, 8), ('A3', 40, 8), ('넘김', 48, 4)]
INTRO = ['Cm', 'Cm', 'Db', 'G']
A = ['Cm', 'Db', 'Cm', 'Ab', 'Fm', 'Db', 'Gsus4 G', 'G']
A2 = ['Cm', 'Db', 'Cm', 'Ab', 'Fm', 'Ab', 'Db', 'G']
B = ['Ab', 'Bb', 'Gm', 'Cm', 'Ab', 'Bb', 'Db', 'Db']
BR = ['Cm', 'Db', 'Cm', 'Db']
C = ['Cm', 'Ab', 'Db', 'G', 'Cm', 'Ab', 'Db', 'Db G']
TURN = ['Ab', 'Db', 'G', 'G']
PROG = INTRO + A + A2 + B + BR + C + A + TURN

THEME_A = ('C5 1.5 Db5 .5 G4 2 | Eb5 1 F5 .5 Eb5 .5 Db5 2 | C5 1.5 Eb5 .5 G5 2 | Ab5 1 G5 .5 F5 .5 Eb5 2 | '
           'F5 1.5 Eb5 .5 C5 2 | Db5 1 Eb5 .5 F5 .5 Ab5 2 | G5 2 F5 1 D5 1 | B4 3 r 1')
THEME_A2 = ('C5 1.5 Db5 .5 G4 2 | Eb5 1 F5 .5 Eb5 .5 Db5 2 | C5 1.5 Eb5 .5 G5 2 | Ab5 1 G5 .5 F5 .5 Eb5 2 | '
            'F5 1.5 Eb5 .5 C5 2 | C5 1 Eb5 .5 F5 .5 Ab5 2 | F5 1 Eb5 1 Db5 1 C5 1 | B4 2 D5 1 G4 1')
THEME_B = ('Eb5 2 C5 1 Ab4 1 | D5 3 F5 1 | G5 2 F5 1 D5 1 | Eb5 4 | C5 2 Eb5 1 Ab5 1 | G5 2 F5 1 D5 1 | '
           'F5 2 Eb5 1 Db5 1 | C5 4')
THEME_C = ('G5 1 C6 1 Db6 .5 C6 .5 G5 1 | Eb6 2 C6 1 Ab5 1 | Db6 1.5 F6 .5 Ab5 2 | G5 2 B5 1 D6 1 | '
           'Eb6 1.5 D6 .5 C6 2 | C6 1 Eb6 1 Ab5 2 | F5 1 Ab5 1 Db6 2 | C6 2 B5 2')

# 화음 뿌리 -> 헤이즈 동기를 그 화음 위에 (조 안의 음으로): 1 - 위 이웃 - 5 - 3
MOTIF = {'C': ('C', 'Db', 'G', 'Eb'), 'Db': ('Db', 'Eb', 'Ab', 'F'), 'Ab': ('Ab', 'Bb', 'Eb', 'C'), 'F': ('F', 'G', 'C', 'Ab'),
         'G': ('G', 'Ab', 'D', 'B'), 'Bb': ('Bb', 'C', 'F', 'D')}
PC = {'C': 0, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}


def motif_pitches(sym, low=60):
    """화음 sym 위 헤이즈 동기 네 음 (low 이상, 오름이 아니라 동기 차례대로)."""
    root = sym.split('/')[0]
    for q in ('sus4', 'm', '7'):
        if root.endswith(q) and root[:-len(q)] in MOTIF:
            root = root[:-len(q)]
    names = MOTIF.get(root, MOTIF['C'])
    out = []
    for nm in names:
        p = PC[nm]
        while p < low:
            p += 12
        out.append(p)
    return out


class Layered(Song):
    """페이즈마다 켜는 트랙과 크기가 다른 곡. track(..., phases={1: 0, 2: -2, 3: None}) = 그 페이즈의 크기 보정(LU), None이면 끔."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.phase_gain = {}
        self.inst_fn = {}
        self.beds = {}
        self.haas = {}

    def track2(self, name, fn, gain, phases, pan=0.0, rev=0.15, dly=0.0, duck=0.0, eq=(), haas=0.0, human=True, **kw):
        self.tracks[name] = dict(inst=fn, gain=gain, pan=pan, rev=rev, dly=dly, duck=duck, eq=eq, human=human, kw=kw)
        self.events.setdefault(name, [])
        self.phase_gain[name] = phases
        self.haas[name] = haas

    def bed(self, name, x, gain, phases, rev=0.1, eq=()):
        """미리 그린 긴 소리(바람)를 트랙으로."""
        self.tracks[name] = dict(inst=None, gain=gain, pan=0.0, rev=rev, dly=0.0, duck=0.0, eq=eq, human=False, kw={})
        self.events.setdefault(name, [])
        self.beds[name] = x
        self.phase_gain[name] = phases
        self.haas[name] = 0.0

    def _track_audio(self, name, L, T, rng):
        tr = self.tracks[name]
        if name in self.beds:
            x = dsp.fold(self.beds[name], L)
        else:
            buf = np.zeros((2, L + T))
            for beat, beats, p, vel, kw in self.events[name]:
                start_s = self.sec(beat)
                if tr['human'] and self.humanize:
                    start_s += rng.uniform(-1, 1) * self.humanize
                    vel = vel * rng.uniform(0.93, 1.04)
                dur_s = max(0.01, self.sec(beat + beats) - self.sec(beat))
                freq = float(dsp.midi_hz(p)) if p else 0.0
                args = dict(tr['kw'])
                spread = args.pop('_pan_spread', 0.0)
                args.update({k: v for k, v in kw.items() if k != 'pan'})
                fz = args.pop('freq_hz', None)
                if fz:
                    freq = float(fz)
                w = tr['inst'](freq, dur_s, vel, rng, **args)
                if w.ndim == 1:
                    pp = kw.get('pan', tr['pan'] + (rng.uniform(-spread, spread) if spread else 0.0))
                    gl, gr = dsp.pan_gains(pp)
                    w = np.stack([w * gl, w * gr]) * np.sqrt(2)
                elif tr['pan']:
                    gl, gr = dsp.pan_gains(tr['pan'])
                    w = np.stack([w[0] * gl, w[1] * gr]) * np.sqrt(2)
                i = int(round(start_s * dsp.SR)) % L
                m = min(w.shape[1], L + T - i)
                buf[:, i:i + m] += w[:, :m]
            x = dsp.fold(buf, L)
        if self.haas[name]:
            x = np.stack([x[0], np.roll(x[1], int(self.haas[name] * dsp.SR))])
        for e in tr['eq']:
            x = dsp.circ_eq(x, *e)
        lk = dsp.loudness(x)
        if lk > -69:
            x = x * dsp.db(-20.0 + tr['gain'] - lk)
        return x

    def _duck_times(self, phase):
        src = {1: 'pulse', 2: 'drum', 3: 'kick'}[phase]
        return [self.sec(e[0]) for e in self.events.get(src, [])]

    def _duck(self, L, depth, times, release=0.2):
        g = np.ones(L)
        n = int(release * 3 * dsp.SR)
        t = np.arange(n) / dsp.SR
        curve = 1 - depth * np.clip(t / 0.004, 0, 1) * np.exp(-t / release)
        for ts in times:
            i = int(round(ts * dsp.SR)) % L
            idx = (np.arange(n) + i) % L
            g[idx] = np.minimum(g[idx], curve)
        return g

    def render_phases(self, targets):
        """targets: {페이즈: 목표 LUFS}. 트랙은 한 번만 그리고(같은 난수 -> 세 판의 박이 표본까지 같다) 페이즈마다 섞는다."""
        L = self.length
        T = int(score.TAIL_SEC * dsp.SR)
        rng = self.rng
        audio = {name: self._track_audio(name, L, T, rng) for name in self.tracks}
        ir = dsp.reverb_ir(np.random.default_rng(seed_of(self.name + ':ir')), seconds=self.reverb, width=1.5)
        out = {}
        self.stems = audio
        for ph, lufs in targets.items():
            dry = np.zeros((2, L))
            rev_in = np.zeros((2, L))
            dly_in = np.zeros((2, L))
            times = self._duck_times(ph)
            for name, x in audio.items():
                g = self.phase_gain[name].get(ph)
                if g is None:
                    continue
                tr = self.tracks[name]
                y = x * dsp.db(g)
                if tr['duck']:
                    y = y * self._duck(L, tr['duck'], times)
                dry += y
                rev_in += y * tr['rev']
                dly_in += y * tr['dly']
            wet = dsp.stereo_reverb(dsp.circ_eq(rev_in, 'hp', 180), ir) * self.reverb_mix
            echo = dsp.pingpong_delay(dly_in, self.delay_beats * self.beat_sec, self.delay_fb)
            echo_rev = dsp.stereo_reverb(echo * 0.3, ir) * self.reverb_mix
            mix = dry + wet + echo + echo_rev
            mix = dsp.circ_eq(mix, 'hp', 26, 0.7)
            mix = dsp.circ_eq(mix, 'peak', 300, 0.8, -2.0)        # 진흙 덜기
            mix = dsp.circ_eq(mix, 'hs', 6000, 0.7, 3.0)          # 공기 (옛 곡은 8kHz 위가 2% 아래로 어두웠다)
            for _ in range(2):
                gg = dsp.db(lufs - dsp.loudness(mix))
                mix = dsp.limiter(mix * gg, ceiling_db=-2.8)          # Vorbis로 줄이면 최고값이 1dB 남짓 솟는다
            out[ph] = mix
        return out


ALL = {1: 0.0, 2: 0.0, 3: 0.0}


def build():
    s = Layered('origin', bpm=BPM, bars=BARS, reverb=3.2, reverb_mix=0.85, delay_beats=0.75, delay_fb=0.32)
    rng = np.random.default_rng(seed_of('origin:bed'))
    s.set_chords(PROG)
    for sec in SECTIONS:
        s.section(*sec)

    # ---------------------------------------------------------------- 트랙 (크기는 소리 날 때 LU, 기준 -20 LUFS)
    s.track2('pulse', I.kick, -8, {1: 0, 2: -3, 3: -6}, rev=0.08, f_start=95, f_end=40, sweep=0.06, decay=0.55, click=0.05, dirt=0.5)
    s.track2('drum', K.iron_drum, -8, {1: None, 2: 0, 3: -1}, rev=0.35, decay=0.5)
    s.track2('drum_lo', K.iron_drum, -11, {1: -4, 2: -1, 3: -2}, rev=0.3, pitch=48.0, decay=0.7, door=0.4)
    s.track2('kick', I.kick, -6, {1: None, 2: None, 3: 0}, rev=0.04, f_start=180, f_end=46, sweep=0.035, decay=0.34, click=1.4, dirt=1.0)
    s.track2('snare', K.snare_iron, -6, {1: None, 2: None, 3: 0}, rev=0.4)
    s.track2('anvil', K.sample, -10, {1: None, 2: 0, 3: -1}, pan=0.35, rev=0.45, mat='anvil', base_hz=1530.0, jitter=6)
    s.track2('tick', K.sample, -13, {1: -8, 2: 0, 3: 0}, rev=0.15, mat='gate', hp_hz=2500, cut=0.12, _pan_spread=0.5)
    s.track2('hat', I.hat, -12, {1: None, 2: None, 3: 0}, pan=-0.3, rev=0.15, open_=True, tone=7000, decay=0.12)
    s.track2('blade', K.sample, -13, {1: None, 2: 0, 3: 0}, rev=0.35, mat='bladewood', jitter=40, _pan_spread=0.7)
    s.track2('chain', K.sample, -12, {1: -2, 2: 0, 3: 0}, rev=0.45, mat='chain', jitter=60, _pan_spread=0.8)
    s.track2('boomhit', K.iron_boom, -7, {1: -3, 2: 0, 3: 0}, rev=0.5)
    s.track2('thunder', K.sample, -12, {1: 0, 2: -1, 3: -2}, rev=0.3, mat='thunder', jitter=0, lp_hz=5000)
    s.track2('suck', K.sample, -14, {1: None, 2: 0, 3: 0}, rev=0.25, mat='blastroll', reverse=True, jitter=0)
    s.track2('crash', K.crash_glass, -9, {1: None, 2: -5, 3: 0}, rev=0.35)
    s.track2('riser', I.riser, -16, {1: None, 2: -4, 3: 0}, rev=0.3)

    s.track2('drone', K.low_drone, -13, {1: 0, 2: -4, 3: -6}, duck=0.5, eq=(('lp', 220),))
    s.track2('bass', K.bass_iron, -10, {1: None, 2: 0, 3: 0}, duck=0.8, eq=(('hp', 38),))
    s.track2('choir', I.choir, -11, {1: 0, 2: -1, 3: -1}, rev=0.6, duck=0.2, vowel='u', attack=0.6, voices=6)
    s.track2('strings', K.strings, -12, {1: None, 2: 0, 3: 0}, rev=0.5, duck=0.35, haas=0.011)
    s.track2('spic', K.spiccato, -14, {1: None, 2: 0, 3: 0}, rev=0.3, duck=0.3)
    s.track2('crystal', K.crystal, -13, {1: 0, 2: -5, 3: None}, rev=0.55, dly=0.35, _pan_spread=0.6)
    s.track2('cello', K.cello_ens, -8, {1: 0, 2: None, 3: None}, rev=0.45)
    s.track2('brass', I.brass, -9, {1: None, 2: 0, 3: -3}, rev=0.45, cutoff=850, haas=0.008)
    s.track2('lead', I.supersaw, -8, {1: None, 2: None, 3: 0}, rev=0.4, dly=0.25, voices=7, detune=11, cutoff=3800,
             attack=0.03, release=0.5, sustain=0.9)
    s.track2('choir_hi', I.choir, -10, {1: None, 2: None, 3: 0}, rev=0.6, vowel='a', attack=0.25, voices=6)
    s.track2('bell', I.haze_bell, -10, {1: 0, 2: -1, 3: -2}, pan=-0.2, rev=0.6, dly=0.4, decay=4.0)
    s.bed('wind', K.wind_bed(s.length + 0, rng), -17, {1: 0, 2: -3, 3: -5}, rev=0.05, eq=(('hp', 120),))

    sec_start = {lab: b for lab, b, _ in SECTIONS}
    in_sec = {}
    for lab, b0, n in SECTIONS:
        for b in range(b0, b0 + n):
            in_sec[b] = lab
    downbeats = [0, 4, 12, 20, 32, 40]

    for b in range(BARS):
        lab = in_sec[b]
        k = b - sec_start[lab]                         # 구간 안 몇째 마디
        last = (k == {'도입': 4, '숨': 4, '넘김': 4}.get(lab, 8) - 1)
        br = lab == '숨'
        # ---- 심장 박동 (모든 페이즈 바탕): 한 마디에 한 번 '쿵-쿵'
        if not (lab == '넘김' and k == 3):
            s.hit('pulse', s.bar(b), 1.0)
            s.hit('pulse', s.bar(b) + 0.5, 0.7)
            if lab in ('절정', 'A3', 'B') and k % 2 == 1:
                s.hit('pulse', s.bar(b) + 2.5, 0.6)
        # ---- 낮은 철문 북: 1페이즈에도 두 마디마다 (멀리서)
        if not br and (k % 2 == 0 or lab in ('절정', '넘김')):
            s.hit('drum_lo', s.bar(b), 0.95)
        if not br and lab != '도입':
            s.hit('drum_lo', s.bar(b) + 2.75, 0.6)
        # ---- 철문 북 합주 (2·3페이즈)
        if lab == '도입':
            if k >= 2:
                s.drum('drum', b, 'X...x...X...x.x.' if k == 2 else 'X.x.X.x.XxXxXXXX')
        elif br:
            if k == 3:
                s.drum('drum', b, '........X.x.XxXX', vel=0.8)
        elif last or (lab == '넘김' and k >= 2):
            s.drum('drum', b, 'X.x.X.xxX.xxXXXX')
        elif lab == '절정':
            s.drum('drum', b, 'X..x..X.X.x.X..x')
        elif lab == 'B' and k < 6:
            s.drum('drum', b, 'X.......x.......' if k % 2 == 0 else 'X.....x.....x...', vel=0.85)
        elif lab == 'A2':
            s.drum('drum', b, 'X.xx..x.X.xx..x.' if k % 2 == 0 else 'X.xx..x.X.x.X.xx')
        else:
            s.drum('drum', b, 'X..x..x.X...x.x.' if k % 2 == 0 else 'X..x..x.X.x...x.')
        # ---- 3페이즈 킥·스네어·하이햇
        if not br and lab != '도입':
            if lab == 'B':                                  # B: 반 박자로 가라앉는다 (같은 페이즈 안에서도 편성이 바뀌게)
                s.drum('kick', b, 'X.........X.....' if k % 2 == 0 else 'X.....x...X.....')
            else:
                s.drum('kick', b, 'X...X...X...X..x' if lab == '절정' else ('X...X...X..xX...' if k % 2 else 'X...X...X...X...'))
            if last:
                s.drum('snare', b, '....X.......XxXX')
            else:
                s.drum('snare', b, '....X.......X...' if k % 4 != 3 else '....X.......X..o')
            s.drum('hat', b, 'xxxx xxXx xxxx xXxx' if lab == 'B' else '..x...x...x...x.', vel=0.6 if lab == 'B' else 1.0)
        elif lab == '도입' and k == 3:
            s.drum('snare', b, '........x.x.XXXX', vel=0.8)
        # ---- 모루 2·4박, 16분 쇳소리, 검날 장식 (2·3페이즈)
        if not br and lab != '도입':
            s.drum('anvil', b, '....x.......x...', freq_hz=1568.0)       # G6 근처
            if k % 4 == 3:
                s.hit('anvil', s.bar(b) + 3.5, 0.55, freq_hz=1661.0)    # Ab6
            s.drum('tick', b, 'xoxo xoxx xoxo xoXo' if lab == '절정' else 'x.xo x.xo x.xo x.xx')
            if k % 2 == 1:
                s.hit('blade', s.bar(b) + 3.5, 0.8)
        # ---- 사슬: 4마디마다 끝 박 (모든 페이즈), 숨 구간은 끌기
        if k % 4 == 3 and not br:
            s.hit('chain', s.bar(b) + 3.0, 0.9)
        # ---- 구간 첫 박의 큰 울림, 천둥, 심벌, 빨려 드는 소리, 상승음
        if lab == '절정' and k == 4:
            s.hit('crash', s.bar(b), 0.8)
        if b in downbeats:
            s.hit('boomhit', s.bar(b), 1.0)
            s.hit('crash', s.bar(b), 1.0 if b in (0, 32) else 0.75)
        if b in (0, 28):
            s.hit('thunder', s.bar(b), 1.0)
        if b in (4, 12, 20, 32, 40, 0):
            s.hit('suck', s.bar(b) - 2.8 / s.beat_sec, 0.9)               # 거꾸로 돌린 폭음(2.8초)이 첫 박에서 끝난다
        if b in (31, 51):
            s.note('riser', s.bar(b), 4, None, 0.9)

        # ---- 화음: 바닥 지속음, 합창 허밍, 현악
        for off, ln, c in s.chords_in_bar(b):
            r = bass_note(c, 24)
            s.note('drone', s.bar(b) + off, ln, r, 0.9)
            s.note('drone', s.bar(b) + off, ln, r + 12, 0.35)
            for p in voicing(c, 55):
                s.note('choir', s.bar(b) + off, ln * 0.98, p, 0.7 if not br else 0.85)
            if not br and lab != '도입':
                for p in voicing(c, 64, spread=True):
                    s.note('strings', s.bar(b) + off, ln * 0.97, p, 0.7 if lab != '절정' else 0.85)
        # ---- 베이스 8분음표 (2·3페이즈), 숨 구간은 쉼
        if lab == 'B' and k < 6:                         # B: 베이스가 길게 (가라앉았다가 끝 두 마디에서 다시 달린다)
            s.bass_bar('bass', b, [(0, 1.4, 'r'), (1.5, .3, 'r'), (2, 1.9, 'r')], low=31, vel=0.85)
        elif not br and lab != '도입':
            gallop = [(0, .3, 'r'), (.5, .3, 'r'), (1, .3, 'o'), (1.5, .3, 'r'), (2, .3, 'r'), (2.5, .3, '5'), (3, .3, 'o'), (3.5, .3, 'r')]
            if lab == '절정':
                gallop = [(0, .5, 'r'), (.75, .2, 'r'), (1, .4, 'o'), (1.5, .2, 'r'), (1.75, .2, 'r'), (2, .4, 'r'),
                          (2.5, .4, '5'), (2.75, .2, 'r'), (3, .4, 'o'), (3.5, .4, 'r')]
            s.bass_bar('bass', b, gallop, low=31, vel=0.9)
        elif lab == '도입' and k >= 2:
            s.bass_bar('bass', b, [(0, 3.8, 'r')], low=31, vel=0.8)
        # ---- 동기: 1페이즈는 결정 튕김 8분, 2·3페이즈는 현악 16분
        for off, ln, c in s.chords_in_bar(b):
            mp = motif_pitches(c, 72)
            steps = int(ln / 0.5)
            for i in range(steps):
                if br and i % 2:
                    continue
                s.note('crystal', s.bar(b) + off + i * 0.5, 0.45, mp[i % 4], 0.75 if i % 4 == 0 else 0.55)
            if not br and lab != '도입':
                mp2 = motif_pitches(c, 60)
                for i in range(int(ln / 0.25)):
                    v = 0.85 if i % 4 == 0 else 0.6
                    s.note('spic', s.bar(b) + off + i * 0.25, 0.2, mp2[i % 4] + (12 if (i // 4) % 4 == 3 else 0), v)

    # ---------------------------------------------------------------- 주제 선율
    plan = [('A', THEME_A), ('A2', THEME_A2), ('B', THEME_B), ('절정', THEME_C), ('A3', THEME_A)]
    for lab, theme in plan:
        b0 = sec_start[lab]
        top = lab == '절정'
        s.seq('cello', s.bar(b0), theme, transpose=-24 if not top else -24, vel=0.8, legato=0.98)
        s.seq('brass', s.bar(b0), theme, transpose=-12, vel=0.78, legato=0.92)
        s.seq('lead', s.bar(b0), theme, transpose=0 if lab != 'B' else 0, vel=0.8, legato=0.95)
        if lab in ('B', '절정', 'A3'):
            s.seq('choir_hi', s.bar(b0), theme, transpose=-12, vel=0.75, legato=1.0)
        if lab in ('절정', 'A3'):
            s.seq('brass', s.bar(b0), theme, transpose=-24, vel=0.7, legato=0.92)       # 한 옥타브 아래로 겹쳐 두껍게
    # 도입·숨: 헤이즈 종이 동기를 길게 (C Db G Eb)
    for b0 in (0, 28):
        s.seq('bell', s.bar(b0), 'C5 2 Db5 2 | G4 2 Eb5 2 | C5 2 Db5 2 | G4 4' if b0 == 28 else 'C5 2 Db5 2 | G4 4 | r 4 | r 4', vel=0.85)
    s.seq('bell', s.bar(48), 'Ab4 2 C5 2 | Db5 4 | B4 2 D5 2 | G5 4', vel=0.7)
    return s


TARGETS = {1: -15.3, 2: -14.5, 3: -13.8}      # 다른 보스 곡(아크 -14.5, 문지기·크래셔 -13.6)과 ±2dB 안, 1페이즈는 조금 작게
PREROLL = 0.03        # 파일은 첫 박보다 30ms 앞에서 시작한다: 반복 이음매가 첫 박의 때림(일격)과 겹치지 않게 (세 판 모두 같게)


def render():
    s = build()
    out = s.render_phases(TARGETS)
    k = int(PREROLL * dsp.SR)
    return s, {ph: np.roll(x, k, axis=1) for ph, x in out.items()}


# ==================================================================== 끝 곡 (쓰러진 뒤, 한 번만)
def build_end():
    """N-00이 쓰러지는 순간: 마지막 큰 울림과 여운, 그 뒤 헤이즈 동기를 장조(1-2-5-3)로 푼 짧은 마무리. 반복하지 않는다.
    13마디(128 BPM, 24.4초). 원형 처리(접기·잔향)가 끝에서 처음으로 넘어오지 않게 16마디로 그린 뒤 13마디만 남긴다."""
    s = Layered('origin_end', bpm=BPM, bars=END_RENDER_BARS, reverb=3.6, reverb_mix=0.9, delay_beats=0.75, delay_fb=0.3, humanize=0.0)
    rng = np.random.default_rng(seed_of('origin_end:bed'))
    s.set_chords(['C'] * END_RENDER_BARS)
    one = {1: 0.0}
    s.track2('boomhit', K.iron_boom, -5, one, rev=0.6)
    s.track2('drum', K.iron_drum, -7, one, rev=0.5, pitch=50.0, decay=1.4, door=0.8)
    s.track2('thunder', K.sample, -9, one, rev=0.4, mat='thunder', jitter=0, lp_hz=4500)
    s.track2('roll', K.sample, -12, one, rev=0.5, mat='blastroll', jitter=0, semis=-3)
    s.track2('crash', K.crash_glass, -11, one, rev=0.5)
    s.track2('drone', K.low_drone, -11, one, eq=(('lp', 200),), attack=0.02, release=3.0)
    s.track2('choir', I.choir, -10, one, rev=0.7, vowel='o', attack=0.03, release=3.0, voices=6)
    s.track2('choir2', I.choir, -13, one, rev=0.75, vowel='u', attack=1.2, release=2.5, voices=6)
    s.track2('bell', I.haze_bell, -9, one, pan=-0.15, rev=0.7, dly=0.4, decay=5.0)
    s.track2('crystal', K.crystal, -16, one, rev=0.65, dly=0.4, _pan_spread=0.6)
    s.track2('strings', K.strings, -15, one, rev=0.6, attack=1.5, release=2.5, cutoff=1800, haas=0.011)
    s.bed('wind', K.wind_bed(s.length, rng), -20, one, rev=0.05, eq=(('hp', 140),))
    # 0초: 마지막 일격 (C 장조로 열린 화음이 큰 울림과 함께 터지고 잦아든다)
    s.hit('boomhit', 0, 1.0)
    s.hit('drum', 0, 1.0)
    s.hit('thunder', 0, 1.0)
    s.hit('roll', 0.2, 0.8)
    s.hit('crash', 0, 1.0)
    s.note('drone', 0, 9, 24, 1.0)
    for p in (48, 55, 60, 64, 67):
        s.note('choir', 0, 3, p, 0.9)
    # 3마디(5.6초)부터: 풀린 동기 C D G E, 합창 허밍 C - Fm/C - C, 결정 몇 번
    s.note('choir2', s.bar(3), 8, 48, 0.6)
    for p in (55, 60, 64):
        s.note('choir2', s.bar(3), 7.8, p, 0.6)
    for p in (56, 60, 65):
        s.note('choir2', s.bar(5), 7.8, p, 0.55)
    for p in (55, 60, 64, 67):
        s.note('choir2', s.bar(7), 9, p, 0.55)
    s.note('strings', s.bar(5), 4 * 4, 'C4', 0.5)
    s.note('strings', s.bar(5), 4 * 4, 'G4', 0.45)
    s.seq('bell', s.bar(3), 'C5 2 D5 2 | G4 4 | E5 4 | r 4 | C5 2 D5 2 | G5 6 r 2', vel=0.8)
    for i, p in enumerate(('C6', 'D6', 'G5', 'E6', 'C6', 'D6', 'G6', 'E6')):
        s.note('crystal', s.bar(4) + i * 1.5, 0.4, p, 0.5 - 0.03 * i)
    return s


END_BARS = 13
END_RENDER_BARS = 16


def render_end():
    s = build_end()
    x = s.render_phases({1: -16.5})[1]
    x = x[:, :int(round(END_BARS * 4 * s.beat_sec * dsp.SR))]
    n = x.shape[1]
    t = np.arange(n) / dsp.SR
    total = n / dsp.SR
    fade = np.clip((total - 1.0 - t) / 5.0, 0, 1) ** 1.5       # 끝 6초 동안 잦아들고 마지막 1초는 무음
    x = x * fade
    x[:, :int(0.002 * dsp.SR)] *= np.linspace(0, 1, int(0.002 * dsp.SR))
    return s, x
