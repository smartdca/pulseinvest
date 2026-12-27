#!/usr/bin/env python3
"""守門:重要頁面「不執行 JS 的原始碼」必須有足夠的文字與站內連結。
平常靠 JS 才出現的內容(隱私政策、文章列表、頁尾連結…)若又變回空的,爬蟲與 AdSense 審核就只看到空殼。
門檻刻意放寬,只擋「整塊不見」的退步。用法:python3 scripts/check-static.py(在建置之後跑)
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import static_bake  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (檔案或萬用字元, 最少文字數, 最少站內連結數)
RULES = [
    ('privacy.html', 3000, 20), ('zh/privacy.html', 1200, 20),
    ('about.html', 2000, 20), ('zh/about.html', 800, 20),
    ('insights.html', 3000, 30), ('zh/insights.html', 1500, 30),
    ('index.html', 4000, 40), ('zh/index.html', 1800, 40),
    ('learn.html', 8000, 20), ('zh/learn.html', 3000, 20),
    ('dca-calculator.html', 4000, 40), ('zh/dca-calculator.html', 2000, 40),
    ('trending.html', 1400, 55), ('zh/trending.html', 800, 55),
    ('brand.html', 3000, 20), ('zh/brand.html', 1200, 20),
    ('asset/*.html', 4000, 25), ('zh/asset/*.html', 1500, 25),
    ('blog/*.html', 4000, 20), ('zh/blog/*.html', 3000, 20),
]
# 中文文章標準是 3000 字;以下舊文章篇幅較短,先放寬,新文章一律不得加入此名單
GRANDFATHERED = {
    'zh/blog/btc-dynamic-dca-benjamin-cowen.html', 'zh/blog/buffett-real-advice-dca.html',
    'zh/blog/dca-vs-buying-the-dip.html', 'zh/blog/gold-paper-vs-physical.html',
    'zh/blog/ipo-retrace-pattern-spacex.html', 'zh/blog/method-got-you-here-wont-get-you-there.html',
}


def stats(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<(script|style|noscript|svg)\b.*?</\1>', '', s, flags=re.S | re.I)
    links = len(re.findall(r'<a\b[^>]*\bhref="(?:/|https://dcacafe\.com)[^"]*"', s))
    text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s[s.find('<body'):]))
    return len(text.strip()), links


def main():
    bad = []
    n = 0
    for pat, mt0, ml in RULES:
        for f in sorted(glob.glob(os.path.join(ROOT, pat))):
            n += 1
            t, l = stats(f)
            mt = 1200 if os.path.relpath(f, ROOT) in GRANDFATHERED else mt0
            if t < mt or l < ml:
                bad.append('  %s  文字 %d(至少 %d)、站內連結 %d(至少 %d)' % (os.path.relpath(f, ROOT), t, mt, l, ml))
    # 首頁會變的內容:原始碼裡的對決卡主角、本日精選要跟 assets.js、picks.json 現在的一致(建置時寫入)
    duel_t = static_bake.duel_asset()['ticker']
    pk = static_bake._picks()
    for rel in ('index.html', 'zh/index.html'):
        src = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        if '<!-- STATIC-DUELTK -->%s<' % duel_t not in src:
            bad.append('  %s  原始碼裡的對決卡主角不是 %s(static_bake 沒有寫入)' % (rel, duel_t))
        if pk and pk.get('featured') and '<!-- STATIC-FEATNAME -->%s<' % static_bake.html.escape(pk['featured']['ticker']) not in src:
            bad.append('  %s  原始碼裡的本日精選不是 %s(static_bake 沒有寫入)' % (rel, pk['featured']['ticker']))
    if bad:
        print('[check-static] ✗ 這些頁面不執行 JS 時內容太少、或首頁會變的內容沒寫進原始碼:')
        print('\n'.join(bad))
        sys.exit(1)
    print('[check-static] ✓ %d 頁不執行 JS 也讀得到足夠的文字與連結' % n)


if __name__ == '__main__':
    main()
