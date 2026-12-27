# -*- coding: utf-8 -*-
"""
DCAcafé 資產頁中英雙網址產生器
────────────────────────────────────────────────────────────────
唯一的來源是 asset/*.html（同時就是線上的英文版）。
這支程式讀它，產出三樣東西：

  1. zh/asset/*.html   中文版頁面(head 換中文;body 的靜態文字由
                       scripts/asset_static.py 從頁內 COPY 換成中文,不執行 JS 也讀得到)
  2. chrome.js         更新 ZH_READY-ASSETS 與 FOOTER-ASSETS 兩個區塊
                       （部落格那區由 generate_blog.py 管）
  3. sitemap.xml       更新資產頁區塊（中英各一筆，各帶完整 hreflang）

你要做的事只有一件：上傳 assets-data/xxx.html。其餘由 GitHub Actions 自動完成。
asset/ 與 zh/ 底下的檔案都是產物，改了下次會被蓋掉。

來源檔必須具備（由 scripts/asset-template.html 產生，照做就有）：
  · <html lang="en">
  · <link rel="canonical" href="https://dcacafe.com/asset/xxx.html">
  · <!--ZH-HEAD … ZH-HEAD--> 中文 head 區塊
  · <script>window.DCA_LANG='en';window.DCA_LANG_LOCKED=true;</script>

選配（有就會被換掉，沒有也不影響）：
  · <link rel="manifest" href="/manifest.json">
      中文版會被換成 /manifest-zh.json。兩張設定卡的差別只在起始網址
      （/ 與 /zh/）與 App 名稱。共用同一張的話，不論從哪一頁加入主畫面，
      圖示都會照那張卡上寫的網址開，等於中文使用者永遠開回英文版。
────────────────────────────────────────────────────────────────
"""
import io, os, re, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_static
import page_zh_static
import static_bake

ROOT     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETDIR = os.path.join(ROOT, 'asset')

# 根目錄的雙語頁面（非資產頁）。加一支就在這裡加一行，來源檔要有 ZH-HEAD 區塊。
# learn.html：學習空間從 index.html 的分頁抽成獨立頁面。
# backtest.html：歷史回測從 index.html 的分頁抽成獨立頁面。
# index.html：首頁。它跟其他頁唯一的差別是網址用站根 / 與 /zh/，不是 /index.html——
#             那是它 canonical 一直以來的樣子，改掉等於換一個網址從頭累積權重。
#             這個差別集中寫在 urls_for()，其餘流程完全共用。
# real-money.html：真實資金頁（真實帳戶的公開進度與做法）。圖表樣式與程式與 brand.html 共用
#                  （css/real-account.css、js/real-account.js）。
# live.html：即時看板（全螢幕／子母畫面的價格看板），場景之後可能會換，網址固定用 live。
# brand.html：品牌價值頁。全頁靠 position:sticky 做滾動敘事，
#              所以它只載 web.css、不載 main.css（main.css 的 overflow-x:hidden
#              會讓子孫的 sticky 全部失效，整頁會疊在一起）。
ROOT_PAGES = ['board.html', 'index.html', 'trending.html', 'insights.html', 'privacy.html', 'about.html', 'learn.html',
              'backtest.html', 'brand.html', 'live.html', 'real-money.html', 'guide.html']
# 自己有產生器的雙語頁(中文版不由這支產生)。目前:DCA 計算機,產生器是 scripts/build-calculator.py。
# UNLISTED_PAGES:已上線但還沒公開,只讓語言鈕切得過去,不進 sitemap(IndexNow 也就不會通知)。
# 要公開時:檔名移到 OWN_PAGES,並把 build-calculator.py 的 LISTED 改成 True 重新產生。
OWN_PAGES = ['dca-calculator.html']
UNLISTED_PAGES = []
ZHDIR    = os.path.join(ROOT, 'zh', 'asset')
CHROME   = os.path.join(ROOT, 'chrome.js')
SITEMAP  = os.path.join(ROOT, 'sitemap.xml')
SITE     = 'https://dcacafe.com'
TODAY    = datetime.date.today().isoformat()

