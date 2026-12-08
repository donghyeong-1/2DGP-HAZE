"""B0 조사 도구(tools/ai_probe.py)가 깨지지 않게 지키는 가벼운 테스트. 창 없이: python tests/test_ai_probe.py

도구는 게임 코드를 고치지 않고 돌려 보기만 한다. 여기서는 (1) 자리 고르기가 잠긴 문 칸을 고르지 않는지,
(2) 알려진 사례(pit_02에서 위층 주인공 아래의 사냥개가 낭떠러지 앞에 멈춤)를 짧게 돌려 잡아내는지,
(3) 보스 한 판과 밀기 조사가 오류 없이 끝나고 결과 모양이 맞는지만 본다. 사건의 수는 게임을 고치면 바뀌므로 세지 않는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import ai_probe as A  # noqa: E402


def test_spots_are_inside_locked_room():
    for name in ('pit_02', 'shaft_09', 'boss_arena', 'gate_arena'):
        info = A.RoomInfo(name)
        spots = info.spots()
        assert set(spots) >= {'entry', 'high', 'low', 'far', 'hide'}, name
        for key, cell in spots.items():
            assert info.valid(cell), (name, key, cell)          # 문 칸(잠기면 벽)이나 벽 속이 아니다
            assert cell in info.reach, (name, key, cell)


def test_probe_catches_known_ledge_stop():
    A.install()
    A.options.test_mode = True
    pr = A.Probe('pit_02', 'hound', 'high', 1, 8.0)
    r = pr.run()
    assert {'hits', 'uses', 'overlap', 'queue'} <= set(r)
    stuck = [e for e in pr.events if e['event'] == 'stuck']
    assert stuck, pr.events
    assert any(e['why'].get('why') == 'ledge' and e['why'].get('path') for e in stuck), stuck
    assert all('repro' in e and e['repro'].startswith('python tools/ai_probe.py') for e in pr.events)


def test_boss_probe_and_displace_run():
    A.install()
    A.options.test_mode = True
    pr = A.Probe('boss_arena', 'crasher', 'cell', 0, 4.0, phase=1, cell=(10, 17))
    r = pr.run()
    assert r['kind'] == 'crasher' and r['uses'], r
    assert r['pcell'] == [10, 17], r                         # 주인공 칸은 pcell (사건의 cell = 적이 박힌 칸과 이름이 겹치지 않게)
    boss = next(e for e in A.game_world.world[A.game_world.LAYER_ENEMY] if e.kind == 'crasher')
    pr.event('in_wall', boss, 1.0, cell=(3, 4))
    assert pr.events[-1]['cell'] == (3, 4) and pr.events[-1]['pcell'] == [10, 17]
    evs = A.displace_room('hall_01', 'slum', 0)
    assert isinstance(evs, list)
    table = A.count_table([dict(event='stuck', enemy='slum'), dict(event='in_wall', enemy='hound')])
    assert list(table)[0] == 'in_wall|hound'                 # 심각한 사건이 먼저


if __name__ == '__main__':
    test_spots_are_inside_locked_room()
    test_probe_catches_known_ledge_stop()
    test_boss_probe_and_displace_run()
    print('ai_probe 테스트 3개 통과')
