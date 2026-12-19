# Restock Monitor Template

Single-site restock and price-change monitor: fetch a public page, parse it,
filter to the plans/regions you care about, dedupe, and push new restocks to
Telegram. Generic page-change tools alert on every edit; this alerts only
when the specific item you want comes back.

Live demo channel (BuyVM low tiers, real notifications):
https://t.me/ecoikrestock
More from Ecoik: https://ecoik.com

[中文说明](README.zh-CN.md)

## What it does

- Checks one public source every 5 minutes.
- Example parser: BuyVM's public inventory script `plans.js`, filtered to
  slices at or under $7/mo (512 / 1024 / 2048) in four regions. High-tier
  and Slab changes never alert.
- Fingerprint dedupe: one alert per restock. When the item sells out the
  fingerprint clears, so the next restock alerts again.
- Telegram push only on new restock. Out of stock stays silent.
- Stops on HTTP block (403/429) or 3 consecutive failures instead of
  hammering the site.

## How this differs from changedetection.io

[changedetection.io](https://github.com/dgtlmoon/changedetection.io) is a
mature, general-purpose page monitor: many URLs, visual selectors,
price/restock detection and many notification channels. Self-hosting is
free; its hosted plan is listed at $8.99/month. If you need to watch many
pages or want a ready-made dashboard, use it.

This template is narrower on purpose. A custom parser turns one site's
public data into structured items, filters by plan, region and price, and
alerts only on a new restock — unrelated page edits, high-tier changes
and repeat sightings stay silent instead of becoming notification noise.
It deploys on the Cloudflare Workers free tier (Cron + D1), so there is
no server to keep running. The trade-off: each new site needs its own
parser, and a site redesign can break it until that parser is updated.

## Boundaries

- Public pages only. No login, no cookies, no captcha solving, no
  auto-checkout. If stock is only visible after login, this template does
  not apply.
- 5-minute checks, not seconds. No permission is implied by a site not
  blocking you; if it blocks, the monitor stops.
- Site redesigns break parsers. That is expected; the parser is one small
  file you update.

## Open source boundary

The engine, the BuyVM example parser, filtering, dedupe and Telegram push
are MIT open source here. Parsers written for a specific customer's site
are not open sourced; they belong to that customer.

## Run locally (Python, no dependencies)

```bash
cp config.example.json config.json   # edit regions/plans/chat
export TELEGRAM_BOT_TOKEN=...        # your bot, admin of your channel
python3 monitor.py config.json
python3 tests/fixture_test.py        # offline fixture test
```

## Deploy on Cloudflare Workers (free tier)

`worker/worker.js` is the same monitor as a Cron Worker with D1 state, so
it survives your machine being off.

```bash
cd worker
cp wrangler.toml.example wrangler.toml
wrangler d1 create restock-monitor   # put the id into wrangler.toml
wrangler secret put TELEGRAM_BOT_TOKEN
wrangler deploy
```

Cron runs every 5 minutes; the Worker URL shows recent checks and alerts.

## Adapting to another site

Write a parser that returns items shaped like
`{"plan", "price", "location", "available", "url"}` and point the config
at your source. Keep the filter strict: alerting on noise is how monitors
get muted.

MIT licensed. Built by Ecoik — https://ecoik.com
