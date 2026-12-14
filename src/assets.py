"""이미지·글꼴 로드와 캐시. 같은 파일은 한 번만 읽는다. pico2d는 실제로 그릴 때 불러온다."""
import json
import os
import sys


def resource_root(frozen=None, bundle=None):
    """에셋·데이터가 있는 폴더. 실행 파일(PyInstaller)이면 풀어 둔 폴더(sys._MEIPASS), 아니면 저장소 폴더."""
    if frozen is None:
        frozen = getattr(sys, 'frozen', False)
    if frozen:
        return bundle or getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


ROOT = resource_root()
ASSET_DIR = os.path.join(ROOT, 'assets')
DATA_DIR = os.path.join(ROOT, 'data')

_images = {}
draw_offset = (0, 0)  # 화면 흔들림. 세계(타일·캐릭터·이펙트)를 그릴 때만 정수 픽셀로 켠다
_fonts = {}


def image(relative_path):
    """assets/ 아래 이미지를 반환한다. 예: image('sprites/unified/n09_idle.png')"""
    if relative_path not in _images:
        from pico2d import load_image
        _images[relative_path] = load_image(os.path.join(ASSET_DIR, relative_path))
    return _images[relative_path]


_silhouettes = {}


def _write_cache(img, out):
    """임시 폴더 캐시 그림을 쓰고 불러올 경로를 돌려준다. 이 실행만의 파일에 먼저 쓰고 공유 이름으로 옮긴다.
    다른 실행(게임 두 개, 백신 검사)이 공유 파일을 쥐고 있어 옮길 수 없으면 이 실행의 파일을 그대로 쓴다
    (2026-11-26 버그 점검: 예전에는 PermissionError로 게임이 꺼졌다)."""
    root, ext = os.path.splitext(out)
    mine = f'{root}.{os.getpid()}.tmp{ext}'
    img.save(mine)
    try:
        os.replace(mine, out)
        return out
    except OSError:
        return mine


def _src_stamp(relative_path):
    """X1: 캐시 파일 이름에 넣는 원본의 크기·수정 시각 (그림이 바뀌면 이름이 달라져 새로 만든다)."""
    st = os.stat(os.path.join(ASSET_DIR, relative_path))
    return f'{st.st_size}-{st.st_mtime_ns}_'


def _read_cache(out):
    """X1: 앞선 실행이 만들어 둔 판이 있으면 읽는다 (Pillow로 다시 만드는 장당 4~9ms를 아낀다). 없거나 못 읽으면 None."""
    if not os.path.exists(out):
        return None
    try:
        from pico2d import load_image
        return load_image(out)
    except Exception:                                  # noqa: BLE001 (깨진 파일: 새로 만든다)
        return None


def silhouette(relative_path):
    """그림의 모양만 흰색으로 채운 판 (색 테두리용). 처음 한 번 Pillow로 만들어 임시 폴더에 두고 불러온다.
    알파는 원본 그대로(켜짐·꺼짐)라 픽셀 규칙을 지킨다. X1: 앞선 실행이 만든 파일이 있으면 그것을 읽는다."""
    if relative_path not in _silhouettes:
        import tempfile
        from PIL import Image
        from pico2d import load_image
        folder = os.path.join(tempfile.gettempdir(), 'haze_silhouettes')
        os.makedirs(folder, exist_ok=True)
        out = os.path.join(folder, _src_stamp(relative_path) + relative_path.replace('/', '_'))
        cached = _read_cache(out)
        if cached is not None:
            _silhouettes[relative_path] = cached
            return cached
        src = Image.open(os.path.join(ASSET_DIR, relative_path)).convert('RGBA')
        white = Image.new('RGBA', src.size, (255, 255, 255, 255))
        white.putalpha(src.getchannel('A'))
        _silhouettes[relative_path] = load_image(_write_cache(white, out))
    return _silhouettes[relative_path]


_outlines = {}


def outline_image(relative_path, radius, color=(6, 8, 14), rim=0, rim_color=(110, 140, 185)):
    """그림의 모양을 radius px만큼 부풀려 한 색으로 채운 판 (검은 테두리용). rim px만큼은 그 바깥에 rim_color 선을 더 두른다
    (어두운 방에서 검은 선이 묻히지 않게). 사방 (radius+rim) px 여백이 붙은 (w+2R)x(h+2R) 판이다 (R=radius+rim).
    원본 위치에 맞추려면 x는 그대로, y는 R만큼 내려 그리면 된다 (너비 차가 짝수라 가운데가 같다). 알파는 켜짐·꺼짐뿐이라 픽셀 규칙을 지킨다."""
    key = (relative_path, radius, color, rim, rim_color)
    if key not in _outlines:
        import tempfile
        from PIL import Image, ImageChops
        from pico2d import load_image
        folder = os.path.join(tempfile.gettempdir(), 'haze_outlines')
        os.makedirs(folder, exist_ok=True)
        tag = f'{radius}_{"-".join(map(str, color))}_{rim}_{"-".join(map(str, rim_color))}_' + _src_stamp(relative_path)
        out = os.path.join(folder, tag + relative_path.replace('/', '_'))
        cached = _read_cache(out)                      # X1: 앞선 실행이 만들어 둔 판 (예전에는 있어도 다시 만들었다)
        if cached is not None:
            _outlines[key] = cached
            return cached
        src = Image.open(os.path.join(ASSET_DIR, relative_path)).convert('RGBA')
        w, h = src.size
        big = radius + rim
        alpha = src.getchannel('A').point(lambda v: 255 if v > 0 else 0)
        padded = Image.new('L', (w + 2 * big, h + 2 * big), 0)
        padded.paste(alpha, (big, big))

        def grow(r):                                   # 둥근 모양(원 안의 칸)으로 부풀린다. 게임 실행에 numpy가 없어도 되게 Pillow만
            g = Image.new('L', padded.size, 0)         # (여백이 r 이상이라 offset이 가장자리를 넘겨 감싸도 빈칸끼리다)
            for oy in range(-r, r + 1):
                for ox in range(-r, r + 1):
                    if ox * ox + oy * oy <= r * r + 1:
                        g = ImageChops.lighter(g, ImageChops.offset(padded, ox, oy))
            return g
        inner = grow(radius)
        outer = grow(big) if rim else inner
        img = Image.new('RGBA', padded.size, (0, 0, 0, 0))
        img.paste(rim_color + (255,), (0, 0) + padded.size, outer)
        img.paste(color + (255,), (0, 0) + padded.size, inner)
        _outlines[key] = load_image(_write_cache(img, out))
    return _outlines[key]


def draw_image(img, x, y, flip=''):
    """이미지를 원본 크기(1배)로 정수 좌표에 그린다. x는 가운데, y는 아래 가장자리.

    픽셀 아트 규칙: 확대·축소·회전 없이 그리고, 위치는 항상 정수 픽셀에 맞춘다.
    """
    left = int(round(x)) - img.w // 2 + draw_offset[0]
    bottom = int(round(y)) + draw_offset[1]
    if flip:
        img.composite_draw(0, flip, left + img.w / 2, bottom + img.h / 2, img.w, img.h)
    else:
        img.draw_to_origin(left, bottom)


