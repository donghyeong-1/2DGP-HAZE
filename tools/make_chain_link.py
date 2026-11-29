"""사슬 고리 그림 굽기 (F1 코드 검토 2-1, 2026-11-29): weapon.draw_chain이 고리 하나마다 사각형 4~5개(테두리·쇠·구멍·윗변)를
그리던 것을 같은 칸 그대로 한 장으로 굽는다. 사슬 궁극기는 한 프레임에 고리가 수백 개라 그리기 호출이 수천 번이었다.

칸은 draw_chain의 예전 사각형과 똑같다 (색은 weapon.CHAIN_INK·CHAIN_METAL·CHAIN_HI를 흰 칸 그림에 곱해 화면에 나오던 색). 고리 가운데 (x, y) 기준(위가 +y):
  눕힌 고리 14x10, 왼쪽 아래 = (x - 7, y - 5): 테두리 전체 / 쇠 (2, 2, 10, 6) / 구멍 (4, 4, 6, 2) / 윗변 빛 (2, 2, 4, 2)
  세운 고리  8x12, 왼쪽 아래 = (x - 4, y - 6): 테두리 전체 / 쇠 (2, 2, 4, 8) / 윗변 빛 (2, 2, 2, 4)
시트 assets/effects/chain_link.png (54x18, 칸 정보는 chain_link.json): 왼쪽 14칸 = 눕힌 고리(아래에 붙임), 그다음 8칸 = 세운 고리. 모든 칸이 2px 단위.
H2 (2026-11-29 사용자 "뭔가 더 채찍처럼"): 채찍 평타에 '마디가 실제로 보이는 굵기'로 쓰는 큰 고리 둘을 오른쪽에 더했다 (같은 색·같은 짜임):
  큰 눕힌 고리 20x14 (x 22~): 테두리 / 쇠 (2, 2, 16, 10) / 구멍 (6, 6, 8, 2) / 윗변 빛 (2, 2, 6, 2)
  큰 세운 고리 12x18 (x 42~): 테두리 / 쇠 (2, 2, 8, 14) / 구멍 (4, 4, 4, 10) / 윗변 빛 (2, 2, 2, 6)

  python tools/make_chain_link.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
OUT = os.path.join(ROOT, 'assets', 'effects', 'chain_link.png')
W, H = 54, 18
# (시트 안 왼쪽, 고리 칸: [(왼쪽, 아래, 너비, 높이, 색 이름)]) 좌표는 위가 +y (게임과 같다)
FLAT = (0, [(0, 0, 14, 10, 'ink'), (2, 2, 10, 6, 'metal'), (4, 4, 6, 2, 'ink'), (2, 2, 4, 2, 'hi')])
UPRIGHT = (14, [(0, 0, 8, 12, 'ink'), (2, 2, 4, 8, 'metal'), (2, 2, 2, 4, 'hi')])
FLAT_BIG = (22, [(0, 0, 20, 14, 'ink'), (2, 2, 16, 10, 'metal'), (6, 6, 8, 2, 'ink'), (2, 2, 6, 2, 'hi')])
UPRIGHT_BIG = (42, [(0, 0, 12, 18, 'ink'), (2, 2, 8, 14, 'metal'), (4, 4, 4, 10, 'ink'), (2, 2, 2, 6, 'hi')])


def build():
    from PIL import Image
    import weapon
    # 예전 사각형은 흰 칸 그림(placeholder/px_white.png, 235·240·250)에 색을 곱했다 (SDL 색 곱하기, 반올림). 화면에 나온 그 색 그대로
    white = Image.open(os.path.join(ROOT, 'assets', 'placeholder', 'px_white.png')).convert('RGB').getpixel((0, 0))

    def shown(c):
        return tuple(round(a * b / 255) for a, b in zip(c, white))
    colors = {'ink': shown(weapon.CHAIN_INK), 'metal': shown(weapon.CHAIN_METAL), 'hi': shown(weapon.CHAIN_HI)}
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = img.load()
    for ox, rects in (FLAT, UPRIGHT, FLAT_BIG, UPRIGHT_BIG):
        for left, bottom, w, h, name in rects:
            for x in range(left, left + w):
                for y in range(bottom, bottom + h):
                    px[ox + x, H - 1 - y] = colors[name] + (255,)
    return img


META = {'id': 'fx/chain_link', 'frames': 4, 'frameSize': [W, H], 'columns': 1, 'loop': False, 'scale': 1,
        'cells': {'flat': [0, 0, 14, 10], 'upright': [14, 0, 8, 12], 'flat_big': [22, 0, 20, 14], 'upright_big': [42, 0, 12, 18]},
        'source': 'tools/make_chain_link.py (code-drawn, weapon.draw_chain의 예전 사각형과 같은 칸)'}


if __name__ == '__main__':
    import json
    build().save(OUT)
    with open(OUT[:-4] + '.json', 'w', encoding='utf-8') as f:
        json.dump(META, f, ensure_ascii=False, indent=1)
    print('저장:', OUT)
