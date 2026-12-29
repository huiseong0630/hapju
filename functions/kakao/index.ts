// 카카오가 준 일회용 code를 id_token으로 바꿔 준다. 로그인 자체는 앱이 id_token으로 Supabase에 한다.
const APPS: Record<string, string> = { 'https://hapjuwhen.web.app': '/', 'https://huiseong0630.github.io': '/hapju/' }
const KEY = '540d5486530eb760f0d994c30d406baa' // REST API 키 (로그인 주소에 그대로 보이는 공개 값)
const head = (o: string) => ({ 'Access-Control-Allow-Origin': o, 'Access-Control-Allow-Headers': 'apikey, content-type, authorization', 'Access-Control-Allow-Methods': 'POST', 'Vary': 'Origin', 'Cache-Control': 'no-store' })

Deno.serve(async (req) => {
  const from = req.headers.get('origin') ?? ''
  const app = Object.hasOwn(APPS, from) ? from : Object.keys(APPS)[0]
  const cors = head(app)
  const out = (b: unknown, status = 200) => Response.json(b, { status, headers: cors })
  if (req.method === 'OPTIONS') return new Response(null, { headers: cors })
  if (req.method !== 'POST' || from !== app) return out({ err: 'no' }, 403)
  let code = ''
  try { code = (await req.json()).code } catch { /* 아래에서 거른다 */ }
  if (typeof code !== 'string' || !/^[\w.~-]{10,512}$/.test(code)) return out({ err: 'bad_code' }, 400)
  const secret = Deno.env.get('KAKAO_SECRET')
  if (!secret) return out({ err: 'no_secret' }, 503)
  try {
    const r = await fetch('https://kauth.kakao.com/oauth/token', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=utf-8' },
      body: new URLSearchParams({ grant_type: 'authorization_code', client_id: KEY, redirect_uri: app + APPS[app], code, client_secret: secret.trim() }),
      signal: AbortSignal.timeout(8000),
    })
    const d = await r.json()
    if (!d.id_token) { console.log('kakao', r.status, d.error, d.error_code); return out({ err: String(d.error_code || d.error || 'kakao') }, 400) }
    return out({ id_token: d.id_token })
  } catch { return out({ err: 'kakao_down' }, 502) }
})
