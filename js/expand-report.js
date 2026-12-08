// ============================================================
// expand-report.js — 自選清單卡片展開的完整歷史報表
// 呼叫 historical-score.js API,取得任一ticker的真實批次資料後,
// 在前端動態算出所有衍生統計(成長%/年化/歷史百分位/60分門檻相對位置/
// 滾動窗口勝率/加碼機會事件/極值週),並畫出疊線圖跟F圖。
//
// 依賴:$() 全域helper(定義於index.html)、createLogoImg()(定義於logo.js)
// 呼叫方式:renderExpandedReport(ticker, containerId) — containerId是要塞入
// 報表HTML的目標div id,呼叫端(watchlist.js的card.onclick)負責控制展開/收合。
// ============================================================

let erResizeHandler = null;

const EXPAND_REPORT_API = 'https://proxy-three-mu-47.vercel.app/api/historical-score';

// ── 跟score.js的calcMultiplier完全一致的公式(這裡只是拿來做歷史模擬用,不影響正式分數計算) ──
function erCalcMultiplier(score) {
  if (score < 60) return 1.0;
  return Math.round((1.0 + ((score - 60) / 40) * 0.8) * 100) / 100;
}

// ── 主入口:展開卡片時呼叫這支 ──
async function renderExpandedReport(ticker, containerId) {
  const container = $(containerId);
  if (!container) return;
  const zh = typeof currentLang !== 'undefined' ? currentLang === 'zh' : true;

  container.innerHTML = `<div class="er-loading">${zh ? '查詢中,首次查詢可能要等10幾秒…' : 'Loading, first query may take a while…'}</div>`;

  try {
    const res = await fetch(`${EXPAND_REPORT_API}?ticker=${encodeURIComponent(ticker)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'API error');
    if (!data.series || data.series.length < 20) throw new Error('Not enough data');

    data.series.__ticker = ticker;
    const stats = erComputeStats(data.series);
    // 上方大字放現價(自選卡抓到的即時價格)。週序列的最後一點是本週一收盤,不是現價。
    const liveData = (typeof wlCache !== 'undefined' && wlCache[ticker] && wlCache[ticker].data) ? wlCache[ticker].data.data : null;
    data.livePrice = (liveData && liveData.price) ? Number(liveData.price) : null;
    data.liveCurrency = (liveData && liveData.currency) || 'USD';
    // 圖尾要跟上方大字同一個數字:週序列最後一點是上一個結算週,換成即時價格與即時分數
    {const n = data.series.length, lastPt = data.series[n - 1];
     if (data.livePrice) data.series[n - 1] = Object.assign({}, lastPt, { price: +data.livePrice.toFixed(2) });
     const ph = (typeof paHoldings !== 'undefined' && Array.isArray(paHoldings)) ? paHoldings.find(h => h && h.ticker === ticker && !h.fetchFailed && h.score > 0) : null;
     data.liveScore = ph ? Math.round(ph.score) : null;
     if (data.liveScore != null) data.series[n - 1] = Object.assign({}, data.series[n - 1], { score: data.liveScore });}
    container.innerHTML = erBuildHTML(ticker, data, stats, zh);
    const redraw = () => {
      erDrawOverlayChart(data.series, `er-overlay-${ticker}`);
      erDrawMainChart(data.series, stats, `er-main-${ticker}`);
    };
    redraw();

    // 訊號紀錄卡左上角 logo(比照首頁推薦卡片,用同一個 createLogoImg)。
    // logo.js 這輪也補上了 turnstile token,新資產的 logo 才不會因為 403 掉到文字後備。
    const logoBox = document.getElementById(`er-record-logo-${ticker}`);
    if (logoBox && typeof createLogoImg === 'function') {
      logoBox.innerHTML = '';
      logoBox.appendChild(createLogoImg(ticker, 34));
    }
    // 座標軸標籤是依容器實際寬度定位的,轉向或視窗變動後要重畫,否則會錯位。
    // 只留最後一個展開的卡片的handler(展開新的會蓋掉舊的,收合時也不影響)。
    if (erResizeHandler) window.removeEventListener('resize', erResizeHandler);
    let t = null;
    erResizeHandler = () => { clearTimeout(t); t = setTimeout(redraw, 180); };
    window.addEventListener('resize', erResizeHandler);
  } catch (e) {
    container.innerHTML = `<div class="er-error">${zh ? '查詢失敗,請稍後再試' : 'Failed to load, please try again'}</div>`;
    console.error('renderExpandedReport error:', e);
  }
}

// ── 所有衍生統計的計算(對應前面mockup用Python算過的邏輯,這裡改寫成正式JS版) ──
function erComputeStats(series) {
  const n = series.length;
  const WINDOW_YEARS = 52 * 2; // 2年滾動窗口(跟mockup驗證時同一個設定)
  const FORWARD_WEEKS = 13;    // 3個月(跟前面驗證時同一個設定,未來若要恢復分數分組報酬卡可沿用)
  const RELPOS_WINDOW = 52;    // 相對位置用近1年(52週)高低區間

  // 成長% + 年化
  const first = series[0], last = series[n - 1];
  const firstDate = new Date(first.week + 'T00:00:00Z');
  const lastDate = new Date(last.week + 'T00:00:00Z');
  const years = (lastDate - firstDate) / (1000 * 60 * 60 * 24 * 365.25);
  const growth = (last.price - first.price) / first.price * 100;
  const cagr = years > 0 ? (Math.pow(last.price / first.price, 1 / years) - 1) * 100 : 0;

  // 今天分數的歷史百分位排名:X% = 歷史上有多少比例的週分數比今天低(= 那些時候比現在貴)
  // 今天的分數優先用自選卡上的即時分數(週序列的最後一點是本週一的分數,不是今天的),
  // 拿不到才退回週序列最後一點。
  const live = (typeof paHoldings !== 'undefined' && Array.isArray(paHoldings))
    ? paHoldings.find(h => h.ticker === series.__ticker && !h.fetchFailed) : null;
  const todayScore = (live && typeof live.score === 'number') ? live.score : last.score;
  const allScores = series.map(s => s.score);
  const scoreRankPct = allScores.filter(s => s <= todayScore).length / n * 100;

  // 相對位置(每一週,依trailing 52週高低算0-1位置),用於60分門檻卡跟觸發統計
  const withRelPos = series.map((r, i) => {
    const start = Math.max(0, i - RELPOS_WINDOW + 1);
    const windowPrices = series.slice(start, i + 1).map(x => x.price);
    const high = Math.max(...windowPrices), low = Math.min(...windowPrices);
    const relPos = high === low ? 0.5 : (r.price - low) / (high - low);
    return { ...r, relPos };
  });
  const triggered = withRelPos.filter(r => r.score >= 60);
  const notTriggered = withRelPos.filter(r => r.score < 60);
  const avg = arr => arr.length ? arr.reduce((a, r) => a + r.relPos, 0) / arr.length : null;
  const relPosTriggered = avg(triggered);
  const relPosNotTriggered = avg(notTriggered);

  // 滾動窗口勝率(動態加碼 vs 固定定額,用報酬率比較,不是成本基礎)
  let wins = 0, totalWindows = 0, roiDiffs = [];
  for (let start = 0; start <= n - WINDOW_YEARS; start++) {
    const windowSlice = series.slice(start, start + WINDOW_YEARS);
    const endPrice = windowSlice[windowSlice.length - 1].price;
    let fixedShares = 0, fixedInvested = 0, smartShares = 0, smartInvested = 0;
    windowSlice.forEach(r => {
      fixedShares += 1000 / r.price;
      fixedInvested += 1000;
      const mult = erCalcMultiplier(r.score);
      const invest = 1000 * mult;
      smartShares += invest / r.price;
      smartInvested += invest;
    });
    const fixedRoi = (fixedShares * endPrice - fixedInvested) / fixedInvested * 100;
    const smartRoi = (smartShares * endPrice - smartInvested) / smartInvested * 100;
    totalWindows++;
    if (smartRoi > fixedRoi) wins++;
    roiDiffs.push(smartRoi - fixedRoi);
  }
  const winRate = totalWindows ? (wins / totalWindows * 100) : null;
  const avgRoiDiff = roiDiffs.length ? roiDiffs.reduce((a, b) => a + b, 0) / roiDiffs.length : null;

  // 具體金額範例:每月投入NT$10,000,全期間累積(不是滾動窗口,是完整資料期間)
  const MONTHLY = 10000;
  const WEEKLY_EQUIV = MONTHLY * 12 / 52;
  let fixedSharesFull = 0, fixedInvestedFull = 0, smartSharesFull = 0, smartInvestedFull = 0;
  series.forEach(r => {
    fixedSharesFull += WEEKLY_EQUIV / r.price;
    fixedInvestedFull += WEEKLY_EQUIV;
    const mult = erCalcMultiplier(r.score);
    const invest = WEEKLY_EQUIV * mult;
    smartSharesFull += invest / r.price;
    smartInvestedFull += invest;
  });
  const fixedValueFull = fixedSharesFull * last.price;
  const smartValueFull = smartSharesFull * last.price;
  const dollarDiff = smartValueFull - fixedValueFull;

  // 加碼機會事件(連續觸發週合併成一次事件)
  const episodes = [];
  let curStart = null;
  series.forEach((r, i) => {
    const t = r.score >= 60;
    if (t && curStart === null) curStart = i;
    else if (!t && curStart !== null) { episodes.push({ start: curStart, end: i - 1 }); curStart = null; }
  });
  if (curStart !== null) episodes.push({ start: curStart, end: n - 1 });
  let longestEpisode = null;
  episodes.forEach(e => {
    const weeks = e.end - e.start + 1;
    if (!longestEpisode || weeks > longestEpisode.weeks) {
      longestEpisode = { start: series[e.start].week, end: series[e.end].week, weeks };
    }
  });

  // 客觀極值週(視窗內最高分/最低分——注意是「這10年內」,不是史上,文案已對應調整)
  let highWeek = series[0], lowWeek = series[0];
  series.forEach(r => {
    if (r.score > highWeek.score) highWeek = r;
    if (r.score < lowWeek.score) lowWeek = r;
  });

  // 訊號紀錄卡用:全部是這條週序列自己的統計,不牽涉即時分數,所以永遠跟展開報表其他數字一致
  // (不會出現「跟主卡即時分數對不上」的問題——那個問題只發生在拿即時分數去比較的地方,這裡沒有)。
  const avgScore = allScores.reduce((a, b) => a + b, 0) / n;
  const triggerPct = triggered.length / n * 100;

  return {
    years, growth, cagr, todayScore, scoreRankPct,
    triggeredCount: triggered.length, totalWeeks: n,
    relPosTriggered, relPosNotTriggered,
    winRate, avgRoiDiff, dollarDiff, monthlyBudget: MONTHLY,
    fixedValueFull, smartValueFull,
    longestEpisode, episodeCount: episodes.length,
    highWeek, lowWeek, avgScore, triggerPct,
  };
}

// ── 分數→加碼強度色階(跟F圖圖例一致) ──
// ── 年份標籤:先取每年第一個資料點,再把靠太近的丟掉 ──
// 改版前是「每個年份都畫一個標籤」,十年份擠在約280px裡,每個只分到25px,必然重疊
// (而且資產若在年中才進入視窗,那一年的起點會跟下一年幾乎貼在一起,例如2016/2017)。
// 改成間距不足就跳過之後,不論資產有10年還是3年,標籤都會落在4~6個,永遠不會擠。
function erPickYearTicks(series, plotW, minGapPx) {
  const firstIdx = {};
  series.forEach((d, i) => { const y = d.week.slice(0, 4); if (!(y in firstIdx)) firstIdx[y] = i; });
  const N = series.length;
  const kept = [];
  let lastX = -1e9;
  Object.keys(firstIdx).sort().forEach(y => {
    const x = (firstIdx[y] / (N - 1)) * plotW;
    if (x - lastX >= minGapPx) { kept.push({ year: y, idx: firstIdx[y], x }); lastX = x; }
  });
  return kept;
}

// ── 座標軸標籤用HTML畫,不放進SVG ──
// 改版前所有文字都是SVG <text>,而SVG是照「340單位寬」畫、卡片實際只有約300px,
// 整張被等比縮小約0.9倍 → font-size="8" 在螢幕上只剩7px出頭,幾乎讀不了。
// 改成HTML之後文字吃真正的CSS px,不管卡片多寬都不會再被縮放;SVG只負責畫線,
// 而且viewBox直接設成實際像素尺寸(1單位=1px),線條粗細也不會失真。
function erPlaceLabels(plotEl, items) {
  plotEl.querySelectorAll('.er-ylab').forEach(e => e.remove());
  items.forEach(it => {
    const el = document.createElement('div');
    el.className = 'er-ylab ' + (it.side === 'left' ? 'er-ylab-l' : 'er-ylab-r');
    el.textContent = it.text;
    el.style.top = it.top + 'px';
    if (it.color) el.style.color = it.color;
    plotEl.appendChild(el);
  });
}

// ── 線尾標籤:圓點在最後一點,標籤放在圓點左側;兩個標籤太近就上下錯開,不重疊、不超出圖框 ──
// 樣式全用行內設定,不動 main.css。
function erEndMarks(plot, ex, items) {
  plot.querySelectorAll('.er-endmk').forEach(e => e.remove());
  const Hp = plot.clientHeight, Wp = plot.clientWidth, PH = 22, GAP = 4;
  const list = items.filter(Boolean).sort((a, b) => a.y - b.y);
  list.forEach(o => {
    if (o.dot !== false) {
      const d = document.createElement('div');
      d.className = 'er-endmk';
      d.style.cssText = `position:absolute;left:${ex}px;top:${o.y}px;width:9px;height:9px;border-radius:50%;background:${o.c};border:2px solid #fff;transform:translate(-50%,-50%);box-shadow:0 0 0 3px ${o.c}33;pointer-events:none;`;
      plot.appendChild(d);
    }
    o.top = o.y - PH / 2;
  });
  for (let i = 1; i < list.length; i++) list[i].top = Math.max(list[i].top, list[i - 1].top + PH + GAP);
  if (list.length && list[list.length - 1].top > Hp - PH) {
    list[list.length - 1].top = Hp - PH;
    for (let i = list.length - 2; i >= 0; i--) list[i].top = Math.min(list[i].top, list[i + 1].top - PH - GAP);
  }
  list.forEach(o => {
    const t = document.createElement('div');
    t.className = 'er-endmk';
    t.textContent = o.t;
    t.style.cssText = `position:absolute;right:${Wp - ex + 10}px;top:${Math.max(0, o.top)}px;background:${o.c};color:#fff;font-size:11px;font-weight:700;line-height:1;padding:5px 8px;border-radius:999px;white-space:nowrap;font-variant-numeric:tabular-nums;pointer-events:none;`;
    plot.appendChild(t);
  });
}

