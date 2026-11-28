"""배경음악 v3의 악보와 믹스 (S5). 곡 = 템포·마디 수·트랙(악기와 믹스 값)·음표 목록.

- 음표: (박 위치, 박 길이, MIDI 음, 세기, 악기 인자). 박 위치가 곡 길이를 넘거나 음수면 처음·끝으로 감긴다.
- 렌더: 트랙마다 꼬리까지 그린 뒤 곡 길이로 접는다(fold). 그 뒤의 처리(EQ·덕킹·딜레이·잔향·리미터)는 모두
  원형이라 곡 끝이 처음으로 샘플 단위까지 이어진다.
- 난수는 곡 이름으로 고정한다 (같은 이름이면 같은 결과).
"""
import re
import zlib

import numpy as np

import dsp
import instruments as I

NOTE_PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
QUAL = {
    '': (0, 4, 7), 'm': (0, 3, 7), '5': (0, 7), 'dim': (0, 3, 6), 'aug': (0, 4, 8),
    '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), 'm6': (0, 3, 7, 9), '6': (0, 4, 7, 9),
    'sus4': (0, 5, 7), 'sus2': (0, 2, 7), 'add9': (0, 4, 7, 14), 'madd9': (0, 3, 7, 14), 'm9': (0, 3, 7, 10, 14),
    'maj9': (0, 4, 7, 11, 14), '7sus4': (0, 5, 7, 10), 'mmaj7': (0, 3, 7, 11), 'm7b5': (0, 3, 6, 10), '7b9': (0, 4, 7, 10, 13),
}
TAIL_SEC = 9.0


def pitch(name):
    """'Eb4' -> 63, 'C#5' -> 73. 숫자면 그대로."""
    if isinstance(name, (int, np.integer)):
        return int(name)
    m = re.fullmatch(r'([A-G])([#b]*)(-?\d)', name)
    if not m:
        raise ValueError(name)
    pc = NOTE_PC[m.group(1)] + m.group(2).count('#') - m.group(2).count('b')
    return 12 * (int(m.group(3)) + 1) + pc


def chord(sym):
    """'Bbmaj7' -> (뿌리 음이름 번호 0~11, 음정들). '/G' 자리 베이스는 (뿌리, 음정, 베이스) 셋째로."""
    base, _, slash = sym.partition('/')
    m = re.fullmatch(r'([A-G])([#b]?)(.*)', base)
    root = (NOTE_PC[m.group(1)] + (1 if m.group(2) == '#' else -1 if m.group(2) == 'b' else 0)) % 12
    ivs = QUAL[m.group(3)]
    bass = root
    if slash:
        mb = re.fullmatch(r'([A-G])([#b]?)', slash)
        bass = (NOTE_PC[mb.group(1)] + (1 if mb.group(2) == '#' else -1 if mb.group(2) == 'b' else 0)) % 12
    return root, ivs, bass


def voicing(sym, center=60, spread=False):
    """화음을 center 둘레에 모은 음들 (오름차순). spread면 뿌리를 한 옥타브 아래로 벌린다."""
    root, ivs, _ = chord(sym)
    notes = []
    for iv in ivs:
        pc = (root + iv) % 12
        cand = [pc + 12 * k for k in range(0, 11)]
        notes.append(min(cand, key=lambda p: abs(p - center)))
    notes = sorted(set(notes))
    if spread and len(notes) >= 3:
        notes[0] -= 12
        notes.sort()
    return notes


def bass_note(sym, low=33):
    """화음의 베이스 음 (low 이상 가장 낮은 것)."""
    _, _, b = chord(sym)
    p = b
    while p < low:
        p += 12
    return p


def seed_of(name):
    return zlib.crc32(('haze-music-v3:' + name).encode('utf-8')) & 0xFFFFFFFF


