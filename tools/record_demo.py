"""시연 영상 촬영 (3차 발표): 실제 창에서 게임을 한 프레임씩 돌려 그림을 mp4로, 게임이 낸 소리를 따로 합쳐 붙인다.

- 그림: 게임의 draw()가 그린 렌더러 픽셀을 프레임마다 읽어 ffmpeg(imageio-ffmpeg)로 보낸다. 60fps 고정, 끊김 없음.
- 소리: 촬영 중에는 소리를 내지 않고(실시간이 아니다) 효과음·음악을 부른 프레임을 적어 두었다가, 끝난 뒤 파일을 그 자리에
  겹쳐 한 줄로 만든다(게임의 크기 값 그대로). 영상과 소리가 프레임 단위로 맞는다.
- 조작: 장면(SCENES)마다 상황을 만들고 tools/balance_sim.py의 봇과 정해 둔 입력이 주인공을 움직인다.
- 사용자의 설정·저장 파일은 건드리지 않는다(임시 폴더).

실행
  pip install imageio-ffmpeg soundfile
  python tools/record_demo.py --out shots/demo3                 # 전체 (모니터 2: HAZE_DISPLAY=2)
  python tools/record_demo.py --out shots/demo3 --preview        # 영상 없이 30프레임마다 한 장씩 모아 보기만
  python tools/record_demo.py --out shots/demo3 --scene fight ult   # 장면 몇 개만
결과: <out>/demo.mp4, 장면마다 모아 보기 <out>/sheet_<장면>.png, 장면 시간표 <out>/timeline.json
"""
import argparse
import ctypes
import json
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)

FPS = 60
RATE = 48000


class R:
    """촬영 상태 (한 번 실행에 하나)."""
    frame = 0
    queue = []          # 다음 프레임에 넣을 입력
    sfx = []            # (프레임, 파일, 크기 0~128)
    music = []          # (프레임, 곡 이름 또는 None)
    duck = []           # (프레임, 배율)
    pipe = None
    preview = False
    tiles = []
    out = ''
    W = H = 0
    buf = None
    marks = []          # (장면 이름, 시작 프레임)
    skip = False        # True인 동안은 찍지 않고 게임만 돌린다 (찍기 전 상황 만들기)


# ----- 입력·그림·소리 가로채기 -----
def fake_events():
    out, R.queue = R.queue, []
    return out


def key(k, up=False):
    import pico2d.pico2d as p2
    import sdl2
    e = p2.Event(sdl2.SDL_KEYUP if up else sdl2.SDL_KEYDOWN)
    e.key = k
    R.queue.append(e)