function erPlaceXLabels(rowEl, ticks, offsetLeft) {
  rowEl.innerHTML = '';
  ticks.forEach(t => {
    const el = document.createElement('div');
    el.className = 'er-xlab';
    el.textContent = t.year;
    el.style.left = (offsetLeft + t.x) + 'px';
    rowEl.appendChild(el);
  });
}

// ── 便宜度(取代原本的「歷史定位」橫桿) ────────────────────────
// 這個值是「今天的DCA Score在這檔資產自己過去10年裡的百分位」——不是價格的百分位,
// 也跟公司好壞無關(爛公司大跌之後這個值一樣會很高)。所以措辭只描述相對貴賤,
// 不用「CP值/性價比」這類隱含品質判斷的詞。
//
// 改版前的三個問題(都已修正):
//   ① 圓點位置用了 100-pct,方向整個相反(便宜的資產指針跑到紅色端)
//   ② 文案「倒數X%」語意與實際相反(實際是「贏過X%」)
//   ③ 改成正向敘述後仍不直覺:數字高=便宜,但句子結尾是「比現在貴」,眼睛會讀反
// 現在改成不顯示數字,只用分段色塊的填滿程度 + 一個結論詞,方向永遠一致:
//   填得越滿 = 越綠 = 越便宜。
const ER_CHEAP_LEVELS = [
  { max: 20,  zh: '明顯偏貴',  en: 'Much pricier' },
  { max: 40,  zh: '偏貴',      en: 'Pricier' },
  { max: 60,  zh: '中間',      en: 'Middle' },
  { max: 80,  zh: '偏便宜',    en: 'Cheaper' },
  { max: 101, zh: '明顯便宜',  en: 'Much cheaper' },
];

