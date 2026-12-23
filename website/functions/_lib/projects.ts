import { Ctx, HttpError, body, text } from "./http";
import { setSetting, audit } from "./ops";

const seed = {
  youtube: "",
  body: "",           // an optional write-up under the summary: paragraphs, "## " headings, "- " lists
  promptLabel: "",    // the gated text's heading; empty means "The original prompt"
  published: true,
  slug: "porch",
  title: "Porch Builder",
  summary: "I wanted to design a back porch like I was playing a tycoon game. Porchworks lets me watch the frame go together, try a pergola and price the materials.",
  image: "/img/porchworks-garden.png",
  caption: "Garden Court in Porchworks, with a covered porch, open pergola and circular deck.",
  stack: "Python · ModernGL · SQLite",
  prompt: `use moderngl, sqlite, and python tools to create a back porch designer, include all tools to do all processes within a complete  construction of a porch, including digging post holes, laying out dimensions of post, framing it, adding decking, adding long corner post for creating a porch top / roof, etc.

include pergola, construction. elements should snap and fit / work together yet ideally should be maximally free-hand flexible.

think 'back porch tycoon', or 'create a porch' ( like create a park from tony hawk games, tycoon games, etc.

include interface for pricing the material elements ( later / after they are used to create something and i find the prices out).

include step by step instructions for commercial grade building process fundamentals i can follow / ensure im doing on my real build.`,
};

function videoURL(value: string | null) {
  if (!value) return "";
  const invalid = new HttpError(400, "Paste a YouTube video, Shorts, playlist or youtu.be link.");
  let url: URL;
  try { url = new URL(value); } catch { throw invalid; }
  if (url.protocol !== "https:" || url.username || url.password || url.port) throw invalid;
  const host = url.hostname.replace(/^(www|m)\./, "");
  // a playlist plays whole on the page (the embed's videoseries player)
  if (host === "youtube.com" && url.pathname === "/playlist") {
    const list = url.searchParams.get("list");
    if (!list || !/^[\w-]{10,64}$/.test(list)) throw invalid;
    return "https://www.youtube.com/playlist?list=" + list;
  }
  const id = host === "youtu.be" ? url.pathname.slice(1)
    : host !== "youtube.com" ? null
    : url.pathname === "/watch" ? url.searchParams.get("v")
    : url.pathname.match(/^\/(?:shorts|embed|live)\/([\w-]+)\/?$/)?.[1];
  if (!id || !/^[\w-]{11}$/.test(id)) throw invalid;
  return "https://www.youtube.com/watch?v=" + id;
}

export async function catalogueAI(ctx: Ctx) {
  const rows = await ctx.env.DB.prepare("SELECT value FROM settings WHERE key LIKE 'ai.project.%' ORDER BY updated_at DESC").all<{value:string}>();
  const entries = rows.results.map(r => ({youtube:"", body:"", promptLabel:"", ...JSON.parse(r.value)}) as typeof seed);
  if (!entries.some(p => p.slug === seed.slug)) entries.push(seed);
  return entries;
}

export async function saveAI(ctx: Ctx) {
  const b = await body(ctx);
  if (b.videoOnly === true) {
    const existing = (await catalogueAI(ctx)).find(p => p.slug === b.slug);
    if (!existing) throw new HttpError(404, "Project not found.");
    const item = {...existing, youtube: videoURL(text(b, "youtube", {max:1000}))};
    await setSetting(ctx, "ai.project." + item.slug, JSON.stringify(item));
    await audit(ctx, "ai.video", item.slug);
    return item;
  }
  const field = (key: string, max: number) => text(b, key, { required:true, min:1, max })!;
  const slug = field("slug", 64);
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(slug)) throw new HttpError(400, "Use lowercase letters, numbers and hyphens for the link.");
  if (b.create && (await catalogueAI(ctx)).some(p => p.slug === slug)) throw new HttpError(409, "That project link is already taken.");
  const image = text(b, "image", {max: 400}) || "";
  if (image && !/^\/img\/[a-zA-Z0-9_-]+\.(png|jpg|webp|jpeg)$/.test(image)) throw new HttpError(400, "Choose an image like /img/porchworks-garden.png.");
  const item = {
    youtube: videoURL(text(b, "youtube", {max: 1000})),
    slug, title: field("title", 100), stack: field("stack", 120), summary: field("summary", 1000),
    image, caption: image ? field("caption", 300) : "", prompt: field("prompt", 30000),
    body: text(b, "body", {max: 20000}) || "", promptLabel: text(b, "promptLabel", {max: 80}) || "",
    published: b.published === true,
  };
  await setSetting(ctx, "ai.project." + slug, JSON.stringify(item));
  await audit(ctx, "ai.save", slug, {published:item.published});
  return item;
}