def draw_image_tinted(img, x, y, flip, color, alpha):
    """색을 곱하고 투명도를 줘서 그린다(잔상용). 크기·위치 규칙은 draw_image와 같고, 끝나면 원래대로 되돌린다."""
    from sdl2 import SDL_SetTextureColorMod
    SDL_SetTextureColorMod(img.texture, *color)
    img.opacify(alpha)
    try:
        draw_image(img, x, y, flip)
    finally:
        SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        img.opacify(1.0)


def draw_image_added(img, x, y, flip='', color=None, times=2):
    """더하기 섞기(밝게 겹치기)로 그린다: 같은 그림을 더해 하얗게 번쩍이게(기본 두 번) 하거나, color를 곱해 색 테두리를
    만들 때. 끝나면 원래대로."""
    from sdl2 import SDL_BLENDMODE_ADD, SDL_BLENDMODE_BLEND, SDL_SetTextureBlendMode, SDL_SetTextureColorMod
    SDL_SetTextureBlendMode(img.texture, SDL_BLENDMODE_ADD)
    if color is not None:
        SDL_SetTextureColorMod(img.texture, *color)
    try:
        for _ in range(times):                     # 두 번 더하면 거의 흰색 (어두운 옷도 밝게 보인다)
            draw_image(img, x, y, flip)
    finally:
        SDL_SetTextureBlendMode(img.texture, SDL_BLENDMODE_BLEND)
        if color is not None:
            SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def draw_image_mod(img, x, y):
    """곱하기 섞기(SDL_BLENDMODE_MOD)로 그린다: 아래 화면 색에 그림 색을 곱한다 (PC1 구운 빛 지도: 흰색은 그대로, 어두운 곳은 어둡게).
    끝나면 원래대로."""
    from sdl2 import SDL_BLENDMODE_BLEND, SDL_BLENDMODE_MOD, SDL_SetTextureBlendMode
    SDL_SetTextureBlendMode(img.texture, SDL_BLENDMODE_MOD)
    try:
        draw_image(img, x, y)
    finally:
        SDL_SetTextureBlendMode(img.texture, SDL_BLENDMODE_BLEND)


def draw_clip(img, left, bottom, w, h, x, y, flip='', scale=1):
    """시트에서 (left, bottom, w, h) 칸을 잘라 화면의 왼쪽 아래 (x, y)에 그린다. 정수 좌표만 쓰고,
    scale은 정수(최근접 확대)만 허용한다. 이펙트에서만 2배를 쓴다 (docs/pixel_rules.md)."""
    assert isinstance(scale, int) and scale >= 1, '배율은 정수만'
    x, y = int(round(x)) + draw_offset[0], int(round(y)) + draw_offset[1]
    dw, dh = w * scale, h * scale
    if flip:
        img.clip_composite_draw(left, bottom, w, h, 0, flip, x + dw / 2, y + dh / 2, dw, dh)
    else:
        img.clip_draw_to_origin(left, bottom, w, h, x, y, dw, dh)


def draw_clip_added(img, left, bottom, w, h, x, y, flip='', scale=1, alpha=1.0, color=None):
    """draw_clip을 더하기 섞기로 (빛 층 assets/light 전용: 시트 칸 둘레로 번지는 빛). color를 주면 그 색을 곱한다. 끝나면 원래대로."""
    from sdl2 import SDL_BLENDMODE_ADD, SDL_BLENDMODE_BLEND, SDL_SetTextureBlendMode, SDL_SetTextureColorMod
    SDL_SetTextureBlendMode(img.texture, SDL_BLENDMODE_ADD)
    if color is not None:
        SDL_SetTextureColorMod(img.texture, *color)
    img.opacify(alpha)
    try:
        draw_clip(img, left, bottom, w, h, x, y, flip, scale)
    finally:
        SDL_SetTextureBlendMode(img.texture, SDL_BLENDMODE_BLEND)
        SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        img.opacify(1.0)


def draw_clip_tinted(img, left, bottom, w, h, x, y, color, scale=1):
    """draw_clip에 색을 곱해서 (회색조로 구운 이펙트 색 층에 공격 색을 입힌다, tools/fxkit.export_tint). 끝나면 원래대로."""
    from sdl2 import SDL_SetTextureColorMod
    SDL_SetTextureColorMod(img.texture, *color)
    try:
        draw_clip(img, left, bottom, w, h, x, y, '', scale)
    finally:
        SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def draw_rect_color(left, bottom, w, h, color, alpha=1.0):
    """임의 색의 단색 사각형을 정수 좌표로 채운다 (직선 이펙트 같은 코드 그림용). 확대·회전 없이 사각형만 쓴다."""
    from sdl2 import SDL_SetTextureColorMod
    img = image('placeholder/px_white.png')
    SDL_SetTextureColorMod(img.texture, *color)
    img.opacify(alpha)
    try:
        draw_rect_image(img, left, bottom, w, h)
    finally:
        SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        img.opacify(1.0)


def draw_rect_image(img, left, bottom, w, h):
    """단색 사각형(placeholder/px_*.png)을 정수 좌표로 채운다. 무늬 없는 색 칸 전용."""
    img.draw_to_origin(int(round(left)) + draw_offset[0], int(round(bottom)) + draw_offset[1], int(round(w)), int(round(h)))


# 갈무리(Galmuri, SIL OFL 1.1) 픽셀 폰트. 글자는 폰트의 원래 크기로만 그린다(docs/pixel_rules.md 규칙 6).
FONT_SIZES = {'normal': 14, 'small': 11}   # 원본(도트 하나가 1px) 크기. 실제로는 이 값의 정수 배로 불러온다
FONT_MULTIPLES = {'normal': 1, 'small': 1, 'big': 3}  # 종류별 추가 배수 (big은 14px의 3배 = 42px, 제목용)


_sounds = {}


def _sfx_set(sfx_set=None):
    import config
    return sfx_set or config.SFX_SET


def sfx_path(name, sfx_set=None):
    """효과음 파일 경로 (S2-2). 'v3'은 assets/sfx_v3에 있으면 그것, 없으면 예전 assets/sfx. 'v2'는 예전 것만.
    S3: 'v3s2'는 assets/sfx_v3_s2(S2판 메뉴·착지) -> sfx_v3 -> sfx (config.SFX_CHAIN). S4: 'v4'는 assets/sfx_v4만.
    둘 다 없으면 config.SFX_FALLBACK의 대신 소리. 그래도 없으면 None."""
    import config
    s = _sfx_set(sfx_set)
    for folder in config.SFX_CHAIN[s]:
        p = os.path.join(ASSET_DIR, folder, name + '.wav')
        if os.path.exists(p):
            return p
    alt = config.SFX_FALLBACK.get(name)
    return sfx_path(alt, s) if alt else None


