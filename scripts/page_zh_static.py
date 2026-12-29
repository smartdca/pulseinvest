"""根目錄雙語頁(index / learn / brand / guide / real-money)的中文版靜態內文。

這幾頁的 HTML 寫英文,中文存在頁內 JS(或 data-zh 屬性),瀏覽器執行 JS 後才換上。
不執行 JS 的 AI 爬蟲讀 zh/ 頁面只會看到英文。build-i18n 產生 zh/ 頁面後呼叫 apply(),
把同一份中文直接寫進靜態 HTML;JS 執行時換上的是同樣的字,訪客看到的畫面不變。

文字來源:
  guide / board / live   每個元素自己的 data-zh 屬性
  index / learn / brand / real-money   scripts/page-zh-copy.js 從頁內 JS 讀出 { id: 中文 }
讀不到中文、或一個元素都對不上,就丟出例外讓建置停下來。
"""
import html
import json
import os
import re
import subprocess
import tempfile
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = ('board.html', 'live.html', 'index.html', 'learn.html', 'brand.html', 'guide.html', 'real-money.html')
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
        'meta', 'source', 'track', 'wbr'}


class _Finder(HTMLParser):
    """記下每個目標元素「內文」的起訖位置(字元 offset)。"""

    def __init__(self, src, want_id=None, want_attr=None):
        super().__init__(convert_charrefs=False)
        self.src = src
        self.want_id = want_id or set()
        self.want_attr = want_attr
        self.lines = [0]
        for i, c in enumerate(src):
            if c == '\n':
                self.lines.append(i + 1)
        self.stack = []      # [tag, key or None, inner_start]
        self.found = []      # (start, end, key, attr_value)
        self.raw = None      # script/style 裡不解析

    def _pos(self):
        ln, col = self.getpos()
        return self.lines[ln - 1] + col

    def handle_starttag(self, tag, attrs):
        start = self._pos()
        text = self.get_starttag_text()
        end = start + len(text)
        if tag in VOID:
            return
        a = dict(attrs)
        key = None
        if self.want_attr and self.want_attr in a:
            key = ('attr', a[self.want_attr])
        elif a.get('id') in self.want_id:
            key = ('id', a['id'])
        self.stack.append([tag, key, end])

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        pos = self._pos()
        for j in range(len(self.stack) - 1, -1, -1):
            if self.stack[j][0] == tag:
                t, key, s = self.stack[j]
                del self.stack[j:]
                if key:
                    self.found.append((s, pos, key))
                return


def _replace(src, found, value_of):
    """found 若有巢狀,只換最外層(內層會一起被蓋掉)。"""
    found = sorted(found)
    outer, last_end = [], -1
    for s, e, key in found:
        if s >= last_end:
            outer.append((s, e, key))
            last_end = e
        elif e > last_end:
            raise ValueError('元素位置交錯')
    out, cur = [], 0
    for s, e, key in outer:
        out.append(src[cur:s])
        out.append(value_of(key))
        cur = e
    out.append(src[cur:])
    return ''.join(out), len(outer)


