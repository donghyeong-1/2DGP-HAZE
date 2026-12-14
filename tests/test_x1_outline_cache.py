"""X1 (2026-12-15, 지휘 쪽이 F3에서 넘긴 것) 테두리 판·실루엣 캐시 (창 없이). 실행: python tests/test_x1_outline_cache.py

- assets.outline_image·silhouette는 임시 폴더에 판을 써 두면서도 게임을 켤 때마다 Pillow로 다시 만들었다(장당 4~9ms).
  원본의 크기·수정 시각을 파일 이름에 넣고, 그 파일이 있으면 만들지 않고 읽는다 (그림이 바뀌면 이름이 달라져 새로 만든다).
- sprites.warm_outlines는 새(v6, OWN_OUTLINE) 그림에 그릴 때(draw_outline: 검은 0·밝은 선 OWN_RIM)와 다른 두께(2·1)로
  판을 만들어, 미리 데워도 그릴 때 다시 만들었다. 그릴 때와 같은 두께로 만든다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))

import assets  # noqa: E402
import pico2d  # noqa: E402
import sprites  # noqa: E402
from PIL import ImageChops  # noqa: E402


class _Count:
    def __init__(self):
        self.n = 0
        self.real = ImageChops.lighter

    def __call__(self, *a):
        self.n += 1
        return self.real(*a)


def _patched(fn):
    old_load, old_lighter = pico2d.load_image, ImageChops.lighter
    count = _Count()
    pico2d.load_image = lambda path: ('img', path)
    ImageChops.lighter = count
    try:
        return fn(count)
    finally:
        pico2d.load_image, ImageChops.lighter = old_load, old_lighter


def test_outline_is_made_once_then_read_from_the_cache_file():
    rel = sprites.path('v6_crasher_idle', 1)

    def run(count):
        assets._outlines.clear()
        first = assets.outline_image(rel, 2, sprites.OUTLINE_COLOR, 1, sprites.RIM_COLOR)
        assert os.path.exists(first[1])
        assets._outlines.clear()                                  # 게임을 다시 켠 것과 같다
        made = count.n
        second = assets.outline_image(rel, 2, sprites.OUTLINE_COLOR, 1, sprites.RIM_COLOR)
        assert count.n == made, '캐시 파일이 있으면 다시 만들지 않는다'
        assert second[1] == first[1]
        st = os.stat(os.path.join(assets.ASSET_DIR, rel))
        assert str(st.st_size) in os.path.basename(first[1]), '원본 크기가 이름에 (그림이 바뀌면 새로 만든다)'
        assets._outlines.clear()
    _patched(run)


def test_silhouette_is_read_from_the_cache_file():
    rel = sprites.path('v6_crasher_idle', 2)
    calls = []

    def run(count):
        import PIL.Image as PI
        real_new = PI.new
        assets._silhouettes.pop(rel, None)
        a = assets.silhouette(rel)
        assets._silhouettes.pop(rel, None)
        PI.new = lambda *x, **k: calls.append(1) or real_new(*x, **k)
        try:
            b = assets.silhouette(rel)
        finally:
            PI.new = real_new
        assert a[1] == b[1] and not calls, '두 번째는 만들지 않고 읽는다'
        assets._silhouettes.pop(rel, None)
    _patched(run)


def test_warm_outlines_uses_the_drawn_thickness():
    seen = []
    old = assets.outline_image
    assets.outline_image = lambda rel, r, c, rim, rc: seen.append((rel, r, rim))
    try:
        sprites.warm_outlines(['v6_origin_p2_idle', 'boss_gatekeeper_idle'])
    finally:
        assets.outline_image = old
    v6 = [s for s in seen if 'v6_origin_p2_idle' in s[0]]
    assert v6 and all((r, rim) == (0, sprites.OWN_RIM) for _, r, rim in v6), v6[:1]
    want = (0, sprites.OWN_RIM) if 'boss_gatekeeper_idle' in sprites.OWN_OUTLINE else (sprites.OUTLINE_WIDTH, sprites.RIM_WIDTH)
    gk = [s for s in seen if 'boss_gatekeeper_idle' in s[0]]
    assert gk and all((r, rim) == want for _, r, rim in gk), '세트마다 draw_outline과 같은 규칙'


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
