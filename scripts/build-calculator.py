# -*- coding: utf-8 -*-
"""DCA 計算機頁產生器:一份原稿 → dca-calculator.html(英文)與 zh/dca-calculator.html(中文)。

原稿在 scripts/calc/:
  src.html       介面與程式。中英文字寫在一起:«中文¦English»,產生時各取一邊
  learn-zh.html  說明文章與常見問題(中文)
  learn-en.html  說明文章與常見問題(英文)
改文案或程式只改原稿,再跑 python3 scripts/build-calculator.py。兩支產物不要手改。
常見問題的結構化資料從文章自動產生。

LISTED:False = 頁面標 noindex。True = 可收錄。進 sitemap 與通知搜尋引擎是另一步:
把檔名從 build-i18n.py 的 UNLISTED_PAGES 移到 OWN_PAGES。
"""
import base64, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import page_zh_static  # noqa: E402  頁尾連結寫進原始碼,給不執行 JS 的爬蟲讀

SRC = os.path.join(HERE, 'calc')
LISTED = True
SITE = 'https://dcacafe.com'
PAGE = 'dca-calculator.html'
MARK = re.compile(r'«([^«»¦]*)¦([^«»¦]*)»')

HEAD = {
    'en': {
        'title': 'DCA Calculator | Project Your Investment Growth | DCAcafé',
        'desc': 'Free DCA calculator. Answer 7 easy questions and see what investing a little regularly could become in 10, 20 or 30 years. AI helps you adjust the plan.',
        'og': 'DCA Calculator: what could your cup become?',
        'ogd': 'Invest a little, regularly. Answer 7 easy questions and watch your cup fill up.',
    },
    'zh': {
        'title': '定期定額計算機｜試算長期投資累積成果 | DCAcafé',
        'desc': '免費的定期定額（DCA）計算機。回答 7 個簡單問題，看看定期投一點，10 年、20 年、30 年後會變多少。想改條件，直接跟 AI 說。附新手看得懂的完整說明。',
        'og': '定期定額計算機：你的那一杯，會長多少？',
        'ogd': '定期投一點，回答 7 個簡單問題，看你的咖啡杯慢慢裝滿。',
    },
}


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def ver():
    return re.search(r'chrome\.js\?v=(\d+)', read(os.path.join(ROOT, 'learn.html'))).group(1)


def ld(learn, lang, url):
    text = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t)).strip()
    qa = re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', learn, re.S)
    if len(qa) < 10:
        raise SystemExit('[calculator] 常見問題讀不到')
    il = 'zh-Hant' if lang == 'zh' else 'en'
    out = [
        {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': '定期定額計算機（DCA Calculator）' if lang == 'zh' else 'DCA Calculator',
         'alternateName': ['DCA 計算機', '定期定額試算'] if lang == 'zh' else ['Dollar-Cost Averaging Calculator', 'Recurring Investment Calculator'],
         'url': url, 'description': HEAD[lang]['desc'], 'inLanguage': il, 'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any',
         'browserRequirements': 'Requires JavaScript', 'isAccessibleForFree': True, 'image': img(lang),
         'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'publisher': {'@type': 'Organization', '@id': SITE + '/#organization', 'name': 'DCAcafé', 'url': SITE + '/'}},
        {'@context': 'https://schema.org', '@type': 'FAQPage', 'inLanguage': il, 'url': url,
         'mainEntity': [{'@type': 'Question', 'name': text(q), 'acceptedAnswer': {'@type': 'Answer', 'text': text(a)}} for q, a in qa]},
        {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'DCAcafé', 'item': SITE + ('/zh/' if lang == 'zh' else '/')},
            {'@type': 'ListItem', 'position': 2, 'name': '定期定額計算機' if lang == 'zh' else 'DCA Calculator', 'item': url}]},
    ]
    return '\n'.join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False).replace('</', '<\\/') for x in out)


def img(lang):
    return '%s/img/og-dca-calculator%s.jpg' % (SITE, '-zh' if lang == 'zh' else '')


def shell(lang, body, learn):
    en, zh = '%s/%s' % (SITE, PAGE), '%s/zh/%s' % (SITE, PAGE)
    url, h, v, e = (zh if lang == 'zh' else en), HEAD[lang], ver(), html.escape
    robots = '' if LISTED else '<meta name="robots" content="noindex">\n'
    m = re.search(r'<script async src="https://www\.googletagmanager\.com/gtag/js.*?</script>\s*<script>.*?</script>', read(os.path.join(ROOT, 'learn.html')), re.S)
    if not m:
        raise SystemExit('[calculator] learn.html 找不到 GA4 統計碼')
    return f'''<!DOCTYPE html>
<html lang="{'zh-Hant' if lang == 'zh' else 'en'}">
<head>
<!-- 這支檔是 scripts/build-calculator.py 產生的,不要手改;原稿在 scripts/calc/ -->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(h['title'])}</title>
<meta name="description" content="{e(h['desc'])}">
{robots}<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{en}">
<link rel="alternate" hreflang="zh-Hant" href="{zh}">
<link rel="alternate" hreflang="x-default" href="{en}">
<link rel="icon" type="image/png" href="/IMG_9104.png">
<link rel="apple-touch-icon" href="/IMG_9104.png">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(h['og'])}">
<meta property="og:description" content="{e(h['ogd'])}">
<meta property="og:image" content="{img(lang)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:site_name" content="DCAcafé">
<meta property="og:locale" content="{'zh_TW' if lang == 'zh' else 'en_US'}">
<meta property="og:locale:alternate" content="{'en_US' if lang == 'zh' else 'zh_TW'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(h['og'])}">
<meta name="twitter:description" content="{e(h['ogd'])}">
<meta name="twitter:image" content="{img(lang)}">
<script>if(!/\\.html$/.test(location.pathname))try{{history.replaceState(null,'',location.pathname.replace(/\\/$/,'')+'.html'+location.search+location.hash)}}catch(e){{}}window.DCA_LANG='{lang}';window.DCA_LANG_LOCKED=true;</script>
{m.group(0)}
{ld(learn, lang, url)}
</head>
<body>
{body.strip()}
<div id="ts" style="position:absolute;width:0;height:0;overflow:hidden"></div>
<script src="/chrome.js?v={v}"></script>
<script src="/js/pull-refresh.js?v={v}"></script>
</body>
</html>
'''


