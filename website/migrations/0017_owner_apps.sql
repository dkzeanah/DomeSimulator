-- Private owner apps. Existing orders, mail and book downloads remain authoritative.
CREATE TABLE mail_messages (
  id TEXT PRIMARY KEY,
  mailbox TEXT NOT NULL,
  from_email TEXT NOT NULL,
  from_name TEXT NOT NULL DEFAULT '',
  to_email TEXT NOT NULL,
  subject TEXT NOT NULL,
  preview TEXT NOT NULL DEFAULT '',
  message_id TEXT,
  received_at TEXT NOT NULL,
  object_key TEXT NOT NULL,
  attachment_count INTEGER NOT NULL DEFAULT 0,
  unread INTEGER NOT NULL DEFAULT 1,
  starred INTEGER NOT NULL DEFAULT 0,
  archived INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX mail_messages_folder ON mail_messages(archived, received_at DESC);
CREATE INDEX mail_messages_message_id ON mail_messages(message_id);
ALTER TABLE outbox ADD COLUMN reply_headers TEXT NOT NULL DEFAULT '{}';
ALTER TABLE outbox ADD COLUMN origin TEXT NOT NULL DEFAULT 'site';
ALTER TABLE outbox ADD COLUMN not_before TEXT;
ALTER TABLE campaigns ADD COLUMN not_before TEXT;
CREATE TABLE mail_webhook_receipts (id TEXT PRIMARY KEY, received_at TEXT NOT NULL);

CREATE TABLE book_projects (
  key TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('manuscript','layout')),
  source_key TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE book_documents (
  id TEXT PRIMARY KEY,
  book_key TEXT NOT NULL REFERENCES book_projects(key),
  path TEXT NOT NULL,
  title TEXT NOT NULL,
  revision INTEGER NOT NULL DEFAULT 1,
  object_key TEXT NOT NULL,
  words INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL,
  UNIQUE(book_key,path)
);
CREATE TABLE book_revisions (
  document_id TEXT NOT NULL REFERENCES book_documents(id),
  revision INTEGER NOT NULL,
  object_key TEXT NOT NULL,
  saved_at TEXT NOT NULL,
  saved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
  PRIMARY KEY(document_id,revision)
);
CREATE TABLE book_builds (
  id TEXT PRIMARY KEY,
  book_key TEXT NOT NULL REFERENCES book_projects(key),
  snapshot_key TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued',
  log TEXT NOT NULL DEFAULT '',
  artifact_key TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  lease_until TEXT
);
CREATE INDEX book_builds_queue ON book_builds(status,created_at);
CREATE TABLE book_assets (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, source_path TEXT, object_key TEXT NOT NULL,
  mime_type TEXT NOT NULL, created_at TEXT NOT NULL
);

-- A gated zero-dollar price is usable only with an owner-created code.
INSERT INTO prices(product,key,label,amount_cents,currency,gated,active)
SELECT slug,'gift','Owner gift',0,'usd',1,1 FROM products
WHERE slug='the-40-hour-cabin';
CREATE UNIQUE INDEX orders_gift_recipient ON orders(promo_code,email) WHERE provider='gift';
