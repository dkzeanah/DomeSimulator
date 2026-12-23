# Owner apps: inbox, email and books

Activated on the live website with owner approval on December 9, 2026:
https://www.zeanahlab.com/admin/apps. The live inbox captures incoming mail and forwards
a Gmail copy. Resend remains disconnected for the owner to connect later.

The separate review build remains at https://owner-apps.zeanahlab.pages.dev/admin/apps,
using the staging database and private staging bucket. Live activation followed
SETUP.md's staging-then-live agreement.

## Addresses after live activation

| Address | What you do there |
| --- | --- |
| `/admin/apps` | Open your private apps |
| `/admin/inbox` | Read incoming email, attachments, reply, compose, schedule, archive, star and inspect outgoing delivery |
| `/admin/list` | Search all subscribers, export CSV, tag contacts, edit campaign drafts, review recipients, schedule or cancel batches |
| `/admin/books` | Manage books, revision history, proofs, published downloads and owner gift codes |
| `/admin/books/editor/` | Edit manuscript documents or design pages with text, shapes and pictures |

These pages and their new APIs require the owner role. Managers and members cannot
open them. The editor's HTML, JavaScript and styles are also behind the server guard.
Future private apps belong under a guarded `/admin/…` prefix, with an owner check on
every server operation; a hidden navigation link alone is insufficient.

## How email moves

Incoming messages to `admin@`, `owner@` and `donovan@zeanahlab.com` forward to
`dkzeanah@gmail.com`. Cloudflare Email Routing itself has no mailbox to browse.
The live `zeanahlab-inbox` Email Worker parses incoming messages,
stores their original MIME, bodies and attachments in private R2, indexes their metadata
in D1, and forwards a copy to the same Gmail destination. Reading email HTML blocks
scripts, forms and external tracking images. Attachments download separately.

The inbox captures new messages after routing is activated. It does not import old
Gmail messages or recover a signup email that was rejected before a route existed.
Request a fresh signup or verification email from that service when the route is ready.

Website signups, verification links, sample links, receipts and owner replies go into
the existing D1 outbox. The `zeanahlab-ops` Worker runs once a minute, collects due
messages and sends transactional mail through Cloudflare Email Sending. The portal
shows waiting, sent and failed messages; scheduled messages wait until their time.

Campaigns and promotional sequences use Resend through a separate sending endpoint.
They stay blocked while Resend is disconnected. The segment must be confirmed and
consenting, suppression is checked again at delivery, and messages include unsubscribe
controls and the postal footer. Signed Resend bounce/complaint webhooks update the
suppression list. A stable provider idempotency key prevents retry duplicates.

### Connect Resend later

1. Verify the sending domain in your Resend account using its exact DNS instructions.
   Preserve Cloudflare's existing receiving MX and transactional email records.
2. Open **Inbox → Mail settings**. Enter a sending API key and the mailing address to
   show in promotions. Saved keys are encrypted using the site's session secret and
   are never returned to the browser. Keep SESSION_SECRET backed up: rotating it
   requires reconnecting saved keys.
3. In Resend, add `https://www.zeanahlab.com/api/mail/resend-webhook`, subscribed to
   `email.bounced`, `email.complained` and `email.delivered`. Save its `whsec_…` signing
   secret in Mail settings.
4. Compose a draft on **The list and email**, test to yourself, then **Review batch**.
   Inspect the counted recipients and schedule before confirming the batch.

## Free copies for friends

On **Books**, create a promo with the **Free owner gift** price for The 40 Hour Cabin.
You can set a use limit and deactivate a shared code later. Give the code and the
normal `/book` page to your friend. They enter an email and the code; no card is needed.
They receive the ordinary receipt, emailed download and account entitlement. Gift
copies are excluded from sales totals. A gift price cannot be selected without a
valid code, and concurrent redemption cannot overspend the use limit.

## Book editing and PDF builds

The source bundle imports the existing complete manuscript (including its working
documents) and the 19-page picture-book layout, with its artwork. Importing again
adds missing documents rather than replacing online edits. Each save creates an
immutable revision. Restoring an older revision creates another revision, and stale
browser saves are rejected rather than silently replacing newer edits.

The web editor reuses `books/studio/static`, the book layout schema, canonical styles,
picture library and computed token values. No separate rendering system was invented.
The existing Python renderer on your computer makes final PDFs. Cloud editing works
while that computer is off; PDF builds need the bridge running.

