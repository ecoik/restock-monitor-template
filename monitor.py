#!/usr/bin/env python3
"""Single-site restock monitor: fetch -> parse -> filter -> dedupe -> notify.

Boundaries, by design:
- Public pages only. No login, no cookies, no captcha solving, no checkout.
- One check every 5 minutes. On HTTP block (403/429) or 3 consecutive
  failures the monitor stops instead of hammering the site.
- Fingerprints clear when an item sells out, so the next restock alerts
  again; while it stays in stock it alerts once.
"""
import hashlib
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parsers.buyvm import parse

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state.json")
CST = timezone(timedelta(hours=8))


def fingerprint(item):
    raw = f"{item['plan']}|{item['location']}|in"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def check(items, seen):
    """Return new-restock alerts; mutate `seen` to the current in-stock set."""
    alerts = []
    for item in items:
        if item["available"] and fingerprint(item) not in seen:
            alerts.append(item)
    seen.intersection_update({fingerprint(i) for i in items if i["available"]})
    seen.update(fingerprint(a) for a in alerts)
    return alerts


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (restock monitor, 5min)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def notify_telegram(config, item):
    token = os.environ.get(config["telegram"]["bot_token_env"], "")
    if not token:
        print("no bot token set; alert not sent:", item)
        return False
    text = (f"Restock: Slice {item['plan']} {item['price']} "
            f"{item['location']}\n{item['url']}")
    data = json.dumps({"chat_id": config["telegram"]["chat_id"],
                       "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp).get("ok", False)


def log(msg):
    print(f"{datetime.now(CST).isoformat()} {msg}", flush=True)


def main():
    config_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "config.example.json")
    config = json.load(open(config_path))
    seen = set(json.load(open(STATE))) if os.path.exists(STATE) else set()
    fails = 0
    log("monitor start, 5min interval, stop on block")
    while True:
        try:
            items = parse(fetch(config["source_url"]), config)
            fails = 0
            alerts = check(items, seen)
            json.dump(sorted(seen), open(STATE, "w"))
            avail = [f"{i['plan']}@{i['location']}" for i in items if i["available"]]
            log(f"check ok available={avail or 'none'} alerts={len(alerts)}")
            for alert in alerts:
                notify_telegram(config, alert)
        except urllib.error.HTTPError as e:
            log(f"HTTP {e.code} - stopping per boundary")
            break
        except Exception as e:  # noqa: BLE001 - stop after repeated failure
            fails += 1
            log(f"error {e} fails={fails}")
            if fails >= 3:
                log("3 consecutive fails, stopping")
                break
        time.sleep(config.get("interval_seconds", 300))


if __name__ == "__main__":
    main()