function erCheapWord(pct, zh) {
  const lv = ER_CHEAP_LEVELS.find(l => pct < l.max) || ER_CHEAP_LEVELS[ER_CHEAP_LEVELS.length - 1];
  return zh ? lv.zh : lv.en;
}

// 紅→黃→綠,跟首頁 DCA Score 儀表同一套色階
function erCheapColor(pct) {
  const stops = [[0,[194,91,74]],[50,[224,176,136]],[75,[159,201,153]],[100,[74,157,110]]];
  for (let i = 0; i < stops.length - 1; i++) {
    const [p0, c0] = stops[i], [p1, c1] = stops[i + 1];
    if (pct <= p1) {
      const t = (pct - p0) / (p1 - p0);
      return `rgb(${c0.map((c, j) => Math.round(c + (c1[j] - c) * t)).join(',')})`;
    }
  }
  return 'rgb(74,157,110)';
}

function erCheapSegments(pct) {
  const filled = Math.round(pct / 10);
  let out = '';
  for (let i = 0; i < 10; i++) {
    const bg = i < filled ? `background:${erCheapColor((i + 0.5) * 10)};` : '';
    out += `<div class="er-seg" style="${bg}"></div>`;
  }
  return `<div class="er-seg-row">${out}</div>`;
}

function erColorForScore(score) {
  if (score < 60) return null;
  if (score < 70) return '#f0d9bb';
  if (score < 80) return '#e5bd8c';
  if (score < 90) return '#d69f5c';
  return '#c8813a';
}

