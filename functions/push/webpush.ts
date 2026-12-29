// 웹 푸시 암호화(RFC 8291, aes128gcm)와 서명(VAPID, RFC 8292). 라이브러리 없이 WebCrypto만 쓴다.
const te = new TextEncoder()
export const b64 = (b: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(b as ArrayBuffer))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
export const un64 = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0))
const cat = (...l: Uint8Array[]) => { const o = new Uint8Array(l.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of l) { o.set(x, i); i += x.length } return o }
const hkdf = async (salt: Uint8Array, key: Uint8Array, info: Uint8Array, n: number) =>
  new Uint8Array(await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, await crypto.subtle.importKey('raw', key, 'HKDF', false, ['deriveBits']), n * 8))

export async function newKey() {
  const k = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify'])
  return { pub: b64(await crypto.subtle.exportKey('raw', k.publicKey)), priv: await crypto.subtle.exportKey('jwk', k.privateKey) }
}

export async function seal(text: string, p256dh: string, auth: string) {
  const ua = un64(p256dh), salt = crypto.getRandomValues(new Uint8Array(16)), P = { name: 'ECDH', namedCurve: 'P-256' }
  const me = await crypto.subtle.generateKey(P, true, ['deriveBits']) as CryptoKeyPair, as = new Uint8Array(await crypto.subtle.exportKey('raw', me.publicKey))
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: await crypto.subtle.importKey('raw', ua, P, false, []) }, me.privateKey, 256))
  const ikm = await hkdf(un64(auth), shared, cat(te.encode('WebPush: info\0'), ua, as), 32)
  const cek = await hkdf(salt, ikm, te.encode('Content-Encoding: aes128gcm\0'), 16), iv = await hkdf(salt, ikm, te.encode('Content-Encoding: nonce\0'), 12)
  const body = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['encrypt']), cat(te.encode(text), new Uint8Array([2])))
  return cat(salt, new Uint8Array([0, 0, 16, 0, as.length]), as, new Uint8Array(body))
}

export async function vapid(endpoint: string, pub: string, priv: JsonWebKey, sub: string) {
  const j = (o: unknown) => b64(te.encode(JSON.stringify(o)))
  const head = j({ typ: 'JWT', alg: 'ES256' }) + '.' + j({ aud: new URL(endpoint).origin, exp: Math.floor(Date.now() / 1000) + 43200, sub })
  const key = await crypto.subtle.importKey('jwk', priv, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign'])
  return `vapid t=${head}.${b64(await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, te.encode(head)))}, k=${pub}`
}
