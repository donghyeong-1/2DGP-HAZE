"""배경음악 v3 실제 창 확인 (S5): 게임 창을 띄우고 소리를 켠 채 곡을 게임 순서대로 바꿔 튼다.
타이틀 -> 은신처 -> 슬럼 탐색 -> 전투(방 잠김) -> 탐색으로 돌아오기(멈춘 자리부터) -> 보스 등장 정적(None) -> 보스 -> 아크.
곡마다 SDL_mixer가 실제로 재생 중인지, 위치(Mix_GetMusicPosition)가 흐르는지, 돌아온 곡이 기억한 자리에서 이어지는지 기록한다.
사용자 설정·저장 파일은 임시 폴더로 돌린다. 창은 HAZE_DISPLAY(기본 2)번 모니터.
실행: python tools/music_v3_window_check.py [--seconds 2.5]
"""
import argparse
import os
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seconds', type=float, default=2.5)
    a = ap.parse_args()
    os.environ.setdefault('HAZE_DISPLAY', '2')
    import config
    import log
    import meta
    import options
    tmp = tempfile.mkdtemp()
    meta.PATH, options.PATH, log.PATH = (os.path.join(tmp, n) for n in ('save.json', 'opt.json', 'log.txt'))
    from pico2d import clear_canvas, close_canvas, get_events, open_canvas, update_canvas
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window()
    config.SOUND_ENABLED = True
    import assets
    import sdl2.sdlmixer as mix
    print('MUSIC_SET', config.MUSIC_SET)

    def pump(sec):
        t0 = time.time()
        while time.time() - t0 < sec:
            get_events()
            clear_canvas()
            update_canvas()
            time.sleep(1 / 60)

    def pos():
        m = assets._music.get(assets.current_music)
        return float(mix.Mix_GetMusicPosition(m.music)) if m is not None else -1.0

    errors = []
    seq = ['title', 'hideout', 'explore', 'combat', 'explore', None, 'boss', 'ark']
    remembered = {}
    for name in seq:
        before = dict(assets._music_pos)
        assets.play_music(name)
        if name is None:
            pump(0.6)
            ok = not mix.Mix_PlayingMusic()
            print(f'정적(None): 재생 멈춤 {ok}')
            if not ok:
                errors.append('정적인데 곡이 나온다')
            continue
        path = assets.music_path(name)
        if assets._music.get(name) is None:
            errors.append(f'{name}: 불러오지 못했다 ({path})')
            print(f'{name}: 불러오지 못함')
            continue
        pump(0.15)
        p0 = pos()
        pump(a.seconds)
        p1 = pos()
        playing = bool(mix.Mix_PlayingMusic())
        start = before.get(name, 0.0)
        line = (f'{name:8s} {os.path.relpath(path, ROOT)}  재생 {playing}  시작 기억 {start:6.2f}초  '
                f'위치 {p0:6.2f} -> {p1:6.2f}초')
        print(line)
        if not playing or p1 <= p0:
            errors.append(f'{name}: 재생·위치가 흐르지 않는다')
        if name in remembered and abs(p0 - remembered[name]) > 1.0:
            errors.append(f'{name}: 돌아왔는데 기억한 자리({remembered[name]:.2f})에서 이어지지 않는다({p0:.2f})')
        remembered[name] = p1
    # 반복: 곡 끝 1초 전에서 시작해 처음으로 넘어가는지 (Mix_FadeInMusicPos 반복 -1)
    import soundfile as sf
    length = sf.info(assets.music_path('title')).duration
    assets._music_pos['title'] = length - 1.0
    assets.play_music('title')
    pump(2.5)
    p = pos()
    ok = bool(mix.Mix_PlayingMusic()) and 0.5 < p < 3.0
    print(f'반복: title 끝 {length - 1.0:.2f}초에서 시작 -> 2.5초 뒤 위치 {p:.2f}초 (처음으로 넘어감 {ok})')
    if not ok:
        errors.append('곡 끝에서 처음으로 넘어가지 않는다')
    assets.stop_music()
    close_canvas()
    print('오류 없음' if not errors else '오류: ' + ' / '.join(errors))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
