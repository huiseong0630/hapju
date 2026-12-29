// 밀린 알림을 꺼내 보낸다. DB가 1분마다 깨운다. 밖에서 불러도 때가 된 걸 보낼 뿐이라 해가 없다.
import { newKey, seal, vapid } from './webpush.ts'
const URL_ = Deno.env.get('SUPABASE_URL')!, KEY = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
const rpc = async (f: string, b: unknown = {}) => {
  const r = await fetch(`${URL_}/rest/v1/rpc/${f}`, { method: 'POST', headers: { apikey: KEY, Authorization: 'Bearer ' + KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(b) })
  if (!r.ok) throw new Error(`${f} ${r.status}`)
  const t = await r.text()
  return t ? JSON.parse(t) : null
}

Deno.serve(async (req) => {
  if (req.method !== 'POST') return new Response(null, { status: 405 })
  try {
    let key = await rpc('hj_push_key', { p_pub: null, p_priv: null })
    if (!key) { const k = await newKey(); key = await rpc('hj_push_key', { p_pub: k.pub, p_priv: k.priv }) }
    const list = await rpc('hj_push_claim'), gone: string[] = []
    let ok = 0, bad = 0
    const one = async (p: { id: string; endpoint: string; p256dh: string; auth: string; msg: unknown }) => {
      try {
        const r = await fetch(p.endpoint, {
          method: 'POST', redirect: 'manual', signal: AbortSignal.timeout(8000), body: await seal(JSON.stringify(p.msg), p.p256dh, p.auth),
          headers: { Authorization: await vapid(p.endpoint, key.pub, key.priv, 'https://hapjuwhen.web.app'), 'Content-Encoding': 'aes128gcm', 'Content-Type': 'application/octet-stream', TTL: '43200', Urgency: 'high' },
        })
        await r.body?.cancel()
        if (r.status === 404 || r.status === 410) gone.push(p.id)
        if (r.ok) ok++
        else { bad++; console.log('push', new URL(p.endpoint).host, r.status) }
      } catch (e) { bad++; console.log('push', (e as Error).name) }
    }
    for (let i = 0; i < list.length; i += 20) await Promise.all(list.slice(i, i + 20).map(one))
    if (gone.length) await rpc('hj_push_drop', { p_ids: [...new Set(gone)] })
    return Response.json({ ok, bad })
  } catch (e) { console.log(String(e)); return Response.json({ err: 1 }, { status: 500 }) }
})
