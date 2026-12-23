import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { build } from "esbuild";

const output = await build({ entryPoints:["functions/_lib/routes.ts"], bundle:true, platform:"node", format:"esm", write:false });
const { default: api } = await import("data:text/javascript;base64," + Buffer.from(output.outputFiles[0].contents).toString("base64"));
const db = new DatabaseSync(":memory:");
db.exec(`
  CREATE TABLE settings(key TEXT PRIMARY KEY, value, updated_at);
  CREATE TABLE audit_log(ts, actor_kind, actor_id, actor_name, action, target, detail);
  CREATE TABLE subscribers(id INTEGER PRIMARY KEY, email UNIQUE, name, marketing_consent, source, created_at, status, visitor_id, first_source, first_medium, first_campaign, first_referrer, first_landing);
  CREATE TABLE signups(subscriber_id, kind, book_slug, created_at);
  CREATE TABLE events(kind, label, created_at);
  CREATE TABLE ops_events(id INTEGER PRIMARY KEY, type, data, created_at);
  CREATE TABLE automations(id, name, conditions, delay_minutes, trigger, active);
`);
const DB = { prepare(sql) {
  const statement = db.prepare(sql);
  return { all: () => ({results: statement.all()}), bind: (...args) => ({ first: () => statement.get(...args), run: () => statement.run(...args), all: () => ({results: statement.all(...args)}) }) };
}};
async function call(path, data, user=null) {
  const method = data ? "POST" : "GET";
  const {handler, params} = api.match(method, path);
  const request = new Request("https://example.org/api" + path, {method, body:JSON.stringify(data)});
  return handler({request, params, user, env:{DB}});
}
const list = await (await call("/projects")).json();
assert.ok(list.every(p => !("prompt" in p)));
const route = "/projects/porch/unlock";
const email = "reader@example.org";
await assert.rejects(call(route, {email:"invalid"}), {status:400});
await assert.rejects(call(route, {email, website:"bot"}), {status:400});
await assert.rejects(call("/projects/missing/unlock", {email}), {status:404});
assert.equal(db.prepare("SELECT count(*) n FROM subscribers").get().n, 0);
for (let i=0; i<2; i++) {
  const response = await call(route, {email});
  assert.equal(response.headers.get("cache-control"), "no-store");
  assert.match((await response.json()).prompt, /^use moderngl/);
}
assert.equal(db.prepare("SELECT count(*) n FROM subscribers WHERE marketing_consent=0").get().n, 1);
assert.equal(db.prepare("SELECT count(*) n FROM signups WHERE kind='prompt' AND book_slug='porch'").get().n, 2);
const owner = {role:"admin", id:1, email:"owner@example.org"};
const admin = "/admin/ai";
await assert.rejects(call(admin), {status:401});
await assert.rejects(call(admin, {}, {role:"manager"}), {status:403});
const [seed] = await (await call(admin, undefined, owner)).json();
await call(admin, {...seed, published:false}, owner);
assert.deepEqual(await (await call("/projects")).json(), []);
await assert.rejects(call(route, {email}), {status:404});
const next = {...seed, slug:"example", prompt:"private test", create:true};
await call(admin, next, owner);
await assert.rejects(call(admin, next, owner), {status:409});
assert.equal((await (await call("/projects/example/unlock", {email})).json()).prompt, next.prompt);
assert.ok(!(await (await call("/projects")).text()).includes(next.prompt));
const video = {videoOnly:true, slug:"example", youtube:"https://youtu.be/abcdefghijk?si=abc"};
await assert.rejects(call(admin,video),{status:401});
for (const youtube of ["https://youtube.com.fake/watch?v=abcdefghijk","javascript:alert(1)","https://youtube.com/@someone","https://www.youtube.com/playlist?list=<x>"]) {
  await assert.rejects(call(admin,{...video,youtube},owner),{status:400});
}
for (const youtube of [video.youtube,"https://www.youtube.com/shorts/abcdefghijk","https://www.youtube.com/watch?v=abcdefghijk&t=3"]) {
  const saved = await (await call(admin,{...video,youtube},owner)).json();
  assert.equal(saved.prompt,next.prompt);
  assert.equal((await (await call("/projects")).json())[0].youtube,"https://www.youtube.com/watch?v=abcdefghijk");
}
// a playlist is kept as a playlist, so the page plays it whole
await call(admin,{...video,youtube:"https://www.youtube.com/playlist?list=PLQ90OyhSV4tU&si=x"},owner);
assert.equal((await (await call("/projects")).json())[0].youtube,"https://www.youtube.com/playlist?list=PLQ90OyhSV4tU");
await call(admin,{...video,youtube:""},owner);
assert.equal((await (await call("/projects")).json())[0].youtube,"");
console.log("Project editor, YouTube links and gate passed");

