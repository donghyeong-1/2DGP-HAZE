// @ts-check
// 《헤이즈》 PC1: 구역 1 슬럼의 전투방 하나를 방 템플릿 격자(room.json, tools/bake_room.py setup)에서 직접 굽는다.
// 같은 장면을 ?part= 로 나눠 찍는다 (tools/bake_room.py가 합친다):
//   all       합친 것 (보기·검사용)            room      방 그림 (알파는 depth로)
//   plankmask 얇은 발판만 (depth = 발판 자리)  plug      문 칸을 벽으로 막은 방 (이어진 방이 없는 문에 잘라 쓴다)
//   probe     빛 지도 탐침 (빈 칸 = 캐릭터 깊이의 회색 판, lightstops 보기로 읽는다)
//   far       원경 960x540 (화면 고정)          mid       중경 1440x540 (가로로 이어 붙는다, 알파는 depth로)
// 계획은 DECISIONS.md. 격자 한 칸 = 그림 30px (게임 60px = 도트 2px). 충돌은 게임의 격자를 그대로 쓰므로 벽·발판·문 자리는
// 칸에 픽셀 단위로 맞춘다: 벽 칸은 꽉 채우고, 얇은 발판의 윗면은 칸의 윗줄이다. 단단한 것은 모두 돌(벽), 밟고 내려설 수 있는
// 얇은 발판은 모두 나무 + 쇠 (재질로 벽과 발판을 가른다).
import ROOM from './room.json' with { type: 'json' };
import {
  createApp, setFrame, withUrlEnv, bakeScene, layerStack, buildPalette, paletteBudget, registerPalette, hexToLinear, rampFrom,
  mixRamps, litRamp, paintSurface, shapeRect, shapeFn, shapeEdge, shapeOp, shapeEllipse, formFlat, formBevel, formPlane, formRound, formRidged,
  patternOf, patternSum, OCC_CAST, Z, bakeOcclusion, hash2, valueNoise, mergeEnv, keyLight,
} from './engine/pixelcore.js';

const Q = new URLSearchParams(globalThis.location?.search ?? '');
const PART = Q.get('part') || 'all';
const PLUG = PART === 'plug';
const C = ROOM.cell;
const [RW, RH] = ROOM.size;
const W = PART === 'far' ? 960 : PART === 'mid' ? 1440 : RW;
const H = RH;
setFrame(W, H);
const ROWS = /** @type {string[]} */ (ROOM.rows);
const NR = ROWS.length, NC = ROWS[0].length;
const DOORS = 'LRUD';
const at = (/** @type {number} */ c, /** @type {number} */ r) => {
  if (c < 0 || c >= NC || r < 0 || r >= NR) return '#';
  const ch = ROWS[r][c];
  return PLUG && DOORS.includes(ch) ? '#' : ch;
};
const isSolid = (/** @type {number} */ c, /** @type {number} */ r) => at(c, r) === '#';

// ---------------------------------------------------------------- 색 (어두움 -> 밝음). 방은 캐릭터(간수 #4d657a 계열)보다 채도·명도를 낮춘다
const STONE = rampFrom([0x0a0d14, 0x1b2130, 0x2f384b, 0x465166, 0x626d82, 0x7d879a], 10);   // 낡은 석조: 푸른 회색 (HUD 남색과 같은 쪽)
const BRICK = rampFrom([0x0e0b0c, 0x261c1d, 0x3f2e2c, 0x58403a, 0x6f564b], 8);              // 덧댄 벽돌: 바랜 적갈색 (드물게)
const IRON = rampFrom([0x0d0c0c, 0x231d1b, 0x3b302a, 0x564236, 0x725846], 8);               // 녹슨 쇠 (띠·죔쇠·문틀)
const STEEL = rampFrom([0x080a0e, 0x171c24, 0x2a313c, 0x434c59, 0x66707d, 0x8c95a1], 9);   // 강철 관·보·쇠줄
const WOOD = rampFrom([0x0f0b08, 0x281e16, 0x433326, 0x5f4a35, 0x7d6448, 0x9a805d], 9);    // 판자 (발판: 벽보다 따뜻하고 밝다)
const LAMP = rampFrom([0x6a3410, 0xc46d1c, 0xf5a845, 0xffe2a0], 5);                         // 전구 몸 (빛을 낸다)
const SKY = rampFrom([0x05070e, 0x0b1324, 0x16233d, 0x24375a, 0x395078, 0x546c92], 8);                // 밤하늘
const FAR = rampFrom([0x04070e, 0x080d18, 0x0f1626, 0x18223a, 0x24314d], 7);                // 먼 판자촌
const MID = rampFrom([0x05070c, 0x0b0f18, 0x131925, 0x1c2433, 0x283143, 0x353f53], 8);   // 방 벽보다 한참 어둡게 (단단한 벽과 배경을 가른다)                // 감옥 안쪽 벽 (방 벽보다 어둡고 흐리다)
const CLOTH = rampFrom([0x14111a, 0x33283a, 0x4d3c50, 0x6a5468, 0x87707f], 6);                        // 빨랫줄 천 (바랜 보라)
const WIN = rampFrom([0x5a3010, 0xb8661c, 0xe9a04a], 3);                                     // 먼 창 불빛
const MOON = rampFrom([0x9aa7c2, 0xc9d3e6, 0xeef2fa], 3);                                    // 달

// 빛 (선형 rgb): 등불은 따뜻한 텅스텐, 달빛은 차가운 청백, 문에서 새는 빛은 청록 섞인 찬빛 (헤이즈 HUD 청록 쪽)
const LAMP_C = hexToLinear(0xffb766), MOON_C = hexToLinear(0x9db4e6), DOOR_C = hexToLinear(0x7fd8e0);

const stack = layerStack({ planes: 2, sky: true, haze: { color: 0x1c2a45, from: 0.2, to: 0.38 } });
const L_MID = stack.planes[0], L_FAR = stack.planes[1];

