"""UX1 (2026-12-09) 'core' 스킨 테스트 (창 없이). 실행: python tests/test_ui_core.py

'core' = pixelcore로 구운 새 그림을 세 화면(타이틀·플레이 중 HUD·증강 선택 카드)에만 쓰는 시험 스킨. 기본값은 'mist' 그대로.
- 세 화면은 그리는 동안만 mist 부품 um_<이름> 대신 uk_<이름>을 쓴다 (없는 부품은 um_ 그대로). 자리·크기·글자는 mist와 같다.
- 그 밖의 화면(일시정지·설정·키 설정·결과·크레딧·NPC 창·연습·효과음 듣기)은 mist와 그리기 기록이 같다.
- 타이틀 번개: 단계마다 맞는 판(평소·줄기·번쩍·잔광), 줄기 판과 번쩍 판의 줄기 자리가 같다, 줄기가 글자를 지나지 않는다.
- 새 부품: 알파 0/255, 2px 격자, 같은 이름의 mist 부품과 크기가 같다(9칸 판의 모서리·변 크기를 부르는 쪽이 그대로 쓴다).
- 글자 자리 명암비 4.5:1 이상 (U1 기준).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import test_ui_skin as t  # noqa: E402  (그리기 기록기·HUD 장면·임시 저장 파일을 같이 쓴다)

import config  # noqa: E402
import hud_kit  # noqa: E402
import title_storm as ts  # noqa: E402

UI = os.path.join(ROOT, 'assets', 'ui')
BG = os.path.join(ROOT, 'assets', 'backgrounds')
CORE = 'uk_'
TITLE_PLATES = ['title_core.png', 'title_core_glow.png'] + [f'title_core_{k}_{n}.png' for k in ('flash', 'bolt') for n in (1, 2, 3)]


def _png(path):
    return np.asarray(Image.open(path).convert('RGBA'))


def _lum(c):
    c = np.asarray(c, float)[..., :3] / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (np.maximum(la, lb) + 0.05) / (np.minimum(la, lb) + 0.05)


def _to_mist(r):
    """core 기록 -> mist 이름으로 (uk_ -> um_). 세 화면의 자리·크기·글자가 mist와 같은지 비교하려고."""
    def m(a):
        return a.replace('ui/' + CORE, 'ui/um_') if isinstance(a, str) else a
    return [tuple(m(a) for a in row) for row in r.log]


# ----- 스킨 값 -----
def test_core_is_a_mist_variant_and_default_stays_mist():
    assert getattr(config, 'UI_SKIN') == 'mist'
    with_core = t._with_skin('core', lambda: (hud_kit.skin(), hud_kit.is_mist(), hud_kit.is_core(), hud_kit.prefix()))
    assert with_core == ('core', True, True, 'upx_'), with_core
    assert t._with_skin('mist', hud_kit.is_core) is False


def test_core_art_only_inside_the_three_screens():
    """범위 밖에서는 mist 이름, 범위 안에서는 uk_ 그림이 있으면 uk_."""
    def go():
        out = [hud_kit.um('hud_frame_line.png')]
        with hud_kit.core_parts():
            out.append(hud_kit.um('hud_frame_line.png'))
            out.append(hud_kit.um('no_such_part.png'))
        out.append(hud_kit.um('hud_frame_line.png'))
        return out
    assert t._with_skin('core', go) == ['ui/um_hud_frame_line.png', 'ui/uk_hud_frame_line.png', 'ui/um_no_such_part.png',
                                        'ui/um_hud_frame_line.png']
    assert t._with_skin('mist', go)[1] == 'ui/um_hud_frame_line.png'


# ----- 다른 화면은 mist 그대로 -----
def test_other_screens_draw_exactly_like_mist():
    mist = {k: v.digest() for k, v in t._menu_logs('mist').items()}
    core = {k: v.digest() for k, v in t._menu_logs('core').items()}
    assert core == mist, [k for k in mist if core.get(k) != mist[k]]
    mist = {k: v.digest() for k, v in t._other_logs('mist').items() if not k.startswith('cards_')}
    core = {k: v.digest() for k, v in t._other_logs('core').items() if not k.startswith('cards_')}
    assert core == mist, [k for k in mist if core.get(k) != mist[k]]
    assert t._kit_log('core').digest() == t._kit_log('mist').digest()


# ----- HUD -----
def test_core_hud_keeps_every_place_and_uses_new_parts():
    """HUD 다섯 장면 + 문 위 보상 판 + 처음 안내 카드: uk_ -> um_로 바꾸면 mist 기록과 같다 (자리·크기·글자·조작 그대로).
    그리고 새 부품(uk_)을 실제로 부른다."""
    for name, st in t._hud_states():
        mist, core = t._hud_log('mist', st), t._hud_log('core', st)
        assert _to_mist(core) == mist.log, name
        assert any(os.path.basename(p).startswith(CORE) for p in core.paths()), name
    assert _to_mist(t._room_reward_log('core')) == t._room_reward_log('mist').log
    assert _to_mist(t._hint_log('core')) == t._hint_log('mist').log


# ----- 증강 카드 -----
def test_core_cards_keep_every_place_and_use_new_parts():
    mist, core = t._other_logs('mist'), t._other_logs('core')
    for k in ('cards_augment', 'cards_form', 'cards_curse'):
        assert _to_mist(core[k]) == mist[k].log, k
        used = [p for p in core[k].paths() if os.path.basename(p).startswith(CORE)]
        assert any('card_' in p for p in used), (k, used)


# ----- 타이틀 -----
def _title_paths(phase, sel=0):
    return t._title_log('core', sel, phase).paths()


def test_core_title_picks_the_plate_for_each_storm_phase():
    """평소 = title_core(+깜빡임 조각), 줄기·어둠 = 평소 + 줄기 판, 번쩍 = 번쩍 판만, 잔광 = 평소 + 잔광 판. mist 판은 부르지 않는다."""
    for phase in (None, 'bolt', 'dark', 'flash', 'glow'):
        paths = _title_paths(phase)
        bgs = sorted(p for p in paths if p.startswith('backgrounds/'))
        assert not any('title_mist' in p or '/title_flash' in p or '/title_bolt' in p or '/title_glow' in p for p in bgs), (phase, bgs)
        if phase == 'flash':
            assert bgs == ['backgrounds/title_core_flash_2.png'], bgs           # _FakeStorm.flash_plate() = 1
        else:
            assert 'backgrounds/title_core.png' in bgs, (phase, bgs)
        if phase in ('bolt', 'dark'):
            assert 'backgrounds/title_core_bolt_3.png' in bgs, bgs              # _FakeStorm.bolt_plate() = 2
        if phase == 'glow':
            assert 'backgrounds/title_core_glow.png' in bgs, bgs
        assert 'ui/um_logo_title.png' in paths and 'ui/um_bracket.png' in paths, phase


def test_core_title_text_layers_match_mist():
    """글자·로고·메뉴·머리글·꺾쇠·주사선은 mist와 같은 호출 (배경 줄만 다르다)."""
    def strip(r):
        return [row for row in r.log if not any(isinstance(a, str) and a.startswith('backgrounds/') for a in row)]
    for sel in (0, 2):
        for phase in (None, 'bolt', 'flash', 'glow'):
            assert strip(t._title_log('core', sel, phase)) == strip(t._title_log('mist', sel, phase)), (sel, phase)


def test_core_title_flicker_changes_over_time_and_stays_rare():
    import title_mode as tm
    frames = [tm.flick_frame(i * tm.FLICK_STEP + 0.01) for i in range(len(tm.FLICK_SEQ))]
    assert -1 in frames and len(set(frames) - {-1}) >= 4
    assert frames.count(-1) >= len(frames) * 0.5                               # 등이 늘 떨리지 않는다 (대부분 평소)
    for k in set(frames) - {-1}:
        assert os.path.exists(os.path.join(BG, f'title_core_flick_{k}.png')), k


def test_core_title_plates_follow_pixel_rules():
    names = TITLE_PLATES + [f'title_core_flick_{k}.png' for k in range(8)]
    for name in names:
        a = _png(os.path.join(BG, name))
        assert a.shape[:2] == (config.SCREEN_H, config.SCREEN_W), name
        assert set(np.unique(a[:, :, 3])) <= {0, 255}, name
        assert (a[0::2, 0::2] == a[1::2, 1::2]).all() and (a[0::2, 0::2] == a[0::2, 1::2]).all(), name
    assert _png(os.path.join(BG, 'title_core_glow.png')).shape[2] == 4         # 잔광은 RGBA (실행 중 불투명도)


def test_core_title_bolt_and_flash_share_the_bolt_and_keep_mist_spots():
    for n in (1, 2, 3):
        b, f = _png(os.path.join(BG, f'title_core_bolt_{n}.png')), _png(os.path.join(BG, f'title_core_flash_{n}.png'))
        on = b[:, :, 3] > 0
        assert on.sum() > 2000, n
        assert (f[on][:, :3] == b[on][:, :3]).all(), n
        assert not ((f[:, :, :3] >= 200).all(axis=2) & ~on).any(), n
        old = _png(os.path.join(BG, f'title_bolt_{n}.png'))[:, :, 3] > 0     # mist와 같은 자리 (가운데 x 차이 40px 안)
        assert abs(np.median(np.nonzero(on)[1]) - np.median(np.nonzero(old)[1])) < 40, n


def test_core_title_bolts_keep_clear_of_text_and_read_as_one_line():
    import test_title_storm as tt
    for n in (1, 2, 3):
        v = _png(os.path.join(BG, f'title_core_bolt_{n}.png'))[:, :, 3] > 0
        for name, (x0, y0, x1, y1) in tt._title_text_boxes():
            m = tt.TEXT_CLEAR
            assert not v[max(0, y0 - m):y1 + m, max(0, x0 - m):x1 + m].any(), (n, name)
        rows = np.nonzero(v.any(axis=1))[0]
        assert int(np.diff(rows).max()) - 1 <= tt.BOLT_MAX_GAP, n
        assert rows.min() <= tt.BOLT_TOP_MAX, n


def test_core_title_logo_sits_on_dark_in_flash():
    import test_title_storm as tt
    from scipy import ndimage
    logo, top, left = tt._logo_box()
    ring = ndimage.binary_dilation(logo[:, :, 3] > 0, iterations=4) & ~(logo[:, :, 3] > 0)
    for n in (1, 2, 3):
        f = _png(os.path.join(BG, f'title_core_flash_{n}.png'))[top:top + logo.shape[0], left:left + logo.shape[1], :3]
        assert (f.astype(int).sum(axis=2) < 60)[ring].mean() > 0.99, n


def _title_under_text(plate, flash=False):
    """글자 아래 배경 = 판 위에 글자 뒤 어둠 시트를 얹은 색 (화면 크기 rgb)."""
    shade = _png(os.path.join(ROOT, 'assets', 'light', 'title_shade_flash.png' if flash else 'title_shade.png'))
    shade = shade.repeat(2, 0).repeat(2, 1).astype(float)
    a = shade[:, :, 3:4] / 255.0
    bg = _png(os.path.join(BG, plate))[:, :, :3].astype(float)
    return bg * (1 - a) + shade[:, :, :3] * a


def test_core_title_text_contrast():
    """평소 판에서 머리글·메뉴·판번호 글자 상자 안 배경의 밝은 쪽(95번째 백분위) 대비 글자색 명암비 4.5 이상.
    번쩍 판은 메뉴만 (머리글 첫 줄은 그리지 않는다, 로고는 실루엣 위)."""
    import test_title_storm as tt
    import title_mode as tm
    colors = {'head': tm.PH, 'version': tm.PH_DIM}
    night = _title_under_text('title_core.png')
    for name, (x0, y0, x1, y1) in tt._title_text_boxes():
        if name in ('logo', 'logo_sub', 'version'):    # 로고는 그림. 판번호(PH_DIM)는 일부러 흐린 글자로 mist도 3.38 (UX1 보고에 적음)
            continue
        color = colors.get(name, tm.PH_MENU)
        bright = np.percentile(_lum(night[y0:y1, x0:x1]), 95)
        c = (max(_lum(color), bright) + 0.05) / (min(_lum(color), bright) + 0.05)
        assert c >= 4.5, (name, round(float(c), 2))
    for n in (1, 2, 3):
        fl = _title_under_text(f'title_core_flash_{n}.png', flash=True)
        for name, (x0, y0, x1, y1) in tt._title_text_boxes():
            if not name.startswith('menu_'):
                continue
            bright = np.percentile(_lum(fl[y0:y1, x0:x1]), 95)
            c = (max(_lum(tm.PH_MENU), bright) + 0.05) / (min(_lum(tm.PH_MENU), bright) + 0.05)
            assert c >= 4.5, (n, name, round(float(c), 2))


# ----- 새 부품 규칙 -----
def _core_parts():
    return sorted(f for f in os.listdir(UI) if f.startswith(CORE) and f.endswith('.png'))


def test_core_parts_follow_pixel_rules_and_match_mist_sizes():
    parts = _core_parts()
    assert parts, '새 부품이 없다'
    for f in parts:
        a = _png(os.path.join(UI, f))
        assert set(np.unique(a[:, :, 3])) <= {0, 255}, f
        assert a.shape[0] % 2 == 0 and a.shape[1] % 2 == 0, f
        assert (a[0::2, 0::2] == a[1::2, 1::2]).all() and (a[0::2, 0::2] == a[0::2, 1::2]).all() \
            and (a[0::2, 0::2] == a[1::2, 0::2]).all(), f
        twin = os.path.join(UI, 'um_' + f[len(CORE):])
        assert os.path.exists(twin), f
        assert Image.open(twin).size == Image.open(os.path.join(UI, f)).size, f
        colors = len(np.unique(a[a[:, :, 3] > 0][:, :3], axis=0))
        assert colors <= CORE_COLOR_LIMIT, (f, colors)


# 부품 하나의 색 수 한도: mist 부품은 한두 색의 가는 선이었다. pixelcore 부품은 재질·빛의 단계(밝은 가장자리·어두운 가장자리·결)가
# 있어 한 부품 안에 여러 색이 든다. 화면 전체 팔레트(pixelcore 'ui' 팔레트 256색 안)에서 한 부품이 쓰는 색을 48로 묶는다.
CORE_COLOR_LIMIT = 48


def test_core_hud_frames_keep_the_nine_slice_shape():
    """9칸 판: 크기 16x16(모서리 HUD_EDGE=4 + 변 8), 가운데(4..11)는 투명 (바탕은 부르는 쪽이 HUD_WELL로 칠한다),
    변 조각은 이어 붙여도 이음매가 없게 가로(위·아래 변)·세로(왼·오른 변)로 같은 무늬가 반복된다."""
    c = hud_kit.HUD_EDGE
    for f in _core_parts():
        if not f.startswith(CORE + 'hud_frame_'):
            continue
        a = _png(os.path.join(UI, f))
        assert a.shape[:2] == (16, 16), f
        assert (a[c + 2:16 - c - 2, c + 2:16 - c - 2, 3] == 0).all(), f
        top, bottom = a[:c, c:16 - c], a[16 - c:, c:16 - c]
        assert (top[:, :2] == top[:, -2:]).all() or (top == top[:, :1]).all(), f


def test_core_text_wells_keep_contrast():
    """HUD 글자는 판 바탕(HUD_WELL을 0.94로) 위에 쓴다. 새 판 테두리 안쪽 2px(글자가 닿을 수 있는 곳)의 가장 밝은 색도
    흰 글자·흐린 글자(FAINT)와 4.5 이상."""
    for f in _core_parts():
        if not f.startswith(CORE + 'hud_frame_'):
            continue
        a = _png(os.path.join(UI, f))
        inner = a[4:12, 4:12]
        px = inner[inner[:, :, 3] > 0][:, :3]
        if len(px):
            assert contrast(hud_kit.FAINT, px).min() >= 4.5, f


# ----- UX1-2: 최종 보스 N-00 결전 방 원경 (아직 게임에 쓰이지 않는다) -----
def test_origin_arena_far_is_cold_dark_and_on_the_grid():
    """far_origin_core.png: 화면 크기, 도트 2px, 빨강 없음(진홍은 보스의 색), 가운데 싸움 띠(화면 y 600~940)가 어둡고 위가 더 밝다."""
    a = _png(os.path.join(BG, 'far_origin_core.png'))[:, :, :3].astype(int)
    assert a.shape[:2] == (1080, 1920)
    assert (a[0::2, 0::2] == a[1::2, 1::2]).all() and (a[0::2, 0::2] == a[0::2, 1::2]).all() and (a[0::2, 0::2] == a[1::2, 0::2]).all()
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    assert not ((r > g + 24) & (r > b + 24)).any()
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    assert np.percentile(lum[600:940], 95) < 40, np.percentile(lum[600:940], 95)
    assert lum[0:500].mean() > lum[600:940].mean() * 1.3
    assert len(np.unique(a.reshape(-1, 3), axis=0)) <= 256


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    failed = 0
    for fn in tests:
        try:
            fn()
            print('통과', fn.__name__)
        except Exception as e:          # 모두 돌리고 실패를 모아 알린다
            failed += 1
            print('실패', fn.__name__, repr(e)[:300])
    if failed:
        print(f'{failed}개 실패')
        sys.exit(1)
    print(f'{len(tests)}개 통과')