def grab_and_present():
    import pico2d.pico2d as p2
    import sdl2
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, R.buf, R.W * 4)
    if R.pipe is not None:
        R.pipe.stdin.write(R.buf)
    if R.frame % 30 == 0:
        from PIL import Image
        im = Image.frombuffer('RGBA', (R.W, R.H), bytes(R.buf), 'raw', 'RGBA', 0, 1).convert('RGB')
        R.tiles.append(im.resize((R.W // 4, R.H // 4), Image.BILINEAR))
    _real_update_canvas()


_real_update_canvas = None
_real_get_events = None


def patch():
    """게임 모듈이 쥐고 있는 get_events·update_canvas를 촬영용으로 바꾼다 (늦게 불려 오는 모듈이 있어 프레임마다)."""
    for mod in list(sys.modules.values()):
        f = (getattr(mod, '__file__', '') or '').replace(os.sep, '/')
        if '/src/' not in f:
            continue
        if getattr(mod, 'get_events', None) is _real_get_events:
            mod.get_events = fake_events
        if getattr(mod, 'update_canvas', None) is _real_update_canvas:
            mod.update_canvas = grab_and_present


def hook_sound():
    import assets
    import config
    import options
    config.SOUND_ENABLED = False                 # 실제로는 내지 않는다

    def play_sound(name):
        base, n = name, assets.variant_of(name)
        path = assets.sfx_path(n)
        if path and not R.skip:
            R.sfx.append((R.frame, path, options.volume(config.SFX_VOLUME * assets.sfx_gain(base), options.sfx_level)))

    def play_music(name):
        if name == assets.current_music:
            return
        assets.current_music = name
        R.music.append((R.frame, name))

    def set_music_duck(k):
        if abs(k - assets.music_duck) > 1e-6:
            assets.music_duck = k
            R.duck.append((R.frame, k))

    def stop_music():
        play_music(None)

    assets.play_sound, assets.play_music = play_sound, play_music
    assets.set_music_duck, assets.stop_music = set_music_duck, stop_music


def tick(n=1, each=None):
    """n프레임을 돌린다. each(i)가 있으면 프레임마다 먼저 부른다(봇·입력)."""
    import game_framework
    for i in range(n):
        patch()
        if each is not None:
            each(i)
        game_framework.frame_time = 1 / FPS
        top = game_framework.stack[-1]
        top.handle_events()
        top.update()
        if R.skip:
            continue
        game_framework.stack[-1].draw()          # 모드가 바뀌었으면 새 모드를 그린다 (빈 화면 한 장을 찍지 않게)
        R.frame += 1


def seconds(s, each=None):
    tick(round(s * FPS), each)


# ----- 장면 도우미 -----
def P():
    import play_mode
    return play_mode.player


def start_run(first='pipe', second=None, zone=None, seed=7):
    """새 판(은신처)을 열고 무기를 정한 뒤 zone이 있으면 그 구역 시작 방으로."""
    import game_framework
    import play_mode
    random.seed(seed)
    if game_framework.stack and game_framework.stack[-1] is play_mode:
        play_mode.exit()
        game_framework.stack.pop()
    while game_framework.stack:
        game_framework.stack.pop().exit()
    game_framework.stack.append(play_mode)
    play_mode.enter()
    P().set_loadout(first, second)
    if zone:
        play_mode._test_jump(zone)
    play_mode.message_time = 0.0                 # 은신처 이름 알림이 다음 구역 화면에 남지 않게
    return P()


def clear_enemies():
    import game_world
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)


def spawn(kind, dx, hp=None, elite=None):
    import enemy_kinds
    import game_world
    import play_mode
    p = P()
    room = play_mode.stage.room
    x = max(96, min(room.width - 96, p.x + dx))
    e = enemy_kinds.make(kind, x, p.y, room, p)
    if hp is not None:
        e.hp = e.max_hp = hp
    if elite and hasattr(e, 'make_elite'):
        e.make_elite(elite)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def foes():
    import game_world
    return [e for e in game_world.world[game_world.LAYER_ENEMY] if getattr(e, 'alive', True)]


def bot(mode='dodge', god=True, enhance_at=(), swap_at=(), keep_gauge=None):
    """프레임마다 부를 조작 함수를 만든다. enhance_at·swap_at은 그 프레임에 E·교체."""
    import balance_sim
    state = {}

    def each(i):
        p = P()
        if p is None or p.state == 'DEAD':
            return
        if god:
            p.hp = p.max_hp
        if keep_gauge is not None:
            lo, hi = keep_gauge
            if p.gauge.value < lo or p.gauge.value > hi:
                set_gauge(max(lo, min(hi, p.gauge.value)))
        if i in enhance_at:
            p.request_enhance()
        if i in swap_at:
            p.swap_weapon(strike=True)
        balance_sim.bot_step(p, mode, p.weapon.weapon_id, state)
    return each


def set_gauge(v):
    g = P().gauge
    g.value = v
    g.zone = g._zone_of(v)


def mark(name):
    R.marks.append((name, R.frame))
    R.tiles = []


def sheet(name):
    from PIL import Image
    if not R.tiles:
        return
    tw, th = R.tiles[0].size
    cols = 6
    rows = (len(R.tiles) + cols - 1) // cols
    im = Image.new('RGB', (tw * cols, th * rows))
    for i, t in enumerate(R.tiles):
        im.paste(t, ((i % cols) * tw, (i // cols) * th))
    im.save(os.path.join(R.out, f'sheet_{name}.png'))


SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace('scene_', '')] = fn
    return fn


def load_scenes():
    sys.modules.setdefault('record_demo', sys.modules[__name__])   # 장면 파일이 같은 촬영 상태(R)를 쓰게
    import demo_scenes                           # noqa: F401 (장면 정의: tools/demo_scenes.py)


# ----- 소리 합치기 -----
def _load(path):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    data, sr = sf.read(path, dtype='float32', always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    if sr != RATE:
        from math import gcd
        g = gcd(sr, RATE)
        data = resample_poly(data, RATE // g, sr // g, axis=0).astype('float32')
    return data[:, :2]


def mix_audio(total_frames, path):
    """적어 둔 효과음·음악을 한 줄(48kHz 스테레오 wav)로. SDL_mixer처럼 크기/128을 곱해 더한다."""
    import numpy as np
    import soundfile as sf
    import assets
    import config
    import options
    n = total_frames * RATE // FPS
    out = np.zeros((n, 2), dtype='float32')
    at = lambda f: f * RATE // FPS  # noqa: E731
    cache = {}
    for f, p, vol in R.sfx:
        if p not in cache:
            cache[p] = _load(p)
        d = cache[p]
        a = at(f)
        b = min(n, a + len(d))
        if b > a:
            out[a:b] += d[:b - a] * (vol / 128.0)
    # 음악: 곡이 바뀌면 앞 곡은 끊기고 새 곡은 기억한 자리에서 0.7초에 걸쳐 커진다 (assets.play_music)
    base = options.volume(config.MUSIC_VOLUME, options.music_level) * config.MUSIC_SET_GAIN.get(config.MUSIC_SET, 1.0) / 128.0
    duck = np.ones(n, dtype='float32')
    for f, k in R.duck:
        duck[at(f):] = k
    pos = {}
    events = R.music + [(total_frames, None)]
    for (f, name), (f2, _n2) in zip(events, events[1:]):
        if name is None:
            continue
        mp = assets.music_path(name)
        if not mp:
            continue
        if mp not in cache:
            cache[mp] = _load(mp)
        d = cache[mp]
        a, b = at(f), min(n, at(f2))
        if b <= a:
            continue
        start = pos.get(name, 0)
        idx = (start + np.arange(b - a)) % len(d)
        seg = d[idx] * base
        fade = min(b - a, int(assets.MUSIC_FADE_MS / 1000 * RATE))
        seg[:fade] *= np.linspace(0, 1, fade, dtype='float32')[:, None]
        tail = min(b - a, int(0.08 * RATE))                      # 끊기는 자리의 '틱' 소리를 없앤다
        seg[-tail:] *= np.linspace(1, 0, tail, dtype='float32')[:, None]
        out[a:b] += seg * duck[a:b, None]
        pos[name] = (start + b - a) % len(d)
    peak = float(np.abs(out).max()) or 1.0
    out = _limit(out)
    sf.write(path, out, RATE, subtype='PCM_16')
    return peak


def _limit(x, ceiling=0.89, block=240):
    """소리가 겹쳐 넘치는 곳만 잠깐 줄인다 (5ms 단위로 미리 보고 줄였다가 천천히 되돌린다). 찌그러뜨리지 않는다."""
    import numpy as np
    n = len(x) // block + 1
    pad = np.zeros((n * block, 2), dtype='float32')
    pad[:len(x)] = x
    peak = np.abs(pad).reshape(n, block * 2).max(axis=1)
    want = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9))
    ahead = np.minimum.reduce([np.append(1.0, want[:-1]), want, np.append(want[1:], 1.0), np.append(want[2:], [1.0, 1.0])])
    gain = np.empty(n, dtype='float32')
    cur = 1.0
    for i in range(n):
        cur = ahead[i] if ahead[i] < cur else cur + (ahead[i] - cur) * 0.05
        gain[i] = cur
    g = np.interp(np.arange(len(x)), np.arange(n) * block + block / 2, gain).astype('float32')
    return np.clip(x * g[:, None], -1.0, 1.0)


def mux(a, silent, frames):
    """소리를 합쳐 영상에 붙인다."""
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    wav = os.path.join(a.out, f'_{a.name}_audio.wav')
    peak = mix_audio(frames, wav)
    final = os.path.join(a.out, f'{a.name}.mp4')
    subprocess.run([ff, '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', final], check=True)
    print(f'완료: {final}  {frames / FPS:.1f}초, 효과음 {len(R.sfx)}번, 줄이기 전 소리 최댓값 {peak:.2f}')


def remix(a):
    with open(os.path.join(a.out, f'_{a.name}_audio_log.json'), encoding='utf-8') as f:
        log = json.load(f)
    R.sfx, R.music, R.duck = log['sfx'], log['music'], log['duck']
    mux(a, os.path.join(a.out, f'_{a.name}_video.mp4'), log['frames'])


def main():
    global _real_update_canvas, _real_get_events
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--scene', nargs='*', help='찍을 장면 이름들 (기본: 전부, 순서는 demo_scenes.ORDER)')
    ap.add_argument('--preview', action='store_true', help='영상 없이 모아 보기만')
    ap.add_argument('--name', default='demo', help='결과 파일 이름 (기본 demo -> demo.mp4)')
    ap.add_argument('--remix', action='store_true', help='다시 찍지 않고, 적어 둔 소리 기록으로 소리만 다시 합쳐 붙인다')
    a = ap.parse_args()
    R.out, R.preview = a.out, a.preview
    os.makedirs(a.out, exist_ok=True)
    if a.remix:
        return remix(a)

    import pico2d
    import pico2d.pico2d as p2
    import sdl2
    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, close_canvas, open_canvas
    import config
    import meta
    import options
    _real_update_canvas, _real_get_events = pico2d.update_canvas, pico2d.get_events
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')    # 사용자 저장·설정을 건드리지 않는다
    meta.reset()
    options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
    options.show_hints = False
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window()
    p2.print_fps = lambda: None
    w, h = ctypes.c_int(), ctypes.c_int()
    sdl2.SDL_GetRendererOutputSize(p2.renderer, ctypes.byref(w), ctypes.byref(h))
    R.W, R.H = w.value, h.value
    if (R.W, R.H) != (config.SCREEN_W, config.SCREEN_H):
        raise SystemExit(f'창 크기가 {R.W}x{R.H}: {config.SCREEN_W}x{config.SCREEN_H}로 뜨는 모니터에서 찍어야 한다')
    R.buf = (ctypes.c_ubyte * (R.W * R.H * 4))()
    import assets
    assets.preload()
    hook_sound()
    load_scenes()
    import demo_scenes
    names = a.scene or demo_scenes.ORDER
    silent = os.path.join(a.out, f'_{a.name}_video.mp4')
    if not a.preview:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        R.pipe = subprocess.Popen(
            [ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{R.W}x{R.H}', '-r', str(FPS),
             '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', silent],
            stdin=subprocess.PIPE)
    try:
        for name in names:
            mark(name)
            SCENES[name]()
            sheet(name)
            print(f'{name}: {(R.frame - R.marks[-1][1]) / FPS:.1f}초 (누적 {R.frame / FPS:.1f}초)', flush=True)
    finally:
        if R.pipe is not None:
            R.pipe.stdin.close()
            R.pipe.wait()
        close_canvas()
    timeline = [{'scene': n, 'start': round(f / FPS, 2)} for n, f in R.marks]
    with open(os.path.join(a.out, 'timeline.json'), 'w', encoding='utf-8') as f:
        json.dump({'fps': FPS, 'seconds': round(R.frame / FPS, 2), 'scenes': timeline}, f, ensure_ascii=False, indent=1)
    if a.preview:
        return
    with open(os.path.join(a.out, f'_{a.name}_audio_log.json'), 'w', encoding='utf-8') as f:   # 다시 합칠 때 쓴다 (--remix)
        json.dump({'frames': R.frame, 'sfx': R.sfx, 'music': R.music, 'duck': R.duck}, f)
    mux(a, silent, R.frame)

if __name__ == '__main__':
    main()