// ---------------------------------------------------------------- 격자에서 덩어리 찾기
/** 연결된 벽 칸 덩어리: 방 가장자리에 붙은 것은 건물(석조), 떠 있는 것은 매달린 돌덩이 */
function components() {
  const seen = new Set(), out = [];
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isSolid(c, r) || seen.has(r * NC + c)) continue;
    const cells = [], q = [[c, r]]; seen.add(r * NC + c);
    while (q.length) {
      const [x, y] = /** @type {number[]} */ (q.pop()); cells.push([x, y]);
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nx = x + dx, ny = y + dy;
        if (nx < 0 || ny < 0 || nx >= NC || ny >= NR || !isSolid(nx, ny) || seen.has(ny * NC + nx)) continue;
        seen.add(ny * NC + nx); q.push([nx, ny]);
      }
    }
    const xs = cells.map((p) => p[0]), ys = cells.map((p) => p[1]);
    const c0 = Math.min(...xs), c1 = Math.max(...xs), r0 = Math.min(...ys), r1 = Math.max(...ys);
    out.push({ cells, c0, c1, r0, r1, edge: c0 === 0 || r0 === 0 || c1 === NC - 1 || r1 === NR - 1 });
  }
  return out;
}
/** 얇은 발판 줄: [줄, 시작 칸, 끝 칸] */
function planks() {
  const out = [];
  for (let r = 0; r < NR; r++) {
    let c = 0;
    while (c < NC) {
      if (at(c, r) !== '=') { c++; continue; }
      let e = c; while (at(e + 1, r) === '=') e++;
      out.push({ r, c0: c, c1: e }); c = e + 1;
    }
  }
  return out;
}
const COMPS = components(), PLANKS = planks();
const cellMask = (/** @type {(c: number, r: number) => boolean} */ fn) => shapeFn(0, 0, RW, RH, (x, y) => (fn(Math.floor(x / C), Math.floor(y / C)) ? 1 : 0));
const solidAbove = (/** @type {number} */ c, /** @type {number} */ r) => { let k = r - 1; while (k >= 0 && !isSolid(c, k) && at(c, k) !== '=') k--; return k; };
const doorCells = (/** @type {string} */ d) => { const out = []; for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) if (ROWS[r][c] === d) out.push([c, r]); return out; };
const scaffoldFoot = (/** @type {any} */ p) => { for (let k = p.r + 1; k < Math.min(NR, p.r + 4); k++) if (isSolid(p.c0 + 1, k)) return k; return -1; };

// ---------------------------------------------------------------- 방(놀이 판) 그리기
const zS = Z.SURFACE;
/** 석조 덩어리 한 판: 쌓은 돌(단 7px), 모서리는 둥글게 닳고, 구조를 따라 벽돌로 메운 자리 */
function masonry(/** @type {any} */ L, /** @type {any} */ shape, /** @type {number} */ seed, /** @type {number} */ z) {
  paintSurface(L, shape, formBevel(shape, { width: 3, profile: 'round' }),
    { ramp: STONE, body: 5, pattern: patternSum(patternOf('courses', { cell: 7, jitter: 0.35, tall: 0.15, seed }), patternOf('grain', { align: 'rows', seed: seed + 1 })),
      wear: { amount: 0.3 }, vary: 0.3, occ: 255, seed: seed + 2 }, { z });
}