Set the same high-entropy **BOOK_BUILDER_TOKEN** in Pages and the bridge's environment.
Do not put it in command arguments or source code. From the repository root:

```powershell
py -3.12 website/scripts/book_renderer.py --site https://www.zeanahlab.com --watch
```

Use the project's normal Python dependencies. On this computer, the Codex runtime
Python can also use the extra packages installed in `website/private/python-deps`.
The bridge is running hidden on this computer. It is not installed as a Windows startup
service: restart it after a reboot with `./website/scripts/start_book_renderer.ps1`
from the repository root. That helper uses the private local runtime configuration
and loads the token without printing it. On another computer, pass `-PythonPath` with
the Python 3.12 executable path and provision the same secret securely.
It can run against one explicitly chosen site at a time and uses a lock to prevent
two local renderers. Manuscripts use registered `books.shelf` renderers; layouts use
`books.studio.doc.export_pdf`. Each build receives a snapshot, creates a new versioned
PDF, and files it privately for review. Publishing a reviewed proof changes the shop
download to a new object key and retains the previous PDF. Nothing auto-publishes.

### Refresh the source bundle

Choose a new output filename; existing bundles are not overwritten:

```powershell
py -3.12 website/scripts/book_studio_bundle.py --out website/private/book-studio-next.json
```

Upload that file through **Books → Import book sources**. Large computed token tables
and document revisions are stored in R2; only their indexes and object keys live in D1.

## Live activation procedure

These steps were completed for the approved December 9 launch. They are retained
as the deployment reference; existing resources and secrets should be reused.

From `website/`, using the already authorized cf login and the local Wrangler version:

1. Create the private `zeanahlab-private` R2 bucket (no public bucket URL). Keep its
   `PRIVATE` binding in the website and inbox Worker configuration. The preview bucket
   `zeanahlab-private-staging` is already provisioned.
2. Apply additive migration `0017_owner_apps.sql` to production using
   `node scripts/wrangler_with_cf.mjs d1 migrations apply zeanahlab --remote`.
3. Seed private production sources, retaining existing online revisions:
   `node scripts/seed_book_studio.mjs 234c083c-f869-4093-80f0-101e803d84da zeanahlab-private private/book-studio-with-pictures.json`.
4. Run `npm run build`, then deploy the verified build via the existing promotion
   workflow, or `node scripts/wrangler_with_cf.mjs pages deploy dist --project-name zeanahlab --branch main`.
5. Deploy the inbox and updated mail clock:
   `node scripts/wrangler_with_cf.mjs deploy -c inbox/wrangler.toml` and
   `node scripts/wrangler_with_cf.mjs deploy -c ops/wrangler.toml`.
   Preserve the ops Worker's existing OPS_TOKEN and MAILER_TOKEN secrets.
6. In Cloudflare Email Routing, change the existing exact-match rules for `admin@`,
   `owner@` and `donovan@` to **Send to a Worker → zeanahlab-inbox**. Leave the catch-all
   disabled. The Worker forwards to the already verified Gmail destination. Deploy
   the Worker successfully before changing any rule.
7. Configure BOOK_BUILDER_TOKEN securely and start the bridge if PDF builds are wanted.
   Connect Resend later through the portal; it is not required for inbox capture,
   transactional mail, book editing or gift downloads.

Verify an incoming message appears in the private inbox and Gmail, an owner reply is
delivered, a gift produces a receipt and download, and a new PDF proof can be reviewed.
Do not send a promotional batch merely to test activation.

## Validation of this build

- 68 owner-app API checks: real migrations, authentication, private storage, MIME,
  pagination, schedules, campaign consent, webhook signatures, gift entitlement,
  revisions, conflicts and immutable proof publication.
- 32 existing purchase/delivery checks.
- TypeScript checks and Vite production build.
- Inbox and ops Worker deployment dry runs.
- Browser review of the launcher, inbox/reply queue and real book designer; saved
  layout changes survived a reload using disposable local fixtures.
- Deployed preview private pages redirect to sign-in, APIs return 401 without a
  session. The preview keeps all 58 films from the current published catalogue.

Live verification: the activation email appeared in the private inbox and the Email
Worker completed successfully, including its awaited Gmail forward. Owner pages
redirect anonymous visitors to sign-in and their APIs return 401. The initial gift
code validates as a zero-dollar price without consuming a redemption. Resend has no
saved or environment API key. The renderer completed a private, visually reviewed
19-page picture-book proof, retained in Book management; the shop edition was not
replaced. No customer promotional campaign was sent.
