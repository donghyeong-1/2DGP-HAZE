# R1 코드 검토 결과 (2026-11-29 변경분)

## 요약
- 검토 범위는 `git diff d53aa70 HEAD -- src/ tests/`(2026-11-29 작업분: S4~S6, W-A~W-F, X1~X4, Y1~Y3)이며, 전체 테스트(`python tests/run_all.py`, 1231개)는 모두 통과한다.
- 개별 기능 단위에서는 잘 동작하지만, 여러 작업이 같은 공통 코드(`Stage.enter_room`, `HazeGauge`, `Player`, `charge`, `weapon`, `drama`)를 서로 다르게 가정하면서 **실제 소프트락·오동작이 나는 합치기 버그**가 다수 확인됐다.
- 가장 시급한 항목은 ① 방 전환 시 `Chain`·`GauntletUlt` 영구 잠금(소프트락), ② `HazeGauge.use_enhance()`의 구슬 선흡수(`flush`) 직후 오버로드·사망 + 강화 비용 이중 차감, ③ 쌍권총 장전 중·잔탄 0발 상태에서 차징 공격/내려찍기 무한 발사, ④ `PipeUltPath._bloom`의 128px 좌측 어긋남, ⑤ `drama._merged` 리셋 누락으로 인한 피해 숫자 증발이다.
- 그 밖에 `Stage.update()`의 `1 / 60` 하드코딩(슬로 모션·고주사율에서 보상 창 조기 팝업), 궁극기·내려찍기 중 무기 교체/대시 겹침, `ChainUlt`/`PipeUltPath`의 과다한 draw call, `sfx_mode`의 비-v5 묶음 디스크 읽기, 테스트 전역 상태 미복원을 정리했다.

---

## 1. 실제 버그 · 합치기 어긋남

### 1-1. 방 전환(`Stage.enter_room`) 시 `Chain`·`GauntletUlt` 영구 잠금(소프트락) 및 무기·차징 상태 잔류
- **심각도**: 높음
- **파일:줄**: `src/stage.py:370-372`, `src/weapon.py:2578-2616`, `src/weapon.py:2985-3025`, `src/weapon.py:4971-5040`, `src/charge.py:169-188`
- **무엇이 잘못됐나**:
  - `Stage.enter_room()`(및 `next_stage`/`jump_to`)은 방을 옮길 때 `game_world.world[LAYER_EFFECT]`의 객체를 일괄 삭제하지만, `self.player.weapon`의 정리(`on_put_away()` 등)나 `charge.reset()`·`forms` 초기화를 호출하지 않는다.
  - **`Chain` 영구 잠금**: `Chain.ready`는 `self.cooldown <= 0 and self.hook is None and self.swing is None`을 본다. `ChainSwing`이나 `ChainHook`이 `LAYER_EFFECT`에 있는 상태에서 방을 옮기면 해당 이펙트가 삭제되어 `_done()`이 영영 불리지 않고, `self.swing` 또는 `self.hook`이 `None`이 되지 않아 **사슬 공격이 영구 불가**가 된다. 게다가 `Chain.on_put_away()`는 `self.swing`만 끊고 `self.hook`은 정리하지 않아, 무기를 바꿨다 돌아와도 `self.hook` 잠금이 풀리지 않는다.
  - **`GauntletUlt` 영구 잠금**: `GauntletUlt`가 모으기(`gather`) 단계일 때 방을 옮기면 `gw.ult_gather`가 `True`로 영구 고착되어 `Gauntlet.ready`가 `False`로 고정되고 모으기 자세·패리 판정이 풀리지 않는다. 돌진(`rush`) 단계에 방을 옮기면 `gw.rush['ult']`가 살아남아 `Gauntlet._update_rush()`가 `if r.get('ult') is not None: return`으로 매 프레임 조기 반환하면서 `gw.rush`가 영구 유지되고, `Player._apply_swing_motion()`이 주인공 속도를 `1700px/s`로 계속 덮어쓴다.
  - **차징 내려찍기 잔류**: 아래 문(`'D'`) 위에서 점프 차징 내려찍기(`p.charge_dive`) 도중 방을 넘어가면 `charge_dive`가 초기화되지 않아 새 방에 진입하자마자 `1700px/s`로 꽂히며 `charge_land()`가 터진다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 방을 클리어해 문을 연 뒤, 문 앞에서 `Chain`으로 휘두르거나(또는 `ChainHook` 발사, `Gauntlet` 궁극기 시전 직후) 문으로 걸어 들어간다.
  2. `Stage.enter_room()`이 `LAYER_EFFECT`를 비운다.
  3. 새 방에서 좌클릭을 눌러도 `cw.ready == False`(또는 `gw.ready == False`, `gw.rush_velocity() == (1700.0, None)`) 상태가 풀리지 않아 공격 불가/벽으로 무한 돌진한다.
- **고치는 방향**:
  - `Stage.enter_room()`에서 `LAYER_EFFECT`를 비우기 전에 플레이어에 `on_room_change()`(보유한 모든 무기의 정리 메서드 호출, `charge.reset(p)`, `p.dash_strike_queued = False`, `forms` 상태 초기화)를 부른다.
  - `Chain.on_put_away()`에서 `self.hook`도 함께 취소·제거하고, `Chain.update()`/`Gauntlet._update_rush()`에 참조 중인 이펙트가 `game_world.world[LAYER_EFFECT]`에 없으면 스스로 참조를 비우는 방어 코드를 둔다.