/** @param {any} L PixelBuf @param {boolean} planksOnly */
function paintRoom(L, planksOnly) {
  if (planksOnly) { for (const p of PLANKS) plankRun(L, p); return; }
  // (1) 건물 석조: 방 가장자리에 붙은 덩어리 (천장·옆벽·바닥)
  const shell = COMPS.filter((k) => k.edge);
  const inShell = new Set(shell.flatMap((k) => k.cells.map(([c, r]) => r * NC + c)));
  const shellShape = cellMask((c, r) => inShell.has(r * NC + c));
  const floorTop = Math.min(...shell.filter((k) => k.r1 === NR - 1).map((k) => k.r0)) * C;   // 바닥 윗면 (그림 px)
  masonry(L, shellShape, 3, zS);
  // 무너진 석조를 벽돌로 메운 자리: 옆벽 몸통에서 단 단위로 (구조를 따른다)
  const patch = shapeFn(0, 0, RW, RH, (x, y) => {
    const c = Math.floor(x / C), r = Math.floor(y / C);
    if (!inShell.has(r * NC + c) || y < C + 8 || y >= floorTop - 4) return 0;
    const course = Math.floor(y / 7), n = valueNoise(x / 22, course / 3, 7);
    return n > 0.7 ? 1 : 0;
  });
  paintSurface(L, patch, formBevel(patch, { width: 1, profile: 'chamfer' }),
    { ramp: BRICK, body: 3, pattern: patternOf('courses', { cell: 4, jitter: 0.2, seed: 9 }), wear: 0.3, occ: 255, seed: 12 }, { z: zS - 0.004 });
  // 바닥 윗면: 닳은 판석 (밟는 면은 위를 본다), 바로 아래 줄눈 그늘
  const floorCap = shapeFn(0, 0, RW, RH, (x, y) => (y >= floorTop && y < floorTop + 5 && isSolid(Math.floor(x / C), Math.floor(y / C)) ? 1 : 0));
  paintSurface(L, floorCap, formPlane({ origin: [0, floorTop], pitch: 64 }),
    { ramp: STONE, body: 6, pattern: patternOf('boards', { along: 'u', cell: 5, jitter: 0.5, seed: 5 }), wear: 0.25, occ: 255, seed: 13 }, { z: zS - 0.008 });
  // 바닥 앞 가장자리의 배수 홈 뚜껑 몇 개 (쇠 격자)
  for (let gx = 3 * C + 7; gx < RW - 3 * C; gx += 7 * C + 11) {
    if (hash2(gx, 5, 3) < 0.35) continue;
    L.brush({ z: zS - 0.012, occ: 255 });
    L.rect(gx, floorTop + 1, 14, 3, STEEL[2]);
    for (let i = 1; i < 14; i += 3) L.vline(gx + i, floorTop + 1, floorTop + 3, STEEL[0]);
  }
  // 천장 아랫면: 쇠 관 한 줄(죔쇠로 천장에 붙는다)과 관 이음매, 밸브 하나
  const ceil = shell.find((k) => k.r0 === 0 && k.c1 - k.c0 >= NC - 2);
  if (ceil) pipeRun(L, C, RW - C, C + 1);
  // 옆벽 안쪽: 물 빠지는 세로 관 (왼벽), 문 상인방까지
  // 문 둘레: 문 칸 위에 돌 상인방, 방 안쪽에 쇠 문틀 기둥, 문 밑 문지방
  if (!PLUG) for (const d of ['L', 'R']) {
    const cells = doorCells(d);
    if (!cells.length) continue;
    const c = cells[0][0], r0 = Math.min(...cells.map((p) => p[1])), r1 = Math.max(...cells.map((p) => p[1]));
    const inner = d === 'L' ? C : c * C;                 // 문 칸과 방 안 사이 경계 x
    const lx = d === 'L' ? 0 : c * C - 8, lw = C + 8;
    const lintel = shapeRect(lx, r0 * C - 8, lw, 8);
    paintSurface(L, lintel, formBevel(lintel, { width: 2, profile: 'chamfer' }),
      { ramp: STONE, body: 5, pattern: patternOf('grain', { seed: 31 }), wear: 0.4, occ: 255, seed: 32 }, { z: zS - 0.012 });
    L.brush({ z: zS - 0.016, occ: 255 });
    L.rect(lx + (d === 'L' ? lw - 12 : 4), r0 * C - 6, 8, 2, IRON[4]);                     // 상인방 쇠 쐐기
    const jx = d === 'L' ? inner - 4 : inner;
    const jamb = shapeRect(jx, r0 * C, 4, (r1 - r0 + 1) * C);
    paintSurface(L, jamb, formRound({ of: 'cylinder', box: [jx, r0 * C, 4, (r1 - r0 + 1) * C] }),
      { ramp: IRON, body: 3, wear: 0.5, occ: 255, seed: 33 }, { z: zS - 0.012 });
    L.brush({ z: zS - 0.016, occ: 255 });
    for (let y = r0 * C + 6; y < (r1 + 1) * C - 4; y += 14) L.rect(jx, y, 4, 2, IRON[5]);  // 문틀 경첩 자리
  }
  // 왼벽 안쪽 세로 배수관: 천장 관에서 내려와 문 상인방 위에서 꺾인다
  {
    const lc = doorCells('L'), top = C + 7, bot = lc.length ? Math.min(...lc.map((p) => p[1])) * C - 10 : floorTop - 2;
    const px = C + 1, pw = 5;
    paintSurface(L, shapeRect(px, top, pw, bot - top), formRound({ of: 'cylinder', box: [px, top, pw, bot - top] }),
      { ramp: STEEL, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: 81 }), wear: 0.4, occ: 0, seed: 82 }, { z: Z.PROP });
    L.brush({ z: Z.PROP - 0.004, occ: 0 });
    for (let y = top + 30; y < bot - 6; y += 46) { L.rect(px - 1, y, pw + 2, 3, IRON[4]); L.put(px - 1, y + 1, IRON[2]); }
    L.rect(px - 1, bot - 3, pw + 4, 3, STEEL[3]);                                         // 관 끝 (물이 떨어지는 입)
  }
  // (2) 떠 있는 돌덩이: 같은 석조에 쇠띠를 두르고 위로 쇠줄을 매단다
  for (const k of COMPS.filter((k) => !k.edge)) hangingBlock(L, k);
  // (3) 쇠줄·막대처럼 남는 것 (발판이 무너져도 남는다): 통로를 매단 막대
  for (const p of PLANKS) if (!(scaffoldFoot(p) > 0 && (p.c1 - p.c0 + 1) <= 6)) hangers(L, p);
  // (4) 얇은 발판
  for (const p of PLANKS) plankRun(L, p);
  // (5) 등: 게임이 이 방에 놓는 전구 자리(room.json lamps) 그대로. 전선 + 갓 + 빛나는 전구
  for (const lm of ROOM.lamps) lamp(L, lm.x, lm.top, lm.bottom);
  bakeOcclusion(L, { reach: 4, contact: 0.8, crevice: 0.6 });
}

/** 천장 아랫면에 죔쇠로 붙은 쇠 관: 이음매 띠, 녹물 자국, 밸브 바퀴 하나 */
function pipeRun(/** @type {any} */ L, /** @type {number} */ x0, /** @type {number} */ x1, /** @type {number} */ y) {
  const ph = 6;
  paintSurface(L, shapeRect(x0, y, x1 - x0, ph), formRound({ of: 'cylinderX', box: [x0, y, x1 - x0, ph] }),
    { ramp: STEEL, body: 3, pattern: patternOf('streaks', { along: 'u', amount: 0.25, seed: 71 }), wear: { amount: 0.45 }, occ: 0, seed: 72 }, { z: Z.PROP });
  L.brush({ z: Z.PROP - 0.004, occ: 0 });
  let i = 0;
  for (let x = x0 + 40 + Math.round(hash2(1, 2, 71) * 20); x < x1 - 8; x += 92 + Math.round(hash2(i++, 3, 71) * 40)) {
    L.rect(x, y - 1, 3, ph + 2, IRON[3]); L.put(x, y - 1, IRON[5]);                        // 이음매 띠
    L.rect(x + 1, y - 2, 1, 1, STEEL[1]);                                                  // 천장에 박은 죔쇠
  }
  const vx = Math.round(x0 + (x1 - x0) * 0.58);                                            // 밸브 바퀴
  L.rect(vx - 1, y + ph, 3, 3, STEEL[2]);
  for (const [dx, dy] of [[-3, 3], [-2, 2], [-1, 2], [0, 2], [1, 2], [2, 2], [3, 3], [-3, 4], [3, 4], [-2, 5], [2, 5], [-1, 5], [0, 5], [1, 5]]) L.put(vx + dx, y + ph + dy + 1, IRON[dy < 4 ? 4 : 2]);
}

