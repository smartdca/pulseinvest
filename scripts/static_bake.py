# -*- coding: utf-8 -*-
"""
把「平常靠 JS 才出現」的內容,在建置時也寫進原始碼(給不執行 JS 的搜尋與 AI 爬蟲讀)。
────────────────────────────────────────────────────────────────
訪客看到的畫面不變:這些區塊在瀏覽器裡會被原本的 JS 整塊換掉。
重跑結果相同(沒變就不寫檔)。每一塊都包在 <!-- STATIC-xxx --> 註記裡,不要手改。

涵蓋:
  · 全站頁尾(含資產頁、文章頁、中英文版):站內導覽連結
  · privacy.html:整份隱私權政策(來源是頁內 T,同一份)
  · insights.html:文章列表(來源 posts.json)
  · index.html:Insights 文章區、人氣熱搜資產卡(來源 posts.json、assets.js)
  · learn.html:FAQ 全部問答(來源頁內 const FAQ)
  · trending.html:全部資產清單(來源 assets.js,畫面上看不到)

用法:python3 scripts/static_bake.py   (build-i18n、Publish Blog 都會呼叫 bake_all)
────────────────────────────────────────────────────────────────
"""
import glob
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import page_zh_static as pz  # noqa: E402

ROOT_PAGES = ['index.html', 'trending.html', 'insights.html', 'privacy.html', 'about.html', 'learn.html',
              'backtest.html', 'brand.html', 'live.html', 'real-money.html', 'guide.html']


def _read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def _write(p, s):
    if os.path.exists(p) and _read(p) == s:
        return False
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)
    return True


def _marks(key):
    return '<!-- STATIC-%s -->' % key, '<!-- /STATIC-%s -->' % key


def put_block(page, open_re, key, inner, close='</div>'):
    """把容器 open_re 的內文換成 inner(包註記)。容器內可有舊的註記區塊或空白。找不到就原樣回傳。"""
    a, b = _marks(key)
    pat = re.compile(r'(%s)\s*(?:%s.*?%s)?\s*(%s)' % (open_re, re.escape(a), re.escape(b), re.escape(close)), re.S)
    m = pat.search(page)
    if not m:
        # 第一次:容器是空的(或只有「Loading...」佔位)
        pat0 = re.compile(r'(%s)(?:\s*<div class="empty" id="t-loading">[^<]*</div>)?\s*(%s)' % (open_re, re.escape(close)), re.S)
        m = pat0.search(page)
        if not m:
            return page
    return page[:m.start()] + m.group(1) + a + inner + b + m.group(2) + page[m.end():]


# ── 連結(跟頁尾同一個寫法:href 是該語言網址,data-href 是英文原路徑,符合 check-links)──
def _zh_ready():
    js = pz._chrome()
    i = js.index('var ZH_READY = [')
    return set(re.findall(r"'(/[^']+)'", js[i:js.index('];', i)]))


def _link(path, lang, zh_ready):
    h = '/zh' + path if lang == 'zh' and path in zh_ready else path
    return 'href="%s" data-href="%s"' % (h, path)


# ── 文章 ──
def posts():
    ps = json.loads(_read(os.path.join(ROOT, 'posts.json')))
    return sorted(ps, key=lambda p: p.get('date', ''), reverse=True)


def post_list_html(lang, n=None):
    zr = _zh_ready()
    out = []
    for p in posts()[:n] if n else posts():
        path = '/blog/%s.html' % p['slug']
        title = p['title_zh'] if lang == 'zh' else p['title_en']
        teaser = p.get('teaser_zh' if lang == 'zh' else 'teaser_en') or p.get('subtitle_zh' if lang == 'zh' else 'subtitle_en') or ''
        out.append('<article style="margin:0 0 18px;"><h2 style="font-size:16px;margin:0 0 4px;"><a %s>%s</a></h2>'
                   '<p style="margin:0;font-size:13px;opacity:.75;">%s</p></article>'
                   % (_link(path, lang, zr), html.escape(title), html.escape(teaser)))
    return ''.join(out)


def home_posts_html(lang):
    zr = _zh_ready()
    out = []
    for p in posts()[:6]:
        path = '/blog/%s.html' % p['slug']
        title = p['title_zh'] if lang == 'zh' else p['title_en']
        out.append('<a %s>%s</a>' % (_link(path, lang, zr), html.escape(title)))
    return ''.join(out)


def home_assets_html(lang):
    zr = _zh_ready()
    src = _read(os.path.join(ROOT, 'assets.js'))
    out = []
    for t in re.findall(r"\{\s*ticker:'([^']+)'", src):
        path = '/asset/%s.html' % t.lower()
        out.append('<a %s>%s</a>' % (_link(path, lang, zr), html.escape(t)))
    return ''.join(out)