### 1-2. `HazeGauge.use_enhance()` — `flush()`로 오버로드(또는 사망)가 터져도 강화 비용을 또 빼고 단계를 올림
- **심각도**: 높음
- **파일:줄**: `src/haze_gauge.py:226-234`, `src/player.py:710-725`
- **무엇이 잘못됐나**:
  - W-E 구슬 시스템 합치기에서 `use_enhance()` 맨 앞에 `self.flush()`를 넣었지만, `flush()` 도중 오버로드(`value >= cap`)나 오버로드 사망(`zone == DEAD` 또는 `player.state == 'DEAD'`)이 발생했는지 확인하지 않고 곧장 `self.add(-self.cost, 'enhance')`, `self.enhance_level += 1`을 실행한다.
  - 특히 구슬은 1% 단위로 여러 개 들어가므로, 예를 들어 `value=96`, 날아오는 구슬 6%(`pending_total=6`)인 상태에서 오버로드를 피하려고 `E`를 누르면:
    1. `flush()`가 4번째 구슬에서 100%에 도달해 **오버로드**를 일으킨다(최대 체력 20% 피해, `stun_timer=1.5`, `value=30.0`으로 리셋).
    2. 남은 구슬 2개가 더해져 `value=32.0`이 된다.
    3. 곧이어 `self.add(-25, 'enhance')`가 실행되어 게이지가 **`7.0`(FADE 구간)**까지 곤두박질치고, 기절하거나 저주·저체력으로 이미 죽은(`player.state == 'DEAD'`) 상태인데도 `enhance_level`이 `1` 올라가며 `True`를 반환한다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 전투 중 게이지가 `95~99%`일 때 적을 때려 구슬이 날아오는 중(합산 `100%` 이상) 오버로드를 막으려 `E` 키를 누른다.
  2. 게이지를 태워 오버로드를 피하는 대신 오버로드 폭발(20% 피해 + 1.5초 기절)이 터지고, 동시에 강화 비용 `-25%`까지 빠져 `7%` FADE 구간이 된다. 체력이 낮았으면 죽은 상태에서 강화 성공(`True`)이 반환된다.
- **고치는 방향**:
  - `E` 강화의 의도는 게이지를 소모해 오버로드를 제어하는 것이므로, `flush()`로 판정을 먼저 돌리지 말고 `self._flush_into_value()`로 날아오는 양만 합산한 뒤 `-self.cost`를 빼고 한 번에 `_apply`로 판정하거나, `flush()`를 유지한다면 `flush()` 전후 오버로드/사망 발생 여부를 검사해 터졌으면 즉시 `return False` 한다.

### 1-3. W-A(공통 차징) × W-C(쌍권총 장전) 어긋남 — 장전 중·잔탄 0발이어도 차징 공격·점프 내려찍기 무한 발사
- **심각도**: 높음
- **파일:줄**: `src/weapon.py:970`, `src/weapon.py:1719-1757`, `src/weapon.py:1951-2014`, `src/charge.py:67-76`, `src/charge.py:122-125`
- **무엇이 잘못됐나**:
  - `Pistols`는 `Pipe.ready`(`self.cooldown <= 0`)를 그대로 상속해 장전 중(`self.reloading == True`)이나 탄창 0발(`self.ammo == 0`)일 때도 `w.ready == True`다 (`ui.py:505`의 조준점만 `not reloading`을 따로 확인한다).
  - `charge._busy(p)`와 `charge._can_fire(w)`는 `reloading`을 확인하지 않고, `Pistols.charge_attack()`과 `Pistols.charge_plunge()`/`charge_land()`도 `reloading` 검사나 `_take_round()` 호출이 전혀 없다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 쌍권총으로 14발을 다 쏴 자동 장전(`reload_left = 0.9s`, `ammo = 0`)이 시작되게 한다.
  2. 장전이 시작되자마자 좌클릭을 꾹 누른다(공중에서 누르면 `CHARGE_AIR_RATE`로 더 빨리 찬다).
  3. 장전이 끝나기도 전에(`ammo == 0`, `reloading == True`인 채로) 관통 6배 차징샷(`charge_attack`) 또는 8발 내려찍기(`charge_plunge`)가 그대로 발사된다.
- **고치는 방향**:
  - `Pistols`에 `charge_ready()`(또는 `ready` 프로퍼티 오버라이드)를 두어 `not self.reloading and self.ammo > 0`을 요구하거나, 의도적으로 장전 중 차징을 막을 것이라면 `charge._busy(p)`에서 `getattr(w, 'reloading', False)`를 차단한다. 차징 공격이 탄환을 소비해야 한다면 `charge_attack()`/`charge_land()`에서도 `_take_round()` 호출 여부를 규칙에 맞게 통일한다.

