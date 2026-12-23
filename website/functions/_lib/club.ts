// New films join automatically. An owner-curated pick takes precedence over the same
// URL in the library. Only free material is offered here, independent of shop access.
import { BONUSES, TOPICS, type Bonus, type ClubPick, type ClubPost, type ClubReward } from "../../src/lib/club";
import { FILMS, isEpisode, youtubeUrl } from "../../src/lib/films";
import book from "../../src/generated/book/index.json";
import { requireOwner } from "./auth";
import { body, type Ctx, HttpError, json, text } from "./http";
import { audit, getSetting, setSetting } from "./ops";
import { catalogueAI } from "./projects";
import type { Video } from "./media";
import api from "./routes";

const prefix = "club.post.";
const freeChapter = book.chapters.find(c => c.free);
const rewards: Record<Bonus, ClubReward> = {
  prompt: {
    note: "I want to turn a workshop task into a small app. Interview me about one real job, the measurements I record and the mistakes I want to catch. Ask one question at a time. Then draft a data model, a sketch of the main screen and a test using my example. Wait for me to check the result before writing code.",
    to: "/ai", label: "Explore the AI projects",
  },
  lesson: {
    note: "Pick a film and pause before the first joint goes together. Sketch where you expect the load to go. Watch the next step and mark what you missed.",
    to: "/episodes", label: "Watch Level With Me",
  },
  chapter: {
    note: "As you read, keep a list of what the builder can measure, what the model predicts and what still needs a field test. Which assumption would you test first?",
    to: freeChapter ? "/book/read/" + freeChapter.slug : "/book/read", label: "Read the free preview",
  },
  sketch: {
    note: "Open the trial, orbit the frame and pick a joint. Follow each member to the next joint. Which pieces could you make with the same jig?",
    to: "/sketch", label: "Open the Dome Sketch trial",
  },
  calculator: {
    note: "Keep the diameter fixed and change the frequency. Compare the longest strut and the total number of pieces. Which design would fit the stock in your shop?",
    to: "/tools/geodesic-dome-calculator", label: "Try the dome calculator",
  },
};

// Accept post links, never arbitrary redirects or code supplied through the editor.
function socialURL(value: string) {
  const invalid = new HttpError(400, "Use an HTTPS post link from YouTube, Instagram, TikTok, Facebook or GitHub.");
  let url: URL;
  try { url = new URL(value); } catch { throw invalid; }
  if (url.protocol !== "https:" || url.username || url.password || url.port) throw invalid;
  const host = url.hostname.replace(/^(www|m)\./, "");
  if (host === "youtube.com" || host === "youtu.be") {
    const id = host === "youtu.be" ? url.pathname.slice(1) : url.pathname === "/watch"
      ? url.searchParams.get("v") : url.pathname.match(/^\/(?:shorts|live|embed)\/([\w-]+)\/?$/)?.[1];
    if (!id || !/^[\w-]{11}$/.test(id)) throw invalid;
    return "https://www.youtube.com/watch?v=" + id;
  }
  const paths: Record<string, RegExp> = {
    "instagram.com": /^\/(?:[\w.]+\/)?(?:p|reels?|tv)\/[\w-]+/,
    "tiktok.com": /^\/@[\w.]+\/(?:video|photo)\/\d+/,
    "facebook.com": /^\/(?:reel\/|[\w.]+\/(?:posts|videos)\/|share\/[prv]\/).+/,
    "github.com": /^\/[\w-]+\/[\w.-]+/,
  };
  if (!Object.hasOwn(paths, host) || !paths[host].test(url.pathname)) throw invalid;
  url.hash = "";
  url.search = "";
  return url.href;
}

async function posts(ctx: Ctx) {
  const rows = await ctx.env.DB.prepare("SELECT value FROM settings WHERE key LIKE 'club.post.%' ORDER BY updated_at DESC").all<{value: string}>();
  return rows.results.map(r => JSON.parse(r.value) as ClubPost);
}

api.get("/admin/club", async ctx => {
  requireOwner(ctx);
  return json(await posts(ctx));
});

