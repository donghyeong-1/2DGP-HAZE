"""공통 차징 공격 (W-A, 2026-11-29 사용자 요청): 네 무기 모두 좌클릭(패드는 공격 버튼)을 꾹 누르면 차징 공격.

사용자: "차징 공격을 추가하고, 마우스 좌클릭 꾹 눌러서 하는 것으로 하며 캐릭터 위에 게이지를 추가하고,
게이지가 완벽하게 가득 차면 차징 공격이 나간다. 점프 차징 공격은 공중에서 아래로 찍는 공격으로 하자."

규칙 (수치는 config의 W-A 블록):
- 누르는 순간 평타가 나간다 (Player.handle_event -> request_attack, 지금 그대로). 짧은 클릭은 평타 한 번뿐이다.
- 누른 채로 CHARGE_DELAY초가 지나면 머리 위 게이지가 차오르기 시작하고, CHARGE_TIME초 뒤 가득 차는 순간 차징 공격이 나간다.
  누르고 있어도 평타는 저절로 이어지지 않는다 (전에는 쿨다운마다 이어 쳤다). 무기가 아직 못 치면(쿨다운) 칠 수 있게 되는 순간 나간다.
- 가득 차기 전에 떼면 취소. 맞거나(HIT)·기절·대시·무기 교체·무기 형태 동작 중이면 취소되고, 다시 누를 때까지 차지 않는다.
- 차는 동안은 천천히 걷는다(CHARGE_MOVE). 점프는 된다: 공중에서 가득 차면 점프 차징(내려찍기)이 나간다.
- 땅에서 가득 차면 weapon.charge_attack(), 공중이면 weapon.charge_plunge(). 내려찍기의 낙하·착지는 여기서 돌고,
  착지 피해·이펙트는 weapon.charge_land(x, y)가 무기마다 다르게 한다.
- 차징 공격은 게이지를 쓰지 않는다 (맞히면 평타 규칙대로 오른다).

Player에 붙는 값: charge_state(차오르는 중이면 dict), charge_hold(누른 시간), charge_blocked(다시 누를 때까지 막힘),
charge_dive(내려찍기로 떨어지는 중이면 dict), charge_flash(가득 찬 순간 반짝임 남은 시간), _charge_was_held.
"""
import assets
import config
import effects


def reset(p):
    p.charge_state = None
    p.charge_hold = 0.0
    p.charge_blocked = False
    p.charge_dive = None
    p.charge_flash = 0.0
    p.charge_preview = False
    p._charge_was_held = False


def on_room_change(p):
    """방을 옮긴다 (F1 1-1, Player.on_room_change): 차오르던 것과 내려찍기를 버린다. 누른 채 문을 지나면 다시 누를 때까지 차지 않는다
    (내려찍기가 남으면 새 방에 들어서자마자 꽂혔다)."""
    p.charge_state = None
    p.charge_dive = None
    p.charge_flash = 0.0
    p.charge_preview = False
    p.charge_blocked = True


def active(p):
    """머리 위 게이지가 차오르는 중인가."""
    return getattr(p, 'charge_state', None) is not None


def need(p):
    """가득 차는 데 걸리는 시간. 무기가 charge_need()로 바꿀 수 있다 (건틀릿 '고속 충전' 증강)."""
    w = p.weapon
    f = getattr(w, 'charge_need', None)
    return f() if f is not None else config.CHARGE_TIME


def bar_visible(p):
    """머리 위 바가 지금 보이는가 (X4): 누른 채 CHARGE_BAR_SHOW초가 지나 빈 바가 보이거나, 차오르는 중이거나, 가득 찬 반짝임."""
    if getattr(p, 'state', None) == 'DEAD':
        return False
    return active(p) or getattr(p, 'charge_flash', 0.0) > 0 or getattr(p, 'charge_preview', False)


