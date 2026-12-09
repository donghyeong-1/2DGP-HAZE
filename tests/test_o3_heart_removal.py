"""O3 헤이즈 심장 걷어내기 테스트 (2026-12-09, 창 없이). 실행: python tests/test_o3_heart_removal.py

사용자(2026-12-09): "최종 보스 헤이즈 심장? 이거 없애고 좀 강력한 보스를 구상하자".
지휘 쪽 설계: 심장을 지운 뒤에도
- 탈출 화면의 '아크를 눕혔나'(ending_mode)가 맞아야 한다: 탑에서 N-00이 나왔거나 아크가 쓰러졌으면 True.
- 심장 기록이 남은 옛 저장 파일(meta.BOSSES의 heart, first_kill:heart, died_at:heart 원인 글)을 읽어도 죽지 않고,
  심장 기록은 최종 보스(origin) 기록으로 읽는다.
- NPC 대사에 심장 조건이 남지 않는다.
사용자의 실제 저장·설정 파일은 열지 않는다: options.PATH·meta.PATH를 임시 경로로 바꾼다.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))

import meta  # noqa: E402
import options  # noqa: E402
import talk  # noqa: E402

_TMP = tempfile.mkdtemp(prefix='haze_o3_')
meta.PATH = os.path.join(_TMP, 'save.json')
options.PATH = os.path.join(_TMP, 'options.json')


class _Boss:
    def __init__(self, kind, alive=True):
        self.kind, self.alive = kind, alive


def test_ark_down_counts_origin_or_fallen_ark():
    import ending_mode
    assert ending_mode.ark_down_of(_Boss('origin'))
    assert ending_mode.ark_down_of(_Boss('origin', alive=False))
    assert ending_mode.ark_down_of(_Boss('ark', alive=False))
    assert not ending_mode.ark_down_of(_Boss('ark'))
    assert not ending_mode.ark_down_of(_Boss('crasher', alive=False))
    assert not ending_mode.ark_down_of(None)


def test_bosses_list_ends_with_origin_not_heart():
    assert meta.BOSSES[-1] == 'origin' and 'heart' not in meta.BOSSES


def test_old_save_with_heart_records_loads_as_origin():
    old = {'crystals': 30, 'runs': 5, 'beaten': ['gate', 'crasher', 'ark', 'heart'],
           'last': {'escaped': False, 'zone': 'stage3', 'cause': '헤이즈 심장의 결정 비',
                    'first': ['ark', 'heart'], 'rooms': 9, 'kills': 33}}
    with open(meta.PATH, 'w', encoding='utf-8') as f:
        json.dump(old, f, ensure_ascii=False)
    meta.load()
    assert meta.state['crystals'] == 30
    assert meta.state['beaten'] == ['gate', 'crasher', 'ark', 'origin']
    assert meta.state['last']['first'] == ['ark', 'origin']
    found = talk.tags(meta.state['last'], meta.state['runs'])
    assert 'died_at:origin' in found and 'died_at:heart' not in found
    for who in ('mechanic', 'keeper', 'archivist'):
        assert talk.speech(who, meta.state) is not None


def test_broken_old_save_values_do_not_crash():
    with open(meta.PATH, 'w', encoding='utf-8') as f:
        json.dump({'beaten': 'heart', 'last': {'first': 'heart', 'cause': 12}}, f)
    meta.load()
    assert meta.state['beaten'] == [] and meta.state['last']['first'] == []


def test_origin_and_companions_are_named_causes():
    import killers
    assert talk.cause_kind(killers.describe(_Boss('origin'))) == 'boss:origin'
    for k in 'abcd':
        assert talk.cause_kind(killers.describe(_Boss('origin_' + k))) == 'boss:origin'
    assert talk.cause_kind('총감시관 아크') == 'boss:ark'


def test_dialogue_has_no_heart_conditions_and_speaks_of_origin():
    d = talk.data()
    keys = {e[0] for lines in d.LINES.values() for e in lines}
    assert not any('heart' in k for k in keys)
    assert 'died_at:origin' in keys
    assert not any('심장' in e[1] for lines in d.LINES.values() for e in lines)


def test_heart_game_files_are_gone():
    root = os.path.join(HERE, '..')
    assert not os.path.exists(os.path.join(root, 'src', 'heart.py'))
    for rel in ('assets/backgrounds/boss_card_heart.png', 'assets/backgrounds/far_heart.png',
                'assets/sprites/unified/skin_heart.json'):
        assert not os.path.exists(os.path.join(root, rel)), rel
    unified = os.listdir(os.path.join(root, 'assets', 'sprites', 'unified'))
    assert not [n for n in unified if n.startswith(('heart_', 'v6_heart_'))]


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    failed = 0
    for t in tests:
        try:
            t()
            print('통과', t.__name__)
        except Exception as ex:                                  # noqa: BLE001
            failed += 1
            print('실패', t.__name__, type(ex).__name__, str(ex)[:200])
    if failed:
        print(f'{failed}개 실패')
        sys.exit(1)
    print(f'{len(tests)}개 통과')