### 1-4. `PipeUltPath._bloom` — `img.w // 2` 이중 차감으로 블룸이 왼쪽으로 128px 밀림
- **심각도**: 높음
- **파일:줄**: `src/weapon.py:4558-4566`, `src/assets.py:106-116`
- **무엇이 잘못됐나**:
  - `assets.draw_image(img, x, y)`는 `x`를 **가로 가운데**, `y`를 **아래 가장자리**로 다루어 내부에서 `left = int(round(x)) - img.w // 2`를 계산한다.
  - `effects.Bloom.draw()`(`src/effects.py:620`)와 `draw_chain_light()`(`src/weapon.py:4230`)는 이 규약에 맞춰 `x`는 그대로 넘기고 `y`만 `y - img.h // 2`를 넘긴다.
  - 반면 X1에서 추가된 `PipeUltPath._bloom()`은 `assets.draw_image_added(img, int(x) // 2 * 2 - img.w // 2, int(y) // 2 * 2 - img.h // 2, ...)`로 `x`에서도 `img.w // 2`를 미리 빼 버린다. `bloom_256.png`는 256×256이므로 파이프 궁극기 경로 위의 모든 푸른 글로우가 **경로에서 왼쪽으로 128px 벗어나서** 그려진다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 파이프로 E 3단계 궁극기(`PipeUlt`)를 발동한다.
  2. 푸른 빛 경로(`PipeUltPath`)가 그려질 때 꺾임점과 선분 위의 블룸 빛이 실제 선분보다 왼쪽으로 128px 치우쳐 떠 있다.
- **고치는 방향**:
  - `src/weapon.py:4565`에서 `- img.w // 2`를 제거해 `int(x) // 2 * 2, int(y) // 2 * 2 - img.h // 2`로 수정한다.

### 1-5. `drama._merged` — `drama.reset()` 누락 및 삭제된 `DamageNumber` 재사용으로 피해 숫자 증발
- **심각도**: 중간
- **파일:줄**: `src/drama.py:93-98`, `src/drama.py:167`, `src/drama.py:226-249`
- **무엇이 잘못됐나**:
  - Y2에서 사슬 궁극기(`ChainUlt`) 다단 히트 숫자를 합치기 위해 모듈 전역 딕셔너리 `drama._merged`가 추가됐지만, `drama.reset()`에서 `_merged.clear()`를 호출하지 않는다.
  - 더 직접적인 문제는 `damage_number()`가 `_merged.get(id(target))`를 찾았을 때 `n.time < NUMBER_LIFE * 0.8`만 확인하고 **`n`이 현재 `game_world.world[LAYER_EFFECT]`에 아직 들어 있는지 확인하지 않는다**는 점이다.
  - 방 전환(`Stage.enter_room`)이나 `game_world.clear()`·연습장 리셋으로 `DamageNumber` 객체 `n`이 월드에서 제거되면 `n.update()`가 멈춰 `n.time`이 `0.52` 미만으로 동결된다. 이후 같은 대상(연습장 허수아비)이나 Python이 같은 메모리 주소(`id()`)를 재사용한 새 적에게 `merge=True` 타격이 들어가면, 월드에 없는 고아 객체 `n`에 숫자만 합산하고 새 `DamageNumber`를 만들지 않아 **피해 숫자가 화면에 전혀 표시되지 않는다**.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 연습장 허수아비에게 사슬 궁극기(`merge=True`)를 맞힌 직후 0.5초 안에 연습장을 리셋하거나(또는 `game_world.clear()`/방 재진입).
  2. 같은 허수아비(또는 같은 `id()`를 받은 새 적)에게 다시 사슬 궁극기를 쓰면 `LAYER_EFFECT`에 `DamageNumber`가 추가되지 않고 피해 숫자가 증발한다.
- **고치는 방향**:
  - `drama.reset()`에 `_merged.clear()`를 추가한다.
  - `damage_number()`에서 기존 `n`을 재사용하기 전에 `n in game_world.world[game_world.LAYER_EFFECT]`를 확인하고, 없으면 버리고 새로 생성한다.

### 1-6. 궁극기 시전 중 무기 교체(`swap_weapon`)·재공격 겹침 및 `ULT_COOLDOWN` 조기 만료
- **심각도**: 중간
- **파일:줄**: `src/player.py:583-602`, `src/weapon.py:4381-4386`, `src/weapon.py:4679-4690`, `src/weapon.py:4971-5040`, `src/charge.py:74`
- **무엇이 잘못됐나**:
  - `Player.swap_weapon()`은 궁극기 시전 중인지 확인하지 않는다.
    - **`PistolUlt` 중 교체**: `PistolUlt`가 `LAYER_EFFECT`에서 계속 돌아가며 주인공 좌표를 `self.home`에 고정하고 무적·난사를 유지하는 동안, 교체한 두 번째 무기(파이프·건틀릿·사슬)로 동시에 공격·차징·교체기까지 발동할 수 있다.
    - **`GauntletUlt` 모으기(`gather`) 중 교체**: `swap_weapon()`이 `Gauntlet.on_put_away()`를 불러 `ult_gather = False`로 만들지만 `GauntletUlt`는 계속 살아 있다가 0.5초 뒤 `_step_gather()`가 집어넣은 건틀릿에 `w.rush`를 건다. `Player._apply_swing_motion()`은 현재 손에 든 새 무기의 `rush_velocity()`만 보므로 주인공이 전혀 돌진하지 않고 `_step_rush()`가 즉시 빗나감(`_miss`)으로 끝난다.
  - **`ULT_COOLDOWN`(0.9초)보다 긴 궁극기**: `ChainUlt`(약 1.03초)와 `GauntletUlt`(모으기 0.5초 + 돌진 + 벽 비행 최대 3.0초)는 `config.ULT_COOLDOWN = 0.9`보다 길다. 0.9초가 지나 `w.cooldown == 0`이 되면 궁극기 이펙트가 아직 진행 중인데도 `w.ready == True`가 되고 `charge._busy()`의 `(w.last_kind or '').startswith('ult_') and w.cooldown > 0` 차단도 풀려, 궁극기 도중에 일반 공격·차징 공격·(처치로 게이지가 찼다면) 궁극기 중복 발동까지 가능하다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 쌍권총과 파이프를 보유한 상태에서 쌍권총 궁극기(`PistolUlt`)를 발동한 직후 `Tab`/`Q`로 파이프로 교체한다 -> 무적 난사 상태가 유지된 채 파이프로 동시 공격 가능.
  2. 건틀릿 궁극기(`GauntletUlt`)로 적을 잡아 `fly` 단계로 끌고 가는 중(발동 후 0.9초 경과) 좌클릭을 누르거나 꾹 누른다 -> 궁극기가 끝나기도 전에 건틀릿이 `ready == True`가 되어 공격/차징이 겹친다.
