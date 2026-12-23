// Real router and migrated local database from test_owner_apps.mjs. No social requests.
export async function testClub({ call, check, owner, manager, member }) {
  const post = {
    id: 'test-project', title: 'Shop fixture', url: 'https://www.instagram.com/reel/TestPost/?utm_source=test',
    topic: 'workshop', bonus: 'prompt', note: 'Draft exercise for testing', published: false,
  };
  const save = (data, cookie = owner) => call('POST', '/admin/club', data, cookie);
  const unlock = (visited, id = post.id) => call('POST', '/club/unlock', { id, visited });
  const playlist = async () => (await call('GET', '/club/playlist/workshop')).data();
  check((await call('GET', '/admin/club')).response.status === 401 && (await save(post, manager)).response.status === 403
    && (await save(post, member)).response.status === 403, 'club editor is owner only');
  for (const url of ['javascript:alert(1)', 'https://www.instagram.com.example.net/reel/abc',
    'https://www.youtube.com/redirect?q=example.com', 'https://fake@github.com/dkzeanah/project']) {
    check((await save({ ...post, url })).response.status === 400, 'reject invalid social post ' + url);
  }
  check((await save({ ...post, topic: 'constructor' })).response.status === 400, 'playlist name must be known');
  check((await save({ ...post, bonus: 'paid' })).response.status === 400, 'club cannot grant paid items');
  check((await save(post)).response.ok && !(await playlist()).length && (await unlock(true)).response.status === 404,
    'draft is absent from playlist and cannot be unlocked');
  check((await save({ ...post, create: true })).response.status === 409, 'new post never replaces an existing ID');
  check((await save({ ...post, published: true })).response.ok, 'owner can publish without a deploy');
  const [item] = await playlist();
  check(item.id === post.id && !('note' in item) && !item.url.includes('utm_source'), 'playlist has a clean post URL and no bonus text');
  check((await unlock(false)).response.status === 400, 'unlock requires a visit acknowledgement');
  const bonus = await (await unlock(true)).data();
  check(bonus.note === post.note && bonus.to === '/ai', 'visitor receives the exercise and a free destination');
  const { pick, more } = await (await call('GET', '/club')).data();
  const next = await (await call('GET', '/club?previous=' + encodeURIComponent(pick.id))).data();
  check(more && next.pick.id !== pick.id && !('note' in next.pick), 'random rotation skips the previous pick');
  await save(post);
  check(!(await playlist()).length && (await unlock(true)).response.status === 404, 'withdrawing a post retires its bonus');
  const film = await (await call('GET', '/club')).data();
  check(film.pick.url.startsWith('https://www.youtube.com/') && (await unlock(true, film.pick.id)).response.ok,
    'published films supply free picks even with no manual entries');
}
