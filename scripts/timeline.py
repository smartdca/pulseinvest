# -*- coding: utf-8 -*-
"""
項目時間軸：文章裡一排可以左右滑的卡片，一件事一張卡。
────────────────────────────────────────────────────────────────
資料在根目錄的 timeline.json；posts.json 的文章加上 "timeline": true，
generate blog.py 就把這一排放在文章內文和「延伸閱讀」之間。
全部內容和連結都在網頁原始碼裡，樣式和程式只寫進那一頁，不動共用檔。

timeline.json 一張卡一行：
  d        開始日期；c 類別（見 CATS）；zh／en 標題，「頁面｜功能」的前半會變淡
  log      更新清單，上舊下新。d 是日期；只知道月份寫「年-月」；不知道日期寫 later
  url      卡片下方的連結（站內從 / 開始寫；中文版有這一頁就自動連中文版）
  ongoing  true：一直在做、沒有單一更新日，不顯示「最後更新」
  list     posts＝自動列出全部文章；assets＝列出 assets 陣列裡的資產頁
  on       選填，哪一天才公開（台北時間）。可放在卡片上，也可放在某一筆 log 上；
           日期還沒到就完全不輸出，所以可以跟下一篇文章一起先推上來。

資料檔是公開的，只放要給讀者看的內容：公式與權重、金鑰、帳號號碼一律不寫。
"""
import html
import json
import os
import re
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'timeline.json')
E = html.escape

# 類別：代號 → (樣式, 中文, 英文)
CATS = {
    'feature': ('fe', '功能', 'Feature'), 'backend': ('bg', '背景', 'Backend'),
    'decision': ('de', '決定', 'Decision'), 'page': ('pg', '頁面', 'Page'),
    'link': ('ex', '外連', 'Link'), 'marketing': ('mk', '行銷', 'Marketing'),
    'account': ('ac', '帳號', 'Account'), 'content': ('ct', '內容', 'Content'),
}
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def load(today):
    """讀資料，去掉公開日還沒到的卡片和更新。"""
    with open(DATA, encoding='utf-8') as f:
        raw = json.load(f)
    cards = []
    for c in raw['cards']:
        if c.get('on', '') > today:
            continue
        c = dict(c, log=[e for e in c['log'] if e.get('on', '') <= today])
        if c['log']:
            cards.append(c)
    return dict(raw, cards=cards)


def last_public(today):
    """最近一次公開更新的日期（沒有寫 on 的不算），給文章的「內容更新於」和 sitemap 用。"""
    ons = [c.get('on', '') for c in load(today)['cards']]
    ons += [e.get('on', '') for c in load(today)['cards'] for e in c['log']]
    return max(ons, default='')


def _exact(d):
    return bool(re.fullmatch(r'\d{4}-\d\d-\d\d', d))


def _mdy(d):
    return '%s/%s/%s' % (d[5:7], d[8:10], d[:4])


def _when(d, zh):
    if d == 'later':
        return '之後' if zh else 'Later'
    if _exact(d):
        return '%s/%s' % (d[5:7], d[8:10])
    m = int(d[5:7])
    return '%d 月' % m if zh else MONTHS[m - 1]


def _href(u, zh):
    """站內連結：中文版有那一頁就連中文版。寫法跟頁尾一樣，href 是該語言網址，data-href 是英文原路徑。"""
    if not u.startswith('/') or u.startswith('/go/') or u.startswith('/week/'):
        return 'href="%s"' % E(u)
    rel = 'index.html' if u == '/' else u.lstrip('/')
    has_zh = u.startswith('/blog/') or os.path.exists(os.path.join(ROOT, 'zh', rel))
    return 'href="%s" data-href="%s"' % (E('/zh' + u if zh and has_zh else u), E(u if u != '/' else '/index.html'))


def _label(u, zh):
    if u.startswith('mailto:'):
        return '寄信 →' if zh else 'Email us →'
    if u.startswith('/') and not u.startswith('/go/'):
        return '打開這一頁 →' if zh else 'Open page →'
    return '前往 →' if zh else 'Visit →'


def _words(t):
    """DCA Score 和有連字號的英文字不從中間斷行。"""
    return re.sub(r'DCA Score|\w+(?:-\w+)+', r'<span class="tl-w">\g<0></span>', E(t))