AUTOGEN = ('<!-- \u26a0 \u9019\u652f\u6a94\u662f scripts/build-i18n.py \u81ea\u52d5\u7522\u751f\u7684\uff0c'
           '\u4e0d\u8981\u624b\u6539\u3002\u8981\u6539\u8acb\u6539 asset/%s\uff0c\u63a8\u4e0a\u53bb\u6703\u91cd\u65b0\u7522\u4e00\u6b21\u3002 -->')


def read(p):
    return io.open(p, encoding='utf-8').read()


def write(p, s):
    d = os.path.dirname(p)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    old = read(p) if os.path.exists(p) else None
    if old == s:
        return False
    io.open(p, 'w', encoding='utf-8').write(s)
    return True


# ── 從 <!--ZH-HEAD … ZH-HEAD--> 取出中文 head ────────────────────
ZHBLOCK = re.compile(r'<!--ZH-HEAD.*?ZH-HEAD-->\s*', re.S)


def pick(block, pattern):
    m = re.search(pattern, block)
    return m.group(1) if m else None


def parse_zh_head(block):
    return {
        'title': pick(block, r'<title>(.*?)</title>'),
        'desc':  pick(block, r'<meta name="description" content="(.*?)">'),
        'ogt':   pick(block, r'<meta property="og:title" content="(.*?)">'),
        'ogd':   pick(block, r'<meta property="og:description" content="(.*?)">'),
        'twt':   pick(block, r'<meta name="twitter:title" content="(.*?)">'),
        'twd':   pick(block, r'<meta name="twitter:description" content="(.*?)">'),
    }


# 選配:中文版自己的分享預覽圖。ZH-HEAD 有寫才換,沒寫就沿用英文版那張。
def parse_zh_image(block):
    return pick(block, r'<meta property="og:image" content="(.*?)">')


def urls_for(rel):
    """回傳 (英文網址, 中文網址)。

    首頁走站根 / 與 /zh/，其餘照檔名。這是整支程式裡唯一為首頁開的特例，
    理由是首頁的 canonical 一直是 https://dcacafe.com/，改成 /index.html
    在搜尋引擎眼中是換了一個網址，先前累積的東西要重來。
    """
    if rel == 'index.html':
        return SITE + '/', SITE + '/zh/'
    return '%s/%s' % (SITE, rel), '%s/zh/%s' % (SITE, rel)


def sub_once(h, pattern, repl, where):
    h2, n = re.subn(pattern, lambda m: repl, h, count=1)
    if n != 1:
        raise SystemExit('[build-i18n] %s \u627e\u4e0d\u5230\u6216\u4e0d\u552f\u4e00\uff1a%s' % (where, pattern))
    return h2


def sub_opt(h, pattern, repl, where):
    """有就換、沒有就原樣回傳，不讓建置失敗。

    跟 sub_once 的差別只在這一點。用在「不是每一頁都會有」的標記上：
    例如 PWA 的設定卡連結，只有可能被加入主畫面的頁面才放，
    其餘頁面沒有是正常的，不該因此整個建置中斷。
    where 保留著是為了跟 sub_once 同形，之後要加除錯輸出時不用改呼叫端。
    """
    h2, n = re.subn(pattern, lambda m: repl, h, count=1)
    return h2 if n == 1 else h


