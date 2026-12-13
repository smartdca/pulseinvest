# -*- coding: utf-8 -*-
"""
資產頁靜態內容(給不執行 JS 的 AI 爬蟲讀的部分)
────────────────────────────────────────────────────────────────
build-assets.py 與 build-i18n.py 共用。做三件事:

  1. 把每天收盤後更新的 scores.json 分數寫進頁面:
     · COPY.asset 的 score / tier / multiplier / updatedAt 換成真實值,
       price / change 換成「—」(scores.json 沒有價格,不留假價格)。
       以前這裡是當初抽範本留下的示範值(例如 NVDA 寫 62、AAPL 的價格),
       讀原始碼的爬蟲會把它當成真的分數。
     · HERO 的分數、加碼倍數、分數解讀句、資料更新時間,以及結尾段的分數句,
       直接寫進靜態 HTML。瀏覽器載入後 JS 會照常換成即時值,訪客看到的畫面不變。
     · 資料更新時間是產物裡唯一允許的日期(Henry 同意的排程資料例外):
       沒有日期的金融數字被 AI 引用時最容易誤導。
       title / description 刻意不放分數:搜尋結果摘要會快取好幾天。

  2. 中文版(build-i18n.py)的 body:把英文靜態文字換成中文。
     中文文字一律從頁內 COPY 讀(scripts/asset-copy.js),跟 JS 顯示的是同一份,
     不另外手寫中文副本。

  3. 找不到分數(例如新資產還沒跑過分數流程)時,分數相關欄位維持「—」,
     絕不留下別支資產或示範用的數字。
────────────────────────────────────────────────────────────────
"""
import io, json, os, re, subprocess, tempfile, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORES = os.path.join(ROOT, 'scores.json')
COPYJS = os.path.join(ROOT, 'scripts', 'asset-copy.js')


def die(msg):
    raise SystemExit('[asset-static] ' + msg)


# ── 分數 ───────────────────────────────────────────────────────
def load_scores():
    """回傳 {查詢代號大寫: {'s': 分數, 'at': Unix 秒, 'm': 倍數(可能沒有)}}。沒檔案就空的。"""
    try:
        return json.load(io.open(SCORES, encoding='utf-8')).get('scores', {}) or {}
    except Exception:
        return {}


def tier_from_score(s):
    # 與 js/asset-page.js 的 tierFromScore 相同
    return 'D' if s >= 90 else 'C' if s >= 80 else 'B' if s >= 60 else 'A'


def score_info(scores, query):
    rec = scores.get((query or '').upper())
    if not rec or not isinstance(rec.get('s'), (int, float)):
        return None
    s = int(round(rec['s']))
    m = rec.get('m')
    return {'score': s, 'tier': tier_from_score(s),
            'mult': float(m) if isinstance(m, (int, float)) else None,
            'at': int(rec.get('at') or 0)}


def patch_asset_block(asset, info, name):
    """把 ASSET 區塊(COPY.asset 的原始碼)裡的示範值換成真實值或「—」。"""
    def sub1(pat, repl, what):
        new, n = re.subn(pat, lambda m: repl, asset, count=1)
        if n != 1:
            die('%s 的 ASSET 區塊找不到 %s' % (name, what))
        return new

    asset = sub1(r"\bprice:\s*'[^']*'", "price:'—'", 'price')
    asset = sub1(r"\bchange:\s*\{[^}]*\}", "change:{ txt:'—', dir:'' }", 'change')
    if info:
        tail = ", multiplier:%s" % ('%g' % info['mult']) if info['mult'] is not None else ''
        asset = sub1(r"\bscore:\s*[\d.]+\s*,\s*tier:\s*'[A-D]'",
                     "score:%d, tier:'%s'%s" % (info['score'], info['tier'], tail), 'score/tier')
        # 毫秒數字(不是日期字串):JS 的 fmtUpdatedUTC 用 new Date() 讀,數字也行
        asset = sub1(r"\bupdatedAt:\s*null", "updatedAt:%d" % (info['at'] * 1000), 'updatedAt')
    else:
        asset = sub1(r"\bscore:\s*[\d.]+\s*,\s*tier:\s*'[A-D]'", "score:null, tier:'A'", 'score/tier')
    return asset