def sfx_gain(name, sfx_set=None):
    """효과음 음량 균형 배율. 예전 파일(assets/sfx)이면 config.SFX_GAIN, v3 파일이면 config.SFX_GAIN_V3 (없으면 1.0),
    v4 파일이면 config.SFX_V4_LEVEL x config.SFX_GAIN_V4 (S4)."""
    import config
    p = sfx_path(name, sfx_set)
    folder = os.path.basename(os.path.dirname(p)) if p else None
    if folder == config.SFX_DIRS['v1']:                                     # S6: 파일마다 그 시절의 크기
        if v1_origin(name) == 'v4':
            g = config.SFX_V4_LEVEL * config.SFX_GAIN_V4.get(name, 1.0)
            return g * config.FOOTSTEP_VOLUME if name == 'step' else g
        return config.SFX_V1_LEVEL * config.SFX_GAIN_V1.get(name, 1.0)
    if folder == config.SFX_DIRS['v6e2']:                                   # E3: 남겨 둔 E2판은 그때의 크기 (배율 없이)
        g = config.SFX_V6_LEVEL
        return g * config.FOOTSTEP_VOLUME if name == 'step' else g
    if folder == config.SFX_DIRS['v6e3']:                                   # E4: 남겨 둔 E3판은 그때의 배율(SFX_GAIN_V6_E3)
        g = config.SFX_V6_LEVEL * config.SFX_GAIN_V6_E3.get(name, 1.0)
        return g * config.FOOTSTEP_VOLUME if name == 'step' else g
    if folder == config.SFX_DIRS.get('v6s5'):                               # Z2: 남겨 둔 N-00 합성판(S5·N1·N2)은 그때처럼 배율 없이
        return config.SFX_V6_LEVEL
    if folder == config.SFX_DIRS['v6']:                                     # E2 v6(ElevenLabs): v5와 같은 규칙, 제 배율
        g = config.SFX_V6_LEVEL * config.SFX_GAIN_V6.get(name, 1.0)
        return g * config.FOOTSTEP_VOLUME if name == 'step' else g
    if folder == config.SFX_DIRS['v5']:                                     # W-F v5: v4와 같은 규칙, 제 배율
        g = config.SFX_V5_LEVEL * config.SFX_GAIN_V5.get(name, 1.0)
        return g * config.FOOTSTEP_VOLUME if name == 'step' else g
    if folder in (config.SFX_DIRS['v3'], config.SFX_DIRS['v3s2'], config.SFX_DIRS['v4']):
        if folder == config.SFX_DIRS['v4']:
            g = config.SFX_V4_LEVEL * config.SFX_GAIN_V4.get(name, 1.0)
        else:
            g = config.SFX_V3_LEVEL * config.SFX_GAIN_V3.get(name, 1.0)
        return g * config.FOOTSTEP_VOLUME if name == 'step' else g          # S3 발소리는 따로 크기 값
    return config.SFX_GAIN.get(name, 1.0)


_v1_manifest = {}


def v1_origin(name):
    """S6 v1 파일의 출처 (assets/sfx_v1/MANIFEST.json): 'b2d216c' / 'b2d216c renamed' / 'e64650d pre-kenney' / 'v4'."""
    import config
    if not _v1_manifest:
        try:
            with open(os.path.join(ASSET_DIR, config.SFX_DIRS['v1'], 'MANIFEST.json'), encoding='utf-8') as f:
                _v1_manifest.update(json.load(f)['sounds'])
        except (OSError, ValueError, KeyError):
            _v1_manifest['?'] = {}
    return _v1_manifest.get(name, {}).get('origin')


def single_layer():
    """S6: 게임이 v1(2차 발표 소리)을 쓰면 True. 11/18에 한 소리였던 사건(적을 맞힘, 각성·위험 구간 휘두르기)은
    지금 두 소리를 겹쳐 내는데, v1에서는 그때처럼 한 소리만 낸다 (weapon.Weapon._hit, _swing_sound)."""
    import config
    return config.SFX_SET == 'v1'


_channels_ready = [False]


def sound(name, sfx_set=None):
    """효과음 파일(sfx_path)을 불러와 캐시한다. 오디오를 쓸 수 없거나 파일이 없으면 None."""
    path = sfx_path(name, sfx_set)
    key = path or ('?', name)
    if key not in _sounds:
        try:
            if not _channels_ready[0]:                 # v7 효과음 v3: 휘두르기·무기·재질·처치 소리가 겹친다 (기본 8 -> 32)
                _channels_ready[0] = True
                from sdl2.sdlmixer import Mix_AllocateChannels
                Mix_AllocateChannels(32)
            from pico2d import load_wav
            wav = load_wav(path) if path else None
            if wav is not None:
                import config
                import options
                wav.set_volume(options.volume(config.SFX_VOLUME * sfx_gain(name, sfx_set), options.sfx_level))
            _sounds[key] = wav
        except Exception:
            _sounds[key] = None
    return _sounds[key]


def sfx_names(sfx_set=None):
    """그 묶음(없으면 지금 묶음)에서 부를 수 있는 소리 이름 (그 묶음이 찾는 폴더들의 파일 이름. v4는 sfx_v4만)."""
    import config
    names = set()
    for s in config.SFX_CHAIN[_sfx_set(sfx_set)]:
        folder = os.path.join(ASSET_DIR, s)
        if os.path.isdir(folder):
            names |= {f[:-4] for f in os.listdir(folder) if f.endswith('.wav')}
    return sorted(names)


PRELOAD_FOLDERS = ('sprites/unified', 'effects', 'props', 'props/boss', 'decor', 'tiles', 'ui', 'backgrounds', 'portraits', 'placeholder')


def preload(sounds=True):
    """게임이 쓰는 그림(과 효과음)을 시작할 때 한 번에 읽는다 (2026-11-21). 처음 쓰는 순간 읽으면 그 프레임이
    끊긴다(점검 도구 smoke_run: 첫 방 입장 약 45ms). 모두 읽는 데 약 0.7초. 읽은 그림 수를 돌려준다."""
    import glob
    count = 0
    for folder in PRELOAD_FOLDERS:
        for path in sorted(glob.glob(os.path.join(ASSET_DIR, folder, '*.png'))):
            image(folder + '/' + os.path.basename(path))
            count += 1
    for path in sorted(glob.glob(os.path.join(ASSET_DIR, 'sprites', 'unified', '*.png'))):
        name = os.path.basename(path)
        if name.startswith(('enemy_', 'boss_')):           # 적 테두리(얇은 테두리·정예) 판도 미리 만든다 (싸우는 중 끊기지 않게)
            silhouette('sprites/unified/' + name)
    if sounds:
        for name in sfx_names():
            sound(name)
    return count


# ----- X1 (2026-12-15) 조금씩 미리 읽기: 보스가 나타나면 쓸 것을 넣고 프레임마다 시간 한도 안에서 읽는다 (boss_warm) -----
_warm_jobs = []          # [(열쇠, 함수)] 앞에서부터
_warm_done = set()       # 읽었거나 대기열에 있는 열쇠


