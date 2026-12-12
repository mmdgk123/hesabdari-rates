#!/usr/bin/env python3
"""Fetch market rates from tgju.org and write rates.json.

Output structure matches the historical rates.json exactly:
{"items": {key: {"p": float, "dp": float, "d": str, "ts": str}}, "fetched": ISO-Z}
Prices are in Rial (ons in USD), same as before.
On any fetch/validation failure, exits non-zero WITHOUT touching rates.json,
so the last valid data stays published.
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone

KEYS = ["geram18", "price_dollar_rl", "price_eur", "mesghal", "ons"]
URLS = ["https://call2.tgju.org/ajax.json", "https://call1.tgju.org/ajax.json"]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://www.tgju.org/",
}
# Loose sanity ranges to reject garbage/zero responses
RANGES = {
    "geram18": (1e7, 1e10),
    "price_dollar_rl": (1e5, 1e8),
    "price_eur": (1e5, 1e8),
    "mesghal": (1e8, 1e11),
    "ons": (100, 20000),
}


def fetch():
    last_err = None
    for url in URLS:
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))["current"]
        except Exception as e:  # noqa: BLE001
            last_err = e
    raise RuntimeError(f"all sources failed: {last_err}")


def main():
    current = fetch()
    items = {}
    for key in KEYS:
        raw = current.get(key)
        if not raw:
            print(f"missing key: {key}", file=sys.stderr)
            return 1
        try:
            p = float(str(raw["p"]).replace(",", ""))
            dp = float(raw["dp"])
        except (KeyError, TypeError, ValueError):
            print(f"bad numbers for {key}: {raw}", file=sys.stderr)
            return 1
        lo, hi = RANGES[key]
        if not (lo <= p <= hi):
            print(f"out of range {key}: {p}", file=sys.stderr)
            return 1
        items[key] = {"p": p, "dp": dp, "d": str(raw.get("d", "")), "ts": str(raw.get("ts", ""))}
    out = {
        "items": items,
        "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    with open("rates.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("rates.json updated:", {k: v["p"] for k, v in items.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