/** 떠 있는 돌덩이 (격자의 떠 있는 벽 칸): 석조 + 모서리 쇠띠와 리벳 + 아래 모서리 깨짐 + 위로 쇠줄 둘 */
function hangingBlock(/** @type {any} */ L, /** @type {any} */ k) {
  const x = k.c0 * C, y = k.r0 * C, w = (k.c1 - k.c0 + 1) * C, h = (k.r1 - k.r0 + 1) * C;
  const sh = cellMask((c, r) => k.cells.some(([a, b]) => a === c && b === r));
  const v = k.c0 < NC / 2 ? 0.2 : 0.8;            // 덩이마다 다르게 (판박이 금지): 왼쪽 덩이 / 오른쪽 덩이
  masonry(L, sh, 40 + k.c0, zS);
  const tall = h > w;
  if (tall && v < 0.5) {                           // 덧댄 벽돌 한 판 (아래 절반)
    const pb = shapeRect(x + 6, y + Math.round(h * 0.5), w - 12, Math.round(h * 0.32));
    paintSurface(L, pb, formBevel(pb, { width: 1, profile: 'chamfer' }), { ramp: BRICK, body: 3, pattern: patternOf('courses', { cell: 4, seed: k.c0 }), wear: 0.35, occ: 255, seed: k.c0 + 7 }, { z: zS - 0.004 });
  } else if (tall) {                               // 위에서 아래로 갈라진 금 (2px 폭, 꺾이며)
    L.brush({ z: zS - 0.004, occ: 255 });
    let cx = x + Math.round(w * 0.6);
    for (let yy = y + 3; yy < y + Math.round(h * 0.7); yy++) { if (hash2(yy, k.c0, 92) < 0.25) cx += hash2(yy, k.c0, 93) < 0.5 ? -1 : 1; L.put(cx, yy, STONE[1]); L.put(cx + 1, yy, STONE[0]); }
  }
  // 쇠띠: 높은 덩이는 세로 띠 둘(자리는 덩이마다), 넓은 덩이도 세로 띠 둘. 위 모서리를 감싸 쇠줄 고리가 걸린다
  const straps = tall ? (v < 0.5 ? [[x + 4, y, 4, h], [x + w - 8, y, 4, h]] : [[x + 3, y, 4, h], [x + w - 11, y, 4, h]]) : [[x + 10, y, 4, h], [x + w - 14, y, 4, h]];
  if (tall && v >= 0.5) {                          // 가운데를 두른 가로 쇠띠
    const hb = shapeRect(x, y + Math.round(h * 0.36), w, 4);
    paintSurface(L, hb, formBevel(hb, { width: 1, profile: 'bevel' }), { ramp: IRON, body: 3, wear: 0.45, occ: 255, seed: k.c0 + 8 }, { z: zS - 0.01 });
  }
  for (const [sx, sy, sw, sh2] of straps) {
    paintSurface(L, shapeRect(sx, sy, sw, sh2), formBevel(shapeRect(sx, sy, sw, sh2), { width: 1, profile: 'bevel' }),
      { ramp: IRON, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.4, seed: sx }), wear: 0.45, occ: 255, seed: sx + 1 }, { z: zS - 0.008 });
    L.brush({ z: zS - 0.012, occ: 255 });
    for (let ry = sy + 4; ry < sy + sh2 - 2; ry += tall ? 11 : 9) L.put(sx + 1, ry, IRON[5]);
  }
  if (!tall) {                                     // 넓은 돌판: 윗면은 밟는 면 (위를 보는 판석)
    const cap = shapeRect(x, y, w, 4);
    paintSurface(L, cap, formPlane({ origin: [x, y], pitch: 64 }),
      { ramp: STONE, body: 6, pattern: patternOf('boards', { along: 'u', cell: 5, jitter: 0.5, seed: k.c0 }), wear: 0.25, occ: 255, seed: k.c0 + 5 }, { z: zS - 0.012 });
  }
  // 매단 쇠줄: 위 쇠띠에서 천장(또는 그 위 발판)까지
  for (const [sx] of straps) {
    const hx = sx + 1, col = Math.floor(hx / C), top = (Math.max(solidAbove(col, k.r0), 0) + 1) * C;
    if (top < y - 4) chain(L, hx, top, y);
  }
}

/** 쇠줄: 고리 2px x 4px가 번갈아 (앞을 보는 고리 / 옆을 보는 고리) */
function chain(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y0, /** @type {number} */ y1) {
  L.brush({ z: Z.PROP, occ: 0, emis: 0 });
  for (let y = y0; y < y1; y += 4) {
    const face = ((y - y0) >> 2) & 1;
    if (face) { L.put(x, y, STEEL[5]); L.put(x, y + 1, STEEL[4]); L.put(x, y + 2, STEEL[3]); }
    else { L.put(x - 1, y, STEEL[4]); L.put(x + 1, y, STEEL[2]); L.put(x - 1, y + 1, STEEL[4]); L.put(x + 1, y + 1, STEEL[2]); L.put(x, y + 3, STEEL[3]); }
  }
  L.brush({ z: Z.PROP - 0.004, occ: 0 });
  L.rect(x - 2, y0, 5, 2, STEEL[3]);                                                       // 천장 고리판
}

/** 통로를 천장에 매단 막대 둘 이상 (발판 그림이 아니라 방 그림: 발판이 무너져도 남는다) */
function hangers(/** @type {any} */ L, /** @type {any} */ p) {
  const x = p.c0 * C, w = (p.c1 - p.c0 + 1) * C, y = p.r * C;
  const n = Math.max(2, Math.round(w / 120));
  for (let i = 0; i < n; i++) {
    const hx = Math.round(x + 14 + (w - 30) * (n === 1 ? 0.5 : i / (n - 1)));
    const top = (Math.max(solidAbove(Math.floor(hx / C), p.r), 0) + 1) * C;
    L.brush({ z: Z.PROP + 0.004, occ: 0 });
    L.vline(hx, top, y - 4, STEEL[3]); L.vline(hx + 1, top, y - 4, STEEL[1]);
    L.rect(hx - 1, top, 4, 2, STEEL[2]);
    L.rect(hx - 2, y - 4, 6, 3, IRON[4]); L.put(hx - 2, y - 4, IRON[6]);                   // 아래 죔쇠
  }
}

/** 얇은 발판 하나: 길면 매단 철제 통로, 짧고 아래에 돌판이 있으면 받침대 위 비계 판자 */
function plankRun(/** @type {any} */ L, /** @type {any} */ p) {
  const x = p.c0 * C, w = (p.c1 - p.c0 + 1) * C, y = p.r * C;
  const foot = scaffoldFoot(p);
  if (foot > 0 && w <= 6 * C) scaffold(L, x, y, w, foot * C, p);
  else catwalk(L, x, y, w, p);
}