- **고치는 방향**:
  - 활성 궁극기 객체를 플레이어(또는 무기)가 참조(`player.active_ult`)하도록 두고, `active_ult`가 살아 있는 동안 `swap_weapon()`, `request_attack()`, `charge._busy()`를 일관되게 막는다.

### 1-7. `Stage.update()` · `_rescue_lost()` · `_tick_pending_reward()`의 `1 / 60` 하드코딩
- **심각도**: 중간
- **파일:줄**: `src/stage.py:679`, `src/stage.py:767-845`, `src/stage.py:870-880`, `src/play_mode.py:252`
- **무엇이 잘못됐나**:
  - W-E의 보상 대기 타이머(`reward_wait`, `reward_gap`)와 Y1의 길 잃은 적 구출 타이머(`lost_time`)가 모두 실제 `dt`가 아닌 `1 / 60`을 고정으로 더한다(`Stage.update()` 자체가 `dt` 인자를 받지 않는다).
  - 특히 방을 클리어하는 순간 `_on_room_cleared()`가 **항상 슬로 모션(`SLOW_CLEAR = (0.45, 0.35)`, `SLOW_BOSS = (1.1, 0.25)`)을 건다**. `game_world.update(world_dt)` 안의 `Corpse`·`CutHalves`·`FinisherCut`은 0.25~0.35배속으로 천천히 재생되는데, `stage.update()`의 `reward_wait`는 슬로 모션과 무관하게 매 프레임 `1 / 60`씩 차오른다.
  - 120Hz/144Hz 환경(또는 프레임 제한이 풀린 PC)에서는 `reward_wait`와 `reward_gap`이 실제 시간보다 **2~2.4배 빠르게** 흘러, `REWARD_MAX_WAIT(3.0초)`에 ~1.25초 만에 도달해 보스/마지막 적 사망 연출 도중 증강 선택 창이 먼저 떠 버린다. 반대로 30fps PC에서는 길 잃은 적 구출(`LOST_RESCUE_TIME`)과 보상 틈(`REWARD_GAP`)이 2배 느려진다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 120Hz/144Hz 모니터(또는 `SLOW_BOSS` 0.25배속 연출 중)에서 보스/관문 방의 마지막 적을 처치한다.
  2. `Corpse`/`CutHalves` 연출이 아직 진행 중인데 `reward_wait`가 `1/60` × 프레임 수로 `REWARD_MAX_WAIT`에 먼저 도달해 보상 창이 연출을 끊고 뜬다.
- **고치는 방향**:
  - `Stage.update(self, dt=1 / 60)` 형태로 기본값을 유지해 기존 테스트 호환을 지키고, `play_mode.update()`에서 실제 `dt`(또는 슬로 모션이 반영된 `world_dt`와 실시간 `dt`를 구분해 전달)를 넘겨 모든 타이머가 초 단위로 일관되게 흐르게 한다.

### 1-8. `charge_dive`(점프 내려찍기) 및 `Gauntlet.rush` 중 대시·기절 겹침
- **심각도**: 중간
- **파일:줄**: `src/charge.py:169-188`, `src/weapon.py:2583-2616`, `src/player.py:840-867`
- **무엇이 잘못됐나**:
  - `charge._tick_dive()`는 `p.state in ('DEAD',)`와 무기 교체만 검사하고 **`DASH` 상태나 `p.stunned`(오버로드 기절)**를 검사하지 않는다.
  - 점프 차징 내려찍기(`charge_dive`) 도중 대시 키를 누르면 `request_dash()`가 통과되어 **대시 슬롯이 1칸 소모**되고 `p.state`가 `'DASH'`로 바뀌지만, 같은 프레임 `Player._apply_swing_motion()`이 `charge.dive_velocity(p)`로 속도를 `(0.0, -1700.0)`으로 덮어쓴다. 결국 대시 스프라이트·무중력 상태로 바닥에 수직 낙하하며 대시 칸만 날아간다.
  - 내려찍기 도중 날아오던 게이지 구슬이 닿아 오버로드(`p.stunned == True`)가 터져도 `charge_dive`가 취소되지 않고 기절한 채로 착지 폭발(`charge_land`)을 일으킨다.
  - `Gauntlet._update_rush()`도 `HIT`/`DEAD`/`stunned`만 확인하고 `DASH`를 막지 않아 같은 방식으로 대시 슬롯이 낭비된다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 공중에서 좌클릭을 꾹 눌러 점프 차징 내려찍기(`charge_dive`)를 발동한다.
  2. 바닥에 닿기 전 `Shift`/우클릭으로 대시를 누른다.
  3. `dash_slots`가 1 줄고 `state == 'DASH'`가 되지만 수평 이동 없이 `vx=0, vy=-1700`으로 수직 추락한다.
