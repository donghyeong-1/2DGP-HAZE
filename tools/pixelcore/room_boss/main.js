// @ts-check
// 《헤이즈》 테마 boss(보스방: 구역 2 크래셔·구역 3 아크·N-00 결전) 방 장면 (M3a, 2026-12-10): 공장 장면의 틀에서 조용한 진홍 벽돌만.
// 보스 예고·이펙트가 겹치는 판이라 바닥·벽은 조용하게: 큰 벽돌, 드문 벽기둥, 방마다 고르는 것·매단 등 없음, 밟는 줄은 뼈빛.
// ?room=<템플릿>&part=<부분> (all | room | plankmask | plug | far | mid). 계획은 DECISIONS.md. 격자 한 칸 = 그림 30px.
import {
  createApp, setFrame, withUrlEnv, bakeScene, layerStack, buildPalette, paletteBudget, registerPalette, hexToLinear, rampFrom,
  mixRamps, litRamp, paintSurface, shapeRect, shapeFn, shapeEdge, shapeOp, shapeEllipse, formFlat, formBevel, formPlane, formRound, formRidged, formRelief,
  patternOf, patternSum, OCC_CAST, Z, bakeOcclusion, hash2, valueNoise, mergeEnv, keyLight,
} from './engine/pixelcore.js';

const Q = new URLSearchParams(globalThis.location?.search ?? '');
const PART = Q.get('part') || 'all';
const ROOM = await (await fetch(`./rooms/${Q.get('room') || 'pillars_08'}.json`)).json();
const RS = ROOM.seed % 9973;                     // 방 씨앗 (템플릿 이름의 crc32)
const PLUG = PART === 'plug';
const C = ROOM.cell;
const [RW, RH] = ROOM.size;
const BG = PART === 'far' || PART === 'mid';
const W = PART === 'far' ? 960 : PART === 'mid' ? 1440 : RW;
const H = BG ? 540 : RH;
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
const STONE = rampFrom([0x140708, 0x2a0f12, 0x43181c, 0x5e2328, 0x7a3036, 0x974048], 10);   // 진홍 벽돌 (벽 몸)
const BRICK = rampFrom([0x0a0405, 0x180a0c, 0x261014, 0x36171b, 0x461e23], 8);   // 그을린 진홍 벽돌
const IRON = rampFrom([0x0b0708, 0x1c1214, 0x2e1e21, 0x422c30, 0x583b40], 8);   // 어두운 쇠
const STEEL = rampFrom([0x0a0809, 0x1a1517, 0x2b2427, 0x403639, 0x584b4f, 0x73636a], 9);   // 검붉은 강철 기둥·발판
const PLATE = rampFrom([0x0d090a, 0x221819, 0x372729, 0x4e383b, 0x664a4e, 0x806064], 9);   // 검붉은 철판
const WOOD = STEEL;                                                                            // (cell 장면의 판자 자리: 공장은 강철)
const PAINT = rampFrom([0x2a1e1c, 0x5a443e, 0x8a6e64, 0xbc9c8c, 0xead0c0], 6);   // 뼈빛 (밟는 줄)
const LAMP = rampFrom([0x6a2010, 0xc4501c, 0xf58a55, 0xffd0b0], 5);   // 전구 몸
const EMBER = rampFrom([0x4a0404, 0x9a100a, 0xe0301a, 0xff7050, 0xffc0a0], 6);   // 불
const SKY = rampFrom([0x070304, 0x120608, 0x200a0e, 0x301016, 0x42161e], 8);
const FAR = rampFrom([0x060304, 0x0d0608, 0x160a0c, 0x200e12, 0x2c141a], 7);
const MID = rampFrom([0x060405, 0x0c0809, 0x140c0e, 0x1c1114, 0x26161a, 0x301c21], 8);
const CLOTH = MID;
const TARP = PLATE;
const OUTLINE = rampFrom([0x050203, 0x0c0506], 2);   // 실루엣 테두리
const RUST = rampFrom([0x120506, 0x260a0c, 0x3c1014, 0x521820], 5);   // 검붉은 자국
const WIN = rampFrom([0x5a0c0c, 0xb81818, 0xe94a3a], 3);
const MOON = WIN;
const CRYST = rampFrom([0x1a0a12, 0x4a2034, 0x8a5068, 0xc890a8, 0xf4d8e2], 6);          // 바닥 수정 (예전 타일의 수정 장식)

// 빛 (선형 rgb): 등불은 따뜻한 텅스텐, 달빛은 차가운 청백, 문에서 새는 빛은 청록 섞인 찬빛 (헤이즈 HUD 청록 쪽)
const LAMP_C = hexToLinear(0xffa080), MOON_C = hexToLinear(0xb06068), DOOR_C = hexToLinear(0xff6a5a), FURN_C = hexToLinear(0xff5a3a);

const stack = layerStack({ planes: 2, sky: true, haze: { color: 0x200a0c, from: 0.2, to: 0.38 } });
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
/** 돌 쌓기 배치: 단(높이 hMin~hMax)마다 돌 폭(wMin~wMax)이 다르고 이음이 어긋난다. at(x, y) -> 단 i, 돌 j, 돌 안의 dx·dy, 단 높이 h */
function stoneLayout(/** @type {number} */ seed, /** @type {number} */ hMin, /** @type {number} */ hMax, /** @type {number} */ wMin, /** @type {number} */ wMax) {
  const courseOf = new Int16Array(RH), top = [], hs = [], maps = [];
  let y = -Math.floor(hash2(seed, 1, 501) * hMax), i = 0;
  while (y < RH) {
    const h = hMin + Math.floor(hash2(i, seed, 502) * (hMax - hMin + 1));
    for (let yy = Math.max(0, y); yy < Math.min(RH, y + h); yy++) courseOf[yy] = i;
    top.push(y); hs.push(h);
    const m = new Int32Array(RW);                                   // x -> (돌 번호 << 8) | dx
    let x = -Math.floor(hash2(i, seed, 503) * wMax), j = 0;
    while (x < RW) {
      const w = wMin + Math.floor(hash2(i * 131 + j, seed, 504) * (wMax - wMin + 1));
      for (let xx = Math.max(0, x); xx < Math.min(RW, x + w); xx++) m[xx] = (j << 8) | (xx - x);
      x += w; j++;
    }
    maps.push(m); y += h; i++;
  }
  return (/** @type {number} */ px, /** @type {number} */ py) => {
    const ci = courseOf[py], v = maps[ci][px];
    return { i: ci, j: v >> 8, dx: v & 255, dy: py - top[ci], h: hs[ci] };
  };
}

/** 석조 덩어리 한 판 (M2-fix: 또렷한 도트): 돌마다 1px 줄눈, 밝은 윗모서리 한 줄, 어두운 아랫모서리 한 줄, 돌마다 한 단씩 다른 바탕.
 *  젖은 돌은 번진 얼룩이 아니라 돌 단위로 한 단 어둡게 (경계가 분명한 덩어리). inside(x, y): 이 덩어리의 px인가. box: 덩어리를 감싸는 사각형 */
function masonry(/** @type {any} */ L, /** @type {(x: number, y: number) => boolean} */ inside, /** @type {number} */ seed, /** @type {number} */ z,
  /** @type {any} */ o = {}) {
  const ramp = o.ramp ?? STONE, base = o.body ?? 7, [bx, by, bw, bh] = o.box ?? [0, 0, RW, RH];
  const at = stoneLayout(seed + RS, o.hMin ?? 6, o.hMax ?? 7, o.wMin ?? 14, o.wMax ?? 22);   // 이 테마의 돌 치수
  const cls = (/** @type {number} */ x, /** @type {number} */ y) => {
    const st = at(x, y);
    if (st.dy === 0 || st.dx === 0) return 1;                      // 줄눈
    const chip = hash2(st.i * 977 + st.j, seed, 506);              // 깨진 모서리: 돌 넷 중 하나는 위 모서리 한 귀퉁이가 2px 깎였다
    if (chip < 0.25 && st.dy === 1 && st.dx <= 2) return 1;
    if (chip > 0.88 && st.dy <= 2 && st.dx === 1) return 1;
    if (st.dy === 1) return 2;                                      // 윗모서리 (빛을 받는다)
    if (st.dy === st.h - 1) return 3;                               // 아랫모서리 (그늘)
    if (st.dx === 1) return 4;                                      // 왼모서리 (빛이 왼쪽 위에서)
    const wet = valueNoise((x - st.dx) / 40, st.i / 3, seed + 77) > 0.68;   // 젖은 돌: 이웃 돌끼리 무리지어
    if (wet) return 5;
    const pit = hash2(Math.floor(x / 2), Math.floor(y / 2), seed + 507);   // 곰보: 2px 덩어리로 파인 자리 (어둡게)
    if (st.dy > 2 && st.dy < st.h - 2 && st.dx > 2 && hash2(st.i * 977 + st.j, seed, 508) < 0.35 && pit < 0.05) return 3;   // 돌 셋 중 하나만, 몇 개씩
    const h = hash2(st.i * 977 + st.j, seed, 505);
    return h < 0.3 ? 6 : h > 0.8 ? 7 : 0;                          // 돌마다 한 단 어둡게·밝게
  };
  const sh = shapeFn(bx, by, bw, bh, (x, y) => (inside(x, y) ? 1 : 0));
  const form = formBevel(sh, { width: 2, profile: 'round' });
  const bodies = [[0, 0], [6, -1], [7, 1], [5, -2], [1, -5], [2, 3], [3, -3], [4, 1]];   // M2-fix: 줄눈·윗모서리·아랫모서리를 한 단씩 더 벌렸다
  for (const [c, d] of bodies) {
    const part = shapeFn(bx, by, bw, bh, (x, y) => (inside(x, y) && cls(x, y) === c ? 1 : 0));
    paintSurface(L, part, form, { ramp, body: Math.max(0, Math.min(ramp.length - 1, base + d)), occ: 255, seed: seed + c }, { z });
  }
}

