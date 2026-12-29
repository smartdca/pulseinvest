# HANDOFF — 新頁面建立流程

做一個新頁面（例如「真實資金」`real-money.html`）之前先讀這份。
這些全是每一頁的基本盤，**開工前就一次做齊、一次給 Henry 看，不要一項一項討論**。
真實資金頁當初就是因為這些沒在開工前講清楚，來回改了很多輪。

---

## 一、開工前先做的三件事

1. 先對照下面「二、每頁基本盤清單」，缺什麼一次補齊。
2. 版面／UI 一次給 mockup（手機 390×777、桌機 1280×800，中英文各一張），讓 Henry 一次看完、一次給意見。
3. Henry 說完意見後**一次改完**，驗證過再給他看。他說「推」才推。

---

## 二、每頁基本盤清單

### 頁面 head
- `<title>`、`description`、`canonical`
- 內文剛好一個 `<h1>`（頁面主標題，中英文都要在原始碼裡讀得到）；其他段落標題用 `<h2>`
- `hreflang`（`en`、`zh-Hant`、`x-default`）
- Open Graph／Twitter 分享標籤與 `og-image`
- `apple-touch-icon`、favicon
- GA4 統計碼
- 桌機預覽開關（`?desktop=1`／`?desktop=0`，必須放在 viewport 之後、CSS 之前）
- 語言鎖：`window.DCA_LANG='en'` 與 `DCA_LANG_LOCKED`（語言由網址決定）

### 共用元件
- `<div id="siteHeader">` 與 `<div id="siteFooter">`，頁面最後載入 `chrome.js`
- 選單、頁尾的連結文字寫在 `chrome.js` 的 EN／ZH 兩份字典，**兩份都要加**
- 手機安全區：頂部用 `env(safe-area-inset-top)`

### 互動基本功能
- **下拉重新整理**：iOS Safari 與加到主畫面的 PWA 都沒有原生下拉更新。頁面最後加一行
  `<script src="/js/pull-refresh.js?v=版號"></script>` 即可。規則：頁面在最頂端、拉超過 110px、拖超過 0.3 秒才算；橫向滑動不算；更新後留在原本語言。
  （目前只有首頁 `index.html` 有自己的一份，其他舊頁面都沒有，新頁面請加。）
- **圖表提示框**（共用 `js/real-account.js`）：手機要「按住」有資料的位置約 0.35 秒才出現，上下滑與輕點不會跳出；資料範圍外的空白處（刻度區、還沒到的月份）不反應；電腦滑過去才顯示。提示框做成跟下方表格同樣列數的小表格，剛好蓋住表格，資產再多也不會蓋到圖。
- 可左右滑動的區塊（磁鐵卡片）：每一排各自滑動，不要連動。

### 中文版機制（不要手改 `/zh`）
- 中文版由 `scripts/build-i18n.py` 從英文版自動產生。新頁面要把檔名加進 `ROOT_PAGES`。
- 中文 head 文案寫在英文檔的 `ZH-HEAD` 註解區塊。
- 頁面內中英文字串：英文寫在 HTML，載入時依 `window.DCA_LANG` 換成中文。
- 給 AI 爬蟲（不執行 JS）：首頁／learn／brand／guide／real-money 的中文版，建置時就由 `scripts/page_zh_static.py` 把同一份中文寫進靜態 HTML。中文來源照舊放頁內（首頁 `T.zh`＋`setLang()` 的 `ids`；guide 用 `data-zh`；learn 的 `T.zh`＋`FAQ.zh`；brand 的 `var ZH`；real-money 的 `if(ZHL){…}` 區塊只能寫 `$('id').textContent=`／`.innerHTML=`）。改這些寫法要同步改 `scripts/page-zh-copy.js`，否則建置會停下來。新頁面要同樣處理，在 `page_zh_static.PAGES` 加檔名並寫一個轉接。
- 首頁英文版 `index.html` 是原稿：`scripts/sync-home-static.py`（Build assets + i18n 每次跑）把 `ids` 清單對應元素的靜態文字同步成 `T.en`，有改動就由 bot 一起 commit。改首頁英文文案只要改 `T.en`，HTML 裡的靜態字會自動跟上；改了 HTML 靜態字但沒改 `T.en`，會被蓋回 `T.en`。
- 結構化資料（給 AI 搜尋讀，訪客看不到）：`learn.html` 的 FAQPage（`faqLd`，來源是頁內 `FAQ` 資料，「回報 bug」那則不放）、`brand.html` 的 DCA Score 定義（`termLd`，來源是長文 `#what-is-dca-score` 小標下一段）。英文版由 `sync-home-static.py` 重產寫回原稿，中文版由 `page_zh_static.apply()` 寫進 `zh/`。**不要手改這兩段 ld+json**，改 FAQ 資料或長文定義句就會自動跟上。`brand.html` 長文的 `#what-is-dca-score` 小標和緊接的那一段不能拿掉，否則建置會停。
- 頁面裡有寫死 `/頁面.html` 的連結：改用 `window.dcaHref`，或加 `lang-ok` 註解說明，否則 `check-links` 會擋。
- **`.github/workflows/build-i18n.yml` 的 `paths` 清單要加上新頁面檔名**，否則之後單獨改這一頁不會觸發建置、中文版不會更新（真實資金頁當初就漏了）。
- `sitemap.xml`、選單 `ZH_READY` 清單由 CI 自動維護，不要手改。