def queue_warm(jobs, front=False):
    """(열쇠, 함수) 목록을 미리 읽기 대기열에 넣는다. 이미 넣은 열쇠는 건너뛴다. front면 맨 앞에 (넣은 순서 그대로)."""
    new = []
    for key, fn in jobs:
        if key in _warm_done:
            if front:                                  # 아직 대기열에 있으면 앞으로 당긴다
                for i, (k, f) in enumerate(_warm_jobs):
                    if k == key:
                        new.append(_warm_jobs.pop(i))
                        break
            continue
        _warm_done.add(key)
        new.append((key, fn))
    if front:
        _warm_jobs[:0] = new
    else:
        _warm_jobs.extend(new)
    return len(new)


def tick_warm(budget_ms, job_ms=0.0):
    """대기열에서 읽는다: 지금까지 쓴 시간 + job_ms(한 건의 어림)가 budget_ms를 넘지 않는 동안 다음 것을 시작한다.
    job_ms가 0이면 적어도 하나는 읽는다. 하나가 한도를 넘겨도 끊지 않는다 (그림 한 장의 테두리 판이 4~9ms). 읽은 수를 돌려준다."""
    if not _warm_jobs:
        return 0
    import time
    t0 = time.perf_counter()
    n = 0
    while _warm_jobs:
        used = (time.perf_counter() - t0) * 1000
        if (used + job_ms > budget_ms) if job_ms else (n > 0 and used >= budget_ms):
            break
        key, fn = _warm_jobs.pop(0)
        try:
            fn()
        except Exception:                              # noqa: BLE001 (없는 파일 등: 그릴 때 원래대로 처리된다)
            pass
        n += 1
    return n


def warm_left():
    return len(_warm_jobs)


def warm_all():
    """대기열을 모두 읽는다 (테스트·도구)."""
    while _warm_jobs:
        tick_warm(1e9)


def reset_warm():
    _warm_jobs.clear()
    _warm_done.clear()


def load_music_quiet(name):
    """곡 파일을 틀지 않고 읽어 둔다 (play_music이 그 곡을 처음 틀 때 읽느라 멈추지 않게). 소리가 꺼져 있으면 아무것도 안 한다."""
    import config
    if not config.SOUND_ENABLED or name in _music:
        return
    path = music_path(name)
    if path is None:
        return
    try:
        from pico2d import load_music
        _music[name] = load_music(path)
    except Exception:                                  # noqa: BLE001
        pass


_variant_turn = {}
_variant_rng = __import__('random').Random(5)


def variant_of(name):
    """자주 나는 소리는 3버전을 차례로 돌린다 (같은 소리가 기관총처럼 반복되지 않게, 직전과 늘 다르다). 그 밖의 소리는 그대로."""
    import config
    n = config.SFX_VARIANT_COUNT.get(name) or getattr(config, 'SFX_VARIANTS_Z2', {}).get(name)
    if n:                                       # S3 발소리: 변주 n개 가운데 직전과 다른 것을 무작위로
        last = _variant_turn.get(name)
        k = _variant_rng.choice([i for i in range(n) if i != last])
        _variant_turn[name] = k
        return name if k == 0 else f'{name}_v{k + 1}'
    if name not in config.SFX_VARIANTS and name not in config.SFX_VARIANTS_NEW and name not in config.SFX_VARIANTS_S5:
        return name
    k = _variant_turn.get(name, 0)
    _variant_turn[name] = (k + 1) % 3
    return name if k == 0 else f'{name}_v{k + 1}'


sfx_clock = __import__('time').perf_counter     # 소리 수 제한(SFX_LIMIT)의 시계. 창 없는 봇 싸움은 게임 시간으로 바꿔 끼운다
_recent = {}
_duck = {}      # Z2: 덕킹이 끝나는 게임 시각 ('until')


def duck(name, now=None):
    """Z2: 큰 N-00 순간(config.SFX_DUCK, 이름 -> 초)이 나면 그동안 자주 나는 작은 N-00 소리(config.SFX_DUCKED, 이름 -> 배율)를
    줄여 낸다 (폭발·대검 위에 피격·그을음·검 맺힘이 쌓여 깨지지 않게, 큰 순간이 들리게). 이 소리에 곱할 배율을 돌려준다.
    이미 나고 있는 소리는 그대로 둔다(새로 나는 것만)."""
    import config
    now = sfx_clock() if now is None else now
    hold = config.SFX_DUCK.get(name)
    if hold:
        _duck['until'] = max(_duck.get('until', 0.0), now + hold)
    g = config.SFX_DUCKED.get(name)
    if g is not None and now < _duck.get('until', 0.0):
        return g
    return 1.0


def limited(name):
    """S5: config.SFX_LIMIT에 있는 소리가 한꺼번에 여러 번 나면 거른다 (검 여섯 자루가 같은 소리를 여섯 번 겹쳐 깨지지 않게).
    거르면 True (그때는 시각을 적지 않는다)."""
    import config
    rule = config.SFX_LIMIT.get(name)
    if not rule:
        return False
    gap, voices, window = rule
    now = sfx_clock()
    times = [t for t in _recent.get(name, ()) if now - t < window]
    if (times and now - times[-1] < gap) or len(times) >= voices:
        _recent[name] = times
        return True
    times.append(now)
    _recent[name] = times
    return False