def ratio(p):
    st = getattr(p, 'charge_state', None)
    if st is None:
        return 0.0
    return min(1.0, st['t'] / max(need(p), 0.01))


def cancel(p, block=True):
    """차오르던 것을 버린다. block이면 다시 누를 때까지 차지 않는다."""
    p.charge_state = None
    if block:
        p.charge_blocked = True


def _busy(p):
    """지금은 차오르지 못하는 때: 맞음·기절·대시·내려찍기 중, 무기 형태 동작 중, 궁극기 직후, 누르면 이어 쏘는 무기."""
    w = p.weapon
    if p.state in ('HIT', 'DEAD', 'DASH') or p.stunned or p.charge_dive is not None:
        return True
    if getattr(w, 'form_state', None) is not None:          # v8 형태(중량 타격 모으기 등)가 이 누름을 쓰고 있다
        return True
    if (w.last_kind or '').startswith('ult_') and w.cooldown > 0:
        return True
    ult_alive = getattr(p, 'ult_alive', None)
    if ult_alive is not None and ult_alive():               # F1 1-6: 궁극기가 아직 돈다 (ULT_COOLDOWN보다 긴 사슬·건틀릿)
        return True
    return bool(getattr(w, 'hold_repeats', lambda: False)())


def tick(p, dt):
    """Player.update가 매 프레임 부른다 (무기 update 뒤, 공격 입력 처리 전)."""
    p.charge_flash = max(0.0, p.charge_flash - dt)
    p.charge_preview = False
    if p.charge_dive is not None:
        _tick_dive(p, dt)
    held = p.attack_held
    if held and not p._charge_was_held:                     # 새로 눌렀다 (마우스·패드·테스트 모두 attack_held로 온다)
        p.charge_hold, p.charge_blocked, p.charge_state = 0.0, False, None
    p._charge_was_held = held
    if not held:
        p.charge_state = None                               # 가득 차기 전에 뗐다: 취소 (아무것도 나가지 않는다)
        p.charge_hold = 0.0
        p.charge_blocked = False
        return
    wait = getattr(p.weapon, 'charge_wait', None)
    if wait is not None and wait():                         # F1 1-3: 쌍권총 장전 중·0발: 세지 않는다 (장전이 끝난 뒤부터 다시 센다)
        p.charge_state = None
        p.charge_hold = 0.0
        return
    p.charge_hold += dt
    if p.charge_blocked:
        return
    if _busy(p):
        if p.charge_state is not None or p.charge_hold >= config.CHARGE_DELAY:
            cancel(p)
        return
    st = p.charge_state
    if st is None:
        p.charge_preview = p.charge_hold >= config.CHARGE_BAR_SHOW      # X4: 차오르기 전부터 빈 바 (누르고 있다는 것이 보이게)
        if p.charge_hold >= config.CHARGE_DELAY:
            p.charge_state = dict(t=0.0, full=False, weapon=p.weapon)
            assets.play_new('charge_start')                 # W-F: 차오르기 시작 (v5에만 소리, 예전 묶음은 조용히 그대로)
        return
    if st['weapon'] is not p.weapon:                        # 무기를 바꿨다
        cancel(p)
        return
    st['t'] += dt * (1.0 if p.on_ground else config.CHARGE_AIR_RATE)   # X4: 공중에서는 빨리 찬다 (점프 한 번 안에 내려찍기)
    if not st['full'] and st['t'] >= need(p):
        st['full'] = True
        p.charge_flash = config.CHARGE_FLASH
        cx, cy = _bar_center(p)
        effects.spawn_bloom(cx, cy, (255, 255, 255), life=0.18, strength=0.55)  # 가득 찬 순간 반짝 (별 섬광은 게이지를 가려서 쓰지 않는다)
        assets.play_new('charge_full', 'pickup')          # W-F: 가득 참 전용 소리 (예전 묶음은 줍기 소리를 빌린다)
    if st['full'] and _can_fire(p.weapon):
        fire(p)


