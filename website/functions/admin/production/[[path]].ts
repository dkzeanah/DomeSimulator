import { loadUser, requireOwner } from '../../_lib/auth';
import { type Ctx, type Env, HttpError } from '../../_lib/http';

// Service binding only: the compute origin is never a browser-visible public URL.
export const onRequest: PagesFunction<Env> = async context => {
  const url = new URL(context.request.url);
  const ctx: Ctx = { request: context.request, env: context.env, url, params: {}, user: null, setCookies: [] };
  try {
    ctx.user = await loadUser(ctx); const owner = requireOwner(ctx);
    if (!context.env.PRODUCTION_STUDIO) return new Response(`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Cloud studio · Zeanah Lab</title><body style="background:#101820;color:#e9eee9;font:18px system-ui;max-width:650px;margin:10vh auto;padding:24px"><p>Owner workspace</p><h1>Cloud studio awaiting activation</h1><p>The cloud studio is being prepared. Paid compute has not been enabled.</p><p>You can continue using the local versions without cloud-compute charges.</p><a style="color:#acdbaa" href="/admin/tools">Open tools and local launch instructions</a></body></html>`, { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });
    if (!['GET','HEAD'].includes(context.request.method) && context.request.headers.get('Origin') !== url.origin) throw new HttpError(403, 'Requests must come from this site.');
    const headers = new Headers(context.request.headers);
    if (!context.env.PRODUCTION_STUDIO_KEY) return new Response('Cloud studio service is not configured.', {status:503});
    for (const key of ['cookie','authorization','x-studio-owner','x-studio-service-key']) headers.delete(key);
    headers.set('X-Studio-Owner', String(owner.id));
    headers.set('X-Studio-Service-Key', context.env.PRODUCTION_STUDIO_KEY);
    const response = await context.env.PRODUCTION_STUDIO.fetch(new Request(context.request, { headers }));
    const result = new Response(response.body, response);
    result.headers.set('Cache-Control','private, no-store');
    result.headers.set('X-Robots-Tag','noindex, nofollow');
    return result;
  } catch (error) {
    if (error instanceof HttpError && error.status === 401) return Response.redirect(new URL('/account', url).toString(),302);
    const status = error instanceof HttpError ? error.status : 503;
    return new Response(status === 503 ? 'The cloud studio is temporarily unavailable.' : 'Owner access required.', {status,headers:{'Cache-Control':'no-store'}});
  }
};
