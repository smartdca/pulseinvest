/* ══════════════════════════════════════════════════════════════
   DCAcafé 資產清單 — 單一來源(single source of truth)
   新增一支資產頁時,只要在這裡加一行(放到最上面),以下全部自動同步:
     · 首頁 POPULAR(人氣熱搜)卡片 + 分數
     · 每支資產頁底部「人氣資產」相關卡片
   排序規則:最新/最近更新的放最上面 → 首頁最左、相關卡最前。
   欄位:
     ticker  代號,同時決定資產頁網址(/asset/<小寫>.html)與卡片上顯示的字
     query   選填。送給後端 API 的代號。跟 ticker 不同時才需要填
             (例:BTC 顯示 BTC,但 Yahoo/後端要 BTC-USD)。沒填就用 ticker。
     domain  選填。logo 網域,走 cdn.tickerlogos.com。有本地圖時可省略。
     duel    選填。標記「首頁桌機對比卡」的主角。只能有一支。
             沒有任何一支標記時,自動退回清單第一支(舊行為)。
             ※ 對比卡需要另外配 VS 圖與 wordmark 圖,所以跟排序脫鉤,
               不會因為新資產置頂就被動換角。
     duelVs        選填。對比卡中間的 VS 素材圖。
     duelLogo      選填。對比卡左側徽章圖。跟 DCA_LOGO_IMG 分開:那張表是全站
                   自動查詢用的(熱搜卡/相關卡/Watchlist 都吃),對比卡的徽章是
                   每組對戰手工配的素材,兩者互不影響。沒填就退回自動查詢。
     duelWordmark  選填。對比卡左側的品牌字樣圖。沒填就整塊隱藏,不留破圖。
             ※ 這兩個欄位跟著資產走、不跟著「當週主角」走,所以檔名按對戰組合
               命名(img/duel-vs-<主角>-spy.png),換主角時不會覆蓋掉舊配色,
               之後想換回來,圖還在。
     name    顯示名{zh,en} / cat 類別
   用法:頁面 <head> 內 <script src="/assets.js"></script>(在主程式之前)。
   ══════════════════════════════════════════════════════════════ */