class Song:
    def __init__(self, name, bpm, bars, beats_per_bar=4, swing=0.0, swing_grid=0.5, reverb=2.2, reverb_mix=0.9,
                 target_lufs=-17.0, delay_beats=0.75, delay_fb=0.38, humanize=0.004):
        self.name, self.bpm, self.bars, self.bpb = name, bpm, bars, beats_per_bar
        self.swing, self.swing_grid = swing, swing_grid
        self.reverb, self.reverb_mix, self.target_lufs = reverb, reverb_mix, target_lufs
        self.delay_beats, self.delay_fb = delay_beats, delay_fb
        self.humanize = humanize
        self.rng = np.random.default_rng(seed_of(name))
        self.tracks = {}
        self.events = {}
        self.sections = []
        self.progression = []
        self.seqs = []
        self.duck_from = 'kick'
        self.extra_duck_times = []

    # ----------------------------------------------------- 시간
    @property
    def beat_sec(self):
        return 60.0 / self.bpm

    @property
    def total_beats(self):
        return self.bars * self.bpb

    @property
    def length(self):
        return int(round(self.total_beats * self.beat_sec * dsp.SR))

    def sec(self, beat):
        g = self.swing_grid
        if self.swing:
            k = beat / g
            if abs(k - round(k)) < 1e-6 and int(round(k)) % 2 == 1:
                beat = beat + self.swing * g
        return beat * self.beat_sec

    def bar(self, b):
        return b * self.bpb

    # ----------------------------------------------------- 트랙·구간·화음
    def track(self, name, inst, gain=-10.0, pan=0.0, rev=0.15, dly=0.0, duck=0.0, eq=(), human=True, **kw):
        """gain: 소리를 낼 때의 크기(LU, 기준 -20 LUFS 대비). pan: -1~1. rev·dly: 잔향·딜레이 보내기. duck: 킥 덕킹 깊이."""
        self.tracks[name] = dict(inst=getattr(I, inst), gain=gain, pan=pan, rev=rev, dly=dly, duck=duck, eq=eq,
                                 human=human, kw=kw)
        self.events.setdefault(name, [])

    def section(self, label, start_bar, bars):
        self.sections.append((label, start_bar, bars))

    def set_chords(self, bars_list):
        """마디마다 화음 하나 (문자열 목록). 한 마디에 둘이면 'Am G'처럼 띄어 쓴다 (반 마디씩)."""
        self.progression = list(bars_list)

    def chords_in_bar(self, b):
        """b 마디의 (마디 안 박 위치, 박 길이, 화음) 목록."""
        parts = self.progression[b % len(self.progression)].split()
        each = self.bpb / len(parts)
        return [(i * each, each, c) for i, c in enumerate(parts)]

    # ----------------------------------------------------- 음표 넣기
    def note(self, track, beat, beats, p, vel=0.8, **kw):
        self.events[track].append((float(beat), float(beats), None if p is None else pitch(p), float(vel), kw))

    def hit(self, track, beat, vel=0.8, **kw):
        self.events[track].append((float(beat), 0.25, None, float(vel), kw))

    def seq(self, track, start_beat, text, transpose=0, vel=0.8, legato=0.95, **kw):
        """'D5 1 Eb5 .5 r 1 !A4 2' : 음 이름과 박 길이의 쌍. !는 세게, ?는 여리게, r은 쉼표. 돌려주는 값은 끝 박."""
        toks = text.split()
        b = start_beat
        bars_ok = [t for t in toks if t != '|']
        for i, t in enumerate(toks):                      # '|'는 마디 줄: 그 자리가 마디 경계가 아니면 멈춘다
            if t == '|':
                pos = start_beat + sum(float(x) for x in toks[:i] if x != '|' and not re.match(r'^[!?]?([A-G]|r)', x))
                if abs((pos - start_beat) % self.bpb) > 1e-6 and abs((pos - start_beat) % self.bpb - self.bpb) > 1e-6:
                    raise ValueError(f'{self.name}/{track}: 마디 줄 자리가 맞지 않다 ({(pos - start_beat) / self.bpb:.2f}마디)')
        toks = bars_ok
        for i in range(0, len(toks), 2):
            nm, ln = toks[i], float(toks[i + 1])
            v = vel
            if nm.startswith('!'):
                nm, v = nm[1:], min(1.0, vel * 1.25)
            elif nm.startswith('?'):
                nm, v = nm[1:], vel * 0.65
            if nm != 'r':
                self.note(track, b, ln * legato, pitch(nm) + transpose, v, **kw)
            b += ln
        self.seqs.append((track, start_beat, b))
        return b

    def drum(self, track, bar, pattern, vel=1.0, steps=None, **kw):
        """'X..x ..o. X... x...' 한 마디 패턴. X 세게, x 보통, o 여린(고스트), 그 밖은 쉼. 칸 수는 글자 수(공백 제외)."""
        pat = pattern.replace(' ', '')
        n = steps or len(pat)
        step = self.bpb / n
        lv = {'X': 1.0, 'x': 0.78, 'o': 0.45}
        for i, ch in enumerate(pat):
            if ch in lv:
                self.hit(track, self.bar(bar) + i * step, lv[ch] * vel, **kw)

    def pad_bar(self, track, bar, center=60, vel=0.6, spread=False, beats=None, **kw):
        """그 마디의 화음을 길게 누른다."""
        for off, ln, c in self.chords_in_bar(bar):
            for p in voicing(c, center, spread):
                self.note(track, self.bar(bar) + off, (beats or ln) * 0.98, p, vel, **kw)

    def arp_bar(self, track, bar, order, rate=0.5, center=67, vel=0.6, octaves=2, gate=0.9, accent=None, **kw):
        """화음 음을 order(색인 목록) 차례로 rate 박마다. 색인이 화음 음 수를 넘으면 옥타브 위."""
        for off, ln, c in self.chords_in_bar(bar):
            tones = voicing(c, center)
            k = 0
            t = 0.0
            while t < ln - 1e-6:
                idx = order[k % len(order)]
                if idx is not None:
                    p = tones[idx % len(tones)] + 12 * (idx // len(tones))
                    v = vel * (1.15 if accent and k % accent == 0 else 1.0)
                    self.note(track, self.bar(bar) + off + t, rate * gate, p, min(v, 1.0), **kw)
                k += 1
                t += rate

    def bass_bar(self, track, bar, rhythm, low=33, vel=0.85, **kw):
        """rhythm: [(박, 길이, 'r'|'5'|'o'|'b3'|반음 수), ...] 그 마디의 화음에 맞춰."""
        chords = self.chords_in_bar(bar)
        for beat, ln, deg in rhythm:
            c = [c for off, l_, c in chords if off <= beat + 1e-6][-1]
            root, ivs, _ = chord(c)
            r = bass_note(c, low)
            add = {'r': 0, '5': 7, 'o': 12, 'b3': ivs[1] if len(ivs) > 1 else 3, '-o': -12, 'b7': 10, '4': 5, 'b2': 1}
            p = r + (add[deg] if isinstance(deg, str) else deg)
            self.note(track, self.bar(bar) + beat, ln, p, vel, **kw)

    # ----------------------------------------------------- 렌더
    def _duck_env(self, L, depth, release=0.22):
        """사이드체인 비슷한 덕킹: 킥이 칠 때마다 줄었다가 돌아온다 (주기 신호)."""
        times = [self.sec(e[0]) for e in self.events.get(self.duck_from, [])] + list(self.extra_duck_times)
        g = np.ones(L)
        n = int(release * 3 * dsp.SR)
        t = np.arange(n) / dsp.SR
        att = np.clip(t / 0.004, 0, 1)
        curve = 1 - depth * att * np.exp(-t / release) * (1 - 0 * t)
        curve = np.minimum(curve, 1.0)
        for ts in times:
            i = int(round(ts * dsp.SR)) % L
            idx = (np.arange(n) + i) % L
            g[idx] = np.minimum(g[idx], curve)
        return g

    def render(self, stems=False):
        L = self.length
        T = int(TAIL_SEC * dsp.SR)
        rng = self.rng
        dry = np.zeros((2, L))
        rev_in = np.zeros((2, L))
        dly_in = np.zeros((2, L))
        stem_out = {}
        for name, tr in self.tracks.items():
            buf = np.zeros((2, L + T))
            for beat, beats, p, vel, kw in self.events[name]:
                start_s = self.sec(beat)
                if tr['human'] and self.humanize:
                    start_s += rng.uniform(-1, 1) * self.humanize
                    vel = vel * rng.uniform(0.93, 1.04)
                dur_s = max(0.01, self.sec(beat + beats) - self.sec(beat))
                freq = float(dsp.midi_hz(p)) if p else 0.0
                args = dict(tr['kw'])
                pan = args.pop('_pan_spread', 0.0)
                args.update({k: v for k, v in kw.items() if k != 'pan'})
                fz = args.pop('freq_hz', None)
                if fz:
                    freq = float(fz)
                w = tr['inst'](freq, dur_s, vel, rng, **args)
                if w.ndim == 1:
                    pp = kw.get('pan', tr['pan'] + (rng.uniform(-pan, pan) if pan else 0.0))
                    gl, gr = dsp.pan_gains(pp)
                    w = np.stack([w * gl, w * gr]) * np.sqrt(2)
                elif tr['pan']:
                    gl, gr = dsp.pan_gains(tr['pan'])
                    w = np.stack([w[0] * gl, w[1] * gr]) * np.sqrt(2)
                i = int(round(start_s * dsp.SR))
                if i < 0:
                    i += L
                i %= L
                m = min(w.shape[1], L + T - i)
                buf[:, i:i + m] += w[:, :m]
            x = dsp.fold(buf, L)
            for e in tr['eq']:
                x = dsp.circ_eq(x, *e)
            if tr['duck']:
                x = x * self._duck_env(L, tr['duck'])
            # gain = 그 트랙이 소리를 낼 때의 크기(LU, 기준 -20 LUFS에 더함). 악기마다 원래 크기가 달라도
            # 귀 대신 숫자로 균형을 잡는다 (소리 나는 구간만 재는 게이트 크기).
            lk = dsp.loudness(x)
            if lk > -69:
                x = x * dsp.db(-20.0 + tr['gain'] - lk)
            if stems:
                stem_out[name] = x
            dry += x
            rev_in += x * tr['rev']
            dly_in += x * tr['dly']
        ir = dsp.reverb_ir(np.random.default_rng(seed_of(self.name + ':ir')), seconds=self.reverb)
        wet = dsp.stereo_reverb(dsp.circ_eq(rev_in, 'hp', 200), ir) * self.reverb_mix
        echo = dsp.pingpong_delay(dly_in, self.delay_beats * self.beat_sec, self.delay_fb)
        echo_rev = dsp.stereo_reverb(echo * 0.3, ir) * self.reverb_mix
        mix = dry + wet + echo + echo_rev
        mix = dsp.circ_eq(mix, 'hp', 28, 0.7)
        mix = dsp.circ_eq(mix, 'peak', 320, 0.8, -1.5)         # 진흙 덜기
        mix = dsp.circ_eq(mix, 'hs', 9000, 0.7, 1.0)           # 공기감
        # 크기 맞추기 -> 리미터 -> 한 번 더 (리미터가 줄인 만큼 보정)
        out = mix
        for _ in range(2):
            g = dsp.db(self.target_lufs - dsp.loudness(out))
            out = dsp.limiter(out * g, ceiling_db=-2.2)          # Vorbis로 줄이면 최대값이 0.5dB쯤 솟는다: 풀었을 때 -1dBFS 아래
        self.stems = stem_out
        return out