/** 실루엣 테두리: 단단한 칸이 빈 칸·발판 칸과 닿는 옆·아랫면 가장자리에 짙은 남색 1px (캐릭터 윤곽선과 같은 계열).
 *  밟는 윗면은 테두리 대신 밝은 판석 줄이 맡는다 (walkTops) */
function outlines(/** @type {any} */ L) {
  L.brush({ z: zS - 0.03, occ: 255, emis: 0 });
  const open = (/** @type {number} */ c, /** @type {number} */ r) => c >= 0 && r >= 0 && c < NC && r < NR && !isSolid(c, r);
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isSolid(c, r)) continue;
    const x0 = c * C, y0 = r * C, topOpen = open(c, r - 1);
    if (open(c - 1, r)) L.vline(x0, y0 + (topOpen ? 2 : 0), y0 + C - 1, OUTLINE[1]);
    if (open(c + 1, r)) L.vline(x0 + C - 1, y0 + (topOpen ? 2 : 0), y0 + C - 1, OUTLINE[1]);
    if (open(c, r + 1)) L.hline(x0, x0 + C - 1, y0 + C - 1, OUTLINE[1]);
  }
}

/** @param {any} L PixelBuf @param {boolean} planksOnly */
function paintRoom(L, planksOnly) {
  if (planksOnly) { for (const p of PLANKS) plankRun(L, p); return; }
  // (1) 건물 석조: 방 가장자리에 붙은 덩어리 (천장·옆벽·바닥)
  const shell = COMPS.filter((k) => k.edge);
  const inShell = new Set(shell.flatMap((k) => k.cells.map(([c, r]) => r * NC + c)));
  const shellShape = cellMask((c, r) => inShell.has(r * NC + c));
  const floorTop = Math.min(...shell.filter((k) => k.r1 === NR - 1).map((k) => k.r0)) * C;   // 바닥 윗면 (그림 px)
  shell.forEach((k, i) => {                              // 덩어리마다 따로 (단 높이가 다르다)
    const set = new Set(k.cells.map(([c, r]) => r * NC + c));
    masonry(L, (x, y) => set.has(Math.floor(y / C) * NC + Math.floor(x / C)), 3 + i * 11, zS,
      { box: [k.c0 * C, k.r0 * C, (k.c1 - k.c0 + 1) * C, (k.r1 - k.r0 + 1) * C] });
  });
  void shellShape;
  // 강철 뼈대: 기둥(씨앗 간격)이 벽돌 면을 구획으로 나누고, 구획마다 벽돌 / 리벳 철판 / 그을린 벽돌이 갈린다. 큰 덩어리엔 가로 보
  frameAndPlates(L, shell);
  // (바닥 배수 홈은 없다: 증기 분출구가 바닥 위에 놓인다)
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
      { ramp: STEEL, body: 4, pattern: patternOf('grain', { seed: 31 }), wear: 0.4, occ: 255, seed: 32 }, { z: zS - 0.012 });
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
  // (5) 밟는 윗면: 위가 빈 벽 칸의 윗줄은 모두 밝은 판석 (싸움 중에도 '여기 설 수 있다'가 읽히게, M2)
  walkTops(L);
  // (6) 가시 칸: 바닥에 파인 구덩이 (가시는 게임이 그 위에 그린다)
  spikePits(L);
  // (7) 방마다 다른 것 (방 이름의 씨앗으로 고른다): 무너진 구석, 관 다발, 방수포, 매단 철창, 벽 구멍
  for (const f of roomFeatures()) f(L, floorTop);
  crystals(L);                                                              // 보스방: 가장자리 바닥에만 수정 무리 (가운데 싸움판은 비운다)
  // (8) 등: 게임이 이 방에 놓는 전구 자리(room.json lamps) 그대로. 전선 + 갓 + 빛나는 전구
  for (const lm of ROOM.lamps) lamp(L, lm.x, lm.top, lm.bottom);
  for (const lm of ownLamps()) { lamp(L, lm.x, lm.top, lm.bottom); FEATURE_LIGHTS.push({ name: `own${lm.x}`, x: lm.x, y: lm.bottom - 8, color: LAMP_C, intensity: 2.1, radius: 280, kind: 'point', important: true }); }
  outlines(L);
  bakeOcclusion(L, { reach: 4, contact: 0.8, crevice: 0.6 });
}

/** 얼룩: 벽 몸통에 세로로 흘러내린 물 자국(어둡게)과 녹물(관 죔쇠 아래). 씨앗마다 자리가 다르다 */
function stains(/** @type {any} */ L, /** @type {Set<number>} */ inShell, /** @type {number} */ floorTop) {
  // M2-fix: 번진 물 자국·젖은 띠를 뺐다 (흐려 보였다). 젖은 기운은 masonry가 돌 단위로 한 단 어둡게 칠한다 (경계가 분명한 덩어리)
  void L; void inShell; void floorTop;
}

/** 위가 빈 벽 칸의 윗줄: 밟는 판석 4px (위를 보는 면, 앞 모서리는 닳아 밝다) + 바로 아래 그늘 1px */
function walkTops(/** @type {any} */ L) {
  const isTop = (/** @type {number} */ c, /** @type {number} */ r) => r > 0 && isSolid(c, r) && !isSolid(c, r - 1) && !'LRUD'.includes(at(c, r - 1));
  const cap = shapeFn(0, 0, RW, RH, (x, y) => (isTop(Math.floor(x / C), Math.floor(y / C)) && y % C < 4 ? 1 : 0));
  paintSurface(L, cap, formPlane({ origin: [0, 0], pitch: 62 }),
    { ramp: STEEL, body: 6, pattern: patternOf('boards', { along: 'u', cell: 9, jitter: 0.6, seed: 5 + RS }), wear: 0.3, vary: 0.2, occ: 255, seed: 13 + RS }, { z: zS - 0.014 });
  L.brush({ z: zS - 0.014, occ: 255 });
  for (let r = 1; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isTop(c, r)) continue;
    const y = r * C;
    for (let x = c * C; x < c * C + C; x++) {
      L.put(x, y + 4, STEEL[1]);                                                          // 철판 밑 그늘
      L.put(x, y, STEEL[hash2(x, y, 41 + RS) < 0.1 ? 8 : 7]);                              // 닳아 밝은 앞 모서리 (밟는 줄)
    }
    if (!isTop(c - 1, r)) { L.put(c * C, y, STEEL[4]); L.put(c * C, y + 1, STEEL[4]); }   // 끝 모서리
    if (!isTop(c + 1, r)) { L.put(c * C + C - 1, y, STEEL[4]); L.put(c * C + C - 1, y + 1, STEEL[4]); }
    for (let x = c * C + 3 + Math.floor(hash2(c, r, 42 + RS) * 6); x < c * C + C - 2; x += 6 + Math.floor(hash2(x, r, 43 + RS) * 5)) L.put(x, y + 2, STEEL[3]);   // 미끄럼 막이 돌기 (드문드문)
  }
}

/** 가시 칸(^): 바닥에 파인 얕은 구덩이. 안쪽 벽은 어둡고, 바닥에 녹슨 쇠판 */
function spikePits(/** @type {any} */ L) {
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (ROWS[r][c] !== '^') continue;
    const pit = shapeRect(c * C, r * C + 6, C, C - 6);
    paintSurface(L, pit, formBevel(pit, { width: 2, profile: 'chamfer' }), { ramp: STONE, body: 2, pattern: patternOf('courses', { cell: 6, seed: 44 + RS }), occ: 255, seed: 45 + RS + c }, { z: zS + 0.006 });
    L.brush({ z: zS + 0.004, occ: 255 });
    L.rect(c * C, r * C + C - 5, C, 5, IRON[2]); L.hline(c * C, c * C + C - 1, r * C + C - 5, IRON[4]);
  }
}