/** 매단 철제 통로: 판자 바닥(밝은 윗면 3px) + 쇠 테두리(앞면 6px) + 아래 트러스(그늘) */
function catwalk(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ w, /** @type {any} */ p) {
  const seed = p.c0 * 13 + p.r;
  const deck = shapeRect(x, y, w, 3);
  paintSurface(L, deck, formPlane({ origin: [x, y], pitch: 66 }),
    { ramp: WOOD, body: 6, pattern: patternOf('boards', { along: 'v', cell: 7, jitter: 0.45, seed }), wear: 0.3, occ: 255, seed: seed + 1 }, { z: zS - 0.008 });
  const rim = shapeRect(x, y + 3, w, 6);
  paintSurface(L, rim, formBevel(rim, { width: 2, profile: 'bevel' }),
    { ramp: STEEL, body: 4, pattern: patternOf('panels', { cell: [44, 6], seed: seed + 2 }), wear: 0.4, occ: 255, seed: seed + 3 }, { z: zS - 0.004 });
  L.brush({ z: zS - 0.008, occ: 255 });
  for (let rx = x + 4; rx < x + w - 2; rx += 11) L.put(rx, y + 5, STEEL[7]);
  L.put(x, y + 3, STEEL[2]); L.put(x + w - 1, y + 3, STEEL[2]);
  // 아래 트러스: 대각 받침과 아래 현 (그늘 쪽)
  L.brush({ z: Z.PROP, occ: 0 });
  const ty = y + 9, th = 7;
  for (let sx = x + 2; sx < x + w - 10; sx += 18) {
    for (let i = 0; i < 9; i++) { L.put(sx + i, ty + Math.floor(i * th / 9), STEEL[3]); L.put(sx + 17 - i, ty + Math.floor(i * th / 9), STEEL[2]); }
  }
  L.hline(x + 1, x + w - 2, ty + th, STEEL[3]); L.hline(x + 1, x + w - 2, ty + th + 1, STEEL[1]);
  // 덩어리마다 다른 세부: 덧댄 판자 하나 (못 둘), 걸쳐 놓은 천 조각 하나
  const px0 = x + Math.round(w * (0.2 + 0.45 * hash2(seed, 1, 5)));
  const patchW = 22 + Math.round(hash2(seed, 2, 5) * 14);
  const patch = shapeRect(px0, y - 1, patchW, 4);
  paintSurface(L, patch, formPlane({ origin: [px0, y], pitch: 60 }), { ramp: WOOD, body: 4, wear: 0.5, occ: 255, seed: seed + 7 }, { z: zS - 0.016 });
  L.brush({ z: zS - 0.016, occ: 255 }); L.put(px0 + 2, y, STEEL[6]); L.put(px0 + patchW - 3, y, STEEL[6]);
  const rx = x + Math.round(w * (0.55 + 0.3 * hash2(seed, 3, 5)));
  const rag = shapeFn(rx, y + 9, 13, 16, (qx, qy) => (qy - (y + 9) < 6 + Math.round(5 * Math.sin((qx - rx) * 0.8) + 3 * hash2(qx, seed, 8)) ? 1 : 0));
  paintSurface(L, rag, formFlat({ origin: [rx, y + 9] }), { ramp: CLOTH, body: 2, pattern: patternOf('streaks', { along: 'v', amount: 0.5, seed: seed + 9 }), occ: 0, seed: seed + 10 }, { z: Z.PROP - 0.008 });
}

/** 받침대 위 비계 판자: 두꺼운 판자 한 장(윗면 + 앞면)과 아래 돌판에 선 받침 기둥 둘 + 대각 버팀 */
function scaffold(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ w, /** @type {number} */ footY, /** @type {any} */ p) {
  const seed = p.c0 * 17 + p.r;
  const top = shapeRect(x, y, w, 3);
  paintSurface(L, top, formPlane({ origin: [x, y], pitch: 66 }),
    { ramp: WOOD, body: 6, pattern: patternOf('boards', { along: 'u', cell: 4, seed }), wear: 0.25, occ: 255, seed: seed + 1 }, { z: zS - 0.008 });
  const face = shapeRect(x, y + 3, w, 6);
  paintSurface(L, face, formBevel(face, { width: 2, profile: 'round' }),
    { ramp: WOOD, body: 4, pattern: patternOf('streaks', { along: 'u', amount: 0.4, seed: seed + 2 }), wear: 0.35, occ: 255, seed: seed + 3 }, { z: zS - 0.004 });
  const posts = [x + 10, x + w - 16];
  for (const px of posts) {
    const post = shapeRect(px, y + 9, 6, footY - y - 9);
    paintSurface(L, post, formRound({ of: 'cylinder', box: [px, y + 9, 6, footY - y - 9] }),
      { ramp: WOOD, body: 3, pattern: patternOf('streaks', { along: 'v', seed: px }), wear: 0.3, occ: 0, seed: px + 1 }, { z: Z.PROP });
    L.brush({ z: Z.PROP - 0.004, occ: 0 }); L.rect(px - 1, y + 9, 8, 2, IRON[4]); L.rect(px - 1, footY - 3, 8, 3, IRON[3]);
  }
  L.brush({ z: Z.PROP + 0.004, occ: 0 });                                                 // 기둥 사이 대각 버팀
  const bx0 = posts[0] + 6, bx1 = posts[1], by0 = y + 12, by1 = footY - 6;
  for (let i = 0; i <= bx1 - bx0; i++) { const yy = Math.round(by0 + (by1 - by0) * i / (bx1 - bx0)); L.put(bx0 + i, yy, WOOD[2]); L.put(bx0 + i, yy + 1, WOOD[1]); }
}

/** 등: 위에 매달린 전선, 쇠 갓, 빛나는 전구 (게임 소품 전구와 같은 자리·크기) */
function lamp(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ top, /** @type {number} */ bottom) {
  const bulbY = bottom - 12;
  L.brush({ z: Z.PROP, occ: 0, emis: 0 });
  L.vline(x, top, bulbY - 9, STEEL[2]); L.vline(x + 1, top, bulbY - 9, STEEL[1]);
  L.rect(x - 1, top, 4, 2, STEEL[3]);
  L.rect(x - 1, bulbY - 10, 4, 3, IRON[3]);                                                // 전구 꼭지
  for (let j = 0; j < 6; j++) L.hline(x - 2 - j, x + 3 + j, bulbY - 7 + j, j < 2 ? STEEL[5] : j < 4 ? STEEL[4] : STEEL[2]);   // 쇠 갓
  L.hline(x - 8, x + 9, bulbY - 1, STEEL[1]);
  L.brush({ z: Z.PROP - 0.004, occ: 0, emis: 130 });
  L.rect(x - 2, bulbY, 6, 5, LAMP[3]); L.rect(x - 1, bulbY + 5, 4, 2, LAMP[2]); L.rect(x, bulbY + 1, 2, 2, LAMP[4]);
  L.brush({ z: Z.PROP - 0.008, occ: 0, emis: 0 });
  for (const [dx, dy] of [[-3, 2], [4, 2], [-2, 6], [3, 6], [0, 8], [1, 8]]) L.put(x + dx, bulbY + dy, STEEL[3]);   // 전구 쇠망
}

