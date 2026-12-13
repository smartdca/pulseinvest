#!/usr/bin/env python3
# ============================================================
# update_scores.py — 首頁人氣熱搜、泡泡頁、資產頁相關卡的分數來源
#
# 【為什麼要有這支】
#   原本這三個地方是「每個訪客、每個資產各打一次 ticker-score」。
#   資產會一直增加(幾百支),一個人打開泡泡頁就要打幾百次後端。
#   改成:每天收盤後由這支一次抓好,寫成根目錄的 scores.json,
#   頁面只讀這一份檔案。訪客不管多少,後端每天只被問一輪。
#
# 【做什麼】
#   從 assets.js 讀出所有資產(含加密與 ETF),依序向後端
#   api/ticker-score 問分數,寫進 scores.json:
#     { "updatedAt": "...", "scores": { "<查詢代號大寫>": { "s": 分數, "at": 秒數, "m": 倍數 } } }
#   m 是加碼倍數(資產頁靜態 HERO 的「可加碼至 X 倍」用它)。精簡版回應沒有倍數,
#   所以每支另外問一次 full=1(跟資產頁 JS 同一個網址、同一個 multiplier 欄位)。
#   full=1 失敗只是那支當天沒有 m,分數照常更新。
#   另外每支再問一次 historical-score(10 年週序列),連同 full=1 的即時價格算出
#   資產頁圖 A／圖 B 的極值(10 年最高／最低分數、最深／目前回撤),連同價格與當日漲跌
#   寫進同一筆(p、c、cp、x),給資產頁靜態 HTML 用(scripts/asset_static.py 的 fill_numbers)。
#   算法逐行對照 js/asset-page.js,JS 改了這裡要一起改。任何一步失敗,那一格維持「—」。
#   at 是這一支最後一次成功抓到的時間(Unix 秒),頁面用它判斷太舊就不用。
#
# 【失敗處理】
#   · 某一支抓失敗 → 保留舊值(連同舊的 at),頁面會自己判斷要不要改回即時抓。
#   · 全部失敗 → 不改動檔案,以非零代碼結束(Actions 顯示紅叉)。
#   · 已經不在 assets.js 的代號會從檔案移除。
#
# 【計數器】
#   這支「不算」DCA Score 計算次數:計數只在訪客的瀏覽器裡發生
#   (js/score-count.js 的 dcaCountShown),排程本身不回報。
#   不要把這支併進 push/Alpaca/Brew/Bot 那些會直接寫計數的排程。
# ============================================================
import json, math, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

ROOT      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_JS = os.path.join(ROOT, "assets.js")
OUT       = os.path.join(ROOT, "scores.json")
API       = os.environ.get("SCORE_API", "https://proxy-three-mu-47.vercel.app/api/ticker-score")
GAP_SEC   = 0.4     # 每支之間間隔,不要一次轟後端
FULL_GAP  = 3.5     # full=1 之後多等一下:每支約 4 秒、2 次請求,合計每分鐘不到 30 次(後端上限)
HIST_API  = os.environ.get("HIST_API", API.replace("ticker-score", "historical-score"))
TRIES     = 3
FULL_TRIES = 2
WEEKS     = 520          # 與 js/asset-page.js 的 WEEKS 相同(10 年週資料)
MS_W      = 7 * 864e5


def read_assets():
    """回傳 assets.js 裡每支資產的查詢代號(大寫,不重複,保留順序)。"""
    src = open(ASSETS_JS, encoding="utf-8").read()
    start = src.find("window.DCA_ASSETS")
    end = src.find("];", start)
    block = src[start:end]
    pos = [m.start() for m in re.finditer(r"\bticker\s*:\s*'", block)] + [len(block)]
    out = []
    for a, b in zip(pos, pos[1:]):
        seg = block[a:b]
        t = re.match(r"ticker\s*:\s*'([^']+)'", seg).group(1)
        q = re.search(r"\bquery\s*:\s*'([^']+)'", seg)
        q = (q.group(1) if q else t).upper()
        if q not in out:
            out.append(q)
    return out


def fetch_score(q):
    url = API + "?ticker=" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={"User-Agent": "dcacafe-scores-bot", "Accept": "application/json, application/x-dcacafe"})
    for i in range(TRIES):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode("utf-8"))
            d = j["data"] if isinstance(j.get("data"), dict) else {}
            s = j.get("score", d.get("score"))
            m = j.get("multiplier", d.get("multiplier"))
            if isinstance(s, (int, float)):
                return round(float(s), 2), (round(float(m), 2) if isinstance(m, (int, float)) else None)
        except Exception as e:
            print(f"  {q} 第 {i + 1} 次失敗:{e}")
        time.sleep(2 * (i + 1))
    return None, None