# ── 讀頁內的 COPY ──────────────────────────────────────────────
def load_copy(html):
    fd, path = tempfile.mkstemp(suffix='.html')
    try:
        with io.open(fd, 'w', encoding='utf-8') as f:
            f.write(html)
        out = subprocess.run(['node', COPYJS, path], capture_output=True, text=True)
    finally:
        os.remove(path)
    if out.returncode != 0:
        die('讀不到頁內的 COPY:' + out.stderr.strip())
    return json.loads(out.stdout)


class Ctx(object):
    """跟 js/asset-page.js 的 px / ip / R 同義。"""
    def __init__(self, C, lang):
        self.C, self.lang = C, lang
        self.A, self.U, self.BK = C['asset'], C['ui'], C['banks']

    def px(self, o):
        if isinstance(o, dict) and ('zh' in o or 'en' in o):
            return o.get(self.lang)
        return o

    def ip(self, s):
        s = '' if s is None else str(s)
        sc = self.A.get('score')
        return s.replace('{T}', self.A['ticker']).replace('{S}', '' if sc is None else str(sc))

    def R(self, o):
        return self.ip(self.px(o))


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def stamp(ms):
    d = datetime.datetime.utcfromtimestamp(ms / 1000.0)
    return d.strftime('%Y-%m-%d %H:%M UTC')


def sub_once(h, pattern, repl, what):
    h2, n = re.subn(pattern, lambda m: repl(m) if callable(repl) else repl, h, count=1, flags=re.S)
    if n != 1:
        die('找不到 %s' % what)
    return h2


# ── HERO 與結尾段的分數(中英共用) ───────────────────────────────
def fill_score(h, C, lang):
    x = Ctx(C, lang)
    A = x.A
    if A.get('score') is None:
        return h
    s = A['score']
    h = sub_once(h, r'<div class="sn">.*?</div>', '<div class="sn">%d</div>' % s, 'HERO 分數')
    if s >= 60 and A.get('multiplier'):
        sz = ('<div class="sz" style="color:#FF9F0A">%s</div>'
              % esc(x.px(x.U['multSuggest']).replace('{M}', '%.1f' % A['multiplier'])))
    elif s < 60:
        sz = '<div class="sz" style="color:#8B93A1">%s</div>' % esc(x.px(x.U['multKeep']))
    else:
        sz = '<div class="sz">—</div>'     # 60 分以上但沒有倍數:寧可空著,不寫錯的倍數
    h = sub_once(h, r'<div class="sz"[^>]*>.*?</div>', sz, 'HERO 倍數')
    hint = x.ip(x.BK['score'][A['tier']][lang][A.get('scorePick') or 0])
    h = sub_once(h, r'<div class="hint">.*?</div>', '<div class="hint">%s</div>' % hint, 'HERO 解讀句')
    if A.get('updatedAt'):
        lbl = x.px(x.U['dataStampLbl']) + ('：' if lang == 'zh' else ': ')
        h = sub_once(h, r'<div class="hero-updated" id="heroUpdated">.*?</div>',
                     '<div class="hero-updated" id="heroUpdated">%s%s</div>'
                     % (esc(lbl), stamp(A['updatedAt'])), 'HERO 資料更新')
    h = sub_once(h, r'<p class="close-body close-p1">.*?</p>',
                 '<p class="close-body close-p1">%s</p>' % esc(x.R(x.BK['closing']['p1'])), '結尾段 p1')
    h = sub_once(h, r'<p class="close-body close-p2">.*?</p>',
                 '<p class="close-body close-p2">%s</p>' % esc(x.R(x.BK['closing']['p2'])), '結尾段 p2')
    return fill_numbers(h, x.A)


def _jsnum(v):
    """JS 的 String(+v.toFixed(2)):1.50 → '1.5'、2.00 → '2'。"""
    t = ('%.2f' % abs(v)).rstrip('0').rstrip('.')
    return t or '0'


def _sign(v):
    return ('\u2212' if round(v, 2) < 0 else '+') + _jsnum(v)


