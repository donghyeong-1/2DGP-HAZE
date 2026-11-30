# E2 효과음 v6 수치 (tools/review_sfx_v6.py)

재생 크기 = 가장 큰 50ms RMS(dBFS) + 묶음 배율. 앞 = 최대값의 3%를 처음 넘는 시각(ms). 밝기 = 스펙트럼 중심(Hz),
저음 = 200Hz 아래 에너지 비율. 고른 수치: 원본의 시작(ms) / 게임 길이 창에 든 에너지 비율 / 사건 수 / 목소리 주기성.
아무도 귀로 듣지 않았다.

| 이름 | 종류 | 출처 | 길이 v5→v6 | 재생 크기 v5→v6 | 앞 v6(ms) | 밝기 v5→v6 | 저음 v5→v6 | 고른 원본 (시작/남김/사건/목소리) |
|---|---|---|---|---|---|---|---|---|
| enemy_hit | material | api | 0.20→0.20 | -10.1→-10.1 | 0.16 | 461→360 | 0.37→0.86 | enemy_hit__2.wav 141.4/1.0/1/0.0; enemy_hit__3.wav 31.2/1.0/1/0.0; enemy_hit__1.wav 0.0/1.0/1/0.0 |
| hit_flesh | material | user | 0.20→0.20 | -10.1→-10.1 | 0.11 | 354→658 | 0.53→0.76 | hit_flesh__3.wav 149.9/1.0/1/0.0; hit_flesh__2.wav 217.7/1.0/1/0.0; hit_flesh__4.wav 280.6/1.0/1/0.0 |
| hit_beast | material | api | 0.22→0.22 | -10.1→-10.1 | 0.16 | 542→480 | 0.28→0.79 | hit_beast__1.wav 5.5/1.0/1/0.0; hit_beast__5.wav 31.8/1.0/1/0.0; hit_beast__7.wav 31.4/1.0/1/0.0 |
| hit_small | material | api | 0.16→0.16 | -10.1→-10.1 | 0.02 | 1827→119 | 0.00→0.83 | hit_small__7.wav 0.0/1.0/1/0.0; hit_small__5.wav 0.0/1.0/1/0.0; hit_small__2.wav 0.0/0.999/1/0.0 |
| hit_armor | material | user | 0.24→0.24 | -10.1→-10.1 | 0.18 | 449→3413 | 0.26→0.03 | hit_armor__3.wav 0.0/0.999/1/0.0; hit_armor__1.wav 6.5/0.998/1/0.0; hit_armor__4.wav 49.6/0.997/1/0.0 |
| hit_mech | material | api | 0.24→0.24 | -10.1→-10.1 | 0.07 | 459→360 | 0.08→0.26 | hit_mech__4.wav 0.0/0.931/1/0.0; hit_mech__2.wav 0.0/0.926/1/0.0; hit_mech__3.wav 0.0/0.911/1/0.0 |
| hit_armor_crystal | material | api | 0.26→0.26 | -10.1→-10.1 | 0.02 | 1268→6897 | 0.09→0.25 | hit_armor_crystal__1.wav 0.0/1.0/1/0.0 |
| hit_crystal | material | api | 0.26→0.26 | -10.1→-10.1 | 0.02 | 1809→6220 | 0.00→0.00 | hit_crystal__1.wav 0.0/0.997/1/0.0 |
| hit_ethereal | material | api | 0.28→0.28 | -10.1→-10.1 | 0.05 | 1517→1310 | 0.01→0.00 | hit_ethereal__1.wav 0.0/0.998/1/0.0 |
| hit_boss_metal | material | api | 0.32→0.32 | -10.1→-10.1 | 0.07 | 353→178 | 0.13→0.76 | hit_boss_metal__2.wav 0.0/0.992/1/0.0 |
| hit_boss_crystal | material | api | 0.32→0.32 | -10.1→-10.1 | 0.05 | 1055→425 | 0.06→0.75 | hit_boss_crystal__2.wav 0.0/1.0/1/0.0 |
| hit_organic | material | api | 0.30→0.30 | -10.1→-10.1 | 0.02 | 423→65 | 0.39→1.00 | hit_organic__5.wav 0.0/0.997/1/0.0 |
| dash | move | user | 0.22→0.22 | -13.1→-13.1 | 0.18 | 2379→607 | 0.00→0.21 | dash__4.wav 137.2/0.913/1/0.0; dash__1.wav 113.5/0.903/1/0.0; dash__3.wav 97.7/0.809/1/0.0 |
| jump | move | user | 0.16→0.16 | -18.1→-18.1 | 0.11 | 2369→483 | 0.06→0.23 | jump__4.wav 445.1/0.851/1/0.0; jump__2.wav 753.3/0.997/1/0.0; jump__1.wav 820.9/0.995/2/0.0 |
| double_jump | move | api | 0.26→0.26 | -16.1→-16.1 | 0.09 | 1637→990 | 0.02→0.00 | double_jump__1.wav 0.1/1.0/1/0.0 |
| land | move | user | 0.18→0.18 | -18.1→-18.1 | 0.18 | 754→1373 | 0.77→0.10 | land__2.wav 695.6/0.999/2/0.0; land__1.wav 775.4/1.0/2/0.0; land__3.wav 1025.1/1.0/2/0.0 |
| step | move | mixed | 0.13→0.13 | -21.1→-21.1 | 0.18 | 1537→432 | 0.32→0.11 | step__4.wav 32.5/0.999/2/0.0; step__1.wav 0.0/0.998/2/0.0; step__1.wav 0.0/0.998/2/0.0; step__3.wav 0.1/0.998/2/0.0; step__2.wav 0.1/0.996/2/0.0; step__2.wav 1.2/0.996/2/0.0 |
| hit | hurt | user | 0.30→0.30 | -6.6→-6.6 | 0.09 | 478→775 | 0.94→0.71 | hit__2.wav 37.3/1.0/1/0.0; hit__3.wav 109.8/0.999/2/0.0; hit__4.wav 55.7/0.98/1/0.0 |
| windup_slum | windup | api | 0.30→0.30 | -11.1→-11.1 | 0.16 | 570→3249 | 0.00→0.01 | windup_slum__1.wav 9.5/0.853/7/0.0 |
| windup_thrower | windup | api | 0.26→0.26 | -12.1→-12.1 | 0.09 | 1138→714 | 0.00→0.41 | windup_thrower__1.wav 0.0/1.0/1/0.0 |
| windup_hound | windup | api | 0.30→0.30 | -11.1→-11.1 | 0.14 | 665→1925 | 0.00→0.07 | windup_hound__1.wav 0.0/0.863/5/0.0 |
| windup_guard | windup | api | 0.42→0.42 | -10.1→-10.1 | 0.16 | 2063→3043 | 0.00→0.00 | windup_guard__1.wav 107.8/1.0/1/0.0 |
| windup_drone | windup | api | 0.50→0.50 | -12.1→-12.1 | 0.18 | 1445→8988 | 0.00→0.00 | windup_drone__2.wav 77.5/0.966/1/0.0 |
| windup_cart | windup | api | 0.80→0.80 | -11.1→-11.1 | 0.36 | 472→1647 | 0.39→0.11 | windup_cart__1.wav 0.0/1.0/3/0.0 |
| enemy_die | enemy | api | 0.40→0.40 | -8.1→-8.1 | 0.02 | 394→3925 | 0.73→0.14 | enemy_die__2.wav 0.0/1.0/1/0.0 |
| enemy_trap_spike | material | api | 0.26→0.26 | -11.1→-11.1 | 0.05 | 1834→2520 | 0.00→0.21 | enemy_trap_spike__1.wav 0.0/1.0/1/0.0 |
| enemy_trap_vent | material | api | 0.40→0.40 | -11.1→-11.1 | 0.05 | 5785→8133 | 0.00→0.00 | enemy_trap_vent__2.wav 0.0/0.996/1/0.0 |
| enemy_trap_laser | material | api | 0.30→0.30 | -11.1→-11.1 | 0.02 | 3297→8037 | 0.15→0.05 | enemy_trap_laser__1.wav 0.0/0.982/1/0.0 |
| pickup | reward | api | 0.30→0.30 | -12.1→-12.1 | 0.02 | 2909→11438 | 0.00→0.00 | pickup__1.wav 0.0/1.0/2/0.0 |
| absorb_1 | reward | api | 0.14→0.14 | -15.1→-15.1 | 0.02 | 1842→1338 | 0.00→0.00 | absorb_1__2.wav 0.0/0.976/1/0.0 |
| absorb_2 | reward | derived | 0.14→0.14 | -15.1→-15.1 | 0.02 | 2184→1495 | 0.00→0.00 | absorb_1 +2반음 |
| absorb_3 | reward | derived | 0.14→0.14 | -15.1→-15.1 | 0.02 | 1842→1669 | 0.00→0.00 | absorb_1 +4반음 |
| absorb_4 | reward | derived | 0.14→0.14 | -15.1→-15.1 | 0.02 | 2184→2022 | 0.00→0.00 | absorb_1 +7반음 |
| absorb_5 | reward | derived | 0.14→0.14 | -15.1→-15.1 | 0.02 | 2408→3872 | 0.00→0.00 | absorb_1 +9반음 |
| absorb_done | reward | api | 0.45→0.45 | -11.1→-11.1 | 0.05 | 2017→4619 | 0.00→0.00 | absorb_done__1.wav 0.0/1.0/1/0.14 |
| orb_absorb | reward | api | 0.20→0.20 | -21.1→-21.1 | 0.07 | 2203→10647 | 0.00→0.00 | orb_absorb__1.wav 0.0/0.998/1/0.0; orb_absorb__4.wav 0.0/0.976/1/0.0; orb_absorb__3.wav 0.0/0.97/1/0.0 |
| orb_swoop | reward | api | 0.28→0.28 | -24.1→-24.1 | 1.41 | 5153→5090 | 0.00→0.00 | orb_swoop__2.wav 113.9/0.838/1/0.0 |
| kill_streak_1 | enemy | api | 0.44→0.44 | -8.1→-8.1 | 0.02 | 552→436 | 0.58→0.00 | kill_streak_1__1.wav 0.0/1.0/1/1.0 |
| kill_streak_2 | enemy | derived | 0.48→0.48 | -8.1→-8.1 | 0.02 | 1211→473 | 0.24→0.00 | kill_streak_1 +2반음 |
| kill_streak_3 | enemy | derived | 0.52→0.52 | -7.6→-7.6 | 0.02 | 1469→519 | 0.12→0.00 | kill_streak_1 +4반음 |
| kill_streak_4 | enemy | derived | 0.56→0.56 | -7.6→-7.6 | 0.02 | 2070→544 | 0.08→0.00 | kill_streak_1 +5반음 |
| kill_streak_5 | enemy | derived | 0.60→0.60 | -7.1→-7.1 | 0.02 | 2053→604 | 0.04→0.00 | kill_streak_1 +7반음 |
| kill_streak_6 | enemy | derived | 0.64→0.64 | -7.1→-7.1 | 0.02 | 2346→674 | 0.05→0.00 | kill_streak_1 +9반음 |
| kill_last | big | api | 0.95→0.95 | -6.1→-6.1 | 0.02 | 224→97 | 0.73→0.89 | kill_last__2.wav 0.0/1.0/1/0.65 |
| enhance | gauge | api | 0.55→0.55 | -9.1→-9.1 | 0.07 | 1778→1058 | 0.01→0.25 | enhance__1.wav 0.0/0.895/1/0.0 |
| enhance_1 | gauge | api | 0.62→0.62 | -9.1→-9.1 | 0.61 | 1675→3558 | 0.02→0.08 | enhance_1__2.wav 0.1/0.974/1/0.0 |
| enhance_2 | gauge | api | 0.78→0.78 | -8.1→-8.1 | 0.09 | 2115→350 | 0.00→0.84 | enhance_2__1.wav 182.4/1.0/1/0.0 |
| enhance_3 | gauge | api | 0.92→0.92 | -7.1→-7.1 | 0.02 | 1258→1573 | 0.42→0.35 | enhance_3__2.wav 0.0/0.974/1/0.0 |
| ui_move | ui | api | 0.07→0.07 | -18.1→-18.1 | 0.11 | 622→3028 | 0.00→0.01 | ui_move__1.wav 0.1/0.995/1/0.0 |
| ui_title_move | ui | api | 0.09→0.09 | -19.1→-19.1 | 0.07 | 461→1079 | 0.00→0.00 | ui_title_move__1.wav 0.0/0.951/1/0.0 |
| ui_value | ui | api | 0.06→0.06 | -18.1→-18.1 | 0.18 | 2803→11866 | 0.00→0.01 | ui_value__2.wav 40.5/0.842/1/0.0 |
| ui_select | ui | api | 0.13→0.13 | -15.1→-15.2 | 0.16 | 1015→5699 | 0.00→0.02 | ui_select__2.wav 11.6/0.997/1/0.0 |
| ui_start | ui | api | 0.15→0.15 | -14.1→-14.1 | 0.02 | 742→1617 | 0.13→0.00 | ui_start__1.wav 0.0/0.769/3/1.0 |
| ui_back | ui | api | 0.10→0.10 | -17.1→-17.1 | 0.02 | 381→6720 | 0.01→0.02 | ui_back__1.wav 0.0/0.924/1/0.0 |
| amb_drip | amb | api | 0.50→0.50 | -21.1→-21.1 | 0.09 | 857→2386 | 0.00→0.00 | amb_drip__1.wav 0.0/1.0/1/0.0 |
| amb_steam | amb | api | 0.80→0.80 | -21.1→-21.1 | 0.05 | 5217→6967 | 0.00→0.02 | amb_steam__1.wav 0.0/1.0/1/0.0 |
| amb_wind | amb | api | 0.95→0.95 | -21.1→-21.1 | 0.18 | 644→762 | 0.05→0.01 | amb_wind__2.wav 0.7/0.998/1/0.09 |
| amb_forge | amb | api | 0.60→0.60 | -22.1→-22.1 | 0.02 | 4614→2412 | 0.52→0.11 | amb_forge__1.wav 0.0/1.0/1/0.0 |
| ark_bullet | boss | api | 0.25→0.25 | -11.1→-11.1 | 0.07 | 2058→2545 | 0.00→0.71 | ark_bullet__1.wav 0.0/0.997/1/0.0 |
| ark_teleport | boss | api | 0.49→0.49 | -8.1→-8.1 | 0.07 | 751→1512 | 0.75→0.01 | ark_teleport__1.wav 271.3/1.0/1/0.0 |
| ark_roar | boss | api | 0.90→0.90 | -6.1→-6.1 | 0.14 | 713→361 | 0.03→0.54 | ark_roar__2.wav 0.3/1.0/1/0.0 |
| ark_absorb | boss | api | 0.80→0.80 | -7.6→-7.6 | 0.02 | 179→109 | 0.86→0.89 | ark_absorb__2.wav 0.0/1.0/2/0.0 |
| ark_burst | boss | api | 0.70→0.70 | -7.1→-7.1 | 0.07 | 134→3253 | 0.95→0.19 | ark_burst__2.wav 0.0/1.0/2/0.0 |
| ark_field | boss | api | 0.80→0.80 | -9.1→-9.1 | 0.05 | 1090→214 | 0.15→0.63 | ark_field__1.wav 0.0/1.0/1/0.0 |
| warn_low | gauge | api | 0.50→0.50 | -12.1→-12.1 | 0.02 | 394→116 | 0.04→0.87 | warn_low__1.wav 0.0/1.0/1/0.11 |
| warn_high | gauge | api | 0.36→0.36 | -11.1→-11.1 | 0.14 | 2562→4148 | 0.01→0.00 | warn_high__1.wav 0.0/1.0/3/0.71 |
| zone_awake | gauge | api | 0.55→0.55 | -12.1→-12.1 | 0.18 | 853→4907 | 0.00→0.00 | zone_awake__2.wav 334.5/1.0/1/0.0 |
| heartbeat | gauge | api | 0.42→0.42 | -12.1→-12.1 | 0.02 | 47→95 | 1.00→0.99 | heartbeat__1.wav 0.0/0.997/2/0.25 |
| overload | big | user | 0.98→0.98 | -4.6→-4.6 | 0.14 | 55→547 | 0.99→0.58 | overload__4.wav 94.1/0.664/1/0.0 |
| overload_zap | gauge | api | 0.40→0.40 | -7.1→-7.1 | 0.07 | 1663→6746 | 0.19→0.01 | overload_zap__1.wav 0.0/1.0/1/0.0 |
| stun_end | gauge | api | 0.25→0.25 | -11.1→-11.1 | 0.07 | 1882→459 | 0.00→0.68 | stun_end__2.wav 0.0/0.998/1/0.0 |
| death | big | api | 0.98→0.98 | -5.6→-5.6 | 0.05 | 102→456 | 0.92→0.55 | death__1.wav 0.0/1.0/2/0.0 |
| potion | move | api | 0.45→0.45 | -11.1→-11.1 | 0.11 | 1089→1156 | 0.00→0.74 | potion__1.wav 98.4/1.0/1/0.0 |
| drone_torch | enemy | api | 0.60→0.60 | -11.1→-11.1 | 0.07 | 1261→697 | 0.03→0.12 | drone_torch__1.wav 0.0/1.0/2/0.0 |
| ult_cast | boss | api | 0.90→0.90 | -7.1→-7.1 | 0.16 | 177→728 | 0.94→0.00 | ult_cast__1.wav 5.0/1.0/1/0.73 |
| ult_final_pipe | big | api | 0.95→0.95 | -5.1→-5.1 | 0.05 | 74→154 | 0.89→0.79 | ult_final_pipe__1.wav 0.0/1.0/1/0.0 |
| ult_final_knife | big | v5 그대로 | 0.95 | -5.1 | - | 144 | 0.96 | - |
| ult_final_pistol | big | api | 0.95→0.95 | -5.1→-5.1 | 0.02 | 66→252 | 0.98→0.77 | ult_final_pistol__3.wav 0.0/1.0/1/0.0 |
| ult_final_gauntlet | big | api | 0.95→0.95 | -5.1→-5.1 | 0.09 | 132→349 | 0.97→0.84 | ult_final_gauntlet__3.wav 0.0/1.0/2/0.0 |
| ult_final_chain | big | api | 0.95→0.95 | -5.1→-5.1 | 0.16 | 173→2413 | 0.91→0.03 | ult_final_chain__2.wav 5.0/1.0/1/0.0 |
| throw | enemy | api | 0.20→0.20 | -13.1→-13.1 | 0.02 | 1796→558 | 0.00→0.30 | throw__3.wav 0.0/1.0/1/0.0; throw__1.wav 0.0/1.0/1/0.0; throw__2.wav 0.0/0.999/1/0.0 |
| throw_fade | enemy | api | 0.20→0.20 | -14.1→-14.1 | 0.02 | 944→424 | 0.01→0.68 | throw_fade__1.wav 0.0/0.986/2/0.0 |
| throw_awake | enemy | api | 0.20→0.20 | -12.1→-12.1 | 0.09 | 2378→10667 | 0.00→0.00 | throw_awake__1.wav 0.0/0.997/1/0.0 |
| throw_critical | enemy | api | 0.20→0.20 | -12.1→-12.1 | 0.07 | 2253→423 | 0.00→0.13 | throw_critical__2.wav 0.0/0.998/1/0.0 |
| throw_enhanced | enemy | api | 0.20→0.20 | -11.1→-11.1 | 0.18 | 1254→212 | 0.01→0.52 | throw_enhanced__2.wav 9.3/0.979/1/0.0 |
| swing | swing | api | 0.20→0.20 | -13.1→-13.1 | 0.18 | 1550→844 | 0.13→0.47 | swing__2.wav 34.1/1.0/1/0.0; swing__3.wav 51.5/1.0/1/0.0; swing__4.wav 36.6/1.0/1/0.0 |
| swing_1 | swing | user | 0.20→0.20 | -13.1→-13.1 | 0.73 | 1319→848 | 0.14→0.09 | swing_1__3.wav 196.5/0.723/1/0.0; swing_1__4.wav 288.4/0.647/1/0.0; swing_1__2.wav 267.3/0.597/1/0.0 |
| swing_2 | swing | api | 0.22→0.22 | -13.1→-13.1 | 0.11 | 1762→383 | 0.15→0.52 | swing_2__3.wav 54.8/0.999/1/0.0; swing_2__2.wav 74.1/0.999/1/0.0; swing_2__4.wav 86.8/0.998/1/0.0 |
| swing_3 | swing | user | 0.30→0.30 | -11.6→-11.6 | 0.18 | 634→348 | 0.57→0.51 | swing_3__2.wav 157.0/0.794/1/0.0; swing_3__1.wav 186.1/0.755/1/0.0; swing_3__3.wav 353.2/0.879/1/0.0 |
| swing_air | swing | api | 0.24→0.24 | -13.1→-13.1 | 0.02 | 1929→2058 | 0.03→0.11 | swing_air__2.wav 0.0/0.997/1/0.0; swing_air__6.wav 52.2/0.996/1/0.17; swing_air__7.wav 56.4/0.995/1/0.0 |
| swing_dash | swing | api | 0.20→0.20 | -13.1→-13.1 | 0.18 | 3094→489 | 0.02→0.24 | swing_dash__1.wav 89.2/1.0/1/0.0; swing_dash__2.wav 68.5/1.0/1/0.0; swing_dash__3.wav 94.6/1.0/1/0.0 |
| swing_plunge | swing | api | 0.30→0.30 | -11.6→-11.6 | 0.02 | 374→248 | 0.70→0.52 | swing_plunge__1.wav 0.0/0.999/1/0.0 |
| swing_fade | swing | api | 0.20→0.20 | -15.1→-15.1 | 0.05 | 567→1401 | 0.21→0.16 | swing_fade__2.wav 0.0/0.99/1/0.0; swing_fade__3.wav 22.9/0.965/1/0.0; swing_fade__4.wav 0.0/0.948/1/0.0 |
| swing_awake | swing | api | 0.24→0.24 | -13.1→-13.1 | 0.18 | 2232→2324 | 0.06→0.41 | swing_awake__1.wav 85.0/0.995/1/0.0; swing_awake__2.wav 92.7/0.994/1/0.0; swing_awake__4.wav 93.7/0.991/1/0.0 |
| swing_critical | swing | api | 0.26→0.26 | -12.1→-12.1 | 0.18 | 1541→2181 | 0.30→0.00 | swing_critical__4.wav 92.9/0.88/1/0.0; swing_critical__2.wav 66.1/0.87/1/0.0; swing_critical__3.wav 32.7/0.827/1/0.0 |
| swing_enhanced | swing | derived | 0.38→0.38 | -10.1→-10.1 | 0.07 | 785→163 | 0.35→0.90 | swing_enh1 +0반음 |
| swing_enh1 | swing | api | 0.38→0.38 | -10.1→-10.1 | 0.14 | 944→164 | 0.34→0.89 | swing_enh1__4.wav 33.9/1.0/1/0.0 |
| swing_enh2 | swing | api | 0.46→0.46 | -9.6→-9.6 | 0.16 | 1214→1842 | 0.34→0.47 | swing_enh2__2.wav 35.1/1.0/1/0.0 |
| swing_enh3 | swing | api | 0.54→0.54 | -9.1→-9.1 | 0.07 | 1128→178 | 0.35→0.80 | swing_enh3__2.wav 0.0/1.0/1/0.0 |
| accent_awake | accent | api | 0.24→0.24 | -18.1→-18.1 | 0.09 | 2525→12475 | 0.00→0.00 | accent_awake__2.wav 0.0/0.963/1/0.0 |
| accent_critical | accent | api | 0.24→0.24 | -18.1→-18.1 | 0.02 | 1091→6248 | 0.51→0.00 | accent_critical__1.wav 0.0/1.0/1/0.0 |
| impact_pipe | impact | user | 0.24→0.24 | -7.1→-7.1 | 0.16 | 132→640 | 0.79→0.76 | impact_pipe__2.wav 11.9/0.944/1/0.0; impact_pipe__4.wav 6.6/0.94/1/0.0; impact_pipe__3.wav 11.5/0.901/1/0.0 |
| impact_pipe_heavy | impact | user | 0.46→0.46 | -5.6→-5.6 | 0.14 | 271→183 | 0.57→0.72 | impact_pipe_heavy__3.wav 29.3/0.913/1/0.0 |
| impact_pipe_dash | impact | api | 0.26→0.26 | -7.1→-7.1 | 0.02 | 1022→4386 | 0.32→0.00 | impact_pipe_dash__4.wav 0.0/0.998/2/0.0; impact_pipe_dash__1.wav 0.0/0.997/1/0.0; impact_pipe_dash__2.wav 0.0/0.997/1/0.0 |
| impact_pipe_air | impact | api | 0.22→0.22 | -7.6→-7.6 | 0.02 | 279→4313 | 0.42→0.05 | impact_pipe_air__1.wav 0.0/0.976/1/0.0; impact_pipe_air__4.wav 0.0/0.989/1/0.6; impact_pipe_air__2.wav 0.0/0.953/1/0.6 |
| impact_pipe_plunge | impact | api | 0.50→0.50 | -5.6→-5.6 | 0.02 | 207→1663 | 0.45→0.05 | impact_pipe_plunge__1.wav 0.0/1.0/1/0.0 |
| impact_enh1 | impact | api | 0.55→0.55 | -6.1→-6.1 | 0.14 | 529→725 | 0.41→0.74 | impact_enh1__3.wav 0.0/1.0/1/0.0 |
| impact_enh2 | impact | api | 0.66→0.66 | -5.6→-5.6 | 0.02 | 1008→101 | 0.32→0.92 | impact_enh2__2.wav 0.0/1.0/1/0.0 |
| impact_enh3 | impact | api | 0.84→0.84 | -5.1→-5.1 | 0.11 | 823→187 | 0.61→0.95 | impact_enh3__3.wav 40.4/1.0/2/0.0 |
| impact_gauntlet | impact | user | 0.26→0.26 | -7.1→-7.1 | 0.16 | 243→1669 | 0.86→0.37 | impact_gauntlet__2.wav 138.3/0.998/1/0.0; impact_gauntlet__1.wav 135.5/0.995/1/0.25; impact_gauntlet__3.wav 8.8/0.992/1/0.0 |
| impact_knife | impact | v5 그대로 | 0.18 | -8.1 | - | 2692 | 0.23 | - |
| impact_pistol | impact | user | 0.13→0.13 | -11.1→-11.1 | 0.18 | 1085→1188 | 0.43→0.53 | impact_pistol__3.wav 100.6/0.949/1/0.0; impact_pistol__1.wav 40.9/0.937/1/0.0; impact_pistol__2.wav 52.0/0.867/2/0.0 |
| shot | shot | user | 0.17→0.17 | -11.1→-11.1 | 0.02 | 2106→1139 | 0.20→0.05 | shot__3.wav 0.0/0.9/1/0.0; shot__2.wav 0.0/0.886/1/0.0; shot__1.wav 0.0/0.826/1/0.0 |
| shot_fade | shot | api | 0.17→0.17 | -13.1→-13.1 | 0.02 | 1162→1002 | 0.16→0.11 | shot_fade__2.wav 0.0/0.93/1/0.0 |
| shot_awake | shot | api | 0.18→0.18 | -11.1→-11.1 | 0.02 | 2346→933 | 0.11→0.02 | shot_awake__1.wav 0.0/0.887/1/0.0 |
| shot_critical | shot | api | 0.18→0.18 | -10.6→-10.6 | 0.05 | 2530→1160 | 0.18→0.08 | shot_critical__2.wav 0.0/0.847/1/0.0 |
| shot_big | shot | api | 0.52→0.52 | -7.1→-7.1 | 0.02 | 295→774 | 0.85→0.41 | shot_big__2.wav 0.0/0.992/1/0.0 |
| shot_rail | shot | api | 0.62→0.62 | -6.6→-6.6 | 0.20 | 352→487 | 0.88→0.57 | shot_rail__1.wav 0.0/0.997/1/0.0 |
| ult_ki_shot | shot | api | 0.40→0.40 | -8.1→-8.1 | 0.02 | 826→1199 | 0.09→0.27 | ult_ki_shot__2.wav 0.0/0.998/1/0.0 |
| pistol_reload | mech | api | 0.30→0.30 | -14.1→-14.1 | 0.16 | 1493→2168 | 0.01→0.03 | pistol_reload__1.wav 18.6/1.0/2/0.0 |
| pistol_reload_done | mech | api | 0.22→0.22 | -12.1→-12.1 | 0.16 | 4798→5741 | 0.04→0.00 | pistol_reload_done__1.wav 97.7/1.0/1/0.0 |
| pistol_shell | mech | api | 0.16→0.16 | -24.1→-24.1 | 0.18 | 4987→10139 | 0.00→0.00 | pistol_shell__1.wav 32.8/0.974/1/0.0; pistol_shell__4.wav 0.0/0.967/1/0.0; pistol_shell__2.wav 34.8/0.961/2/0.0 |
| charge_pistol | shot | api | 0.56→0.56 | -6.6→-6.6 | 0.02 | 362→811 | 0.87→0.04 | charge_pistol__1.wav 0.0/0.996/1/0.0 |
| charge_land_pistol | shot | api | 0.42→0.42 | -8.1→-8.1 | 0.02 | 2340→1600 | 0.10→0.14 | charge_land_pistol__2.wav 0.0/0.996/2/0.0 |
| punch_1 | swing | api | 0.14→0.14 | -13.6→-13.6 | 0.20 | 1091→772 | 0.51→0.16 | punch_1__1.wav 0.0/1.0/1/0.0; punch_1__2.wav 56.0/1.0/1/0.0; punch_1__3.wav 0.0/1.0/1/0.0 |
| punch_2 | swing | api | 0.14→0.14 | -13.6→-13.6 | 0.18 | 1367→755 | 0.43→0.25 | punch_2__4.wav 101.5/1.0/1/0.0; punch_2__1.wav 0.0/0.998/1/0.0; punch_2__2.wav 91.5/0.998/1/0.0 |
| punch_3 | swing | api | 0.24→0.24 | -11.6→-11.6 | 0.16 | 651→959 | 0.66→0.46 | punch_3__1.wav 64.4/1.0/1/0.0 |
| gauntlet_rush | swing | api | 0.30→0.30 | -10.6→-10.6 | 0.07 | 1352→298 | 0.43→0.55 | gauntlet_rush__3.wav 0.0/0.999/1/0.0 |
| gauntlet_burst | impact | api | 0.40→0.40 | -8.1→-8.1 | 0.07 | 329→278 | 0.86→0.85 | gauntlet_burst__6.wav 0.0/0.999/1/0.0; gauntlet_burst__7.wav 0.6/0.999/1/0.0; gauntlet_burst__1.wav 0.0/0.985/1/0.0 |
| gauntlet_wall | impact | api | 0.28→0.28 | -9.1→-9.1 | 0.02 | 231→348 | 0.79→0.68 | gauntlet_wall__2.wav 0.0/0.999/2/0.0 |
| charge_pipe | swing | api | 0.34→0.34 | -10.1→-10.1 | 0.02 | 717→2612 | 0.39→0.13 | charge_pipe__1.wav 0.0/0.999/1/0.0 |
| charge_pipe_smash | impact | api | 0.62→0.62 | -5.1→-5.2 | 0.02 | 168→5217 | 0.76→0.00 | charge_pipe_smash__2.wav 0.0/1.0/2/0.0 |
| pipe_enh2_blur | accent | api | 0.40→0.40 | -12.1→-12.1 | 0.02 | 1518→5787 | 0.00→0.00 | pipe_enh2_blur__2.wav 0.0/0.999/1/0.0 |
| charge_start | charge | api | 0.55→0.55 | -18.1→-18.1 | 0.16 | 351→656 | 0.67→0.24 | charge_start__1.wav 229.5/0.989/2/0.0 |
| charge_full | charge | api | 0.34→0.34 | -12.1→-12.1 | 0.02 | 1907→3295 | 0.00→0.00 | charge_full__1.wav 0.0/1.0/1/0.67 |
| charge_dive | swing | api | 0.32→0.32 | -10.6→-10.6 | 0.02 | 247→340 | 0.88→0.58 | charge_dive__1.wav 0.0/0.998/1/0.0 |
| charge_land | impact | api | 0.56→0.56 | -5.6→-5.6 | 0.02 | 209→339 | 0.92→0.88 | charge_land__2.wav 0.0/1.0/1/0.0 |
| charge_gauntlet | swing | api | 0.42→0.42 | -9.6→-9.6 | 0.02 | 1460→5558 | 0.27→0.05 | charge_gauntlet__2.wav 0.0/1.0/1/0.0 |
| charge_chain | chain | api | 0.50→0.50 | -9.1→-9.1 | 0.14 | 2333→7656 | 0.00→0.00 | charge_chain__1.wav 177.0/1.0/1/0.0 |
| charge_land_chain | chain | api | 0.40→0.40 | -10.1→-10.1 | 0.02 | 2680→9439 | 0.00→0.02 | charge_land_chain__2.wav 0.0/0.999/1/0.0 |
| chain_swing_1 | chain | api | 0.26→0.26 | -13.1→-13.1 | 0.18 | 3287→9232 | 0.00→0.00 | chain_swing_1__2.wav 88.8/1.0/1/0.0; chain_swing_1__3.wav 79.0/1.0/1/0.0; chain_swing_1__4.wav 30.0/0.999/1/0.0 |
| chain_swing_2 | chain | api | 0.26→0.26 | -13.1→-13.1 | 0.05 | 3377→10110 | 0.00→0.00 | chain_swing_2__4.wav 0.0/0.999/1/0.0; chain_swing_2__1.wav 74.1/0.999/1/0.0; chain_swing_2__3.wav 1.0/0.997/1/0.0 |
| chain_swing_3 | chain | api | 0.44→0.44 | -11.6→-11.6 | 0.18 | 1175→4871 | 0.52→0.02 | chain_swing_3__2.wav 53.1/0.999/2/0.0 |
| chain_swing_air | chain | api | 0.28→0.28 | -13.1→-13.1 | 0.18 | 2991→7965 | 0.00→0.04 | chain_swing_air__2.wav 75.9/1.0/1/0.0 |
| chain_sweep | chain | api | 0.30→0.30 | -11.6→-11.6 | 0.16 | 3019→11752 | 0.00→0.00 | chain_sweep__1.wav 0.0/0.905/1/0.0 |
| chain_reel | chain | api | 0.40→0.40 | -8.6→-8.6 | 0.18 | 2644→5285 | 0.02→0.00 | chain_reel__2.wav 0.2/0.872/4/0.0 |
| chain_throw | chain | api | 0.30→0.30 | -11.1→-11.1 | 0.16 | 5371→8366 | 0.00→0.00 | chain_throw__2.wav 58.8/1.0/2/0.0 |
| chain_throw_fade | chain | api | 0.30→0.30 | -13.1→-13.1 | 0.09 | 1514→11121 | 0.01→0.00 | chain_throw_fade__1.wav 0.0/0.996/1/0.0 |
| chain_throw_awake | chain | api | 0.30→0.30 | -11.1→-11.1 | 0.16 | 6208→10522 | 0.00→0.00 | chain_throw_awake__1.wav 35.1/0.999/1/0.0 |
| chain_throw_critical | chain | api | 0.30→0.30 | -10.6→-10.6 | 0.11 | 4898→9716 | 0.00→0.00 | chain_throw_critical__1.wav 0.0/0.999/1/0.0 |
| chain_throw_enhanced | chain | api | 0.34→0.34 | -10.1→-10.1 | 0.18 | 3012→14606 | 0.39→0.00 | chain_throw_enhanced__1.wav 76.6/0.922/2/0.0 |
| chain_latch | chain | api | 0.22→0.22 | -9.1→-9.1 | 0.18 | 826→9368 | 0.00→0.00 | chain_latch__1.wav 0.0/0.972/2/0.0 |
| chain_latch_heavy | chain | api | 0.32→0.32 | -7.6→-7.6 | 0.02 | 416→1339 | 0.41→0.58 | chain_latch_heavy__2.wav 0.0/0.999/1/0.0 |
| chain_clash | chain | api | 0.36→0.36 | -7.1→-7.1 | 0.05 | 343→961 | 0.60→0.01 | chain_clash__2.wav 0.0/0.999/1/0.0 |
| ult_gauntlet_gather | gauge | api | 0.56→0.56 | -8.1→-8.1 | 1.72 | 843→721 | 0.08→0.54 | ult_gauntlet_gather__1.wav 55.8/0.835/1/0.0 |
| ult_gauntlet_rush | swing | api | 0.40→0.40 | -8.1→-8.1 | 0.02 | 1514→1070 | 0.39→0.77 | ult_gauntlet_rush__2.wav 0.0/0.992/1/0.0 |
| ult_gauntlet_punch | impact | api | 0.60→0.60 | -5.1→-5.1 | 0.02 | 128→358 | 0.94→0.90 | ult_gauntlet_punch__1.wav 0.0/1.0/1/0.0 |
| ult_gauntlet_crash | impact | api | 0.32→0.32 | -7.1→-7.1 | 0.02 | 149→435 | 0.85→0.90 | ult_gauntlet_crash__2.wav 0.0/1.0/1/0.0; ult_gauntlet_crash__4.wav 0.0/1.0/1/0.0; ult_gauntlet_crash__7.wav 0.0/1.0/1/0.0 |
| ult_gauntlet_wall | impact | api | 0.62→0.62 | -5.6→-5.6 | 0.02 | 203→253 | 0.81→0.82 | ult_gauntlet_wall__1.wav 0.0/1.0/1/0.0 |
| ult_chain_release | boss | api | 0.60→0.60 | -6.1→-6.1 | 0.02 | 384→2756 | 0.87→0.20 | ult_chain_release__2.wav 0.0/0.984/1/0.0 |
| ult_chain_volley | boss | api | 0.30→0.30 | -8.1→-8.1 | 0.18 | 1604→7903 | 0.00→0.00 | ult_chain_volley__2.wav 52.8/0.998/1/0.0 |
| ult_chain_pull | boss | api | 0.44→0.44 | -6.6→-6.6 | 0.11 | 2566→8066 | 0.06→0.00 | ult_chain_pull__1.wav 75.8/1.0/1/0.0 |
| ult_hit | boss | api | 0.40→0.40 | -7.6→-7.6 | 0.02 | 345→377 | 0.88→0.87 | ult_hit__4.wav 0.0/1.0/1/0.0 |
| chain_crack | chain | api | 0.12→0.12 | -10.2→-10.1 | 0.14 | 2423→9329 | 0.00→0.04 | chain_crack__2.wav 51.0/0.996/1/0.0; chain_crack__4.wav 70.8/0.989/1/0.0; chain_crack__3.wav 12.0/0.987/1/0.0 |
| chain_crack_ground | chain | api | 0.30→0.30 | -9.1→-9.1 | 0.09 | 1092→9718 | 0.62→0.00 | chain_crack_ground__1.wav 0.0/1.0/1/0.0 |
| chain_cinch | chain | api | 0.34→0.34 | -8.1→-8.1 | 0.05 | 533→11868 | 0.40→0.02 | chain_cinch__2.wav 0.0/0.999/2/0.0 |
| chain_serpent | chain | api | 0.62→0.62 | -9.1→-9.1 | 0.16 | 2124→10562 | 0.09→0.00 | chain_serpent__1.wav 0.0/1.0/2/0.0 |
| chain_bite | chain | api | 0.24→0.24 | -8.1→-8.3 | 0.07 | 1472→7241 | 0.26→0.12 | chain_bite__2.wav 52.2/0.848/2/0.0 |
| chain_squeeze | chain | api | 0.40→0.40 | -7.6→-7.6 | 0.05 | 610→10657 | 0.28→0.00 | chain_squeeze__2.wav 0.0/0.996/2/0.0 |
| chain_spread | chain | api | 0.46→0.46 | -9.1→-9.1 | 0.18 | 4700→11278 | 0.00→0.00 | chain_spread__2.wav 31.2/0.998/3/0.0 |
| chain_reel_in | chain | api | 0.36→0.36 | -8.1→-8.1 | 0.05 | 3397→10332 | 0.00→0.00 | chain_reel_in__1.wav 0.0/0.861/5/0.0 |
| chain_quake | chain | api | 0.60→0.60 | -7.1→-7.1 | 0.07 | 1236→10633 | 0.53→0.00 | chain_quake__1.wav 0.0/1.0/1/0.0 |
| exec_start | accent | api | 0.30→0.30 | -11.1→-11.1 | 0.05 | 4112→3027 | 0.00→0.00 | exec_start__1.wav 250.4/1.0/1/0.0 |
| exec_chain_wrap | chain | api | 0.30→0.30 | -10.1→-10.1 | 0.11 | 3189→11884 | 0.00→0.01 | exec_chain_wrap__1.wav 117.1/1.0/2/0.0 |
| exec_chain_cinch | chain | api | 0.46→0.46 | -6.6→-6.6 | 0.11 | 573→12566 | 0.14→0.00 | exec_chain_cinch__1.wav 0.0/0.803/2/0.0 |
| exec_pipe_clang | impact | api | 0.56→0.56 | -5.1→-5.1 | 0.02 | 1026→449 | 0.08→0.16 | exec_pipe_clang__2.wav 0.0/0.999/1/0.73 |
| exec_pistol_seeds | shot | api | 0.30→0.30 | -11.1→-11.1 | 0.16 | 2258→2713 | 0.01→0.30 | exec_pistol_seeds__1.wav 0.0/0.997/1/0.0 |
| exec_pistol_pop | impact | api | 0.70→0.70 | -5.6→-5.6 | 0.02 | 219→11367 | 0.91→0.00 | exec_pistol_pop__1.wav 0.0/1.0/3/0.0 |
| exec_gauntlet_pulse | gauge | api | 0.30→0.30 | -10.1→-10.1 | 0.07 | 300→120 | 0.91→0.86 | exec_gauntlet_pulse__2.wav 0.0/0.997/1/0.0 |
| exec_gauntlet_uppercut | impact | api | 0.66→0.66 | -5.1→-5.1 | 0.05 | 1127→452 | 0.45→0.85 | exec_gauntlet_uppercut__4.wav 0.0/1.0/1/0.0 |
| mark_1 | accent | api | 0.26→0.26 | -16.1→-16.1 | 0.07 | 1669→1913 | 0.00→0.25 | mark_1__2.wav 0.1/0.548/1/0.0 |
| mark_2 | accent | derived | 0.26→0.26 | -15.1→-15.1 | 0.05 | 2134→2224 | 0.00→0.01 | mark_1 +3반음 |
| mark_3 | accent | api | 0.34→0.34 | -13.1→-13.1 | 0.02 | 2525→1632 | 0.16→0.00 | mark_3__2.wav 0.0/1.0/1/1.0 |
| charge_land_pipe | impact | api | 0.55→0.55 | -8.1→-8.3 | 0.02 | 2051→3045 | 0.15→0.04 | charge_land_pipe__1.wav 0.0/1.0/3/0.0 |
| pipe_ult_blink | boss | api | 0.30→0.30 | -8.6→-8.6 | 0.20 | 1668→1952 | 0.69→0.02 | pipe_ult_blink__3.wav 0.0/1.0/1/0.0; pipe_ult_blink__2.wav 0.0/1.0/1/0.0; pipe_ult_blink__1.wav 0.0/0.998/1/0.0 |
| pipe_ult_surge | boss | api | 0.50→0.50 | -9.1→-9.1 | 0.09 | 3871→9512 | 0.00→0.00 | pipe_ult_surge__1.wav 0.0/0.994/1/0.0 |
| pistol_dive_volley | shot | api | 0.26→0.26 | -9.1→-9.1 | 0.05 | 2438→1414 | 0.06→0.11 | pistol_dive_volley__1.wav 0.0/0.722/1/0.0 |
| pistol_dive_shot | shot | api | 0.12→0.12 | -14.1→-14.1 | 0.02 | 2183→963 | 0.11→0.08 | pistol_dive_shot__3.wav 0.0/0.866/1/0.0; pistol_dive_shot__4.wav 0.0/0.825/1/0.0; pistol_dive_shot__1.wav 0.0/0.78/1/0.0 |
| ult_ki_sight | gauge | api | 0.34→0.34 | -14.1→-14.1 | 0.16 | 1259→2947 | 0.00→0.00 | ult_ki_sight__2.wav 0.0/1.0/1/0.67 |
| ult_ki_seed | impact | api | 0.18→0.18 | -10.1→-10.1 | 0.02 | 629→2202 | 0.16→0.35 | ult_ki_seed__4.wav 0.0/0.997/1/0.0; ult_ki_seed__3.wav 0.0/0.989/1/0.0; ult_ki_seed__2.wav 0.0/0.967/1/0.0 |
| ult_ki_gather | gauge | api | 0.30→0.30 | -8.6→-8.6 | 0.16 | 745→834 | 0.00→0.19 | ult_ki_gather__1.wav 75.3/0.998/1/0.0 |
| ult_ki_lance | shot | api | 0.92→0.92 | -5.6→-5.6 | 0.02 | 780→789 | 0.93→0.40 | ult_ki_lance__2.wav 0.0/1.0/1/0.0 |
| ult_ki_burst | impact | api | 0.36→0.36 | -7.1→-7.1 | 0.02 | 319→730 | 0.87→0.62 | ult_ki_burst__6.wav 0.0/0.998/1/0.0; ult_ki_burst__7.wav 0.0/0.996/2/0.0; ult_ki_burst__5.wav 0.0/0.995/1/0.0 |
| charge_land_gauntlet | impact | api | 0.66→0.66 | -5.1→-5.1 | 0.07 | 397→662 | 0.68→0.64 | charge_land_gauntlet__5.wav 0.0/1.0/1/0.0 |
| ult_gauntlet_pulse_1 | gauge | api | 0.22→0.22 | -11.1→-11.1 | 0.02 | 152→65 | 0.92→1.00 | ult_gauntlet_pulse_1__3.wav 0.0/0.996/1/0.0 |
| ult_gauntlet_pulse_2 | gauge | derived | 0.24→0.24 | -9.6→-9.6 | 0.02 | 149→73 | 0.90→1.00 | ult_gauntlet_pulse_1 +2반음 |
| ult_gauntlet_pulse_3 | gauge | api | 0.42→0.42 | -7.6→-7.6 | 0.02 | 151→58 | 0.92→0.99 | ult_gauntlet_pulse_3__5.wav 0.0/0.996/2/0.0 |
| ult_gauntlet_combo_2 | accent | api | 0.30→0.30 | -14.1→-14.1 | 0.02 | 1409→1528 | 0.00→0.00 | ult_gauntlet_combo_2__1.wav 0.0/0.997/1/1.0 |
| ult_gauntlet_combo_3 | accent | derived | 0.30→0.30 | -13.6→-13.6 | 0.02 | 1857→1787 | 0.00→0.00 | ult_gauntlet_combo_2 +3반음 |
| ult_gauntlet_combo_4 | accent | derived | 0.30→0.30 | -13.1→-13.1 | 0.02 | 1857→1975 | 0.00→0.00 | ult_gauntlet_combo_2 +5반음 |
| ult_gauntlet_combo_5 | accent | derived | 0.30→0.30 | -12.6→-12.6 | 0.02 | 2427→2174 | 0.00→0.00 | ult_gauntlet_combo_2 +7반음 |
| ult_gauntlet_collapse | impact | api | 0.70→0.70 | -5.6→-5.6 | 0.02 | 230→806 | 0.89→0.35 | ult_gauntlet_collapse__1.wav 0.0/1.0/3/0.0 |
| ult_chain_unbind | chain | api | 0.26→0.26 | -10.1→-10.1 | 1.81 | 1757→11711 | 0.00→0.00 | ult_chain_unbind__1.wav 0.0/0.807/1/0.0 |
| ult_chain_gather | boss | api | 0.56→0.56 | -6.1→-6.1 | 0.18 | 496→11516 | 0.50→0.00 | ult_chain_gather__2.wav 311.8/1.0/1/0.0 |