def _clauses(t):
    """標題換行只斷在標點：逗號、頓號、冒號之後，左括號引號之前，右括號引號之後。太長的子句就不處理。"""
    parts = [x for x in re.split(r'(?<=[，：、])|(?=[（「])|(?<=[）」])(?![，：、。）」])|(?<= )(?=\()', t) if x]
    width = lambda x: sum(16 if ord(ch) > 0x2e80 else 8 for ch in x)
    if len(parts) < 2 or max(map(width, parts)) > 205:
        return _words(t)
    return ''.join('<span class="tl-c">%s</span>%s' % (_words(x.rstrip()), ' ' if x.endswith(' ') else '') for x in parts)


def _title(t):
    for bar, gap in (('｜', ''), (' |', ' ')):
        if bar in t:
            a, b = t.split(bar, 1)
            return '<span class="tl-pre">%s%s</span>%s%s' % (E(a), bar, gap, _clauses(b.lstrip()))
    return _clauses(t)


def _sub_list(c, data, posts, zh):
    """文章、資產頁這兩張卡的完整清單：[(日期, 名稱, 網址)]。"""
    if c.get('list') == 'posts':
        return [(p['date'], p['title_zh' if zh else 'title_en'], '/blog/%s.html' % p['slug'])
                for p in sorted(posts, key=lambda p: p['date'])]
    if c.get('list') == 'assets':
        return [(d, t, '/asset/%s.html' % t.lower()) for d, t in data['assets']]
    return []


def _rows(items, year=None):
    """[(日期, 顯示的日期, 內容 HTML)] → 清單；換年時先放一行年份。year＝前面已經標過的年份。"""
    out, opened = '', False
    for d, when, body in items:
        y = d[:4] if d != 'later' else year
        if y != year or not opened:
            out += '</ul>' if opened else ''
            out += '<p class="tl-year">%s</p>' % y if y != year else ''
            out += '<ul class="tl-list">'
            year, opened = y, True
        out += '<li><time>%s</time>%s</li>' % (when, body)
    return out + '</ul>'


def _card(c, data, posts, day1, zh):
    css, cat_zh, cat_en = CATS[c['c']]
    subs = _sub_list(c, data, posts, zh)
    title = c['zh' if zh else 'en']
    if subs:
        title += ('（%d %s）' % (len(subs), '篇' if c['list'] == 'posts' else '檔')) if zh else ' (%d)' % len(subs)
    rows = []
    for e in c['log']:
        t = E(e['zh' if zh else 'en'])
        rows.append((e['d'], _when(e['d'], zh), '<a %s>%s</a>' % (_href(e['url'], zh), t) if e.get('url') else '<span>%s</span>' % t))
    body = _rows(rows)
    if subs:
        body += '<div class="tl-subs">%s</div>' % _rows([(d, _when(d, zh), '<a %s>%s</a>' % (_href(u, zh), E(t))) for d, t, u in subs],
                                                     [e['d'] for e in c['log'] if _exact(e['d'])][-1][:4])
    if c.get('ongoing'):
        last = '持續進行' if zh else 'Ongoing'
    else:
        last = '%s %s' % ('最後更新' if zh else 'Last updated', _mdy(max([e['d'] for e in c['log'] if _exact(e['d'])] + [s[0] for s in subs])))
    url = c.get('url')
    if isinstance(url, dict):
        url = url['zh' if zh else 'en']
    go = ''
    if url:
        ext = '' if url.startswith(('/', 'mailto:')) and not url.startswith('/go/') else ' target="_blank" rel="noopener%s"' % (
            ' sponsored' if url.startswith('/go/') or 'aff_id=' in url else '')
        go = '<a class="tl-go" %s%s>%s</a>' % (_href(url, zh), ext, _label(url, zh))
    y, m, d = map(int, c['d'].split('-'))
    return ('<li class="tl-card%s"><div class="tl-band tl-%s"><span>%s<i>Day %d</i></span><b>%s</b></div>'
            '<div class="tl-body"><h3>%s</h3><p class="tl-last">%s</p>%s</div>'
            '<div class="tl-foot">%s<button type="button" class="tl-more" aria-expanded="false" hidden>%s</button></div></li>\n'
            % (' hasfoot' if go else '', css, _mdy(c['d']), (date(y, m, d) - day1).days + 1, cat_zh if zh else cat_en,
               _title(title), last, body, go, '展開 ▾' if zh else 'More ▾'))