def build_zh(name, src, rel):
    """name 顯示用；rel 是相對站根的路徑，例如 asset/aapl.html"""
    m = ZHBLOCK.search(src)
    if not m:
        raise SystemExit('[build-i18n] %s \u7f3a\u5c11 <!--ZH-HEAD ... ZH-HEAD--> \u5340\u584a' % name)
    zh = parse_zh_head(m.group(0))
    for k, v in zh.items():
        if not v:
            raise SystemExit('[build-i18n] %s \u7684 ZH-HEAD \u5340\u584a\u7f3a\u4e86 %s' % (name, k))

    en_url, zh_url = urls_for(rel)

    zimg = parse_zh_image(m.group(0))
    h = ZHBLOCK.sub('', src, count=1)                       # 中文版不需要留這段
    if zimg:
        h = sub_opt(h, r'<meta property="og:image" content=".*?">',
                    '<meta property="og:image" content="%s">' % zimg, 'og:image')
        h = sub_opt(h, r'<meta name="twitter:image" content=".*?">',
                    '<meta name="twitter:image" content="%s">' % zimg, 'twitter:image')
    h = sub_once(h, r'<html lang="en">',
                 '%s\n<html lang="zh-Hant">' % (AUTOGEN % name), 'html lang')
    h = sub_once(h, r'<title>.*?</title>',
                 '<title>%s</title>' % zh['title'], 'title')
    h = sub_once(h, r'<meta name="description" content=".*?">',
                 '<meta name="description" content="%s">' % zh['desc'], 'description')
    h = sub_once(h, r'<meta property="og:title" content=".*?">',
                 '<meta property="og:title" content="%s">' % zh['ogt'], 'og:title')
    h = sub_once(h, r'<meta property="og:description" content=".*?">',
                 '<meta property="og:description" content="%s">' % zh['ogd'], 'og:description')
    h = sub_once(h, r'<meta name="twitter:title" content=".*?">',
                 '<meta name="twitter:title" content="%s">' % zh['twt'], 'twitter:title')
    h = sub_once(h, r'<meta name="twitter:description" content=".*?">',
                 '<meta name="twitter:description" content="%s">' % zh['twd'], 'twitter:description')
    h = sub_once(h, re.escape('<link rel="canonical" href="%s">' % en_url),
                 '<link rel="canonical" href="%s">' % zh_url, 'canonical')
    # PWA 設定卡:中文版指到自己那一張，起始網址才會是 /zh/。
    # 這條用 sub_opt 不用 sub_once —— 沒有放設定卡連結的頁面是正常的。
    h = sub_opt(h, re.escape('<link rel="manifest" href="/manifest.json">'),
                '<link rel="manifest" href="/manifest-zh.json">', 'manifest')
    # 資產頁桌面圖示的設定卡:中文版用 -zh 那張,起始網址才會是 /zh/asset/...
    h = re.sub(r'<link rel="manifest" href="/app/([a-z0-9\-]+)\.json">',
               r'<link rel="manifest" href="/app/\1-zh.json">', h, count=1)
    h = sub_once(h, re.escape('<meta property="og:url" content="%s">' % en_url),
                 '<meta property="og:url" content="%s">' % zh_url, 'og:url')
    h = sub_once(h, r'<meta property="og:locale" content="en_US">',
                 '<meta property="og:locale" content="zh_TW">\n'
                 '<meta property="og:locale:alternate" content="en_US">', 'og:locale')
    h = sub_once(h, re.escape("window.DCA_LANG='en'"),
                 "window.DCA_LANG='zh'", 'DCA_LANG')
    return h


# ── chrome.js 的 ZH_READY 清單 + 頁尾資產清單 ──────────────────
def update_chrome(names, roots):
    src = read(CHROME)
    # 每筆都帶結尾逗號，chrome.js 陣列末尾有哨兵 '' 收尾
    body = ''.join("    '/asset/%s',\n" % n for n in names)
    body += ''.join("    '/%s',\n" % n for n in roots)
    new = re.sub(
        r'(/\* ZH_READY-ASSETS-START \*/\n).*?(  /\* ZH_READY-ASSETS-END \*/)',
        lambda m: m.group(1) + body + m.group(2), src, count=1, flags=re.S)
    if new == src and 'ZH_READY-ASSETS-START' not in src:
        raise SystemExit('[build-i18n] chrome.js \u627e\u4e0d\u5230 ZH_READY-ASSETS-START/END \u6a19\u8a18')

    # 頁尾的資產連結清單：同樣依 asset/ 目錄產生，不用手改。
    # 這裡漏過一次（BTC 加進來之後頁尾沒跟上），所以改成自動維護。
    foot = ''.join("    { t:'%s', href:'/asset/%s' },\n" % (n[:-5].upper(), n) for n in names)
    new2 = re.sub(
        r'(/\* FOOTER-ASSETS-START \*/\n).*?(  /\* FOOTER-ASSETS-END \*/)',
        lambda m: m.group(1) + foot + m.group(2), new, count=1, flags=re.S)
    if new2 == new and 'FOOTER-ASSETS-START' not in new:
        raise SystemExit('[build-i18n] chrome.js \u627e\u4e0d\u5230 FOOTER-ASSETS-START/END \u6a19\u8a18')
    return write(CHROME, new2)


