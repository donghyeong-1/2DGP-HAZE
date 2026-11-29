"""X4: 사용자의 처음 요청(11/29 첫 번째) 줄을 실제 창에서 하나씩 찍는다 (tools/x4_shots.py lines 가 부른다).

줄마다 연속 프레임(0.05초 간격) 한 장씩: shots/review/x4_line_<이름>.png
- jump_<무기>: "점프 차징 공격은 공중에서 아래로 찍는 공격" (점프 -> 누른 채로 -> 가득 차면 내려찍기)
- punch: 건틀릿 "기본공격 = 그냥 주먹" (세 번 클릭, 게이지 값 함께)
- rush: 건틀릿 "차징공격 = 앞으로 돌진하며 공격" + "게이지 소모 안 함" (게이지 값 함께)
- e2: 건틀릿 "강화 공격 2타(강화 2단계)시 적과 충돌하면 블러"
"""
import os

from x4_shots import DT, label, sheet


def _gauge_label(p, text):
    return f'{text}  게이지 {p.gauge.value:.0f}%'


def _film(s, out, name, n, every, title, crop=(900, 520), up=0.7, follow=True):
    p = s.p
    tiles = []
    t = 0.0
    anchor = (p.x, p.y)
    for i in range(n):
        img = s.grab()
        ax, ay = (p.x, p.y) if follow else anchor
        sx, sy = s.screen_of(ax, ay)
        w, h = crop
        box = (sx - w // 3, sy - int(h * up), sx - w // 3 + w, sy - int(h * up) + h)
        tiles.append(label(img.crop(box), _gauge_label(p, f'{title} t={t:.2f}')))
        s.step(every)
        t += every * DT
    sheet(tiles, 4, os.path.join(out, f'x4_line_{name}.png'))


def run(s, out):
    # 점프 차징 = 내려찍기 (네 무기)
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        p = s.new_room(weapon=wid, gauge=40)
        s.spawn('guard', 160)
        s.step(20)
        s.mouse_at(p.x + 300, p.y + 60)
        p.request_jump()                  # 뛰고 나서 누른다 (X4: 공중에서는 빨리 차고 천천히 떨어져, 한 번 점프 안에 내려찍기)
        s.step(4)
        s.press()
        _film(s, out, f'jump_{wid}', 16, 3, f'{wid} 점프 후 누름', crop=(900, 640), up=0.9, follow=False)
        s.release()
    # 건틀릿 주먹 3연타
    p = s.new_room(weapon='gauntlet', gauge=40)
    e = s.spawn('guard', 150)
    e.hp = e.max_hp = 5000
    s.step(20)
    s.mouse_at(p.x + 300, p.y + 60)
    tiles = []
    for k in range(3):
        s.press()
        s.step(1)
        s.release()
        for j in range(4):
            img = s.grab()
            sx, sy = s.screen_of(p.x, p.y)
            tiles.append(label(img.crop((sx - 200, sy - 300, sx + 500, sy + 60)), _gauge_label(p, f'주먹 {k + 1}타 +{j * 0.05:.2f}s')))
            s.step(3)
        s.step(6)
    sheet(tiles, 4, os.path.join(out, 'x4_line_punch.png'))
    # 건틀릿 지상 차징 = 앞으로 돌진 (게이지 그대로)
    p = s.new_room(weapon='gauntlet', gauge=40)
    e = s.spawn('guard', 330)
    e.hp = e.max_hp = 5000
    s.step(20)
    s.mouse_at(p.x + 300, p.y + 60)
    s.press()
    s.step(int((0.22 + 0.9) / DT) - 6)
    _film(s, out, 'rush', 12, 3, '돌진 차징', crop=(1000, 420), up=0.85, follow=False)
    s.release()
    # 강화 2단계 돌진이 적과 부딪히면 블러
    p = s.new_room(weapon='gauntlet', gauge=90)
    e = s.spawn('guard', 330)
    e.hp = e.max_hp = 5000
    s.step(20)
    p.request_enhance()
    s.step(2)
    p.request_enhance()
    s.step(2)
    s.mouse_at(p.x + 300, p.y + 60)
    level = p.gauge.enhance_level                 # 누르면 강화가 쓰여 0이 되므로 누르기 전에 읽는다
    s.press()
    s.step(1)
    s.release()
    _film(s, out, 'e2', 12, 2, f'강화 {level}단계 돌진', crop=(1000, 420), up=0.85, follow=False)