### 版號與檢查
- 共用檔（`chrome.js`、`assets.js`、`css/*.css`、`js/*.js`）全站同一個版號。**改了任何一支共用檔的內容，全站版號一起跳下一號**；只是新增一支共用檔並引用目前版號則不用跳。
- 推送前跑 `python3 scripts/check-links.py`，通過才推。
- 一次推送 = 一個 commit。推完等 `Build assets + i18n` 與 `Publish Blog` 都綠勾，再請 Henry 用手機測。

---

## 三、版面規則（Henry 的定案）

1. **每一屏高度填滿手機畫面**（跟首頁一樣，用 `100dvh`），**裡面的尺寸全部固定**：字、數字、卡片、圖表高度都用固定像素，調好就不會動。多出來的高度變成留白，不要拿去撐大元件。
2. **不要用 `vh`／`svh` 讓字跟著畫面縮放**。Safari 網址列收合時畫面高度會變，字會跟著放大縮小，Henry 明確說這不對。
3. 第一屏不要留首頁「金句」那塊空白；Hero 從頂部 Logo 列下方約 66px 開始。
4. 手機基準畫面 390×777（含頂部 Logo 列），桌機基準 1280×800。矮的手機多滑一點是可接受的。
5. **中文與英文各量一次**，兩種語言都要剛好一屏。英文字比較長，英文的輔助文案（導讀、卡片說明）要寫得跟中文差不多長，不要讓英文版的磁鐵、圖表被擠矮。
6. 數字要大：手機磁鐵數字目前 56px、桌機約 92px；正負值要用對應顏色（綠漲紅跌）。
7. 桌機磁鐵一次顯示約 3.25 張，露出一點下一張提示可以滑；圖表左右並排。

### 換行與排版
- **自然排滿**，不要每句強制換行。只把不該被拆開的詞組鎖住（`white-space:nowrap` 的 `<span class="nw">`，英文用不斷行空白），例如「投資幫手」「規劃預算」「DCA Score」「Past results ≠ future results」。
- 避免字落在行尾單獨一個字、數字或符號被切斷。
- 頁面最下面的長段小字用 `text-align:justify`（左右對齊）從頭排到尾，不要加 `text-wrap:pretty`（會讓右邊參差不齊）。
- 小字區塊不要標題、不要條列，用 1、2、3、4 編號的短段落，全部同一種灰色小字。

---

## 四、文案硬規則（同 `CLAUDE.md`）

- 任何檔案不出現日期（包含註解、版號字串）。
- 「DCA Score」一律寫全，不縮寫。
- UI 文案不用「建議」；唯一例外是 Henry 已確認的警語「不構成投資建議」。
- 倍數永遠 ≥ 1.0，只加碼不減碼；所有資產同一套公式。
- 頁面文案以系統或分數為主詞。

---

## 五、這次（真實資金頁）重工的原因，之後別再犯

| 狀況 | 原因 | 預防 |
|---|---|---|
| 反覆調整第一屏高度 | 照 Safari 最矮高度量，實際手機畫面更高，底下露出下一段 | 一開始就用 390×777 與 1280×800 兩個基準驗證 |
| 磁鐵滑動時放大縮小 | 字大小用畫面高度算，網址列收合時畫面高度變動 | 字與卡片固定像素 |
| 中文被縮小 | 為了讓英文放得進去，把兩種語言一起縮 | 中英文各自量，縮短英文輔助文案 |
| 圖表一滑就跳出提示 | 觸控一碰就啟動 | 按住才啟動，空白處不反應 |
| 提示框蓋不全、看不懂 | 浮動小框，格式用點號串接 | 做成同欄位小表格蓋住表格 |
| 文字斷在奇怪的地方 | 沒處理換行 | 鎖詞組、小字用 justify |
| 沒有下拉更新 | 這功能只在首頁，沒人記得 | 列入基本盤，用共用 `js/pull-refresh.js` |
| 中文版沒跟著更新 | workflow 的 `paths` 沒列新頁面 | 新頁面一併加進 `build-i18n.yml` |
| 兩張圖寬度看起來不同 | 刻度標籤寬度不同 | 量過其實相同，不用處理；若要完全對稱再固定標籤寬度 |

---

## 六、本機預覽與驗證小抄

- 預覽：在 repo 根目錄 `python3 -m http.server 8765`，用 Playwright 截圖。手機 390×777（`isMobile`、`hasTouch`），桌機 1280×800。中文版把 `window.DCA_LANG='en'` 換成 `'zh'` 來看。
- 量測項目：第一屏底部是否剛好等於畫面高度、卡片文字是否被截斷、中英文高度差。
- 觸控測試：用 CDP 的 `Input.dispatchTouchEvent` 模擬輕點、上下滑、按住。
- 沙盒網路限制：無法直接連 Alpaca、GitHub secrets；需要驗證券商時用 GitHub Actions 手動流程。

---

## 七、已知待辦與缺口

- 其他舊頁面（學習、洞察、回測、品牌價值…）沒有下拉更新；各頁的主題色、加到主畫面設定、手機全螢幕設定也不一致。要統一需要 Henry 決定。
- 真實資金頁後續：教學區塊與「複製給 AI 的提示」、匿名查詢紀錄與隱私政策補充、英文文案微調、更多券商串接與開戶選項（廣告／佣金方向）。
- 收尾清理：刪除 `smartdca/Proxy` 裡測試用的 `paper-test.yml`；Henry 要刪除 GitHub 的 `PAPER_KEY_ID`、`PAPER_SECRET` 兩個 Secrets，並重新產生 Alpaca 模擬帳戶金鑰。
