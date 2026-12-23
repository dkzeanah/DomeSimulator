// Reuse the owner's authorized cf login with this existing Wrangler project.
// Credentials are passed in the child environment and are never printed or put in argv.
import { readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { spawn, execFile } from 'node:child_process';
import { promisify } from 'node:util';
const site = resolve(import.meta.dirname, '..');
const config = join(process.env.APPDATA, 'xdg.config/cloudflare/config/default.json');
// Let cf refresh its own OAuth session before reading the short-lived access token.
// Keep the identity/scopes output private, just as we keep the token private.
if (!process.argv.includes('--help')) {
  const result = await promisify(execFile)(process.execPath, [join(process.env.APPDATA,'npm/node_modules/cf/bin/cf'),'auth','whoami'], { windowsHide:true });
  if (!JSON.parse(result.stdout).authenticated) throw new Error('Sign in with cf auth login first.');
}
const auth = JSON.parse(await readFile(config, 'utf8'));
if (!auth.oauth_token) throw new Error('Sign in with cf auth login first.');
const child = spawn(process.execPath, [join(site, 'node_modules/wrangler/bin/wrangler.js'), ...process.argv.slice(2)], {
  cwd: site, stdio: 'inherit', env: { ...process.env, CLOUDFLARE_API_TOKEN: auth.oauth_token,
    CLOUDFLARE_ACCOUNT_ID: 'ab55aac2f343a6342657aac1b34713f8', WRANGLER_LOG_PATH: join(site, 'private/wrangler-logs'), WRANGLER_SEND_METRICS: 'false' },
});
child.on('exit', code => { process.exitCode = code ?? 1; });
