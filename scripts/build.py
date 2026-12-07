"""ETF 모니터 데이터 갱신.

etfs.json 의 종목마다 네이버 금융 일봉(시가·고가·저가·종가)을 받아
data/returns.json, data/prices.json, data/hl.json, data/meta.json 을 다시 씁니다.
받지 못한 종목은 직전 파일의 값을 그대로 둡니다.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
KST = dt.timezone(dt.timedelta(hours=9))
URL = "https://fchart.stock.naver.com/sise.nhn?symbol={}&timeframe=day&count=300&requestType=0"
KEEP_DAYS = 380
INDEX = {"KOSPI", "KOSDAQ"}


def fetch(code):
    req = urllib.request.Request(URL.format(code), headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("euc-kr", "replace")
    rows = []
    for m in re.finditer(r'data="([^"]+)"', raw):
        p = m.group(1).split("|")
        if len(p) < 5 or p[4] in ("", "null"):
            continue
        d = f"{p[0][:4]}-{p[0][4:6]}-{p[0][6:8]}"
        rows.append((d, float(p[2]), float(p[3]), float(p[4])))  # date, high, low, close
    return rows


def load_prev():
    """직전 파일(prices.json, hl.json)에서 종목별 (date, high, low, close)를 읽는다."""
    prev = {}
    try:
        pv = json.load(open(os.path.join(DATA, "prices.json"), encoding="utf-8"))["values"]
        hv = json.load(open(os.path.join(DATA, "hl.json"), encoding="utf-8"))["values"]
    except Exception:
        return prev
    num = lambda s: float(str(s).replace(",", "")) if str(s).strip() not in ("", "#N/A") else None
    day = lambda s: (lambda m: f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None)(re.match(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", str(s)))
    hl = {}
    for j in range(0, len(hv[0]), 3):
        code = hv[0][j]
        for r in hv[2:]:
            if len(r) > j + 2 and day(r[j]) and num(r[j + 1]) is not None and num(r[j + 2]) is not None:
                hl[(code, day(r[j]))] = (num(r[j + 1]), num(r[j + 2]))
    for j in range(0, len(pv[1]), 2):
        code = pv[1][j]
        if code == "229200":
            continue
        out = []
        for r in pv[3:]:
            if len(r) > j + 1 and day(r[j]) and num(r[j + 1]) is not None:
                d = day(r[j]); h, l = hl.get((code, d), (None, None))
                out.append((d, h, l, num(r[j + 1])))
        prev[code] = out
    for L in json.load(open(os.path.join(DATA, "prices.json"), encoding="utf-8")).get("live", [])[1:]:
        code = str(L[0]) if L else ""
        if code in prev and len(L) > 5 and re.match(r"\d{4}-\d{2}-\d{2}$", str(L[5])) and num(L[1]) is not None:
            if not prev[code] or L[5] > prev[code][-1][0]:
                prev[code].append((L[5], num(L[2]), num(L[3]), num(L[1])))
    return prev


def returns(series):
    """시트와 같은 규칙: 5·10·20일은 거래일, 3·6·12개월은 91·182·365일 전 이전 마지막 종가."""
    dates = [dt.date.fromisoformat(s[0]) for s in series]
    closes = [s[3] for s in series]
    n = len(closes); p = closes[-1]; t = dates[-1]
    r = lambda k: p / closes[n - 1 - k] - 1 if n > k else None
    def q(days):
        lim = t - dt.timedelta(days=days)
        if dates[0] > lim:
            return None
        i = max(i for i, d in enumerate(dates) if d <= lim)
        return p / closes[i] - 1
    return t.isoformat(), p, [r(5), r(10), r(20), q(91), q(182), q(365)]


def main():
    etfs = json.load(open(os.path.join(ROOT, "etfs.json"), encoding="utf-8"))
    prev = load_prev()
    cutoff = (dt.datetime.now(KST).date() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    series, failed = {}, []
    for e in etfs:
        code = e["code"]
        try:
            s = fetch(code)
            if len(s) < 2:
                raise ValueError("no rows")
        except Exception as ex:
            print(f"! {code} {e['name']}: {ex}", file=sys.stderr)
            failed.append(code)
            s = prev.get(code, [])
        series[code] = [x for x in s if x[0] >= cutoff]
        time.sleep(0.3)
    if len(failed) > len(etfs) * 0.2:
        sys.exit(f"too many failures, data left unchanged: {failed}")

    pct = lambda v: "" if v is None else f"{v * 100:.1f}%"
    ret = [["구분", "카테고리", "ETF명", "유형", "종목코드", "기준일", "종가", "5일", "10일", "20일", "3개월", "6개월", "1년"]]
    for e in etfs:
        s = series[e["code"]]
        if len(s) < 2:
            ret.append([e["group"], e["category"], e["name"], e["type"], e["code"]]); continue
        asof, close, rs = returns(s)
        cl = f"{close:,.2f}" if e["code"] in INDEX else f"{close:,.0f}"
        ret.append([e["group"], e["category"], e["name"], e["type"], e["code"], asof, cl] + [pct(v) for v in rs])

    depth = max(len(s) for s in series.values())
    pv = [[], [], []]; hv = [[], []]
    for e in etfs:
        pv[0] += [e["name"], ""]; pv[1] += [e["code"], ""]; pv[2] += ["Date", "Close"]
        hv[0] += [e["code"], "", ""]; hv[1] += ["Date", "High", "Low"]
    for i in range(depth):
        pr, hr = [], []
        for e in etfs:
            s = series[e["code"]]
            if i < len(s):
                d, h, l, c = s[i]
                pr += [d, repr(c)]
                hr += [d, "" if h is None else repr(h), "" if l is None else repr(l)]
            else:
                pr += ["", ""]; hr += ["", "", ""]
        pv.append(pr); hv.append(hr)

    J = lambda o, f: json.dump(o, open(os.path.join(DATA, f), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    J({"values": ret}, "returns.json")
    J({"values": pv}, "prices.json")
    J({"values": hv}, "hl.json")
    asof = max(r[5] for r in ret[1:] if len(r) > 5)
    J({"updated": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"), "asof": asof, "failed": failed}, "meta.json")
    print("asof", asof, "failed", failed)


if __name__ == "__main__":
    main()