// ---------------------------------------------------------------- 뒤 판: 원경(밤하늘·달·먼 판자촌), 중경(감옥 안쪽 아치 벽, 빨랫줄)
/** @param {any} S sky layer @param {number} w */
function paintSky(S, w) {
  S.brush({ z: 1, occ: 0 });
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < w; x++) {
      const t = y / H + (valueNoise(x / 140, y / 26, 3) - 0.5) * 0.08;          // 옅은 구름 띠 (가로로 길게)
      const d = t;
      const glow = 1 - Math.min(1, Math.abs(d - 0.56) / 0.46);                   // 판자촌 불빛에 밝아진 지평선 (y≈300)
      S.put(x, y, SKY[Math.min(SKY.length - 1, Math.max(0, Math.floor(glow * glow * 6.9)))]);
    }
  }
  // 달: 오른쪽 위, 구름에 아랫부분이 걸린다 (빛을 내는 원판, 번짐은 bloom)
  const mx = Math.round(w * 0.64), my = 212, mr = 13;
  S.brush({ z: 1, occ: 0, emis: 70 });
  for (let y = my - mr; y <= my + mr; y++) for (let x = mx - mr; x <= mx + mr; x++) {
    const dd = Math.hypot(x - mx, y - my); if (dd > mr) continue;
    const cloud = valueNoise(x / 70, y / 2.5, 19) > 0.68;                     // 가로로 긴 구름 띠가 달을 가로지른다
    if (cloud) continue;
    S.put(x, y, MOON[dd > mr - 3 ? 1 : valueNoise(x / 6, y / 6, 21) > 0.6 ? 1 : 2]);
  }
  S.brush({ emis: 0 });
}
/** 먼 판자촌: 두 겹의 지붕선 (앞 겹이 더 밝다), 물탱크·굴뚝·안테나, 드문 창 불빛. 위쪽 모서리가 달빛을 받는다 */
function paintFar(/** @type {any} */ F, /** @type {number} */ w, /** @type {number} */ zf) {
  const rows = [[330, 80, 30, 3, 5, 0.05], [400, 70, 44, 2, 9, 0.1]];   // 뒤 겹(흐리고 밝다), 앞 겹(어둡다)
  for (const [base, amp, cell, body, seed, winP] of rows) {
    const tops = [];
    let x = 0;
    while (x < w) {
      const bw = Math.round(cell * (0.6 + hash2(x, seed, 1) * 1.2)), bh = Math.round(amp * (0.25 + hash2(x, seed, 2) * 0.95));
      tops.push([x, bw, base - bh, hash2(x, seed, 7)]);
      x += bw;
    }
    const sil = shapeFn(0, 0, w, H, (px, py) => {
      for (const [x0, bw, top, kind] of tops) {
        if (px < x0 || px >= x0 + bw) continue;
        const roof = kind < 0.35 ? top + Math.abs(px - x0 - bw / 2) * 0.5 : top;     // 박공 지붕 / 평지붕
        return py >= roof ? 1 : 0;
      }
      return 0;
    });
    paintSurface(F, sil, formRidged(formBevel(sil, { width: 2, profile: 'bevel' }), { along: 'v', period: Math.round(cell * 0.9), profile: 'saw', jitter: 0.8, seed }),
      { ramp: FAR, body, wear: 0.1, vary: 0.1, occ: 0, detail: L_FAR.detail, seed: seed + 1 }, { z: zf - (3 - body) * 0.004 });
    F.brush({ z: zf - 0.01, occ: 0 });
    for (const [x0, bw, top, kind] of tops) {
      if (kind > 0.8) { F.rect(x0 + 3, top - 10, 3, 10, FAR[body]); F.put(x0 + 4, top - 11, FAR[body + 1]); }            // 굴뚝
      else if (kind > 0.7) { F.rect(x0 + bw / 2 - 6, top - 13, 12, 9, FAR[body]); F.vline(x0 + bw / 2 - 5, top - 4, top, FAR[body]); F.vline(x0 + bw / 2 + 4, top - 4, top, FAR[body]); }   // 물탱크
      else if (kind > 0.64) F.vline(x0 + bw - 4, top - 18, top, FAR[body + 1]);                                          // 안테나
      // 창 불빛: 건물마다 많아야 한 층, 이웃한 창 2~4개가 함께 켜진다 (사람 사는 방 하나). 흩뿌린 점이 되지 않게
      if (hash2(x0, seed, 8) < winP * 9 && bw > 14) {
        const floors = Math.max(1, Math.floor((H - 30 - top) / 11)), fy = top + 8 + 11 * Math.floor(hash2(x0, seed, 9) * Math.min(floors, 4));
        const nwin = Math.min(Math.floor((bw - 6) / 6), 2 + Math.floor(hash2(x0, seed, 10) * 3));
        const wx0 = x0 + 3 + Math.floor(hash2(x0, seed, 11) * Math.max(1, (bw - 6) - nwin * 6));
        F.brush({ z: zf - 0.012, emis: 95 });
        for (let k = 0; k < nwin; k++) F.rect(wx0 + k * 6, fy, 3, 4, WIN[body === 3 ? 0 : 1]);
        F.brush({ emis: 0 });
      }
    }
  }
}
/** 중경: 감옥 안쪽 벽(돌 아치 줄). 아치 안은 뚫려 원경이 보이고, 아치 사이에 빨랫줄과 천. 1440px마다 이어 붙는다 */
function paintMid(/** @type {any} */ M, /** @type {number} */ w, /** @type {number} */ zm) {
  const bay = 240, n = Math.round(w / bay);
  const wrap = (/** @type {number} */ x) => ((x % w) + w) % w;
  const arch = (/** @type {number} */ i) => ({ top: 140 + Math.round(hash2(i % n, 1, 51) * 24), hw: bay / 2 - 28 - Math.round(hash2(i % n, 2, 51) * 8) });
  const ragged = (/** @type {number} */ x) => { void x; return 0; };          // 벽은 화면 위까지 (천장이 위를 덮는다)
  const wall = shapeFn(0, 0, w, H, (x, y) => {
    if (y < ragged(x)) return 0;
    const i = Math.floor(x / bay), bx = x - i * bay, cx = bay / 2, { top, hw } = arch(i);
    const dx = Math.abs(bx - cx);
    if (dx < hw && y < 470) { const springs = top + hw * 0.7; if (y > springs - Math.sqrt(Math.max(0, hw * hw - dx * dx)) * 0.7) return 0; }
    return 1;
  });
  paintSurface(M, wall, formRidged(formBevel(wall, { width: 4, profile: 'round' }), { along: 'u', period: 12, profile: 'round', jitter: 0.3, seed: 57 }),
    { ramp: MID, body: 2, pattern: patternOf('courses', { cell: 12, jitter: 0.3, seed: 52 }), wear: 0.15, vary: 0.15, occ: 0, detail: L_MID.detail, seed: 54 }, { z: zm });
  // 아치 사이 기둥 (벽에서 한 단 앞으로 나온 붙임 기둥: 따로 면을 가져 빛을 받는 쪽이 갈린다)
  for (let i = 0; i < n; i++) {
    const px0 = i * bay - 16, pw = 32, ptop = ragged(i * bay) + 18 + Math.round(hash2(i, 9, 51) * 30);
    for (const ox of px0 < 0 ? [px0, px0 + w] : [px0]) {
      const pier = shapeEdge(shapeRect(ox, ptop, pw, 470 - ptop), { kind: 'chip', amp: 2, cell: 5, seed: i, sides: 'top' });
      paintSurface(M, pier, formRidged(formRound({ of: 'cylinder', box: [ox, ptop, pw, 470 - ptop] }), { along: 'u', period: 11, profile: 'step', seed: 58 + i }),
        { ramp: MID, body: 4, pattern: patternOf('courses', { cell: 11, jitter: 0.2, seed: 55 + i }), wear: 0.3, vary: 0.2, occ: 0, detail: L_MID.detail, seed: 56 + i }, { z: zm - 0.006 });
    }
  }
  // 가로 돌림띠 둘: 아치가 시작하는 높이와 위층 바닥 높이 (벽을 층으로 나눠 크기를 읽게 한다)
  for (const [by, bh] of [[112, 6], [470, 8]]) {
    const band = shapeRect(0, by, w, bh);
    paintSurface(M, band, formBevel(band, { width: 2, profile: 'bevel' }),
      { ramp: MID, body: 4, pattern: patternOf('courses', { cell: 6, jitter: 0.1, seed: by }), wear: 0.3, occ: 0, detail: L_MID.detail, seed: by + 1 }, { z: zm - 0.01 });
  }
  // 위층의 작은 쇠창살 창: 기둥 사이마다 하나, 몇 개만 불이 켜져 있다 (감옥에 사람이 산다)
  for (let i = 0; i < n; i++) {
    const cx = i * bay + bay / 2 + Math.round((hash2(i, 11, 51) - 0.5) * 40), wy = 52 + Math.round(hash2(i, 12, 51) * 16);
    const lit = hash2(i, 13, 51) < 0.45;
    M.brush({ z: zm - 0.012, occ: 0, emis: lit ? 100 : 0 });
    M.rect(cx - 7, wy, 14, 20, lit ? WIN[1] : MID[0]);
    if (lit) { M.rect(cx - 6, wy + 12, 12, 7, WIN[0]); }
    M.brush({ z: zm - 0.016, occ: 0, emis: 0 });
    for (let bx = cx - 5; bx < cx + 7; bx += 4) M.vline(bx, wy, wy + 19, MID[3]);
    M.hline(cx - 8, cx + 7, wy - 2, MID[4]); M.hline(cx - 8, cx + 7, wy + 20, MID[1]);
  }
  // 기둥 앞 아치 이맛돌 띠 (아치 둘레 한 줄)
  M.brush({ z: zm - 0.004, occ: 0 });
  for (let i = 0; i < n; i++) {
    const { top, hw } = arch(i), cx = i * bay + bay / 2;
    for (let a = 0; a <= 64; a++) {
      const t = Math.PI * a / 64, ax = Math.round(cx - Math.cos(t) * (hw + 3)), ay = Math.round(top + hw * 0.7 - Math.sin(t) * (hw + 3) * 0.7);
      M.rect(ax, ay, 2, 2, MID[a % 8 === 0 ? 1 : 4]);
    }
  }
  // 아치 사이 빨랫줄과 늘어진 천 (아치마다 다르게)
  for (let i = 0; i < n; i++) {
    if (hash2(i, 4, 61) < 0.4) continue;
    const { top, hw } = arch(i), cx = i * bay + bay / 2, ly = top + Math.round(hw * 0.7) + 40 + Math.round(hash2(i, 5, 61) * 60);
    const xa = cx - hw, xb = cx + hw;
    M.brush({ z: zm - 0.008, occ: 0 });
    const sag = (/** @type {number} */ x) => ly + Math.round(10 * Math.sin(Math.PI * (x - xa) / (xb - xa)));
    for (let x = xa; x <= xb; x++) M.put(x, sag(x), MID[1]);
    let x = xa + 12;
    while (x < xb - 20) {
      const cw = 5 + Math.round(hash2(x, i, 62) * 7), ch = 14 + Math.round(hash2(x, i, 63) * 16);   // 좁고 길게 늘어진 천
      const cloth = shapeRect(x, sag(x + cw / 2) + 1, cw, ch);
      paintSurface(M, shapeEdge(cloth, { kind: 'wobble', amp: 1, cell: 4, seed: x, sides: 'bottom' }), formFlat({ origin: [x, ly] }),
        { ramp: hash2(x, i, 64) < 0.5 ? CLOTH : MID, body: 2, pattern: patternOf('streaks', { along: 'v', amount: 0.4, seed: x }), occ: 0, detail: L_MID.detail, seed: x + i }, { z: zm - 0.012 });
      x += cw + 6 + Math.round(hash2(x, i, 65) * 20);
    }
  }
  // 바닥 쪽 잔해 더미 (주기에 맞춘다)
  const rubble = shapeFn(0, 380, w, H - 380, (x, y) => (y > H - 40 - Math.round(14 * valueNoise(wrap(x) / 30, 0, 71) * (0.5 + 0.5 * Math.sin(wrap(x) * 2 * Math.PI / w * 6))) ? 1 : 0));
  paintSurface(M, rubble, formBevel(rubble, { width: 3, profile: 'round' }),
    { ramp: MID, body: 2, pattern: patternOf('grain', { seed: 72 }), wear: 0.3, occ: 0, detail: L_MID.detail, seed: 73 }, { z: zm - 0.016 });
}