// ── 組出完整報表HTML ──
function erBuildHTML(ticker, data, s, zh) {
  const last = data.series[data.series.length - 1];
  const hasPfcfAny = data.series.some(r => r.hasPfcf);
  const growthSign = s.growth >= 0 ? '+' : '';
  const cagrSign = s.cagr >= 0 ? '+' : '';
  const growthColor = s.growth >= 0 ? '#7dd3a0' : '#e08a7a';
  // 年數一律顯示整數:跨度本來就依資產而異,「近10年」比「9.9年」好讀,
  // 而且年化報酬仍用未取整的 s.years 計算,顯示取整不影響任何數字正確性。
  const yrs = Math.round(s.years);

  const dollarSign = s.dollarDiff >= 0 ? '' : '-';
  const dollarAbs = Math.abs(Math.round(s.dollarDiff / 1000) * 1000);

  return `
  <div class="er-summary">
    <div class="er-ticker">${ticker} · ${zh ? '你的自選清單資產' : 'Your watchlist asset'}</div>
    <div class="er-price">${data.livePrice ? `${data.livePrice.toFixed(2)} ${data.liveCurrency}` : `$${last.price}`}</div>
    <div class="er-grid">
      <div class="er-box" style="position:relative;overflow:hidden;">
        <div class="er-lbl">${zh ? `近 ${yrs} 年成長` : `${yrs}-yr growth`}</div>
        <svg id="er-growth-spark-${ticker}" width="100%" height="40" viewBox="0 0 120 40" preserveAspectRatio="none" style="position:absolute;bottom:0;left:0;opacity:0.35;"></svg>
        <div style="position:relative;text-align:center;padding-top:4px;">
          <div style="font-size:24px;font-weight:750;color:${growthColor};line-height:1.1;">${growthSign}${s.growth.toFixed(0)}%</div>
          <div style="font-size:10.5px;color:rgba(255,255,255,0.6);margin-top:2px;">${zh ? '年化' : 'CAGR'} ${cagrSign}${s.cagr.toFixed(1)}%</div>
        </div>
      </div>
      <div class="er-box">
        <div class="er-lbl">${zh ? '現在有多便宜' : 'How cheap is it now'}</div>
        ${erCheapSegments(s.scoreRankPct)}
        <div style="text-align:center;margin-top:9px;">
          <div style="font-size:20px;font-weight:750;line-height:1.1;color:${erCheapColor(s.scoreRankPct)};">${erCheapWord(s.scoreRankPct, zh)}</div>
          <div style="font-size:10.5px;color:rgba(255,255,255,0.6);margin-top:3px;">${zh ? `對比這檔資產近 ${yrs} 年` : `vs. this asset's past ${yrs} years`}</div>
        </div>
      </div>
    </div>
    <div class="er-verdict">
      ${zh
        ? `回顧近 ${yrs} 年,系統總共標記出${s.episodeCount}次獨立的加碼機會${s.longestEpisode ? `,最長一次連續${s.longestEpisode.weeks}週` : ''}。若照這套訊號動態調整投入金額,任選2年區間比較,${s.winRate !== null ? s.winRate.toFixed(0) : '—'}%的區間報酬率都優於固定定額。`
        : `Over the past ${yrs} years the system flagged ${s.episodeCount} separate buy-more windows${s.longestEpisode ? `, the longest running ${s.longestEpisode.weeks} weeks` : ''}.`
      }
    </div>
  </div>

  <div class="er-card">
    <div class="er-card-title">${ticker} · DCA Score vs ${zh ? '價格' : 'Price'}</div>
    <div class="er-legend">
      <span class="er-legend-item"><span class="er-swatch" style="background:var(--accent);"></span>${zh ? 'DCA Score(季平均)' : 'DCA Score (quarterly avg)'}</span>
      <span class="er-legend-item"><span class="er-swatch" style="background:#3a3a3c;"></span>${zh ? '價格(對數)' : 'Price (log)'}</span>
    </div>
    <div class="er-plot" id="er-overlay-${ticker}-plot" style="height:184px;padding:10px 46px 6px 34px;">
      <svg id="er-overlay-${ticker}" preserveAspectRatio="none"></svg>
    </div>
    <div class="er-xrow" id="er-overlay-${ticker}-x"></div>
  </div>

  <div class="er-card">
    <div class="er-card-title">${zh ? '價格 · 系統何時標記加碼' : 'Price · when the system flagged buying more'}</div>
    <div class="er-legend">
      <span class="er-legend-item"><span class="er-swatch" style="background:#f0d9bb;"></span>60-70</span>
      <span class="er-legend-item"><span class="er-swatch" style="background:#e5bd8c;"></span>70-80</span>
      <span class="er-legend-item"><span class="er-swatch" style="background:#d69f5c;"></span>80-90</span>
      <span class="er-legend-item"><span class="er-swatch" style="background:#c8813a;"></span>90+</span>
    </div>
    <div class="er-plot" id="er-main-${ticker}-plot" style="height:224px;padding:10px 12px 6px 42px;">
      <svg id="er-main-${ticker}" preserveAspectRatio="none"></svg>
    </div>
    <div class="er-xrow" id="er-main-${ticker}-x"></div>
  </div>

  <div class="er-card">
    <div class="er-record-head">
      <div class="er-record-logo" id="er-record-logo-${ticker}"></div>
      <div>
        <div class="er-card-title" style="margin-bottom:1px;">${zh ? '訊號紀錄 · 近 ' + yrs + ' 年' : 'Signal record · past ' + yrs + ' yrs'}</div>
        <div style="font-size:11px;color:var(--ink2);">${zh ? '以下數字都由資料本身決定,不是人工挑選' : 'Every figure below is decided by the data itself'}</div>
      </div>
    </div>

    <div class="er-extreme-row">
      <div class="er-extreme-box" style="background:var(--al);">
        <div class="er-extreme-lbl">${zh ? `近 ${yrs} 年最高分` : `${yrs}-yr high`}</div>
        <div class="er-extreme-val" style="color:var(--accent);">${s.highWeek.score}${zh ? '分' : ''}</div>
        <div class="er-extreme-sub">${s.highWeek.week} · $${s.highWeek.price}</div>
      </div>
      <div class="er-extreme-box" style="background:var(--bg2);">
        <div class="er-extreme-lbl">${zh ? `近 ${yrs} 年最低分` : `${yrs}-yr low`}</div>
        <div class="er-extreme-val">${s.lowWeek.score}${zh ? '分' : ''}</div>
        <div class="er-extreme-sub">${s.lowWeek.week} · $${s.lowWeek.price}</div>
      </div>
    </div>

    <div class="er-avg-block">
      <div class="er-avg-top">
        <span class="er-avg-lbl">${zh ? `近 ${yrs} 年平均分` : `${yrs}-yr average score`}</span>
        <span class="er-avg-val">${s.avgScore.toFixed(1)}</span>
      </div>
      <div class="er-avg-track">
        <div class="er-avg-fill" style="width:${Math.max(2, Math.min(100, s.avgScore)).toFixed(1)}%;"></div>
        <div class="er-avg-mark" style="left:60%;" title="60"></div>
      </div>
      <div class="er-avg-ends">
        <span>0</span>
        <span>${zh ? '60 = 加碼門檻' : '60 = buy-more line'}</span>
        <span>100</span>
      </div>
    </div>
  </div>
  
  <div class="er-close-btn" onclick="event.stopPropagation();paToggleExpand('${ticker}')">${zh ? '收合 ▴' : 'Collapse ▴'}</div>
  `;
}

// ── 圖表拖曳讀點(兩張歷史圖共用)──
// 手指(或滑鼠)在圖上移動時:顯示垂直游標線、線上的圓點,以及一個小標籤
// (日期／當週價格／分數)。放開就消失。圖重畫(轉向、視窗變動)時只更新設定,
// 事件只綁一次,不會越綁越多。
function erAttachScrub(plot, cfg) {
  plot._erScrub = cfg;
  if (plot._erScrubBound) return;
  plot._erScrubBound = true;
  plot.style.touchAction = 'none';          // 手指在圖上滑動時頁面不跟著捲,讀點才抓得準
  plot.style.webkitUserSelect = plot.style.userSelect = 'none';
  plot.style.webkitTouchCallout = 'none';   // 關掉 iPhone 長按放大鏡
  const line = document.createElement('div');
  line.style.cssText = 'position:absolute;width:1px;background:var(--ink3);opacity:.55;pointer-events:none;display:none;';
  const tip = document.createElement('div');
  tip.style.cssText = 'position:absolute;top:0;padding:5px 8px;border-radius:8px;background:rgba(29,29,31,.92);color:#fff;font-size:11px;line-height:1.35;white-space:nowrap;pointer-events:none;display:none;z-index:3;font-variant-numeric:tabular-nums;box-shadow:0 2px 8px rgba(0,0,0,.18);';
  plot.appendChild(line); plot.appendChild(tip);
  let dots = [];
  const fmtDate = w => w ? w.replace(/-/g, '/') : '';
  function show(clientX) {
    const c = plot._erScrub; if (!c) return;
    const rect = plot.getBoundingClientRect();
    const frac = Math.min(1, Math.max(0, (clientX - rect.left - c.PADL) / c.cw));
    const i = Math.round(frac * (c.N - 1));
    const x = c.PADL + (i / (c.N - 1)) * c.cw;
    line.style.left = x + 'px'; line.style.top = c.PADT + 'px'; line.style.height = c.ch + 'px';
    const info = c.info(i);
    while (dots.length < info.points.length) {
      const d = document.createElement('div');
      d.style.cssText = 'position:absolute;width:9px;height:9px;border-radius:50%;box-shadow:0 0 0 2px var(--surface,#fff);pointer-events:none;z-index:2;';
      plot.appendChild(d); dots.push(d);
    }
    dots.forEach((d, k) => {
      const pt = info.points[k];
      if (!pt) { d.style.display = 'none'; return; }
      d.style.display = 'block'; d.style.background = pt.color;
      d.style.left = (x - 4.5) + 'px'; d.style.top = (c.PADT + pt.y - 4.5) + 'px';
    });
    tip.innerHTML = `<div style="opacity:.7;">${fmtDate(info.week)}</div>` + info.lines.join('');
    line.style.display = tip.style.display = 'block';
    // 標籤放在游標旁邊;靠右邊時改放左邊,不跑出圖外
    const tw = tip.offsetWidth;
    const left = (x + 10 + tw > rect.width) ? x - 10 - tw : x + 10;
    tip.style.left = Math.max(0, left) + 'px';
  }
  function hide() { line.style.display = tip.style.display = 'none'; dots.forEach(d => d.style.display = 'none'); }
  plot.addEventListener('pointerdown', e => { plot.setPointerCapture && plot.setPointerCapture(e.pointerId); show(e.clientX); });
  plot.addEventListener('pointermove', e => { if (e.buttons || e.pointerType === 'touch' || e.pointerType === 'mouse') show(e.clientX); });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => plot.addEventListener(ev, hide));
  plot.addEventListener('click', e => e.stopPropagation()); // 點圖不要收合卡片
}

// ── 疊線圖(分數13週置中平均 vs 價格,雙軸) ──
// 2026-07-23改版:座標軸文字改用HTML(見上方 erPlaceLabels 註解),SVG只畫線。
// viewBox直接設成容器的實際像素尺寸,1單位=1px,所以線寬與間距都不會被縮放。
function erDrawOverlayChart(series, svgId) {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  const plot = svg.parentElement;                 // .er-plot(padding即為座標軸留白)
  const xrow = document.getElementById(svgId + '-x');
  const PADL = 34, PADR = 46, PADT = 10, PADB = 6;

  const cw = Math.max(80, plot.clientWidth - PADL - PADR);
  const ch = Math.max(60, plot.clientHeight - PADT - PADB);

  const N = series.length;
  // 2026-07-23:平滑從「4週尾隨」改成「13週置中」。
  //  · 窗口拉長到13週(一季):4週壓不住百分位算法本來就有的高頻擺動,線在0-100間衝,
  //    看不出跟價格的對應關係;13週把雜訊濾掉,但「價格跌→分數升」的形狀完整留著。
  //  · 改成置中:尾隨平均的重心會落在後面約 w/2 週,13週尾隨等於整條線右移約6週,
  //    分數的轉折比價格慢半拍——而這張圖的唯一任務就是看兩條線的對應關係。
  //    延遲是平滑動作造成的副作用,不是資料本身的性質(DCA Score 描述的是當下狀態,
  //    不是落後指標)。這張圖定位為「回顧」而非「模擬當時看到的畫面」,沒有因果性限制。
  //  ⚠️ 置中會用到後面幾週的資料,但這【只用於畫線】,不進入任何分數計算。
  //    後端 historical-score.js 的 expanding window 完全沒有更動,前視偏誤防護不受影響。
  //  · 已知取捨:最右端沒有「未來」可取,只剩半個窗口,線尾會略微不如中段平滑。
  const SMOOTH_WEEKS = 13;
  const H = Math.floor(SMOOTH_WEEKS / 2);
  const scores = series.map(d => d.score);
  const smooth = scores.map((_, i) => {
    const s = scores.slice(Math.max(0, i - H), Math.min(scores.length, i + H + 1));
    return s.reduce((a, b) => a + b, 0) / s.length;
  });
  smooth[N - 1] = scores[N - 1];   // 線尾對齊最新分數,不被平滑拉走
  const prices = series.map(d => d.price);
  const pMin = Math.min(...prices), pMax = Math.max(...prices);

  svg.setAttribute('viewBox', `0 0 ${cw} ${ch}`);
  const gx  = i => (i / (N - 1)) * cw;
  const gyS = s => (1 - s / 100) * ch;
  const gyP = p => (1 - (Math.log(p) - Math.log(pMin)) / (Math.log(pMax) - Math.log(pMin))) * ch;

  let scorePath = '', pricePath = '';
  series.forEach((d, i) => {
    const c = i === 0 ? 'M' : 'L';
    scorePath += `${c}${gx(i).toFixed(1)},${gyS(smooth[i]).toFixed(1)} `;
    pricePath += `${c}${gx(i).toFixed(1)},${gyP(d.price).toFixed(1)} `;
  });

  const ticks = erPickYearTicks(series, cw, 42);
  let grid = '';
  ticks.forEach(t => {
    grid += `<line x1="${t.x.toFixed(1)}" y1="0" x2="${t.x.toFixed(1)}" y2="${ch}" stroke="#f0f0f2" stroke-width="1" stroke-dasharray="2,2"/>`;
  });

  svg.innerHTML = `${grid}
    <line x1="0" y1="${gyS(60).toFixed(1)}" x2="${cw}" y2="${gyS(60).toFixed(1)}" stroke="#e6e6ea" stroke-width="1" stroke-dasharray="3,3"/>
    <path d="${pricePath}" fill="none" stroke="#3a3a3c" stroke-width="1.3" opacity="0.5"/>
    <path d="${scorePath}" fill="none" stroke="var(--accent)" stroke-width="2.2"/>`;

  const labels = [];
  [0, 50, 100].forEach(v => labels.push({ side: 'left', text: String(v), top: PADT + gyS(v), color: 'var(--accent)' }));
  [pMin, Math.sqrt(pMin * pMax), pMax].forEach(p => labels.push({ side: 'right', text: '$' + Math.round(p), top: PADT + gyP(p) }));
  erPlaceLabels(plot, labels);
  if (xrow) erPlaceXLabels(xrow, ticks, PADL);
  erEndMarks(plot, PADL + gx(N - 1), [
    { y: PADT + gyP(series[N - 1].price), c: '#3a3a3c', t: '$' + Math.round(series[N - 1].price).toLocaleString('en-US') },
    { y: PADT + gyS(smooth[N - 1]), c: '#c8813a', t: String(Math.round(scores[N - 1])) },
  ]);

  const zhS = typeof currentLang !== 'undefined' ? currentLang === 'zh' : true;
  erAttachScrub(plot, { N, cw, ch, PADL, PADT, info: i => ({
    week: series[i].week,
    points: [{ y: gyP(series[i].price), color: '#3a3a3c' }, { y: gyS(smooth[i]), color: 'var(--accent)' }],
    lines: [`<div>$${series[i].price}</div>`,
            `<div style="color:#f0c48a;">DCA Score ${smooth[i].toFixed(0)}${zhS ? '(季平均)' : ' (quarterly avg)'}</div>`],
  }) });
}

// ── F圖(價格線+加碼強度區塊+極值標註) ──
function erDrawMainChart(series, stats, svgId) {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  const plot = svg.parentElement;
  const xrow = document.getElementById(svgId + '-x');
  const PADL = 42, PADR = 12, PADT = 10, PADB = 6;

  const cw = Math.max(80, plot.clientWidth - PADL - PADR);
  const ch = Math.max(60, plot.clientHeight - PADT - PADB);

  const N = series.length;
  const prices = series.map(d => d.price);
  const pMin = Math.min(...prices), pMax = Math.max(...prices);

  svg.setAttribute('viewBox', `0 0 ${cw} ${ch}`);
  const gx = i => (i / (N - 1)) * cw;
  const barW = cw / N;
  const gyP = p => (1 - (Math.log(p) - Math.log(pMin)) / (Math.log(pMax) - Math.log(pMin))) * ch;

  let bands = '';
  series.forEach((d, i) => {
    const c = erColorForScore(d.score);
    if (c) bands += `<rect x="${(gx(i) - barW / 2).toFixed(1)}" y="0" width="${(barW + 0.5).toFixed(1)}" height="${ch}" fill="${c}" opacity="0.85"/>`;
  });

  const yTicks = [pMin, Math.sqrt(pMin * pMax), pMax];
  let gridY = '';
  yTicks.forEach(p => {
    gridY += `<line x1="0" y1="${gyP(p).toFixed(1)}" x2="${cw}" y2="${gyP(p).toFixed(1)}" stroke="#f0f0f2" stroke-width="1"/>`;
  });

  const ticks = erPickYearTicks(series, cw, 42);
  let gridX = '';
  ticks.forEach(t => {
    gridX += `<line x1="${t.x.toFixed(1)}" y1="0" x2="${t.x.toFixed(1)}" y2="${ch}" stroke="#f0f0f2" stroke-width="1" stroke-dasharray="2,2"/>`;
  });

  let pricePath = '';
  series.forEach((d, i) => { pricePath += `${i === 0 ? 'M' : 'L'}${gx(i).toFixed(1)},${gyP(d.price).toFixed(1)} `; });

  const lastX = gx(N - 1), lastY = gyP(series[N - 1].price);

  const zh = typeof currentLang !== 'undefined' ? currentLang === 'zh' : true;
  let annotation = '';
  if (stats.longestEpisode) {
    const a = series.findIndex(d => d.week === stats.longestEpisode.start);
    const b = series.findIndex(d => d.week === stats.longestEpisode.end);
    if (a >= 0 && b >= 0) {
      const mid = Math.round((a + b) / 2);
      const label = stats.longestEpisode.weeks + (zh ? '週' : 'w');
      annotation = `
        <line x1="${gx(a).toFixed(1)}" y1="3" x2="${gx(b).toFixed(1)}" y2="3" stroke="#1d1d1f" stroke-width="1.2"/>
        <text x="${gx(mid).toFixed(1)}" y="15" text-anchor="middle" font-size="11" font-weight="650" fill="#1d1d1f">${label}</text>`;
    }
  }

  svg.innerHTML = `${bands}${gridY}${gridX}
    <path d="${pricePath}" fill="none" stroke="#3a3a3c" stroke-width="1.6" opacity="0.55"/>
    <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="3.5" fill="#3a3a3c"/>
    <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="6" fill="none" stroke="#3a3a3c" stroke-width="1" opacity="0.4"/>
    ${annotation}`;

  erPlaceLabels(plot, yTicks.map(p => ({ side: 'left', text: '$' + Math.round(p), top: PADT + gyP(p) })));
  if (xrow) erPlaceXLabels(xrow, ticks, PADL);

  erAttachScrub(plot, { N, cw, ch, PADL, PADT, info: i => ({
    week: series[i].week,
    points: [{ y: gyP(series[i].price), color: '#3a3a3c' }],
    lines: [`<div>$${series[i].price}</div>`,
            `<div style="color:#f0c48a;">DCA Score ${Math.round(series[i].score)}${series[i].score >= 60 ? (zh ? ' · 加碼' : ' · boost') : ''}</div>`],
  }) });

  // 摘要卡的成長迷你走勢圖(跟主圖用同一份資料)
  // 改版前是用 querySelector('[id^="er-growth-spark-"]') 抓「全文件第一個」,
  // 一次只展開一張卡時剛好沒事,但那是巧合。改成用ticker精準指定。
  const ticker = svgId.replace('er-main-', '');
  const spark = document.getElementById('er-growth-spark-' + ticker);
  if (spark) {
    const minV = pMin, maxV = pMax, range = (maxV - minV) || 1;
    const gW = 120, gH = 40;
    const tx = i => (i / (prices.length - 1)) * gW;
    const ty = v => gH - ((v - minV) / range) * gH;
    const line = prices.map((v, i) => `${i === 0 ? 'M' : 'L'}${tx(i).toFixed(1)},${ty(v).toFixed(1)}`).join(' ');
    const color = prices[prices.length - 1] >= prices[0] ? '#7dd3a0' : '#e08a7a';
    spark.innerHTML = `
      <path d="${line} L${gW},${gH} L0,${gH} Z" fill="${color}" opacity="0.5"/>
      <path d="${line}" fill="none" stroke="${color}" stroke-width="1.5"/>`;
  }
}