/** 방마다 다른 것: 방 씨앗으로 다섯 가운데 둘~셋을 고른다 (같은 방은 다시 구워도 같다) */
function roomFeatures() {
  const all = [];
  const order = all.map((f, i) => [hash2(i, RS, 101), f]).sort((a, b) => /** @type {number} */ (a[0]) - /** @type {number} */ (b[0])).map((p) => p[1]);
  return order.slice(0, 0);
}
/** 바닥 수정 무리: 위가 빈 바닥 칸 가운데 방 양 끝 30% 안에서 씨앗으로 몇 곳, 곳마다 조각 3~5개 (왼쪽 면 밝게, 오른쪽 면 어둡게, 1px 테두리) */
function crystals(/** @type {any} */ L) {
  const spots = [];
  for (let c = 1; c < NC - 1; c++) for (let r = 1; r < NR - 1; r++) {
    if (at(c, r) !== '.' || !isSolid(c, r + 1) || at(c, r + 1) === '^') continue;
    const u = c / NC;
    if (u > 0.3 && u < 0.7) continue;
    if (DOORS.includes(at(c - 1, r)) || DOORS.includes(at(c + 1, r))) continue;
    spots.push([c, r]);
  }
  spots.sort((a, b) => hash2(a[0], a[1], RS + 901) - hash2(b[0], b[1], RS + 901));
  const used = [];
  for (const [c, r] of spots) {
    if (used.length >= 4) break;
    if (used.some(([uc]) => Math.abs(uc - c) < 5)) continue;
    used.push([c, r]);
    const fy = (r + 1) * C, cx = c * C + 15, n = 3 + Math.floor(hash2(c, r, 902) * 3);
    L.brush({ z: Z.PROP + 0.006, occ: 255, emis: 35 });                     // 아주 옅게 빛난다 (어두운 진홍 위에서 읽히게)
    for (let k = 0; k < n; k++) {
      const big = k === 1, h = big ? 32 + Math.round(hash2(c, k, 903) * 10) : 12 + Math.round(hash2(c, k, 904) * 12);
      const w = big ? 11 : 6 + Math.round(hash2(c, k, 905) * 3), bx = cx + (k - (n - 1) / 2) * 8 + Math.round((hash2(c, k, 906) - 0.5) * 4);
      const lean = Math.round((hash2(c, k, 907) - 0.5) * (big ? 4 : 8));
      for (let y = 0; y < h; y++) {
        const t = y / h, half = Math.max(0, Math.round((w / 2) * (1 - t))), mid = bx + Math.round(lean * t);
        const yy = fy - 1 - y;
        for (let x = mid - half - 1; x <= mid + half + 1; x++) {
          if (x < mid - half || x > mid + half) { L.put(x, yy, OUTLINE[0]); continue; }
          L.put(x, yy, x === mid - half ? CRYST[4] : x < mid ? CRYST[3] : x === mid ? CRYST[2] : CRYST[1]);
        }
      }
      L.put(bx + lean, fy - 1 - h, OUTLINE[0]);
    }
  }
  L.brush({ emis: 0 });
}
/** 바닥 위 빈 칸이 이어진 구간 [시작 칸, 끝 칸] (바닥 줄 = floorTop) */
function floorRuns(/** @type {number} */ floorTop) {
  const r = Math.floor(floorTop / C) - 1, out = [];
  let c = 1;
  while (c < NC - 1) {
    if (at(c, r) !== '.' || !isSolid(c, r + 1)) { c++; continue; }
    let e = c; while (e + 1 < NC - 1 && at(e + 1, r) === '.' && isSolid(e + 1, r + 1)) e++;
    out.push([c, e]); c = e + 1;
  }
  return out;
}
/** 무너진 구석: 벽에 붙은 바닥에 깨진 돌 무더기 (높이 8~12px = 게임 16~24px, 밟는 판이 아니라 바닥에 놓인 잔해) */
function rubbleCorner(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const runs = floorRuns(floorTop).filter(([a, b]) => b - a >= 4);
  if (!runs.length) return;
  const [a, b] = runs[Math.floor(hash2(RS, 1, 111) * runs.length)];
  const left = hash2(RS, 2, 111) < 0.5, w = 44 + Math.round(hash2(RS, 3, 111) * 30);
  const x0 = left ? a * C : (b + 1) * C - w;
  const hgt = 8 + Math.round(hash2(RS, 4, 111) * 4);
  const pile = shapeFn(x0, floorTop - hgt - 2, w, hgt + 2, (x, y) => {
    const u = (x - x0) / w, edge = left ? 1 - u : u;                                       // 벽 쪽이 높다
    const top = floorTop - Math.round(hgt * Math.pow(Math.max(0, edge), 0.7) * (0.75 + 0.5 * valueNoise(x / 5, 0, 112 + RS)));
    return y >= top && y < floorTop ? 1 : 0;
  });
  paintSurface(L, pile, formRelief({ shape: pile, round: 3, bumps: [[0.2, 2], [0.5, 1]], seed: 113 + RS }), { ramp: STONE, body: 5, pattern: patternOf('grain', { seed: 114 + RS }), wear: 0.5, vary: 0.4, occ: 255, seed: 115 + RS }, { z: Z.PROP + 0.004 });
  L.brush({ z: Z.PROP, occ: 255 });                                                          // 굴러 나온 돌 몇 개
  for (let i = 0; i < 3; i++) {
    const sx = left ? x0 + w + 4 + Math.round(hash2(i, RS, 116) * 20) : x0 - 8 - Math.round(hash2(i, RS, 116) * 20), sw = 3 + Math.round(hash2(i, RS, 117) * 3);
    L.rect(sx, floorTop - 2, sw, 2, STONE[4]); L.rect(sx, floorTop - 3, sw - 1, 1, STONE[6]);
  }
  for (let i = 0; i < 2; i++) {                                                               // 부서진 각목 하나
    const bx = x0 + Math.round(w * (0.3 + 0.3 * i)), by = floorTop - hgt + 2 + i * 3;
    for (let k = 0; k < 16; k++) L.put(bx + k, by + Math.round(k * (left ? 0.35 : -0.35)), WOOD[3 + (k & 1)]);
  }
}
/** 관 다발: 오른쪽(또는 왼쪽) 벽 안쪽을 따라 천장에서 바닥까지 내려오는 관 두셋, 죔쇠로 벽에 붙는다. 문 위에서 꺾인다 */
function pipeBundle(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const right = hash2(RS, 1, 121) < 0.7, n = 2 + (hash2(RS, 2, 121) < 0.5 ? 1 : 0);
  const side = right ? 'R' : 'L', dc = doorCells(side);
  const bot = dc.length ? Math.min(...dc.map((p) => p[1])) * C - 12 : floorTop;
  const top = C;
  for (let i = 0; i < n; i++) {
    const pw = i === 0 ? 7 : 4 + (i & 1);
    const px = right ? RW - C - 3 - (i === 0 ? 7 : 7 + 3 + (pw + 2) * i) : C + 9 + (pw + 3) * i;
    const end = bot - i * 6;
    paintSurface(L, shapeRect(px, top, pw, end - top), formRound({ of: 'cylinder', box: [px, top, pw, end - top] }),
      { ramp: i === 1 ? IRON : STEEL, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.35, seed: 122 + i + RS }), wear: 0.45, occ: 0, seed: 123 + i + RS }, { z: Z.PROP + 0.002 * i });
    L.brush({ z: Z.PROP - 0.004, occ: 0 });
    L.rect(px - 1, end - 3, pw + 2, 3, STEEL[4]);                                             // 관 끝 플랜지
    for (let y = top + 22 + Math.round(hash2(i, RS, 124) * 30); y < end - 10; y += 54 + Math.round(hash2(y, RS, 125) * 30)) L.rect(px - 1, y, pw + 2, 2, IRON[5]);
  }
  { const gx = right ? RW - C - 3 - 7 - 4 : C + 9 + 3, gy = top + 60 + Math.round(hash2(RS, 3, 121) * 60);   // 압력계 (관 첫째에 붙은 둥근 판)
    L.brush({ z: Z.PROP - 0.006, occ: 0 });
    for (let yy = -4; yy <= 4; yy++) for (let xx = -4; xx <= 4; xx++) { const d = Math.hypot(xx, yy); if (d <= 4.3) L.put(gx + xx, gy + yy, d > 3.2 ? STEEL[2] : PAINT[3]); }
    L.put(gx, gy, STEEL[0]); L.put(gx + 1, gy - 1, STEEL[0]); L.put(gx + 2, gy - 2, EMBER[1]); }
  // 녹물: 관 끝 아래 벽·바닥에 번진 자국
  L.brush({ z: zS - 0.003, occ: 255 });
  for (let k = 0; k < 10; k++) { const rx = (right ? RW - C - 20 : C + 6) + Math.round(hash2(k, RS, 126) * 14); if (isSolid(Math.floor(rx / C), Math.floor((floorTop + 6) / C))) L.rect(rx, floorTop + 5, 2, 2 + Math.round(hash2(k, RS, 127) * 5), RUST[2]); }
}
/** 방수포: 천장 관에 매단 낡은 천 한 장 (주름 = 세로 골, 아래 끝은 해져 들쭉날쭉) */
function tarp(/** @type {any} */ L) {
  const runs = [];
  for (let c = 2; c < NC - 6; c++) if (isSolid(c, 0) && !isSolid(c, 1) && !isSolid(c + 3, 1) && !ROOM.lamps.some((/** @type {any} */ l) => Math.abs(l.x - (c + 2) * C) < 50)) runs.push(c);
  if (!runs.length) return;
  const c = runs[Math.floor(hash2(RS, 1, 131) * runs.length)];
  const x0 = c * C + 4, w = 46 + Math.round(hash2(RS, 2, 131) * 26), y0 = C + 6, h = 30 + Math.round(hash2(RS, 3, 131) * 18);
  const sh = shapeFn(x0, y0, w, h, (x, y) => {
    const u = (x - x0) / w, hang = h * (0.55 + 0.45 * Math.sin(Math.PI * u)) - 6 * valueNoise(x / 4, 0, 132 + RS);
    return y - y0 < hang ? 1 : 0;
  });
  paintSurface(L, sh, formRidged(formFlat({ origin: [x0, y0] }), { along: 'u', period: 9, profile: 'round', jitter: 0.5, seed: 133 + RS }),
    { ramp: TARP, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.35, seed: 134 + RS }), wear: 0.35, occ: 0, seed: 135 + RS }, { z: Z.PROP + 0.006 });
  L.brush({ z: Z.PROP + 0.004, occ: 0 });
  for (let x = x0 + 3; x < x0 + w - 2; x += 11) { L.rect(x, y0 - 1, 3, 2, IRON[4]); L.vline(x + 1, C, y0, STEEL[2]); }   // 고리와 끈
}
/** 매단 쇠창살 우리: 천장에서 쇠줄로 내려온 작은 우리 (감옥 구역) */
function cage(/** @type {any} */ L) {
  const cs = [];
  for (let c = 3; c < NC - 3; c++) if (isSolid(c, 0) && !isSolid(c, 1) && !isSolid(c, 2) && at(c, 2) === '.' && at(c, 3) === '.' && !ROOM.lamps.some((/** @type {any} */ l) => Math.abs(l.x - c * C) < 60)) cs.push(c);
  if (!cs.length) return;
  const c = cs[Math.floor(hash2(RS, 1, 141) * cs.length)];
  const x = c * C + 6, w = 16, top = C + 16 + Math.round(hash2(RS, 2, 141) * 10), h = 22;
  chain(L, x + w / 2, C, top);
  const body = shapeRect(x, top, w, h);
  paintSurface(L, body, formRound({ of: 'cylinder', box: [x, top, w, h] }), { ramp: IRON, body: 2, occ: 0, seed: 142 + RS }, { z: Z.PROP + 0.01 });
  L.brush({ z: Z.PROP + 0.006, occ: 0 });
  for (let k = 0; k < 6; k++) L.rect(x + 1 + k * 3 - (k > 2 ? 1 : 0), top + 2, 1, h - 3, k === 0 || k === 5 ? IRON[3] : IRON[1]);
  L.vline(x + 2, top + 3, top + h - 2, STEEL[1]); L.vline(x + w - 3, top + 3, top + h - 2, STEEL[1]);
  L.rect(x - 1, top, w + 2, 3, IRON[4]); L.rect(x - 1, top + h - 2, w + 2, 3, IRON[3]);
  for (let k = 0; k < w + 2; k += 3) L.put(x - 1 + k, top, IRON[6]);
  L.rect(x + 4, top + h + 1, 8, 2, IRON[2]);                                                   // 바닥판 밑 쇠 꼭지
}
/** 벽 구멍: 옆벽이나 천장 몸통 한 곳의 돌이 빠져 안쪽 어둠이 보이고, 둘레에 깨진 벽돌 */
function breach(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const spots = [];
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isSolid(c, r) || r * C >= floorTop - C) continue;
    const thick = isSolid(c - 1, r) || isSolid(c + 1, r) || c === 0 || c === NC - 1;
    if (thick && (c === 0 || c === NC - 1 || r === 0) && !doorCells('L').concat(doorCells('R')).some(([dc, dr]) => Math.abs(dr - r) < 2 && Math.abs(dc - c) < 2)) spots.push([c, r]);
  }
  if (!spots.length) return;
  const [c, r] = spots[Math.floor(hash2(RS, 1, 151) * spots.length)];
  const cx = c * C + C / 2, cy = r * C + C / 2 + (r === 0 ? 4 : 0), rx = 6 + Math.round(hash2(RS, 2, 151) * 2), ry = 5 + Math.round(hash2(RS, 3, 151) * 2);
  const hole = shapeFn(cx - rx - 4, cy - ry - 4, 2 * rx + 8, 2 * ry + 8, (x, y) => (Math.hypot((x - cx) / rx, (y - cy) / ry) < 0.85 + 0.3 * valueNoise(x / 3, y / 3, 152 + RS) ? 1 : 0));
  paintSurface(L, hole, formBevel(hole, { width: 3, profile: 'groove' }), { ramp: STONE, body: 1, occ: 255, seed: 153 + RS }, { z: zS - 0.006 });
  L.brush({ z: zS - 0.007, occ: 255 });
  for (let a = 0; a < 14; a++) {                                                                // 둘레 깨진 벽돌
    const t = a / 14 * Math.PI * 2 + hash2(a, RS, 154);
    const bx = Math.round(cx + Math.cos(t) * (rx + 2)), by = Math.round(cy + Math.sin(t) * (ry + 2));
    if (hash2(a, RS, 155) < 0.6) { L.rect(bx - 1, by - 1, 3, 2, BRICK[3]); L.put(bx - 1, by - 1, BRICK[4]); }
  }
  L.rect(cx - 2, cy + ry - 3, 5, 2, STONE[0]);
}

