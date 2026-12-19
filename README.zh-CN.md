<div align="center">

# 补货监控模板

**盯一个公开页面，只留你要的档位和地区，补货时 Telegram 推一条。**

不用服务器。本地 Python 零依赖，或 Cloudflare Workers Cron + D1 免费额度。

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Cloudflare Workers](https://img.shields.io/badge/Cloudflare-Workers-F38020?logo=cloudflare&logoColor=white)](https://workers.cloudflare.com/)
[![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Telegram](https://img.shields.io/badge/Telegram-push-26A5E4?logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)

[English](README.md) · [简体中文](README.zh-CN.md)

</div>

---

真实通知演示频道（BuyVM 低价档）：[t.me/ecoikrestock](https://t.me/ecoikrestock)。

易科 Ecoik 其他东西：[主站 ecoik.com](https://ecoik.com) · [到手计算器与拆解归档](https://tools.ecoik.com)

## 做什么

- 每 5 分钟查一个公开数据源。
- 示例解析器：BuyVM 公开库存脚本 `plans.js`，只报 ≤$7/月档（512/1024/2048）在四个机房补货，高配和 Slab 变化不报。
- 指纹去重：一次补货报一条，售罄后清指纹，下次补货再报。
- 只在新补货时推 Telegram，缺货不刷屏。
- 被 HTTP 拦截（403/429）或连续失败 3 次自动停，不硬刷。

## 本地跑（Python，零依赖）

```bash
cp config.example.json config.json   # 改机房/档位/频道
export TELEGRAM_BOT_TOKEN=...        # 你的 bot，频道管理员
python3 monitor.py config.json
python3 tests/fixture_test.py        # 离线 fixture 测试
```

## 部署 Cloudflare Workers（免费额度）

`worker/worker.js` 是同一套监控的 Cron Worker 版，状态存 D1，机器关机也照跑。

```bash
cd worker
cp wrangler.toml.example wrangler.toml
wrangler d1 create restock-monitor   # 把 id 填进 wrangler.toml
wrangler secret put TELEGRAM_BOT_TOKEN
wrangler deploy
```

Cron 每 5 分钟触发，Worker 地址能看最近检查和补货记录。

## 换别的站

写一个解析器，返回 `{"plan", "price", "location", "available", "url"}` 形状的条目，config 指向你的数据源。过滤宁严勿松，噪音多了监控就被静音了。

## 和 changedetection.io 的区别

[changedetection.io](https://github.com/dgtlmoon/changedetection.io) 是成熟的通用网页监控：多网址、可视化选择器、价格/补货检测、通知渠道多。自托管免费，官方托管版标价 8.99 美元/月。要盯很多页面、想要现成面板，用它。

这个模板故意做窄。为单个站点写解析器，把公开数据变成结构化条目，按档位、地区、价格过滤，只在新补货时报一条——页面无关改动、高配变化、重复出现都不出声，不变成通知噪音。部署走 Cloudflare Workers 免费额度（Cron + D1），不用养一台服务器。代价是每个新站都要写自己的解析器，站点改版后要改解析器才恢复。

## 已知边界

- 只盯公开页面。不登录、不用 cookie、不解验证码、不自动下单。登录后才看得到库存的站，这套用不了。
- 5 分钟一查，不是秒级。站点没拦你不等于许可，被封就停。
- 站点改版解析会失效，这是常态，解析器就一个小文件，改它。

## 开源边界

引擎、BuyVM 示例解析器、过滤、去重、Telegram 推送在此 MIT 开源。为某个客户的指定站点写的解析器不开源，归客户。

## 常见问题

**收费吗？**
模板 MIT 开源。跑在 Cloudflare Workers + D1 上，一个站每 5 分钟查一次，免费额度够用；跑 Python 版就是你那台机器的成本。

**哪些站能用？**
不用登录就能看到库存的公开页面或公开数据文件。登录后才看得到的库存、验证码、自动下单，都不在范围内。

**提醒多快？**
每 5 分钟查一次，补货后约 5 分钟内推到，不是秒级。站点拦截（403/429）或连续失败 3 次，监控自动停，不硬刷。

**能帮我写别的站的解析器吗？**
照上面「换别的站」自己写，或发邮件到 <hello@ecoik.com> 问。为你的站写的解析器归你，不在这个仓开源。

## 反馈

Bug 和功能建议走 [GitHub Issues](https://github.com/ecoik/restock-monitor-template/issues)。
其他问题发 <hello@ecoik.com>，工作日 48 小时内回复。

## 协议

[MIT](LICENSE)。易科 Ecoik — https://ecoik.com
