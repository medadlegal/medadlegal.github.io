/**
 * medad-publish — Cloudflare Worker that makes a dashboard publish reach the
 * live site in seconds instead of waiting for the GitHub Actions schedule.
 *
 * What it does: the admin dashboard calls this Worker right after an article is
 * saved and published. The Worker verifies the caller's Supabase session, then
 * commits one tiny file (`_auto/publish-trigger.txt`). That push triggers the
 * `publish-articles` workflow, which builds the page.
 *
 * Security:
 *   - No secret ever reaches the site: the GitHub token lives only as the
 *     Worker secret GH_TOKEN.
 *   - Requests need a valid Supabase access token (short lived) belonging to the
 *     admin account; everyone else gets 403.
 *   - Only the site origin is allowed by CORS.
 *   - The Worker can only do one thing: bump that one file. It cannot read or
 *     change anything else in the repo.
 *   - If this Worker is down the site still publishes on the normal schedule.
 *
 * Secrets/vars:
 *   GH_TOKEN      (secret)  GitHub token with contents:write on the site repo
 *   ADMIN_EMAIL   (var)     the admin account email
 *   SUPABASE_URL  (var)     https://xwkyiuuxccdrnipveoto.supabase.co
 *   SUPABASE_ANON (var)     the public anon key (already public in the site)
 */

const SITE_ORIGIN = "https://medadlegal.github.io";
const REPO = "medadlegal/medadlegal.github.io";
const TRIGGER_PATH = "_auto/publish-trigger.txt";
const MIN_GAP_MS = 8000;

function corsHeaders(origin) {
  const ok = origin === SITE_ORIGIN;
  return {
    "Access-Control-Allow-Origin": ok ? origin : SITE_ORIGIN,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Access-Control-Max-Age": "600",
    Vary: "Origin",
  };
}

function json(body, status, origin) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: Object.assign({ "Content-Type": "application/json; charset=utf-8" }, corsHeaders(origin || "")),
  });
}

async function isAdmin(env, token) {
  const base = { apikey: env.SUPABASE_ANON, Authorization: "Bearer " + token };

  const u = await fetch(env.SUPABASE_URL + "/auth/v1/user", { headers: base });
  if (!u.ok) return { ok: false, why: "bad_token", status: u.status };
  const user = await u.json();
  const email = ((user && user.email) || "").toLowerCase();
  if (email && env.ADMIN_EMAIL && email === String(env.ADMIN_EMAIL).toLowerCase()) {
    return { ok: true, email: email };
  }
  // fall back to the database's own definition of admin
  const r = await fetch(env.SUPABASE_URL + "/rest/v1/rpc/is_admin", {
    method: "POST",
    headers: Object.assign({ "Content-Type": "application/json" }, base),
    body: "{}",
  });
  if (r.ok) {
    const v = await r.json().catch(() => null);
    if (v === true) return { ok: true, email: email };
  }
  return { ok: false, why: "not_admin", status: 403, email: email };
}

async function bumpTrigger(env) {
  const gh = (path, init) =>
    fetch("https://api.github.com" + path, Object.assign({}, init, {
      headers: Object.assign({
        Authorization: "Bearer " + env.GH_TOKEN,
        "User-Agent": "medad-publish-worker",
        Accept: "application/vnd.github+json",
      }, (init && init.headers) || {}),
    }));

  const path = "/repos/" + REPO + "/contents/" + TRIGGER_PATH;
  const cur = await gh(path + "?ref=main");
  let sha = null;
  if (cur.ok) {
    const j = await cur.json();
    sha = j.sha;
  } else if (cur.status !== 404) {
    return { ok: false, why: "gh_read", status: cur.status };
  }

  const body = {
    message: "publish: trigger from the dashboard",
    content: btoa(new Date().toISOString() + " dashboard publish\n"),
    branch: "main",
  };
  if (sha) body.sha = sha;

  const put = await gh(path, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!put.ok) {
    const t = await put.text();
    return { ok: false, why: "gh_write", status: put.status, detail: t.slice(0, 200) };
  }
  const out = await put.json();
  return { ok: true, commit: out && out.commit ? out.commit.sha : null };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get("Origin") || "";

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }
    if (request.method === "GET") {
      return json({ ok: true, service: "medad-publish" }, 200, origin);
    }
    if (request.method !== "POST") return json({ ok: false, error: "method" }, 405, origin);
    if (origin && origin !== SITE_ORIGIN) return json({ ok: false, error: "origin" }, 403, origin);

    const auth = request.headers.get("Authorization") || "";
    const token = auth.replace(/^Bearer\s+/i, "").trim();
    if (!token) return json({ ok: false, error: "no_token" }, 401, origin);

    const who = await isAdmin(env, token);
    if (!who.ok) {
      return json({ ok: false, error: who.why, status: who.status }, who.status === 403 ? 403 : 401, origin);
    }

    const now = Date.now();
    if (globalThis.__medadLast && now - globalThis.__medadLast < MIN_GAP_MS) {
      return json({ ok: true, throttled: true }, 200, origin);
    }
    globalThis.__medadLast = now;

    const res = await bumpTrigger(env);
    if (!res.ok) return json(res, 502, origin);
    return json({ ok: true, commit: res.commit, at: new Date().toISOString() }, 200, origin);
  },
};
