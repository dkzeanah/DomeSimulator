// Each page's own title and description, for search results and link previews. The words
// carry the project's computed numbers, read from facts -- never typed.
//
// In the browser the hooks write into <head>. At build time (scripts/prerender.mjs renders every
// public page with src/entry-server.tsx) there is no document: the same calls are collected into
// `serverHead`, which the prerender writes into that page's own HTML file, so a search engine or a
// link preview sees each page's title before any script runs.

import { useEffect } from "react";

export const SITE = "Zeanah Lab";
export const ORIGIN = "https://www.zeanahlab.com";
const ON_SERVER = typeof document === "undefined";

/** The title a page shows: the site's name after the page's own (a title that already starts
 *  with the name, as the home page's does, is left as it is). */
export const fullTitle = (title: string) => (title.startsWith(SITE) ? title : `${title} | ${SITE}`);

export interface ServerHead { title: string; description: string; path: string; image: string | null; jsonld: Record<string, object> }
/** What the page being prerendered asked for; reset before each page (src/entry-server.tsx). */
export const serverHead: ServerHead = { title: "", description: "", path: "", image: null, jsonld: {} };

function setMeta(selector: string, attr: string, key: string, value: string) {
  let el = document.head.querySelector<HTMLMetaElement | HTMLLinkElement>(selector);
  if (!el) {
    el = document.createElement(selector.startsWith("link") ? "link" : "meta") as HTMLMetaElement;
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.setAttribute(selector.startsWith("link") ? "href" : "content", value);
}

/** Title, description and canonical address for the page being shown; `image` (a site path or
 *  a full address) is its link-preview picture, the site's own when left out. */
export function useMeta(title: string, description: string, path: string, image?: string) {
  if (ON_SERVER) Object.assign(serverHead, { title: fullTitle(title), description, path, image: image ?? null });
  useEffect(() => {
    document.title = fullTitle(title);
    setMeta('meta[name="description"]', "name", "description", description);
    setMeta('meta[property="og:title"]', "property", "og:title", document.title);
    setMeta('meta[property="og:description"]', "property", "og:description", description);
    setMeta('meta[property="og:url"]', "property", "og:url", ORIGIN + path);
    setMeta('link[rel="canonical"]', "rel", "canonical", ORIGIN + path);
    if (image) setMeta('meta[property="og:image"]', "property", "og:image", image.startsWith("http") ? image : ORIGIN + image);
  }, [title, description, path, image]);
}

/** Structured data for search engines (schema.org), replaced when the page changes. */
export function useJsonLd(id: string, data: object | null) {
  if (ON_SERVER && data) serverHead.jsonld[id] = data;
  useEffect(() => {
    if (!data) return;
    const el = document.createElement("script");
    el.type = "application/ld+json";
    el.id = `ld-${id}`;
    el.textContent = JSON.stringify(data);
    document.getElementById(el.id)?.remove();
    document.head.appendChild(el);
    return () => el.remove();
  }, [id, data]);
}
