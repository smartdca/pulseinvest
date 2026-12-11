#!/usr/bin/env python3
"""IndexNow:頁面有更新就主動通知 Bing(ChatGPT 搜尋用 Bing 索引),不用等它自己來爬。

用法:python3 scripts/indexnow.py          # 通知 HEAD 這個 commit 改到的頁面
     python3 scripts/indexnow.py --dry-run # 只列出網址,不送出

· 由 Update Scores、Build assets + i18n 在 bot commit 推送成功後呼叫。
· 只送 sitemap.xml 裡有的網址(改到的 .html 對應過去;zh/ 與英文版互相帶上一支)。
· 驗證金鑰檔在網站根目錄 KEY.txt(內容就是金鑰,本來就是公開的)。
· 任何失敗只印出訊息、以 0 結束,不會讓 workflow 失敗、不影響分數與建置。
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'dcacafe.com'
SITE = 'https://' + HOST + '/'
KEY = '1b4f1f9f6cd9e83d250cd907f8c1a801'
ENDPOINT = 'https://api.indexnow.org/indexnow'


def sitemap_urls():
    s = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
    return set(re.findall(r'<loc>([^<]+)</loc>', s))


def to_url(path):
    if path == 'index.html':
        return SITE
    if path == 'zh/index.html':
        return SITE + 'zh/'
    return SITE + path


def changed_pages():
    out = subprocess.run(['git', 'diff', '--name-only', 'HEAD^', 'HEAD'], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split()
    pages = set()
    for p in out:
        if not p.endswith('.html'):
            continue
        pages.add(p)
        pages.add(p[3:] if p.startswith('zh/') else 'zh/' + p)   # 中英互相帶上
    # 新文章上線時,文章列表頁(insights)也跟著變,一起送
    if any(p.startswith(('blog/', 'zh/blog/')) for p in pages):
        pages.update({'insights.html', 'zh/insights.html'})
    return pages


def main():
    dry = '--dry-run' in sys.argv
    try:
        allowed = sitemap_urls()
        urls = sorted(u for u in (to_url(p) for p in changed_pages()) if u in allowed)
    except Exception as e:
        print('[indexnow] 讀不到改動或 sitemap,略過:%s' % e)
        return
    if not urls:
        print('[indexnow] 沒有要通知的頁面')
        return
    print('[indexnow] %d 個網址%s' % (len(urls), '(只列出,不送出)' if dry else ''))
    for u in urls[:10]:
        print('  ' + u)
    if len(urls) > 10:
        print('  …')
    if dry:
        return
    body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': SITE + KEY + '.txt',
                       'urlList': urls}).encode('utf-8')
    req = urllib.request.Request(ENDPOINT, data=body, method='POST',
                                 headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print('[indexnow] 已送出,HTTP %s' % r.status)   # 200 或 202 都算成功
    except urllib.error.HTTPError as e:
        print('[indexnow] 送出失敗,HTTP %s:%s' % (e.code, e.read()[:200]))
    except Exception as e:
        print('[indexnow] 送出失敗:%s' % e)


if __name__ == '__main__':
    main()