def section(lang, posts, today):
    zh = lang == 'zh'
    data = load(today)
    cards = data['cards']
    day1 = date(*map(int, cards[0]['d'].split('-')))
    last_day = (date(*map(int, cards[-1]['d'].split('-'))) - day1).days + 1
    head = (('項目時間軸', '從 Day 1 開始，一張卡一件事', '左右滑動，看 DCAcafé 怎麼一步一步做出來。') if zh else
            ('Build log', 'What we built, one card at a time', 'Swipe to see how DCAcafé came together.'))
    a = (('上一批', '下一批', '時間軸位置', '回到第一張', '跳到最後一張') if zh else
         ('Previous cards', 'Next cards', 'Timeline position', 'Go to the first card', 'Go to the last card'))
    return ('<style>%s</style>\n<section class="tl" id="timeline"><div class="tl-head"><div><div class="tl-k">%s</div><h2>%s</h2><p class="tl-sub">%s</p></div>'
            '<div class="tl-nav"><button type="button" aria-label="%s">←</button><button type="button" aria-label="%s">→</button></div></div>\n'
            '<div class="tl-scrub"><button type="button" aria-label="%s">Day 1</button><input type="range" min="0" max="1" value="0" step="1" aria-label="%s">'
            '<button type="button" aria-label="%s">Day %d</button></div>\n'
            '<ol class="tl-track">\n%s</ol></section>\n<script>%s</script>\n'
            % ((CSS,) + head + a[:2] + (a[3], a[2], a[4], last_day, ''.join(_card(c, data, posts, day1, zh) for c in cards), JS)))