/** 공장 등 (M3a): 게임이 공장 방에는 전구 자리를 주지 않아 장면이 천장 등을 단다. 천장 아래 빈 칸 셋 이상인 자리,
 *  서로 8칸 이상 떨어지게, 방 너비 16칸마다 하나 정도. 줄 길이는 등마다 다르다 (같은 간격·같은 높이 금지) */
function ownLamps() {
  if (ROOM.lamps.length || true) return [];                                 // 보스방: 매단 등 없음 (예고·이펙트가 읽히게)
  const want = Math.max(2, Math.round(NC / 14)), out = [];
  const cand = [];
  for (let c = 2; c < NC - 2; c++) if (isSolid(c, 0) && [1, 2, 3, 4, 5].every((k) => at(c, k) === '.')) cand.push(c);
  cand.sort((a, b) => hash2(a, RS, 801) - hash2(b, RS, 801));
  for (const c of cand) {
    if (out.length >= want) break;
    if (out.some((l) => Math.abs(l.c - c) < 8)) continue;
    const drop = 26 + Math.round(hash2(c, RS, 802) * 22);
    out.push({ c, x: c * C + 15, top: C, bottom: C + drop });
  }
  return out;
}
/** 용광로·화로 빛 (장면이 그리며 더한다: 그림 자리와 빛 자리가 같다) */
const FEATURE_LIGHTS = /** @type {any[]} */ ([]);

/** 강철 뼈대와 구획 (M3a): 기둥은 방 전체에 씨앗 간격(140~260px)으로 서고, 벽돌 덩어리를 지나는 곳에만 보인다.
 *  기둥 사이 구획마다 그대로 벽돌 / 리벳 철판 / 그을린 덧댄 벽돌이 갈린다 (큰 면에 크게 다른 구획: 같은 벽돌이 넓게 되풀이되지 않게).
 *  높이 4칸·너비 5칸 이상 덩어리는 가운데 높이에 가로 보 한 줄. */