def _get_json(url, tries):
    req = urllib.request.Request(url, headers={"User-Agent": "dcacafe-scores-bot", "Accept": "application/json, application/x-dcacafe"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            print(f"  {url.split('?')[0].rsplit('/', 1)[-1]} {url.split('=')[-1]} 第 {i + 1} 次失敗:{e}")
        time.sleep(2 * (i + 1))
    return None


def fetch_full(q):
    """跟資產頁 JS 打同一個網址(?ticker=X&full=1):倍數、即時價格、當日漲跌。失敗回 None。"""
    j = _get_json(API + "?ticker=" + urllib.parse.quote(q) + "&full=1", FULL_TRIES)
    if not isinstance(j, dict):
        return None
    b = j.get("basic") if isinstance(j.get("basic"), dict) else {}
    num = lambda v: float(v) if isinstance(v, (int, float)) and math.isfinite(v) else None
    return {"m": (round(num(j.get("multiplier")), 2) if num(j.get("multiplier")) is not None else None),
            "score": num(j.get("score")), "price": num(b.get("price")),
            "change": num(b.get("change")), "changePct": num(b.get("changePct"))}


def fetch_series(q):
    """跟資產頁 JS 打同一個網址(historical-score):10 年週序列。少於 20 筆就當沒有(與 JS 相同)。"""
    j = _get_json(HIST_API + "?ticker=" + urllib.parse.quote(q), FULL_TRIES)
    ser = j.get("series") if isinstance(j, dict) else None
    return ser if isinstance(ser, list) and len(ser) >= 20 else None


# ── 資產頁圖 A / 圖 B 的極值(給靜態 HTML 用)──────────────────────
# 逐行對照 js/asset-page.js:applyRealSeries、recomputeDerived、patchLiveTail、
# 圖 A 的 10 年高低分數、圖 B(預設 dd 模式)的最深回撤與目前回撤。JS 的算法改了,這裡要一起改。
def _jsr(x):            # Math.round
    return int(math.floor(x + 0.5))


def _f0(x):             # (x).toFixed(0)
    n = int(math.floor(abs(x) + 0.5))
    return ("-" if x < 0 else "") + str(n)


def _ym(ms):            # fmtYM(用 UTC,與日期型週字串在 JS 的解讀一致)
    d = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    return "%d/%02d" % (d.year, d.month)


def compute_extras(series, price, score, now_ms):
    try:
        take = series[-WEEKS:] if len(series) >= WEEKS else series
        hist = len(take)
        pad = WEEKS - hist
        h0 = WEEKS - hist
        PX, TS, SC = [], [], []
        for i in range(WEEKS):
            r = take[max(0, i - pad)]
            PX.append(float(r["price"]))
            w = r.get("week")
            t = None
            if isinstance(w, str):
                t = datetime.strptime(w[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000
            elif isinstance(w, (int, float)) and w > 1e11:
                t = float(w)
            TS.append(t if t is not None else now_ms - (WEEKS - 1 - i) * MS_W)
            SC.append(_jsr(float(r["score"])))
        if isinstance(price, (int, float)) and price > 0:          # patchLiveTail
            PX[WEEKS - 1] = price
            TS[WEEKS - 1] = now_ms
            if isinstance(score, (int, float)):
                SC[WEEKS - 1] = _jsr(score)
        DD = []
        for i in range(WEEKS):
            hi = PX[i]
            for j in range(max(h0, i - 51), i + 1):
                hi = max(hi, PX[j])
            DD.append((PX[i] / hi - 1) * 100)
        hs, ls, hi_i, lo_i = -1, 101, None, None
        for i in range(WEEKS - hist, WEEKS):                         # 圖 A:嚴格大於／小於,取第一個
            if SC[i] > hs:
                hs, hi_i = SC[i], i
            if SC[i] < ls:
                ls, lo_i = SC[i], i
        ext, ei = 0.0, h0
        for i in range(h0, WEEKS):                                   # 圖 B:最深回撤
            if DD[i] < ext:
                ext, ei = DD[i], i
        cur = DD[WEEKS - 1]
        return {"hv": str(hs), "hs": "%s · $%d" % (_ym(TS[hi_i]), _jsr(PX[hi_i])),
                "lv": str(ls), "ls": "%s · $%d" % (_ym(TS[lo_i]), _jsr(PX[lo_i])),
                "dv": _f0(ext) + "%", "ds": "%s · $%d" % (_ym(TS[ei]), _jsr(PX[ei])),
                "cv": _f0(cur) + "%", "cs": "$%d" % _jsr(PX[WEEKS - 1])}
    except Exception as e:
        print(f"  極值計算失敗:{e}")
        return None


def main():
    queries = read_assets()
    try:
        old = json.load(open(OUT, encoding="utf-8")).get("scores", {})
    except Exception:
        old = {}

    now = int(time.time())
    scores, ok, bad, m_bad = {}, 0, [], []
    for q in queries:
        s, m = fetch_score(q)
        if s is not None:
            time.sleep(GAP_SEC)
            full = fetch_full(q)               # 倍數(plain 沒有時)、價格、當日漲跌
            time.sleep(FULL_GAP)
            series = fetch_series(q)           # 10 年週序列 → 圖的極值
            time.sleep(FULL_GAP)
            if m is None and full and full["m"] is not None:
                m = full["m"]
            if m is None:
                m_bad.append(q)
            scores[q] = {"s": s, "at": now}
            if m is not None:
                scores[q]["m"] = m
            if full and full["price"] is not None and full["price"] > 0:
                scores[q]["p"] = round(full["price"], 4)
                if full["change"] is not None and full["changePct"] is not None:
                    scores[q]["c"] = round(full["change"], 4)
                    scores[q]["cp"] = round(full["changePct"], 4)
                if series:
                    x = compute_extras(series, full["price"], full["score"], now * 1000)
                    if x:
                        scores[q]["x"] = x
            ok += 1
        else:
            bad.append(q)
            if q in old:
                scores[q] = old[q]
        time.sleep(GAP_SEC)

    print(f"成功 {ok} / {len(queries)}" + (f",失敗:{', '.join(bad)}" if bad else ""))
    if m_bad:
        print(f"倍數沒抓到(當天不寫 m):{', '.join(m_bad)}")
    if ok == 0:
        sys.exit("全部失敗,不改動 scores.json")

    data = {"updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "scores": scores}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
