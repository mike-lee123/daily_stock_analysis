"""Read-only Yahoo Finance smoke test for the Windows launcher."""
from datetime import datetime, timedelta, timezone
import math

from taiwan import normalize


def check(download, today):
    failed = False
    for symbol in normalize("2330.TW,0050.TW,6488.TWO").split(","):
        try:
            bars = download(symbol, period="1mo", interval="1d",
                            auto_adjust=False, timeout=15)
            close = bars["Close"].dropna().sort_index()
            date = close.index[-1].date()
            value = float(close.iloc[-1])
            if not math.isfinite(value) or value <= 0 or not 0 <= (today-date).days <= 10:
                raise ValueError(f"日期或價格異常 {date} {value}")
            print(f"TW: {symbol} | {date} | 最近一筆日線 Close {value:.2f} TWD")
        except Exception as exc:
            failed = True
            print(f"TW: {symbol} 無法驗證行情 ({type(exc).__name__}) {exc}")
    return int(failed)


if __name__ == "__main__":
    import yfinance as yf

    def history(symbol, **options):
        return yf.Ticker(symbol).history(**options)

    raise SystemExit(check(history, datetime.now(timezone(timedelta(hours=8))).date()))
