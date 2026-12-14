"""Z2 (2026-12-14) 최종 보스 N-00 싸움 효과음 다시 만들기. 창·오디오 없이: python tests/test_sfx_z2.py

사용자(12/14): "효과음, 그리고 배경음악 작업 진행하자. 최종 보스전 효과음이랑 배경음악 너무 빈약함."
- 예전 N-00 소리(S5·N1·N2, 코드 합성)는 이름 그대로 내용만 바꿨다(tools/make_sfx_z2.py): 몸통은 lumina-sfx 녹음 재료와
  E3 ElevenLabs 층. 예전 판은 assets/sfx_v6_s5에 남아 효과음 듣기 V로 비교한다(config.SFX_CHAIN['v6s5']).
- 소리가 없던 사건은 z2_* 새 이름: 게임이 부르는 이름은 모두 파일·묶음 표가 있고, 만든 새 이름은 모두 게임이 부른다.
- 자주 나는 새 소리는 변주 셋 + 소리 수 제한. 검 감옥의 맞물림은 파일 0.1초(모여들기 시작에 부른다).
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import config  # noqa: E402
import assets  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
OLD = os.path.join(ROOT, 'assets', 'sfx_v6_s5')
SRC_FILES = ('origin.py', 'origin_allies.py', 'origin_hazards.py', 'n2_fx.py', 'boss_intro.py')
Z2_ORIGINS = ('z2_mix', 'z2_lumina', 'z2_elevenlabs', 'z2_synth')


def _man(folder=V6):
    with open(os.path.join(folder, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)


def _calls():
    """N-00 코드의 play_new 첫 인자 (origin_*·n1_*·n2_*·z2_*)."""
    out = set()
    for f in SRC_FILES:
        text = open(os.path.join(ROOT, 'src', f), encoding='utf-8').read()
        out |= set(re.findall(r"play_new\('((?:origin|n1|n2|z2)_[a-z0-9_]+)'", text))
        if "'n2_cutin_short'" in text:                                       # n2_fx: play_new('n2_cutin' if full else 'n2_cutin_short')
            out.add('n2_cutin_short')
    return out


def _read(path):
    import sfx_metrics as M
    return M.read_wav(path)[0]


def test_rebuilt_names_keep_their_names_and_old_copy_is_kept():
    import make_sfx_z2 as Z
    doc = _man()
    man, old = doc['sounds'], _man(OLD)['sounds']
    rebuilt = [n for n in doc['z2_names'] if not Z.SOUNDS[n]['new']]
    assert len(rebuilt) >= 43, rebuilt                                          # 묶음 1 검 9종 + 묶음 2 큰 순간 16종 + 묶음 3 나머지 18종 (N-00 소리 전부)
    for n in rebuilt:
        e = man[n]
        assert e['origin'] in Z2_ORIGINS and e['s5_origin'] in ('s5_synth', 'n1_synth', 'n2_synth', 'b1_synth'), n
        assert e['sources'][-1] == 'code:tools/make_sfx_z2.py#' + n, n
        assert any(s.startswith(('assets/sfx_src/lumina_z2/', 'assets/sfx_src/elevenlabs_e3/')) for s in e['sources']), n
        assert old[n]['files'] == e['files'], n                              # 이름·변주 수 그대로 (코드가 안 바뀐다)
        for f in e['files']:
            a, b = open(os.path.join(V6, f + '.wav'), 'rb').read(), open(os.path.join(OLD, f + '.wav'), 'rb').read()
            assert a != b, f
        assert old[n]['origin'] == e['s5_origin'], n
    assert config.SFX_CHAIN['v6s5'] == ('sfx_v6_s5', 'sfx_v6', 'sfx_v5')
    for f in os.listdir(OLD):                                                 # 남긴 것은 N-00 소리뿐
        assert f == 'MANIFEST.json' or re.sub(r'(_v\d)?\.wav$', '', f) in rebuilt, f


def test_every_n00_call_has_a_file_and_every_new_name_is_called():
    import make_sfx_z2 as Z
    man = _man()['sounds']
    calls = _calls()
    for n in calls:
        assert n in man and assets.has_own(n, 'v6'), n
        for f in man[n]['files']:
            assert os.path.exists(os.path.join(V6, f + '.wav')), f
    new = {n for n, s in Z.SOUNDS.items() if s['new']}
    assert new <= calls, sorted(new - calls)                                    # 만든 새 소리는 모두 게임이 부른다
    assert len(new) >= 10, new
    for n in new:
        assert man[n]['origin'] in Z2_ORIGINS, n


def test_old_sets_stay_as_before():
    import test_sfx_v5
    got = test_sfx_v5._played('v5', lambda: assets.play_new('z2_hurt', 'hit_boss_crystal'))
    assert got == ['hit_boss_crystal'], got                                     # 예전 묶음·다른 보스는 그대로
    got = test_sfx_v5._played('v6', lambda: assets.play_new('z2_hurt', 'hit_boss_crystal'))
    assert got and got[0].startswith('z2_hurt'), got
    for n in ('z2_blade_return', 'z2_blade_dock', 'z2_blade_pull', 'z2_hero_cut', 'z2_blade_hum', 'z2_phase_burst',
              'z2_room_quake', 'z2_scorch', 'z2_descend'):
        assert test_sfx_v5._played('v5', lambda n=n: assets.play_new(n)) == [], n   # 예전 묶음에서는 조용히 (예전처럼)
    src = open(os.path.join(ROOT, 'src', 'gatekeeper.py'), encoding='utf-8').read() + open(
        os.path.join(ROOT, 'src', 'ark.py'), encoding='utf-8').read()
    assert 'z2_' not in src                                                     # 다른 보스의 소리는 건드리지 않았다


def test_frequent_new_sounds_vary_and_are_limited():
    import sfx_metrics as M
    import make_sfx_z2 as Z
    for n, s in Z.SOUNDS.items():
        if s['variants'] == 3:
            assert n in config.SFX_VARIANTS_S5, n
            xs = [_read(os.path.join(V6, f + '.wav')) for f in Z.file_names(n)]
            for i in range(3):
                for j in range(i + 1, 3):
                    assert M.spectrum_distance(xs[i], xs[j]) > 0.15, (n, i, j)
    for n in ('z2_hurt', 'z2_blade_pull', 'z2_blade_return', 'z2_blade_dock', 'z2_blade_hum', 'z2_hero_cut',
              'z2_room_quake', 'z2_scorch'):
        assert n in config.SFX_LIMIT, n
    for n in config.SFX_LIMIT:
        if n.startswith('z2_'):
            assert n in _man()['sounds'], n


def _env(x, win=0.005):
    h = int(44100 * win)
    k = len(x) // h
    return np.sqrt((x[:k * h].reshape(k, h) ** 2).mean(axis=1))


def test_prison_clash_lands_when_the_blades_meet():
    env = _env(_read(os.path.join(V6, 'origin_prison.wav')))
    k = int(np.argmax(env))
    assert abs(k * 0.005 - 0.1) <= 0.02, k * 0.005                             # 모여드는 0.1초 뒤 맞물림
    text = open(os.path.join(ROOT, 'src', 'origin.py'), encoding='utf-8').read()
    i, j = text.index("pd['converge'] = True"), text.index("pd['closed'] = True")
    assert i < j and "play_new('origin_prison'" in text[i:j] and "play_new('origin_prison'" not in text[j:j + 600]


def test_big_moments_follow_the_picture():
    """묶음 2: 내려옴은 포효(내려옴 끝) 앞에서 닫히고 내려오기 첫 장면에 부른다. 페이즈 전환의 정적(n2_phase)은 터짐(0.8초) 앞에서
    닫히고 터짐 z2_phase_burst는 shift_burst에서. 오버로드 모으기와 빨려 듦은 1.7초 끝이 크다. 큰 한 방은 첫 0.02초부터 세다."""
    man = _man()['sounds']
    O = config.ORIGIN
    assert man['z2_descend']['length'] <= O['intro'] - 0.05
    text = open(os.path.join(ROOT, 'src', 'origin.py'), encoding='utf-8').read()
    i = text.index("if self.intro_left > 0:\n            if self.intro_left >= O['intro']:")
    assert "play_new('z2_descend')" in text[i:i + 200]
    assert man['n2_phase']['length'] <= 0.8 + 1e-6
    fx = open(os.path.join(ROOT, 'src', 'n2_fx.py'), encoding='utf-8').read()
    j = fx.index('def shift_burst')
    assert "play_new('z2_phase_burst')" in fx[j:j + 600]
    for n, fn in (('z2_room_quake', 'def room_hit'), ('z2_scorch', 'def scar')):
        k = fx.index(fn)
        assert f"play_new('{n}')" in fx[k:k + 900], n
    for n in ('origin_burst_charge', 'n1_burst_suck'):
        e = _env(_read(os.path.join(V6, n + '.wav')))
        assert int(np.argmax(e)) * 0.005 > 1.2, n                                 # 터지기 직전이 가장 크다
    for n in ('origin_great_impact', 'origin_burst', 'n2_burst', 'origin_death', 'origin_shatter'):
        e = _env(_read(os.path.join(V6, n + '.wav')))
        assert e[:4].max() >= 0.6 * e.max(), (n, e[:4].max() / e.max())           # 닿는 순간부터 세다 (몸통이 늦게 부풀지 않는다)


def test_big_moments_duck_the_frequent_small_sounds():
    """덕킹: 큰 N-00 순간(config.SFX_DUCK, 초)이 나면 그동안 자주 나는 작은 N-00 소리(config.SFX_DUCKED, 배율)를 줄여 낸다.
    다른 소리(주인공 타격 등)는 그대로. 창이 지나면 원래 크기."""
    now = [10.0]
    old_clock, old_enabled, old_sound = assets.sfx_clock, config.SOUND_ENABLED, assets.sound
    vols = []

    class W:
        def set_volume(self, v):
            vols.append(v)

        def play(self):
            pass
    try:
        assets.sfx_clock = lambda: now[0]
        config.SOUND_ENABLED = True
        assets.sound = lambda name, sfx_set=None: W()
        assets._recent.clear()
        assets._duck.clear()
        assets.play_sound('z2_hurt')
        full = vols[-1]
        assets.play_sound('origin_burst')
        now[0] += 0.1
        assets.play_sound('z2_hurt')
        assert vols[-1] < full * 0.8, (vols[-1], full)                           # 폭발 바로 뒤 피격은 작게
        assets.play_sound('impact_pipe')
        pipe = vols[-1]
        now[0] += config.SFX_DUCK['origin_burst'] + 0.1
        assets.play_sound('z2_hurt')
        assert vols[-1] == full                                                   # 창이 지나면 원래 크기
        assets.play_sound('impact_pipe')
        assert vols[-1] == pipe                                                   # 주인공 소리는 줄이지 않는다
    finally:
        assets.sfx_clock, config.SOUND_ENABLED, assets.sound = old_clock, old_enabled, old_sound
        assets._recent.clear()
        assets._duck.clear()
    for n in list(config.SFX_DUCK) + list(config.SFX_DUCKED):
        assert n in _man()['sounds'], n
    assert all(0.0 < g < 1.0 for g in config.SFX_DUCKED.values())


def test_overload_layers_do_not_stack_into_a_clip():
    """오버로드 폭발은 네 겹이 같은 프레임에 난다(origin_burst + n2_burst + 방 흔들림 + 그을음). 게임 크기로 더해도 -1dBFS 아래.
    대검 충격(+ 바닥 갈라짐 + 방 흔들림), 페이즈 전환(포효 + 정적, 0.8초 뒤 터짐 + 방 흔들림)도."""
    import sfx_metrics as M
    import options

    def at(n):
        g = assets.sfx_gain(n, 'v6')
        return _read(os.path.join(V6, n + '.wav')) * options.volume(config.SFX_VOLUME * g, options.VOLUME_DEFAULT) / 128.0

    for group in ((('origin_burst', 0.0), ('n2_burst', 0.0), ('z2_room_quake', 0.0), ('z2_scorch', 0.0)),
                  (('origin_great_impact', 0.0), ('n1_great_crack', 0.0), ('z2_room_quake', 0.0), ('z2_scorch', 0.0)),
                  (('origin_roar', 0.0), ('n2_phase', 0.0), ('z2_phase_burst', 0.8), ('z2_room_quake', 0.8))):
        buf = np.zeros(int(44100 * 3))
        for n, t in group:
            x = at(n)
            i = int(t * 44100)
            buf[i:i + len(x)] += x
        peak = 20 * np.log10(np.abs(buf).max())
        assert peak <= -1.0, (group[0][0], round(peak, 2))


def test_phase3_qi_with_six_blades_does_not_clip():
    """가장 시끄러운 N-00 순간: 3페이즈 검기. 모음(0.71초) -> 내려찍기(검기 + 그을음 + 방 흔들림) + 여섯 자루가 바닥에 닿음(0.02초 간격)
    + 주인공이 베임 -> 0.32초 뒤 같은 쪽으로 한 번 더. 게임의 재생 길(assets.play_sound: 소리 수 제한 + 덕킹 + 크기)로 내고
    파일을 그 크기로 더해도 -1dBFS 아래."""
    import options
    clock = [0.0]
    old_clock, old_enabled, old_sound = assets.sfx_clock, config.SOUND_ENABLED, assets.sound
    plays = []

    class W:
        def __init__(self, f):
            self.f, self.v = f, 0

        def set_volume(self, v):
            self.v = v

        def play(self):
            plays.append((clock[0], self.f, self.v))
    script = [(0.0, 'n1_qi_charge')]
    for k, t0 in enumerate((0.714, 0.714 + 0.32)):
        script += [(t0, 'n1_qi_slash'), (t0, 'z2_scorch'), (t0, 'z2_room_quake')]
        script += [(t0 + 0.01 + 0.02 * i, 'origin_blade_hit') for i in range(6)]
        script += [(t0 + 0.04, 'z2_hero_cut')]
        script += [(t0 + 0.2 + 0.02 * i, 'z2_blade_return') for i in range(6)]
    try:
        config.SOUND_ENABLED = True
        assets.sfx_clock = lambda: clock[0]
        assets.sound = lambda name, sfx_set=None: W(name)
        assets._recent.clear()
        assets._duck.clear()
        for t, n in sorted(script, key=lambda s: s[0]):
            clock[0] = t
            assets.play_sound(n)
    finally:
        assets.sfx_clock, config.SOUND_ENABLED, assets.sound = old_clock, old_enabled, old_sound
        assets._recent.clear()
        assets._duck.clear()
    buf = np.zeros(44100 * 3)
    for t, f, v in plays:
        x = _read(os.path.join(V6, f + '.wav')) * v / 128.0
        i = int(t * 44100)
        buf[i:i + len(x)] += x
    assert sum(1 for p in plays if p[1].startswith('origin_blade_hit')) <= 6                 # 열둘 가운데 제한이 거른다
    peak = 20 * np.log10(np.abs(buf).max())
    assert peak <= -1.0, round(peak, 2)
    assert options.volume(config.SFX_VOLUME * assets.sfx_gain('n1_qi_slash', 'v6'), options.sfx_level) > 0


def test_new_sounds_are_one_family_and_not_synth_only():
    """몸통이 녹음 재료: 예전 합성판과 스펙트럼이 갈리고(같은 소리로 들리지 않게), 1kHz 아래 몸통이 비지 않고,
    고역 쏠림·저역 쏠림이 없다. 크기는 묶음 기준(목표 ±1.5dB, 최대 -1.2dBFS 아래)."""
    import sfx_metrics as M
    import make_sfx_e4 as E4
    man = _man()['sounds']
    for n in _man()['z2_names']:
        e = man[n]
        for f in e['files']:
            x = _read(os.path.join(V6, f + '.wav'))
            m, q = E4.metrics(x), M.measure(x)
            assert q['peak_db'] <= -1.19 and not q['clip'], (f, q['peak_db'])
            assert abs(q['loud_db'] - e['target']) <= 1.5, (f, q['loud_db'], e['target'])
            assert m['sub'] < 0.75 and m['high'] < 0.6, (f, m)
            assert m['sub'] + m['lowmid'] > 0.15, (f, m)
            if os.path.exists(os.path.join(OLD, f + '.wav')):
                assert M.spectrum_distance(x, _read(os.path.join(OLD, f + '.wav'))) > 1.0, f


def test_tool_is_offline_and_records_the_licence():
    tool = open(os.path.join(ROOT, 'tools', 'make_sfx_z2.py'), encoding='utf-8').read().lower()
    for b in ('urllib', 'requests', 'http', 'xi-api-key', 'elevenlabs_api_key'):
        assert b not in tool, b
    assets_md = open(os.path.join(ROOT, 'docs', 'ASSETS.md'), encoding='utf-8').read()
    assert 'lumina-sfx' in assets_md and 'Lumina Open Game Audio License' in assets_md
    gi = open(os.path.join(ROOT, '.gitignore'), encoding='utf-8').read()
    assert 'assets/sfx_src/lumina_z2/*.wav' in gi                              # 재료 원본은 묶음으로 올리지 않는다(라이선스)


def test_sfx_room_lists_new_names_and_v_goes_to_the_old_synth():
    import sfx_mode
    sfx_mode._catalog = None
    cats = dict(sfx_mode.catalog())
    sfx_mode._catalog = None
    for n in _man()['z2_names']:
        if not n.startswith('b1_'):                                             # b1_*은 주인공 무기 소리 (제자리 그대로)
            assert n in cats['N-00 원형'], n
    sfx_mode._order_cache.clear()
    assert sfx_mode.listen_order('origin_fan') == ['v6', 'v6s5']
    assert sfx_mode.listen_order('z2_hurt') == ['v6']
    sfx_mode._order_cache.clear()
    assert abs(assets.sfx_gain('origin_fan', 'v6s5') - config.SFX_V6_LEVEL) < 1e-9


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
