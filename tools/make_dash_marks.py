"""대시 표식(적 머리 위, 대시 공격이 쌓는 1~3개) 그림을 굽는다 (H1, 2026-11-29). code-drawn, numpy + Pillow.

사용자(11/29): "대시 공격으로 위에 나오는 x 표시 대신에 다른 거 생각해봐 색은 상관없고 다른 모양이면 좋을듯"
예전에는 실행 중 2px 사각형으로 붉은 X를 찍었다. 이제는 모양을 미리 구워 원래 크기로 그린다(픽셀 규칙: 1배, 정수 좌표).
논리 크기로 그리고 정수 2배(도트 2px)로 늘린다. 외곽선은 tools/make_icons.py의 K.

후보 세 가지 (config.MARK_STYLE로 고른다):
  diamond  다이아몬드 칸 셋이 늘 보이고 하나씩 채워진다 (몇 개 남았는지 보인다)
  chevron  아래(적)를 가리키는 꺾쇠가 하나씩 위로 쌓인다 (계급장처럼)
  ring     고리가 1/3씩 닫힌다 (다 닫히면 처형)
그림마다 n = 1·2·3, 막 쌓인 순간(_pop: 새 칸이 흰색, 바깥에 밝은 테)을 따로 굽는다. 처형 예고(몸의 금빛 마름모)도 굽는다.
  assets/ui/mark_<style>_<n>.png, mark_<style>_<n>_pop.png, mark_warn.png

사용: python tools/make_dash_marks.py
"""
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from make_icons import K, up2  # noqa: E402

UI = os.path.join(ROOT, 'assets', 'ui')
STYLES = ('diamond', 'chevron', 'ring')
DARK, BASE, LIGHT = (130, 18, 36), (236, 52, 70), (255, 150, 150)     # 진홍 (예전 X와 같은 계열)
EMPTY, EMPTY_EDGE = (46, 20, 30), (92, 40, 54)                        # 아직 안 찬 칸
WHITE = (255, 255, 255)
GOLD = ((150, 96, 20), (255, 214, 110))                                # 처형 예고 마름모 (예전 색)


def _outline(a, mask, c=K):
    pad = np.pad(mask, 1)
    edge = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~mask
    a[edge] = (*c, 255)


def _paint(a, mask, fill, top, bottom):
    """모양을 칠하고 위 가장자리는 밝게, 아래 가장자리는 어둡게 (빛은 위에서)."""
    a[mask] = (*fill, 255)
    above = np.roll(mask, 1, 0)
    below = np.roll(mask, -1, 0)
    above[0, :] = False
    below[-1, :] = False
    a[mask & ~above] = (*top, 255)
    a[mask & ~below] = (*bottom, 255)


def _cell_colors(state):
    """state: 'empty' / 'on' / 'new' (막 쌓인 칸)."""
    if state == 'empty':
        return EMPTY, EMPTY_EDGE, EMPTY
    if state == 'new':
        return WHITE, WHITE, LIGHT
    return BASE, LIGHT, DARK


def _canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def _finish(a, new=None):
    """바깥 외곽선. 막 쌓인 칸(new)이 있으면 그 칸 둘레의 외곽선을 밝은 테로 (번쩍임)."""
    mask = a[:, :, 3] > 0
    _outline(a, mask)
    if new is not None:
        pad = np.pad(new, 1)
        rim = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~mask
        a[rim] = (*LIGHT, 255)
    return a


# ----- 후보 1: 다이아몬드 칸 셋 -----
def diamond(n, pop):
    r, gap = 4, 2                                                     # 칸 하나는 |dx|+|dy| <= 4 (9x9)
    size = 2 * r + 1
    w, h = 3 * size + 2 * gap + 4, size + 4
    a = _canvas(w, h)
    ys, xs = np.mgrid[0:h, 0:w]
    new = None
    for k in range(3):
        cx, cy = 2 + r + k * (size + gap), 2 + r
        cell = (np.abs(xs - cx) + np.abs(ys - cy)) <= r
        state = 'empty' if k >= n else ('new' if pop and k == n - 1 else 'on')
        fill, top, bottom = _cell_colors(state)
        _paint(a, cell, fill, top, bottom)
        if state == 'new':
            new = cell
        if state == 'empty':                                          # 빈 칸은 테두리만 밝게 (속이 빈 마름모)
            inner = (np.abs(xs - cx) + np.abs(ys - cy)) <= r - 2
            a[cell & ~inner] = (*EMPTY_EDGE, 255)
            a[inner] = (*EMPTY, 255)
        elif state == 'on':                                           # 찬 칸 가운데 밝은 점 하나
            a[cy - 1, cx - 1] = (*LIGHT, 255)
    return _finish(a, new)