function frameAndPlates(/** @type {any} */ L, /** @type {any[]} */ shell) {
  const cols = [];
  for (let x = 120 + Math.round(hash2(RS, 1, 601) * 70); x < RW - 20; x += 260 + Math.round(hash2(x, RS, 602) * 140)) cols.push(x);
  const bays = [[0, cols[0] ?? RW], ...cols.map((x, i) => [x + 8, cols[i + 1] ?? RW])];
  shell.forEach((k, ki) => {
    const set = new Set(k.cells.map(([c, r]) => r * NC + c));
    const inK = (/** @type {number} */ x, /** @type {number} */ y) => set.has(Math.floor(y / C) * NC + Math.floor(x / C));
    const kx = k.c0 * C, ky = k.r0 * C, kw = (k.c1 - k.c0 + 1) * C, kh = (k.r1 - k.r0 + 1) * C;
    // 구획 채우기 (기둥보다 먼저: 기둥이 앞)
    bays.forEach(([b0, b1], bi) => {
      const x0 = Math.max(b0, kx), x1 = Math.min(b1, kx + kw);
      if (x1 - x0 < 24) return;
      let n = 0; for (let x = x0; x < x1; x += C) for (let y = ky; y < ky + kh; y += C) if (inK(x, y)) n++;
      const roll = hash2(bi * 31 + ki, RS, 603);
      if (n >= 4 && roll < 0.0) plates(L, (x, y) => x >= x0 && x < x1 && inK(x, y), [x0, ky, x1 - x0, kh], bi * 7 + ki);
      else if (n >= 3 && roll < 0.22) masonry(L, (x, y) => x >= x0 && x < x1 && inK(x, y), 70 + bi * 5 + ki, zS - 0.004,
        { ramp: BRICK, body: 4, hMin: 6, hMax: 7, wMin: 14, wMax: 22, box: [x0, ky, x1 - x0, kh] });
    });
    // 가로 보
    if (k.r1 - k.r0 >= 3 && k.c1 - k.c0 >= 4) {
      const by = ky + Math.round((k.r1 - k.r0) / 2) * C - 3;
      girder(L, (x, y) => inK(x, y) && inK(x, by + 8), [kx, by, kw, 6], false, 610 + ki);
    }
    // 기둥
    for (const cx of cols) {
      if (cx + 8 <= kx || cx >= kx + kw) continue;
      girder(L, (x, y) => inK(x, y), [cx, ky, 8, kh], true, 620 + cx);
    }
  });
}
/** I형 강: 세로면 앞 모서리(왼쪽, 빛을 받는다) 1px 밝게·오른쪽 1px 어둡게, 웹 위 리벳. 가로면 위·아래 모서리 */
function girder(/** @type {any} */ L, /** @type {(x: number, y: number) => boolean} */ inside, /** @type {number[]} */ box, /** @type {boolean} */ vertical, /** @type {number} */ seed) {
  const [x, y, w, h] = box;
  const sh = shapeFn(x, y, w, h, (px, py) => (inside(px, py) ? 1 : 0));
  paintSurface(L, sh, formBevel(sh, { width: 2, profile: 'bevel' }), { ramp: STEEL, body: 4, wear: 0.3, occ: 255, seed }, { z: zS - 0.008 });
  L.brush({ z: zS - 0.01, occ: 255 });
  if (vertical) {
    for (let py = y; py < y + h; py++) {
      if (!inside(x, py)) continue;
      L.put(x, py, STEEL[6]); L.put(x + 1, py, STEEL[5]); L.put(x + w - 1, py, STEEL[1]); L.put(x + w - 2, py, STEEL[2]);
    }
    let py = y + 4 + Math.floor(hash2(seed, RS, 1) * 6);
    while (py < y + h - 3) { if (inside(x + 3, py)) { L.put(x + 3, py, STEEL[7]); L.put(x + 4, py + 1, STEEL[1]); } py += 9 + Math.floor(hash2(py, seed, 2) * 6); }
  } else {
    for (let px = x; px < x + w; px++) {
      if (!inside(px, y + 2)) continue;
      L.put(px, y, STEEL[6]); L.put(px, y + h - 1, STEEL[1]);
    }
    let px = x + 5 + Math.floor(hash2(seed, RS, 3) * 8);
    while (px < x + w - 3) { if (inside(px, y + 2)) L.put(px, y + 2, STEEL[7]); px += 11 + Math.floor(hash2(px, seed, 4) * 8); }
  }
}
/** 리벳 철판 구획: 판(높이 14~30px, 폭 30~60px)을 벽돌처럼 어긋나게 쌓는다. 판마다 한 단 다른 바탕, 이음줄 1px 어둡게 + 윗·왼 모서리 1px 밝게,
 *  아랫모서리 그늘, 판 왼쪽 위·아래 귀퉁이에 리벳 (줄로 늘어서지 않게), 판 하나는 녹물 한 줄 */