def _js_map(name, src, lang='zh', mode=None):
    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, name)
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(src)
        r = subprocess.run(['node', os.path.join(HERE, 'page-zh-copy.js'), tmp, lang] + ([mode] if mode else []),
                           capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return json.loads(r.stdout)


def replace_ids(name, body, m, quiet=False):
    """把 body 裡 id 在 m 的元素內文換成 m[id]['html'];回傳 (新 body, 換了幾處)。"""
    p = _Finder(body, want_id=set(m))
    p.feed(body)
    p.close()
    hit = {k[1] for _, _, k in p.found}
    miss = sorted(set(m) - hit)
    if not hit:
        raise RuntimeError('%s:文字資料對不上頁面上任何元素' % name)
    if miss and not quiet:
        # 頁內 JS 也是找不到就略過(if(el)),這裡照做,只提示
        print('[build-i18n] 提示 %s:文字資料有、頁面上沒有的 id:%s' % (name, ', '.join(miss)))
    return _replace(body, p.found, lambda k: m[k[1]]['html'])


# ── 結構化資料(ld+json):給 Bing／ChatGPT 等讀的機器格式,訪客看不到 ──
# learn.html:FAQPage(來源 = 頁內 FAQ 資料);brand.html:DefinedTerm「DCA Score」
# (來源 = 長文裡 #what-is-dca-score 小標下一段)。英文版由 sync-home-static.py 寫回原稿,
# 中文版由 apply() 寫進 zh/ 頁面。都從頁面現有文字產生,不另外維護一份。
LD_IDS = ('faqLd', 'termLd')
_LD_RE = re.compile(r'\n?<script type="application/ld\+json" id="(?:%s)">.*?</script>' % '|'.join(LD_IDS), re.S)


def _text(h):
    t = re.sub(r'<svg.*?</svg>', '', h, flags=re.S)
    t = re.sub(r'<br\s*/?>', ' ', t)
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


def _ld_tag(id_, obj):
    j = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return '<script type="application/ld+json" id="%s">%s</script>' % (id_, j)


def _page_url(head):
    m = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    if not m:
        raise RuntimeError('找不到 canonical')
    return m.group(1)


def ld_tags(name, page, lang):
    """回傳要放進 <head> 的 ld+json 字串(沒有就回 '')。page 是該語言的完整頁面。"""
    head, body = _body_split(page)
    url = _page_url(head)
    if name == 'learn.html':
        items = _js_map(name, page, lang, 'faq')
        # 「回報 bug」那則是聯絡方式,不是問答,不放
        qa = [i for i in items if '<svg' not in i['a']]
        obj = {'@context': 'https://schema.org', '@type': 'FAQPage',
               'inLanguage': 'zh-Hant' if lang == 'zh' else 'en', 'url': url,
               'mainEntity': [{'@type': 'Question', 'name': _text(i['q']),
                               'acceptedAnswer': {'@type': 'Answer', 'text': _text(i['a'])}}
                              for i in qa]}
        return _ld_tag('faqLd', obj)
    if name == 'brand.html':
        m = re.search(r'<h2[^>]*id="what-is-dca-score"[^>]*>(.*?)</h2>\s*<p>(.*?)</p>', body, re.S)
        if not m:
            raise RuntimeError('brand.html:找不到 #what-is-dca-score 的小標和定義段')
        obj = {'@context': 'https://schema.org', '@type': 'DefinedTerm',
               '@id': url + '#what-is-dca-score', 'name': 'DCA Score',
               'description': _text(m.group(2)),
               'inLanguage': 'zh-Hant' if lang == 'zh' else 'en',
               'url': url + '#what-is-dca-score',
               'inDefinedTermSet': {'@type': 'DefinedTermSet', 'name': 'DCAcafé',
                                    'url': 'https://dcacafe.com/zh/' if lang == 'zh' else 'https://dcacafe.com/'}}
        return _ld_tag('termLd', obj)
    return ''


def put_ld(page, tags):
    """移除舊的 faqLd／termLd,把 tags 放到 </head> 前。"""
    page = _LD_RE.sub('', page)
    if not tags:
        return page
    if page.count('</head>') != 1:
        raise RuntimeError('</head> 不是剛好一個')
    return page.replace('</head>', tags + '\n</head>', 1)


def _body_split(h):
    """只處理 <body> 之後,不碰 head。"""
    i = h.find('<body')
    if i < 0:
        raise RuntimeError('找不到 <body>')
    return h[:i], h[i:]


_NAV_RE = re.compile(r'href="(/[^"#?]+)" data-href="\1"')


def zh_nav_links(h):
    """寫死在 HTML 的選單連結(data-href)在中文頁改成直接指向 /zh/ 版本,
    和 chrome.js 的 dcaHref 執行後一樣;讓不執行 JS 的爬蟲也能從中文頁走到中文頁。
    只換有中文版的頁(zh/ 底下真的有那支檔案)。"""
    root = os.path.dirname(HERE)

    def sub(m):
        p = m.group(1)
        if p.startswith('/zh/') or not os.path.exists(os.path.join(root, 'zh', p.lstrip('/'))):
            return m.group(0)
        return 'href="/zh%s" data-href="%s"' % (p, p)
    return _NAV_RE.sub(sub, h)


def apply(name, zh_html, en_src):
    """name:頁檔名;zh_html:build_zh 產生的中文頁;en_src:英文來源(讀 JS 中文用)。"""
    if name not in PAGES:
        return zh_html
    zh_html = zh_nav_links(zh_html)
    head, body = _body_split(zh_html)

    if name in ('guide.html', 'board.html', 'live.html'):
        p = _Finder(body, want_attr='data-zh')
        p.feed(body)
        p.close()
        if not p.found:
            raise RuntimeError('%s:找不到 data-zh 元素' % name)
        # data-zh 的值經過 HTML 屬性解碼,就是 JS 換上的 innerHTML
        body, n = _replace(body, p.found, lambda k: k[1])
    else:
        body, n = replace_ids(name, body, _js_map(name, en_src))
    print('[build-i18n] zh/%s 靜態中文:%d 處' % (name, n))
    page = head + body
    if name == 'index.html':
        page = put_footer(page, 'zh')
    return put_ld(page, ld_tags(name, page, 'zh'))


# ══ 頁尾靜態版 ══
# 頁尾由 chrome.js 在瀏覽器裡產生(f.innerHTML = FOOTER),原始碼裡是空的 <div id="siteFooter">,
# 不執行 JS 的爬蟲讀不到資產頁連結。這裡從 chrome.js 讀出同一份文字與資產清單,
# 在建置時寫進原始碼;chrome.js 執行時會整塊換掉,訪客看到的畫面不變。
_FOOT_RE = re.compile(r'<div id="siteFooter">(?:<!-- STATIC-FOOTER -->.*?<!-- /STATIC-FOOTER -->)?</div>', re.S)


def _chrome():
    return open(os.path.join(os.path.dirname(HERE), 'chrome.js'), encoding='utf-8').read()


def _js_str(s):
    s = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), s)
    return s.replace("\\'", "'").replace('\\\\', '\\')


