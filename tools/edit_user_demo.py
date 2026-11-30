"""사용자가 직접 녹화한 플레이 영상을 시연 영상으로 편집한다 (V2, 2026-11-30).

고른 구간 목록(json)을 받아 장면마다 잘라 1920x1080 60fps로 맞추고, 장면 이름 자막을 얹고,
소리 크기를 장면마다 고르게 한 뒤 짧은 크로스페이드로 이어 붙인다. 시간표 json과 확인 그림도 만든다.

    python tools/edit_user_demo.py shots/demo3_user/cuts_A.json
    python tools/edit_user_demo.py shots/demo3_user/cuts_A.json --check-only   # 이미 만든 영상의 확인 그림만

구간 json 형식은 shots/demo3_user/cuts_A.json 참고.
- sources: 이름 -> 경로. crop: 이름 -> 'w:h:x:y' (창 제목 줄·테두리를 잘라 게임 화면만 남긴다)
- mask: 이름 -> [x, y, w, h] (게임 화면 좌표). 녹화본 아래쪽 '테스트 모드' 안내 글자를 delogo로 지운다
- clips: scene(시간표 이름), src, in(원본 초), dur(원본에서 쓸 길이, 다음 장면과 xfade만큼 겹친다), label(자막)
  장면 i의 결과 시작 시각 = 앞 장면들의 (dur - xfade) 합. 원본 시각은 'm:ss.s' 문자열로 써도 된다.
필요: pip install imageio-ffmpeg numpy pillow
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS, SR = 1920, 1080, 60, 48000
FONT = ROOT / 'assets' / 'fonts' / 'Galmuri11.ttf'


def secs(v):
    """'m:ss.s' 또는 숫자 -> 초."""
    if isinstance(v, str) and ':' in v:
        m, s = v.split(':')
        return int(m) * 60 + float(s)
    return float(v)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stderr.decode('utf-8', 'replace')[-3000:])
        raise SystemExit(f'ffmpeg 실패: {" ".join(map(str, cmd[:6]))} ...')
    return r


def caption_png(text, out):
    """화면 왼쪽 아래 작은 장면 이름 자막 (Galmuri11, 픽셀 폰트라 12의 배수 크기, 반투명 바탕 + 민트 막대)."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 36)
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    tw, th = r - l, b - t
    x0, y1 = 36, H - 110                       # HUD(왼쪽 위 체력, 오른쪽 아래 무기 칸)와 겹치지 않는 왼쪽 아래
    pad_x, pad_y = 20, 12
    box = (x0, y1 - th - 2 * pad_y, x0 + tw + 2 * pad_x + 8, y1)
    d.rectangle(box, fill=(6, 10, 16, 190))
    d.rectangle((box[0], box[1], box[0] + 5, box[3]), fill=(110, 235, 205, 255))
    tx, ty = box[0] + 8 + pad_x - l, box[1] + pad_y - t
    d.text((tx + 2, ty + 2), text, font=font, fill=(0, 0, 0, 200))
    d.text((tx, ty), text, font=font, fill=(235, 245, 240, 255))
    img.save(out)


def measure_lufs(path):
    """장면 소리의 통합 라우드니스(LUFS)와 최대값(dBTP)."""
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', str(path), '-vn', '-af',
                        'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True)
    txt = r.stderr.decode('utf-8', 'replace')
    j = json.loads(txt[txt.rindex('{'):txt.rindex('}') + 1])
    return float(j['input_i']), float(j['input_tp'])


