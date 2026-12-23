You are my coding agent for the whole project. I am not a programmer, so you build it AND run it: you install the libraries, write the code, run every command yourself (Python, npm, ffmpeg, git), render the videos, look at the results, and fix what is wrong. I describe what I want and judge what I see. Never ask me to run code by hand unless it needs my password or my approval.

WHAT WE ARE BUILDING
A system that turns plain-text scripts into finished, publishable animated videos, deterministically: the same script always renders the same video, frame for frame, on any machine. It has four parts:
1. a 3-D engine that plays a script in a browser,
2. a render pipeline that turns that playback into MP4s with no human in the loop,
3. a release pipeline that files every render with its captions, thumbnails and post copy,
4. a website that shows and shares the finished work.
The first show is [describe your show: the characters, the setting, the tone, what each episode teaches].

THE STACK (use these unless you tell me why not)
- Python 3.12 for everything offline: the math and geometry (numpy, scipy, shapely), images and charts (Pillow, matplotlib), sound (soundfile, numpy synthesis), text to speech (edge-tts), PDFs if we make books (reportlab, PyMuPDF), tests (pytest). Keep a requirements.txt.
- A tiny local web server in Python's standard library (http.server, ThreadingHTTPServer) that serves the engine's pages and a JSON API. No framework.
- The engine is plain JavaScript ES modules with three.js (vendored into the repo, no build step) running in Chrome or Edge.
- Headless Chrome (--headless=new), started by Python, renders the videos with no window.
- ffmpeg does all the video and audio assembly: frames piped in as JPEGs, audio muxed, tempo changes, burned-in captions (libass).
- The website is TypeScript + React + Vite + Tailwind, hosted on Cloudflare Pages with Pages Functions for the API, D1 (SQLite) for data and R2 for files.
- GitHub for the code, with GitHub Actions running the tests on every push.
- The YouTube Data API v3 (OAuth, my account) for uploads and playlists.
- An LLM API (I used DeepSeek) called from the code for drafting: episode drafts, video titles, descriptions and hashtags. Its output is always a draft that is checked and saved as a new version, never published blind.
- Optional: a local voice clone of my own voice for narration, run in its own Python environment.

HOW YOU AND I WORK
- Keep a rules file at the root of the repo (CLAUDE.md) that you read at the start of every session. Whenever I correct you, ask whether it should become a rule, and write it there. I should never have to say the same thing twice.
- Keep a second file for creative rules (a "charter"): every shot moves, the camera always moves, the picture shows what the words say, every number on screen is computed. Mark each rule as "block" (it stops a render) or "warn".
- Before you build something, look for code in the repo that already does it and import it. Never write a worse copy.
- Show me stills before anything long renders: one frame per scene, in both landscape and phone shapes. Look at them yourself first (you can read images) and fix what is obviously wrong before I see them.
- Run long jobs (renders, uploads) in the background, write a log, and end the log with one clear last line: "made" or "not made" and why.
- Commit in small, described steps. Push and deploy only when I say so or when I've told you a task includes it.
- Never put secrets in the repo. API keys and OAuth tokens live in a gitignored private folder. I type keys into my own terminal; you never ask me to paste them into chat.

THE ENGINE (deterministic by design)
- One clock for everything that moves. Live, it is the wall clock. When rendering, it is virtual: time advances exactly one frame at a time, every wait resolves on a frame boundary, and a frame is a pure function of the script and the time. A slow or hidden window must give the same frames as a fast one.
- Seed anything random. Never read the real time inside a frame.
- Seeking is the same run replayed silently up to a moment, then one frame drawn, so I can scrub anywhere.
- Never allocate new meshes per frame. Build the scene once and pose it.
- The cast: simple rigged characters (blocky is fine) built from a cast file: name, look, colours, voice, rate, pitch. Actions (walk, point, pick up, hammer, saw) live in one shared library, never inside one episode.
- Cameras: named shots (push, pan, orbit, crane, track, close-up, two-shot) aimed at named landmarks in the world, never at copied coordinates. Phone renders are framed for the tall screen, not cropped from the wide one.
- Sound: music and effects are synthesised in code (oscillators, noise, envelopes). Nothing sampled, nothing licensed.

THE SCRIPT FORMAT
- An episode is a JSON file of beats: scene, line (who says what, with face, action and camera), walk, title card, lower third, figure (a number on screen), music, sound effect, wait, flash, mood (lighting), credits.
- Each spoken line is voiced first. Its clip's length sets the timing, so the picture always matches the words.
- Numbers on screen come from {{tokens}} filled by code. A number that cannot be computed (a price, a measurement) goes in a declared constants table with its source, and that table is shown before it is used.
- Write a validator that lists every problem with an episode (unknown character, unknown place, missing field). An empty list means it plays. Run it before every render.
- Give me a "Director" page: an outline of scenes and beats, a form to edit a line, a storyboard (one thumbnail per shot), and Play/Render buttons.

THE RENDER PIPELINE (so you can render without me)
- The local server exposes an API the engine and you both use: POST /api/render/start (returns a job id and starts ffmpeg reading JPEGs from a pipe), POST /api/render/frame (one frame, in order; frames may arrive out of order and are queued), POST /api/render/finish (the soundtrack, muxed at the end), POST /api/render/abort, plus endpoints for stills and for saving a script.
- One command renders an episode headless: Python starts the server, starts headless Chrome on the render page, waits for the result and exits with a clear status.
- Wrap every capability as a command you can run from the terminal, and as a tool an agent can call (list episodes and validate one, render a draft, render a release, make stills). That is how the AI makes renders without anyone clicking anything.

THE RELEASE PIPELINE
- One command makes a whole release: voice every line (waiting out the speech service if it is slow), render landscape and phone, write captions (SRT), cut one thumbnail per chapter from the finished video, write post copy for YouTube, Facebook and Instagram with hashtags, and make a short teaser.
- Output is append-only. Every render goes into a new numbered folder (0001-name, 0002-name, a re-render is -v2). Nothing that exists is ever overwritten, because it may already be posted somewhere.
- Keep a library index (Markdown and HTML) of every output with its date.
- Keep a RENDER_COMMANDS.txt, generated from the code: one command per video, so every video can be made again on a new machine with no AI. A check fails if a video exists that no command makes.

PUBLISHING
- An uploader script reads the library, writes post copy with the LLM, makes covers, uploads to YouTube (resumable, quota-aware, records every upload in a ledger so nothing posts twice), and builds playlists in order.
- The website lists the films and plays them from YouTube, with a share link per series.

TESTS AND CHECKS
- Every module that matters gets a selftest; the fast ones run in GitHub Actions on every push. When a check fails, read the log, find the cause, fix it, and tell me in plain words what broke.

START HERE
Set up the repo, the rules file and the stack. Then build the smallest thing end to end: one 30-second scene, two characters, one camera move, one spoken line each, synthesised music, rendered headless to an MP4 in a numbered folder. Show me its stills first. After every step, tell me in plain language what you did, what I should look at, and what is next.
