"""W-F 효과음 v5 (2026-11-29, 사용자 "메이플스토리, 스컬, 하데스, 실크송의 효과음을 참고하여 ... 비슷하게 제작해서 다시
효과음들을 가지고 온다"). 창·오디오 없이: python tests/test_sfx_v5.py

- v5(assets/sfx_v5, tools/make_sfx_v5.py)는 참고 게임의 소리 짜임(글 자료, docs/sfx_reference.md)을 따라 코드로만 합성한다.
- 기본 묶음은 v1 그대로(사용자가 들어 보고 정한다). v5는 제 폴더만 본다: 게임이 부르는 모든 이름(변주 포함)과
  무기 개편(W-A~W-E)의 새 사건 이름(assets.play_new)이 sfx_v5 안에 제 이름의 파일로 있다.
- 새 사건 이름은 v5에만 있다: 다른 묶음에서는 예전에 그 자리에서 나던 소리를 그대로 낸다(소리가 나는 때·조건은 같다).
- 생성기는 오디오 파일을 읽지 않는다. 파일 규칙은 S4(v4)와 같다: 44.1kHz 16비트 모노, 최대 -1.2dBFS 이하, 앞 무음이 짧다,
  길이 범위, 목표 크기, 같은 이름의 변주끼리 다르다, 다시 돌리면 같은 파일(결정적).
- v4 설계를 물려받은 소리(MANIFEST origin 'v4')는 v4 파일과 바이트가 같다.
- 효과음 듣기의 V 순서: 게임 묶음 -> 참고 v5 -> v1 -> v4 -> v3 -> S2 -> 예전.
"""
import json
import os
import re
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import assets  # noqa: E402

V5 = os.path.join(ROOT, 'assets', 'sfx_v5')
V4 = os.path.join(ROOT, 'assets', 'sfx_v4')
QUICK = ('impact', 'material', 'shot', 'ui', 'hurt')          # 누르거나 맞는 순간 나는 소리: 앞 무음 1ms 안
OLD_SETS = ('v1', 'v2', 'v3', 'v3s2', 'v4')


def _names(folder):
    return sorted(f[:-4] for f in os.listdir(folder) if f.endswith('.wav'))


