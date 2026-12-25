/* Web Push (RFC 8291 aes128gcm) + VAPID (RFC 8292) on plain WebCrypto.
   No dependencies: works in a Cloudflare Worker and in Node 18+. */

const te = new TextEncoder();

export function b64u(buf) {
  const b = new Uint8Array(buf);
  let s = "";
  for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
export function unb64u(str) {
  const pad = str.replace(/-/g, "+").replace(/_/g, "/");
  const s = pad + "=".repeat((4 - (pad.length % 4)) % 4);
  const raw = atob(s);
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}
function concat(...parts) {
  const len = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(len);
  let at = 0;
  for (const p of parts) { out.set(p, at); at += p.length; }
  return out;
}

async function hkdf(salt, ikm, info, len) {
  const key = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits(
    { name: "HKDF", hash: "SHA-256", salt, info }, key, len * 8);
  return new Uint8Array(bits);
}

/* VAPID private key as JWK {kty:'EC',crv:'P-256',x,y,d} */
export async function vapidHeader(endpoint, jwk, subject, nowSec) {
  const aud = new URL(endpoint).origin;
  const exp = (nowSec || Math.floor(Date.now() / 1000)) + 12 * 3600;
  const header = b64u(te.encode(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const payload = b64u(te.encode(JSON.stringify({ aud, exp, sub: subject })));
  const signingInput = header + "." + payload;
  const key = await crypto.subtle.importKey(
    "jwk", { kty: "EC", crv: "P-256", x: jwk.x, y: jwk.y, d: jwk.d },
    { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign(
    { name: "ECDSA", hash: "SHA-256" }, key, te.encode(signingInput));
  const jwt = signingInput + "." + b64u(sig);
  const pub = concat(new Uint8Array([4]), unb64u(jwk.x), unb64u(jwk.y));
  return "vapid t=" + jwt + ", k=" + b64u(pub);
}

/* Encrypt one push payload for a subscription. */
export async function encryptPayload(payloadObj, p256dhB64, authB64) {
  const uaPublic = unb64u(p256dhB64);
  const authSecret = unb64u(authB64);
  if (uaPublic.length !== 65) throw new Error("bad p256dh");
  if (authSecret.length !== 16) throw new Error("bad auth");

  const asKeys = await crypto.subtle.generateKey(
    { name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const asPublic = new Uint8Array(await crypto.subtle.exportKey("raw", asKeys.publicKey));

  const uaKey = await crypto.subtle.importKey(
    "raw", uaPublic, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const ecdhSecret = new Uint8Array(await crypto.subtle.deriveBits(
    { name: "ECDH", public: uaKey }, asKeys.privateKey, 256));

  const keyInfo = concat(te.encode("WebPush: info\0"), uaPublic, asPublic);
  const ikm = await hkdf(authSecret, ecdhSecret, keyInfo, 32);

  const salt = crypto.getRandomValues(new Uint8Array(16));
  // RFC 8188: PRK = HKDF-Extract(salt, IKM), then Expand with the per-use info.
  // One hkdf() call does exactly extract+expand with that info.
  const cek = await hkdf(salt, ikm, te.encode("Content-Encoding: aes128gcm\0"), 16);
  const nonce = await hkdf(salt, ikm, te.encode("Content-Encoding: nonce\0"), 12);

  const plaintext = concat(te.encode(JSON.stringify(payloadObj)), new Uint8Array([2]));
  const cekKey = await crypto.subtle.importKey("raw", cek, "AES-GCM", false, ["encrypt"]);
  const ct = new Uint8Array(await crypto.subtle.encrypt(
    { name: "AES-GCM", iv: nonce, tagLength: 128 }, cekKey, plaintext));

  const rs = new Uint8Array([0, 0, 16, 0]); // 4096
  const idlen = new Uint8Array([asPublic.length]);
  const body = concat(salt, rs, idlen, asPublic, ct);
  return body;
}

export async function sendPush(sub, payload, vapid, subject) {
  const body = await encryptPayload(payload, sub.p256dh, sub.auth);
  const auth = await vapidHeader(sub.endpoint, vapid, subject);
  const res = await fetch(sub.endpoint, {
    method: "POST",
    headers: {
      Authorization: auth,
      "Content-Encoding": "aes128gcm",
      "Content-Type": "application/octet-stream",
      TTL: "86400",
      Urgency: "high"
    },
    body
  });
  return { status: res.status, ok: res.ok, text: res.ok ? "" : (await res.text()).slice(0, 200) };
}
