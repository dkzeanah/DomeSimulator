-- The owner's coaching package is separate from the book's dome design session.
INSERT INTO products(slug, kind, title, subtitle, blurb, sort, created_at, updated_at)
VALUES('ai-coaching', 'service', 'AI project coaching', 'Two one-hour sessions',
       'Plan your project with Donovan, then meet again to test and refine a working prototype.',
       20, datetime('now'), datetime('now'));
INSERT INTO prices(product, key, label, amount_cents, currency)
VALUES('ai-coaching', 'standard', 'Both sessions', 5000, 'usd');

-- Only the owner publishes times. A pending order holds both hours. Its transition
-- to paid confirms both in place, without a second write after Stripe has charged.
CREATE TABLE coaching_slots (
  starts_at TEXT PRIMARY KEY NOT NULL,  -- canonical UTC ISO timestamp
  order_ref TEXT REFERENCES orders(ref)
);
CREATE INDEX coaching_order ON coaching_slots(order_ref);
