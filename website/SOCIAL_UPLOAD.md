# Posting the films: YouTube, Facebook, Instagram, TikTok

`website/scripts/social_upload.py` posts every finished film from the library to the four platforms, each with its
own copy and cover, and never posts the same film twice. Everything it makes or records lives in
`website/private/social/` (gitignored); nothing is written into `deliverables/`.

## The run, start to finish

```powershell
py -3.12 website/scripts/social_upload.py manifest        # 1. which films, which cuts, what is missing
py -3.12 website/scripts/social_upload.py copy            # 2. copy for the films with no release copy (DeepSeek, via DEEPSEEK_API_KEY)
py -3.12 website/scripts/social_upload.py covers          # 3. a titled 1280x720 cover per film (rerun with --force after `copy`)
py -3.12 website/scripts/social_upload.py post youtube --dry-run --verbose   # 4. read what would be sent
py -3.12 website/scripts/social_upload.py post youtube --limit 4             # 5. post, a few at a time
py -3.12 website/scripts/social_upload.py status          # what is posted where
```

- **The manifest** is `website/private/social/manifest.csv`. It holds one row per film, using the newest iteration that has a finished cut. Edit the
  `platforms` column to choose where each film goes; a rebuild keeps your edits. Defaults:
  - films go to YouTube and Facebook (landscape cut);
  - Instagram (vertical cut, up to 15 min) and TikTok (vertical cut, up to 10 min) get only the films that have a vertical cut;
  - teasers, and originals that were re-made as `cabin-…` or `web-…`, are off. Turn them on by hand if you want them.
  - `2v-masterclass` and `cabin-2v-geodesic-masterclass` sit beside `web-2v-geodesic-masterclass`; the
    names differ, so the rebuild doesn't catch them. Clear the ones you don't want.
- **Copy** comes from each film's own `release/description.md` (its YouTube, Facebook and Instagram blocks;
  TikTok uses the Instagram block). For a film without one, `copy` has DeepSeek (the repo's `project_agent.config` settings, `DEEPSEEK_API_KEY`) write the four
  blocks from the film's captions into `website/private/social/copy/<slug>.md`, with every number coming from the
  narration. Read them before posting; edit the file to change them.
- **Covers**: the highest-detail chapter still (or a frame from the cut), cropped to 1280x720, with the title set
  large over a dark band. YouTube and Facebook take this image. Instagram and TikTok accept only a moment in the
  video as the cover; the uploader uses the frame one third of the way in.
- **Safe defaults**: YouTube uploads as **private**, Facebook as **unpublished**, and TikTok goes to your
  **drafts** (you add a sound, paste the caption the uploader prints, and post). `--public` publishes. Instagram has no
  private mode, so `post instagram` refuses to run without `--public`.
- **YouTube's limits**: `post youtube` uploads one film after another until YouTube itself refuses, either for the
  project's quota (the console shows 10,000 queries and 100 video uploads a day) or for the channel's own daily upload
  limit. It then stops cleanly, and running the same command the next day carries on. YouTube posts also go into
  `website/youtube.json`, which the film pages read.

## One-time setup per platform

### YouTube
The existing uploader's setup covers this; it is described at the top of `website/scripts/youtube_upload.py`. In short:
1. In the Google Cloud console, enable YouTube Data API v3, and create an OAuth client of type *Desktop app*. Save it as
   `website/private/youtube-client.json`.
2. `py -3.12 -m pip install google-api-python-client google-auth-oauthlib`
3. `py -3.12 website/scripts/social_upload.py check youtube` opens the sign-in once.

**Until Google audits the API project, every video uploaded through it is locked private**, even with `--public`.
That is fine for review uploads; to publish, flip the videos to public in Studio, or apply for the audit
(*YouTube API Services – Audit and Quota Extension Form*). Custom thumbnails need a phone-verified channel.

### Facebook Page and Instagram (one Meta app)
1. Instagram must be a **Business or Creator** account linked to your Facebook **Page**.
2. At developers.facebook.com, create an app (type *Business*). Add the products *Facebook Login for Business* and
   *Instagram Graph API*.
3. In *Graph API Explorer*, choose your app, request `pages_show_list`, `pages_read_engagement`,
   `pages_manage_posts`, `publish_video`, `business_management`, `instagram_basic` and
   `instagram_content_publish`. Click *Generate Access Token* and tick your Page
   and Instagram account when Facebook asks.
4. Run `py -3.12 website/scripts/social_upload.py login meta` and type the App ID, App secret and that user token when
   it asks (the secret and token are hidden as you type). It exchanges the token for a long-lived one, takes the Page token
   from it (which does not expire), finds the linked Instagram account and writes `website/private/meta.json`.
5. (By hand instead: `GET /me/accounts` gives the Page `id` and `access_token`; `GET /<page id>?fields=instagram_business_account`
   gives the Instagram id; save them as `{"page_id": "…", "page_token": "…", "ig_user_id": "…"}`.)
6. `py -3.12 website/scripts/social_upload.py check meta` should print the Page name and the Instagram handle.

While the app is in Development mode, you can post to Pages and accounts you administer. App Review is needed only
to act for *other* people's accounts. Instagram caps API posts per account per day, so keep `--limit` modest.

### TikTok
1. At developers.tiktok.com, create an app and add **Login Kit** and **Content Posting API**. Ask for the scopes
   `user.info.basic`, `video.upload` and `video.publish`. Under Login Kit → Desktop, add the redirect URI `http://localhost:8789/callback/`.
   Until the app is approved, use its **Sandbox** and add your own TikTok account as a target user.
2. `py -3.12 website/scripts/social_upload.py login tiktok` asks for the app's client key and secret (the secret is
   hidden as you type; both are kept in `website/private/tiktok.json`), opens TikTok's sign-in once and keeps the token,
   refreshing it as needed.
3. `py -3.12 website/scripts/social_upload.py check tiktok` prints the signed-in account.
4. Default posting sends each video to your TikTok **drafts** (`video.upload`). `--direct` posts it instead, but
   until TikTok audits the app, direct posts can only be **private** (`SELF_ONLY`). The audit lifts that.

## If something fails
One film failing never stops the batch. It stays out of the ledger (`website/private/social/ledger.json`), so the next
run tries it again. To post a film again on purpose, delete its entry from the ledger.