def coffee(lang):
    """30 年咖啡豆原物料價格圖(資料在 calc/coffee.csv,月平均)。"""
    rows = [l.split(',') for l in read(os.path.join(SRC, 'coffee.csv')).splitlines() if l and l[0] != '#']
    v = [float(p) for _, p in rows]
    end = len(v) - 1
    X = lambda i: 36 + 232 * i / end
    Y = lambda p: 156 - 32 * p
    peak = max(range(50), key=lambda i: v[i])
    low = min(range(len(v)), key=lambda i: v[i])
    avg = len(v) / sum(1 / p for p in v)
    t = lambda x, y, s, anchor='start', cls='': '<text x="%.1f" y="%.1f" text-anchor="%s"%s>%s</text>' % (x, y, anchor, ' class="%s"' % cls if cls else '', s)
    w = {'zh': ('每月都買，平均成本 $%.2f', '1997 高點', '咖啡豆原物料價格走勢：1996 年底每磅 $%.2f，1997 年高點 $%.2f，2002 年低點 $%.2f，最近 $%.2f；每月都買的平均成本約 $%.2f'),
         'en': ('Buying monthly, average $%.2f', '1997 high', 'Coffee bean commodity price per pound: $%.2f in late 1996, a 1997 high of $%.2f, a 2002 low of $%.2f, and $%.2f most recently. Buying every month averages about $%.2f')}[lang]
    year = lambda y: next(i for i, r in enumerate(rows) if r[0] == '%d-01' % y)
    out = ['<svg class="cof" viewBox="0 0 312 178" role="img" aria-label="%s">' % (w[2] % (v[0], v[peak], v[low], v[end], avg)),
           '<path d="M36 160H268" class="ax"/><path d="M36 %.1fH268" class="av"/>' % Y(avg),
           '<path d="M%s" class="ln"/>' % 'L'.join('%.1f %.1f' % (X(i), Y(p)) for i, p in enumerate(v))]
    out += [t(X(year(y)), 175, y, 'middle') for y in (2000, 2005, 2010, 2015, 2020, 2025)]
    out += ['<circle cx="%.1f" cy="%.1f" r="4"/>' % (X(i), Y(v[i])) for i in (0, peak, low, end)]
    out += [t(29, Y(v[0]) + 4, '$%.2f' % v[0], 'end', 'n'), t(X(peak) - 8, Y(v[peak]) - 21, w[1]), t(X(peak) - 8, Y(v[peak]) - 9, '$%.2f' % v[peak], cls='n'),
            t(X(low), Y(v[low]) + 16, '$%.2f' % v[low], 'middle', 'n'), t(275, Y(v[end]) + 5, '$%.2f' % v[end], cls='n b'), t(268, Y(avg) + 18, w[0] % avg, 'end', 'a')]
    return ''.join(out) + '</svg>'


def main():
    src = read(os.path.join(SRC, 'src.html'))
    word = read(os.path.join(ROOT, 'img/brand/dcacafe-wordmark.svg'))
    white = read(os.path.join(ROOT, 'img/brand/dcacafe-wordmark-white.svg'))
    path = lambda i: re.search(r'<path id="%s"[^>]*? d="([^"]*)"' % i, word).group(1)
    uri = 'data:image/svg+xml;base64,' + base64.b64encode(white.replace('<svg ', '<svg width="3919" height="1034" ', 1).encode()).decode()
    for lang, g, out in (('en', 2, PAGE), ('zh', 1, 'zh/' + PAGE)):
        learn = read(os.path.join(SRC, 'learn-%s.html' % lang)).replace('@@COFFEE@@', coffee(lang))
        s = MARK.sub(lambda m: m.group(g), src)
        for k, val in {'@@LEARN@@': learn, '@@CANDLE@@': path('candle'), '@@DEE@@': path('D'), '@@LOGOW@@': uri, '@@ZH@@': '/zh' if lang == 'zh' else ''}.items():
            s = s.replace(k, val)
        if re.search(r'«|»|¦|@@', s):
            raise SystemExit('[calculator] 有沒換掉的記號:' + re.search(r'.{0,40}(?:«|»|¦|@@).{0,40}', s).group(0))
        if lang == 'en':
            vis = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
            if re.search(r'[\u4e00-\u9fff]', vis):
                raise SystemExit('[calculator] 英文版還有中文:' + re.search(r'.{0,40}[\u4e00-\u9fff].{0,40}', vis).group(0))
            s = vis
        s = page_zh_static.put_footer(shell(lang, s, learn), lang)
        with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
            f.write(s)
        print('[calculator]', out, len(s))


if __name__ == '__main__':
    main()
