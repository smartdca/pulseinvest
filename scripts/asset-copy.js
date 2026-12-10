// 讀一支資產頁(asset/*.html),把頁內宣告的 COPY 物件輸出成 JSON。
//
// 給 scripts/build-assets.py 與 scripts/build-i18n.py 用:
// 資產頁的中文文案、句庫、FAQ 都只存在 COPY 裡(瀏覽器執行 JS 後才換上去),
// 這支讓建置程式在產生頁面時就能拿到同一份文字,直接寫進靜態 HTML,
// 不執行 JS 的 AI 爬蟲也讀得到。文字來源只有 COPY 一份,不另外手寫副本。
//
// 用法:node scripts/asset-copy.js asset/nvda.html
const fs = require('fs');

const html = fs.readFileSync(process.argv[2], 'utf8');
const MARK = 'const COPY = {';
const start = html.indexOf(MARK);
if (start < 0) { console.error('找不到 ' + MARK); process.exit(1); }

// 從 COPY 的左大括號往後找配對的右大括號(跳過字串與註解裡的括號)
let i = start + MARK.length - 1, depth = 0, q = null;
for (; i < html.length; i++) {
  const c = html[i], n = html[i + 1];
  if (q) {
    if (c === '\\') { i++; continue; }
    if (c === q) q = null;
    continue;
  }
  if (c === '/' && n === '/') { i = html.indexOf('\n', i); continue; }
  if (c === '/' && n === '*') { i = html.indexOf('*/', i + 2) + 1; continue; }
  if (c === '"' || c === "'" || c === '`') { q = c; continue; }
  if (c === '{') depth++;
  else if (c === '}' && --depth === 0) break;
}
if (depth !== 0) { console.error('COPY 的大括號沒有配對'); process.exit(1); }

const COPY = new Function(html.slice(start, i + 1) + ';return COPY;')();
process.stdout.write(JSON.stringify(COPY));