def _can_fire(w):
    """가득 찼을 때 지금 내보낼 수 있는가. 무기가 charge_ready()로 정할 수 있다 (건틀릿: 쿨다운이 아니라 돌진이 끝났는가)."""
    f = getattr(w, 'charge_ready', None)
    return f() if f is not None else w.ready


def fire(p):
    """가득 찼다: 땅이면 무기별 차징 공격, 공중이면 내려찍기. 한 번 누름에 한 번."""
    w = p.weapon
    p.charge_state = None
    p.charge_blocked = True
    if p.on_ground:
        w.charge_attack()
        w.last_kind = 'charge'
    else:
        w.charge_plunge()
        w.last_kind = 'charge_plunge'
    w.last_enhanced = False


# ----- 점프 차징: 내려찍기 -----
def start_dive(p):
    """곧장 아래로 빠르게 떨어진다 (무기 공통). 땅에 닿으면 weapon.charge_land."""
    p.charge_dive = dict(t=0.0, weapon=p.weapon)
    p.vx, p.vy = 0.0, -config.CHARGE_PLUNGE_SPEED
    p.lunge_vx = 0.0
    if p.weapon.weapon_id == 'pipe':
        p.start_plunge_pose()
    assets.play_new('charge_dive', 'swing_plunge')        # W-F: 점프 차징 낙하 (예전 묶음은 찍기 바람)
    cx, cy = p.center
    effects.spawn_bloom(cx, cy, effects.zone_glow(p), life=0.14, strength=0.7)


def air_fall_cap(p):
    """공중에서 바가 보이는 동안(모으는 중) 떨어지는 속도 하한 (Player.update가 중력 뒤에 쓴다). 해당 없으면 None."""
    if p.on_ground or getattr(p, 'charge_dive', None) is not None or not bar_visible(p) or getattr(p, 'charge_flash', 0) > 0:
        return None
    return -config.CHARGE_AIR_FALL


def dive_velocity(p):
    """떨어지는 동안 주인공 속도 (Player._apply_swing_motion). 아니면 None."""
    if getattr(p, 'charge_dive', None) is None:
        return None
    return 0.0, -config.CHARGE_PLUNGE_SPEED


def _tick_dive(p, dt):
    d = p.charge_dive
    if p.state in ('DEAD', 'HIT') or p.stunned or d['weapon'] is not p.weapon:   # F1 1-8: 맞거나 기절해도 취소 (착지 폭발 없음)
        p.charge_dive = None
        return
    d['t'] += dt
    if p.on_ground and d['t'] > 0.0:
        p.charge_dive = None
        p.weapon.charge_land(p.x, p.y)
        return
    if d['t'] >= config.CHARGE_PLUNGE_TIME:
        p.charge_dive = None
        return
    p.invuln_left = max(p.invuln_left, dt * 2)              # 떨어지는 동안은 맞지 않는다 (짧다)
    p.steady_left = max(p.steady_left, dt * 2)
    if p.weapon.weapon_id == 'pipe':
        p.swing_left = max(p.swing_left, p.swing_total * 0.5)   # 내려찍는 자세를 쥐고 떨어진다
    if int(d['t'] / 0.03) != int((d['t'] - dt) / 0.03):
        p.afterimages.append([p.x, p.y, p.face_dir, config.AFTERIMAGE_LIFE, p._body_frame()])
    p.weapon.dive_tick(d['t'], dt)                         # Y3: 떨어지는 동안 무기마다 덧붙이는 연출 (쌍권총 아래로 난사)


# ----- 자세 -----
CHARGE_POSES = {'pipe': ('n09_swing_side', 1), 'pistol': ('n09_pistol', 1), 'gauntlet': ('n09_gauntlet', 1),
                'chain': ('n09_chain', 1)}   # 차는 동안: 있는 그림(젖힘·겨눔·주먹 당김·돌림)을 그대로 쓴다
