"""StockAI Taiwan 1.2. Local entry point for the DSA FastAPI application."""
import math
import os
import re
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import build_opener, ProxyHandler

import requests
from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import FileResponse
from opencc import OpenCC

ROOT = Path(__file__).resolve().parent
TW = timezone(timedelta(hours=8), "Asia/Taipei")
DEFAULT = {"2330.TW":"台積電","2317.TW":"鴻海","2454.TW":"聯發科",
           "3037.TW":"欣興","3189.TW":"景碩","0050.TW":"元大台灣50","6488.TWO":"環球晶"}
SOURCES = {
    "TW": "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL",
    "TWO": "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"
}
CODE = re.compile(r"[0-9]{4,6}[A-Z]?\.(?:TW|TWO)")
router = APIRouter()
cc = OpenCC("s2twp")


@router.get("/tw")
def home():
    return FileResponse(ROOT / "stockai_tw.html", media_type="text/html",
                        headers={"Cache-Control":"no-store"})


def parse(rows, market):
    out = {}
    for item in rows:
        code = item.get("Code") or item.get("SecuritiesCompanyCode") or item.get("SecuritiesCode")
        title = item.get("Name") or item.get("CompanyName") or item.get("SecuritiesCompanyName") or item.get("SecuritiesName")
        symbol = f"{str(code).strip()}.{market}"
        if title and CODE.fullmatch(symbol):
            out[symbol] = str(title).strip()
    return out


def fetch(market):
    try:
        r = requests.get(SOURCES[market], timeout=(4, 9))
        r.raise_for_status()
        return parse(r.json(), market)
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        return {}


@router.get("/tw/list")
def listing():
    stocks = DEFAULT.copy()
    missing = []
    with ThreadPoolExecutor(2) as pool:
        for market, rows in zip(SOURCES, pool.map(fetch, SOURCES)):
            if not rows:
                missing.append(market)
            stocks.update(rows)
    return dict(stocks=stocks, defaults=list(DEFAULT), missing=missing)


def quote(symbol):
    try:
        import yfinance as yf
        bars = yf.Ticker(symbol).history(period="3mo", interval="1d", auto_adjust=False,
                                        timeout=10)["Close"].dropna().sort_index()
        points = [(d.strftime("%Y-%m-%d"),round(float(v),4)) for d,v in bars.items()
                  if math.isfinite(v) and v > 0][-30:]
        date, last = points[-1]
        pct = round(100*(last/points[-2][1]-1),2) if len(points)>1 else None
        return dict(code=symbol,date=date,last=last,pct=pct,points=points)
    except Exception:
        return dict(code=symbol,error="無法取得日線")


@router.get("/tw/quotes")
def quotes(codes: str):
    symbols = list(dict.fromkeys(codes.split(",")))
    if len(symbols)>20 or not all(CODE.fullmatch(s) for s in symbols):
        raise HTTPException(400,"請提供 1 至 20 檔完整台股代碼")
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(quote, ["^TWII"]+symbols))
    return dict(rows=rows, now=datetime.now(TW).isoformat(timespec="seconds"))


@router.post("/tw/convert")
def convert(value: str = Body(..., max_length=80000)):
    return {"text":cc.convert(value)}


def install(app):
    # Give these exact paths priority over the upstream SPA catch-all.
    app.router.routes[0:0] = router.routes


def browse():
    client = build_opener(ProxyHandler({}))
    for _ in range(120):
        try:
            with client.open("http://127.0.0.1:8000/tw",timeout=2) as r:
                if b"StockAI Taiwan" in r.read(1024):
                    webbrowser.open("http://127.0.0.1:8000/tw")
                    return
        except OSError:
            pass
        time.sleep(1)


if __name__ == "__main__":
    os.chdir(ROOT)
    os.environ.update(SCHEDULE_ENABLED="false", MARKET_REVIEW_ENABLED="false",
                      REPORT_LANGUAGE="zh", TZ="Asia/Taipei")
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    if not os.getenv("STOCK_LIST","").strip():
        os.environ["STOCK_LIST"] = ",".join(DEFAULT)
    import uvicorn
    from api.app import app
    from api.middlewares.security_guard import uvicorn_proxy_kwargs
    install(app)
    print("台股首頁 http://127.0.0.1:8000/tw  請保留此視窗，按 Ctrl+C 停止。")
    threading.Thread(target=browse,daemon=True).start()
    uvicorn.run(app,host="127.0.0.1",port=8000,**uvicorn_proxy_kwargs())
