"""보스 그림·빛·곡 미리 읽기 (X1, 2026-12-15). 규칙은 pico2d 없이 돌아간다 (실제로 읽는 일은 assets가 한다).

사용자 (12/15) "보스 전 중간에 나오는 씬이 나올때 ... 나오기 직전에 렉도 발생함".
잰 것(tools/x1_perf.py, 실제 창, 게임을 켠 뒤 처음 만나는 전환): N-00이 2·3페이즈로 넘어가는 첫 프레임이 530~800ms 걸렸다.
그 프레임에 새 페이즈 그림 약 70장의 테두리 판을 한꺼번에 만들었고(origin.draw의 warm_outlines, 그것도 그릴 때 쓰는 두께와
다른 판이라 헛일), 새 빛 시트(glow_n2-burst 50~64ms)·곡(origin_p2)도 그 순간에 읽었다. 다른 보스도 처음 그리는 자세마다
그림·테두리 판(장당 4~9ms)과 빛 시트를 그 프레임에 읽어 20~45ms 프레임이 났다(문지기 컷인 첫 프레임 45ms).

그래서 보스가 나타나면(보스방에 들어서 등장씬의 검은 띠가 들어오는 때, N-00은 내려오기 시작할 때) 그 보스가 쓸 것을
assets.queue_warm에 넣고, play_mode가 프레임마다 assets.tick_warm으로 시간 한도 안에서 조금씩 읽는다
(등장씬처럼 세계가 멈춘 동안은 넉넉히, 싸우는 중에는 조금). 순서: 지금 페이즈 몸 -> 컷인 -> 곡 -> 다음 페이즈 -> 빛 시트.
읽을 목록은 파일 경로가 아니라 sprites.FRAMES(그림 세트 이름)와 assets.ASSET_DIR 아래 이름으로 만든다(실행 파일에서도 같다).
"""
import os

import assets
import sprites

# 보스마다 쓰는 빛 시트(assets/light/glow_<이름>.png)의 이름 앞부분 (effects·enemy_fx가 처음 쓸 때 읽던 것)
GLOW_PREFIX = {
    'gatekeeper': ('gk-', 'f3-gk', 'shield', 'call'),
    'crasher': ('crasher', 'rubble', 'quake', 'drop', 'steam', 'scrap'),
    'ark': ('ark', 'pollution', 'eye', 'beam', 'summon', 'field'),
    'origin': ('origin', 'n1-', 'n2-', 'flare', 'summon'),
}
GLOW_COMMON = ('haze-blast', 'boss-hit', 'death', 'f3-death', 'overload')   # 어느 보스든 쓰러질 때·큰 타격에 쓰는 빛
SET_PREFIX = {
    'gatekeeper': ('boss_gatekeeper_',),
    'crasher': ('v6_crasher_', 'boss_crasher'),
    'ark': ('v6_ark_', 'boss_ark_'),
    'origin': ('v6_origin_', 'origin_'),
}
PHASE_TAG = {1: 'v6_origin_p1', 2: 'v6_origin_p2', 3: 'v6_origin_p3'}
PHASE_WORDS = {'gatekeeper': ('비상',), 'crasher': ('분노',), 'ark': ('각성', '폭주'), 'origin': ('공명', '해방')}   # 전환 때 뜨는 큰 글자


def boss_sets(kind):
    """그 보스의 그림 세트 이름 (SKIN으로 다른 세트를 쓰는 옛 이름은 뺀다)."""
    pre = SET_PREFIX.get(kind, ())
    out = []
    for name in sorted(sprites.FRAMES):
        if name.startswith(pre) and name not in sprites.SKIN:
            out.append(name)
    return out


def frame_jobs(name, outline=True, silhouette=True):
    """세트 하나의 모든 장: 그림, 그릴 때와 같은 테두리 판(sprites.draw_outline의 두께), 컷인·잔상 실루엣."""
    jobs = []
    black, rim = (0, sprites.OWN_RIM) if name in sprites.OWN_OUTLINE else (sprites.OUTLINE_WIDTH, sprites.RIM_WIDTH)
    for n in range(1, sprites.count(name) + 1):
        rel = sprites.path(name, n)
        jobs.append((('img', rel), lambda rel=rel: assets.image(rel)))
        if outline:
            jobs.append((('outline', rel, black, rim),
                         lambda rel=rel, black=black, rim=rim: assets.outline_image(rel, black, sprites.OUTLINE_COLOR, rim,
                                                                                    sprites.RIM_COLOR)))
        if silhouette:
            jobs.append((('sil', rel), lambda rel=rel: assets.silhouette(rel)))
    return jobs


