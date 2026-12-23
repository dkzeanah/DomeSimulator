import { loadUser, requireOwner } from '../_lib/auth';
import { type Ctx, type Env, HttpError } from '../_lib/http';

export const onRequest: PagesFunction<Env> = async context => {
  const url = new URL(context.request.url);
  if (!/^\/admin\/(apps|inbox|books|list|production)(\/|$)/.test(url.pathname)) return context.next();
  const ctx: Ctx = { request: context.request, env: context.env, url, params: {}, user: null, setCookies: [] };
  try {
    ctx.user = await loadUser(ctx); requireOwner(ctx);
    const response = await context.next();
    const guarded = new Response(response.body, response);
    guarded.headers.set('Cache-Control', 'private, no-store');
    guarded.headers.set('X-Robots-Tag', 'noindex, nofollow');
    return guarded;
  } catch (e) {
    if (e instanceof HttpError && e.status === 401) return Response.redirect(new URL('/account', url).toString(), 302);
    return new Response('Owner access required.', { status: 403, headers: { 'Cache-Control': 'no-store' } });
  }
};
