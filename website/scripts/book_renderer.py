"""Connect the private website's build queue to the existing book renderers.

Set BOOK_BUILDER_TOKEN in the environment (and the Pages secret of the same name).
Run with --site and optionally --watch. The website never supplies a command to run;
manuscript builds come only from the local books.shelf whitelist, layouts from doc.py.
"""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from books import shelf
from books.studio import doc, manuscripts, library


def run_one(site: str, token: str) -> bool:
    def call(path: str, data=None, method=None, raw=False):
        payload = data if isinstance(data, bytes) else json.dumps(data).encode() if data is not None else None
        request = urllib.request.Request(site + '/api/book-builder' + path, data=payload,
            method=method or ('POST' if data is not None else 'GET'), headers={
                'Authorization': 'Bearer ' + token, 'Content-Type': 'application/pdf' if isinstance(data, bytes) else 'application/json',
                'Accept': 'application/json', 'User-Agent': 'ZeanahLab-BookRenderer/1.0'})
        with urllib.request.urlopen(request, timeout=180) as response:
            value = response.read()
        return value if raw else json.loads(value)
    job = call('/claim', {'renderer': os.environ.get('BOOK_RENDERER_TARGET', 'local')})['job']
    if not job:
        return False
    job_path = '/jobs/' + job['id']
    log = ''
    try:
        source = call(job_path + '/source')
        used = set(re.findall(r'/api/admin/books/assets/([A-Za-z0-9_-]+)', json.dumps(source['documents'])))
        local_assets = {}
        for asset in source.get('assets', []):
            if asset['id'] not in used:
                continue
            data = call('/assets/' + asset['id'], raw=True)
            ext = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/svg+xml': '.svg', 'image/webp': '.webp'}[asset['mime_type']]
            local_assets[asset['id']] = library.add(asset['name'], data, ext, 'owner')['file']
        if source['kind'] == 'layout':
            layout = json.loads(source['documents'][0]['text'])
            for page in layout['pages']:
                for frame in page['frames']:
                    if frame['kind'] == 'image' and frame.get('src', '').startswith('/api/admin/books/assets/'):
                        frame['src'] = local_assets[frame['src'].rsplit('/', 1)[-1]]
            # doc.save versions source; export_pdf uses next_version_path for the real release.
            doc.save(source['key'], doc.validate(layout))
            output = doc.export_pdf(source['key'], layout)
        else:
            key = source.get('source_key')
            if key not in shelf.BY_KEY:
                raise ValueError('This manuscript has no registered book renderer.')
            for chapter in source['documents']:
                p = manuscripts._check(key, chapter['path'])
                old_links = list(manuscripts.IMAGE_LINK.finditer(manuscripts.read(key, chapter['path'])))
                swaps = []
                def image(match):
                    target = re.fullmatch(r'/api/admin/books/assets/([A-Za-z0-9_-]+)', match.group('src'))
                    if not target:
                        return match.group(0)
                    index = len(list(manuscripts.IMAGE_LINK.finditer(chapter['text'][:match.start()])))
                    swaps.append((index, local_assets[target.group(1)]))
                    safe_src = old_links[index].group('src') if index < len(old_links) else 'figures/web-image.png'
                    return f"![{match.group('alt')}]({safe_src})"
                words = manuscripts.IMAGE_LINK.sub(image, chapter['text'])
                manuscripts.write(key, chapter['path'], words)
                for index, asset in swaps:
                    manuscripts.swap_picture(key, chapter['path'], index, asset)
            previous = shelf.BY_KEY[key].latest()
            state = manuscripts.build(key)
            while state['state'] == 'running':
                time.sleep(1)
            log = state['log']
            if state['state'] != 'done':
                raise RuntimeError(log[-15000:])
            output = shelf.BY_KEY[key].latest()
            if not output or output == previous:
                raise RuntimeError('The book renderer did not file a new PDF. The previous PDF was retained.')
        call(job_path + '/pdf', output.read_bytes(), method='PUT')
        call(job_path + '/result', {'status': 'done', 'log': (log + '\nFiled ' + str(output.relative_to(ROOT)))[-20000:]})
        print(f"Built {job['book']}: {output}", flush=True)
    except Exception as exc:
        call(job_path + '/result', {'status': 'failed', 'log': (log + '\n' + str(exc))[-20000:]})
        print(f"Build failed: {job['book']}: {exc}", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', required=True)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    token = os.environ.get('BOOK_BUILDER_TOKEN', '')
    if not token:
        parser.error('Set BOOK_BUILDER_TOKEN in the environment. Never put it in a command argument.')
    lock = ROOT / 'website/private/book-renderer.lock'
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        parser.error('A renderer is already running. Check its process before removing a stale lock.')
    try:
        os.write(fd, str(os.getpid()).encode())
        while True:
            try:
                found = run_one(args.site.rstrip('/'), token)
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if not args.watch:
                    raise
                print(f'Renderer connection unavailable: {exc}; retrying in 30 seconds.', flush=True)
                time.sleep(30)
                continue
            if not args.watch and not found:
                break
            if not found:
                time.sleep(30)
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)

if __name__ == '__main__':
    main()