def _chrome_t(js, lang):
    m = re.search(r'\n    %s: \{(.*?)\n    \}' % lang, js, re.S)
    if not m:
        raise RuntimeError('chrome.js:找不到 T.%s' % lang)
    return {k: _js_str(v) for k, v in re.findall(r"(\w+)\s*:\s*'((?:[^'\\]|\\.)*)'", m.group(1))}


def static_footer(lang):
    js = _chrome()
    t = _chrome_t(js, lang)
    zh_ready = set(re.findall(r"'(/[^']+)'", js[js.index('var ZH_READY = ['):js.index('];', js.index('var ZH_READY = ['))]))
    assets = re.findall(r"\{ t:'([^']+)', href:'([^']+)' \}",
                        js[js.index('/* FOOTER-ASSETS-START */'):js.index('/* FOOTER-ASSETS-END */')])
    if not assets:
        raise RuntimeError('chrome.js:FOOTER-ASSETS 是空的')

    def href(p):
        # 跟首頁選單同一個寫法:href 是這個語言的網址,data-href 是英文原路徑(check-links 規則)
        if p.startswith('mailto:'):
            return p
        path = p.split('#')[0]
        h = '/zh' + p if lang == 'zh' and path in zh_ready else p
        return '%s" data-href="%s' % (h, p)

    def li(p, key):
        return '<li><a href="%s">%s</a></li>' % (href(p), t[key])

    def group(key, items):
        return '<details class="fgroup"><summary>%s</summary><ul class="flist">%s</ul></details>' % (t[key], ''.join(items))

    asset_list = ''.join('<li><a href="%s">%s</a></li>' % (href(h), html.escape(n)) for n, h in assets)
    out = ('<!-- STATIC-FOOTER --><footer class="site-footer"><div class="site-footer-inner">'
           '<div class="footer-note">%s</div><div class="footer-cols">' % html.escape(t['footerNote'])
           + group('fgStart', [li('/dca-calculator.html', 'fCalc'), li('/index.html', 'fStrategy'), li('/trending.html', 'fTrending'), li('/live.html', 'fLive'),
                               '<li><details class="fsub"><summary>%s</summary><ul>%s</ul></details></li>' % (t['fAssets'], asset_list)])
           + group('fgLearn', [li('/backtest.html', 'fBacktest'), li('/learn.html', 'fLearn'),
                               li('/insights.html', 'fInsightsLink'), li('/real-money.html', 'fReal')])
           + group('fgMember', ['<li><a href="%s#p%d">%s</a></li>' % (href('/guide.html'), i + 1, t[k])  # lang-ok:href() 已帶 data-href
                                for i, k in enumerate(('fInstall', 'fWatchlist', 'fStratMgmt'))])
           + group('fgAbout', [li('/about.html', 'fAbout'), li('/privacy.html', 'fPrivacy'), li('/brand.html', 'fValues'),
                               li('mailto:help@dcacafe.com', 'fContact')])
           + '</div><div class="footer-copy">%s</div><div class="footer-disclaimer">%s</div>'
             % (html.escape(t['footerCopy']), html.escape(t['footerDisclaimer']))
           + '</div></footer><!-- /STATIC-FOOTER -->')
    return out


def put_footer(page, lang):
    if not _FOOT_RE.search(page):
        raise RuntimeError('找不到 <div id="siteFooter"></div>')
    block = '<div id="siteFooter">%s</div>' % static_footer(lang)
    return _FOOT_RE.sub(lambda m: block, page, count=1)
