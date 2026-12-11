#!/usr/bin/env python3
"""首頁(index.html)英文靜態文字同步成 JS 會換上的英文。

index.html 是原稿、直接上線,不經過建置。頁內 T.en 是訪客實際看到的英文,
但 HTML 裡寫死的靜態文字常停在舊版(甚至是中文),不執行 JS 的爬蟲(Bing／ChatGPT)
就讀到舊文案、中英混雜。這支把 setLang() 的 ids 清單對應元素的內文,換成 T.en 的同一份文字;
訪客看到的畫面不變。

另外把 learn.html(FAQPage)、brand.html(DCA Score 定義)的英文結構化資料
從頁面現有文字重新產生、寫回原稿 <head>(page_zh_static.ld_tags)。

頁尾(chrome.js 產生)也寫一份靜態版進 index.html(page_zh_static.put_footer),
讓爬蟲讀得到資產頁連結;中文版由 build-i18n 換成中文頁尾。

Build assets + i18n 每次都會跑;有改動就連同產物一起 commit。重跑結果相同(沒變就不寫檔)。
用法:python3 scripts/sync-home-static.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_zh_static as pz  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'index.html')


def main():
    src = open(SRC, encoding='utf-8').read()
    head, body = pz._body_split(src)
    body, n = pz.replace_ids('index.html', body, pz._js_map('index.html', src, 'en'), quiet=True)
    out = pz.put_footer(head + body, 'en')
    if out == src:
        print('[sync-home-static] index.html 英文靜態文字已同步(%d 處),無變化' % n)
        return
    with open(SRC, 'w', encoding='utf-8') as f:
        f.write(out)
    print('[sync-home-static] index.html 英文靜態文字已更新(%d 處)' % n)


def sync_ld():
    for name in ('learn.html', 'brand.html'):
        path = os.path.join(ROOT, name)
        src = open(path, encoding='utf-8').read()
        out = pz.put_ld(src, pz.ld_tags(name, src, 'en'))
        if out == src:
            print('[sync-home-static] %s 結構化資料無變化' % name)
            continue
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print('[sync-home-static] %s 結構化資料已更新' % name)


if __name__ == '__main__':
    main()
    sync_ld()
