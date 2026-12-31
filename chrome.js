/* ══════════════════════════════════════════════════════════════════
   DCAcafé 共用頁首 / 頁尾 / 安裝彈窗(sub-page chrome)
   用法:頁面放 <div id="siteHeader"></div> 與 <div id="siteFooter"></div>,
        末尾 <script src="/chrome.js"></script>。
   ════════════════════════════════════════════════════════════════════

   ⚠⚠  改這支檔之前先讀這段  ⚠⚠

   2026-09-02 起,這支檔同時負責「中英雙網址」機制。下面四段是那套機制的
   骨架,刪掉任何一段,資產頁的中文網址就會失效——而且畫面看起來正常,
   不會報錯,只有 Google 收不到中文。這種壞法很難事後發現。

     ① LOCKED / URLZH / ZH_READY / hasZh() / langHref()   語言與網址判定
     ② langCtl() / langItem()                            語言鈕與語言清單產生器
     ③ fhref()                                           頁尾連結的 /zh 前綴
     ④ HEADER 裡兩組 langCtl(...) 與 FOOTER 裡的
       langItem(...) 呼叫                                取代原本的 <button>

   兩條規則:

   · ZH_READY 陣列分成兩個獨立區塊,都不要手改:
       ZH_READY-ASSETS-START/END  由 scripts/build-i18n.py 維護(資產頁)
       ZH_READY-BLOG-START/END    由 generate_blog.py 維護(部落格文章)
     兩支程式各動各的區塊,才不會互相覆蓋。
     它決定哪些路徑有中文版;沒列進去的路徑不會加 /zh 前綴,
     這是為了避免頁尾連到不存在的網址(404)。
     首頁的 '/index.html' 也在 ASSETS 區塊裡,由 build-i18n.py 的 ROOT_PAGES
     一併產生,不用手加。它的網址是站根 / 與 /zh/(見 build-i18n.py 的
     urls_for()),而 hasZh() 會把 '/' 換算成 '/index.html' 再比對,兩邊對得上。

   · 交付這支檔的完整版之前,先確認上面四段都還在。
     用整份覆蓋的方式交付最容易把它們洗掉。

   還沒轉換的頁面(jury 等)行為完全不變,
   仍然是 localStorage + <button> 那一套,不受影響。

   語言:未鎖定頁讀寫 localStorage['dcacafe_lang'];語言鈕按下時,chrome
        換自己的字,再呼叫 window.applyPageLang(lang) 並發出 'dca:lang'
        事件,由各頁重繪自己的內文。鎖定頁則直接換網址,不走這條路。
   ════════════════════════════════════════════════════════════════════ */
