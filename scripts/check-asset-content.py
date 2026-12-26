#!/usr/bin/env python3
"""回報各資產頁的段落數、中文字數與長青用字。只回報，不擋推送。"""
import re, glob, os, sys
BAN = ["最近","今年","明年","目前","現在","近期","近一年","最新","這次","這一季","如今"]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for f in sorted(glob.glob(os.path.join(root, "assets-data", "*.html"))):
    s = open(f, encoding="utf-8").read()
    a = s.find("intro:{")
    z = s[a:s.find("en:[", a)] if a >= 0 else ""
    items = re.findall(r"lead:'([^']*)'.*?body:'(.*?)'\s*\}", z, re.S)
    chars = sum(len(b) for _, b in items)
    bad = sorted({w for _, b in items for w in BAN if w in b})
    flag = []
    if len(items) < 7: flag.append("段落少於 7")
    if chars < 1200: flag.append("字數偏少")
    if chars > 2500: flag.append("字數偏多")
    if bad: flag.append("長青用字:" + ",".join(bad))
    print(f"{os.path.basename(f):14s} 段落 {len(items):2d}  字數 {chars:5d}  {' / '.join(flag) or 'OK'}")