function plates(/** @type {any} */ L, /** @type {(x: number, y: number) => boolean} */ inside, /** @type {number[]} */ box, /** @type {number} */ seed) {
  const [bx, by, bw, bh] = box;
  const at = stoneLayout(seed * 13 + RS, 14, 30, 30, 60);
  const cls = (/** @type {number} */ x, /** @type {number} */ y) => {
    const st = at(x, y);
    if (st.dy === 0 || st.dx === 0) return 1;
    if ((st.dx === 3 || st.dx === 4) && (st.dy === 3 || st.dy === st.h - 4)) return st.dx === 3 ? 6 : 3;   // 리벳 (밝은 머리 + 오른쪽 그늘)
    if (st.dy === 1 || st.dx === 1) return 2;
    if (st.dy === st.h - 1) return 3;
    const t = hash2(st.i * 977 + st.j, seed, 641);
    return t < 0.33 ? 4 : t > 0.75 ? 5 : 0;
  };
  const sh = shapeFn(bx, by, bw, bh, (x, y) => (inside(x, y) ? 1 : 0));
  const form = formBevel(sh, { width: 2, profile: 'round' });
  for (const [c, d] of [[0, 0], [4, -1], [5, 1], [1, -3], [2, 2], [3, -2], [6, 3]]) {
    const part = shapeFn(bx, by, bw, bh, (x, y) => (inside(x, y) && cls(x, y) === c ? 1 : 0));
    paintSurface(L, part, form, { ramp: PLATE, body: 3 + d, occ: 255, seed: seed + c }, { z: zS - 0.005 });
  }
  const rx = bx + 6 + Math.floor(hash2(seed, RS, 637) * Math.max(1, bw - 14)), ry = by + 6;   // 녹물: 위에서 흘러내린 2px 줄 하나
  L.brush({ z: zS - 0.0065, occ: 255 });
  for (let y = ry; y < ry + 14 + Math.floor(hash2(seed, RS, 638) * 16); y++) if (inside(rx, y) && inside(rx + 1, y)) { L.put(rx, y, RUST[2]); L.put(rx + 1, y, RUST[1]); }
}
/** 바닥 용광로 (빛을 낸다): 바닥 구간 한쪽 끝에 낮은 벽돌 화로, 아치 입 안에 불, 쇠 띠, 위로 연도관이 천장까지 */
function furnace(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const r = Math.floor(floorTop / C) - 1;
  const runs = floorRuns(floorTop).filter(([a, b]) => b - a >= 4 && at(a, r - 1) === '.' && at(b, r - 1) === '.');
  if (!runs.length) return;
  const [a, b] = runs[Math.floor(hash2(RS, 1, 701) * runs.length)];
  const left = hash2(RS, 2, 701) < 0.5, w = 50 + Math.round(hash2(RS, 3, 701) * 16), h = 38 + Math.round(hash2(RS, 4, 701) * 8);
  const x0 = left ? a * C + 6 : (b + 1) * C - w - 6, y0 = floorTop - h;
  const mw = 18 + Math.round(hash2(RS, 5, 701) * 6), mh = 14, mx = x0 + Math.round((w - mw) / 2), my = floorTop - mh - 4;
  const mouth = (/** @type {number} */ x, /** @type {number} */ y) => x >= mx && x < mx + mw && y >= my && y < floorTop - 4
    && (y >= my + 6 || Math.hypot((x - mx - mw / 2) / (mw / 2), (my + 6 - y) / 6) < 1);                 // 아치 입
  const inBody = (/** @type {number} */ x, /** @type {number} */ y) => x >= x0 && x < x0 + w && y < floorTop && y - y0 >= Math.max(0, 6 - Math.min(x - x0, x0 + w - 1 - x));   // 위 모서리를 깎은 덩어리
  masonry(L, (x, y) => inBody(x, y) && !mouth(x, y), 711, Z.PROP + 0.006, { ramp: BRICK, body: 4, hMin: 4, hMax: 5, wMin: 7, wMax: 11, box: [x0, y0, w, h] });
  paintSurface(L, shapeRect(x0 - 1, y0 + 8, w + 2, 3), formBevel(shapeRect(x0 - 1, y0 + 8, w + 2, 3), { width: 1, profile: 'bevel' }), { ramp: IRON, body: 4, occ: 255, seed: 712 }, { z: Z.PROP + 0.004 });
  L.brush({ z: Z.PROP + 0.002, occ: 255, emis: 120 });                                           // 불: 아래가 가장 밝다
  for (let y = my; y < floorTop - 4; y++) for (let x = mx; x < mx + mw; x++) if (mouth(x, y)) {
    const t = (y - my) / (floorTop - 4 - my), flick = valueNoise(x / 3, y / 4, 713 + RS);
    L.put(x, y, EMBER[Math.min(5, Math.max(1, Math.round(1 + t * 3 + (flick - 0.5) * 2)))]);
  }
  L.brush({ z: Z.PROP, occ: 255, emis: 0 });                                                      // 화구 쇠살 셋, 문턱
  for (let k = 1; k < 4; k++) L.vline(mx + Math.round(mw * k / 4), my + 3, floorTop - 5, STEEL[1]);
  L.rect(mx - 2, floorTop - 4, mw + 4, 2, IRON[3]); L.hline(mx - 2, mx + mw + 1, floorTop - 4, IRON[5]);
  const fx = x0 + Math.round(w * (left ? 0.7 : 0.3)) - 4, col = Math.floor(fx / C), top = (Math.max(solidAbove(col, r), 0) + 1) * C;   // 연도관
  if (y0 - top >= 3 * C) {                                                   // 천장이 멀면 짧은 굴뚝과 갓 (방 가운데 빈 칸을 가리지 않게)
    const sh = 14;
    paintSurface(L, shapeRect(fx, y0 - sh, 9, sh), formRound({ of: 'cylinder', box: [fx, y0 - sh, 9, sh] }), { ramp: STEEL, body: 3, wear: 0.4, occ: 0, seed: 717 }, { z: Z.PROP + 0.008 });
    L.brush({ z: Z.PROP + 0.007, occ: 0 });
    L.rect(fx - 3, y0 - sh - 3, 15, 3, IRON[3]); L.hline(fx - 3, fx + 11, y0 - sh - 3, IRON[5]); L.hline(fx - 3, fx + 11, y0 - sh - 1, OUTLINE[1]);
  } else if (y0 - top > 10) {
    paintSurface(L, shapeRect(fx, top, 9, y0 - top), formRound({ of: 'cylinder', box: [fx, top, 9, y0 - top] }), { ramp: STEEL, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: 714 }), wear: 0.4, occ: 0, seed: 715 }, { z: Z.PROP + 0.008 });
    L.brush({ z: Z.PROP + 0.007, occ: 0 });
    for (let y = top + 18 + Math.round(hash2(RS, 6, 701) * 20); y < y0 - 6; y += 40 + Math.round(hash2(y, RS, 716) * 24)) L.rect(fx - 1, y, 11, 2, IRON[4]);
  }
  FEATURE_LIGHTS.push({ name: 'furnace', x: mx + mw / 2, y: floorTop - 9, color: FURN_C, intensity: 1.7, radius: 150, kind: 'point', important: true });
}
/** 크레인 사슬 갈고리: 천장에서 내려온 사슬 끝에 도르래 덩이와 갈고리 (높이·자리는 씨앗) */
function craneHook(/** @type {any} */ L) {
  const cs = [];
  for (let c = 3; c < NC - 3; c++) if (isSolid(c, 0) && [1, 2, 3, 4].every((k) => at(c, k) === '.') && !ROOM.lamps.some((/** @type {any} */ l) => Math.abs(l.x - c * C) < 70)) cs.push(c);
  if (!cs.length) return;
  const c = cs[Math.floor(hash2(RS, 1, 721) * cs.length)];
  const x = c * C + 15, bot = C + 34 + Math.round(hash2(RS, 2, 721) * 40);
  chain(L, x, C, bot);
  const blk = shapeRect(x - 5, bot, 11, 9);
  paintSurface(L, blk, formBevel(blk, { width: 2, profile: 'bevel' }), { ramp: PAINT, body: 2, wear: 0.5, occ: 0, seed: 722 }, { z: Z.PROP + 0.004 });
  L.brush({ z: Z.PROP + 0.002, occ: 0 });
  L.rect(x - 1, bot + 3, 3, 3, STEEL[1]);                                                          // 도르래 축
  const hook = [[0, 9], [0, 10], [0, 11], [0, 12], [0, 13], [1, 14], [2, 15], [3, 15], [4, 14], [5, 13], [5, 12], [-1, 13], [-1, 14], [0, 15], [1, 16], [2, 16], [3, 16], [4, 16], [5, 15]];
  for (const [dx, dy] of hook) L.put(x + dx, bot + dy, dy > 14 ? STEEL[2] : dx === 0 || dx === -1 ? STEEL[6] : STEEL[4]);
}
/** 슬래그 더미: 바닥 구석의 굳은 쇳물 덩이 (어둡고 거칠다), 갈라진 틈에 불씨 몇 점 (빛을 낸다, 작게) */
function slagHeap(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const runs = floorRuns(floorTop).filter(([a, b]) => b - a >= 3);
  if (!runs.length) return;
  const [a, b] = runs[Math.floor(hash2(RS, 1, 731) * runs.length)];
  const left = hash2(RS, 2, 731) >= 0.5, w = 40 + Math.round(hash2(RS, 3, 731) * 26), hgt = 7 + Math.round(hash2(RS, 4, 731) * 4);
  const x0 = left ? a * C : (b + 1) * C - w;
  const inPile = (/** @type {number} */ x, /** @type {number} */ y) => {
    const u = (x - x0) / w, bump = Math.sin(Math.PI * u) * (0.7 + 0.5 * valueNoise(x / 6, 0, 732 + RS));
    return x >= x0 && x < x0 + w && y >= floorTop - Math.round(hgt * bump) && y < floorTop;
  };
  const pile = shapeFn(x0, floorTop - hgt - 2, w, hgt + 2, (x, y) => (inPile(x, y) ? 1 : 0));
  paintSurface(L, pile, formRelief({ shape: pile, round: 3, bumps: [[0.25, 2], [0.5, 1]], seed: 733 + RS }), { ramp: IRON, body: 2, pattern: patternOf('grain', { seed: 734 + RS }), wear: 0.3, occ: 255, seed: 735 + RS }, { z: Z.PROP + 0.004 });
  L.brush({ z: Z.PROP + 0.002, occ: 255, emis: 90 });
  for (let i = 0; i < 4; i++) {
    const ex = x0 + 8 + Math.round(hash2(i, RS, 736) * (w - 16)), ey = floorTop - 2 - Math.round(hash2(i, RS, 737) * (hgt * 0.5));
    if (!inPile(ex, ey)) continue;
    L.rect(ex, ey, 2, 1, EMBER[i === 0 ? 3 : 2]); if (i === 0) L.put(ex + 1, ey - 1, EMBER[2]);
  }
  L.brush({ emis: 0 });
}
/** 벽 환기 덧문: 두꺼운 벽 한 곳에 쇠틀 + 비스듬한 날개 (안쪽은 어둡다) */
function wallVent(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const spots = [];
  for (let r = 1; r < NR - 1; r++) for (let c = 0; c < NC; c++) {
    if (!isSolid(c, r) || r * C >= floorTop - C) continue;
    if ((c === 0 || c === NC - 1 || isSolid(c - 1, r) && isSolid(c + 1, r)) && isSolid(c, r - 1) && isSolid(c, r + 1)
      && !doorCells('L').concat(doorCells('R')).some(([dc, dr]) => Math.abs(dr - r) < 2 && Math.abs(dc - c) < 2)) spots.push([c, r]);
  }
  if (!spots.length) return;
  const [c, r] = spots[Math.floor(hash2(RS, 1, 741) * spots.length)];
  const vw = 20, vh = 18, x = c * C + Math.round((C - vw) / 2), y = r * C + 6;
  const fr = shapeRect(x, y, vw, vh);
  paintSurface(L, fr, formBevel(fr, { width: 2, profile: 'bevel' }), { ramp: PLATE, body: 5, occ: 255, seed: 742 }, { z: zS - 0.012 });
  L.brush({ z: zS - 0.014, occ: 255 });
  L.rect(x + 2, y + 2, vw - 4, vh - 4, STEEL[0]);
  for (let yy = y + 3; yy < y + vh - 3; yy += 3) { L.hline(x + 2, x + vw - 3, yy, STEEL[4]); L.hline(x + 2, x + vw - 3, yy + 1, STEEL[2]); }
  for (const [dx, dy] of [[1, 1], [vw - 2, 1], [1, vh - 2], [vw - 2, vh - 2]]) L.put(x + dx, y + dy, PLATE[7]);
}

/** 천장 아랫면에 죔쇠로 붙은 쇠 관: 이음매 띠, 녹물 자국, 밸브 바퀴 하나 */
function pipeRun(/** @type {any} */ L, /** @type {number} */ x0, /** @type {number} */ x1, /** @type {number} */ y) {
  const ph = 6;
  paintSurface(L, shapeRect(x0, y, x1 - x0, ph), formRound({ of: 'cylinderX', box: [x0, y, x1 - x0, ph] }),
    { ramp: STEEL, body: 3, pattern: patternOf('streaks', { along: 'u', amount: 0.25, seed: 71 }), wear: { amount: 0.45 }, occ: 0, seed: 72 }, { z: Z.PROP });
  L.brush({ z: Z.PROP - 0.004, occ: 0 });
  let i = 0;
  for (let x = x0 + 40 + Math.round(hash2(1, RS, 71) * 20); x < x1 - 8; x += 70 + Math.round(hash2(i++, RS, 71) * 70)) {
    L.rect(x, y - 1, 3, ph + 2, IRON[3]); L.put(x, y - 1, IRON[5]);                        // 이음매 띠
    L.rect(x + 1, y - 2, 1, 1, STEEL[1]);                                                  // 천장에 박은 죔쇠
  }
  const vx = Math.round(x0 + (x1 - x0) * (0.3 + 0.4 * hash2(RS, 2, 72)));                                            // 밸브 바퀴
  L.rect(vx - 1, y + ph, 3, 3, STEEL[2]);
  for (const [dx, dy] of [[-3, 3], [-2, 2], [-1, 2], [0, 2], [1, 2], [2, 2], [3, 3], [-3, 4], [3, 4], [-2, 5], [2, 5], [-1, 5], [0, 5], [1, 5]]) L.put(vx + dx, y + ph + dy + 1, IRON[dy < 4 ? 4 : 2]);
}

