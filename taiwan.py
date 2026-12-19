"""台股每日分析 | 在專案根目錄使用
python taiwan.py                       離線檢查範例清單
python taiwan.py --stocks 2330.TW,6488.TWO --data   僅取行情
python taiwan.py --ai                  使用已設定的模型，可能收費
行情與 AI 模式請先依 docs/README_CHT.md 安裝依賴及設定本機 .env。
上市用 .TW，上櫃用 .TWO。只檢查格式，不驗證是否掛牌。
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


def normalize(raw):
    codes = re.split(r"[,，\s]+", raw.strip().upper())
    for code in codes:
        if not re.fullmatch(r"[0-9]{4,6}[A-Z]?\.(TW|TWO)", code):
            raise argparse.ArgumentTypeError(
                f"代碼格式有誤 {code!r}，上市請用 2330.TW，上櫃請用 6488.TWO"
            )
    return ",".join(dict.fromkeys(codes))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stocks", type=normalize, default="2330.TW,0050.TW,6488.TWO")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--data", action="store_true", help="僅取行情")
    mode.add_argument("--ai", action="store_true", help="執行 AI 分析，可能收費")
    args = parser.parse_args()
    print("台股自選清單", args.stocks, flush=True)
    if not (args.ai or args.data):
        print("格式檢查完成。加入 --data 取得行情，或 --ai 執行分析。")
        return 0
    root = Path(__file__).resolve().parent
    cmd = [sys.executable, "main.py", "--stocks", args.stocks,
           "--no-market-review", "--no-notify"]
    if args.data:
        cmd.append("--dry-run")
    env = dict(os.environ, STOCK_LIST=args.stocks, SCHEDULE_ENABLED="false",
               MARKET_REVIEW_ENABLED="false", REPORT_LANGUAGE="zh")
    return subprocess.run(cmd, cwd=root, env=env).returncode


if __name__ == "__main__":
    sys.exit(main())