# ======================= Z2-fix (12/15): 넘치지 않게 여유 맞추기 =======================
# 한 번 칠 때 휘두름·명중·각성 강조·맞는 쪽 소리가 같은 프레임에 나고, 파일마다 게임 크기 -4~-8 dBFS라 셋만 같이 서도 0 dBFS를 넘었다
# (12/14 N-00 봇 대결 판 전체 +4~+7.5 dBFS, 일반 방도 같은 길). 전체를 낮추면 설정 8/8에서 판 전체가 작아지고 타격 힘이 빠진다.
# 그래서 소리를 낼 때마다 아직 울리는 소리들의 실제 표본을 게임 크기로 더해 보고, 넘칠 때만 채널 크기(Mix_Volume)를 줄인다.
# 지휘(12/15 둘째): 재질 겹과 휘두름은 타격감의 절반이니 새로 나는 타격 묶음보다 '이미 나고 있는 것'을 먼저 누르고, 줄이는 양에 한도를 둔다.
# 한도로 못 막는 넘침은 받아들인다(얼마나 남는지는 tools/z2/balance_table.py). 줄이는 차례:
#   1. 앞 프레임에 난 소리의 꼬리(0.06초 넘게 지난 것)와 앞 프레임의 덜 중요한 소리 (최대 config.SFX_HEADROOM_CUT_DB 'tail'·'low')
#   2. 앞 프레임(0.06초 안)에 난 그 밖의 소리 (각 종류의 한도까지)
#   3. 이 프레임의 덜 중요한 소리(발소리·구슬·강조)와 같은 이름 겹(적 둘을 한 번에 친 둘째 명중)
#   4. 이 프레임의 타격 묶음(명중·재질 겹·휘두름·발사·그 밖): 모두 같은 배율로 (명중 최대 -3dB, 재질·휘두름은 명중보다 2dB 넘게 더 줄지 않게).
#      1~3은 음악 몫을 비운 한도(headroom_ceiling)로, 4는 효과음만으로 0 dBFS(HEADROOM_BUNDLE_CEIL)를 넘을 때만 (음악과 합친 남는 넘침은 받아들인다)
#   새 소리가 덜 중요한 소리·예고·같은 이름 겹이면 3까지만 (그것 때문에 타격 묶음을 줄이지 않는다). 예고 소리는 줄이지 않는다.
HEADROOM_CEIL = 10 ** (-1.0 / 20)          # 효과음끼리 더한 최대가 -1 dBFS를 넘지 않게 (음악이 꺼져 있을 때)
HEADROOM_TOTAL = 10 ** (-0.3 / 20)         # 음악까지 더해도 이 아래 (headroom_ceiling)
HEADROOM_LOW_MIN = 10 ** (-14.0 / 20)      # 가장 깊은 바닥 (꼬리·덜 중요한 소리)
HEADROOM_SAME = 0.06                       # '같은 순간'(같은 타격의 겹)으로 보는 간격(초). 이보다 오래된 앞 소리는 꼬리
HEADROOM_LOOK = 0.1                        # 새 소리의 앞 몇 초를 견주나 (최대는 거의 앞 30ms 안에 있다. 계산 시간 때문에 짧게)
HEADROOM_SMALL = 0.03                      # 이보다 작게 울리는 앞 소리는 표본 대신 최대값만 더한다 (위상과 상관없이 넘지 않는 쪽, 계산 시간)
HEADROOM_CASES = 3                         # 묶음 경계 위상의 경우를 이만큼까지 본다
HEADROOM_BUNDLE_GAP = 2.0                  # 한 타 안에서 재질 겹·휘두름이 명중보다 더 줄 수 있는 dB
HEADROOM_BUNDLE_CEIL = 1.0                 # 타격의 몸통(바로 앞 프레임·새 묶음)은 효과음만으로 0 dBFS를 넘을 때만 줄인다 (지휘: 타격 묶음을 지키고 남는 넘침은 받아들임)
# SDL_mixer는 새 소리를 다음 1024표본(23ms) 묶음에서 시작한다(pico2d Mix_OpenAudio). 그래서 두 소리가 실제로 어긋나는 표본 수는
# 부른 시각의 차를 1024로 내림하거나 올림한 것 둘 중 하나다 (12/15 실제 창 실행: 부른 시각대로 정확히 예측하면 0.26dB 넘쳤다).
# 같은 프레임에 부른 소리(차가 HEADROOM_FRAME표본 미만)는 보통 같은 묶음에서 함께 시작하고, 사이에 경계가 끼면 앞 소리가 한 묶음 먼저다.
# 두 경우를 위상까지 따로 더해 큰 쪽을 본다. 다른 프레임에 난 앞 소리는 두 정렬 중 큰 절댓값으로 더한다 (위상이 맞물리는 최악)
HEADROOM_QUANT = 1024
HEADROOM_FRAME = 128                       # 이보다 가까이 부른 소리는 같은 프레임(한 번의 update 안)으로 본다 (2.9ms)
_pcm = {}


def headroom_ceiling():
    """효과음끼리 더한 최대의 한도. 음악이 깔려 있으면 그 최대(config.SFX_HEADROOM_MUSIC_PEAK x 지금 음악 크기)만큼 비워 둔다.
    지휘(12/15): '효과음 + 새 N-00 곡(3페이즈 판, 설정 8/8)을 합쳐 0dBFS를 넘지 않게'. 8/8이면 -3.4 dBFS, 음악을 끄면 -1 dBFS."""
    import config
    import options
    mus = getattr(config, 'SFX_HEADROOM_MUSIC_PEAK', 0.0) * options.volume(config.MUSIC_VOLUME, options.music_level) / 128.0
    return max(0.3, min(HEADROOM_CEIL, HEADROOM_TOTAL - mus))


def headroom_class(name):
    """여유 맞추기의 종류: 'warn'(예고, 줄이지 않음) 'hit'(주인공 명중) 'layer'(재질 겹·휘두름·발사) 'low'(발소리·구슬·강조) 'other'."""
    import config
    if name:
        for cls, pre in config.SFX_HEADROOM_CLASSES:
            if name.startswith(pre):
                return cls
    return 'other'


def headroom_floor(key):
    """종류(또는 'tail'·'twin')의 가장 작은 채널 배율."""
    import config
    return 10 ** (-config.SFX_HEADROOM_CUT_DB[key] / 20)


# 게임 실행 코드는 numpy를 쓰지 않는다(tests/test_runtime_deps.py, 실행 파일에 없다). 표본 더하기는 표준 라이브러리 audioop(C)로:
# 32비트 정수 조각, 1.0 = 2**23 (여러 소리를 더해도 넘치지 않게 위로 8비트를 남긴다). 계산을 줄이려고 표본을 하나 건너 쓴다(22050Hz).
HEADROOM_SCALE = 1 << 23
HEADROOM_RATE = 22050
_frag32 = {}
_au = []


def _audioop():
    """audioop 모듈 (없으면 None: 파이썬 3.13부터 빠졌다. 그때는 여유 맞추기를 하지 않는다)."""
    if not _au:
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', DeprecationWarning)
                import audioop
            _au.append(audioop)
        except Exception:
            _au.append(None)
    return _au[0]


_audioop()                                 # 첫 소리 때 불러오며 멈칫하지 않게 시작할 때 불러 둔다


def _samples(path):
    """wav 표본(16비트 모노 44.1kHz의 바이트). 다른 꼴이면 None (그 소리는 여유 맞추기에서 뺀다)."""
    if path not in _pcm:
        x = None
        try:
            import wave
            with wave.open(path, 'rb') as w:
                if w.getnchannels() == 1 and w.getsampwidth() == 2 and w.getframerate() == 44100:
                    x = w.readframes(w.getnframes())
        except Exception:
            x = None
        _pcm[path] = x
    return _pcm[path]


def _game_frag(path, k):
    """그 파일을 게임 크기 k(채널 배율 1일 때 0~1)로 한 32비트 조각 (표본 하나 건너, 1.0 = HEADROOM_SCALE). 없으면 None."""
    au = _audioop()
    raw = _samples(path) if path else None
    if au is None or raw is None:
        return None
    if path not in _frag32:
        import array
        a = array.array('i')
        a.frombytes(au.lin2lin(raw, 2, 4))
        _frag32[path] = au.mul(a[::2].tobytes(), 4, 1.0 / 256)
    return au.mul(_frag32[path], 4, k)


