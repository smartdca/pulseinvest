#!/usr/bin/env python3
"""Build live.html from station-test/index.html (the test page is where Live is developed).

    python3 scripts/live-sync.py            # writes live.html and copies the pictures Live needs into media/live/

Keeps live.html's own <head> up to <style> (title, share previews, Chinese head text, language lock, GA4),
points every picture and sound at /media/live/, and swaps the homepage link's tracking tags.
Every replacement must match exactly once, otherwise nothing is written. The Chinese page zh/live.html is made by CI.
"""
import os, re, shutil, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TEST = os.path.join(ROOT, 'station-test')
MEDIA = os.path.join(ROOT, 'media', 'live')

src = open(os.path.join(TEST, 'index.html'), encoding='utf-8').read()
live = open(os.path.join(ROOT, 'live.html'), encoding='utf-8').read()

# head: live's own, from the start of the file up to <style>
i_live, i_src = live.index('<style>'), src.index('<style>')
out = live[:i_live] + src[i_src:]

def rep(a, b, n=1):
    global out
    c = out.count(a)
    if c != n:
        sys.exit(f'live-sync: expected {n} of {a!r}, found {c}; nothing written')
    out = out.replace(a, b)

M = '/media/live/'
rep('src="platform_w.webp?p=', 'src="' + M + 'platform_w.webp?p=')
rep('src="pillar.webp"', 'src="' + M + 'pillar.webp"')
rep("hi.src='platform_w_band4k'", "hi.src='" + M + "platform_w_band4k'")
rep("want='platform_w'+sfx+fb+'.webp'+PIC_V", "want='" + M + "platform_w'+sfx+fb+'.webp'+PIC_V")
rep("pl.src='pillar'+sfx+'.webp'", "pl.src='" + M + "pillar'+sfx+'.webp'")
rep("dir:'trains/", "dir:'" + M + "trains/", max(1, out.count("dir:'trains/")))   # one per train design
rep("'platform_bed.mp3'", "'" + M + "platform_bed.mp3'", 2)
rep("'train_cycle.mp3'", "'" + M + "train_cycle.mp3'")
rep('?utm_source=station&utm_medium=board&utm_campaign=station', '?utm_source=live&utm_medium=board&utm_campaign=wall-st-station')
if 'noindex' in out:
    sys.exit('live-sync: noindex found in the result; nothing written')
# every relative picture or sound left would break on /live
# (sponsor file names in ADS are joined to its absolute dir, and '_b.webp' style endings are joined to a full path)
left = [m.group(0) for m in re.finditer(r"""(\w+:)?['"](?!/|https?:|data:|_)[\w./-]+\.(?:webp|mp3|png|jpg|svg)""", out)
        if not (m.group(1) or '').rstrip(':') in ('logoW', 'logoT', 'logoK', 'markW', 'tagW', 'qr')]
if left:
    sys.exit('live-sync: relative paths left: ' + ', '.join(sorted(set(left))))

open(os.path.join(ROOT, 'live.html'), 'w', encoding='utf-8').write(out)

# ---- board.html: the same page with board mode forced on and its own head (title, description, canonical) ----
brd = open(os.path.join(ROOT, 'board.html'), encoding='utf-8').read()
b_out = brd[:brd.index('<style>')] + out[out.index('<style>'):]
def brep(a, b, n=1):
    global b_out
    c = b_out.count(a)
    if c != n:
        sys.exit(f'live-sync (board): expected {n} of {a!r}, found {c}; nothing written')
    b_out = b_out.replace(a, b)
brep("const BDPAGE=new URLSearchParams(location.search).has('board');", "const BDPAGE=true;")
brep('if(new URLSearchParams(location.search).has("board")){', 'if(true){')
# the "i" text: what the page is, in plain words (also read by search engines). Chinese lives in data-zh and is baked in by build-i18n.
SEO = open(os.path.join(TEST, 'board-info.html'), encoding='utf-8').read().strip()
brep('<p data-i18n="info1"></p><p data-i18n="info2"></p>', SEO)
# one main title per page: the board's is in the text above, so the station's (hidden, for search engines) stays out
t = re.search(r'<h1 id="pgT".*?</h1>\n', b_out)
if not t:
    sys.exit('live-sync (board): the station title <h1 id="pgT"> was not found; nothing written')
brep(t.group(0), '')
open(os.path.join(ROOT, 'board.html'), 'w', encoding='utf-8').write(b_out)

# pictures Live needs: train designs and the floor tile pictures
dst = os.path.join(MEDIA, 'trains')
if os.path.isdir(dst):
    shutil.rmtree(dst)
shutil.copytree(os.path.join(TEST, 'trains'), dst)
for f in os.listdir(TEST):
    if re.fullmatch(r'platform_w.*_f[a-z]+\.webp', f):
        shutil.copy2(os.path.join(TEST, f), os.path.join(MEDIA, f))
shutil.copy2(os.path.join(TEST, 'board_front.webp'), os.path.join(MEDIA, 'board_front.webp'))
print('live.html written; trains and floor pictures copied to media/live/')