// ---------------------------------------------------------------- 빛 지도 탐침: 방의 빈 칸을 캐릭터 깊이의 중간 회색 판으로 (벽은 그대로 가린다)
const PROBE = 0x808080;
function paintProbe(/** @type {any} */ L) {
  L.brush({ z: Z.ACTOR, occ: 0, emis: 0, nx: 128, ny: 128 });
  for (let y = 0; y < RH; y++) for (let x = 0; x < RW; x++) if (!L.has(x, y)) L.put(x, y, PROBE);
}

// ---------------------------------------------------------------- 굽기
const stages = [];
const ROOMISH = ['all', 'room', 'plug', 'probe', 'plankmask'];
if (PART === 'all' || PART === 'far') stages.push({ name: 'sky', paint(/** @type {any} */ ctx) { paintSky(ctx.layers.sky, W); paintFar(ctx.layers.bg2, W, L_FAR.z); } });
if (PART === 'all' || PART === 'mid') stages.push({ name: 'mid', paint(/** @type {any} */ ctx) { paintMid(ctx.layers.bg1, W, L_MID.z); } });
if (ROOMISH.includes(PART)) stages.push({ name: 'room', paint(/** @type {any} */ ctx) { paintRoom(ctx.layers.surface, PART === 'plankmask'); if (PART === 'probe') paintProbe(ctx.layers.surface); } });