# ----- 후보 2: 아래를 가리키는 꺾쇠가 위로 쌓인다 -----
def chevron(n, pop):
    half, thick, step = 6, 3, 5                                        # 너비 13, 두께 3, 위로 5칸씩
    w = 2 * half + 1 + 4
    h = thick + half + (n - 1) * step + 4
    a = _canvas(w, h)
    ys, xs = np.mgrid[0:h, 0:w]
    cx = 2 + half
    new = None
    for k in range(n):                                                # k = 0이 맨 아래(첫 표식)
        tip = h - 3 - k * step                                         # 꼭짓점의 y (아래쪽)
        d = tip - ys                                                   # 꼭짓점에서 위로 몇 칸
        v = (d >= np.abs(xs - cx)) & (d < np.abs(xs - cx) + thick) & (np.abs(xs - cx) <= half)
        state = 'new' if pop and k == n - 1 else 'on'
        fill, top, bottom = _cell_colors(state)
        a[v] = (*fill, 255)
        a[v & (d == np.abs(xs - cx) + thick - 1)] = (*top, 255)        # 위 가장자리 밝게
        a[v & (d == np.abs(xs - cx)) & (np.abs(xs - cx) <= 1)] = (*bottom, 255)   # 꼭짓점 어둡게
        if state == 'new':
            new = v
    return _finish(a, new)


# ----- 후보 3: 고리가 1/3씩 닫힌다 -----
def ring(n, pop):
    ro, ri = 8.6, 5.0
    w = h = 2 * 9 + 1 + 4
    a = _canvas(w, h)
    c = (w - 1) / 2
    ys, xs = np.mgrid[0:h, 0:w]
    dx, dy = xs - c, ys - c
    dist = np.hypot(dx, dy)
    band = (dist <= ro) & (dist >= ri)
    ang = (np.degrees(np.arctan2(dx, -dy)) + 360) % 360                # 위에서 시작해 시계 방향
    new = None
    for k in range(3):
        lo, hi = k * 120 + 11, (k + 1) * 120 - 11                      # 칸 사이 22도 틈
        seg = band & (ang >= lo) & (ang <= hi)
        state = 'empty' if k >= n else ('new' if pop and k == n - 1 else 'on')
        fill, top, bottom = _cell_colors(state)
        a[seg] = (*fill, 255)
        a[seg & (dist >= ro - 1.2)] = (*top, 255)                       # 바깥 테 밝게
        if state == 'new':
            new = seg
    if n >= 3:                                                         # 다 닫히면 가운데 점
        a[(dist <= 1.6)] = (*(WHITE if pop else LIGHT), 255)
    mask = a[:, :, 3] > 0                                              # 외곽선은 바깥쪽과 틈에만 (가운데 구멍은 비운다)
    pad = np.pad(mask, 1)
    edge = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~mask & (dist > ri - 1.5)
    a[edge] = (*K, 255)
    if new is not None:
        pad = np.pad(new, 1)
        rim = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~mask & (dist > ro)
        a[rim] = (*LIGHT, 255)
    return a


def warn():
    """처형 예고: 몸 가운데 금빛 마름모 테 (예전 실행 중 2px 사각형과 같은 모양: 반지름 10의 테, 안쪽 8)."""
    r = 5                                                              # 논리 반지름 5 (화면 10px)
    w = h = 2 * r + 1 + 2
    a = _canvas(w, h)
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.abs(xs - (r + 1)) + np.abs(ys - (r + 1))
    a[d == r] = (*K, 255)
    a[d == r - 1] = (*GOLD[1], 255)
    return a


BUILDERS = {'diamond': diamond, 'chevron': chevron, 'ring': ring}


def main():
    os.makedirs(UI, exist_ok=True)
    for style in STYLES:
        for n in (1, 2, 3):
            for pop in (False, True):
                arr = up2(BUILDERS[style](n, pop))
                path = os.path.join(UI, f'mark_{style}_{n}{"_pop" if pop else ""}.png')
                Image.fromarray(np.ascontiguousarray(arr), 'RGBA').save(path)
                print(path, arr.shape[1], 'x', arr.shape[0])
    path = os.path.join(UI, 'mark_warn.png')
    Image.fromarray(np.ascontiguousarray(up2(warn())), 'RGBA').save(path)
    print(path)


if __name__ == '__main__':
    main()