def fill_numbers(h, A):
    """價格、當日漲跌、圖 A／圖 B 的四組極值,從 scores.json(update_scores.py 算好)寫進靜態 HTML。
    欄位對照 js/asset-page.js 的 applyFull 與圖 A／圖 B 的 ext 區;沒有資料的維持「—」。
    JS 載入後會換成即時值,畫面不變。"""
    rec = load_scores().get((A.get('query') or A.get('ticker') or '').upper())
    if not rec:
        return h
    p, c, cp = rec.get('p'), rec.get('c'), rec.get('cp')
    if isinstance(p, (int, float)) and p > 0:
        h = sub_once(h, r'<span class="px">[^<]*</span>', '<span class="px">$%.2f</span>' % p, 'HERO 價格')
        if isinstance(c, (int, float)) and isinstance(cp, (int, float)):
            h = sub_once(h, r'<span class="chg[^"]*">[^<]*</span>',
                         '<span class="chg %s">%s (%s%%)</span>' % ('down' if c < 0 else 'up', _sign(c), _sign(cp)), 'HERO 漲跌')
    x = rec.get('x')
    if isinstance(x, dict):
        for id_, key in (('caHiScore', 'hv'), ('caHiSub', 'hs'), ('caLoScore', 'lv'), ('caLoSub', 'ls'),
                         ('cbE1v', 'dv'), ('cbE1s', 'ds'), ('cbE2v', 'cv'), ('cbE2s', 'cs')):
            if isinstance(x.get(key), str) and x[key]:
                h = sub_once(h, r'(<div class="ext-(?:val|sub)" id="%s">)[^<]*(</div>)' % id_,
                             lambda m, v=x[key]: m.group(1) + esc(v) + m.group(2), 'ext ' + id_)
    return h


# 產物的日期自檢要放過的那一格(資料更新時間)
STAMP_RE = re.compile(r'<div class="hero-updated" id="heroUpdated">[^<]*</div>')


# ── 結構化資料(ld+json):網站路徑＋FAQ ─────────────────────────
# Bing 表明 schema 會幫它的 AI 理解頁面(ChatGPT 搜尋用 Bing 索引),所以建置時就寫進 <head>,
# 不執行 JS 也讀得到。FAQPage 與 js/asset-page.js 用同一份 COPY.asset.faq、同一個 id(faqLd),
# JS 執行時會換上一模一樣的內容。網站路徑(crumbLd)JS 不碰。
LD_RE = re.compile(r'\n?<script type="application/ld\+json" id="(?:faqLd|crumbLd)">.*?</script>', re.S)


def _ld_tag(id_, obj):
    j = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return '<script type="application/ld+json" id="%s">%s</script>' % (id_, j)


def add_ld(h, C, lang):
    x = Ctx(C, lang)
    m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    if not m:
        die('找不到 canonical,無法寫網站路徑')
    url = m.group(1)
    home = 'https://dcacafe.com/zh/' if lang == 'zh' else 'https://dcacafe.com/'
    # 路徑名稱要短:公司名(去掉「· 交易所」)＋代號,例如 NVIDIA Corporation (NVDA)
    co = (x.R(x.A['company']) or '').split(' · ')[0].strip()
    name = '%s (%s)' % (co, x.A['ticker']) if co else x.A['ticker']
    crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'DCAcafé', 'item': home},
        {'@type': 'ListItem', 'position': 2, 'name': name, 'item': url}]}
    faq = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': x.R(f['q']),
         'acceptedAnswer': {'@type': 'Answer', 'text': x.R(f['a'])}} for f in x.A['faq']]}
    h = LD_RE.sub('', h)
    tags = '\n' + _ld_tag('crumbLd', crumb) + '\n' + _ld_tag('faqLd', faq) + '\n'
    if h.count('</head>') != 1:
        die('</head> 不是剛好一個')
    return h.replace('</head>', tags + '</head>', 1)


def strip_stamp(h):
    return STAMP_RE.sub('', h)


# ── 中文版 body ────────────────────────────────────────────────
def _section(h, sid, fn):
    pat = r'(<section id="%s"[^>]*>)(.*?)(</section>)' % re.escape(sid)
    return sub_once(h, pat, lambda m: m.group(1) + fn(m.group(2)) + m.group(3), 'section#' + sid)


