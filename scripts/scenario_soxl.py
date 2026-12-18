"""SOXL이 처음 40달러대(종가 < 50)로 내려온 날부터 가상 $20,000 시나리오 (4편 예시 규칙).
규칙: 40분할 1회 $500, 종가 <= 전일 종가 x1.02 이면 LOC 매수, 묶음별 매수가 x1.10 이상 마감 시 그 묶음 LOC 매도,
현금 $500 미만이면 매수 멈춤, 수수료 0.1% 가정. 비교: 같은 날 $20,000 전부 사서 보유.
결과: data/scenario_soxl/{summary,daily,lots}.json"""
import json, math, os
import yfinance as yf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "scenario")
SEED, UNIT, BUY_K, SELL_K, FEE = 20000.0, 500.0, 1.02, 1.10, 0.001

df = yf.download("SOXL", start="2025-06-01", auto_adjust=False, progress=False)
c = df["Close"]
if hasattr(c, "columns"):
    c = c.iloc[:, 0]
c = c.dropna()
# 최근 고점 이후 처음으로 50 미만 마감한 날
peak_i = int(c.values.argmax())
start_i = next((i for i in range(peak_i, len(c)) if c.values[i] < 50), None)
print("고점:", c.index[peak_i].date(), round(float(c.values[peak_i]), 2))
if start_i is None:
    print("고점 이후 50달러 미만 마감한 날이 없어요. 최근 30일 종가:")
    print(c.tail(30).round(2).to_string())
    raise SystemExit(1)
def simulate(ticker, px, peak_date, peak_close):

    dates, closes = [d.strftime("%Y-%m-%d") for d in px.index], [float(v) for v in px.values]
    cash, lots, rows, lot_rows, realized = SEED, [], [], [], 0.0
    hq = math.floor(SEED / (closes[0] * (1 + FEE)))
    hcash = SEED - hq * closes[0] * (1 + FEE)
    n = 0
    for i, (d, cl) in enumerate(zip(dates, closes)):
        bought = sold = 0
        limit = round(closes[i - 1] * BUY_K, 2) if i else None
        keep = []
        for L in lots:
            if i and cl >= L["buy_price"] * SELL_K:
                gross = L["shares"] * cl
                cash += gross * (1 - FEE)
                pnl = gross * (1 - FEE) - L["cost"]
                realized += pnl
                sold += L["shares"]
                L.update(status="sold", sell_date=d, sell_price=round(cl, 2), pnl=round(pnl, 2), pnl_pct=round(pnl / L["cost"], 4))
            else:
                keep.append(L)
        lots = keep
        if i == 0 or cl <= closes[i - 1] * BUY_K:
            if cash >= UNIT:
                q = math.floor(UNIT / (cl * (1 + FEE)))
                if q:
                    cost = q * cl * (1 + FEE)
                    cash -= cost
                    n += 1
                    L = dict(lot=n, buy_date=d, buy_price=round(cl, 2), shares=q, cost=round(cost, 2),
                             target=round(cl * SELL_K, 2), status="open", sell_date=None, sell_price=None, pnl=None, pnl_pct=None)
                    lots.append(L)
                    lot_rows.append(L)
                    bought = q
        shares = sum(L["shares"] for L in lots)
        eq = cash + shares * cl
        heq = hcash + hq * cl
        rows.append(dict(date=d, close=round(cl, 2), buy_limit=limit, bought=bought, sold=sold, shares=shares,
                         cash=round(cash, 2), equity=round(eq, 2), ret=round(eq / SEED - 1, 4),
                         bh_equity=round(heq, 2), bh_ret=round(heq / SEED - 1, 4), realized=round(realized, 2), open_lots=len(lots)))
    for L in lot_rows:
        if L["status"] == "open":
            L["unrealized"] = round(L["shares"] * closes[-1] - L["cost"], 2)


    def mdd(v):
        p, w = v[0], 0
        for x in v:
            p = max(p, x); w = min(w, x / p - 1)
        return round(w * 100, 1)


    summary = dict(ticker=ticker, trigger="SOXL 고점 이후 첫 50달러 미만 마감일", soxl_peak_date=peak_date, soxl_peak_close=peak_close,
                   start=dates[0], start_close=round(closes[0], 2), last_date=dates[-1], last_close=round(closes[-1], 2),
                   days=len(dates), seed=SEED, unit=UNIT, splits=40, fee=FEE,
                   equity=rows[-1]["equity"], ret=rows[-1]["ret"], mdd_pct=mdd([r["equity"] for r in rows]),
                   bh_equity=rows[-1]["bh_equity"], bh_ret=rows[-1]["bh_ret"], bh_mdd_pct=mdd([r["bh_equity"] for r in rows]),
                   cash=rows[-1]["cash"], realized=round(realized, 2), buys=n, sells=sum(1 for L in lot_rows if L["status"] == "sold"),
                   open_lots=rows[-1]["open_lots"], price="Yahoo Finance 분할 보정 종가")
    os.makedirs(OUT, exist_ok=True)
    for name, obj in (("summary", summary), ("daily", rows), ("lots", lot_rows)):
        json.dump(obj, open(os.path.join(OUT, f"{ticker.lower()}_{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(json.dumps(summary, ensure_ascii=False))


start_date = c.index[start_i]
pk_d, pk_c = c.index[peak_i].strftime("%Y-%m-%d"), round(float(c.values[peak_i]), 2)
for tk in ("SOXL", "TQQQ"):
    d2 = yf.download(tk, start="2025-06-01", auto_adjust=False, progress=False)["Close"]
    if hasattr(d2, "columns"):
        d2 = d2.iloc[:, 0]
    simulate(tk, d2.dropna()[start_date:], pk_d, pk_c)