/** 떠 있는 돌덩이 (격자의 떠 있는 벽 칸): 석조 + 모서리 쇠띠와 리벳 + 아래 모서리 깨짐 + 위로 쇠줄 둘 */
function hangingBlock(/** @type {any} */ L, /** @type {any} */ k) {
  const x = k.c0 * C, y = k.r0 * C, w = (k.c1 - k.c0 + 1) * C, h = (k.r1 - k.r0 + 1) * C;
  const sh = cellMask((c, r) => k.cells.some(([a, b]) => a === c && b === r));
  const v = k.c0 < NC / 2 ? 0.2 : 0.8;            // 덩이마다 다르게 (판박이 금지): 왼쪽 덩이 / 오른쪽 덩이
  const kset = new Set(k.cells.map(([a, b]) => b * NC + a));
  masonry(L, (px, py) => kset.has(Math.floor(py / C) * NC + Math.floor(px / C)), 40 + k.c0, zS, { box: [x, y, w, h] });
  const tall = h > w;
  if (tall && v < 0.5) {                           // 덧댄 벽돌 한 판 (아래 절반)
    const py0 = y + Math.round(h * 0.5), ph0 = Math.round(h * 0.32);
    masonry(L, (px, py) => px >= x + 6 && px < x + w - 6 && py >= py0 && py < py0 + ph0, k.c0 + 7, zS - 0.004,
      { ramp: BRICK, body: 4, hMin: 4, hMax: 4, wMin: 7, wMax: 9, box: [x + 6, py0, w - 12, ph0] });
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
      { ramp: STEEL, body: 4, pattern: patternOf('streaks', { along: 'v', amount: 0.4, seed: sx }), wear: 0.45, occ: 255, seed: sx + 1 }, { z: zS - 0.008 });
    L.brush({ z: zS - 0.012, occ: 255 });
    for (let ry = sy + 4; ry < sy + sh2 - 2; ry += tall ? 11 : 9) L.put(sx + 1, ry, STEEL[7]);
  }
  if (!tall) {                                     // 넓은 돌판: 윗면은 밟는 면 (위를 보는 판석)
    const cap = shapeRect(x, y, w, 4);
    paintSurface(L, cap, formPlane({ origin: [x, y], pitch: 64 }),
      { ramp: STEEL, body: 6, pattern: patternOf('boards', { along: 'u', cell: 9, jitter: 0.5, seed: k.c0 }), wear: 0.25, occ: 255, seed: k.c0 + 5 }, { z: zS - 0.012 });
  }
  // 매단 쇠줄: 위 쇠띠에서 천장(또는 그 위 발판)까지
  for (const [sx] of straps) {
    const hx = sx + 1, col = Math.floor(hx / C), top = (Math.max(solidAbove(col, k.r0), 0) + 1) * C;
    if (top < y - 4 && y - top <= 6 * C) chain(L, hx, top, y);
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
    if (y - top > 5 * C) continue;                 // 천장이 멀면 매달지 않는다 (방을 가로지르는 가는 직선 금지, M2)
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
    { ramp: WOOD, body: 7, pattern: patternOf('boards', { along: 'v', cell: 7, jitter: 0.45, seed: seed + RS }), wear: 0.3, occ: 255, seed: seed + RS + 1 }, { z: zS - 0.008 });
  L.brush({ z: zS - 0.01, occ: 255 });
  const chipAt = (/** @type {number} */ xx) => valueNoise(xx / 9, p.r, seed + RS) > 0.62;      // 칠이 벗겨진 자리 (덩어리로)
  for (let xx = x; xx < x + w; xx++) L.put(xx, y, chipAt(xx) ? STEEL[8] : PAINT[5]);          // 앞 모서리: 바랜 황토 칠 (밟는 줄이 늘 읽히게)
  for (let xx = x; xx < x + w; xx++) L.put(xx, y + 1, chipAt(xx) ? STEEL[7] : PAINT[3]);
  for (let xx = x + 2; xx < x + w - 2; xx += 3) if (hash2(xx, seed, 9 + RS) < 0.55) L.put(xx, y + 2, STEEL[2]);   // 격자 구멍
  const rim = shapeRect(x, y + 3, w, 6);
  paintSurface(L, rim, formBevel(rim, { width: 2, profile: 'bevel' }),
    { ramp: PLATE, body: 4, pattern: patternOf('panels', { cell: [36 + Math.round(hash2(seed, RS, 3) * 20), 6], seed: seed + 2 }), wear: 0.4, occ: 255, seed: seed + 3 }, { z: zS - 0.004 });
  L.brush({ z: zS - 0.008, occ: 255 });
  for (let rx = x + 4; rx < x + w - 2; rx += 11) L.put(rx, y + 5, STEEL[7]);
  L.put(x, y + 3, STEEL[2]); L.put(x + w - 1, y + 3, STEEL[2]);
  // 아래 트러스: 대각 받침과 아래 현 (그늘 쪽)
  L.brush({ z: Z.PROP, occ: 0 });
  const ty = y + 9, th = 7;
  for (let sx = x + 2; sx < x + w - 10; sx += 18) {
    for (let i = 0; i < 9; i++) { L.put(sx + i, ty + Math.floor(i * th / 9), STEEL[5]); L.put(sx + 17 - i, ty + Math.floor(i * th / 9), STEEL[3]); }
  }
  L.hline(x + 1, x + w - 2, ty + th, STEEL[5]); L.hline(x + 1, x + w - 2, ty + th + 1, STEEL[1]);
  // 덩어리마다 다른 세부: 덧댄 판자 하나 (못 둘), 걸쳐 놓은 천 조각 하나
  const px0 = x + Math.round(w * (0.2 + 0.45 * hash2(seed, 1, 5)));
  const patchW = 22 + Math.round(hash2(seed, 2, 5) * 14);
  const patch = shapeRect(px0, y - 1, patchW, 4);
  paintSurface(L, patch, formPlane({ origin: [px0, y], pitch: 60 }), { ramp: PLATE, body: 5, wear: 0.5, occ: 255, seed: seed + 7 }, { z: zS - 0.016 });
  L.brush({ z: zS - 0.016, occ: 255 }); L.put(px0 + 2, y, STEEL[6]); L.put(px0 + patchW - 3, y, STEEL[6]);
  // (PC1의 '걸쳐 놓은 천 조각'은 뺐다: 통로마다 같은 갈색 덩이가 찍혀 보였다, M2)
}