# ── 人氣頁:全部資產清單(泡泡靠 JS 才出現,這份給不跑 JS 的讀者)──
def trending_assets_html(lang):
    zr = _zh_ready()
    src = _read(os.path.join(ROOT, 'assets.js'))
    items = []
    q = r"((?:[^'\\]|\\.)*)"
    for m in re.finditer(r"\{\s*ticker:'([^']+)'(?:(?!ticker:').)*?name:\s*\{\s*zh:'" + q + r"',\s*en:'" + q + "'", src, re.S):
        t, zh, en = m.group(1), m.group(2).replace("\\'", "'"), m.group(3).replace("\\'", "'")
        path = '/asset/%s.html' % t.lower()
        name = zh if lang == 'zh' else en
        items.append('<li><a %s>%s %s</a></li>' % (_link(path, lang, zr), html.escape(t), html.escape(name)))
    head = 'DCAcafé 收錄的全部資產與 DCA Score' if lang == 'zh' else 'All assets on DCAcafé with their DCA Score'
    return '<h2>%s</h2><ul>%s</ul>' % (head, ''.join(items))


# ── 隱私權政策 ──
def privacy_html(src, lang):
    m = re.search(r'const T = (\{.*?\n\});\n', src, re.S)
    if not m:
        raise RuntimeError('privacy.html:找不到 const T')
    js = 'const T=%s;process.stdout.write(JSON.stringify(T))' % m.group(1)
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout
    t = json.loads(out)[lang]
    h = '<h1>%s</h1><div class="updated">%s</div>' % (t['title'], t['updated'])
    for s in t['sections']:
        if s.get('h'):
            h += '<h2>%s</h2>' % s['h']
        if s.get('p'):
            h += '<p>%s</p>' % s['p']
    return h


# ── 學習空間 FAQ(來源是頁內 const FAQ,跟 renderFAQ 同一份、同一個結構)──
def learn_faq_html(src, lang):
    m = re.search(r'const FAQ = (\{.*?\n\});\n', src, re.S)
    if not m:
        raise RuntimeError('learn.html:找不到 const FAQ')
    js = 'const FAQ=%s;process.stdout.write(JSON.stringify(FAQ))' % m.group(1)
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout
    items = json.loads(out)[lang]
    zr = _zh_ready()
    # 答案裡的站內連結照頁尾的寫法:href 是該語言網址,data-href 是英文原路徑
    def _fix_href(m):
        path, rest = m.group(1), m.group(2)
        h = '/zh' + path if lang == 'zh' and path in zr else path
        return 'href="%s%s" data-href="%s"' % (h, rest, path)
    fix = lambda a: re.sub(r'href="(/[^"#?]*)([^"]*)"', _fix_href, a)
    h = ''
    for i, it in enumerate(items):
        ida = ' id="faq-%s"' % it['id'] if it.get('id') else ''
        h += ('<div class="faq-item"%s onclick="toggleFAQ(%d)"><div class="faq-q"><span>%s</span><span class="faq-arrow">▾</span></div>'
              '<div class="faq-a"><div class="faq-a-in">%s</div></div></div>' % (ida, i, it['q'], fix(it['a'])))
    return h


# ── 每一頁 ──
def bake_page(path, rel, en_src=None):
    """rel:相對站根的路徑,例如 index.html、zh/index.html、asset/nvda.html"""
    lang = 'zh' if rel.startswith('zh/') else 'en'
    name = os.path.basename(rel)
    in_root = rel in ROOT_PAGES or rel.startswith('zh/') and rel[3:] in ROOT_PAGES
    page = _read(path)
    new = page
    if re.search(r'<div id="siteFooter">', new):
        new = pz.put_footer(new, lang)
    if in_root and name in ('privacy.html', 'about.html'):
        src = en_src if en_src is not None else page
        new = put_block(new, r'<div class="wrap" id="content">', 'PRIVACY', privacy_html(src, lang))
    if in_root and name == 'trending.html':
        new = put_block(new, r'<div class="sr-assets" id="srAssets"[^>]*>', 'TRENDING', trending_assets_html(lang))
    if in_root and name == 'learn.html':
        new = put_block(new, r'<div id="faqList">', 'FAQ', learn_faq_html(page, lang))
    if in_root and name == 'insights.html':
        new = put_block(new, r'<div class="posts-list" id="postsList">', 'POSTS', post_list_html(lang))
    if in_root and name == 'index.html':
        new = put_block(new, r'<div class="insights-scroll blog-scroll" id="insightsList">', 'HOMEPOSTS', home_posts_html(lang))
        new = put_block(new, r'<div class="insights-scroll" id="hotAssetsList">', 'HOMEASSETS', home_assets_html(lang))
    return _write(path, new)


def all_pages():
    pages = [(os.path.join(ROOT, n), n) for n in ROOT_PAGES]
    pages += [(os.path.join(ROOT, 'zh', n), 'zh/' + n) for n in ROOT_PAGES]
    for d in ('asset', 'zh/asset', 'blog', 'zh/blog'):
        for f in sorted(glob.glob(os.path.join(ROOT, d, '*.html'))):
            pages.append((f, d + '/' + os.path.basename(f)))
    return [(p, r) for p, r in pages if os.path.exists(p)]


def bake_all():
    changed = []
    for p, rel in all_pages():
        # 中文隱私頁的 T 與英文同一份(頁內 T.zh),直接讀自己
        if bake_page(p, rel):
            changed.append(rel)
    print('[static-bake] 更新 %d 頁%s' % (len(changed), (':' + ', '.join(changed[:8]) + (' …' if len(changed) > 8 else '')) if changed else ''))
    return changed


if __name__ == '__main__':
    bake_all()