window.DCA_ASSETS = [
  /* 本週新資產。 */
  { ticker:'MCD', duel:true, domain:'mcdonalds.com',
    /* ── 對比卡主角素材:MCD vs SPY ─────────────────────
       徽章:logo/mcd.png(紅底 #DA291C + 金色拱門 #FFC72C,320x320 滿版方形;拱門取自 npm 套件 simple-icons 向量檔)。
       wordmark:McDonald's 官方字樣(Henry 提供的黑字圖,描成向量、去掉 ® 後上黑色),貼滿畫布。
       VS 圖由母圖換色(紅 #DA291C),scripts/duel-vs-recolor.py --color --dark-floor 1.0。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-mcd-spy.png',
    duelLogo:'/logo/mcd.png',
    duelWordmark:'img/duel-wordmark-mcd.png',
    duelWmFit:{ m:'none' },
    name:{ zh:'麥當勞', en:'McDonald\u2019s' }, cat:'value' },

  { ticker:'MSTR', domain:'strategy.com',
    /* ── 對比卡主角素材:MSTR vs SPY ─────────────────────
       徽章:logo/mstr.png(Strategy 官方頭像:橘底 #FA660F + 黑色 Strategy 字樣與 ₿,320x320;Henry 提供的官方素材)。
       wordmark:Strategy 官方橘色字樣向量檔(含 ₿ 符號),橘 #FA660F,貼滿畫布。
       VS 圖由母圖換色(橘 #FA660F),scripts/duel-vs-recolor.py --color --dark-floor 1.0。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-mstr-spy.png',
    duelLogo:'/logo/mstr.png',
    duelWordmark:'img/duel-wordmark-mstr.png',
    duelWmFit:{ m:'none' },
    name:{ zh:'Strategy', en:'Strategy' }, cat:'growth' },

  /* 新增的資產頁(只開資產頁、不做對比卡)排第二順位,在本週主角之後。 */
  { ticker:'CRM', domain:'salesforce.com', name:{ zh:'賽富時', en:'Salesforce' }, cat:'growth' },

  { ticker:'ORCL', domain:'oracle.com',
    /* ── 對比卡主角素材:ORCL vs SPY ─────────────────────
       徽章:logo/orcl.png(Oracle 紅滿版方形 + 白色橢圓環符號,320x320;Henry 提供的官方素材)。
       wordmark:Oracle 品牌字樣向量檔,Oracle 紅 #C74634,貼滿畫布(字樣偏長,寬高比約 7.7:1)。
       VS 圖由母圖換色(Oracle 紅 #C74634),scripts/duel-vs-recolor.py --color --dark-floor 1.0。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-orcl-spy.png',
    duelLogo:'/logo/orcl.png',
    duelWordmark:'img/duel-wordmark-orcl.png',
    /* 字樣跟右側 S&P 500(標準,不動)等高:依 Henry iPhone 實機截圖量測(measure-duel.py --shot)。
       量到左高 51、右高 47,左上緣高 7、下緣高 3 截圖像素 → 縮到 1.004 倍並往下 0.3px,上下緣都對齊。桌機 Henry 看過 OK,不調。必填,沒填會隱藏字樣。 */
    duelWmFit:{ m:'translateY(0.3px) scale(1.004)' },
    name:{ zh:'甲骨文', en:'Oracle' }, cat:'growth' },

  /* 資產頁內容更新後,一律搬到第二順位(本週新資產之後);原本在第二的順延到第三。 */
  { ticker:'BTC',  query:'BTC-USD',
    duelVs:'img/duel-vs-btc-spy.png',
    duelWordmark:'img/duel-wordmark-btc.png',
    name:{ zh:'比特幣', en:'Bitcoin' }, cat:'crypto' },

  { ticker:'COIN', domain:'coinbase.com',
    /* ── 對比卡主角素材:COIN vs SPY ─────────────────────
       徽章:logo/coin.png(Coinbase 藍底 + 白色 C 標誌,320x320 滿版方形;標誌取自 npm 套件 @thesvg/icons)。
       wordmark:Coinbase 品牌字樣(Simple Icons 向量檔),Coinbase 藍 #0052FF,貼滿畫布。
       VS 圖由母圖換色(Coinbase 藍 #0052FF),scripts/duel-vs-recolor.py --color。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-coin-spy.png',
    duelLogo:'/logo/coin.png',
    duelWordmark:'img/duel-wordmark-coin.png',
    /* 字樣跟右側 S&P 500(標準,不動)等高:依 Henry iPhone 實機截圖量測(measure-duel.py --shot)。
       量到左高 50、右高 47,左上緣高 7、下緣高 4 截圖像素 → 縮成 1.001 倍並往下 0.4px,上下緣都對齊。桌機沒有實機截圖,不調。必填,沒填會隱藏字樣。 */
    duelWmFit:{ m:'translateY(0.4px) scale(1.001)' },
    name:{ zh:'Coinbase', en:'Coinbase' }, cat:'growth' },

  { ticker:'INTU', domain:'intuit.com',
    /* ── 對比卡主角素材:INTU vs SPY ─────────────────────
       徽章:logo/intu.png(建置時從 Brandfetch 自動下載的滿版方形圖,藍底白字 intuit)。
       wordmark:從徽章取出白字當透明度,上 Intuit 藍 #236CFF,貼滿畫布(Simple Icons 只有舊版大寫字樣)。
       VS 圖由母圖換色(Intuit 藍 #236CFF),scripts/duel-vs-recolor.py --color。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-intu-spy.png',
    duelLogo:'/logo/intu.png',
    duelWordmark:'img/duel-wordmark-intu.png',
    /* 字樣跟右側 S&P 500(標準,不動)等高:依 Henry iPhone 實機截圖量測(measure-duel.py --shot)。
       量到左高 85、右高 95,左下緣高 8 截圖像素 → 放大 1.118 倍並往下 0.7px,上下緣都對齊(Henry 指定以下緣對齊)。
       這個欄位一定要填:沒填的話首頁程式會把左側字樣整塊隱藏。 */
    duelWmFit:{ m:'translateY(0.7px) scale(1.118)' },
    name:{ zh:'Intuit', en:'Intuit' }, cat:'growth' },

  /* 舊資產重新置頂:資產頁內容更新後搬回最上面(首頁熱搜卡最左、相關卡最前)。
     置頂只看排序;對比卡主角另看 duel 標記,所以不會跟著換。 */
  { ticker:'SNDK', domain:'sandisk.com',
    /* ── 對比卡主角素材:SNDK vs SPY ─────────────────────
       徽章:logo/sndk.png(建置時從 Brandfetch 自動下載的滿版方形圖,紅底白 S)。
       wordmark:SanDisk 品牌字樣(Simple Icons 向量檔),SanDisk 紅 #E2231A,貼滿畫布。
       VS 圖由母圖換色(SanDisk 紅 #E2231A),scripts/duel-vs-recolor.py --color。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-sndk-spy.png',
    duelLogo:'/logo/sndk.png',
    duelWordmark:'img/duel-wordmark-sndk.png',
    /* 字樣微調:之後換回主角時,用 Henry iPhone 實機截圖量測(measure-duel.py --shot)。必填,沒填會隱藏字樣。 */
    duelWmFit:{ m:'translateY(0px)' },
    name:{ zh:'SanDisk', en:'SanDisk' }, cat:'growth' },

  /* 只開資產頁、不做對比卡(duel 不填):週選資產之外的加開資產。 */
  { ticker:'BE', domain:'bloomenergy.com', name:{ zh:'Bloom Energy', en:'Bloom Energy' }, cat:'growth' },
  { ticker:'COST', domain:'costco.com', name:{ zh:'好市多', en:'Costco' }, cat:'growth' },

  { ticker:'DIS', domain:'disney.com', name:{ zh:'迪士尼', en:'Disney' }, cat:'growth' },

  { ticker:'INTC', domain:'intel.com', name:{ zh:'英特爾', en:'Intel' }, cat:'growth' },

  { ticker:'MSFT', domain:'microsoft.com', name:{ zh:'微軟', en:'Microsoft' }, cat:'growth' },

  { ticker:'NVDA', domain:'nvidia.com', name:{ zh:'輝達', en:'NVIDIA' }, cat:'growth' },

  { ticker:'NBIS',
    /* ── 對比卡主角素材:NBIS vs SPY ─────────────────────
       徽章:logo/nbis.png(建置時從 Brandfetch 自動下載的滿版方形圖,螢光黃綠底 + 深藍 N)。
       wordmark:NEBIUS 品牌字樣(LobeHub 圖示庫的向量檔),深藍 #052A42,貼滿畫布。
       VS 圖由 META 母圖換色(螢光黃綠 #E2FF4D,Henry 選定),scripts/duel-vs-recolor.py --color。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-nbis-spy.png',
    duelLogo:'/logo/nbis.png',
    duelWordmark:'img/duel-wordmark-nbis.png',
    /* 字樣跟右側 S&P 500(標準,不動)等高:依 Henry iPhone 實機截圖量測(measure-duel.py --shot),只影響這支的對決卡字樣。
       桌機沒有實機截圖,不調。 */
    duelWmFit:{ m:'translateY(0.4px)' },
    name:{ zh:'Nebius', en:'Nebius' }, cat:'growth' },

  { ticker:'GLD',
    /* ── 對比卡主角素材:GLD vs SPY ──────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       第二支 ETF,沒有自己的 logo:徽章自製(金色漸層底 + 白字 GLD,色票取自 Henry 給的參考圖);
       wordmark 是「GLD ETF」字樣,字高對齊右側 S&P 500,顏色金 #C9A24A。
       VS 圖由 META 母圖換色(金 #C9A24A),scripts/duel-vs-recolor.py --color。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-gld-spy.png',
    duelLogo:'/logo/gld.png',
    duelWordmark:'img/duel-wordmark-gld.png',
    name:{ zh:'黃金 ETF', en:'Gold ETF' }, cat:'etf' },

  { ticker:'XLE',
    /* ── 對比卡主角素材:XLE vs SPY ──────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       第一支 ETF:徽章用 Henry 給的青藍底波浪標誌(SVG 轉 320x320);
       wordmark 是「XLE ETF」字樣,字高對齊右側 S&P 500,顏色跟徽章同一個青藍 #00B8D4。
       VS 圖由 META 母圖換色(青藍 #00B8D4),scripts/duel-vs-recolor.py --color。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-xle-spy.png',
    duelLogo:'/logo/xle.png',
    duelWordmark:'img/duel-wordmark-xle.png',
    name:{ zh:'能源 ETF', en:'Energy ETF' }, cat:'etf' },

  { ticker:'GOOG',
    /* ── 對比卡主角素材:GOOG vs SPY ────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       VS 圖主色是藍色,直接沿用母圖 duel-vs-meta-spy.png(本來就是藍煙)。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-goog-spy.png',
    duelLogo:'/logo/goog.png',
    duelWordmark:'img/duel-wordmark-goog.png',
    name:{ zh:'Google', en:'Google' }, cat:'growth' },

  { ticker:'NKE',
    /* ── 對比卡主角素材:NKE vs SPY ──────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       VS 圖主色同為黑色,直接沿用 AMD/UBER 那張(由 META 母圖換色)。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-nke-spy.png',
    duelLogo:'/logo/nke.png',
    duelWordmark:'img/duel-wordmark-nke.png',
    name:{ zh:'耐吉', en:'Nike' }, cat:'growth' },

  { ticker:'ADBE',
    /* ── 對比卡主角素材:ADBE vs SPY ─────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       VS 圖由 META 母圖換色(Adobe 紅 #FA0F00),scripts/duel-vs-recolor.py --color。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-adbe-spy.png',
    duelLogo:'/logo/adbe.png',
    duelWordmark:'img/duel-wordmark-adbe.png',
    name:{ zh:'Adobe', en:'Adobe' }, cat:'growth' },

  { ticker:'UBER',
    /* ── 對比卡主角素材:UBER vs SPY ─────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       VS 圖主色同為黑色,直接沿用 AMD 那張(由 META 母圖換色)。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-uber-spy.png',
    duelLogo:'/logo/uber.png',
    duelWordmark:'img/duel-wordmark-uber.png',
    name:{ zh:'優步', en:'Uber' }, cat:'growth' },

  { ticker:'AMD',
    /* ── 對比卡主角素材:AMD vs SPY ──────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       VS 圖是拿 META 那張當母圖、只把左半邊煙霧換色(黑),
       形狀與透明度跟 META 那張逐點相同,所以版面位置不會動。
       規格與做法見根目錄 HANDOFF 每週新增資產.md。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-amd-spy.png',
    duelLogo:'/logo/amd.png',
    duelWordmark:'img/duel-wordmark-amd.png',
    name:{ zh:'超微', en:'AMD' }, cat:'growth' },

  { ticker:'META',
    /* ── 對比卡主角素材:META vs SPY ─────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       規格見根目錄 HANDOFF_對決卡換主角.md。
       ※ wordmark 圖做成「字貼滿畫布、不留白」,字高由 CSS 的
         .duel-wordmark img{height} 直接決定;右側 S&P 500 的字級要跟著重算。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-meta-spy.png',
    duelLogo:'/logo/meta.png',
    duelWordmark:'img/duel-wordmark-meta.png',
    name:{ zh:'Meta', en:'Meta' }, cat:'growth' },

  { ticker:'MU',
    /* ── 對比卡主角素材:MU vs SPY ───────────────────────
       三張圖一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       規格見根目錄 HANDOFF_對決卡換主角.md:
         duelVs 畫布 720x693、煙霧佔高 62.8%、VS 字水平置中
         duelWordmark 標誌貼滿畫布(不留白),字母高自動對上右側 S&P 500
         duelLogo 320x320 實心滿版,圓角由徽章裁切
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-mu-spy.png',
    duelLogo:'/logo/mu.png',
    duelWordmark:'img/duel-wordmark-mu.png',
    name:{ zh:'美光', en:'Micron' }, cat:'growth' },

  { ticker:'TSLA',
    /* ── 對比卡主角素材:TSLA vs SPY ─────────────────────
       三張圖是一組,換主角時一起換,並把 duel:true 一起搬過去
       (duel 決定對比卡主角,也決定卡片下方回測連結指向哪一支)。
       BTC 的原圖都還在:img/duel-vs-btc-spy.png / img/duel-wordmark-btc.png
       ※ duelVs 的畫布必須是 720x693,duelWordmark 是 4.59 的比例。
         這兩個比例決定它們在版面裡佔多寬,換圖時比例不同,兩側徽章就會移動。
         CSS 那三個 transform 值是固定的,一切適配都在出圖階段完成。
       ──────────────────────────────────────────────── */
    duelVs:'img/duel-vs-tsla-spy.png',
    duelLogo:'/logo/tsla.png',
    duelWordmark:'img/duel-wordmark-tsla.png',
    name:{ zh:'特斯拉', en:'Tesla' }, cat:'growth' },

  { ticker:'NFLX', domain:'netflix.com',
    duelVs:'img/duel-vs-nflx-spy.png',
    duelWordmark:'https://commons.wikimedia.org/wiki/Special:FilePath/Netflix_2015_logo.svg',
    name:{ zh:'網飛', en:'Netflix' }, cat:'growth' },

  { ticker:'AAPL', domain:'apple.com',  name:{ zh:'蘋果', en:'Apple'  }, cat:'growth' },
];

/* ══════════════════════════════════════════════════════════════
   Logo 修補表 — 共用單一來源
   用途:第三方 logo CDN 抓不到、或抓到的圖很醜(長條 wordmark、低解析)時,
        在這裡指一張自己放的本地圖,優先於所有 CDN 與自動查詢。
   吃這張表的地方(全部自動,不用改程式):
     · 首頁熱搜卡、桌機對比卡、本週精選、Today's Brew、Watchlist
       → 都走 js/logo.js 的 createLogoImg()
     · 資產頁 hero 大 logo、底部相關卡
   ※ 這張表不限於有資產頁的資產,任何代號都可以修補。
   ※ 新增方式:把方形去背 PNG 放到 repo 的 /logo/ 底下,再加一行。
     檔名一律小寫,副檔名 .png,注意 iOS 拖放上傳可能夾帶開頭空白。
   ══════════════════════════════════════════════════════════════ */
window.DCA_LOGO_IMG = {
  BTC: '/logo/btc.png',
  SPY: '/logo/spy.png',
  INTU: '/logo/intu.png',
  COIN: '/logo/coin.png',
  ORCL: '/logo/orcl.png',
  MSTR: '/logo/mstr.png',
  MCD:  '/logo/mcd.png',
  QQQ: '/logo/qqq.png',
  /* 每週主角:熱搜卡、相關卡、資產頁頂部的 Logo 一律用對決卡確認過的同一張徽章,
     不交給 Brandfetch 自動查(GOOG 查到的是 Alphabet 字樣,跟確認過的 G 不一致)。
     之後新增資產時,duelLogo 那張圖做好就順手在這裡加一行。 */
  DIS:   '/logo/dis.png',
  NBIS:  '/logo/nbis.png',
  SNDK:  '/logo/sndk.png',
  NVDA:  '/logo/nvda.png',
  GLD:   '/logo/gld.png',
  XLE:   '/logo/xle.png',
  GOOG: '/logo/goog.png',
  NKE:   '/logo/nke.png',
  ADBE:  '/logo/adbe.png',
  UBER:  '/logo/uber.png',
  AMD:   '/logo/amd.png',
  META:  '/logo/meta.png',
  MU:    '/logo/mu.png',
  TSLA:  '/logo/tsla.png',
  SPCX:  '/logo/spcx.png',
};
