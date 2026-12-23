# Dual-edition studio migration — preparation, not activated

Owner decision: keep local tools usable without cloud compute; prepare website
editions for future paid access. Ask before enabling paid compute. No customer
prices, subscriptions or charges are enabled by these files.

Local entry points remain unchanged: `py -3.12 -m sketch_claude serve`, and the
existing book-renderer bridge. Website entry points are `/admin/production/director`,
`/admin/production/season`, `/admin/production/`, and
`/admin/production/lesson?lesson=2v`. Tools and releases remains `/admin/tools`.
Both choices are present in Tools and releases. The cloud gateway requires owner
authentication and an optional PRIVATE service binding, `PRODUCTION_STUDIO`.
Without that binding it displays an honest activation-pending screen.

The container adapter reuses the original Python server and rewrites its root URLs
under the private website prefix. It leaves the standalone server untouched. The
Docker image supplies Python, Chromium, FFmpeg and software Mesa graphics. The
same image can run the existing book renderer against the website's immutable
build queue. It must use a separate cloud renderer credential, never a full
Cloudflare API credential or an owner browser session.

## Prepare and validate

From the repository root:

```
py -3.12 website/scripts/prepare_cloud_studio.py
py -3.12 website/scripts/prepare_cloud_studio.py --out website/private/cloud-studio-build-next
docker build -t zeanahlab-studio:review website/private/cloud-studio-build-next
```

The context excludes private folders, credentials, history, old deliverables and
local settings. Review its manifest before uploading it. The tested context is
`website/private/cloud-studio-build-v4`; its compute service is in `cloud_studio/`.
On this machine Docker required `DOCKER_API_VERSION=1.44`. The Linux image and
Cloudflare build both passed locally. Docker was used only for local packaging
and tests; no image was pushed to a cloud registry and no cloud compute was enabled.

The prepared service has cloud activation set to false, zero active-minute allowance,
public Worker URLs disabled, and a separate service credential. It restricts the
workspace to one configured owner ID. It starts only for approved owner work,
retains active render jobs, checkpoints before idle shutdown, and records active
time per month. The book wakeup checks the cloud queue BEFORE starting compute;
an empty queue does not keep a container running. Local and cloud book jobs have
separate targets so the local bridge does not take cloud jobs.

`workspace.py` restores changed drafts and completed outputs from private R2 using
multipart uploads for large files, immutable file objects and immutable manifests.
The current pointer updates last. Failed uploads retain the previous checkpoint.
Source files unchanged from the image are not repeatedly uploaded. Checkpoints run
before successful edit responses and periodically for background outputs.

Validated: 75 owner-app/API checks, five checkpoint/recovery checks, website and
Worker typechecks/builds, all four actual studio HTML routes, episode/series/default
APIs, EGL software graphics and a 19-page Chromium PDF proof. The proof is filed in
`deliverables/0613-cloud-studio-linux-proof/`; all pages were visually inspected.
Linux substitutes available fonts where Windows fonts are absent. The existing
published book was not replaced.

## Required before deployment approval

1. Obtain approval for paid compute and an active-time allowance. The allowance is
   a compute guard, not a hard cap on all Cloudflare account charges. Create the
   private workspace bucket and bucket-restricted S3 credentials; no full-account
   API credential belongs in the container.
2. Configure its secrets, owner ID and approved allowance; deploy the private service
   with `cf deploy` from `cloud_studio/`. Bind `PRODUCTION_STUDIO` and matching
   `PRODUCTION_STUDIO_KEY` in Pages. These actions have NOT been done.
3. Apply migration 0018 and deploy the website through staging/live review. Only the
   staging migration has been applied. Keep BOOK_BUILD_MODE local until remote
   checkpoint/restore, proof upload and wake/sleep tests pass; then set it to cloud.
   Keep the standalone local tools and local renderer available as the alternative.
4. Verify real browser interaction and downloads against deployed compute. Full
   video rendering has not been run for this migration. Follow the film charter's
   selftest/still/release requirements. An in-progress encoding is not resumable
   after container replacement; drafts/completed outputs are checkpointed. Durable
   job recovery is required before promising reliable customer video rendering.
5. Approve a Linux font proof before publishing a new edition. Preserve old outputs.
   Before enabling customer access, complete the separate commercial workspaces,
   entitlement and billing work described below; the current gateway is owner-only.

## Future customer access

The current full studio includes the owner's manuscripts, scripts and unpublished
assets. Do not expose that owner workspace merely because a customer has paid.
Customer editions need separate workspaces per account, explicit tool entitlements,
usage accounting, job quotas and server-side authorization on EVERY asset, API and
download. Keep owner episode/season editing private. Commercial products remain
draft until the owner specifies which tools to sell and approves prices and terms.
The existing website entitlement/shop infrastructure should be extended for this;
do not fork a second payment system or grant owner access to paying users.

Cloudflare Containers pricing reference (checked December 9, 2026):
https://developers.cloudflare.com/containers/platform/pricing/
Current additional CPU is $0.000020/vCPU-second and memory $0.0000025/GiB-second,
plus disk/network/Workers/Durable Object usage, after included plan allowances.
For illustration only, 1 active CPU-hour uses $0.072 of CPU and 4 GiB provisioned
for one hour uses $0.036 of memory before allowances; this is not a monthly quote.
Actual film-render time must be measured before estimating a monthly budget.