(function () {
  var LANGKEY = 'dcacafe_lang';
  var FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','SF Pro Text','Helvetica Neue',Arial,sans-serif";
  /* ══ 中英雙網址(2026-09-02)══════════════════════════════════
     頁面若在 <head> 設了 window.DCA_LANG_LOCKED = true,表示它是
     「一個網址一種語言」的檔案(/asset/aapl.html 英文、/zh/asset/aapl.html 中文)。
     這種頁面:語言由網址決定,語言鈕改成真的 <a href>,Google 跟得過去。
     還沒轉換的頁面完全維持原本行為(localStorage + <button>),不受影響。 */
  var LOCKED = (window.DCA_LANG_LOCKED === true);
  var URLZH  = /^\/zh(\/|$)/.test(location.pathname);

  /* 已經有中文版的頁面。整份由 CI 自動維護,不要手加——資產頁與根目錄雙語頁
     由 scripts/build-i18n.py 產生,部落格文章由 generate_blog.py 產生。
     沒列在這裡的路徑,fhref() 不會加 /zh 前綴,避免連到不存在的網址。 */
  /* 下面這一段由 scripts/build-i18n.py 自動維護，不要手改 */
  var ZH_READY = [
  /* ZH_READY-ASSETS-START */
    '/asset/aapl.html',
    '/asset/adbe.html',
    '/asset/amd.html',
    '/asset/be.html',
    '/asset/btc.html',
    '/asset/coin.html',
    '/asset/cost.html',
    '/asset/crm.html',
    '/asset/dis.html',
    '/asset/gld.html',
    '/asset/goog.html',
    '/asset/intc.html',
    '/asset/intu.html',
    '/asset/mcd.html',
    '/asset/meta.html',
    '/asset/msft.html',
    '/asset/mstr.html',
    '/asset/mu.html',
    '/asset/nbis.html',
    '/asset/nflx.html',
    '/asset/nke.html',
    '/asset/nvda.html',
    '/asset/orcl.html',
    '/asset/sndk.html',
    '/asset/tsla.html',
    '/asset/uber.html',
    '/asset/xle.html',
    '/board.html',
    '/index.html',
    '/trending.html',
    '/insights.html',
    '/privacy.html',
    '/about.html',
    '/learn.html',
    '/backtest.html',
    '/brand.html',
    '/live.html',
    '/real-money.html',
    '/guide.html',
    '/dca-calculator.html',
  /* ZH_READY-ASSETS-END */
  /* ZH_READY-BLOG-START */
    '/blog/rich-get-richer-in-crises.html',
    '/blog/santa-claus-rally.html',
    '/blog/cowen-dynamic-dca.html',
    '/blog/amd-comeback.html',
    '/blog/gta6-sell-the-news.html',
    '/blog/invest-less-live-more.html',
    '/blog/cpi-money-depreciation.html',
    '/blog/dopamine-fomo.html',
    '/blog/seven-ais-escape-9-to-5.html',
    '/blog/contrarian-or-trend-follower.html',
    '/blog/ai-fades-quality-factor.html',
    '/blog/your-money-is-a-liability.html',
    '/blog/cowen-five-day-window.html',
    '/blog/lynch-buying-the-dip.html',
    '/blog/the-losers-game.html',
    '/blog/the-invisible-bill.html',
    '/blog/the-money-machine.html',
    '/blog/rereading-the-intelligent-investor.html',
    '/blog/capturing-luck-with-dca.html',
    '/blog/how-rich-people-spend.html',
    '/blog/price-target-2030-behavior.html',
    '/blog/method-got-you-here-wont-get-you-there.html',
    '/blog/trading-the-asset-or-the-story.html',
    '/blog/is-ai-the-next-bubble-dalio-framework.html',
    '/blog/wealth-education-gap-scam-discipline.html',
    '/blog/twenty-thousand-dollar-coffee-nasdaq-bitcoin.html',
    '/blog/price-vs-value-berkshire-nvidia-apple.html',
    '/blog/gold-paper-vs-physical.html',
    '/blog/ipo-retrace-pattern-spacex.html',
    '/blog/dca-vs-buying-the-dip.html',
    '/blog/buffett-real-advice-dca.html',
    '/blog/btc-dynamic-dca-benjamin-cowen.html',
  /* ZH_READY-BLOG-END */
    ''   /* 哨兵：兩個區塊都以逗號結尾，靠這行收尾，空字串不會配到任何路徑 */
  ];
  function hasZh(path) {
    var p = String(path).split('#')[0].split('?')[0];
    if (p === '/') p = '/index.html';   /* lang-ok:這是判斷函式本身,不是連結 */
    return ZH_READY.indexOf(p) >= 0;
  }

  /* 這一頁的「另一個語言」網址,query 與錨點原樣帶過去 */
  function langHref(l) {
    var base = location.pathname.replace(/^\/zh(?=\/|$)/, '') || '/';
    var tail = (location.search || '') + (location.hash || '');
    if (l === 'zh' && hasZh(base)) return '/zh' + base + tail;
    return base + tail;
  }

  function getLang() {
    if (LOCKED) return URLZH ? 'zh' : 'en';
    return localStorage.getItem(LANGKEY) === 'zh' ? 'zh' : 'en';
  }

  /* 鎖定頁把語言寫回 localStorage:使用者從 /zh 頁點到「還沒轉換」的頁面時,
     那些頁面仍然讀 localStorage,語言才不會突然跳回英文。 */
  if (LOCKED) { try { localStorage.setItem(LANGKEY, URLZH ? 'zh' : 'en'); } catch (e) {} }

  /* 語言鈕:鎖定頁產生 <a href>(給 Google 跟),其餘維持 <button> 原行為 */
  /* 從主畫面圖示(或桌機安裝的 App)打開,而不是從瀏覽器分頁。
     這是全站唯一的「手機會員」判斷依據——認裝置的開啟方式,不認人,
     沒有帳號也沒有後端。iOS 用 navigator.standalone,其他平台用 display-mode。
     注意它只看「這一次怎麼開的」,不代表這支裝置沒加過主畫面:
     加過的人改用 Safari 逛,這裡一樣回傳 false,而且沒有辦法分辨
     (主畫面 App 與 Safari 在 iOS 上是兩個各自獨立的儲存空間,互相讀不到)。 */
  function isStandalone() {
    try {
      return (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches)
          || window.navigator.standalone === true;
    } catch (e) { return false; }
  }

  function langCtl(cls, l, label) {
    if (LOCKED) return '<a class="' + cls + '" data-lang="' + l + '" href="' + langHref(l) + '">' + label + '</a>';
    return '<button class="' + cls + '" data-lang="' + l + '">' + label + '</button>';
  }

  /* 頁尾「語言與地區」清單的一列。刻意跟頁首的 langCtl() 分開:
     頁首是兩顆並排的切換鈕(語言一多就爆版),頁尾是可展開的清單,
     日後要加第三、第四種語言只要在 FOOTER 裡多寫一行 langItem()。

     目前所在的語言渲染成不可點的灰字(.off / .is-current),不是連結——
     一眼看得出現在在哪,也不會有人點了跳回自己這一頁。

     鎖定頁(網址決定語言)靜態產出即可,語言不會在頁內改變;
     未鎖定頁(jury.html 那類,語言存在 localStorage)必須產出 <button>,
     而且「哪一個是灰的」要由 renderChrome() 在切換當下重算。 */
  function langItem(l, label) {
    if (LOCKED) {
      var base = location.pathname.replace(/^\/zh(?=\/|$)/, '') || '/';
      /* 這一頁沒有該語言的版本時也灰掉:langHref() 在這種情況會回傳原網址,
         做成連結等於點了沒反應。 */
      var avail = (l === 'en') || hasZh(base);
      if (getLang() === l || !avail) return '<li><span class="off">' + label + '</span></li>';
      return '<li><a href="' + langHref(l) + '">' + label + '</a></li>';
    }
    return '<li><button class="flang-btn" data-lang="' + l + '">' + label + '</button></li>';
  }

  var T = {
    en: {
      footerInsights: 'Insights', footerPrivacy: 'Privacy Policy',
      /* ══ 頁尾網站地圖(2026-09-01改版)══ */
      fgStart:'Get started', fgLearn:'Go deeper', fgMember:'Mobile members', fgAbout:'About DCAcaf\u00e9',
      fCalc:'DCA Calculator', fStrategy:'Strategy DCA', fBacktest:'Backtest', fTrending:'Trending', fLive:'ST. STATION <span class="f-live">LIVE</span>', fAssets:'Asset pages',
      fLearn:'Learning Space', fInsightsLink:'Insights', fReal:'Real Money',
      fWatchlist:'Watchlist', fInstall:'Add to Home Screen', fStratMgmt:'Strategy management',
      fPrivacy:'Privacy Policy', fAbout:'About us', fValues:'Brand Value', fContact:'Contact us',
      fLangLabel:'Language & Region',
      footerNote:'The DCA Score, built from market data, helps you decide how much to put in and when. It is a tool for thinking, not a buy or sell instruction.',
      footerCopy: '\u00a9 2026 DCAcaf\u00e9. All rights reserved.',
      footerCount: 'DCA Score calculations',
      footerDisclaimer: 'DCAcaf\u00e9 is an informational tool only and does not constitute financial or investment advice. All investment decisions are made solely at your own risk. Past performance is not indicative of future results. Market data provided by Yahoo Finance. All data provided on DCAcaf\u00e9 is provided for informational purposes only, and is not intended for trading or investing purposes. Figures shown across the site are calculated from different data windows and sampling methods, so the same measure may differ slightly from one page to another.',
      navExplore: 'Explore DCA Café', navInsights: 'Insights', navContact: 'Contact Us', navLang: 'Language',
      navBacktest: 'Backtest', navLearn: 'Learning Space', navReal: 'Real Money', navBrand: 'Brand Value'
    },
    zh: {
      footerInsights: '\u6295\u8cc7\u898b\u89e3', footerPrivacy: '\u96b1\u79c1\u653f\u7b56',
      /* ══ 頁尾網站地圖(2026-09-01改版)══ */
      fgStart:'\u958b\u59cb\u67e5\u770b', fgLearn:'\u6df1\u5165\u4e86\u89e3', fgMember:'\u624b\u6a5f\u6703\u54e1', fgAbout:'\u95dc\u65bc DCAcaf\u00e9',
      fCalc:'定期定額', fStrategy:'\u7b56\u7565 DCA', fBacktest:'\u6b77\u53f2\u56de\u6e2c', fTrending:'\u4eba\u6c23\u71b1\u641c', fLive:'\u5e02\u5834\u6708\u53f0 <span class="f-live">LIVE</span>', fAssets:'\u8cc7\u7522\u9801\u9762',
      fLearn:'\u5b78\u7fd2\u7a7a\u9593', fInsightsLink:'\u6295\u8cc7\u898b\u89e3', fReal:'\u771f\u5be6\u8cc7\u91d1',
      fWatchlist:'\u81ea\u9078\u6e05\u55ae', fInstall:'\u4e00\u9375\u52a0\u5165', fStratMgmt:'\u7b56\u7565\u7ba1\u7406',
      fPrivacy:'\u96b1\u79c1\u653f\u7b56', fAbout:'\u95dc\u65bc\u6211\u5011', fValues:'\u54c1\u724c\u50f9\u503c', fContact:'\u806f\u7d61\u6211\u5011',
      fLangLabel:'\u8a9e\u8a00\u8207\u5730\u5340',
      footerNote:'DCA Score \u662f\u7531\u5e02\u5834\u6578\u64da\u7d44\u6210\u7684\u5206\u6578\uff0c\u5e6b\u4f60\u770b\u61c2\u9069\u5408\u6295\u5165\u591a\u5c11\u3001\u4ec0\u9ebc\u6642\u5019\u6295\u5165\u3002\u5b83\u662f\u7528\u4f86\u601d\u8003\u7684\u5de5\u5177\uff0c\u4e0d\u662f\u8cb7\u8ce3\u6307\u4ee4\u3002',
      footerCopy: '\u00a9 2026 DCAcaf\u00e9 \u7248\u6b0a\u6240\u6709',
      footerCount: 'DCA Score \u7d2f\u8a08\u8a08\u7b97\u6b21\u6578',
      footerDisclaimer: 'DCAcaf\u00e9 \u50c5\u4f9b\u53c3\u8003\uff0c\u4e0d\u69cb\u6210\u4efb\u4f55\u6295\u8cc7\u5efa\u8b70\u3002\u6240\u6709\u6295\u8cc7\u6c7a\u7b56\u98a8\u96aa\u7531\u4f7f\u7528\u8005\u81ea\u884c\u627f\u64d4\u3002\u904e\u53bb\u7e3e\u6548\u4e0d\u4ee3\u8868\u672a\u4f86\u7d50\u679c\u3002\u5e02\u5834\u6578\u64da\u4f86\u6e90\uff1aYahoo Finance\u3002\u7ad9\u4e0a\u5404\u9801\u7684\u8a08\u7b97\u6240\u53d6\u7684\u8cc7\u6599\u5340\u9593\u8207\u53d6\u6a23\u65b9\u5f0f\u4e0d\u5b8c\u5168\u76f8\u540c\uff0c\u540c\u4e00\u9805\u6578\u5b57\u5728\u4e0d\u540c\u9801\u9762\u53ef\u80fd\u6703\u6709\u5c0f\u5e45\u843d\u5dee\u3002DCAcaf\u00e9 \u6240\u63d0\u4f9b\u4e4b\u6240\u6709\u8cc7\u6599\u50c5\u4f9b\u53c3\u8003\u4e4b\u7528\uff0c\u4e26\u975e\u7528\u65bc\u4ea4\u6613\u6216\u6295\u8cc7\u6c7a\u7b56\u4e4b\u76ee\u7684\u3002',
      navExplore: '探索 DCA Café', navInsights: '投資見解', navContact: '聯絡我們', navLang: '支援語言',
      navBacktest: '歷史回測', navLearn: '學習空間', navReal: '真實資金', navBrand: '品牌價值'
    }
  };

  var CSS = ''
    /* ══ 頁首的定位:#siteHeader 不參與版面,position 只當預設值 ══

       ① #siteHeader{display:contents}
          inject() 只把一個 <nav> 塞進 <div id="siteHeader">,這個 div 的高度就
          等於 nav 的高度。sticky 元素只能在自己父元素的範圍內移動,可移動距離
          是零,於是頁首從來沒有黏過。display:contents 讓這個包裝層完全不生成
          盒子,nav 變成 <body> 的直接子元素,跟首頁的結構一樣,sticky 才有作用。
          (trending.html 早就自己寫了同一行,這裡把它收進共用檔。)
          也別讓外層帶 position:sticky —— 那會讓 learn / backtest / jury 這些
          「nav 是 fixed」的頁面變成 fixed 包在 sticky 裡,WebKit 會把 nav 綁到
          sticky 祖先上,橡皮筋下拉時整個頁首會離開視窗。

       ② position 用 :where() 包成零權重
          #siteHeader nav 帶 id,權重永遠贏過頁面自己寫的 nav{},於是 chrome.js
          會無聲蓋掉頁面刻意設定的定位。backtest 和 learn 是把選擇器寫成
          `html body #siteHeader nav` 硬扳回來的;jury 沒扳,它的 nav{position:fixed}
          被壓掉,而 body 照樣讓出 64px,結果頂端出現一塊空白。
          :where() 權重為零,這條就退回「頁面沒寫才生效」的預設值。

       桌機 ≥960px 維持 id 權重統一由 chrome.js 管(見下方 media query),
       那條路徑行為不變 —— 文章頁與 insights 的桌機留白 JS 都預期 fixed。 */
    + '#siteHeader{display:contents;}'
    + ':where(#siteHeader nav){position:sticky;top:0;z-index:100;}'
    + '#siteHeader nav{display:flex;justify-content:space-between;align-items:center;padding:18px 22px;background:#fff;border-bottom:1px solid #e6e6ea;box-shadow:0 1px 8px rgba(0,0,0,.05);}'
    + '#siteHeader .nav-logo{display:flex;align-items:center;text-decoration:none;}'
    + '#siteHeader .nav-right{display:flex;align-items:center;gap:14px;}'
    + '#siteHeader .nav-lang{display:flex;gap:6px;}'
    + '#siteHeader .lang-btn{padding:4px 12px;font-size:11px;border-radius:16px;border:1px solid #e6e6ea;background:transparent;font-weight:500;color:#6e6e73;cursor:pointer;font-family:' + FONT + ';transition:all .25s cubic-bezier(.4,0,.2,1);}'
    + '#siteHeader .lang-btn.active{background:#1d1d1f;color:#fff;border-color:#1d1d1f;}'
    /* ══ 頁尾字級:自成一套,不跟任何頁面共用 ══
       全站各頁的基準字級與字型都不一樣(insights/jury 15px、資產頁 16px、
       privacy 用 DM Sans),頁尾是唯一到處出現的元件,所以一律寫死、
       一律指定字型、選擇器一律帶 #siteFooter 前綴,不受各頁影響。
       要調字級只改下面這一組變數。手機值在這裡,桌機值在媒體查詢裡。 */
    + '#siteFooter{--ff-group:16px;--ff-link:15px;--ff-note:13px;--ff-mini:12px;'
    +   'font-family:' + FONT + ';}'
    + '#siteFooter .site-footer{background:#f5f5f7;border-top:1px solid #e6e6ea;padding:34px 22px 40px;}'
    + '#siteFooter .site-footer-inner{max-width:1120px;margin:0 auto;}'
    /* 頂部註腳:蘋果頁尾的開頭那段極小字 */
    + '#siteFooter .footer-note{text-align:center;font-size:var(--ff-mini);line-height:1.7;color:#86868b;padding-bottom:18px;border-bottom:1px solid #d2d2d7;}'
    /* 分組:手機摺疊(details),桌機展開成多欄 */
    + '#siteFooter .footer-cols{display:block;}'
    + '#siteFooter .fgroup{border-bottom:1px solid #d2d2d7;}'
    + '#siteFooter .fgroup > summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;padding:17px 2px;font-size:var(--ff-group);font-weight:600;color:#1d1d1f;}'
    + '#siteFooter .fgroup > summary::-webkit-details-marker{display:none;}'
    + '#siteFooter .fgroup > summary::after{content:\'\';width:8px;height:8px;border-right:1.5px solid #86868b;border-bottom:1.5px solid #86868b;transform:rotate(45deg);margin-right:4px;transition:transform .2s ease;}'
    + '#siteFooter .fgroup[open] > summary::after{transform:rotate(-135deg);}'
    + '#siteFooter .flist{list-style:none;padding:0 0 16px;margin:0;}'
    + '#siteFooter .flist li{margin:0 0 15px;}'
    + '#siteFooter .flist a{font-size:var(--ff-link);line-height:1.5;color:#424245;text-decoration:none;}'
    + '#siteFooter .flist a:hover{color:#1d1d1f;text-decoration:underline;}'
    + '#siteFooter .f-live{color:#d9463e;font-size:.78em;font-weight:700;letter-spacing:.04em;margin-left:.15em;white-space:nowrap;}'
    /* red dot on the middle of the capitals of LIVE, whatever the font: 1cap = this font's capital height */
    + '#siteFooter .f-live::before{content:"";display:inline-block;width:.62em;height:.62em;border-radius:50%;background:currentColor;margin-right:.35em;vertical-align:baseline;'
    +   'transform:translateY(calc(50% - .36em));transform:translateY(calc(50% - .5cap));}'
    /* 尚未開放 / 需要手機才能用的項目:灰掉、不可點 */
    /* 手機會員兩項:預設(手機)顯示可點的連結,灰字備份藏著。
       桌機與「已從主畫面開啟」兩種情況再由下面的規則對調,見 FOOTER ③ 的表格。 */
    + '#siteFooter .finstall,#siteFooter .fwatch,#siteFooter .fstrat{cursor:pointer;}'
    /* 已經從主畫面打開的:「加入主畫面」整項拿掉,這一組只剩自選清單 */
    + '#siteFooter.is-installed .finstall-row,#siteFooter.is-installed .fstrat-row{display:none;}'
    + '#siteFooter .flist .off{font-size:var(--ff-link);line-height:1.5;color:#aeaeb2;cursor:default;}'
    /* 資產頁清單:再摺一層,資產再多也不撐長頁面 */
    + '#siteFooter .fsub{margin:0 0 11px;}'
    + '#siteFooter .fsub > summary{list-style:none;cursor:pointer;font-size:var(--ff-link);color:#424245;display:inline-flex;align-items:center;gap:8px;padding:2px 0;}'
    + '#siteFooter .fsub > summary::-webkit-details-marker{display:none;}'
    + '#siteFooter .fsub > summary::after{content:\'\';width:6px;height:6px;border-right:1.4px solid #86868b;border-bottom:1.4px solid #86868b;transform:rotate(45deg);transition:transform .2s ease;}'
    + '#siteFooter .fsub[open] > summary::after{transform:rotate(-135deg);}'
    + '#siteFooter .fsub ul{list-style:none;padding:10px 0 0 12px;margin:0;'
    +   'display:flex;flex-wrap:wrap;gap:10px 18px;}'   /* 橫排,排滿一行再換行,資產再多也不往下長 */
    + '#siteFooter .fsub ul li{margin:0;}'
    /* 最底一列:版權、語言、免責 */
    /* 社群列:同尺寸圓形、單色圖示 */
    + '#siteFooter .footer-social{display:flex;flex-wrap:wrap;gap:12px;padding-top:20px;}'
    + '#siteFooter .footer-social a{width:40px;height:40px;border-radius:50%;background:#e8e8ed;display:flex;align-items:center;justify-content:center;transition:background .2s;}'
    + '#siteFooter .footer-social svg{width:18px;height:18px;fill:#424245;transition:fill .2s;}'
    + '@media (max-width:389px){#siteFooter .footer-social{gap:8px;}#siteFooter .footer-social a{width:36px;height:36px;}}'
    + '#siteFooter .footer-social a:hover,#siteFooter .footer-social a:focus-visible{background:#1d1d1f;outline:none;}'
    + '#siteFooter .footer-social a:hover svg,#siteFooter .footer-social a:focus-visible svg{fill:#fff;}'
    /* 累計次數翻牌:跟社群圓形同高(40px)、靠右;標題貼在數字下緣,在版權那一行的上一行。
       數字本身由 js/footer-counter.js 在頁尾快到畫面時才載入;讀不到數字就一直不顯示 */
    + '#siteFooter .footer-count{position:relative;margin-left:auto;height:40px;display:none;align-items:center;}'
    + '#siteFooter .footer-count.is-on{display:flex;}'
    + '#siteFooter .footer-count-cap{position:absolute;right:0;top:43px;font-size:calc(var(--ff-mini) - 1px);line-height:14px;color:#86868b;white-space:nowrap;}'
    + '#siteFooter .footer-bottom{display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding-top:18px;}'
    + '#siteFooter .footer-copy{font-size:var(--ff-mini);color:#86868b;}'
    /* 語言清單裡的切換鈕(未鎖定頁才會出現)。收在「關於 DCAcafé」的摺疊清單裡,
       所以要長得跟旁邊的連結一模一樣,不再是原本最底一列那種膠囊鈕。
       .is-current = 目前所在語言,比照 .off 的灰字、不可點。 */
    + '#siteFooter .flang-btn{font-size:var(--ff-link);line-height:1.5;font-family:inherit;'
    +   'background:none;border:none;padding:0;margin:0;text-align:left;color:#424245;cursor:pointer;}'
    + '#siteFooter .flang-btn:hover{color:#1d1d1f;text-decoration:underline;}'
    + '#siteFooter .flang-btn.is-current{color:#aeaeb2;cursor:default;pointer-events:none;text-decoration:none;}'
    + '#siteFooter .footer-disclaimer{font-size:var(--ff-mini);color:#86868b;line-height:1.7;margin-top:14px;}'
    /* ── 桌機:分組全部展開成四欄,摺疊箭頭收起來 ── */
    + '@media(min-width:960px){'
    + '#siteFooter{--ff-group:12px;--ff-link:12px;--ff-note:11px;--ff-mini:11px;}'
    + '#siteFooter .f-live::before{transform:translateY(calc(50% - .36em + .025em));transform:translateY(calc(50% - .5cap + .025em));}'
    + '#siteFooter .site-footer{padding:56px 40px 64px;}'
    + '#siteFooter .footer-note{padding-bottom:26px;}'
    + '#siteFooter .footer-cols{display:grid;grid-template-columns:repeat(4,1fr);gap:40px;padding:30px 0 34px;border-bottom:1px solid #d2d2d7;}'
    + '#siteFooter .fgroup{border-bottom:none;}'
    + '#siteFooter .fgroup > summary{padding:0 0 14px;cursor:default;pointer-events:none;}'
    + '#siteFooter .fgroup > summary::after{display:none;}'
    + '#siteFooter .flist{padding-bottom:0;}'
    + '#siteFooter .flist li{margin:0 0 11px;}'
    /* 桌機:手機會員兩項一起灰掉。桌機版排版還沒做,不該把人導進去 */
    + '#siteFooter .flist a.finstall,#siteFooter .flist a.fwatch,#siteFooter .flist a.fstrat{color:#aeaeb2;}'
    + '#siteFooter .flist a.finstall:hover,#siteFooter .flist a.fwatch:hover,#siteFooter .flist a.fstrat:hover{color:#86868b;}'
    + '#siteFooter .footer-bottom{padding-top:22px;}'
    + '}'
    /* 2026-08-20新增:桌機限定漢堡選單,跟index.html web.css同一套設計(hover展開,
       語言切換獨立一欄)。手機完全不受影響(.nav-menu-trigger預設display:none,
       只在≥960px media query開啟;lang-toggle在桌機才隱藏)。 */
    + '.nav-menu-trigger{display:none;}'
    + '@media (min-width:960px){'
    + '#siteHeader .nav-lang{display:none;}'
    + '.nav-menu-trigger{display:flex;align-items:center;flex-shrink:0;}'
    + '.hamburger-btn{background:none;border:none;padding:10px;cursor:pointer;color:#1d1d1f;display:flex;align-items:center;justify-content:center;border-radius:8px;transition:background .15s ease;}'
    + '.hamburger-btn:hover{background:#f5f5f7;}'
    + '.nav-menu-panel{display:none;position:absolute;top:100%;left:0;right:0;background:#f5f5f7;border-top:1px solid #e6e6ea;box-shadow:0 12px 32px rgba(0,0,0,.1);}'
    + '.nav-menu-panel.is-open{display:block;}'
    + '.nav-menu-inner{max-width:1200px;margin:0 auto;padding:56px max(40px,calc((100vw - 1200px) / 2 + 40px));display:flex;justify-content:flex-end;gap:96px;}'
    + '.nav-menu-heading{font-size:13px;letter-spacing:1.6px;text-transform:uppercase;color:#9a9a9f;font-weight:600;margin-bottom:22px;}'
    + '.nav-menu-link{display:block;font-size:20px;font-weight:500;color:#1d1d1f;text-decoration:none;margin-bottom:20px;letter-spacing:-.2px;}'
    + '.nav-menu-link:hover{color:#c8813a;}'
    + '.nav-menu-lang{display:flex;flex-direction:column;}'
    + '.nav-menu-lang-btn{display:block;background:none;border:none;padding:0;text-align:left;font-size:20px;font-weight:500;color:#9a9a9f;cursor:pointer;margin-bottom:20px;letter-spacing:-.2px;}'
    + '.nav-menu-lang-btn:hover{color:#1d1d1f;}'
    + '.nav-menu-lang-btn.active{color:#c8813a;}'
    /* 桌機:頁首統一由 chrome.js 管成 fixed,這裡刻意保留 id 權重(不用 :where),
       因為文章頁與 insights 的桌機版留白 JS 都是照「nav 是 fixed」寫的,
       讓頁面自己的 sticky 贏過來會多讓出一份空間。 */
    + '#siteHeader nav{position:fixed;top:0;left:0;right:0;z-index:200;-webkit-transform:translateZ(0);transform:translateZ(0);}'
    + '}';

  /* 語言鈕在鎖定頁是 <a>,補上 button 沒有的幾項(底線、行高、置中) */
  CSS += ''
    + '#siteHeader a.lang-btn{display:inline-block;text-decoration:none;line-height:1.35;}'
    + '.nav-menu-lang-btn{text-decoration:none;}';

  var HEADER = ''
    + '<nav>'
    + '<a class="nav-logo" href="' + fhref('/') + '">'
    + '<img src="/IMG_9110.png" alt="DCAcaf\u00e9" height="32" style="display:inline-block;vertical-align:middle;max-width:160px;object-fit:contain;" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'inline\'">'
    + '<span style="display:none;font-family:' + FONT + ';font-weight:700;font-size:20px;">DCA<span style="color:#c8813a;">cafe</span></span>'
    + '</a>'
    + '<div class="nav-right"><div class="nav-lang">'
    + langCtl('lang-btn', 'en', 'EN')
    + langCtl('lang-btn', 'zh', '\u4e2d\u6587')
    + '</div>'
    + '<div class="nav-menu-trigger">'
    + '<button class="hamburger-btn" aria-label="Menu" aria-expanded="false">'
    + '<svg width="20" height="14" viewBox="0 0 20 14" fill="none"><line x1="0" y1="1" x2="20" y2="1" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><line x1="0" y1="7" x2="20" y2="7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><line x1="0" y1="13" x2="20" y2="13" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
    + '</button>'
    + '<div class="nav-menu-panel"><div class="nav-menu-inner">'
    + '<div class="nav-menu-col"><div class="nav-menu-heading" id="t-navmenu-explore"></div>'
    + '<a class="nav-menu-link" href="' + fhref('/dca-calculator.html') + '" id="t-navmenu-calc"></a>'
    + '<a class="nav-menu-link" href="' + fhref('/trending.html') + '" id="t-navmenu-trending"></a>'
    + '<a class="nav-menu-link" href="' + fhref('/insights.html') + '" id="t-navmenu-insights"></a>'
    /* 回測已經是獨立頁面,原本這裡還停在拆頁前的 /index.html#backtest */
    + '<a class="nav-menu-link" href="' + fhref('/backtest.html') + '" id="t-navmenu-backtest"></a>'
    + '<a class="nav-menu-link" href="' + fhref('/learn.html') + '" id="t-navmenu-learn"></a>'
    + '<a class="nav-menu-link" href="' + fhref('/real-money.html') + '" id="t-navmenu-real"></a>'
    + '<a class="nav-menu-link" href="' + fhref('/brand.html') + '" id="t-navmenu-brand"></a>'
    + '<a class="nav-menu-link" href="mailto:help@dcacafe.com" id="t-navmenu-contact"></a></div>'
    + '<div class="nav-menu-col nav-menu-lang"><div class="nav-menu-heading" id="t-navmenu-lang"></div>'
    + langCtl('nav-menu-lang-btn', 'en', 'English')
    + langCtl('nav-menu-lang-btn', 'zh', '\u4e2d\u6587') + '</div>'
    + '</div></div>'
    + '</div>'
    + '</div>'
    + '</nav>';

  /* ══ 頁尾(2026-09-01改版)══
     蘋果式:頂部一段極小字註腳 → 多欄分組網站地圖 → 最底一列版權/語言/免責。
     手機:每一組是 <details>,預設收起,點標題展開。
     桌機:四欄全部展開,摺疊箭頭隱藏。
     連結一律用 fhref() 產生,會自動跟著目前網址的語言前綴走
     (之後做 /zh 雙語網址時,頁尾不用回頭改)。 */
  /* 依「目前語言」決定要不要加 /zh 前綴,不是依目前網址。
     原本判斷 !URLZH 就直接回傳,那在 /zh 頁面正確,但首頁不是 /zh 網址、
     語言存在 localStorage,結果中文首頁產出的連結全部指向英文版。
     改讀 getLang():鎖定頁由網址決定(行為不變),未鎖定頁由 localStorage 決定。
     該頁還沒有中文版就維持原網址,連過去仍是中文介面(localStorage 已同步)。 */
  function fhref(path){
    try{
      if(path.charAt(0) !== '/') return path;
      if(getLang() !== 'zh') return path;
      if(/^\/zh(\/|$)/.test(path)) return path;   /* 已經帶前綴就不重複加 */
      return hasZh(path) ? ('/zh' + path) : path;
    }catch(e){ return path; }
  }
  /* 開放給頁面自己用:首頁的熱搜卡、文章卡、分頁列等連結都該走同一套判斷,
     這樣新增頁面時只要 CI 更新 ZH_READY,兩邊自動同步,不用再改 index.html。 */
  window.dcaHref = fhref;
  function li(href, id){ return '<li><a href="' + fhref(href) + '" id="' + id + '"></a></li>'; }
  function liOff(id, tagId){
    return '<li><span class="off" id="' + id + '"></span>'
         + (tagId ? '<span class="tag" id="' + tagId + '"></span>' : '') + '</li>';
  }

  /* 頁尾的資產清單。由 scripts/build-i18n.py 依 asset/ 目錄自動維護,不要手改——
     手改的下場是新增資產後這裡漏掉(BTC 就漏過一次)。
     不讀 window.DCA_ASSETS 的原因:chrome.js 要在每一頁都能跑,而隱私政策、
     學習空間、部落格那些頁面並沒有載入 assets.js。 */
  var ASSET_LINKS = [
  /* FOOTER-ASSETS-START */
    { t:'AAPL', href:'/asset/aapl.html' },
    { t:'ADBE', href:'/asset/adbe.html' },
    { t:'AMD', href:'/asset/amd.html' },
    { t:'BE', href:'/asset/be.html' },
    { t:'BTC', href:'/asset/btc.html' },
    { t:'COIN', href:'/asset/coin.html' },
    { t:'COST', href:'/asset/cost.html' },
    { t:'CRM', href:'/asset/crm.html' },
    { t:'DIS', href:'/asset/dis.html' },
    { t:'GLD', href:'/asset/gld.html' },
    { t:'GOOG', href:'/asset/goog.html' },
    { t:'INTC', href:'/asset/intc.html' },
    { t:'INTU', href:'/asset/intu.html' },
    { t:'MCD', href:'/asset/mcd.html' },
    { t:'META', href:'/asset/meta.html' },
    { t:'MSFT', href:'/asset/msft.html' },
    { t:'MSTR', href:'/asset/mstr.html' },
    { t:'MU', href:'/asset/mu.html' },
    { t:'NBIS', href:'/asset/nbis.html' },
    { t:'NFLX', href:'/asset/nflx.html' },
    { t:'NKE', href:'/asset/nke.html' },
    { t:'NVDA', href:'/asset/nvda.html' },
    { t:'ORCL', href:'/asset/orcl.html' },
    { t:'SNDK', href:'/asset/sndk.html' },
    { t:'TSLA', href:'/asset/tsla.html' },
    { t:'UBER', href:'/asset/uber.html' },
    { t:'XLE', href:'/asset/xle.html' },
  /* FOOTER-ASSETS-END */
  ];

  /* 頁尾社群帳號:[名稱, 網址, 圖示路徑(simple-icons, 24x24)] */
  var SOCIAL = [
    ['YouTube', 'https://www.youtube.com/@DCA_cafe', 'M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z'],
    ['X', 'https://x.com/DCA_cafe', 'M14.234 10.162 22.977 0h-2.072l-7.591 8.824L7.251 0H.258l9.168 13.343L.258 24H2.33l8.016-9.318L16.749 24h6.993zm-2.837 3.299-.929-1.329L3.076 1.56h3.182l5.965 8.532.929 1.329 7.754 11.09h-3.182z'],
    ['Instagram', 'https://www.instagram.com/dcascore/', 'M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4zm7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z'],
    ['Facebook', 'https://www.facebook.com/dcascore', 'M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z']
  ];

  var FOOTER = ''
    + '<footer class="site-footer"><div class="site-footer-inner">'
    + '<div class="footer-note" id="t-footer-note"></div>'
    + '<div class="footer-cols">'

    /* ① 開始查看 */
    + '<details class="fgroup"><summary id="t-fg-start"></summary><ul class="flist">'
    +   li('/dca-calculator.html', 't-f-calc')
    +   li('/index.html', 't-f-strategy')
    +   li('/trending.html', 't-f-trending')
    +   li('/live.html', 't-f-live')   /* 即時看板:英文 ST. STATION LIVE、中文 市場月台 LIVE,LIVE 紅色小一號 */
    +   '<li><details class="fsub"><summary id="t-f-assets"></summary><ul>'
    +     ASSET_LINKS.map(function(a){
            return '<li><a href="' + fhref(a.href) + '">' + a.t + '</a></li>';
          }).join('')
    +   '</ul></details></li>'
    + '</ul></details>'

    /* ② 深入了解 */
    + '<details class="fgroup"><summary id="t-fg-learn"></summary><ul class="flist">'
    +   li('/backtest.html', 't-f-backtest')   /* 回測:懂了 DCA Score 才會想驗證,歸在「深入了解」;原本停在拆頁前的 /index.html#backtest */
    +   li('/learn.html', 't-f-learn')
    +   li('/insights.html', 't-f-insights2')
    +   li('/real-money.html', 't-f-real')
    + '</ul></details>'

    /* ③ 手機會員:三項都連到教學頁(guide.html)對應段落 #p1 #p2 #p3。
       自選清單、虛擬帳戶、配置設定、推播都綁在「有沒有從主畫面開」,
       不是帳號、也沒有後端(見 isStandalone() 的說明)。

                      手機／平板(非會員)    手機主畫面(會員)    桌機
         一鍵加入      → 教學 #p1            整項隱藏             灰字,可點
         自選清單      → 教學 #p2            → 進自選清單         灰字,可點
         策略管理      → 教學 #p3            整項隱藏             灰字,可點

       桌機灰字但可點:自選清單那些面板在桌機還沒做,導去看教學內容;
       教學頁最後一張卡的連結在桌機不可按(見 guide.html)。 */
    + '<details class="fgroup"><summary id="t-fg-member"></summary>'
    +   '<ul class="flist">'
    +     '<li class="finstall-row"><a href="' + fhref('/guide.html') + '#p1" id="t-f-install" class="finstall"></a></li>'
    +     '<li><a href="' + fhref('/guide.html') + '#p2" id="t-f-watchlist" class="fwatch"></a></li>'
    +     '<li class="fstrat-row"><a href="' + fhref('/guide.html') + '#p3" id="t-f-strat" class="fstrat"></a></li>'
    +   '</ul>'
    + '</details>'

    /* ④ 關於 */
    + '<details class="fgroup"><summary id="t-fg-about"></summary><ul class="flist">'
    +   li('/about.html', 't-f-about')
    +   li('/privacy.html', 't-f-privacy2')
    +   li('/brand.html', 't-f-values')
    +   li('mailto:help@dcacafe.com', 't-f-contact2')
    /* 語言與地區:比照上面「資產頁面」再摺一層。做成可展開的清單而不是兩顆並排的鈕,
       是為了日後加第三、第四種語言時不用改結構——.fsub ul 是 flex-wrap,排滿一行
       自動換行,語言再多也不會把頁尾拉長。
       頁首(手機的 .nav-lang、桌機的漢堡選單語言欄)仍然保留快速切換,
       兩者是「上面快速切、下面看完整清單」的分工,不是重複。 */
    +   '<li><details class="fsub"><summary id="t-f-lang"></summary><ul>'
    +     langItem('en', 'English')
    +     langItem('zh', '\u4e2d\u6587')
    +   '</ul></details></li>'
    + '</ul></details>'

    + '</div>'
    /* 社群連結列:一律同尺寸圓形 + 單色圖示,之後加平台只要在 SOCIAL 多一筆 */
    + '<div class="footer-social">' + SOCIAL.map(function (x) {
        return '<a href="' + x[1] + '" target="_blank" rel="noopener" aria-label="' + x[0] + '" title="' + x[0] + '">'
          + '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + x[2] + '"/></svg></a>';
      }).join('')
      + '<div class="footer-count" id="footerCount" role="img"><div id="footerCountBd" aria-hidden="true"></div><div class="footer-count-cap" id="t-footer-count" aria-hidden="true"></div></div>'
    + '</div>'
    + '<div class="footer-bottom">'
    +   '<div class="footer-copy" id="t-footer-copy"></div>'
    + '</div>'
    + '<div class="footer-disclaimer" id="t-footer-disclaimer"></div>'
    + '</div></footer>';

  /* 「加入主畫面」彈窗不在這裡:統一由 js/install-modal.js 提供(見下方 openInstallModal)。 */

  /* 頁尾累計次數:社群列快進到畫面(含 200px 緩衝)才載入計數翻牌檔,沒滑到頁尾的人不會多載任何東西 */
  function loadFooterCounter(f) {
    var row = f.querySelector('.footer-social');
    if (!row) return;
    var go = function () {
      if (document.getElementById('dcaFooterCounterJs')) return;
      var sc = document.createElement('script');
      sc.id = 'dcaFooterCounterJs';
      sc.src = '/js/footer-counter.js?v=103';
      document.head.appendChild(sc);
    };
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) {
        for (var i = 0; i < es.length; i++) if (es[i].isIntersecting) { io.disconnect(); go(); return; }
      }, { rootMargin: '200px' });
      io.observe(row);
    } else { go(); }
  }

  function set(id, v, html) { var e = document.getElementById(id); if (e) { if (html) e.innerHTML = v; else e.textContent = v; } }

  function renderChrome(l) {
    var t = T[l];
    /* ── 頁尾網站地圖 ── */
    set('t-footer-note', t.footerNote);
    set('t-fg-start', t.fgStart);   set('t-fg-learn', t.fgLearn);
    set('t-fg-member', t.fgMember); set('t-fg-about', t.fgAbout);
    set('t-f-calc', t.fCalc);
    set('t-f-strategy', t.fStrategy);   set('t-f-backtest', t.fBacktest);
    set('t-f-trending', t.fTrending);
    set('t-f-live', t.fLive, true);
    set('t-f-assets', t.fAssets);
    set('t-f-learn', t.fLearn);         set('t-f-insights2', t.fInsightsLink);
    set('t-f-real', t.fReal);
    set('t-f-install', t.fInstall);
    set('t-f-watchlist', t.fWatchlist);
    set('t-f-strat', t.fStratMgmt);
    set('t-f-about', t.fAbout);
    set('t-f-privacy2', t.fPrivacy);
    set('t-f-values', t.fValues);
    set('t-f-contact2', t.fContact);
    set('t-f-lang', t.fLangLabel);
    set('t-footer-copy', t.footerCopy);
    set('t-footer-count', t.footerCount);
    set('t-footer-disclaimer', t.footerDisclaimer);
    /* 未鎖定頁的語言清單:目前所在的那一個灰掉、不可點。
       鎖定頁在 langItem() 裡就已經靜態決定好了(語言不會在頁內改變),不會跑到這裡。 */
    Array.prototype.forEach.call(document.querySelectorAll('#siteFooter .flang-btn'), function(b){
      b.classList.toggle('is-current', b.getAttribute('data-lang') === l);
    });
    set('t-navmenu-explore', t.navExplore);
    set('t-navmenu-trending', t.fTrending);   /* 與頁尾同一組文案,名稱一致 */
    set('t-navmenu-insights', t.navInsights);
    set('t-navmenu-contact', t.navContact);
    set('t-navmenu-backtest', t.navBacktest);
    set('t-navmenu-calc', t.fCalc);
    set('t-navmenu-learn', t.navLearn);
    set('t-navmenu-real', t.navReal);
    set('t-navmenu-brand', t.navBrand);
    set('t-navmenu-lang', t.navLang);
    var btns = document.querySelectorAll('#siteHeader .lang-btn, #siteHeader .nav-menu-lang-btn');
    for (var i = 0; i < btns.length; i++) btns[i].classList.toggle('active', btns[i].getAttribute('data-lang') === l);
    document.documentElement.lang = l === 'zh' ? 'zh-Hant' : 'en';
  }

  function setLang(l) {
    l = (l === 'zh') ? 'zh' : 'en';
    localStorage.setItem(LANGKEY, l);
    renderChrome(l);
    /* 各頁重繪自己的內文:資產頁用 applyPageLang,首頁用自己的全域 setLang。
       兩者都試,才不會出現「按了頁尾語言鈕,頁首和內文沒跟著換」。 */
    if (typeof window.applyPageLang === 'function') { try { window.applyPageLang(l); } catch (e) { console.error(e); } }
    else if (typeof window.setLang === 'function' && window.setLang !== setLang) {
      try { window.setLang(l); } catch (e) { console.error(e); }
    }
    window.dispatchEvent(new CustomEvent('dca:lang', { detail: l }));
  }

  /* 「加入主畫面」彈窗:全站只有一份,在 js/install-modal.js。
     首頁與資產頁自己就有載入;其他頁面第一次點到時才把那支載進來再打開,
     不必每頁都多載一支檔案,文案也不會再分成好幾份各自過時。 */
  if (typeof window.openInstallModal !== 'function') {
    var loadInstall = function (cb) {
      if (window.__dcaInstallModal) { cb(); return; }
      var sc = document.createElement('script');
      sc.src = '/js/install-modal.js?v=103';
      sc.onload = cb;
      document.head.appendChild(sc);
    };
    window.openInstallModal = function (reason) { loadInstall(function () { window.openInstallModal(reason); }); };
    window.closeInstallModal = function () { var m = document.getElementById('installModal'); if (m) m.style.display = 'none'; };
  }
  window.dcaSetLang = setLang;

  /* 頁面若有自己的語言鈕(首頁右上角那組、privacy/jury 的 setLang),
     按下去只會重繪它自己的內容,頁尾不會跟著換。這裡把頁面的 setLang
     包一層,跑完之後補畫一次頁首頁尾。 */
  var relangGuard = false;
  function wrapPageSetLang(){
    var pageFn = window.setLang;
    if (typeof pageFn !== 'function' || pageFn.__dcaWrapped) return;
    var wrapped = function (l) {
      var r = pageFn.apply(this, arguments);
      if (!relangGuard) {
        relangGuard = true;
        try { renderChrome(getLang()); } catch (e) { console.error(e); }
        relangGuard = false;
      }
      return r;
    };
    wrapped.__dcaWrapped = true;
    window.setLang = wrapped;
  }

  function inject() {
    if (!document.getElementById('dcaChromeCSS')) {
      var s = document.createElement('style'); s.id = 'dcaChromeCSS'; s.textContent = CSS; document.head.appendChild(s);
    }
    var h = document.getElementById('siteHeader'); if (h) h.innerHTML = HEADER;
    wrapPageSetLang();
    var f = document.getElementById('siteFooter');
    if (f) {
      f.innerHTML = FOOTER;
      loadFooterCounter(f);
      /* 從主畫面圖示打開 → 「加入主畫面」整項隱藏(見 FOOTER ③),
         這一組就只剩可點的「自選清單」。 */
      f.classList.toggle('is-installed', isStandalone());
    }
    /* 鎖定頁的語言鈕是 <a href>,交給瀏覽器直接換網址,不掛 click */
    var btns = LOCKED ? [] : document.querySelectorAll('#siteHeader .lang-btn, #siteHeader .nav-menu-lang-btn');
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener('click', function () { setLang(this.getAttribute('data-lang')); });
    }
    /* ══ 頁尾的三件事,與頁首完全脫鉤 ══
       首頁沒有 #siteHeader(它有自己的頁首),先前這幾段被包在
       「頁首存在才執行」的判斷裡,導致首頁的頁尾語言鈕沒反應、
       桌機四欄也沒被展開。 */
    /* ① 手機會員三項:都是一般連結。從主畫面開的,「自選清單」改連到清單本身。 */
    var fWatch = document.getElementById('t-f-watchlist');
    if (fWatch && isStandalone()) fWatch.setAttribute('href', fhref('/index.html') + '#watchlist');

    /* ② 分組:手機預設收合(點標題展開),桌機一律展開。
       <details> 收合時內容不會渲染,桌機要用 JS 打開,不能只靠 CSS。 */
    (function () {
      var mq = window.matchMedia('(min-width:960px)');
      function syncGroups() {
        if (!mq.matches) return;                    // 手機:維持使用者自己的展開狀態
        Array.prototype.forEach.call(
          document.querySelectorAll('#siteFooter .fgroup'),
          function (d) { d.open = true; }
        );
      }
      syncGroups();
      if (mq.addEventListener) mq.addEventListener('change', syncGroups);
      else if (mq.addListener) mq.addListener(syncGroups);
      window.addEventListener('resize', syncGroups);
    })();

    /* ③ 語言鈕:跟頁首同一支 setLang。
       在頁尾按的人應該留在頁尾——首頁的 setLang 會重繪整頁,重繪後高度改變,
       瀏覽器會把畫面推走,所以前後把捲動位置存回去。 */
    Array.prototype.forEach.call(LOCKED ? [] : document.querySelectorAll('#siteFooter .flang-btn'), function (b) {
      b.addEventListener('click', function () {
        var y = window.pageYOffset || document.documentElement.scrollTop || 0;
        setLang(b.getAttribute('data-lang'));
        function keep(){ window.scrollTo(0, y); }
        keep();
        requestAnimationFrame(function(){ keep(); requestAnimationFrame(keep); });
        setTimeout(keep, 120);
        setTimeout(keep, 360);
      });
    });

    /* ══ 桌機漢堡選單 ══════════════════════════════════════════════
       選單只在 ≥960px 存在(.nav-menu-trigger 全域 display:none),手機不受影響。
       這一段與首頁 index.html 那份是同一套邏輯,兩邊要一起改。

       修過的兩件事,都是實測回報的:

       ① iOS 上打不開。原本只靠 mouseenter 開啟。iOS 沒有真的滑鼠,是點擊時
          瀏覽器補送假的 mouseenter 才能用;但 iOS 的 hover 狀態會黏在元素上,
          捲幾次之後再點,瀏覽器認為「本來就在 hover」不再送 mouseenter,
          選單就再也打不開,要重新整理才會好。
          → 點擊一律可切換,hover 那套只在真的有滑鼠的裝置啟用。

       ② 桌機關不掉。原本沒有任何 mouseleave,滑鼠移開選單會一直開著,
          只有點畫面別的地方才收。但也不能一移開就關——按鈕跟面板之間有
          一段沒被 hover 覆蓋到的空隙,滑鼠移過去的途中會先離開範圍、
          選單瞬間收起,裡面的連結完全點不到。
          → 移出按鈕與面板 350ms 沒有回來才自動關,點外部/點連結仍然立即關。 */
    var navTrigger = document.querySelector('#siteHeader .nav-menu-trigger');
    var navPanel = document.querySelector('#siteHeader .nav-menu-panel');
    if (navTrigger && navPanel) {
      var closeTimer = null;
      var cancelClose = function () { if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; } };
      var scheduleClose = function () {
        cancelClose();
        closeTimer = setTimeout(function () { navPanel.classList.remove('is-open'); closeTimer = null; }, 350);
      };
      navTrigger.addEventListener('click', function (e) {
        if (navPanel.contains(e.target)) return;   /* 點到選單裡的連結,交給下面的處理 */
        cancelClose();
        navPanel.classList.toggle('is-open');
      });
      if (window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
        navTrigger.addEventListener('mouseenter', function () { cancelClose(); navPanel.classList.add('is-open'); });
        navTrigger.addEventListener('mouseleave', scheduleClose);
        navPanel.addEventListener('mouseenter', cancelClose);
        navPanel.addEventListener('mouseleave', scheduleClose);
      }
      document.addEventListener('click', function (e) {
        if (!navTrigger.contains(e.target)) { cancelClose(); navPanel.classList.remove('is-open'); }
      });
      var navLinks = navPanel.querySelectorAll('.nav-menu-link, .nav-menu-lang-btn');
      for (var j = 0; j < navLinks.length; j++) {
        navLinks[j].addEventListener('click', function () { cancelClose(); navPanel.classList.remove('is-open'); });
      }
    }
    renderChrome(getLang());
    if (typeof window.applyPageLang === 'function') { try { window.applyPageLang(getLang()); } catch (e) { console.error(e); } }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', inject);
  else inject();
})();
