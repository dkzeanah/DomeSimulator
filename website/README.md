# zeanahlab.com (`website`)

The project's website: Vite, React, TypeScript and Tailwind on Cloudflare Pages, with Pages
Functions, a D1 database and R2 storage. It has the sample gate, accounts, the shop (Dome
Sketch, cut lists, books), the pad network, backers, the films, and the online copy of Dome
Sketch.

```bash
npm install
npm run dev          # the site locally
npm run typecheck    # pages and functions
npm run facts        # regenerate the figures the site shows, from the Python models
```

**[SETUP.md](SETUP.md)** puts it online, step by step. [OWNER_APPS.md](OWNER_APPS.md)
describes the owner's admin apps.

| Folder | What it holds |
|---|---|
| `src/` | The pages (routes in `src/App.tsx`) |
| `functions/` | The server: accounts, orders, email, the pad network |
| `migrations/` | The database layout |
| `scripts/` | Fact export, uploads, Cloudflare setup, and tests |
| `public/` | Static files, including the online Dome Sketch (`sketch-app/`) |

The site's numbers come only from `npm run facts` (`scripts/export_facts.py`), which reads the
same Python models as everything else. `private/` and `inbox/private/` are never committed.
