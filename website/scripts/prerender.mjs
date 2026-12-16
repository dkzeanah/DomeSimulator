// Writes every public page of the site to its own HTML file, after `vite build`.
//
// Run by `npm run build` (after the browser bundle and `vite build --ssr src/entry-server.tsx`).
// For each address in src/seo/pages.ts it renders the page with the same React tree the browser
// draws, and writes dist/<address>.html (Cloudflare Pages serves /films/x from films/x.html) with
// that page's own title, description, canonical address, link-preview tags and structured data,
// and the page itself already drawn inside #root. The browser then takes the page over in place
// (src/main.tsx). It also writes dist/sitemap.xml from the same list, and dist/_redirects.
//
// Any page that fails to render, or renders without its own title, fails the build: a page a
// search engine would see half-made is worse than a build that stops.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const site = resolve(here, "..");
const dist = join(site, "dist");
const ORIGIN = "https://www.zeanahlab.com";

const { render, PUBLIC_PAGES, REDIRECTS } = await import(pathToFileURL(join(site, "dist-ssr", "entry-server.js")).href);
const shell = readFileSync(join(dist, "index.html"), "utf-8");

const attr = (s) => String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const text = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const abs = (u) => (u.startsWith("http") ? u : ORIGIN + u);

/** One meta tag's content (or a link's href) set in the shell, which must already carry it. */
function setTag(html, pattern, value) {
  if (!pattern.test(html)) throw new Error(`the shell has no tag matching ${pattern}`);
  return html.replace(pattern, (_m, before, after) => `${before}${attr(value)}${after}`);
}

// Under #root: if this file is being served for some other address (the site's fallback for
// addresses with no file of their own), clear the drawing before anyone sees it; React then
// draws that address fresh. Its own address: React takes over what is already drawn.
const GUARD = `<script>(function(){var r=document.getElementById("root");if(r&&r.dataset.ssr!==location.pathname)r.textContent=""})()</script>`;

function pageHtml(page, { html, head }) {
  let out = shell;
  out = out.replace(/<title>[\s\S]*?<\/title>/, `<title>${text(head.title)}</title>`);
  out = setTag(out, /(<meta name="description" content=")[^"]*(")/, head.description);
  out = setTag(out, /(<link rel="canonical" href=")[^"]*(")/, ORIGIN + head.path);
  out = setTag(out, /(<meta property="og:title" content=")[^"]*(")/, head.title);
  out = setTag(out, /(<meta property="og:description" content=")[^"]*(")/, head.description);
  out = setTag(out, /(<meta property="og:url" content=")[^"]*(")/, ORIGIN + head.path);
  out = setTag(out, /(<meta name="twitter:title" content=")[^"]*(")/, head.title);
  out = setTag(out, /(<meta name="twitter:description" content=")[^"]*(")/, head.description);
  if (head.image) {
    out = setTag(out, /(<meta property="og:image" content=")[^"]*(")/, abs(head.image));
    out = setTag(out, /(<meta name="twitter:image" content=")[^"]*(")/, abs(head.image));
    out = out.replace(/\s*<meta property="og:image:alt" content="[^"]*" \/>/, "");
  }
  const ld = Object.entries(head.jsonld)
    .map(([id, data]) => `<script type="application/ld+json" id="ld-${attr(id)}">${JSON.stringify(data).replace(/</g, "\\u003c")}</script>`)
    .join("\n    ");
  if (ld) out = out.replace("</head>", `    ${ld}\n  </head>`);
  if (!out.includes('<div id="root"></div>')) throw new Error("the shell has no empty #root");
  const ssr = page.hydrate === false ? "" : ` data-ssr="${attr(page.path)}"`;
  return out.replace('<div id="root"></div>', `<div id="root"${ssr}>${html}</div>${GUARD}`);
}

const fileFor = (path) => (path === "/" ? join(dist, "index.html") : join(dist, `${path.slice(1)}.html`));

const failed = [];
let written = 0;
for (const page of PUBLIC_PAGES) {
  try {
    const result = await render(page.path);
    if (!result.head.title) throw new Error("rendered without a title (the page never called useMeta)");
    if (result.head.path !== page.path) throw new Error(`names ${result.head.path} as its own address, so it is not a page of its own`);
    const file = fileFor(page.path);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, pageHtml(page, result));
    written++;
  } catch (err) {
    failed.push(`${page.path}: ${err?.stack || err}`);
  }
}

const sitemap = [
  '<?xml version="1.0" encoding="UTF-8"?>',
  '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
  ...PUBLIC_PAGES.map((p) =>
    `  <url><loc>${ORIGIN}${p.path}</loc>${p.lastmod ? `<lastmod>${p.lastmod}</lastmod>` : ""}<changefreq>${p.changefreq}</changefreq><priority>${p.priority.toFixed(1)}</priority></url>`),
  "</urlset>",
  "",
].join("\n");
writeFileSync(join(dist, "sitemap.xml"), sitemap);
writeFileSync(join(dist, "_redirects"), REDIRECTS.map(([from, to]) => `${from} ${to} 301`).join("\n") + "\n");

console.log(`prerendered ${written} of ${PUBLIC_PAGES.length} pages; sitemap.xml and ${REDIRECTS.length} redirects written`);
if (failed.length) {
  console.error(`\n${failed.length} page(s) failed to prerender:\n\n${failed.join("\n\n")}`);
  process.exit(1);
}
