#!/usr/bin/env python3
"""Fixture test: out of stock -> 0 alerts, restock -> 1, dedupe, filter.

Run: python3 tests/fixture_test.py
Uses tests/plans.fixture.js, a snapshot of the public BuyVM inventory
script taken 2026-12-19 when every low tier was out of stock.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from monitor import check
from parsers.buyvm import parse

HERE = os.path.dirname(os.path.abspath(__file__))
config = json.load(open(os.path.join(HERE, "..", "config.example.json")))
base = open(os.path.join(HERE, "plans.fixture.js")).read()

items = parse(base, config)
seen = set()
assert check(items, seen) == [], "all low tiers out, expect 0 alerts"
assert all(i["plan"] in config["plans"] for i in items), "high tiers leaked"

restocked = [dict(i) for i in items]
for i in restocked:
    if i["plan"] == "1024" and i["location"] == "Las Vegas":
        i["available"] = True
alerts = check(restocked, seen)
assert len(alerts) == 1 and alerts[0]["plan"] == "1024", alerts
assert check(restocked, seen) == [], "dedupe failed"
assert check(items, seen) == [], "sellout must clear fingerprint silently"
assert len(check(restocked, seen)) == 1, "next restock must alert again"

print("fixture OK: 0 when out, 1 on restock, dedupe OK, high tiers filtered")