class Headroom:
    """울리고 있는 소리들(시작 시각, 게임 크기 표본, 채널 배율, 종류, 바닥, 채널)과 새 소리의 배율 계산.
    게임(play_sound)과 섞음 점검 도구(tools/z2/mixdown.py)가 같은 것을 쓴다."""

    def __init__(self):
        self.live = []

    def clear(self):
        self.live = []

    def start(self, now, x, low=None, ch=None, name=None):
        """새 소리 x(게임 크기, 채널 배율 1일 때)를 now에 낸다 (low는 예전 호출과 맞추려고 남긴 것, 종류는 이름으로 정한다).
        x는 _game_frag의 조각, 또는 (점검 도구·시험) 44.1kHz -1~1 표본 배열. (새 소리의 채널 배율, [(줄인 앞 소리, 새 채널 배율)])."""
        au = _audioop()
        if au is None:
            return 1.0, []
        if hasattr(x, 'astype'):                    # 도구·시험이 주는 표본 배열 (numpy는 도구 쪽에만 있다)
            frag = (x[::2] * HEADROOM_SCALE).astype('<i4').tobytes()
        else:
            frag = x
        R, Q, FR = HEADROOM_RATE, HEADROOM_QUANT // 2, HEADROOM_FRAME // 2
        N = len(frag) // 4
        self.live = [e for e in self.live if (now - e['t']) * R < e['n']]
        n = min(N, int(HEADROOM_LOOK * R))
        nb = n * 4
        zero = bytes(nb)
        cls = headroom_class(name)

        def part(e, o):
            p = e['frag'][o * 4:o * 4 + nb]
            return p + bytes(nb - len(p)) if len(p) < nb else p
        # SDL_mixer의 묶음 경계: 앞 소리의 실제 어긋남은 off를 Q로 내림(base) 또는 올림(base+Q). 새 소리가 묶음 안 어디(u)에서
        # 부려졌느냐에 따라 u < r(= off % Q)인 앞 소리만 올림이 된다. u 후보(0과 각 r)마다 위상까지 더해 가장 큰 것을 본다
        items = []                                  # [앞 소리(None이면 새 소리), 내림 조각, 올림 조각, r, 지금 배율, 바닥, 차례]
        frame = []
        for e in self.live:
            off = int((now - e['t']) * R)
            r = off % Q
            base = off - r
            if off < FR:
                frame.append(e)
            st = self._stage(e, off, now)
            s0, s1 = part(e, base), part(e, base + Q)
            items.append([e, s0, s1, r, e['g'], min(e['floor'], headroom_floor('tail')) if st == 1 else e['floor'], st,
                          max(au.max(s0, 4), au.max(s1, 4)) / HEADROOM_SCALE])
        twin = cls in ('hit', 'layer') and name is not None and any(e.get('name') == name for e in frame)
        floor = 1.0 if cls == 'warn' else headroom_floor('twin' if twin else cls)
        bundle = cls == 'hit' or any(e['cls'] == 'hit' for e in frame)
        y = frag[:nb]
        me = [None, y, y, -1, 1.0, floor, 0 if cls == 'warn' else 3 if (cls == 'low' or twin) else 4, 1.0]
        items.append(me)
        if me[6] == 4:                              # 타격 묶음은 새 소리가 올 때마다 1.0에서 다시 푼다 (먼저 온 재질 겹만 많이 줄어 있지 않게)
            for it in items[:-1]:
                if it[6] == 4:
                    it[4] = 1.0
        for it in items:                            # 한 타 안: 재질 겹·휘두름은 명중보다 2dB 넘게 더 줄지 않게
            if it[6] == 4 and bundle and (it[0] is None and cls != 'hit' or it[0] is not None and it[0]['cls'] != 'hit'):
                it[5] = max(it[5], headroom_floor('hit') * 10 ** (-HEADROOM_BUNDLE_GAP / 20))
        big = [it for it in items if it[0] is None or it[4] * it[7] >= HEADROOM_SMALL]
        small = [it for it in items if not (it[0] is None or it[4] * it[7] >= HEADROOM_SMALL)]
        us = sorted({0} | {it[3] for it in big if it[3] > 0})
        if len(us) > HEADROOM_CASES:                # 경우가 많으면 고르게 (계산 시간)
            k = HEADROOM_CASES - 1
            us = [us[round(i * (len(us) - 1) / k)] for i in range(k + 1)]
        ceil = headroom_ceiling()

        def peak_of(stage):
            """차례 stage의 소리들에 곱할 f -> 가장 큰 경우의 최대. 나머지 소리의 합은 경우마다 한 번만 더한다."""
            fixed = []
            for u in us:
                acc = zero
                for it in big:
                    if it[6] != stage and it[4] > 0:
                        acc = au.add(acc, au.mul(it[2] if u < it[3] else it[1], 4, it[4]), 4)
                fixed.append(acc)
            mem = [it for it in big if it[6] == stage]
            rest = sum(it[4] * it[7] for it in small if it[6] != stage)
            mem_s = [it for it in small if it[6] == stage]

            def f_peak(f):
                best = 0
                for u, acc in zip(us, fixed):
                    for it in mem:
                        g = max(it[4] * f, it[5])
                        if g > 0:
                            acc = au.add(acc, au.mul(it[2] if u < it[3] else it[1], 4, g), 4)
                    best = max(best, au.max(acc, 4))
                return best / HEADROOM_SCALE + rest + sum(max(it[4] * f, it[5]) * it[7] for it in mem_s)
            return f_peak
        # 차례: 꼬리·앞 프레임 덜 중요한 것(1) -> 이 프레임 덜 중요한 것·같은 이름 겹(3) -> 바로 앞 프레임의 몸통(2) -> 새 타격 묶음(4).
        # 1·3은 음악 몫을 비운 한도로, 2·4(타격의 몸통)는 효과음만으로 HEADROOM_BUNDLE_CEIL을 넘을 때만.
        # 덜 중요한 새 소리·예고·같은 이름 겹 때문에는 1·3만 (타격의 몸통을 누르지 않는다)
        order = (1, 3) if me[6] in (0, 3) else (1, 3, 2, 4)
        if n and peak_of(-1)(1.0) > ceil:
            for stage in order:
                lim = ceil if stage in (1, 3) else max(ceil, HEADROOM_BUNDLE_CEIL)
                pk = peak_of(stage)
                if pk(1.0) <= lim:                  # 이 한도 안이면 그만 (2·4는 느슨한 한도라 1·3을 못 맞춰도 여기서 끝날 수 있다)
                    break
                if not any(it[6] == stage and it[4] > it[5] for it in items):
                    continue
                if pk(0.0) > lim:                   # 바닥까지 줄여도 넘친다: 바닥까지 두고 다음 차례
                    f = 0.0
                else:
                    lo, hi = 0.0, 1.0
                    for _ in range(8):
                        m = (lo + hi) / 2
                        lo, hi = (m, hi) if pk(m) <= lim else (lo, m)
                    f = lo
                for it in items:
                    if it[6] == stage:
                        it[4] = max(it[4] * f, it[5])
                if f > 0.0:
                    break
        changes = []
        for it in items[:-1]:
            if abs(it[4] - it[0]['g']) > 1e-6:      # 같은 프레임 묶음은 되올라갈 수도 있다 (아직 믹서가 섞기 전)
                it[0]['g'] = it[4]
                changes.append((it[0], it[4]))
        self.live.append(dict(t=now, x=x, frag=frag, n=N, g=me[4], cls=cls, floor=floor, twin=twin, low=cls == 'low', ch=ch, name=name))
        return me[4], changes

    @staticmethod
    def _stage(e, off, now):
        """앞 소리를 줄이는 차례 (0이면 줄이지 않는다)."""
        if e['cls'] == 'warn':
            return 0
        if off >= HEADROOM_FRAME:                   # 앞 프레임
            if now - e['t'] > HEADROOM_SAME or e['cls'] == 'low':
                return 1
            return 2
        return 3 if (e['cls'] == 'low' or e.get('twin')) else 4


