// lumina-sfx 재료를 시드별 WAV(44.1kHz 모노 16비트)로 굽는다 (Z2, 2026-12-14).
// 사용: node --experimental-strip-types tools/z2/lumina_render.mjs <lumina 폴더> <출력 폴더> <id>[:seed,seed][@{"param":v}] ...
// 스킬 폴더 안의 엔진 renderSound를 그대로 쓴다. 재료 원본과 라이선스 표기는 catalog.json의 recording/additionalRecordings.
import { writeFile, mkdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [lumina, out, ...items] = process.argv.slice(2);
const eng = await import(pathToFileURL(join(lumina, 'engine', 'index.ts')).href);
await mkdir(out, { recursive: true });
let credits = {};
try { credits = JSON.parse(await readFile(join(out, 'credits.json'), 'utf8')); } catch { credits = {}; }   // 앞서 구운 재료의 출처에 더한다
for (const item of items) {
  let [idPart, paramPart] = item.split('@');
  let [id, seedPart] = idPart.split(':');
  const seeds = seedPart ? seedPart.split(',').map(Number) : [eng.DEFAULT_SEED];
  const params = paramPart ? JSON.parse(paramPart) : {};
  const recipe = (await import(pathToFileURL(join(lumina, 'recipes', id + '.ts')).href)).default;
  for (const seed of seeds) {
    const ch = eng.renderChannels(recipe, { seed, params });
    let mono;
    if (ch.length === 1) mono = ch[0];
    else { // renderChannels는 스테레오면 끼워 넣은 배열 하나를 돌려준다
      const x = ch[0]; const n = ch.length === 2 && ch[1].length === x.length ? x.length : x.length / 2;
      mono = new Float32Array(n);
      if (ch.length === 2 && ch[1].length === x.length) for (let i = 0; i < n; i++) mono[i] = (ch[0][i] + ch[1][i]) / 2;
      else for (let i = 0; i < n; i++) mono[i] = (x[2 * i] + x[2 * i + 1]) / 2;
    }
    const wav = eng.encodeWav(mono, eng.SAMPLE_RATE);
    const suffix = paramPart ? '_p' + Object.values(params).join('_') : '';
    await writeFile(join(out, `${id}${suffix}__${seed}.wav`), wav instanceof Uint8Array ? wav : new Uint8Array(wav));
  }
  credits[id] = [recipe.recording, ...(recipe.additionalRecordings ?? [])].filter(Boolean);
}
await writeFile(join(out, 'credits.json'), JSON.stringify(credits, null, 1));
console.log('ok', items.length);