api.post("/admin/club", async ctx => {
  requireOwner(ctx);
  const b = await body(ctx);
  const field = (key: string, max: number) => text(b, key, { required: true, min: 1, max })!;
  const id = field("id", 64);
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id)) throw new HttpError(400, "Use lowercase words separated by hyphens for the ID.");
  const topic = field("topic", 24), bonus = field("bonus", 24);
  if (!Object.hasOwn(TOPICS, topic) || !Object.hasOwn(BONUSES, bonus)) throw new HttpError(400, "Choose a topic and a bonus.");
  const post: ClubPost = {
    id, title: field("title", 160), url: socialURL(field("url", 1000)),
    topic: topic as ClubPost["topic"], bonus: bonus as Bonus,
    note: text(b, "note", { max: 4000 }) || "", published: b.published === true,
  };
  const existing = await posts(ctx);
  if (b.create && existing.some(p => p.id === id)) throw new HttpError(409, "That ID is taken. Edit the existing post or choose another ID.");
  if (existing.some(p => p.url === post.url && p.id !== id)) throw new HttpError(409, "This post already has a club entry.");
  await setSetting(ctx, prefix + id, JSON.stringify(post));
  await audit(ctx, "club.save", id, { published: post.published });
  return json(post);
});

function publicPick({ id, title, url, topic, bonus }: ClubPick): ClubPick {
  return { id, title, url, topic, bonus };
}

api.get("/club/playlist/:topic", async ctx => {
  const topic = ctx.params.topic;
  if (!Object.hasOwn(TOPICS, topic)) throw new HttpError(404, "No such playlist.");
  return json((await posts(ctx)).filter(p => p.published && p.topic === topic).map(publicPick));
});

async function rotation(ctx: Ctx) {
  const [manual, projects, cache] = await Promise.all([posts(ctx), catalogueAI(ctx), getSetting(ctx, "media.youtube")]);
  const unique = new Map<string, ClubPick & {note?: string}>();
  const add = (p: ClubPick & {note?: string}) => { if (!unique.has(p.url)) unique.set(p.url, p); };
  for (const p of manual) if (p.published) add(p);
  for (const p of projects) if (p.published && p.youtube) {
    add({ id: "ai:" + p.slug, url: p.youtube, title: p.title, topic: "ai", bonus: "prompt" });
  }
  const choices = Object.keys(BONUSES) as Bonus[];
  for (const film of FILMS) {
    const url = youtubeUrl(film);
    if (!url) continue;
    const topic = film.series === "Bedtime Stories" ? "storybooks" : isEpisode(film) ? "workshop" : "domology";
    const bonus = topic === "storybooks" ? "chapter" : choices[film.slug.length % choices.length];
    add({ id: "film:" + film.slug, title: film.title, url, topic, bonus });
  }
  // Reuse the Media page's last successful feed. A club visit never waits on YouTube.
  const videos: Video[] = cache ? JSON.parse(cache).videos : [];
  for (const v of videos) if (/^[\w-]{11}$/.test(v.id) && v.title) {
    add({ id: "video:" + v.id, title: v.title, url: "https://www.youtube.com/watch?v=" + v.id, topic: "workshop", bonus: "lesson" });
  }
  return [...unique.values()];
}

api.get("/club", async ctx => {
  const pool = await rotation(ctx);
  const last = ctx.url.searchParams.get("previous");
  const choices = pool.length > 1 ? pool.filter(p => p.id !== last) : pool;
  const pick = choices[Math.floor(Math.random() * choices.length)];
  return json({ pick: pick ? publicPick(pick) : null, more: pool.length > 1 });
});

api.post("/club/unlock", async ctx => {
  const b = await body(ctx);
  // Honor system. We don't connect social accounts, record a like, or grant a paid entitlement.
  if (b.visited !== true) throw new HttpError(400, "Visit the post first.");
  const pick = (await rotation(ctx)).find(p => p.id === b.id);
  if (!pick) throw new HttpError(404, "This pick has left the rotation. Try another.");
  const reward = rewards[pick.bonus];
  return json({ ...reward, note: pick.note || reward.note });
});