headroom = Headroom()


def headroom_low(name):
    """덜 중요한 소리인가 (예전 도구·시험이 부르는 이름)."""
    return headroom_class(name) == 'low'


def _play_chunk(wav, gain):
    """채널을 받아 소리를 내고 그 채널 크기를 gain(0~1)으로 둔다 (pico2d Wav.play는 채널 번호를 버린다). 채널 번호(-1이면 못 냄)."""
    if not hasattr(wav, 'wav'):                    # pico2d Wav가 아닌 것(테스트·기록 도구의 가짜 소리)
        wav.play()
        return -1
    try:
        from sdl2.sdlmixer import Mix_GroupAvailable, Mix_PlayChannel, Mix_Volume
    except Exception:
        wav.play()
        return -1
    # 빈 채널을 먼저 받아 크기를 정한 뒤 낸다 (내고 나서 정하면 그 사이 믹서가 한 묶음을 그 채널의 예전 크기로 섞을 수 있다)
    ch = Mix_GroupAvailable(-1)
    if ch < 0:
        return -1                                  # 빈 채널이 없으면 예전(Mix_PlayChannel(-1))처럼 소리가 빠진다
    Mix_Volume(ch, int(round(128 * gain)))
    return Mix_PlayChannel(ch, wav.wav, 0)


def _set_channel(e, gain):
    """먼저 난 소리의 채널 크기를 바꾼다 (그 채널에 아직 같은 소리가 울릴 때만)."""
    try:
        from sdl2.sdlmixer import Mix_GetChunk, Mix_Playing, Mix_Volume
        import ctypes
        ch = e.get('ch')
        if ch is None or ch < 0 or not Mix_Playing(ch):
            return
        cur = Mix_GetChunk(ch)
        if cur and ctypes.addressof(cur.contents) == e.get('chunk'):
            Mix_Volume(ch, int(round(128 * gain)))
    except Exception:
        pass


def play_sound(name):
    """효과음 재생. 소리가 꺼져 있거나 오디오가 없으면 조용히 넘어간다."""
    import config
    if not config.SOUND_ENABLED:
        return
    if limited(name):
        return
    base, name = name, variant_of(name)
    wav = sound(name)
    if wav is not None:
        import options
        vol = options.volume(config.SFX_VOLUME * sfx_gain(base) * duck(base), options.sfx_level)   # 설정 크기 x 소리별 균형 x 덕킹(Z2)
        wav.set_volume(vol)
        gain, changes, x = 1.0, [], None
        if getattr(config, 'SFX_HEADROOM', False):
            x = _game_frag(sfx_path(name), vol / 128.0)
            if x is not None:
                gain, changes = headroom.start(sfx_clock(), x, None, name=base)
                for e, g in changes:
                    _set_channel(e, g)
        ch = _play_chunk(wav, gain)
        if x is not None and headroom.live:
            e = headroom.live[-1]
            e['ch'] = ch
            try:
                import ctypes
                e['chunk'] = ctypes.addressof(wav.wav.contents)
            except Exception:
                e['chunk'] = None


_own = {}


def has_own(name, sfx_set=None):
    """W-F: 그 묶음에 이 이름의 제 파일이 있는가 (대신 소리 SFX_FALLBACK로 풀리는 것은 아니다). 묶음·이름마다 한 번만 찾는다."""
    s = _sfx_set(sfx_set)
    key = (s, name)
    if key not in _own:
        p = sfx_path(name, s)
        _own[key] = bool(p) and os.path.basename(p) == name + '.wav'
    return _own[key]


def play_new(name, *old, borrow=True):
    """W-F 새 사건의 전용 소리 (무기 개편 W-A~W-E 뒤에 생긴 사건: 차징·주먹·사슬 휘두르기·장전·구슬·함정 등).
    지금 묶음에 그 이름의 파일이 있으면(v5) 그것을 내고 True. 없으면(v1·v4 등 예전 묶음) 예전에 그 자리에서 내던 소리 old를
    그대로 내고 False (old가 없으면 예전처럼 조용하다). borrow=False면 예전 소리를 내지 않고 False만 돌려준다
    (부르는 쪽이 예전의 여러 겹 소리 고르기를 직접 할 때)."""
    if has_own(name):
        play_sound(name)
        return True
    if borrow:
        for o in old:
            play_sound(o)
    return False


_music = {}
current_music = None   # 지금 틀고 있는 곡 이름 (없으면 None)


MUSIC_EXTS = ('.ogg', '.mp3', '.wav')      # v7 (2026-11-24): OpenGameArt 곡은 ogg·mp3 그대로 쓴다 (SDL_mixer가 읽는다)
MUSIC_FADE_MS = 700                        # 곡이 바뀔 때 새 곡이 서서히 커지는 시간
_music_pos = {}                            # 곡 이름 -> 마지막으로 멈춘 위치(초). 전투곡 <-> 탐험곡을 오가도 처음부터 다시 틀지 않는다


def music_path(name, music_set=None):
    """고른 묶음 폴더(config.MUSIC_SET: 'v3' = assets/music_v3, 'v2' = assets/music)의 <name>.(ogg|mp3|wav). 없으면 None.
    S5: 다른 묶음으로 넘어가지 않는다."""
    import config
    folder = config.MUSIC_DIRS[music_set or config.MUSIC_SET]
    for ext in MUSIC_EXTS:
        p = os.path.join(ASSET_DIR, folder, name + ext)
        if os.path.exists(p):
            return p
    return None


# Z1 (2026-12-14): 같은 무리의 곡(페이즈마다 한 판, 길이가 표본까지 같다)은 바뀌어도 지금 위치에서 이어 간다.
# 무리 밖에서 들어오면 늘 처음(도입)부터. 끝 곡(MUSIC_ONCE)은 반복하지 않고 바로(서서히 커지지 않고) 시작한다.
MUSIC_GROUPS = {'origin_p1': 'origin', 'origin_p2': 'origin', 'origin_p3': 'origin'}
MUSIC_ONCE = ('origin_end',)
MUSIC_LINK_FADE_MS = 150                   # 같은 무리 안에서 넘어갈 때 (페이즈 전환의 정적 뒤라 짧게)


def music_loops(name):
    """SDL_mixer 반복 횟수: -1 = 끝없이, 1 = 한 번."""
    return 1 if name in MUSIC_ONCE else -1


