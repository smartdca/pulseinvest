// 讀一支根目錄雙語頁(index / learn / brand / real-money),把頁內 JS 在中文版會換上的文字,
// 輸出成 JSON:{ "元素 id": { "html": "…" } }。
// 首頁另可指定 en:輸出英文版 JS 會換上的文字(給 scripts/sync-home-static.py 同步英文靜態)。
//
// 給 scripts/page_zh_static.py 用:build-i18n 產生 zh/ 頁面時,直接把這些中文寫進靜態 HTML,
// 不執行 JS 的 AI 爬蟲也讀得到。文字來源仍是各頁自己的中文資料,不另外手寫副本。
// 讀不出來就以非 0 結束,讓建置停下來。
//
// 用法:node scripts/page-zh-copy.js learn.html
//      node scripts/page-zh-copy.js learn.html en faq   (FAQ 陣列,給結構化資料)
//       node scripts/page-zh-copy.js index.html en
const fs = require('fs');
const path = require('path');

const file = process.argv[2];
const html = fs.readFileSync(file, 'utf8');
const page = path.basename(file);
const lang = process.argv[3] || 'zh';
const mode = process.argv[4] || '';   // 'faq':只輸出 learn.html 的 FAQ[lang] 陣列(結構化資料用)
if (lang !== 'zh' && !(lang === 'en' && (page === 'index.html' || mode === 'faq'))) {
  console.error('[page-zh-copy] ' + page + ':不支援語言 ' + lang); process.exit(1);
}

function die(msg) { console.error('[page-zh-copy] ' + page + ':' + msg); process.exit(1); }

// 從 open 位置(左括號)往後找配對的右括號,跳過字串、註解、樣板字串
function matchClose(src, open) {
  const pairs = { '{': '}', '[': ']' };
  const oc = src[open], cc = pairs[oc];
  let depth = 0, q = null;
  for (let i = open; i < src.length; i++) {
    const c = src[i], n = src[i + 1];
    if (q) {
      if (c === '\\') { i++; continue; }
      if (c === q) q = null;
      continue;
    }
    if (c === '/' && n === '/') { i = src.indexOf('\n', i); if (i < 0) break; continue; }
    if (c === '/' && n === '*') { i = src.indexOf('*/', i + 2) + 1; continue; }
    if (c === '"' || c === "'" || c === '`') { q = c; continue; }
    if (c === oc) depth++;
    else if (c === cc && --depth === 0) return i;
  }
  die('括號沒有配對');
}

// 找到 mark(結尾是左括號),回傳那段字面值的原始碼
function literal(mark) {
  const s = html.indexOf(mark);
  if (s < 0) die('找不到 ' + mark);
  if (html.indexOf(mark, s + 1) >= 0) die(mark + ' 出現不只一次');
  const open = s + mark.length - 1;
  return html.slice(open, matchClose(html, open) + 1);
}
const evalExpr = src => new Function('return (' + src + ');')();

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const out = {};

if (page === 'brand.html') {
  const ZH = evalExpr(literal('var ZH = {'));
  for (const k in ZH) out[k] = { html: ZH[k] };

} else if (page === 'index.html') {
  // 首頁:setLang() 依 ids 清單把 T[l][k] 換進 #t-k(T[l][k] 有值才換)
  const T = evalExpr(literal('const T = {'));
  const ids = evalExpr(literal('  const ids = ['));
  ids.forEach(k => { if (T[lang][k]) out['t-' + k] = { html: T[lang][k] }; });

} else if (page === 'learn.html' && mode === 'faq') {
  const FAQ = evalExpr(literal('const FAQ = {'));
  process.stdout.write(JSON.stringify(FAQ[lang]));
  process.exit(0);

} else if (page === 'learn.html') {
  const T = evalExpr(literal('const T = {'));
  const ids = evalExpr(literal('const ids = ['));
  ids.forEach(k => { if (T.zh[k]) out['t-' + k] = { html: T.zh[k] }; });
  // FAQ:與 renderFAQ() 用同一個樣板
  const FAQ = evalExpr(literal('const FAQ = {'));
  out.faqList = { html: FAQ.zh.map((item, i) => `
    <div class="faq-item"${item.id ? ` id="faq-${item.id}"` : ''} onclick="toggleFAQ(${i})">
      <div class="faq-q"><span>${item.q}</span><span class="faq-arrow">▾</span></div>
      <div class="faq-a"><div class="faq-a-in">${item.a}</div></div>
    </div>
  `).join('') };

} else if (page === 'real-money.html') {
  // if(ZHL){ … } 區塊裡只能是 $('id').textContent= / .innerHTML= 的換字,
  // 有其他寫法就停下來,免得漏掉或做錯
  const block = literal('if(ZHL){');
  const body = block.slice(1, -1);
  const stmt = /\$\('[\w-]+'\)\.(textContent|innerHTML)\s*=/g;
  const rest = body.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  const n = (rest.match(stmt) || []).length;
  if (!n) die('if(ZHL) 區塊裡找不到換字');
  const recorded = {};
  const $ = id => {
    return Object.defineProperties({}, {
      textContent: { set: v => { recorded[id] = { html: esc(v) }; } },
      innerHTML: { set: v => { recorded[id] = { html: String(v) }; } },
    });
  };
  try { new Function('$', body)($); } catch (e) { die('if(ZHL) 區塊無法單獨執行:' + e.message); }
  if (Object.keys(recorded).length !== n) die('if(ZHL) 區塊有換字以外的寫法,請人工確認');
  Object.assign(out, recorded);

} else {
  die('沒有這一頁的轉接');
}

if (!Object.keys(out).length) die('讀不到任何中文');
process.stdout.write(JSON.stringify(out));