def _set(h, pattern, inner, what):
    """把 pattern(三個群組:開頭標籤、內容、結尾標籤)的內容換成 inner。"""
    return sub_once(h, pattern, lambda m: m.group(1) + inner + m.group(3), what)


EYEBROW = r'(<div class="eyebrow[^"]*"[^>]*>)(.*?)(</div>)'
TITLE = r'(<h2 class="sec-title[^"]*"[^>]*>)(.*?)(</h2>)'
SUB = r'(<p class="sec-sub"[^>]*>)(.*?)(</p>)'


def _head3(b, x, grp, sub=True):
    b = _set(b, EYEBROW, esc(x.R(grp['eyebrow'])), 'eyebrow')
    b = _set(b, TITLE, esc(x.R(grp['title'])), 'sec-title')
    if sub and 'sub' in grp:
        b = _set(b, SUB, esc(x.R(grp['sub'])), 'sec-sub')
    return b


def _periods(b, unit):
    return re.sub(r'(<button data-y="(\d+)"[^>]*>)[^<]*(</button>)',
                  lambda m: m.group(1) + m.group(2) + unit + m.group(3), b)


def zh_body(h):
    C = load_copy(h)
    x = Ctx(C, 'zh')
    U, A, BK = x.U, x.A, x.BK

    h = _set(h, r'(<h1 class="sr-only" id="seoH1">)(.*?)(</h1>)', esc(x.R(C['seo']['h1'])), 'h1')
    h = _set(h, r'(<div id="assetLoading">.*?<div class="msg">)(.*?)(</div>)', '載入中…', 'Loading')
    h = _set(h, r'(<div class="co">)(.*?)(</div>)', esc(x.R(A['company'])), 'HERO 公司名')

    def intro(b):
        b = _head3(b, x, U['intro'])
        body = ''.join('<p><span class="lead">%s</span>%s</p>' % (p['lead'], x.ip(p['body']))
                       for p in A['intro']['zh'])
        return _set(b, r'(<div class="body">)(.*?)(</div>\s*)$', '\n      ' + body + '\n    ', '介紹內文')
    h = _section(h, 'intro', intro)

    h = _section(h, 'secWS', lambda b: _head3(b, x, U['ws'], sub=False))
    h = _section(h, 'secF', lambda b: _head3(b, x, U['factors']))

    def chart_a(b):
        b = _head3(b, x, U['chartA'], sub=False)
        en_intro = re.search(r'<div class="chart-intro">(.*?)</div>', b, re.S).group(1)
        short = 'ten years' not in en_intro.lower()
        paras = BK['chartAIntroShort' if short else 'chartAIntro']['zh']
        b = _set(b, r'(<div class="chart-intro">)(.*?)(</div>)',
                 ''.join('<p>%s</p>' % x.ip(p) for p in paras), '圖表 A 說明')
        b = _periods(b, ' 年')
        b = _set(b, r'(<div class="tg tg-price[^"]*">)(.*?)(</div>)', esc(x.R(U['chartA']['tPrice'])), '價格')
        b = _set(b, r'(<button class="tg tg-score[^"]*" id="caTgScore">)(.*?)(</button>)',
                 esc(x.R(U['chartA']['tScore'])), '分數')
        b = _set(b, r'(<span class="tg-heat-name">)(.*?)(</span>)', esc(x.R(U['chartA']['tHeat'])), '熱區')
        k = '<span class="ext-k">DCA Score</span>'
        b = _set(b, r'(<div class="ext hi"><div class="ext-lbl">)(.*?)(</div>)',
                 k + esc(x.R(U['chartA']['hiAll' if short else 'hi'])), '最高分')
        b = _set(b, r'(<div class="ext lo"><div class="ext-lbl">)(.*?)(</div>)',
                 k + esc(x.R(U['chartA']['loAll' if short else 'lo'])), '最低分')
        return b
    h = _section(h, 'secA', chart_a)

    def chart_b(b):
        cb = U['chartB']
        b = _head3(b, x, cb, sub=False)
        b = _set(b, r'(<button data-m="dd"[^>]*>)(.*?)(</button>)',
                 '<b>%s</b><small>%s</small>' % (esc(x.R(cb['mDdT'])), esc(x.R(cb['mDdS']))), '回撤鈕')
        b = _set(b, r'(<button data-m="dev"[^>]*>)(.*?)(</button>)',
                 '<b>%s</b><small>%s</small>' % (esc(x.R(cb['mDvT'])), esc(x.R(cb['mDvS']))), '偏離鈕')
        b = _periods(b, '年')
        b = _set(b, r'(<span id="cbLgd1"><i[^>]*></i>)(.*?)(</span>)', esc(x.R(cb['lgDd'])), '圖例')
        for kid, lid, key in (('cbE1k', 'cbE1lbl', 'e1Dd'), ('cbE2k', 'cbE2lbl', 'e2Dd')):
            b = _set(b, r'(<span class="ext-k" id="%s">)(.*?)(</span>)' % kid, esc(x.R(cb['kDd'])), kid)
            b = _set(b, r'(<span id="%s">)(.*?)(</span>)' % lid, esc(x.R(cb[key])), lid)
        return b
    h = _section(h, 'secB', chart_b)

    def basic(b):
        bs = U['basic']
        b = _head3(b, x, bs)
        b = _set(b, r'(<div class="block-t">)(How it earns)(</div>)', esc(x.R(A.get('bEarn') or bs['bEarn'])), '賺錢能力')
        b = _set(b, r'(<div class="block-t">)(Risk &amp; trading)(</div>)', esc(x.R(A.get('bRisk') or bs['bRisk'])), '風險與交易')
        return b
    h = _section(h, 'secBD', basic)

    h = _section(h, 'closing', lambda b: _head3(b, x, U['closing'], sub=False))

    def faq(b):
        b = _head3(b, x, U['faq'], sub=False)
        items = ''.join(
            '\n      <div class="faq-item"><button class="faq-q">%s<span class="faq-chev">▾</span></button>'
            '<div class="faq-a"><p>%s</p></div></div>' % (x.R(f['q']), x.R(f['a'])) for f in A['faq'])
        b = _set(b, r'(<div class="faq-list" id="faqList">)(.*?)(\n    </div>\n    <a class="faq-more")',
                 items, 'FAQ')
        return _set(b, r'(<a class="faq-more"[^>]*>)(.*?)(</a>)', esc(x.R(U['faq']['more'])), 'FAQ 更多')
    h = _section(h, 'faq', faq)

    def related(b):
        b = _set(b, r'(<div class="eyebrow" id="relEyebrow">)(.*?)(</div>)', '相關資產', '相關資產')
        b = _set(b, r'(<h2 class="sec-title" id="relTitle">)(.*?)(</h2>)',
                 '熱搜精選。', '相關資產標題')
        b = re.sub(r'(<div class="insights-scroll" id="relGrid">)(.*?)(</div>)',
                   lambda m: m.group(1) + m.group(2).replace('href="/asset/', 'href="/zh/asset/') + m.group(3), b, count=1, flags=re.S)  # lang-ok
        return _set(b, r'(<div class="related-ph" id="relPh"[^>]*>)(.*?)(</div>)',
                    '', '相關資產佔位')
    h = _section(h, 'related', related)

    def cta(b):
        c = U['cta']
        b = _set(b, r'(<h3>)(.*?)(</h3>)', esc(x.R(c['h3'])), 'CTA 標題')
        b = _set(b, r'(<div class="ctabanner">\s*<h3>.*?</h3>\s*<p>)(.*?)(</p>)', esc(x.R(c['p'])), 'CTA 內文')
        b = _set(b, r'(<input class="cta-input"[^>]*?placeholder=")([^"]*)(")', esc(x.R(c['ph'])), 'CTA 輸入框')
        return _set(b, r'(<button class="btn" onclick="ctaGo\(\)">)(.*?)(</button>)', esc(x.R(c['btn'])), 'CTA 按鈕')
    h = _section(h, 'cta', cta)

    # 英文版填進去的分數段落與結構化資料,換成中文
    return add_ld(fill_score(h, C, 'zh'), C, 'zh')
