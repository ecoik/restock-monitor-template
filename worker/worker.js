// Cloudflare Worker version: Cron every 5 minutes, D1 state/dedupe,
// Telegram push on new restock only. Public pages only; stops on HTTP
// block or 3 consecutive failures instead of hammering the site.
//
// Secrets (wrangler secret put): TELEGRAM_BOT_TOKEN
// Vars: TELEGRAM_CHAT_ID (e.g. "@your_channel")
const SRC = "https://buyvm.net/assets/js/plans.js";
const PLANS = { "512": "$24/yr", "1024": "$3.50/mo", "2048": "$7/mo" }; // <= $7/mo
const REGIONS = ["Las Vegas", "New York", "Miami", "Luxembourg"];

function parse(text) {
  const start = text.indexOf("{", text.indexOf("BEGINING"));
  let depth = 0, end = -1, inStr = false, esc = false;
  for (let i = start; i < text.length; i++) {
    const c = text[i];
    if (inStr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') inStr = false; }
    else if (c === '"') inStr = true;
    else if (c === "{") depth++;
    else if (c === "}") { depth--; if (depth === 0) { end = i; break; } }
  }
  const obj = JSON.parse(text.slice(start, end + 1));
  const items = [];
  for (const [plan, price] of Object.entries(PLANS))
    for (const e of (obj.slice?.[plan] || []))
      if (REGIONS.includes(e.location))
        items.push({ plan, price, location: e.location, available: e.disabled === "false", url: e.url });
  return items;
}

async function ensure(db) {
  await db.batch([
    db.prepare("CREATE TABLE IF NOT EXISTS state(k TEXT PRIMARY KEY, v TEXT)"),
    db.prepare("CREATE TABLE IF NOT EXISTS checks(ts TEXT, ok INTEGER, detail TEXT)"),
    db.prepare("CREATE TABLE IF NOT EXISTS alerts(ts TEXT, plan TEXT, price TEXT, location TEXT, url TEXT)"),
  ]);
}
async function getState(db, k, d) {
  const r = await db.prepare("SELECT v FROM state WHERE k=?").bind(k).first();
  return r ? JSON.parse(r.v) : d;
}
async function setState(db, k, v) {
  await db.prepare("INSERT INTO state(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v")
    .bind(k, JSON.stringify(v)).run();
}

async function notify(env, item) {
  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      chat_id: env.TELEGRAM_CHAT_ID,
      text: `Restock: Slice ${item.plan} ${item.price} ${item.location}\n${item.url}`,
    }),
  });
  const j = await r.json().catch(() => ({}));
  return { ok: !!j.ok, status: r.status };
}

async function run(env) {
  const db = env.DB;
  await ensure(db);
  const ts = new Date().toISOString();
  if (await getState(db, "stopped", false)) return { stopped: true };
  try {
    const r = await fetch(SRC, { headers: { "User-Agent": "Mozilla/5.0 (restock monitor, 5min)" } });
    if (!r.ok) {
      await setState(db, "stopped", true);
      await db.prepare("INSERT INTO checks VALUES(?,?,?)").bind(ts, 0, `HTTP ${r.status} - stopping`).run();
      return { stopped: true, http: r.status };
    }
    const items = parse(await r.text());
    await setState(db, "fails", 0);
    const seen = new Set(await getState(db, "seen", []));
    const avail = items.filter(i => i.available);
    const availFp = new Set(avail.map(i => `${i.plan}|${i.location}|in`));
    for (const fp of [...seen]) if (!availFp.has(fp)) seen.delete(fp);
    const alerts = [];
    for (const it of avail) {
      const fp = `${it.plan}|${it.location}|in`;
      if (seen.has(fp)) continue;
      // Push first; mark seen only after Telegram accepts, so a failed
      // push retries next Cron instead of being deduped away.
      const p = await notify(env, it);
      if (p.ok) {
        seen.add(fp); alerts.push(it);
        await db.prepare("INSERT INTO alerts VALUES(?,?,?,?,?)").bind(ts, it.plan, it.price, it.location, it.url).run();
      } else {
        await db.prepare("INSERT INTO checks VALUES(?,?,?)")
          .bind(ts, 0, `push failed ${it.plan}@${it.location} status=${p.status}, will retry`).run();
      }
    }
    await setState(db, "seen", [...seen]);
    const detail = `check ok available=${avail.map(i => i.plan + "@" + i.location).join(",") || "none"} alerts=${alerts.length}`;
    await db.prepare("INSERT INTO checks VALUES(?,?,?)").bind(ts, 1, detail).run();
    return { ok: true, detail, alerts };
  } catch (e) {
    const fails = (await getState(db, "fails", 0)) + 1;
    await setState(db, "fails", fails);
    if (fails >= 3) await setState(db, "stopped", true);
    await db.prepare("INSERT INTO checks VALUES(?,?,?)").bind(ts, 0, `error ${e.message} fails=${fails}`).run();
    return { ok: false, fails };
  }
}

export default {
  async scheduled(event, env, ctx) { ctx.waitUntil(run(env)); },
  async fetch(req, env) {
    await ensure(env.DB);
    const checks = await env.DB.prepare("SELECT * FROM checks ORDER BY rowid DESC LIMIT 20").all();
    const alerts = await env.DB.prepare("SELECT * FROM alerts ORDER BY rowid DESC LIMIT 20").all();
    return Response.json({ checks: checks.results, alerts: alerts.results });
  },
};
