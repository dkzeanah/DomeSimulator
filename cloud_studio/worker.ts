import { DurableObject } from 'cloudflare:workers';

interface Env {
  STUDIO: DurableObjectNamespace<ProductionStudio>;
  CLOUD_ENABLED: string;
  MONTHLY_ACTIVE_MINUTES: string;
  STUDIO_R2_ENDPOINT: string;
  STUDIO_R2_BUCKET: string;
  AWS_ACCESS_KEY_ID: string;
  AWS_SECRET_ACCESS_KEY: string;
  BOOK_BUILDER_TOKEN: string;
  PRODUCTION_STUDIO_KEY: string;
  OWNER_ID: string;
}

async function trusted(request: Request, env: Env) {
  if(!env.PRODUCTION_STUDIO_KEY)return false;
  const hash=(s:string)=>crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));
  return crypto.subtle.timingSafeEqual(await hash(request.headers.get('X-Studio-Service-Key')||''),await hash(env.PRODUCTION_STUDIO_KEY));
}

// Bind privately from Pages. No public route or customer entitlement is enabled.
export default { async scheduled(_controller: ScheduledController, env: Env, ctx: ExecutionContext) {
  if(env.CLOUD_ENABLED !== 'true'||!/^\d+$/.test(env.OWNER_ID||''))return;
  const r=await fetch('https://www.zeanahlab.com/api/book-builder/pending?renderer=cloud',{headers:{Authorization:'Bearer '+env.BOOK_BUILDER_TOKEN,'User-Agent':'ZeanahLab-CloudStudio/1.0'}});
  if(!r.ok)throw new Error('Cannot inspect cloud book queue');
  if(!(await r.json<{pending:boolean}>()).pending)return;
  ctx.waitUntil(env.STUDIO.getByName('owner-'+env.OWNER_ID).fetch(new Request('https://studio/admin/production/api/book-render-next',{method:'POST',headers:{'X-Studio-Owner':env.OWNER_ID,'X-Studio-Service-Key':env.PRODUCTION_STUDIO_KEY}})));
}, async fetch(request: Request, env: Env) {
  if (env.CLOUD_ENABLED !== 'true') return new Response('Cloud compute awaits approval.', {status:503});
  if (!await trusted(request,env)) return new Response('Private service required.', {status:403});
  const owner = request.headers.get('X-Studio-Owner');
  if (!owner || !/^\d+$/.test(owner) || owner !== env.OWNER_ID) return new Response('Owner service required.', {status:403});
  return env.STUDIO.getByName('owner-' + owner).fetch(request);
} } satisfies ExportedHandler<Env>;

export class ProductionStudio extends DurableObject<Env> {
  private starting: Promise<void> | undefined;
  private lastUse = 0;

  private async accountTime() {
    const clock = Date.now(), month = new Date(clock).toISOString().slice(0,7);
    return this.ctx.storage.transaction(async storage => {
      const current = await storage.get<{month:string;used:number;clock:number}>('usage');
      const used = current?.month === month ? current.used + (this.ctx.container?.running ? Math.max(0,clock-current.clock) : 0) : 0;
      await storage.put('usage', { month,used,clock });
      return used < Number(this.env.MONTHLY_ACTIVE_MINUTES || 0)*60000;
    });
  }

  private async ready(owner: string) {
    const container = this.ctx.container;
    if (!container) throw new Error('Container is not configured');
    if (!container.running) container.start({ image:container.images.base,instance:'standard-1',enableInternet:true,env:{
      STUDIO_R2_ENDPOINT:this.env.STUDIO_R2_ENDPOINT, STUDIO_R2_BUCKET:this.env.STUDIO_R2_BUCKET,
      STUDIO_WORKSPACE_PREFIX:'workspaces/owner-'+owner,
      AWS_ACCESS_KEY_ID:this.env.AWS_ACCESS_KEY_ID,AWS_SECRET_ACCESS_KEY:this.env.AWS_SECRET_ACCESS_KEY,
      BOOK_BUILDER_TOKEN:this.env.BOOK_BUILDER_TOKEN,STUDIO_SITE_URL:'https://www.zeanahlab.com',
      BOOK_RENDERER_TARGET:'cloud',
    } });
    await container.setInactivityTimeout(120000);
    for (let attempt=0;attempt<100;attempt++) {
      try { const r=await container.getTcpPort(8080).fetch('http://container/health',{signal:AbortSignal.timeout(1000)});
        const data=await r.json<{ready:boolean}>(); if(r.ok&&data.ready) return;
      } catch { /* readiness only; never retry an edit */ }
      await scheduler.wait(200);
    }
    throw new Error('Cloud studio did not become ready');
  }

  async fetch(request: Request) {
    if(!await trusted(request,this.env))return new Response('Private service required.',{status:403});
    if (this.env.CLOUD_ENABLED !== 'true' || !await this.accountTime()) return new Response('Cloud compute is disabled or its usage allowance has been reached.',{status:503});
    const owner=request.headers.get('X-Studio-Owner');
    if(!owner||!/^\d+$/.test(owner)||owner!==this.env.OWNER_ID)return new Response('Owner service required.',{status:403});
    this.lastUse=Date.now();
    await this.ctx.storage.put('lastUse',this.lastUse);
    this.starting ??= this.ready(owner).finally(()=>{this.starting=undefined;});
    await this.starting;
    await this.ctx.storage.setAlarm(Date.now()+30000);
    const url=new URL(request.url);url.protocol='http:';url.host='container';
    const forwarded=new Request(url,request);forwarded.headers.delete('host');
    forwarded.headers.delete('X-Studio-Service-Key');
    return this.ctx.container!.getTcpPort(8080).fetch(forwarded);
  }

  async alarm() {
    const container=this.ctx.container;
    if(!container?.running)return;
    const withinBudget=await this.accountTime();
    const last=await this.ctx.storage.get<number>('lastUse')||0;
    const r=await container.getTcpPort(8080).fetch('http://container/internal/activity');
    const activity=await r.json<{busy:boolean}>();
    if(!withinBudget||(!activity.busy&&Date.now()-last>120000)) {
      const checkpoint=await container.getTcpPort(8080).fetch('http://container/internal/checkpoint',{method:'POST'});
      if(!checkpoint.ok)throw new Error('Checkpoint failed; refusing to discard workspace');
      await container.destroy(); return;
    }
    await container.setInactivityTimeout(120000);
    await this.ctx.storage.setAlarm(Date.now()+30000);
  }
}