- **고치는 방향**:
  - 내려찍기(`p.charge_dive is not None`)·`Gauntlet.rush` 중에는 `request_dash()`를 거부하거나, 반대로 대시 캔슬을 허용할 의도라면 `request_dash()` 진입 시 `p.charge_dive = None`·`Gauntlet.rush = None`으로 동작을 깔끔히 끊어 준다. `charge._tick_dive()`에는 `p.stunned` 및 `p.state == 'HIT'` 취소 조건을 추가한다.

### 1-9. W-E 보상 대기(`_reward_held`) × 무기·적 개편 합치기 어긋남 — `punch_left`·`ChainSwing`·`FallingWreck`·`WallBreak` 누락
- **심각도**: 중간
- **파일:줄**: `src/stage.py:850-868`, `src/enemy_kinds.py:251-285`, `src/weapon.py:5221`
- **무엇이 잘못됐나**:
  - W-E의 `Stage._reward_held()`는 주인공 공격 동작 대기 조건으로 `p.swing_left > 0 or p.ult_pose_left > 0`만 검사한다. 그러나 `swing_left`를 쓰는 무기는 `Pipe`뿐이고, **쌍권총(`Pistols`)·건틀릿(`Gauntlet`)·사슬(`Chain`)은 모두 `p.punch_left`(및 `Chain.swing`)를 쓴다**. 즉, W-E가 파이프 기준으로만 작성돼 나머지 세 무기의 공격 동작이 끝나기 전에 보상 카운트가 시작된다.
  - 적 사망 연출 대기에서도 `Corpse`만 `holds_reward()`를 갖고 있고, 2구역 드론의 사망 추락·폭발 객체인 `FallingWreck`(`src/enemy_kinds.py:251`)에는 `holds_reward()`가 없어 드론을 마지막 적으로 처치하면 추락 폭발이 끝나기 전에 카운트가 돈다.
  - 건틀릿 궁극기 벽 충돌 폭발 `WallBreak`(약 0.48초)도 `HOLD_NAMES`에 빠져 있다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 2구역 전투방에서 마지막 남은 드론을 건틀릿이나 사슬로 처치한다.
  2. `Corpse`가 생기지 않고 `FallingWreck`만 떨어지는데 `_reward_held()`가 `punch_left`와 `FallingWreck`을 모두 놓쳐, 드론 잔해가 바닥에 부딪혀 터지기도 전에 보상 대기(`REWARD_GAP`)가 끝나 증강 선택 창이 뜬다.
- **고치는 방향**:
  - `Stage._reward_held()`의 플레이어 검사에 `p.punch_left > 0`, `getattr(p.weapon, 'swing', None) is not None`, `p.charge_dive is not None`을 추가한다.
  - `FallingWreck`에 `holds_reward()`(착지 폭발 전까지 `True`)를 추가하고, `HOLD_NAMES`에 `'WallBreak'`(필요 시 `'ChainUlt'`, `'PistolUlt'`, `'PipeUlt'`, `'GauntletUlt'`)를 포함한다.

### 1-10. `HazeGauge.drain()` — `pending_total` 합산 때문에 `value`가 `floor` 아래로 떨어져 FADE 구간 진입
- **심각도**: 중간
- **파일:줄**: `src/haze_gauge.py:175-180`
- **무엇이 잘못됐나**:
  - `drain(amount, floor=config.GAUNTLET_FLOOR)`는 docstring상 `floor`(기본 5%) 아래로 내려가지 않아야 하지만, W-E 수정에서 `room = self.value + self.pending_total - floor`로 바꾸고 `self.add(-min(amount, room), 'drain')`을 바로 적용한다.
  - 예를 들어 `value=10.0`, `pending_total=15.0`, `floor=5.0`일 때 `drain(8.0)`을 부르면 `room=20.0`이므로 `value`가 `2.0`까지 내려간다. `value > 0`이라 `_flush_into_value()`가 돌지 않으므로, 구슬이 닿기 전까지 `value=2.0 < floor(5.0)` 상태가 되어 `FADE` 구간 진입(공격력 -30%, `warn_low` 경고음)이 불필요하게 발생한다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 게이지가 낮은 상태(`10%`)에서 적을 때려 구슬(`15%`)이 날아오는 도중 `drain(8.0, floor=5.0)`이 호출된다.
  2. 게이지가 `floor=5%`에서 멈추지 않고 `2%`로 떨어지며 `FADE` 경고음과 공격력 감소가 잠깐 걸린다.
- **고치는 방향**:
  - `drain`이 `self.value - take < floor`가 될 때 필요한 만큼만 `pending`에서 먼저 흡수하거나, `value` 자체의 하한을 `floor`로 지키도록 보정한다.

