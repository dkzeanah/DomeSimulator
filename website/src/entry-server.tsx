// Build-time rendering: draws one address of the site to HTML, with the head that page asked for.
// scripts/prerender.mjs calls render() for every page in src/seo/pages.ts after the bundle is
// built (`vite build --ssr src/entry-server.tsx`). Nothing here runs on the live site.

import { prerender } from "react-dom/static";
import { StaticRouter } from "react-router-dom";
import App from "./App";
import { serverHead, type ServerHead } from "./lib/meta";
import { PUBLIC_PAGES, REDIRECTS, type PublicPage } from "./seo/pages";

export { PUBLIC_PAGES, REDIRECTS };
export type { PublicPage };

export async function render(url: string): Promise<{ html: string; head: ServerHead }> {
  Object.assign(serverHead, { title: "", description: "", path: "", image: null, jsonld: {} });
  const { prelude } = await prerender(
    <StaticRouter location={url}>
      <App />
    </StaticRouter>,
  );
  const html = await new Response(prelude).text();
  return { html, head: { ...serverHead, jsonld: { ...serverHead.jsonld } } };
}
