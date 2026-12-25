/**
 * medad-push — Cloudflare Worker that sends the "new booking" Web Push to the
 * admin app (/admin/). Free, no third-party push service.
 *
 * Flow:
 *   bookings INSERT  ->  Postgres trigger (pg_net)  ->  POST /send  ->  this Worker
 *   -> reads push_subscriptions from Supabase -> encrypts (aes128gcm, VAPID)
 *   -> posts to the browser's push endpoint (FCM / Mozilla / Apple)
 *
 * Secrets/vars:
 *   PUSH_KEY          (secret) shared key the database trigger sends
 *   VAPID_PRIVATE_JWK (secret) VAPID private key, JWK JSON
 *   VAPID_SUBJECT     (var)    mailto:… for the VAPID claims
 *   SB_URL            (var)    https://<ref>.supabase.co
 *   SB_SERVICE_KEY    (secret) service role key (server side only)
 *
 * It never returns subscription secrets and never touches the site's content.
 */
import { sendPush } from "./pushlib.js";

const AR_D = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"];
const AR_M = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"];

function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

function arDate(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || ""));
  if (!m) return String(s || "");
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12));
  return AR_D[d.getUTCDay()] + " " + d.getUTCDate() + " " + AR_M[d.getUTCMonth()];
}
function label(t) {
  const h = parseInt(String(t || ""), 10);
  if (!isFinite(h)) return String(t || "");
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return h12 + ":00 " + (h >= 12 ? "م" : "ص");
}

function bookingMessage(b) {
  const lines = [];
  const who = [b.name, b.service].filter(Boolean).join(" — ");
  lines.push(who || "طلب حجز جديد");
  const when = [arDate(b.day), label(b.slot)].filter(Boolean).join(" · ");
  if (when) lines.push(when);
  if (b.phone) lines.push(b.phone);
  return {
    title: "حجز جديد على مِداد",
    body: lines.join("\n"),
    url: "/admin/#/admin",
    tag: "medad-booking",
  };
}

async function sb(env, path, init) {
  const r = await fetch(env.SB_URL + path, Object.assign({}, init, {
    headers: Object.assign({
      apikey: env.SB_SERVICE_KEY,
      Authorization: "Bearer " + env.SB_SERVICE_KEY,
      "Content-Type": "application/json",
    }, (init && init.headers) || {}),
  }));
  const text = await r.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch (e) { data = null; }
  return { ok: r.ok, status: r.status, data, text: text.slice(0, 300) };
}

async function subscriptions(env) {
  const r = await sb(env, "/rest/v1/push_subscriptions?select=id,endpoint,p256dh,auth&limit=50");
  if (!r.ok) throw new Error("subs " + r.status + " " + r.text);
  return Array.isArray(r.data) ? r.data : [];
}

async function mark(env, id, patch) {
  try {
    await sb(env, "/rest/v1/push_subscriptions?id=eq." + encodeURIComponent(id), {
      method: "PATCH",
      headers: { Prefer: "return=minimal" },
      body: JSON.stringify(patch),
    });
  } catch (e) {}
}
async function drop(env, id) {
  try {
    await sb(env, "/rest/v1/push_subscriptions?id=eq." + encodeURIComponent(id), { method: "DELETE" });
  } catch (e) {}
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "GET") {
      return json({ ok: true, service: "medad-push", hint: "POST /send" });
    }
    if (request.method !== "POST") return json({ ok: false, error: "method" }, 405);

    const key = request.headers.get("x-medad-key") || "";
    if (!env.PUSH_KEY || key !== env.PUSH_KEY) return json({ ok: false, error: "auth" }, 401);

    let payload = null;
    try { payload = await request.json(); } catch (e) { payload = null; }

    let message;
    if (payload && payload.kind === "booking") message = bookingMessage(payload);
    else if (payload && payload.title) message = {
      title: String(payload.title).slice(0, 80),
      body: String(payload.body || "").slice(0, 300),
      url: payload.url || "/admin/#/admin",
      tag: payload.tag || "medad-booking",
    };
    else message = bookingMessage(payload || {});

    let vapid;
    try { vapid = JSON.parse(env.VAPID_PRIVATE_JWK); } catch (e) { return json({ ok: false, error: "vapid_key" }, 500); }

    let subs;
    try { subs = await subscriptions(env); } catch (e) { return json({ ok: false, error: String(e.message || e) }, 502); }
    if (!subs.length) return json({ ok: true, sent: 0, subs: 0, note: "no subscriptions yet" });

    const results = [];
    for (const s of subs) {
      try {
        const r = await sendPush(s, message, vapid, env.VAPID_SUBJECT);
        if (r.ok) {
          await mark(env, s.id, { last_ok: new Date().toISOString(), last_error: null, fail_count: 0 });
          results.push({ id: s.id, status: r.status, ok: true });
        } else if (r.status === 404 || r.status === 410) {
          await drop(env, s.id);
          results.push({ id: s.id, status: r.status, ok: false, dropped: true });
        } else {
          await mark(env, s.id, { last_error: r.status + " " + r.text, fail_count: 1 });
          results.push({ id: s.id, status: r.status, ok: false, detail: r.text });
        }
      } catch (e) {
        const msg = String((e && e.message) || e).slice(0, 160);
        await mark(env, s.id, { last_error: msg });
        results.push({ id: s.id, ok: false, error: msg });
      }
    }

    const sent = results.filter((r) => r.ok).length;
    return json({ ok: sent > 0, sent, subs: subs.length, results });
  },
};