### 1-11. `Pipe.followup`·`Player.dash_strike_queued`가 무기 교체 시 정리되지 않음
- **심각도**: 중간
- **파일:줄**: `src/weapon.py:948-967`, `src/weapon.py:1253`, `src/weapon.py:1450`, `src/player.py:181-183`, `src/player.py:583-602`
- **무엇이 잘못됐나**:
  - **W-D `Pipe.followup` 잔류**: `Pipe`에는 `on_put_away()`가 없어, 파이프 차징 공격(베어 올리기 → 0.13초 뒤 내리치기)이나 2단계 강화 상승 직후 무기를 교체하면 `Pipe.followup`이 집어넣은 무기에 그대로 얼어붙는다. 한참 뒤(또는 다른 방에서) 파이프로 다시 바꾸면 `Pipe.update()`가 재개되면서 입력도 안 했는데 내리치기가 뜬금없이 발동한다.
  - **`dash_strike_queued` 교차 실행**: 파이프나 사슬로 대시 공격 예약(`p.dash_strike_queued = True`)을 건 직후 대시 중에 무기를 교체하면, `Dash.check()`(`src/player.py:181-183`)가 **새로 바꾼 무기**의 `resolve_dash_strike()`를 호출한다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 파이프 차징 공격을 발동한 직후(0.13초 이내) `Tab`/`Q`로 다른 무기로 바꾼다.
  2. 몇 초 뒤(혹은 다음 방으로 이동한 뒤) 다시 파이프로 교체하면 공격 키를 누르지 않았는데도 `_charge_smash()` 후속타가 즉시 터진다.
- **고치는 방향**:
  - `Pipe`에 `on_put_away()`를 추가해 `self.followup = None`을 정리하고, `Player.swap_weapon()`에서 `self.dash_strike_queued = False`를 초기화한다.

### 1-12. 기타 경미한 논리 어긋남 (연습장 `pending` 미만료 · `Wraith` 구출 높이 · 기존 `Bullet` 0나눗셈)
- **심각도**: 낮음
- **파일:줄**: `src/play_mode.py:245-246`, `src/gauge_orbs.py:16`, `src/stage.py:688`, `src/weapon.py:2138-2159`
- **무엇이 잘못됐나**:
  - **연습장 `gauge.tick()` 미호출 (`src/play_mode.py:245-246`)**: 연습장에서도 `gauge_orbs.attach(player)`가 켜져 `pending`에 구슬이 쌓이지만, `play_mode.update()`가 `'practice'`에서는 `player.gauge.tick(dt)`를 건너뛴다. `GaugeOrb`가 정상 도달하면 흡수되지만, 도중 구슬이 제거되는 예외 상황에서는 `_age_pending` 안전장치가 돌지 않는다. 또 `gauge_orbs._source` 전역 변수가 방/모드 전환 시 비워지지 않아 이전 방의 죽은 적 객체 참조를 계속 붙잡는다.
  - **`Stage._rescue_lost()` 복귀 높이 (`src/stage.py:688`)**: 부유 적(`enemy_kinds.FLOATS`: `drone`, `wraith`)을 구출할 때 일괄 `enemy_kinds.DRONE_RISE`(120)를 써서 `Wraith`의 원래 높이(`WRAITH_RISE = 90`)와 다르다.
  - **(기존 코드 참고) `Bullet._chain_to_next()` 0으로 나누기 (`src/weapon.py:2153`)**: 연쇄 번개/도탄(`chains > 0`) 시 두 적의 중심 좌표가 완전히 겹치면(`best_d == 0.0 < mutations.RIC_CHAIN[1]`) `(ox - ex) / best_d`에서 `ZeroDivisionError`가 발생한다.
- **어떤 상황에서 터지나(재현 순서)**:
  - `Bullet._chain_to_next`: 같은 위치에 겹쳐 스폰/몰린 적 두 마리에게 `chains >= 1` 변이 탄환이 맞으면 즉시 예외로 크래시.
- **고치는 방향**:
  - 연습장에서도 `player.gauge._age_pending(dt)`만은 돌리거나 `gauge_orbs.reset()`을 `enter_room()`/`play_mode.enter()`에서 호출한다.
  - `stage.py:688`은 `WRAITH_RISE if e.kind == 'wraith' else DRONE_RISE`로 분기하고, `weapon.py:2153`은 `if best_d > 1e-6:` 분기(0이면 `(1.0, 0.0)` 등 기본 방향)를 추가한다.

---

## 2. 성능

