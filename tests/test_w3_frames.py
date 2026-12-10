"""W3 (2026-12-11) 새 증강 열셋을 든 채로 실제 게임 흐름의 프레임 순서(입력 -> draw -> update -> draw)로 돈다. python tests/test_w3_frames.py

보이지 않는 그림판(SDL dummy + 소프트웨어 렌더러)에 play_mode.draw 전체를 그린다 (tools/frame_check.py W3_SCENES, 촬영 tools/shoot_w3.py와 같은 장면).
한 장면이라도 예외가 나면 실패, 증강이 실제로 걸리지 않아도 실패.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import frame_check as fc  # noqa: E402


def test_every_new_w3_card_fires_in_real_frame_order():
    import mutations as mu
    names = {n[3:] for n, _ in fc.W3_SCENES}
    assert names == set(mu.W3_CARDS), names ^ set(mu.W3_CARDS)
    bad = []
    for name, scene in fc.W3_SCENES:
        r = fc.Runner(thin=True)
        t = time.time()
        ok = scene(r)
        print(f'  {name}: 그림 {r.draws}장, {time.time() - t:.1f}초', '' if ok else '(증강이 안 걸림)')
        assert r.draws > 10, name
        if not ok:
            bad.append(name)
    assert not bad, bad


if __name__ == '__main__':
    fc.open_headless()
    test_every_new_w3_card_fires_in_real_frame_order()
    print('모두 통과 (1개)')