def music_start_pos(old, name, old_pos):
    """새 곡을 어디서 시작할까(초). old_pos = 지금 곡이 멈춘 위치."""
    if name in MUSIC_ONCE:
        return 0.0
    g = MUSIC_GROUPS.get(name)
    if g is not None:
        return float(old_pos) if MUSIC_GROUPS.get(old) == g else 0.0
    return _music_pos.get(name, 0.0)


def music_fade_ms(old, name):
    if name in MUSIC_ONCE:
        return 0
    if MUSIC_GROUPS.get(name) is not None and MUSIC_GROUPS.get(old) == MUSIC_GROUPS.get(name):
        return MUSIC_LINK_FADE_MS
    return MUSIC_FADE_MS


def play_music(name):
    """배경음악을 반복 재생한다. 같은 곡이 이미 나오고 있으면 그대로 둔다.
    v7: 곡이 바뀌면 지금 곡의 위치를 기억하고, 새 곡은 기억한 위치에서 서서히 커지며 시작한다.
    Z1: 같은 무리(MUSIC_GROUPS)끼리는 지금 위치에서 이어 가고, 끝 곡(MUSIC_ONCE)은 한 번만 바로 튼다.
    소리가 꺼져 있거나 오디오가 없으면 곡 이름만 기억하고 조용히 넘어간다.
    name이 None이면 지금 곡을 뚝 끊는다(위치는 기억한다): 보스 등장씬의 정적(O2-1)."""
    global current_music
    if name == current_music:
        return
    old = current_music
    current_music = name
    import config
    if not config.SOUND_ENABLED:
        return
    try:
        import sdl2.sdlmixer as mix
        old_pos = 0.0
        if old is not None and _music.get(old) is not None:
            try:
                old_pos = float(mix.Mix_GetMusicPosition(_music[old].music))
                if old not in MUSIC_ONCE:
                    _music_pos[old] = old_pos
            except Exception:
                pass
        if name is None:
            mix.Mix_HaltMusic()
            return
        if name not in _music:
            from pico2d import load_music
            _music[name] = load_music(music_path(name))
        _music[name].set_volume(music_volume())
        try:
            mix.Mix_FadeInMusicPos(_music[name].music, music_loops(name), music_fade_ms(old, name),
                                   music_start_pos(old, name, old_pos))
        except Exception:
            _music[name].repeat_play()
    except Exception:
        if name is not None:
            _music[name] = None


music_duck = 1.0      # 음악 크기 배율 (페이드 구간에서 먹먹하게, drama.music_duck)
_applied_gain = [None]   # 지금 곡에 마지막으로 적용한 크기 (바뀔 때만 다시 적용)


def _now():
    import time
    return time.monotonic()


_dips = []            # [(낮춘 배율, 끝나는 때, 돌아오는 시간)] Z1: 궁극기 멈춤·페이즈 전환·주인공이 쓰러질 때


def music_dip(level=0.35, hold=0.45, release=0.6):
    """음악을 잠깐 낮춘다(Z1): level 배율로 hold초(실제 시간) 머물고 release초 동안 돌아온다.
    겹치면 가장 낮은 쪽. 게임이 멈춘 동안(타격 멈춤)에도 시간이 흐르므로 멈춤 길이를 hold로 준다."""
    level = max(0.0, min(1.0, float(level)))
    t = _now()
    _dips[:] = [d for d in _dips if d[1] + d[2] > t]
    _dips.append((level, t + max(0.0, hold), max(0.01, release)))
    apply_music_volume()


def reset_music_dip():
    _dips.clear()
    _applied_gain[0] = None


def music_gain():
    """낮추기로 지금 곱해지는 배율 0~1."""
    t = _now()
    g = 1.0
    for level, end, rel in _dips:
        if t < end:
            k = level
        else:
            u = min(1.0, (t - end) / rel)
            k = level + (1.0 - level) * (u * u * (3 - 2 * u))
        g = min(g, k)
    if _dips and all(t >= end + rel for _, end, rel in _dips):
        _dips.clear()
    return max(0.0, min(1.0, g))


def music_volume():
    """지금 곡의 크기(0~128): 설정 크기 x 묶음 배율 x 먹먹함 x 낮추기. 설정 크기를 넘지 않는다."""
    import config
    import options
    base = options.volume(config.MUSIC_VOLUME, options.music_level)
    k = min(1.0, music_duck * config.MUSIC_SET_GAIN.get(config.MUSIC_SET, 1.0)) * music_gain()
    return int(max(0, min(base, base * k)))


def set_music_duck(k):
    """음악 크기 배율을 바꾼다 (바뀔 때만 적용). 매 프레임 불리므로 낮추기(music_dip)가 돌아오는 것도 여기서 적용된다."""
    global music_duck
    if abs(k - music_duck) > 1e-6 or _dips or _applied_gain[0] not in (None, music_volume()):
        music_duck = k
        apply_music_volume()


def apply_music_volume():
    """설정에서 음악 크기를 바꿨을 때 지금 나오는 곡에 바로 적용한다."""
    import config
    music = _music.get(current_music)
    if music is not None and config.SOUND_ENABLED:
        try:
            v = music_volume()
            music.set_volume(v)
            _applied_gain[0] = v
        except Exception:
            pass


def stop_music():
    global current_music
    music = _music.get(current_music)
    current_music = None
    if music is not None:
        music.stop()


def _font_key(small=False, big=False):
    return 'big' if big else ('small' if small else 'normal')


def _font_px(key):
    import config
    if key == 'big':
        return FONT_SIZES['normal'] * FONT_MULTIPLES['big']  # 14px의 3배
    return FONT_SIZES[key] * config.FONT_SCALE


def font(small=False, big=False):
    """한글 픽셀 폰트를 반환한다. 갈무리는 도트 격자 폰트라 원본 크기의 정수 배(28/22/42px)로 불러오면
    도트가 정확히 정수 배로 커진다. 글꼴 파일이 없으면 None (글자는 그리지 않는다)."""
    key = _font_key(small, big)
    if key not in _fonts:
        base = FONT_SIZES['normal' if key == 'big' else key]
        path = os.path.join(ASSET_DIR, 'fonts', f'Galmuri{base}.ttf')
        if os.path.exists(path):
            from pico2d import load_font
            _fonts[key] = load_font(path, _font_px(key))
        else:
            _fonts[key] = None
    return _fonts[key]


def text_width(text, small=False, big=False):
    f = font(small, big)
    if f is None:
        return 0
    import ctypes
    from sdl2.sdlttf import TTF_SizeUTF8
    w, h = ctypes.c_int(0), ctypes.c_int(0)
    TTF_SizeUTF8(f.font, text.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return w.value


def draw_text(x, y, text, color=(255, 255, 255), small=False, center=False, big=False):
    """글자를 그린다. center=True면 x가 글자의 가운데. 위치는 정수로 맞춘다. big은 제목용 큰 글자."""
    f = font(small, big)
    if f is None:
        return
    left = int(round(x)) - (text_width(text, small, big) // 2 if center else 0)
    f.draw(left + draw_offset[0], int(round(y)) + draw_offset[1], text, color)
