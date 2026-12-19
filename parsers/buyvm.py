"""BuyVM example parser.

Reads the public, unauthenticated inventory script plans.js and returns
normalized items. Only the plans/regions in config are kept, so high-tier
or Slab changes never alert. This is the example parser shipped with the
template; parsers written for a specific customer's site are not open
sourced.
"""
import json


def parse(text, config):
    start = text.find("{", text.find("BEGINING"))
    if start < 0:
        raise ValueError("plans object not found; page structure changed")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    items = []
    for plan, price in config["plans"].items():
        for entry in obj.get("slice", {}).get(plan, []):
            if entry["location"] in config["regions"]:
                items.append({
                    "plan": plan,
                    "price": price,
                    "location": entry["location"],
                    "available": entry["disabled"] == "false",
                    "url": entry["url"],
                })
    return items
