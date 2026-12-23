import { storeIncoming, type MailStoreEnv } from '../functions/_lib/mail_store';

interface Env extends MailStoreEnv { FORWARD_TO: string; MAILBOX_ADDRESSES: string }
export default {
  async email(message: ForwardableEmailMessage, env: Env) {
    const allowed = env.MAILBOX_ADDRESSES.split(',').map(x => x.trim().toLowerCase());
    if (!allowed.includes(message.to.toLowerCase())) { message.setReject('Unknown mailbox'); return; }
    // Gmail remains an independent copy, including if private storage temporarily fails.
    // Storage failures remain visible in Worker logs; Gmail is the independent copy.
    try {
      const raw = await new Response(message.raw).arrayBuffer();
      await storeIncoming(env, message.to, message.from, raw);
    } finally { await message.forward(env.FORWARD_TO); }
  },
} satisfies ExportedHandler<Env>;
