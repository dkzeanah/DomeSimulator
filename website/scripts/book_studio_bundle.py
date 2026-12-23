"""Export the existing shelf and layout documents for the private website editor.

No alternate book format or geometry is authored here: shelf, chapters, pictures and
token values come from books.studio and the books' own models. Never import over an
already edited online project. Run from the repository root.
"""
from __future__ import annotations
import argparse
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from books import shelf
from books.studio import doc, manuscripts


def bundle(keys: list[str], pictures: bool = True) -> dict:
    books, assets, source_text = [], {}, []
    for key in keys:
        b = shelf.BY_KEY[key]
        chapters = []
        for ch in manuscripts.chapters(key):
            words = manuscripts.read(key, ch['path'])
            source_text.append(words)
            chapters.append({**ch, 'text': words})
            if pictures:
                for pic in manuscripts.pictures(key, ch['path']):
                    if pic.get('file'):
                        p = ROOT / pic['file']
                        if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.svg', '.webp') and p.stat().st_size < 10_000_000:
                            assets[pic['file']] = p
        books.append({'key': key, 'source_key': key, 'title': b.title, 'kind': 'manuscript', 'documents': chapters})
    for key in doc.layouts():
        layout = doc.load(key)
        books.append({'key': key, 'title': layout['title'], 'kind': 'layout', 'layout': layout})
        for page in layout['pages']:
            for frame in page['frames']:
                if frame['kind'] == 'text':
                    source_text.append(frame.get('text', ''))
                elif pictures and frame['kind'] == 'image' and frame.get('src'):
                    p = (ROOT / frame['src']).resolve()
                    if p.is_relative_to(ROOT) and p.is_file() and p.stat().st_size < 10_000_000:
                        assets[frame['src']] = p
    table, values = doc._tokens(), {}
    if table:
        source_tokens = table.tokens()
        for name in sorted(set(re.findall(r'\{\{([a-z_]+\.[a-z_0-9]+)\}\}', '\n'.join(source_text)))):
            if name in source_tokens:
                try: values[name] = source_tokens[name].value()
                except Exception as exc: print(f'Unresolved token {name}: {exc}', file=sys.stderr)
    return {'schema': 1, 'books': books, 'tokens': values, 'assets': [
        {'name': p.stem, 'sourcePath': name, 'ext': p.suffix.lstrip('.').lower(), 'data': base64.b64encode(p.read_bytes()).decode('ascii')}
        for name, p in assets.items()]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book', action='append', choices=list(shelf.BY_KEY))
    parser.add_argument('--no-pictures', action='store_true')
    parser.add_argument('--out', type=Path, default=ROOT / 'website/private/book-studio-source.json')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Choose a new output name; a source bundle is never replaced.')
    data = bundle(args.book or ['complete'], not args.no_pictures)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print(f"Exported {len(data['books'])} books, {len(data['assets'])} pictures to {args.out}")

if __name__ == '__main__':
    main()
