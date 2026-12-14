"""배경음악을 숫자로 잰다 (Z1, 2026-12-14). 사용자: "최종 보스전 효과음이랑 배경음악 너무 빈약함."

느낌이 아니라 숫자로 빈 곳을 찾는다: 소리 크기, 최고값, 대역별 에너지, 저음의 때림, 동시에 울리는 음 수(추정),
좌우 폭, 한 바퀴 길이와 그 안에서 달라지는 곳의 수. 스펙트로그램을 PNG로도 그린다(matplotlib 없이 PIL로).

사용:
  python tools/music_origin/measure.py assets/music_v3/ark.ogg assets/music_v3/boss.ogg --bpm 120 140 --png shots/review/Z1_before
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'music_v3'))
import dsp  # noqa: E402

BANDS = ((0, 60, '<60'), (60, 250, '60-250'), (250, 2000, '250-2k'), (2000, 8000, '2k-8k'), (8000, 22050, '>8k'))


def load(path):
    import soundfile as sf
    x, sr = sf.read(path, always_2d=True)
    assert sr == dsp.SR, f'{path}: 샘플레이트 {sr}'
    return x.T.astype(np.float64)


def band_energy(x2):
    """대역별 에너지 비율(%)."""
    m = x2.mean(axis=0)
    spec = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / dsp.SR)
    tot = spec.sum() + 1e-20
    return {name: 100.0 * spec[(f >= lo) & (f < hi)].sum() / tot for lo, hi, name in BANDS}


def _env(x, sr, win):
    n = int(sr * win)
    k = len(x) // n
    return np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(axis=1) + 1e-20)


def low_punch(x2):
    """저음(40~150Hz)의 때림: 10ms 크기가 앞 0.4초 평균보다 얼마나 솟는가의 상위 1%(dB). 클수록 북이 '때린다'."""
    m = dsp.bp(x2.mean(axis=0), 80, 0.6)
    e = _env(m, dsp.SR, 0.01)
    avg = np.convolve(e, np.ones(40) / 40, mode='same')
    r = 20 * np.log10(e / (avg + 1e-12) + 1e-12)
    return float(np.percentile(r, 99))


def onset_rate(x2):
    """초당 때림 수(전 대역 스펙트럼 변화의 뚜렷한 봉우리)."""
    m = x2.mean(axis=0)
    hop, win = 512, 1024
    k = (len(m) - win) // hop
    w = np.hanning(win)
    prev = None
    flux = np.zeros(k)
    for i in range(k):
        s = np.abs(np.fft.rfft(m[i * hop:i * hop + win] * w))
        s = np.log1p(s * 10)
        if prev is not None:
            flux[i] = np.maximum(0, s - prev).sum()
        prev = s
    thr = np.median(flux) + 2.0 * np.std(flux)
    peaks = (flux[1:-1] > thr) & (flux[1:-1] >= flux[:-2]) & (flux[1:-1] >= flux[2:])
    return float(peaks.sum() / (len(m) / dsp.SR))


def chroma_frames(x2, hop_s=0.25):
    m = x2.mean(axis=0)
    n = int(dsp.SR * hop_s)
    win = 8192
    w = np.hanning(win)
    f = np.fft.rfftfreq(win, 1 / dsp.SR)
    sel = (f >= 55) & (f <= 2000)
    pc = (np.round(12 * np.log2(f[sel] / 440.0)) % 12).astype(int)
    out = []
    for i in range(0, len(m) - win, n):
        s = np.abs(np.fft.rfft(m[i:i + win] * w))[sel]
        c = np.bincount(pc, weights=s, minlength=12)
        out.append(c)
    return np.array(out)


def voices(x2):
    """동시에 울리는 음높이 갈래 수(추정): 0.25초마다 12음 중 가장 센 것의 35%를 넘는 음 수의 가운데값."""
    c = chroma_frames(x2)
    c = c / (c.max(axis=1, keepdims=True) + 1e-12)
    return float(np.median((c > 0.35).sum(axis=1)))


def width(x2):
    """좌우 폭: 옆(L-R)/가운데(L+R) 크기 비(dB, 0에 가까울수록 넓다)와 좌우 상관(1이면 모노)."""
    L, R = x2
    mid, side = (L + R) / 2, (L - R) / 2
    ratio = 20 * np.log10((np.sqrt((side ** 2).mean()) + 1e-12) / (np.sqrt((mid ** 2).mean()) + 1e-12))
    corr = float(np.corrcoef(L, R)[0, 1])
    Lh, Rh = dsp.hp(L, 250), dsp.hp(R, 250)
    corr_hi = float(np.corrcoef(Lh, Rh)[0, 1])
    return float(ratio), corr, corr_hi


def changes(x2, bpm, beats=4):
    """마디마다 (대역 에너지 + 12음) 모양을 만들고, 편성이 바뀐 마디 수(어느 대역이든 앞 마디보다 4dB 넘게)와, 서로 다른 4마디 덩어리 수."""
    bar = int(dsp.SR * 60.0 / bpm * beats)
    m = x2.mean(axis=0)
    nb = len(m) // bar
    feats = []
    for b in range(nb):
        seg = m[b * bar:(b + 1) * bar]
        s = np.abs(np.fft.rfft(seg)) ** 2
        f = np.fft.rfftfreq(len(seg), 1 / dsp.SR)
        be = np.array([s[(f >= lo) & (f < hi)].sum() for lo, hi, _ in BANDS])
        be = np.log10(be + 1e-9)
        sel = (f >= 55) & (f <= 2000)
        pc = (np.round(12 * np.log2(f[sel] / 440.0)) % 12).astype(int)
        ch = np.bincount(pc, weights=np.sqrt(s[sel]), minlength=12)
        ch = ch / (ch.sum() + 1e-12)
        feats.append(np.concatenate([be / 4.0, ch * 4.0, [np.log10(np.sqrt((seg ** 2).mean()) + 1e-9)]]))
    feats = np.array(feats)
    bdb = feats[:, :len(BANDS)] * 40.0                       # 대역 에너지(dB)
    big = int((np.abs(np.diff(bdb, axis=0)).max(axis=1) > 4.0).sum())   # 어느 대역이든 4dB 넘게 바뀐 마디 = 편성이 바뀐 곳
    blocks = [feats[i:i + 4].ravel() for i in range(0, nb - 3, 4)]
    distinct = []
    for bl in blocks:
        if all(np.linalg.norm(bl - o) > 0.9 for o in distinct):
            distinct.append(bl)
    return big, len(distinct), nb


def measure(path, bpm):
    x = load(path)
    dur = x.shape[1] / dsp.SR
    out = dict(name=os.path.basename(path), dur=dur, lufs=dsp.loudness(x), rms=dsp.rms_db(x), peak=dsp.peak_db(x))
    out['crest'] = out['peak'] - out['rms']
    out['bands'] = band_energy(x)
    out['punch'] = low_punch(x)
    out['onsets'] = onset_rate(x)
    out['voices'] = voices(x)
    out['side_db'], out['corr'], out['corr_hi'] = width(x)
    out['bar_changes'], out['distinct4'], out['bars'] = changes(x, bpm)
    out['seam'] = float(np.abs(x[:, 0] - x[:, -1]).max())
    return out, x


def row(o):
    b = o['bands']
    return (f"| {o['name']} | {o['dur']:.1f}초 ({o['bars']}마디) | {o['lufs']:.1f} | {o['peak']:.1f} | {o['crest']:.1f} | "
            f"{b['<60']:.1f} / {b['60-250']:.1f} / {b['250-2k']:.1f} / {b['2k-8k']:.1f} / {b['>8k']:.2f} | "
            f"{o['punch']:.1f} | {o['onsets']:.1f} | {o['voices']:.0f} | {o['side_db']:.1f} / {o['corr']:.2f} / {o['corr_hi']:.2f} | "
            f"{o['bar_changes']} / {o['distinct4']} | {o['seam']:.4f} |")


HEAD = ('| 곡 | 한 바퀴 | LUFS | 최고 dBFS | 최고-RMS dB | 대역 % (<60 / 60-250 / 250-2k / 2k-8k / >8k) | 저음 때림 dB | 초당 때림 | '
        '동시 음 수(추정) | 좌우: 옆/가운데 dB / 상관 / 250Hz 위 상관 | 편성 바뀐 마디 / 다른 4마디 덩어리 | 이음매 표본 차 |\n'
        '|---|---|---|---|---|---|---|---|---|---|---|---|')


# ------------------------------------------------------------------ 스펙트로그램 PNG
def _cmap(v):
    """0~1 -> 어두운 보라 -> 진홍 -> 주황 -> 밝은 노랑 (magma 비슷하게 직접)."""
    stops = np.array([[0, 0, 4], [40, 11, 84], [101, 21, 110], [159, 42, 99], [212, 72, 66], [245, 125, 21], [250, 193, 39], [252, 255, 164]], float)
    p = np.clip(v, 0, 1) * (len(stops) - 1)
    i = np.minimum(p.astype(int), len(stops) - 2)
    t = (p - i)[..., None]
    return (stops[i] * (1 - t) + stops[i + 1] * t).astype(np.uint8)


def spectrogram_png(x2, path, title='', w=1400, h=420, fmin=25.0, fmax=16000.0):
    from PIL import Image, ImageDraw
    m = x2.mean(axis=0)
    win = 4096
    hop = max(256, (len(m) - win) // w)
    k = (len(m) - win) // hop
    wnd = np.hanning(win)
    f = np.fft.rfftfreq(win, 1 / dsp.SR)
    edges = np.geomspace(fmin, fmax, h + 1)
    idx = np.searchsorted(f, edges)
    S = np.zeros((h, k))
    for i in range(k):
        s = np.abs(np.fft.rfft(m[i * hop:i * hop + win] * wnd)) ** 2
        cs = np.concatenate([[0], np.cumsum(s)])
        a, b = idx[:-1], np.maximum(idx[1:], idx[:-1] + 1)
        S[:, i] = (cs[b] - cs[a]) / (b - a)
    D = 10 * np.log10(S + 1e-14)
    D = (D - (D.max() - 80)) / 80
    img = _cmap(D[::-1])
    im = Image.fromarray(img, 'RGB').resize((w, h), Image.NEAREST)
    canvas = Image.new('RGB', (w + 60, h + 40), (16, 14, 20))
    canvas.paste(im, (60, 30))
    d = ImageDraw.Draw(canvas)
    d.text((60, 8), title, fill=(230, 230, 230))
    for hz in (30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000):
        y = 30 + h - int(h * np.log(hz / fmin) / np.log(fmax / fmin))
        d.line([(54, y), (59, y)], fill=(200, 200, 200))
        d.text((4, y - 6), f'{hz}', fill=(200, 200, 200))
    dur = len(m) / dsp.SR
    for t in range(0, int(dur) + 1, 10):
        xx = 60 + int(w * t / dur)
        d.line([(xx, h + 30), (xx, h + 34)], fill=(200, 200, 200))
        d.text((xx + 2, h + 26), f'{t}s', fill=(200, 200, 200))
    canvas.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--bpm', nargs='+', type=float, required=True)
    ap.add_argument('--png', help='스펙트로그램 접두 (예: shots/review/Z1_before)')
    a = ap.parse_args()
    print(HEAD)
    for p, bpm in zip(a.files, a.bpm * (len(a.files) // len(a.bpm) or 1)):
        o, x = measure(p, bpm)
        print(row(o), flush=True)
        if a.png:
            os.makedirs(os.path.dirname(a.png), exist_ok=True)
            spectrogram_png(x, f"{a.png}_{os.path.splitext(o['name'])[0]}.png", f"{o['name']}  {o['lufs']:.1f} LUFS  25Hz-16kHz log")


if __name__ == '__main__':
    main()