# ── sitemap.xml 的資產頁區塊 ────────────────────────────────────
def update_sitemap(names, roots):
    src = read(SITEMAP)
    rels = ['asset/' + n for n in names] + list(roots)
    out = []
    for rel in rels:
        en_url, zh_url = urls_for(rel)
        if rel == 'index.html':
            freq, prio = 'daily', '1.0'          # 首頁
        elif rel.startswith('asset/'):
            freq, prio = 'daily', '0.9'
        else:
            freq, prio = 'weekly', '0.8'
        alts = ('    <xhtml:link rel="alternate" hreflang="en" href="%s"/>\n'
                '    <xhtml:link rel="alternate" hreflang="zh-Hant" href="%s"/>\n'
                '    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>\n'
                ) % (en_url, zh_url, en_url)
        for loc in (en_url, zh_url):
            out.append('  <url>\n'
                       '    <loc>%s</loc>\n'
                       '    <lastmod>%s</lastmod>\n'
                       '    <changefreq>%s</changefreq>\n'
                       '    <priority>%s</priority>\n'
                       '%s'
                       '  </url>\n' % (loc, TODAY, freq, prio, alts))
    body = '\n'.join(out)
    new = re.sub(
        r'(  <!-- ASSETS-START -->\n).*?(  <!-- ASSETS-END -->)',
        lambda m: m.group(1) + body + m.group(2), src, count=1, flags=re.S)
    if new == src and 'ASSETS-START' not in src:
        raise SystemExit('[build-i18n] sitemap.xml \u627e\u4e0d\u5230 ASSETS-START/END \u6a19\u8a18')
    return write(SITEMAP, new)


def main():
    if not os.path.isdir(ASSETDIR):
        raise SystemExit('[build-i18n] \u627e\u4e0d\u5230 asset/ \u76ee\u9304')
    names = sorted(f for f in os.listdir(ASSETDIR) if f.endswith('.html'))
    if not names:
        raise SystemExit('[build-i18n] asset/ \u88e1\u6c92\u6709 .html')

    changed = []
    for n in names:
        zh = build_zh(n, read(os.path.join(ASSETDIR, n)), 'asset/' + n)
        # 資產頁的 body:英文靜態文字換成中文(文字來自頁內 COPY,與 JS 顯示的同一份)
        zh = asset_static.zh_body(zh)
        if write(os.path.join(ZHDIR, n), zh):
            changed.append('zh/asset/' + n)

    # 根目錄的雙語頁面
    done_roots = []
    for n in ROOT_PAGES:
        src = os.path.join(ROOT, n)
        if not os.path.exists(src):
            print('[build-i18n] 跳過(找不到) %s' % n)
            continue
        en = read(src)
        zh = page_zh_static.apply(n, build_zh(n, en, n), en)
        done_roots.append(n)
        if write(os.path.join(ROOT, 'zh', n), zh):
            changed.append('zh/' + n)

    # 已被刪除的資產頁,對應的中文版也要清掉
    if os.path.isdir(ZHDIR):
        for f in os.listdir(ZHDIR):
            if f.endswith('.html') and f not in names:
                os.remove(os.path.join(ZHDIR, f))
                changed.append('- zh/asset/' + f)

    if update_chrome(names, done_roots + OWN_PAGES + UNLISTED_PAGES):
        changed.append('chrome.js')
    if update_sitemap(names, done_roots + OWN_PAGES):
        changed.append('sitemap.xml')

    # 平常靠 JS 才出現的內容(頁尾、隱私政策、文章列表等)也寫進原始碼
    static_bake.bake_all()

    print('[build-i18n] \u8cc7\u7522\u9801 %d \u652f\uff1a%s' % (len(names), ', '.join(names)))
    print('[build-i18n] \u66f4\u65b0\uff1a%s' % (', '.join(changed) if changed else '\u7121\u8b8a\u5316'))


if __name__ == '__main__':
    main()