# ── 樣式與程式（只寫進有時間軸的那一頁）──────────────────────────────────
BEAN = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='6 6 208 208'%3E%3Cdefs%3E%3CradialGradient id='g' cx='.4' cy='.3' r='.8'%3E%3Cstop offset='0' stop-color='%23a56f43'/%3E%3Cstop offset='.55' stop-color='%236b4526'/%3E%3Cstop offset='1' stop-color='%233b230f'/%3E%3C/radialGradient%3E%3C/defs%3E%3Cpath d='M158 27L170 35L179 44L186 54L191 65L194 78L195 91L194 105L191 119L186 133L178 149L168 164L158 176L147 186L136 193L124 199L112 203L100 204L87 203L75 199L62 193L50 185L41 176L34 166L29 155L26 142L25 129L26 115L29 101L34 87L42 71L52 56L62 44L73 34L84 27L96 21L108 17L120 16L133 17L145 21Z' fill='url%28%23g%29'/%3E%3Cpath d='M158 27C175 106 45 114 62 193' fill='none' stroke='%232a170a' stroke-width='15' stroke-linecap='round'/%3E%3Cpath d='M158 27C175 106 45 114 62 193' fill='none' stroke='%23c8955f' stroke-width='4' stroke-linecap='round' transform='translate%289 1%29' opacity='.7'/%3E%3C/svg%3E"
CSS = '''.tl{scroll-margin-top:70px;margin:40px 0 0;padding-top:32px;border-top:1px solid var(--border);--cw:236px;--ch:248px}
.tl-head{display:flex;justify-content:space-between;align-items:flex-end;gap:20px}
.tl-k{display:inline-flex;align-items:center;gap:6px;font-size:10px;letter-spacing:2px;text-transform:uppercase;color:var(--accent);font-weight:650;margin-bottom:10px}
.tl-k::before{content:"";width:18px;height:1.5px;background:var(--accent);display:inline-block}
.tl h2{font-weight:650;font-size:22px;line-height:1.3;letter-spacing:-.4px;color:var(--ink);margin:0 0 7px}
.tl-sub{font-size:14px;line-height:1.6;color:var(--ink2);margin:0}
.tl-nav{display:none}
.tl-track{list-style:none;display:flex;align-items:flex-start;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;scrollbar-width:none;margin:6px -22px 0;padding:4px 22px 20px;scroll-padding-left:22px}
.tl-track::-webkit-scrollbar{display:none}
.tl-card{flex:0 0 var(--cw);height:var(--ch);scroll-snap-align:start;background:var(--surface);border:1px solid var(--border);border-radius:20px;overflow:hidden;box-shadow:0 1px 2px rgba(0,0,0,.04),0 6px 16px rgba(0,0,0,.05);display:flex;flex-direction:column}
.tl-card.open{height:auto;min-height:var(--ch)}
.tl-band{flex:none;display:flex;justify-content:space-between;align-items:center;height:34px;padding:0 14px;font-size:12px;font-weight:600;letter-spacing:0;font-variant-numeric:tabular-nums;white-space:nowrap}
.tl-band i{font-style:normal;margin-left:9px}
.tl-band b{font-weight:650}
.tl-fe{background:#E6F1FB;color:#0C447C}.tl-bg{background:#EFEFEF;color:#2C2C2C}.tl-de{background:#FAECE7;color:#712B13}.tl-pg{background:#E1F5EE;color:#085041}
.tl-ex{background:#EEEDFE;color:#3C3489}.tl-mk{background:#FAEEDA;color:#633806}.tl-ac{background:#FBEAF0;color:#72243E}.tl-ct{background:#EAF3DE;color:#27500A}
.tl-body{flex:1;min-height:0;overflow:hidden;padding:12px 14px}
.tl-card.hasfoot .tl-body{padding-bottom:0}
.tl h3{font-size:16px;font-weight:650;line-height:1.4;letter-spacing:-.2px;color:var(--ink);margin:0;text-wrap:balance}
.tl-pre{color:var(--ink2);white-space:nowrap}
.tl-w{white-space:nowrap}
.tl-c{display:inline-block;max-width:100%}
.tl-last{font-size:12px;line-height:1.5;color:var(--ink2);margin:4px 0 0;font-variant-numeric:tabular-nums}
.tl-year{font-size:12px;font-weight:650;line-height:1.5;color:var(--ink);margin:9px 0 2px;padding-top:9px;border-top:1px solid var(--border);font-variant-numeric:tabular-nums}
.tl-list{list-style:none;margin:0;padding:0}
.tl-list span,.tl-list a{text-wrap:pretty}
.tl-list li{display:grid;grid-template-columns:45px 1fr;font-size:13.5px;line-height:1.5;color:#3a3a3c;padding:2px 0}
.tl-list time{font-size:12.5px;line-height:20px;color:var(--ink2);font-variant-numeric:tabular-nums}
.tl-list a{color:#8a5420;text-decoration:underline;text-underline-offset:2px;text-decoration-color:rgba(200,129,58,.45)}
.tl-subs{margin-top:8px;padding-top:7px;border-top:1px solid var(--border)}
.tl-foot{flex:none;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 14px;min-height:0}
.tl-card.hasfoot .tl-foot{height:46px;position:relative}
.tl-card.clip:not(.open) .tl-foot::before{content:"";position:absolute;left:0;right:0;top:-26px;height:26px;background:linear-gradient(rgba(255,255,255,0),#fff);pointer-events:none}
.tl-go{font-size:13px;font-weight:600;color:#a8651f;text-decoration:none;white-space:nowrap}
.tl-more{margin-left:auto;padding:6px 14px;border-radius:980px;border:1px solid var(--border);background:var(--surface);font:inherit;font-size:12px;font-weight:600;color:var(--ink2);line-height:1.3;cursor:pointer;-webkit-tap-highlight-color:transparent}
.tl-more[hidden]{display:none}
.tl-scrub{display:flex;align-items:center;gap:12px;margin-top:14px;font-size:12px;font-weight:600;color:var(--ink2);font-variant-numeric:tabular-nums;white-space:nowrap}
.tl-scrub input{-webkit-appearance:none;appearance:none;flex:1;min-width:0;height:36px;margin:0;background:transparent;cursor:pointer;--p:0%}
.tl-scrub input:focus{outline:none}
.tl-scrub input:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:8px}
.tl-scrub button{border:0;background:none;padding:8px 0;margin:0;font:inherit;color:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
.tl-scrub input::-webkit-slider-runnable-track{height:4px;border-radius:2px;background:linear-gradient(90deg,var(--accent) var(--p),#e3e1db var(--p))}
.tl-scrub input::-webkit-slider-thumb{-webkit-appearance:none;width:30px;height:30px;margin-top:-13px;border:0;border-radius:50%;background:url("@@BEAN@@") center/30px 30px no-repeat;filter:drop-shadow(0 2px 3px rgba(60,35,15,.35))}
.tl-scrub input::-moz-range-track{height:4px;border-radius:2px;background:linear-gradient(90deg,var(--accent) var(--p),#e3e1db var(--p))}
.tl-scrub input::-moz-range-thumb{width:30px;height:30px;border:0;border-radius:50%;background:url("@@BEAN@@") center/30px 30px no-repeat}
@media(min-width:960px){
 .tl{margin-top:56px;padding-top:44px;--cw:262px}
 .tl-k{font-size:12px;letter-spacing:2.5px;margin-bottom:12px}
 .tl h2{font-size:27px;margin-bottom:8px}
 .tl-sub{font-size:16px}
 .tl-nav{display:flex;gap:8px;flex:none}
 .tl-nav button{width:40px;height:40px;border-radius:50%;border:1px solid var(--border);background:var(--surface);color:var(--ink);font-size:17px;cursor:pointer;display:flex;align-items:center;justify-content:center}
 .tl-nav button:disabled{opacity:.35;cursor:default}
 .tl-scrub{font-size:13px;margin-top:16px}
 .tl-track{gap:16px;margin:8px calc((100% - 100vw) / 2) 0 0;padding:4px calc((100vw - 100%) / 2) 24px 0;scroll-padding-left:0}
}
'''.replace('@@BEAN@@', BEAN)
JS = '''
(function(){
 var s=document.getElementById('timeline');if(!s)return;
 var t=s.querySelector('.tl-track'),cs=[].slice.call(t.children),r=s.querySelector('.tl-scrub input'),
     ends=s.querySelectorAll('.tl-scrub button'),nv=s.querySelectorAll('.tl-nav button'),
     zh=document.documentElement.lang.indexOf('zh')===0,seen={};
 function use(k){if(seen[k])return;seen[k]=1;if(typeof gtag==='function')gtag('event','timeline_use',{kind:k});}
 var over=cs.map(function(c){var b=c.querySelector('.tl-body');return b.scrollHeight>b.clientHeight+1;});
 cs.forEach(function(c,i){
  if(!over[i])return;
  var m=c.querySelector('.tl-more');c.classList.add('hasfoot','clip');m.hidden=false;
  m.addEventListener('click',function(){var o=c.classList.toggle('open');m.setAttribute('aria-expanded',o?'true':'false');
   m.textContent=zh?(o?'收合 ▴':'展開 ▾'):(o?'Less ▴':'More ▾');
   var y=c.getBoundingClientRect().top;if(!o&&y<80)window.scrollBy(0,y-100);if(o)use('expand');});
 });
 var n=cs.length-1;
 function step(){return cs[1].offsetLeft-cs[0].offsetLeft}
 function to(i,how){t.scrollTo({left:i*step(),behavior:how||'auto'})}
 function paint(i){r.value=i;r.style.setProperty('--p',(i/n*100)+'%');nv[0].disabled=i<=0;nv[1].disabled=i>=n;}
 var tick=0;
 t.addEventListener('scroll',function(){if(tick)return;tick=1;requestAnimationFrame(function(){tick=0;use('swipe');
  paint(t.scrollLeft+t.clientWidth>=t.scrollWidth-2?n:Math.max(0,Math.min(n,Math.round(t.scrollLeft/step()))));});},{passive:true});
 t.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('a'))use('link');});
 r.max=n;r.addEventListener('input',function(){to(r.value);r.style.setProperty('--p',(r.value/n*100)+'%');});
 ends[0].addEventListener('click',function(){to(0)});ends[1].addEventListener('click',function(){to(n)});
 nv.forEach(function(b,i){b.addEventListener('click',function(){t.scrollBy({left:(i?3:-3)*step(),behavior:'smooth'})})});
 paint(0);
})();
'''