DIVE_POSES = {'pistol': ('n09_pistol_air', 3), 'chain': ('n09_chain_air', 3)}   # 떨어지는 동안: 아래 겨눔


def pose(p):
    """차는 동안·떨어지는 동안의 몸 그림. 해당 없으면 None (휘두르는 중이면 그 그림이 먼저다)."""
    import sprites
    wid = getattr(p.weapon, 'weapon_id', '')
    if p.charge_dive is not None:
        name = DIVE_POSES.get(wid)
        if name and name[0] in sprites.SKIN:
            return name
        return None
    if not active(p) or p.swing_left > 0 or p.punch_left > 0:
        return None
    name = CHARGE_POSES.get(wid)
    if name and (name[0] in sprites.SKIN or name[0] in sprites.FRAMES):
        return name
    return None


# ----- 머리 위 게이지 -----
def _bar_center(p):
    return p.x, p.y + config.PLAYER_HB_H + config.CHARGE_BAR_LIFT + config.CHARGE_BAR_H // 2


def _mix(a, b, k):
    return tuple(int(round(x + (y - x) * k)) for x, y in zip(a, b))


def draw(p):
    """머리 위 게이지 (mist HUD 말투: 가는 테두리 + 어두운 바탕 + 한 색 속, 위 밝은 줄).
    X4 (11/29 사용자 "차징바가 없음"): 104x14로 키우고, 바깥 어두운 테두리 2px로 밝은 배경·이펙트 위에서도 윤곽을 남기고,
    테두리는 차오를수록 밝아지며, 칸 금(CHARGE_BAR_TICKS)과 앞머리 흰 줄로 차는 것이 보이게 했다.
    누른 채 CHARGE_BAR_SHOW초부터 빈 바가 먼저 보이고, 가득 찬 순간 CHARGE_FLASH초 하얗게 반짝인다.
    play_mode의 층 훅이 세계 층 맨 위(이펙트 다음, UI 아래)에서 부른다 (주인공 층에서 그리면 섬광·먼지에 가렸다)."""
    if not bar_visible(p):
        return
    w, h = config.CHARGE_BAR_W, config.CHARGE_BAR_H
    left = int(p.x) // 2 * 2 - w // 2
    bottom = int(p.y + config.PLAYER_HB_H + config.CHARGE_BAR_LIFT) // 2 * 2
    flash = p.charge_flash > 0
    r = 1.0 if flash else ratio(p)
    edge = config.CHARGE_BAR_FULL if flash else _mix(config.CHARGE_BAR_EDGE, config.CHARGE_BAR_EDGE_HI, r)
    assets.draw_rect_color(left - 4, bottom - 4, w + 8, h + 8, config.CHARGE_BAR_OUTLINE, 0.9)   # 바깥 어두운 테두리
    assets.draw_rect_color(left - 2, bottom - 2, w + 4, h + 4, edge)          # 테두리 한 줄 (2px)
    assets.draw_rect_color(left, bottom, w, h, config.CHARGE_BAR_BG, 0.94)    # 바탕
    fill = int(w * r) // 2 * 2
    if fill > 0:
        color = config.CHARGE_BAR_FULL if flash else config.CHARGE_BAR_FILL
        assets.draw_rect_color(left, bottom, fill, h, color)
        assets.draw_rect_color(left, bottom + h - 2, fill, 2, (255, 255, 255), 0.7)   # 위 밝은 줄
        if fill < w:
            assets.draw_rect_color(left + fill - 2, bottom, 2, h, (255, 255, 255))   # 차오르는 앞머리
    n = config.CHARGE_BAR_TICKS
    for k in range(1, n):                                                     # 칸 금: 속 위에도 바탕 위에도 보이는 어두운 2px
        x = left + (w * k // n) // 2 * 2
        assets.draw_rect_color(x, bottom, 2, h, config.CHARGE_BAR_OUTLINE, 0.55)