def cut_in_jobs(kind):
    """실루엣 컷인이 처음 뜰 때 읽던 것: 원반 시트, 큰 글꼴, 보스 자세 그림의 몸 높이."""
    import cut_in
    import effects
    jobs = [(('cutin-disc',), lambda: (effects.sheet_info('cutin-disc'), assets.image('effects/cutin-disc.png'))),
            (('cutin-font',), cut_in.word_font)]
    for name in boss_sets(kind):
        if kind == 'origin' and not name.startswith('v6_origin_p'):
            continue
        for n in range(1, sprites.count(name) + 1):
            rel = sprites.path(name, n)
            jobs.append((('body_h', rel), lambda rel=rel: cut_in.body_height(rel)))
    return jobs


def music_jobs(boss):
    names = [getattr(boss, 'MUSIC', 'boss')] + list(getattr(boss, 'MUSIC_PHASES', ()) or ())
    end = getattr(boss, 'MUSIC_END', None)
    if end:
        names.append(end)
    return [(('music', n), lambda n=n: assets.load_music_quiet(n)) for n in names]


def glow_jobs(kind):
    pre = GLOW_PREFIX.get(kind, ()) + GLOW_COMMON
    folder = os.path.join(assets.ASSET_DIR, 'light')
    try:
        files = sorted(os.listdir(folder))
    except OSError:
        return []
    jobs = []
    for f in files:
        if not f.endswith('.png'):
            continue
        if f.startswith('glow_') and not f[5:].startswith(pre):
            continue
        rel = 'light/' + f
        jobs.append((('img', rel), lambda rel=rel: assets.image(rel)))
    return jobs



def _render_text(font_key, text):
    """글자를 한 번 그려 본다 (화면에는 내지 않는다): 처음 쓰는 글자 모양을 TTF가 만드는 시간을 미리 (전환 프레임의 큰 글자 '공명'이 9ms)."""
    from sdl2 import SDL_Color, SDL_FreeSurface
    from sdl2.sdlttf import TTF_RenderUTF8_Blended
    small, big, cut = font_key
    if cut:
        import cut_in
        f = cut_in.word_font()
    else:
        f = assets.font(small, big)
    if f is None or not text:
        return
    surf = TTF_RenderUTF8_Blended(f.font, text.encode('utf-8'), SDL_Color(255, 255, 255))
    if surf:
        SDL_FreeSurface(surf)


def text_jobs(kind):
    """전환·처치 때 처음 그리는 글자: 큰 페이즈 글자(떠오르는 글자·컷인 글자), 보스의 한 줄 대사와 이름."""
    import boss_intro
    jobs = []
    for w in PHASE_WORDS.get(kind, ()):
        for key in ((False, True, False), (False, False, True)):
            jobs.append((('text', key, w), lambda key=key, w=w: _render_text(key, w)))
    info = boss_intro.LINES.get(kind, {})
    for k in ('phase2', 'phase3', 'death', 'win'):
        if info.get(k):
            jobs.append((('text', (False, False, False), info[k]), lambda t=info[k]: _render_text((False, False, False), t)))
    if info.get('speaker'):
        jobs.append((('text', (True, False, False), info['speaker']),
                     lambda t=info['speaker']: _render_text((True, False, False), t)))
    return jobs


def jobs_for(boss):
    """그 보스가 쓸 것 모두 (앞에서부터 먼저)."""
    kind = getattr(boss, 'kind', None)
    if kind not in SET_PREFIX:
        return []
    sets = boss_sets(kind)
    phase = getattr(boss, 'phase', 1)
    if kind == 'origin':
        now = [s for s in sets if s.startswith(PHASE_TAG.get(phase, 'v6_origin_p1'))]
        later = [s for s in sets if s not in now]
    else:
        now, later = sets, []
    jobs = []
    for s in now:
        jobs += frame_jobs(s)
    jobs += cut_in_jobs(kind)
    jobs += text_jobs(kind)
    jobs += music_jobs(boss)
    for s in later:
        jobs += frame_jobs(s)
    jobs += glow_jobs(kind)
    if kind == 'ark':                      # 아크가 쓰러지는 프레임에 N-00이 나타난다: 그 몸·검·빛도 (예전에는 그 프레임이 0.6초)
        import origin
        o = origin.Origin
        jobs += jobs_for(type('NextBoss', (), dict(kind='origin', phase=1, MUSIC=o.MUSIC, MUSIC_PHASES=o.MUSIC_PHASES,
                                                   MUSIC_END=o.MUSIC_END)))
    return jobs


def queue(boss):
    """보스가 나타났다: 쓸 것을 미리 읽기 대기열에 넣는다 (이미 읽은 것은 assets가 건너뛴다)."""
    assets.queue_warm(jobs_for(boss))


def queue_phase(boss, phase):
    """N-00이 새 페이즈로: 그 페이즈 몸을 대기열 맨 앞으로 (아직 못 읽었으면 그리는 장마다 하나씩 읽는다)."""
    tag = PHASE_TAG.get(phase)
    if tag is None:
        return
    jobs = []
    for s in boss_sets(getattr(boss, 'kind', 'origin')):
        if s.startswith(tag):
            jobs += frame_jobs(s, silhouette=False)
    assets.queue_warm(jobs, front=True)