// 팔레트: 재질 램프 + 등불·달빛·문빛 아래에서 생기는 색
const near = [0.2, 0.21, 0.27];
const slice = (/** @type {number[]} */ r, /** @type {number} */ b, n = 2) => r.slice(Math.max(0, b - n), b + n + 1);
const lampCore = LAMP_C.map((c) => c * 1.7 * 3), moonMax = MOON_C.map((c) => c * 0.7 * 1.75), doorMax = DOOR_C.map((c) => c * 0.8 * 3);
const o = { steps: 6, from: 0, to: 1, litClamp: 0.75, fill: near };
const PAL = {
  ramps: [STONE, BRICK, IRON, STEEL, WOOD, LAMP, SKY, FAR, MID, CLOTH, WIN, MOON, [PROBE],
    ...mixRamps([slice(STONE, 4), slice(IRON, 3), slice(WOOD, 5), slice(STEEL, 4)], [lampCore], o),
    ...mixRamps([slice(STONE, 4), slice(STEEL, 4), slice(WOOD, 5)], [doorMax], { ...o, steps: 5 }),
    litRamp([PROBE], lampCore, { ...o, steps: 8 }), litRamp([PROBE], moonMax, { ...o, steps: 6 }), litRamp([PROBE], doorMax, { ...o, steps: 6 }),
  ],
};
const budget = paletteBudget(PAL);
registerPalette('room', buildPalette(PAL));

const ENV = withUrlEnv(stack.apply(mergeEnv({
  palette: PART === 'probe' ? null : 'room',
  sky: { top: hexToLinear(0x080e1c), bottom: hexToLinear(0x26395a) },
  ambient: { near, far: [0.22, 0.24, 0.31] },
  sun: { color: MOON_C, intensity: 0.7 },
  gi: { sky: [0.02, 0.03, 0.05], emissiveGain: 2.6 },
  dark: 0.3, darkFar: 0.2, darkAmbient: 0.6,
  lights: { wobble: 0.3, soak: 40, shadow: 6, penumbra: 0.25, normal: 0.5, dither: 0.02 },
  bloom: { threshold: 0.85, intensity: 1.1, radius: 8, halo: 0 },
  toe: [0.006, 0.0062, 0.008, 5], actorLight: [0.1, 0.1, 0.12],
  litClamp: 0.75, emissiveGain: 0.5,
}, keyLight({ azimuth: 120, elevation: 35 }))));

const LIGHTS = [
  ...ROOM.lamps.map((/** @type {any} */ l, /** @type {number} */ i) => ({ name: `lamp${i}`, x: l.x, y: l.bottom - 8, color: LAMP_C, intensity: 1.9, radius: 170, kind: 'point', important: true })),
];
for (const d of ['L', 'R']) {
  const cells = doorCells(d);
  if (!cells.length || PLUG) continue;
  const r0 = Math.min(...cells.map((p) => p[1])), r1 = Math.max(...cells.map((p) => p[1]));
  LIGHTS.push({ name: `door${d}`, x: d === 'L' ? C + 4 : RW - C - 4, y: (r0 + r1 + 1) * C / 2, color: DOOR_C, intensity: 0.8, radius: 140, kind: 'point', soft: true, aspect: 1.8, important: false });
}

/** @param {any} app */
const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    const baked = bakeScene({ layers: stack.layers, stages, view: [W, H], size: [W, H], seed: 7 });
    app.renderer.setEnvironment(ENV);
    if (ENV.palette) app.renderer.preloadPalette('room');
    app.setLayers(baked);
  },
  /** @param {any} r */
  render(r) { if (ROOMISH.includes(PART)) for (const l of LIGHTS) r.addLight(l); },
  inspect: () => ({ part: PART, palette: budget.count, lamps: LIGHTS.length }),
  boxes: () => [],
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), width: W, height: H,
  seed: 7, rendererOptions: { depth: stack.depth }, scenes: { main: scene }, initial: 'main' });
const px = /** @type {any} */ (globalThis).__px;
if (px) px.lights = () => LIGHTS;
app.start();
