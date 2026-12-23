<div align="center">

# Restock Monitor Template

**Watch one public page, filter to the plan and region you want, and get one Telegram alert when it restocks.**

No server. Python locally with zero dependencies, or Cloudflare Workers Cron + D1 on the free tier.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Cloudflare Workers](https://img.shields.io/badge/Cloudflare-Workers-F38020?logo=cloudflare&logoColor=white)](https://workers.cloudflare.com/)
[![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Telegram](https://img.shields.io/badge/Telegram-push-26A5E4?logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)

[English](README.md) · [简体中文](README.zh-CN.md)

</div>

---

Live demo: channel [t.me/ecoikrestock](https://t.me/ecoikrestock) broadcasts every change; bot [@ecoikrestock_bot](https://t.me/ecoikrestock_bot) only pings you for the plans you pick.

More from Ecoik: [ecoik.com](https://ecoik.com) · [payout calculators & teardowns](https://tools.ecoik.com)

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

## Patterns from running it live

Learned by running the demo against real flash restocks (some plans sell
out in under a minute):

- **Broadcast + private subscription, both.** A channel is discovery;
  it has no per-user settings, so heavy nights become spam and people
  mute it. Per-plan private subscriptions (cooldown, quiet hours, budget
  cap) are what actually get seen. Put a "subscribe to this plan" button
  under every channel post, deep-linking to `t.me/<bot>?start=sub_<key>`.
- **One card, everything in it.** Price, spec, network, coupon, how long
  it was out, how many times it restocked today, and your own sell-out
  stats (fastest / average). The reader decides in one glance; buttons
  for order, history, unsubscribe-this-plan, pause-all.
- **Aggregate same-round changes** into one message with per-plan order
  buttons instead of ringing the phone once per plan.
- **Never miss beats a few seconds faster.** Polling harder hits rate
  limits (429) and a backoff window silently eats events. Keep a second
  data source to fail over to, and alert yourself when checks stall.
- **Defaults fast, noise controls opt-in.** New users get instant alerts
  and a one-tap preset; cooldown and anti-flap delay are settings, not
  defaults imposed on everyone.

## Limits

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

## FAQ

**Is it free?**
The template is MIT open source. Running it on Cloudflare Workers + D1 fits the free tier for one site checked every 5 minutes; running the Python version costs whatever machine you run it on.

**Which sites does it work on?**
Public pages or public data files that show stock without login. Login-only stock, captchas, and auto-checkout are out of scope.

**How fast is the alert?**
Checks run every 5 minutes, so an alert lands within about 5 minutes of a restock — not seconds. If a site blocks the checks (403/429) or they fail 3 times in a row, the monitor stops instead of hammering it.

**Can I get a parser for another site?**
Write one following "Adapting to another site" above, or ask at <hello@ecoik.com>. A parser written for your site belongs to you and is not open sourced here.

## Feedback

Bugs and feature requests: [GitHub Issues](https://github.com/ecoik/restock-monitor-template/issues).
Questions: <hello@ecoik.com> (replies within two business days).

## License

[MIT](LICENSE). Built by Ecoik — https://ecoik.com