### 2-1. `ChainUlt.draw()` · `PipeUltPath._segment()`의 프레임당 수천 회 draw call (추정: 저사양/내장 GPU 프레임 드롭)
- **심각도**: 중간
- **파일:줄**: `src/weapon.py:4116-4268`, `src/weapon.py:4568-4592`, `src/weapon.py:5534-5573`
- **무엇이 잘못됐나**:
  - **사슬 궁극기(`ChainUlt.draw`)**: 3연사(`ULT_CHAIN_HITS=3`, 간격 0.14s) × 12가닥(`ULT_CHAIN_SPOKES=12`) + 십자 6가닥 = 최대 **42가닥의 사슬이 동시에** 그려진다. 각 가닥마다 `draw_chain()`이 4~6px 간격으로 `draw_rect_color` ~90회, `draw_hook()`이 사각형 12회+, `draw_chain_light()`가 블룸/도트 4회, `draw_light_tail()`이 16px마다 `dot_48` ~34회를 호출해 **프레임당 약 5,000~6,000회의 SDL draw call**이 발생한다.
  - **파이프 궁극기(`PipeUltPath._segment`)**: 솟구침(`surge`) 구간에서 6개 선분(각 ~500px)을 `step=4` 간격으로 돌며 `rows = (-4, 0, 4)` × 2겹 = 6회씩 `draw_clip`을 호출해 **프레임당 약 2,000회 이상**의 `draw_clip`이 발생한다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. 적이 많은 방에서 `ChainUlt`(또는 `PipeUlt`)를 발동한다.
  2. 파이썬 루프 + SDL2 Python 바인딩 호출이 한 프레임에 수천 번 몰려 저사양 노트북/내장 그래픽에서 프레임 저하가 발생할 수 있다(추정 — 실제 GPU 프로파일링은 미수행).
- **고치는 방향**:
  - `ChainUlt`에서 먼저 쏜 연사(`volley`)는 유지 시간을 줄이거나 스텝 간격을 늘리고, 사슬 고리/빛 꼬리 단위를 미리 구운 스프라이트 타일이나 더 큰 간격으로 줄인다. `PipeUltPath._segment`도 `surge` 시 `step`을 키우거나 선분당 회전/스케일 없는 미리 구운 광선 조각으로 횟수를 줄인다.

### 2-2. `sfx_mode.draw()`에서 비-v5 묶음 + v5 전용 소리 선택 시 매 프레임 디스크에서 WAV 읽기
- **심각도**: 중간
- **파일:줄**: `src/sfx_mode.py:131-147`, `src/sfx_mode.py:161-166`, `src/sfx_mode.py:180-192`, `src/sfx_mode.py:306-307`, `src/sfx_mode.py:331-332`
- **무엇이 잘못됐나**:
  - `sfx_mode.draw()`와 `_draw_mist()`가 매 프레임 `listen_label()`을 두 번 호출한다(`if listen_label(): ... listen_label()`).
  - `config.SFX_SET`이 `'v5'`가 아닌 묶음(`'v4'`·`'v3'`·`'v1'` 등)일 때 v5에만 있는 새 소리(57종, 예: `shot_rail`, `chain_swing_1` 등)에 커서를 두면 `heard_set()`의 `assets.sfx_path(name, s)`가 `None`을 반환해 `listen_order(name)`으로 빠진다.
  - `listen_order()`는 캐시 없이 `with open(p, 'rb') as f: key = f.read()`로 **WAV 파일 전체 바이트를 매 호출마다 디스크에서 읽는다**(프레임당 2회 × 60fps = 초당 120회 이상 디스크 읽기). 기본 `v5`에서도 `listen_label()`이 매 프레임 `os.path.exists`를 반복 호출한다.
- **어떤 상황에서 터지나(재현 순서)**:
  1. `config.SFX_SET`을 `'v4'`로 두고 효과음 듣기 방(`sfx_mode`)에서 `shot_rail` 같은 v5 전용 항목에 커서를 올린다.
  2. 아무 키도 누르지 않고 화면만 보고 있어도 매 프레임마다 `.wav` 파일이 디스크에서 반복 오픈·읽기된다(확인 결과 `heard_set('shot_rail')` 1회당 WAV 1회 읽기, `draw()`에서 `listen_label()` 2회 호출).
- **고치는 방향**:
  - `listen_order(name)` 결과를 모듈 캐시(예: `_order_cache[(config.SFX_SET, name)]`)에 저장하고, `draw()`에서는 `label = listen_label()`로 한 번만 계산해 재사용한다.

---

## 3. 규칙 위반 (`AGENTS.md` · `docs/pixel_rules.md`)

### 3-1. 실행 중 단색 사각형(`draw_rect_color`)으로 월드 이펙트/소품 그리기 확장
- **심각도**: 낮음
- **파일:줄**: `src/weapon.py:2336-2339` (`ShellCasing.draw`), `src/weapon.py:4116-4183` (`draw_chain`·`draw_hook`)
- **무엇이 잘못됐나**:
  - `AGENTS.md`("실행 중 사각형으로 이펙트를 그리지 않는다")와 `docs/pixel_rules.md`("단색 칸(UI 바)만 `draw_rect_image`") 규칙과 달리, 월드에 그려지는 `ShellCasing`(탄피)이 `draw_rect_color` 1개로 그려진다. 특히 W-C 변경으로 쌍권총 **매 발마다** 탄피가 튀게 되면서 노출 빈도가 크게 늘었다.
  - `draw_chain`·`draw_hook`(기존 v7 코드)도 `draw_rect_color` 기반이며, 오늘 W-B·X2·Y2에서 `ChainSwing`·`ChainUlt`(최대 42가닥)로 사용 비중이 대폭 커졌다.
- **어떤 상황에서 터지나(재현 순서)**:
  - 쌍권총 사격 시 바닥으로 튀는 탄피와 사슬 일반/궁극기 공격 시 사슬 고리가 이미지가 아닌 단색 사각형으로 그려진다.
- **고치는 방향**:
  - `ShellCasing`은 `assets/effects/`의 작은 픽셀 스프라이트(회전 프레임 몇 장)로 교체하고, 사슬 고리도 장기적으로는 2px 도트 고리 타일 이미지로 바꾸는 것이 규칙과 성능 양쪽에 유리하다.
