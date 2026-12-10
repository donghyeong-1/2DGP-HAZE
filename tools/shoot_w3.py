"""W3 (2026-12-11) 실제 창 촬영: 연습장에서 원형의 검 받기, 새 증강 열셋이 걸리는 순간, 카드 창(긴 이름이 겹치는지), 가진 증강 목록.

tools/frame_check.py의 W3_SCENES를 실제 창에서 같은 프레임 순서(입력 -> draw -> update -> draw, 정지는 지우지 않는다)로 돌린다.
설정·저장은 임시 폴더 (사용자 파일을 읽지도 쓰지도 않는다). 창은 두 번째 모니터(--display 2).
  python tools/shoot_w3.py --display 2                  # 전부 (practice muts cards)
  python tools/shoot_w3.py --display 2 cards            # 일부
결과는 shots/review/W3_*.png.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import frame_check as fc  # noqa: E402
import shoot_w2 as sw  # noqa: E402

OUT = os.path.join(ROOT, 'shots', 'review')


def _save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('저장', os.path.relpath(os.path.join(OUT, name), ROOT))


def _modal(win, mode, prep):
    """멈춘 게임 위에 창(mode)을 열어 한 장 그린다."""
    import game_framework
    import play_mode
    import transition
    game_framework.stack[:] = [play_mode, mode]
    mode.update_canvas = lambda: None
    if hasattr(mode, 'enter'):
        mode.enter()
    prep()
    for _ in range(40):
        game_framework.frame_time = fc.DT
        if hasattr(mode, 'update'):
            mode.update()
    transition.reveal(0.0)
    mode.draw()
    img = win.read()
    game_framework.stack[:] = [play_mode]
    return img


def shoot_practice(win):
    """연습장: 무기 줄에서 원형의 검을 고른 메뉴 -> 받은 뒤 허수아비를 치는 화면. 저장에는 검이 없다 (임시 저장 확인)."""
    import meta
    import play_mode
    import practice
    import practice_mode
    play_mode_, st, p = fc.fresh_play(stage=0, weapon=None)
    play_mode._go_stage('practice')
    st, p = play_mode.stage, play_mode.player
    r = fc.Runner()
    r.run(0.5)
    assert not meta.state.get('blades'), '임시 저장인데 원형의 검을 가진 것으로 되어 있다'

    def pick():
        practice_mode.stage, practice_mode.player = st, p
        practice_mode.selected = practice_mode.ROWS.index('weapon')
        practice_mode.index['weapon'] = practice.WEAPONS.index('blades')
    _save(_modal(win, practice_mode, pick), 'W3_practice_menu.png')
    practice.set_weapon(p, 'blades')
    i = next(k for k, w in enumerate(p.weapons) if w is not None and w.weapon_id == 'blades')
    p.swap_weapon(i, strike=False)
    fc.aim(p, 300)
    grabs = []

    def on_draw(rr):
        if rr.frame in (20, 34, 50):
            grabs.append(win.read().resize((960, 540)))
    r2 = fc.Runner(on_draw=on_draw)
    r2.run(1.2, {6: fc.press, 7: fc.release, 26: fc.press, 27: fc.release, 46: fc.press, 47: fc.release})
    sw.strip(grabs[:3], os.path.join(OUT, 'W3_practice_swing.png'), cols=3,
             label=f'연습장: 원형의 검을 받아 휘두른다 (저장의 원형의 검 = {bool(meta.state.get("blades"))}, 들고 나감 = '
                   f'{bool(meta.state.get("blades_out"))}) (절반 크기)')


def shoot_muts(win):
    """새 증강 열셋: 장면마다 넷을 잘라 한 판에 (원래 크기의 절반)."""
    import mutations as mu
    import play_mode
    rows, notes = [], []
    bad = []
    for name, scene in fc.W3_SCENES:
        grabs = {}

        def on_draw(r, grabs=grabs):
            p = play_mode.player
            if p is None:
                return
            if r.frame in (24, 32, 44, 66) and r.frame not in grabs:
                grabs[r.frame] = sw.crop_at(win.read(), p.x + 140, p.y + 110, 640, 400)
        r = fc.Runner(on_draw=on_draw)
        ok = scene(r)
        mid = name[3:]
        print(f'  {name}: 그림 {r.draws}장', '' if ok else '(증강이 안 걸림)')
        if not ok:
            bad.append(name)
        shots = [grabs[k] for k in sorted(grabs)][:4]
        while len(shots) < 4:
            shots.append(shots[-1] if shots else win.read().resize((640, 400)))
        rows += shots
        label = mu.MUTATIONS[mid]['name']
        notes += [f'{label} ({mid}) {k}' for k in sorted(grabs)][:4] + [''] * (4 - len(grabs))
    half = [t.resize((t.width // 2, t.height // 2)) for t in rows]
    sw.strip(half, os.path.join(OUT, 'W3_muts.png'), cols=8, notes=notes,
             label='W3 새 증강 13장, 실제 창, 입력 -> draw -> update -> draw (절반 크기)' + (f' / 안 걸림 {bad}' if bad else ''))


CARD_SETS = [
    ('W3_cards_blades.png', ['bstick_recall', 'borbit_veil', 'bloom_feast']),
    ('W3_cards_pipe.png', ['dashcut_brink', 'air_reset', 'ember_feast']),
    ('W3_cards_gun.png', ['ric_seek', 'dshot_hover', 'charge_vent']),
    ('W3_cards_chain.png', ['link_swap', 'pierce_mark', 'dash_feast']),
    ('W3_cards_crash.png', ['crash_rebound', 'bret_cut', 'borbit_evo']),
]


def shoot_cards(win):
    """카드 창: 새 카드가 모두 한 번씩 (긴 이름·설명이 테두리·서로 겹치는지 본다). 일시정지의 가진 증강 목록."""
    import mutation_mode
    import mutations
    import pause_mode
    play_mode, st, p = fc.fresh_play()
    p.give_weapon('chain')
    fc.Runner().run(0.3)
    for out, ids in CARD_SETS:
        def prep(ids=ids):
            mutation_mode.setup(p, ids)
            mutation_mode.age = 5.0
            mutation_mode.selected = 1
        _save(_modal(win, mutation_mode, prep), out)
    for m in ('bstick_recall', 'borbit_veil', 'ember_feast', 'bloom_feast', 'dash_feast', 'link_swap', 'pierce_mark'):
        mutations.give(p, m)
    _save(_modal(win, pause_mode, lambda: None), 'W3_pause.png')


SCENES = dict(practice=shoot_practice, muts=shoot_muts, cards=shoot_cards)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('scenes', nargs='*', default=list(SCENES))
    ap.add_argument('--display', type=int, default=None)
    a = ap.parse_args()
    win = sw.Window(a.display)
    try:
        for name in a.scenes:
            SCENES[name](win)
    finally:
        win.close()


if __name__ == '__main__':
    main()
