// Uses the same isolated D1 fixture and production route handlers as test_owner_apps.mjs.
import { createHmac } from 'node:crypto';
import assert from 'node:assert/strict';

export async function testCoaching({ call, check, db, env, owner, manager }) {
  const start = hours => new Date((Math.floor(Date.now() / 3600000) + hours) * 3600000).toISOString();
  const [a,b,c,d] = [24,48,72,96].map(start);
  const publish = (start, remove = false) => call('POST', '/admin/coaching', { start, remove }, owner);
  const available = async () => (await (await call('GET', '/coaching')).data()).slots;
  const checkout = slots => call('POST', '/checkout', { product:'ai-coaching', email:'builder@example.test', slots, amount: 1 });
  const admin = async () => (await (await call('GET', '/admin/coaching', undefined, owner)).data()).slots;
  check((await call('GET', '/admin/coaching')).response.status === 401
    && (await call('POST', '/admin/coaching', { start:a }, manager)).response.status === 403, 'coaching schedule and buyer details are owner-only');
  check((await available()).length === 0, 'no invented availability');
  for (const t of [a,b,c,d]) assert.equal((await publish(t)).response.status, 200);
  check((await publish(start(24.5))).response.status === 409 && (await publish(start(-1))).response.status === 400, 'cannot publish overlapping or past hours');
  check((await checkout()).response.status === 400 && (await checkout([a,a])).response.status === 400
    && (await checkout([a,start(48.5)])).response.status === 409, 'no checkout without two distinct published hours');
  const order = await checkout([a,b]);
  const { url } = await order.data();
  const receipt = url.replace('/checkout/test/', '/orders/');
  const [path, query] = receipt.split('?');
  const pay = () => call('POST', path+'/test-pay?'+query, {});
  check((await checkout([b,c])).response.status === 409 && (await publish(b,true)).response.status === 409
    && (await available()).join() === [c,d].join(), 'a competing checkout cannot double-book or hold half a pair');
  const pending = await admin();
  check(pending[0].status === 'pending' && !pending[0].email && pending[0].ref === pending[1].ref, 'checkout only holds the appointments');
  const paid = (await (await pay()).data()).order;
  assert.deepEqual(paid.coaching, [a,b]);
  check(paid.status === 'paid' && paid.amountCents === 5000 && (await admin())[1].email === paid.email, 'verified test payment confirms both sessions for the catalogue price');
  await pay();
  const mail = db.prepare('SELECT text FROM outbox WHERE to_email=? AND subject LIKE ?').all(paid.email, '%coaching%');
  check(mail.length === 1 && mail[0].text.includes('/thanks/') && mail[0].text.includes(new Date(b).toUTCString()), 'idempotent receipt includes the schedule and private link');
  const expiring = (await (await checkout([c,d])).data()).url.replace('/checkout/test/', '/orders/');
  db.prepare("UPDATE orders SET created_at=? WHERE status='pending' AND book_slug='ai-coaching'").run(start(-1));
  check((await available()).join() === [c,d].join() && (await call('POST',expiring.replace('?', '/test-pay?'), {})).response.status === 409, 'expired test holds reopen both hours and cannot be revived');

  const oldFetch = globalThis.fetch;
  try {
    env.STRIPE_SECRET_KEY = 'fixture';
    env.STRIPE_WEBHOOK_SECRET = 'fixture-webhook';
    let session, request;
    globalThis.fetch = async (url, init) => {
      assert.equal(url, 'https://api.stripe.com/v1/checkout/sessions');
      request = new URLSearchParams(init.body);
      session = { id:'cs_fixture', client_reference_id:request.get('client_reference_id'), amount_subtotal:5000, currency:'usd',
        metadata:{ book:request.get('metadata[book]'), ref:request.get('metadata[ref]') }, url:'https://checkout.example.test' };
      return Response.json(session);
    };
    async function webhook(type, changes = {}) {
      const raw = JSON.stringify({ type, data:{ object:{...session, ...changes} } });
      const t = Math.floor(Date.now()/1000);
      const signature = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(t+'.'+raw).digest('hex');
      return call('POST', '/stripe/webhook', raw, '', {'stripe-signature': 't='+t+',v1='+signature});
    }
    check((await checkout([c,d])).response.status === 201 && request.get('line_items[0][price_data][unit_amount]') === '5000'
      && request.get('cancel_url').endsWith('/coaching?cancelled=1') && request.get('expires_at'), 'Stripe receives the package total, expiry and coaching return path');
    db.prepare("UPDATE orders SET created_at=? WHERE ref=?").run(start(-1), session.client_reference_id);
    await webhook('checkout.session.expired', { id:'cs_unrelated' });
    check(!(await available()).length, 'Stripe holds survive clock drift and unrelated webhook events');
    await webhook('checkout.session.expired');
    check((await available()).join() === [c,d].join(), 'matching Stripe expiry releases both sessions');
    await checkout([c,d]);
    const complete = 'checkout.session.completed';
    await webhook(complete, { payment_status:'unpaid' });
    check((await webhook(complete, { payment_status:'paid', amount_subtotal:1 })).response.status === 409
      && (await admin())[2].status === 'pending', 'unpaid and mismatched sessions cannot confirm a booking');
    await webhook(complete, { payment_status:'paid' });
    await webhook('checkout.session.expired');
    check((await admin())[2].status === 'paid' && !(await available()).length, 'paid Stripe booking survives a stale expiry event');
  } finally {
    globalThis.fetch = oldFetch;
    delete env.STRIPE_SECRET_KEY;
    delete env.STRIPE_WEBHOOK_SECRET;
  }
}