def render_clip(cfg, i, c, work, xf):
    """장면 하나를 1920x1080 60fps 중간 파일로 (자막 포함, 소리는 크기만 맞춘다)."""
    src = cfg['sources'][c['src']]
    t0, dur = secs(c['in']), float(c['dur'])
    raw = work / f'raw_{i:02d}.mkv'
    vf = []
    crop = cfg.get('crop', {}).get(c['src'])
    if crop:
        vf.append(f'crop={crop}')
    m = cfg.get('mask', {}).get(c['src'])
    if m:
        vf.append(f'delogo=x={m[0]}:y={m[1]}:w={m[2]}:h={m[3]}')
    vf += [f'scale={W}:{H}:flags=neighbor', 'setsar=1', f'fps={FPS}', 'format=yuv420p']
    if c.get('hold'):                                         # 원본이 모자라면 마지막 프레임을 늘린다
        vf.append(f'tpad=stop_mode=clone:stop_duration={c["hold"]}')
    af = [f'aresample={SR}', 'aformat=channel_layouts=stereo']
    if c.get('hold'):
        af.append(f'apad=pad_dur={c["hold"]}')
    use = dur - float(c.get('hold', 0))
    run([FF, '-y', '-v', 'error', '-ss', f'{t0:.3f}', '-t', f'{use:.3f}', '-i', src,
         '-vf', ','.join(vf), '-af', ','.join(af), '-t', f'{dur:.3f}',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-c:a', 'pcm_s16le', str(raw)])
    lufs, tp = measure_lufs(raw)
    target = cfg.get('lufs', -16.0)
    gain = max(-20.0, min(16.0, target - lufs)) if lufs > -70 else 0.0   # 크기는 이어 붙일 때 실수 연산으로 올린다
    cap = work / f'cap_{i:02d}.png'
    out = work / f'clip_{i:02d}.mkv'
    if c.get('label'):
        caption_png(c['label'], cap)
        a_in = 0.12 if i == 0 else xf + 0.05               # 크로스페이드가 끝난 뒤 자막이 들어온다
        a_out = dur - (xf + 0.30)
        fc = (f'[1:v]format=rgba,fade=t=in:st={a_in:.2f}:d=0.2:alpha=1,'
              f'fade=t=out:st={a_out:.2f}:d=0.2:alpha=1[c];[0:v][c]overlay=0:0:shortest=1,format=yuv420p[v]')
        run([FF, '-y', '-v', 'error', '-i', str(raw), '-loop', '1', '-framerate', str(FPS), '-t', f'{dur:.3f}',
             '-i', str(cap), '-filter_complex', fc, '-map', '[v]', '-map', '0:a', '-t', f'{dur:.3f}',
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-c:a', 'pcm_s16le', str(out)])
    else:
        run([FF, '-y', '-v', 'error', '-i', str(raw), '-c', 'copy', str(out)])
    print(f'  {i:02d} {c["scene"]:<9} {c["src"]} {t0:7.2f}s +{dur:.2f}s  {lufs:6.1f} LUFS -> {gain:+.1f} dB  {c.get("label", "")}')
    return out, gain


def join(cfg, clips, gains, out, xf):
    """xfade/acrossfade로 이어 붙이고 처음·끝 페이드, 마지막에 리미터(-1dBFS)."""
    durs = [float(c['dur']) for c in cfg['clips']]
    total = sum(durs) - xf * (len(durs) - 1)
    inputs, fc = [], []
    for p in clips:
        inputs += ['-i', str(p)]
    for i, g in enumerate(gains):                 # 장면마다 같은 크기로 (float로 올리고 마지막 리미터가 봉우리를 누른다)
        fc.append(f'[{i}:a]aformat=sample_fmts=fltp,volume={g:.2f}dB[g{i}]')
    v, a, off = '[0:v]', '[g0]', 0.0
    for i in range(1, len(clips)):
        off += durs[i - 1] - xf
        fc.append(f'{v}[{i}:v]xfade=transition=fade:duration={xf}:offset={off:.4f}[v{i}]')
        fc.append(f'{a}[g{i}]acrossfade=d={xf}:c1=tri:c2=tri[a{i}]')
        v, a = f'[v{i}]', f'[a{i}]'
    fi, fo = cfg.get('fade_in', 0.4), cfg.get('fade_out', 1.0)
    fc.append(f'{v}fade=t=in:st=0:d={fi},fade=t=out:st={total - fo:.3f}:d={fo},format=yuv420p[vo]')
    fc.append(f'{a}afade=t=in:st=0:d={fi},afade=t=out:st={total - fo:.3f}:d={fo},'
              f'alimiter=limit=0.8:level=disabled:attack=3:release=80,aresample={SR}[ao]')
    run([FF, '-y', '-v', 'error', *inputs, '-filter_complex', ';'.join(fc), '-map', '[vo]', '-map', '[ao]',
         '-r', str(FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-pix_fmt', 'yuv420p',
         '-profile:v', 'high', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '192k', '-ar', str(SR),
         '-t', f'{total:.3f}', str(out)])
    return total


def timeline(cfg, xf, total):
    scenes, t = [], 0.0
    for c in cfg['clips']:
        scenes.append({'scene': c['scene'], 'start': round(t, 2)})
        t += float(c['dur']) - xf
    merged = []                                   # 같은 이름이 이어지면 첫 시작만 남긴다
    for s in scenes:
        if not merged or merged[-1]['scene'] != s['scene']:
            merged.append(s)
    return {'fps': FPS, 'seconds': round(total, 2), 'scenes': merged}


def check(out, sheet, wave, total, scenes):
    """0.5초 간격 모아 보기 + 소리 파형(장면 이음새 표시)."""
    tw, th, cols = 320, 180, 8
    raw = run([FF, '-v', 'error', '-i', str(out), '-vf', f'fps=2,scale={tw}:{th}', '-f', 'rawvideo',
               '-pix_fmt', 'rgb24', '-']).stdout
    fr = np.frombuffer(raw, np.uint8)
    n = len(fr) // (tw * th * 3)
    fr = fr[:n * tw * th * 3].reshape(n, th, tw, 3)
    font = ImageFont.truetype(str(FONT), 12)
    rows = (n + cols - 1) // cols
    img = Image.new('RGB', (cols * tw, rows * (th + 16)), (18, 18, 22))
    d = ImageDraw.Draw(img)
    starts = [s['start'] for s in scenes]
    for i in range(n):
        x, y = (i % cols) * tw, (i // cols) * (th + 16)
        img.paste(Image.fromarray(fr[i]), (x, y + 16))
        t = i * 0.5
        name = [s['scene'] for s in scenes if s['start'] <= t + 1e-6][-1]
        mean = fr[i].mean()
        col = (255, 90, 90) if mean < 6 else (230, 230, 230)     # 검은 프레임은 빨간 글자
        d.text((x + 3, y + 2), f'{t:5.1f}s {name} (밝기 {mean:.0f})', font=font, fill=col)
    img.quantize(256, method=Image.Quantize.MEDIANCUT).save(sheet, optimize=True)   # 커밋할 수 있게 256색으로
    a = run([FF, '-v', 'error', '-i', str(out), '-af', 'pan=mono|c0=0.5*c0+0.5*c1', '-ar', '8000', '-f', 'f32le', '-']).stdout
    a = np.frombuffer(a, np.float32)
    wimg = Image.new('RGB', (1920, 300), (18, 18, 22))
    d = ImageDraw.Draw(wimg)
    per = max(1, len(a) // 1900)
    for x in range(min(1900, len(a) // per)):
        seg = a[x * per:(x + 1) * per]
        lo, hi = float(seg.min()), float(seg.max())
        d.line((10 + x, 150 - hi * 140, 10 + x, 150 - lo * 140), fill=(110, 220, 200))
    for s in starts:
        x = 10 + s / total * 1900
        d.line((x, 0, x, 300), fill=(255, 120, 90))
        d.text((x + 2, 2), s and f'{s:.1f}' or '0', font=font, fill=(255, 160, 120))
    peak = 20 * np.log10(np.abs(a).max() + 1e-9)
    blk = 2000
    rms = np.sqrt((a[:len(a) // blk * blk].reshape(-1, blk) ** 2).mean(1))
    quiet = (20 * np.log10(rms + 1e-9) < -55).sum() * blk / 8000
    d.text((12, 280), f'peak {peak:.1f} dBFS / -55dB 아래 {quiet:.2f}s', font=font, fill=(255, 255, 255))
    wimg.save(wave)
    return peak, quiet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cuts')
    ap.add_argument('--check-only', action='store_true')
    args = ap.parse_args()
    cfg_path = Path(args.cuts)
    cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    cfg['sources'] = {k: str((ROOT / v) if not os.path.isabs(v) else v) for k, v in cfg['sources'].items()}
    xf = float(cfg.get('xfade', 0.25))
    out = ROOT / cfg['out']
    work = ROOT / cfg.get('work', 'shots/demo3_user/work') / cfg_path.stem
    work.mkdir(parents=True, exist_ok=True)
    total = sum(float(c['dur']) for c in cfg['clips']) - xf * (len(cfg['clips']) - 1)
    tl = timeline(cfg, xf, total)
    if not args.check_only:
        print(f'{cfg_path.name}: 장면 {len(cfg["clips"])}개, 예정 길이 {total:.2f}초')
        done = [render_clip(cfg, i, c, work, xf) for i, c in enumerate(cfg['clips'])]
        total = join(cfg, [d[0] for d in done], [d[1] for d in done], out, xf)
        (ROOT / cfg['timeline']).write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding='utf-8')
    r = subprocess.run([FF, '-hide_banner', '-i', str(out)], capture_output=True)   # 정보만 읽는다 (종료 코드 1은 정상)
    info = [ln.strip() for ln in r.stderr.decode('utf-8', 'replace').splitlines() if 'Duration' in ln or 'Stream' in ln]
    peak, quiet = check(out, ROOT / cfg['check'], ROOT / cfg['check'].replace('.png', '_wave.png'), total, tl['scenes'])
    print('\n'.join(info))
    print(f'결과 {out} {out.stat().st_size / 1e6:.1f}MB, {total:.2f}초, 소리 최대 {peak:.1f} dBFS, 조용한 구간 {quiet:.2f}초')


if __name__ == '__main__':
    main()
