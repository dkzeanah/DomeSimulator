-- Keep the local queue working while preparing an optional cloud renderer.
ALTER TABLE book_builds ADD COLUMN renderer TEXT NOT NULL DEFAULT 'local' CHECK(renderer IN ('local','cloud'));
CREATE INDEX book_builds_renderer_queue ON book_builds(renderer,status,created_at);