def _manifest():
    with open(os.path.join(V5, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds']


def new_event_names():
    """무기 개편 뒤 새 사건의 소리 이름 (코드의 assets.play_new 첫 인자 + 이름을 만들어 부르는 것)."""
    found = set()
    for f in os.listdir(os.path.join(ROOT, 'src')):
        if f.endswith('.py'):
            text = open(os.path.join(ROOT, 'src', f), encoding='utf-8').read()
            found |= set(re.findall(r"play_new\('([a-z0-9_]+)'", text))
    found = {n for n in found if not n.startswith(('origin_', 'n1_', 'n2_', 'mut_', 'b1_', 'z2_'))}   # Z2: N-00 새 사건 소리도 v6에만   # S5: 최종 보스 N-00 전용 소리는 v6에만 (tests/test_sfx_s5.py), N1 궁극기·검기 소리, N2 눈 띠·페이즈·폭발 소리, W3 증강 소리도
    found |= {f'punch_{k}' for k in (1, 2, 3)} | {f'chain_swing_{k}' for k in (1, 2, 3)}
    found |= {'ult_chain_volley', 'gauntlet_rush', 'charge_gauntlet', 'charge_dive'}
    return found


def expected_names():
    import test_sfx_v4
    names = set(test_sfx_v4.expected_names()) | new_event_names()
    for n in list(names):
        if n in config.SFX_VARIANTS or n in config.SFX_VARIANTS_NEW:
            names |= {n, n + '_v2', n + '_v3'}
    return names


def test_v5_is_default_and_reads_only_its_folder():
    assert config.SFX_SET in ('v5', 'v6')                                 # 11/29 기본 v5, 11/30 E2 기본 v6(v6에 없는 이름은 v5)
    assert config.SFX_CHAIN['v6'][-1] == 'sfx_v5'
    assert config.SFX_DIRS['v5'] == 'sfx_v5' and config.SFX_CHAIN['v5'] == ('sfx_v5',)
    assert abs(assets.sfx_gain('impact_pipe', 'v5') - config.SFX_V5_LEVEL * config.SFX_GAIN_V5.get('impact_pipe', 1.0)) < 1e-9


def test_every_name_the_game_plays_has_its_own_v5_file():
    have = set(_names(V5))
    new = new_event_names()
    assert len(new) >= 40, len(new)
    missing = sorted(expected_names() - have)
    assert not missing, missing
    for n in expected_names():
        p = assets.sfx_path(n, 'v5')
        assert p and os.path.basename(p) == n + '.wav', (n, p)
        assert os.path.basename(os.path.dirname(p)) == 'sfx_v5', (n, p)
        assert assets.has_own(n, 'v5'), n


def test_new_event_names_are_only_in_v5_so_old_sets_keep_their_old_sound():
    for n in new_event_names():
        for s in OLD_SETS:
            assert not assets.has_own(n, s), (n, s)
            assert assets.sfx_path(n, s) is None, (n, s)                    # 대신 소리로 풀리지도 않는다 (부르는 쪽이 예전 소리를 고른다)


def _played(sfx_set, fn):
    old_set, old_play = config.SFX_SET, assets.play_sound
    got = []
    try:
        config.SFX_SET = sfx_set
        assets.play_sound = got.append
        fn()
    finally:
        config.SFX_SET, assets.play_sound = old_set, old_play
    return got


def test_play_new_plays_v5_sound_or_the_old_borrowed_one():
    assert _played('v5', lambda: assets.play_new('charge_full', 'pickup')) == ['charge_full']
    assert _played('v1', lambda: assets.play_new('charge_full', 'pickup')) == ['pickup']
    assert _played('v4', lambda: assets.play_new('gauntlet_rush', 'dash', 'swing')) == ['dash', 'swing']
    assert _played('v1', lambda: assets.play_new('orb_absorb')) == []                      # 예전에 소리가 없던 사건은 그대로 조용
    assert _played('v1', lambda: assets.play_new('punch_1', 'swing_1', borrow=False)) == []
    assert _played('v5', lambda: assets.play_new('punch_1', 'swing_1', borrow=False)) == ['punch_1']


def test_pistol_reload_sounds_follow_the_set():
    import types
    import weapon
    w = weapon.Pistols.__new__(weapon.Pistols)
    w.reload_left, w.ammo = 0.0, 0
    w.owner = types.SimpleNamespace()
    assert _played('v1', w.start_reload) == [config.PISTOL_RELOAD_SOUNDS[0]]
    w.reload_left, w.ammo = 0.0, 0
    assert _played('v5', w.start_reload) == ['pistol_reload']
    assert _played('v5', lambda: w.finish_reload()) == ['pistol_reload_done']
    w.ammo = 0
    assert _played('v1', lambda: w.finish_reload()) == [config.PISTOL_RELOAD_SOUNDS[1]]


def _generator_sources():
    files = [os.path.join(ROOT, 'tools', 'make_sfx_v5.py')]
    for pkg in ('sfx_v5', 'sfx_v4'):
        d = os.path.join(ROOT, 'tools', pkg)
        files += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.py')]
    return {f: open(f, encoding='utf-8').read() for f in files}


def test_generator_reads_no_audio_files():
    srcs = _generator_sources()
    assert len(srcs) >= 6
    banned = ("'rb'", '"rb"', 'sfx_src', "'sfx'", '"sfx"', 'sfx_v3', 'load_wav', 'Mix_Load', 'read_wav', 'sfx_kit',
              'sfx_metrics', 'wavfile.read', 'soundfile', 'audioread', 'pydub', 'librosa', '.ogg', '.mp3', '.flac',
              'Downloads', 'elevenlabs', 'pixellab', 'urllib', 'requests', 'youtube', 'http')
    for path, text in srcs.items():
        low = text.lower()
        for b in banned:
            assert b.lower() not in low, (os.path.basename(path), b)
        for m in re.finditer(r'wave\.open\(([^)]*)\)', text):
            assert "'wb'" in m.group(1), (os.path.basename(path), m.group(0))
        assert not re.search(r'\bopen\([^)]*\.wav', text), os.path.basename(path)


def test_files_format_peak_lead_length_and_loudness():
    import sfx_metrics as M
    man = _manifest()
    for n in _names(V5):
        base = re.sub(r'_v\d$', '', n)
        assert base in man, n
        path = os.path.join(V5, n + '.wav')
        with wave.open(path, 'rb') as f:
            assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 44100), n
        m = M.measure_file(path)
        assert m['peak_db'] <= -1.19 and not m['clip'], (n, m['peak_db'])
        assert m['peak_db'] > -20 and m['loud_db'] > -40, (n, m['peak_db'], m['loud_db'])
        lead = 1.0 if man[base]['group'] in QUICK else 5.0
        assert m['lead_ms'] <= lead, (n, m['lead_ms'], man[base]['group'])
        if base in config.SFX_VARIANTS or base in config.SFX_VARIANTS_NEW or base in config.SFX_VARIANT_COUNT:
            assert 0.1 <= m['length'] <= 0.45, (n, m['length'])            # 자주 나는 소리는 짧게
        assert 0.05 <= m['length'] <= 1.0, (n, m['length'])
        assert abs(m['loud_db'] - man[base]['target']) <= 1.5, (n, m['loud_db'], man[base]['target'])


def test_variants_of_one_name_differ():
    import sfx_metrics as M
    have = set(_names(V5))
    groups = [(n, 3) for n in config.SFX_VARIANTS + config.SFX_VARIANTS_NEW] + list(config.SFX_VARIANT_COUNT.items())
    for name, k in groups:
        files = [name] + [f'{name}_v{i}' for i in range(2, k + 1)]
        assert all(f in have for f in files), name
        xs = [M.read_wav(os.path.join(V5, f + '.wav'))[0] for f in files]
        for i in range(k):
            for j in range(i + 1, k):
                assert M.spectrum_distance(xs[i], xs[j]) > 0.15, (name, i, j)


def test_most_sounds_are_new_designs_and_inherited_ones_equal_v4():
    man = _manifest()
    new = [n for n, s in man.items() if s['origin'] == 'v5']
    old = [n for n, s in man.items() if s['origin'] == 'v4']
    assert len(new) >= 120 and len(old) <= 45, (len(new), len(old))
    for n in new:
        assert man[n]['reference'], n                                     # 새 설계는 참고한 짜임을 적는다
    for n in old:
        for f in man[n]['files']:
            with open(os.path.join(V5, f + '.wav'), 'rb') as a, open(os.path.join(V4, f + '.wav'), 'rb') as b:
                assert a.read() == b.read(), f
    for n in ('impact_pipe', 'hit_flesh', 'swing_1', 'shot', 'chain_latch', 'dash', 'windup_hound', 'pickup'):
        assert man[n]['origin'] == 'v5', n                                # 전투·움직임·적·보상은 새로 설계했다


def test_generator_is_deterministic():
    import make_sfx_v5 as G
    out = tempfile.mkdtemp()
    some = ['impact_pipe', 'punch_1', 'charge_full', 'step', 'ult_chain_pull', 'hit_crystal', 'ui_select', 'orb_absorb']
    G.bake(some, out)
    for f in os.listdir(out):
        with open(os.path.join(out, f), 'rb') as a, open(os.path.join(V5, f), 'rb') as b:
            assert a.read() == b.read(), f


def test_mix_keeps_hits_above_swings_and_movement():
    import math
    import sfx_metrics as M

    def loud(n):
        return M.measure_file(assets.sfx_path(n, 'v5'))['loud_db'] + 20 * math.log10(assets.sfx_gain(n, 'v5'))
    for hit in ('impact_pipe', 'impact_gauntlet', 'impact_pipe_heavy', 'chain_latch'):
        for soft in ('swing_1', 'swing', 'punch_1', 'chain_swing_1', 'dash', 'jump', 'land', 'ui_move', 'step', 'orb_absorb'):
            assert loud(hit) > loud(soft) + 3, (hit, soft)


def test_sfx_room_puts_v5_first_after_the_game_set():
    import sfx_mode
    sfx_mode.listen = None
    sfx_mode._catalog = None
    assert sfx_mode.LISTEN_SETS[:4] == ('v6', 'v6e3', 'v6e2', 'v5') and sfx_mode.LISTEN_NAMES['v5'] == '참고 v5'   # E2: v6 다음 v5, E3: 그 사이 E2판, E4: 그 앞 E3판
    assert sfx_mode.listen_order('impact_pipe') == ['v6', 'v6e3', 'v5', 'v1', 'v4', 'v3', 'v2']   # 11/30 기본 v6, E4: 보완 전 E3판
    assert sfx_mode.listen_order('ui_move') == ['v6', 'v1', 'v4', 'v3', 'v3s2', 'v2']      # v4 설계 그대로인 것은 v4 자리에서
    listed = {n for _, names in sfx_mode.catalog() for n in names}
    assert {'charge_full', 'punch_1', 'pistol_reload', 'orb_absorb', 'chain_swing_3'} <= listed
    assert sfx_mode.listen_order('charge_full') == ['v6', 'v6e3', 'v5'] and sfx_mode.heard_set('charge_full') == 'v6'   # E4: 차징은 새로, E3판이 둘째
    labels = dict(sfx_mode.catalog())
    assert 'charge_full' in labels['차징'] and 'punch_1' in labels['주먹'] and 'orb_absorb' in labels['게이지 구슬']
    sfx_mode._catalog = None


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