- **참고(규칙 준수 확인)**: `src/charge.py:237-250`, `src/ui.py:322, 507-510`, `src/weapon_panel.py:616-626`의 `draw_rect_color`는 UI 게이지/조준점/탄창 바에 해당해 `pixel_rules.md`의 단색 UI 바 예외에 부합하며, 2px 격자 정렬(`// 2 * 2`)도 대체로 잘 지켜져 있다.

---

## 4. 테스트 신뢰성 (우연 · 순서 의존)

### 4-1. `try/finally` 없는 전역 설정·모듈 패치
- **심각도**: 낮음
- **파일:줄**: `tests/test_sfx_v3.py:19-21`, `tests/test_stage.py:10`, `tests/test_charge_attack.py`, `tests/test_enhance_levels.py`, `tests/test_gauntlet_v9.py`, `tests/test_gauntlet_x4.py`, `tests/test_pipe_x1.py`, `tests/test_pistol_wc.py`, `tests/test_ultimate.py`, `tests/test_y3_plunge_dash3.py`
- **무엇이 잘못됐나**:
  - 위 10개 테스트 파일이 모듈 최상단 또는 테스트 함수 안에서 `config.SFX_SET`, `config.PROCEDURAL_MAPS`, `assets.play_sound`, `drama.*`, `effects.*` 등 전역 상태를 바꾼 뒤 `try/finally`로 되돌리지 않는다.
  - 현재 `tests/run_all.py`가 파일마다 `subprocess.run`으로 프로세스를 격리해 통과하고 있지만, 같은 파일 안의 다른 테스트 함수(예: `test_charge_attack.py`, `test_y3_plunge_dash3.py`)가 순서에 의존하거나, 다른 테스트 파일이 헬퍼를 `import`할 때(예: `test_clear_reward_timing.py`가 `test_stage`를 `import`하면서 `config.PROCEDURAL_MAPS = False`가 전역 적용됨) 의도치 않은 설정으로 실행된다.
- **어떤 상황에서 터지나(재현 순서)**:
  - 테스트 함수를 알파벳 순이 아닌 다른 순서로 실행하거나, `pytest`처럼 단일 프로세스로 테스트를 묶어 실행할 경우 앞 테스트의 전역 변경이 뒤 테스트를 깨뜨린다.
- **고치는 방향**:
  - `test_sfx_room.py:46-54`처럼 `old = ...; try: ... finally: ...` 패턴으로 전역 변경을 복구한다.

### 4-2. 프로덕션 코드의 전역 `random` 및 공유 `gauge_orbs._rng` 의존
- **심각도**: 낮음
- **파일:줄**: `src/weapon.py:1985`, `src/weapon.py:4743`, `src/weapon.py:5237`, `src/weapon.py:5412`, `src/weapon.py:5420-5422`, `src/gauge_orbs.py:17`
- **무엇이 잘못됐나**:
  - `Pistols._dive_shot`, `PistolUlt._shoot`, `WallBreak`, `ChainUlt._volley`가 전역 `random.uniform()`을 직접 호출하고, `gauge_orbs._rng = random.Random(29)`는 모듈 전역 난수 생성기를 모든 테스트가 공유한다.
  - 현재 관련 테스트(`test_pistol_x3.py`, `test_chain_y2.py`, `test_gauge_orbs.py`)는 단언 폭이 넉넉해 통과하지만, 전역 `random` 시드가 고정되지 않은 상태에서 경계값 판정을 추가하면 간헐적 실패(flaky test)가 날 수 있다(추정).
- **어떤 상황에서 터지나(재현 순서)**:
  - `test_pistol_x3.py`나 `test_chain_y2.py`를 시드 없이 반복 실행할 때, 산탄 각도나 사슬 각도가 매 실행마다 달라져 경계 근처 적중 테스트가 드물게 어긋날 수 있다.
- **고치는 방향**:
  - `test_gauge_orbs.py` 등 테스트 시작 시 `gauge_orbs._rng.seed(29)`(또는 `gauge_orbs.reset()`)로 초기화하고, 난수가 개입하는 궁극기/산탄 테스트는 `random.seed(...)`를 고정한다.

---

## 5. 짧은 스타일 메모
- **`src/weapon.py` 비대화 (5,601줄)**: 4종 무기·4종 궁극기·처형·투사체·드로잉 함수가 한 파일에 모여 있어, 오늘 여러 작업(W-A~W-D, X1~X4, Y2~Y3)이 같은 파일을 동시에 손대며 합치기 어긋남(`on_put_away` 누락, `ready` 의미 불일치, `PipeUltPath._bloom` 좌표 실수)이 집중됐다. 학기 일정상 당장 쪼갤 필요는 없더라도 최소한 공통 계약(`on_put_away`, `on_room_change`, `is_busy`)만 기반 클래스(`Pipe`)에 통일해 두면 재발을 막기 쉽다.
- **`Stage.update()` 인자 비대칭**: 다른 모든 게임 객체가 `update(dt)`를 받는데 `Stage.update()`만 인자가 없어 `1 / 60` 하드코딩이 반복 유입됐다. `Stage.update(dt=1 / 60)`로 맞추면 자연스럽게 해소된다.