/** 받침대 위 비계 판자: 두꺼운 판자 한 장(윗면 + 앞면)과 아래 돌판에 선 받침 기둥 둘 + 대각 버팀 */
function scaffold(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ w, /** @type {number} */ footY, /** @type {any} */ p) {
  const seed = p.c0 * 17 + p.r;
  const top = shapeRect(x, y, w, 3);
  paintSurface(L, top, formPlane({ origin: [x, y], pitch: 66 }),
    { ramp: WOOD, body: 7, pattern: patternOf('boards', { along: 'u', cell: 4, seed }), wear: 0.25, occ: 255, seed: seed + 1 }, { z: zS - 0.008 });
  L.brush({ z: zS - 0.01, occ: 255 });
  for (let xx = x; xx < x + w; xx++) L.put(xx, y, valueNoise(xx / 9, p.r, seed + 3) > 0.62 ? STEEL[8] : PAINT[5]);
  const face = shapeRect(x, y + 3, w, 6);
  paintSurface(L, face, formBevel(face, { width: 2, profile: 'round' }),
    { ramp: PLATE, body: 4, pattern: patternOf('streaks', { along: 'u', amount: 0.4, seed: seed + 2 }), wear: 0.35, occ: 255, seed: seed + 3 }, { z: zS - 0.004 });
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
      const t = y / H + (valueNoise(x / 260, y / 40, 3) - 0.5) * 0.035;         // 옅은 구름 띠 (가로로 길게, 얕게: 등고선 무늬가 되지 않게)
      const d = t;
      const glow = 1 - Math.min(1, Math.abs(d - 0.56) / 0.46);                   // 판자촌 불빛에 밝아진 지평선 (y≈300)
      S.put(x, y, SKY[Math.min(SKY.length - 1, Math.max(0, Math.floor(glow * glow * 6.9)))]);
    }
  }
  // 달: 오른쪽 위, 구름에 아랫부분이 걸린다 (빛을 내는 원판, 번짐은 bloom)
  // 별: 위쪽 하늘에 드물게 (1px, 한두 개는 2px 십자)
  for (let y = 4; y < H * 0.3; y++) for (let x = 0; x < w; x++) {
    const h = hash2(x, y, 401);
    if (h < 0.0009) S.put(x, y, SKY[h < 0.0003 ? 5 : 4]);
  }
  // 구름 덩이: 달 둘레와 지평선 위에 길게 누운 덩이 셋, 아랫면이 판자촌 불빛을 받아 밝다 (덩이 = 빛 받는 면이 있는 형태)
  for (const [cx0, cy0, cw, ch, sd] of [[w * 0.5, 186, 260, 22, 411], [w * 0.12, 226, 210, 16, 412], [w * 0.86, 214, 180, 18, 413]]) {
    const cl = shapeFn(Math.round(cx0 - cw / 2), cy0 - ch, cw, ch * 2, (x, y) => {
      const u = (x - cx0) / (cw / 2), top = cy0 - ch * (1 - u * u) * (0.6 + 0.5 * valueNoise(x / 18, 0, sd));
      return Math.abs(u) < 1 && y >= top && y < cy0 + 3 - Math.round(2 * valueNoise(x / 9, 1, sd)) ? 1 : 0;
    });
    paintSurface(S, cl, formRelief({ shape: cl, round: 6, bumps: [[0.08, 3]], seed: sd }), { ramp: SKY, body: 2, wear: 0.1, occ: 0, seed: sd + 1 }, { z: 0.98 });
  }
  // 달은 M2-fix에서 뺐다 (기둥 뒤에서 흰 덩어리로만 보였다). 하늘빛은 sun(MOON_C)이 그대로 맡는다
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
    // 지붕 윗모서리: 달빛을 받는 1px (평지붕은 끝까지, 박공은 왼쪽 비탈만 = 빛이 왼쪽 위에서), 건물 사이 그늘 1px
    F.brush({ z: zf - 0.008, occ: 0 });
    for (const [x0, bw, top, kind] of tops) {
      for (let px = x0; px < x0 + bw; px++) {
        const gable = kind < 0.35, roof = Math.ceil(gable ? top + Math.abs(px - x0 - bw / 2) * 0.5 : top);
        if (!gable || px < x0 + bw / 2) F.put(px, roof, FAR[Math.min(FAR.length - 1, body + 2)]);
      }
      F.vline(x0, top + 2, Math.min(H - 1, top + 40), FAR[Math.max(0, body - 1)]);
    }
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
    { ramp: MID, body: 3, pattern: patternSum(patternOf('courses', { cell: 10, jitter: 0.35, tall: 0.2, seed: 52 }), patternOf('streaks', { along: 'v', amount: 0.25, seed: 53 })), wear: 0.25, vary: 0.25, occ: 0, detail: L_MID.detail, seed: 54 }, { z: zm });
  // 젖은 자국: 위층 창 아래와 돌림띠 아래로 흘러내린 어두운 줄 (벽면이 한 색 판으로 보이지 않게)
  const drip = shapeFn(0, 0, w, H, (x, y) => (y > 70 && y < 470 && valueNoise(x / 6, 0.5, 59) > 0.7 && valueNoise(x / 6, y / 90, 60) > 0.4 ? 1 : 0));
  paintSurface(M, shapeOp(drip, wall, 'and'), formFlat({ origin: [0, 0] }), { ramp: MID, body: 1, wear: 0.3, occ: 0, detail: L_MID.detail, seed: 61 }, { z: zm - 0.002 });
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
  for (let j = 0; j < n * 2; j++) {
    const i = j;
    const cx = Math.round(j * bay / 2 + bay / 4 + (hash2(i, 11, 51) - 0.5) * 30), wy = 50 + Math.round(hash2(i, 12, 51) * 10);
    if (hash2(i, 14, 51) < 0.3) continue;                                                      // 창이 없는 칸 (벽이 막혔다)
    const lit = hash2(i, 13, 51) < 0.22;
    M.brush({ z: zm - 0.01, occ: 0 });
    M.rect(cx - 9, wy - 3, 18, 25, MID[4]); M.rect(cx - 10, wy + 21, 20, 3, MID[5]);           // 돌 창틀과 창턱 (불이 꺼져도 창이 읽힌다)
    M.brush({ z: zm - 0.012, occ: 0, emis: lit ? 70 + Math.round(hash2(i, 15, 51) * 40) : 0 });
    M.rect(cx - 7, wy, 14, 20, lit ? WIN[hash2(i, 16, 51) < 0.5 ? 1 : 0] : MID[0]);
    if (lit) {                                                                                   // 창마다 다르게: 반쯤 친 천, 안쪽 사람 그림자
      M.brush({ z: zm - 0.014, occ: 0, emis: 0 });
      const k = hash2(i, 17, 51);
      if (k < 0.4) M.rect(cx - 7, wy, 7 + Math.round(k * 10), 20, CLOTH[1]);
      else if (k < 0.7) { M.rect(cx - 1, wy + 8, 5, 12, MID[0]); M.rect(cx, wy + 5, 3, 3, MID[0]); }
    }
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
      // M2: 1배에서도 천으로 읽히게 크게 (폭 12~26px, 길이 18~40px), 세로 주름 골, 아래 끝은 해져 들쭉날쭉. 집게 자리는 어둡게
      const cw = 12 + Math.round(hash2(x, i, 62) * 14), ch = 18 + Math.round(hash2(x, i, 63) * 22);
      const y0c = sag(x + cw / 2) + 1;
      const cloth = shapeFn(x, y0c, cw, ch, (qx, qy) => (qy - y0c < ch - Math.round(5 * valueNoise(qx / 3, i, x)) - (qx - x < 2 || x + cw - qx <= 2 ? 3 : 0) ? 1 : 0));
      paintSurface(M, cloth, formRidged(formFlat({ origin: [x, ly] }), { along: 'u', period: 5 + Math.round(hash2(x, i, 66) * 3), profile: 'round', jitter: 0.5, seed: x }),
        { ramp: hash2(x, i, 64) < 0.6 ? CLOTH : MID, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: x }), occ: 0, detail: L_MID.detail, seed: x + i }, { z: zm - 0.012 });
      M.brush({ z: zm - 0.014, occ: 0 });
      M.rect(x + 2, y0c - 1, 2, 3, MID[0]); M.rect(x + cw - 4, y0c - 1, 2, 3, MID[0]);
      x += cw + 10 + Math.round(hash2(x, i, 65) * 30);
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
const near = [0.56, 0.49, 0.43];                 // M2: 방 근처 채움빛을 올린다 (그림자 쪽 벽도 읽히게). M2-fix: 한 단 더 (등에서 먼 벽이 배경에 묻히지 않게)
const slice = (/** @type {number[]} */ r, /** @type {number} */ b, n = 2) => r.slice(Math.max(0, b - n), b + n + 1);
const lampCore = LAMP_C.map((c) => c * 1.7 * 3), moonMax = MOON_C.map((c) => c * 0.5 * 1.75), doorMax = DOOR_C.map((c) => c * 0.8 * 3), furnMax = FURN_C.map((c) => c * 1.7 * 3);
const o = { steps: 6, from: 0, to: 1, litClamp: 0.75, fill: near };
const PAL = {
  ramps: [CRYST, OUTLINE, STONE, BRICK, IRON, STEEL, PLATE, PAINT, LAMP, EMBER, SKY, FAR, MID, WIN, RUST, [PROBE],
    ...mixRamps([slice(STONE, 4), slice(IRON, 3), slice(STEEL, 5), slice(PLATE, 4), slice(PAINT, 3)], [lampCore], o),
    ...mixRamps([slice(STONE, 4), slice(STEEL, 5), slice(BRICK, 3), slice(IRON, 2)], [furnMax], o),
    ...mixRamps([slice(STONE, 4), slice(STEEL, 4), slice(PLATE, 4)], [doorMax], { ...o, steps: 5 }),
    litRamp([PROBE], lampCore, { ...o, steps: 8 }), litRamp([PROBE], moonMax, { ...o, steps: 6 }), litRamp([PROBE], doorMax, { ...o, steps: 6 }),
  ],
};
const budget = paletteBudget(PAL);
registerPalette('room', buildPalette(PAL));

const ENV = withUrlEnv(stack.apply(mergeEnv({
  palette: PART === 'probe' ? null : 'room',
  sky: { top: hexToLinear(0x0a0305), bottom: hexToLinear(0x30101a) },
  ambient: { near, far: [0.26, 0.22, 0.2] },
  sun: { color: MOON_C, intensity: 0.5 },
  gi: { sky: [0.04, 0.025, 0.015], emissiveGain: 2.6 },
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
  render(r) { if (ROOMISH.includes(PART)) for (const l of [...LIGHTS, ...FEATURE_LIGHTS]) r.addLight(l); },
  inspect: () => ({ part: PART, palette: budget.count, lamps: LIGHTS.length }),
  boxes: () => [],
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), width: W, height: H,
  seed: 7, rendererOptions: { depth: stack.depth }, scenes: { main: scene }, initial: 'main' });
const px = /** @type {any} */ (globalThis).__px;
if (px) px.lights = () => LIGHTS;
app.start();
