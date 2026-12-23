"""Prepare an isolated, secret-free Docker context. Does not deploy or enable billing."""
from pathlib import Path
import argparse
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOTS = ('sketch_claude', 'two_v_demo', 'wedge_book', 'kids_book', 'books', 'infill', 'brushset', 'assets',
                'wedge_builder', 'wedge_zome', 'world3d', 'master_book', 'square_book', 'concepts',
                'dome_forge', 'domology', 'alternating_build', 'two_trees_codex', 'presentations', 'presenter')
EXCLUDE_DIRS = {'private', '.git', '.history', '.versions', '__pycache__', 'node_modules', 'reference', '.cache'}
EXCLUDE_FILES = {'settings.json', 'credentials.json', 'secrets.json', 'config.local.json'}
SUFFIXES = {'.py', '.js', '.html', '.css', '.json', '.md', '.png', '.jpg', '.jpeg', '.svg', '.webp', '.woff', '.woff2', '.ttf', '.glb', '.gltf', '.obj', '.csv', '.txt'}


def sources():
    candidates = list(ROOT.glob('*.py')) + [ROOT / 'film_charter.json', ROOT / 'web/export_facts.py', ROOT / 'web/books.config.json']
    for name in SOURCE_ROOTS:
        folder = ROOT / name
        if folder.exists(): candidates.extend(folder.rglob('*'))
    for path in candidates:
        rel = path.relative_to(ROOT)
        if not path.is_file() or any(part.startswith('.') or part in EXCLUDE_DIRS for part in rel.parts): continue
        if path.name.lower() in EXCLUDE_FILES or path.suffix.lower() not in SUFFIXES: continue
        if any(word in path.name.lower() for word in ('secret', 'credential', '.env')): continue
        if 'token' in path.name.lower() and path.suffix != '.py': continue
        yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    files = list(sources())
    print(json.dumps({'files': len(files), 'bytes': sum(p.stat().st_size for p in files), 'deploys': False}))
    if not args.out: return
    out = args.out.resolve()
    private = (ROOT / 'website/private').resolve()
    if not out.is_relative_to(private) or out.exists(): parser.error('Choose a NEW directory inside website/private.')
    out.mkdir(parents=True)
    for path in files:
        target = out / 'source' / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    for name in ('Dockerfile', 'runtime.py', 'workspace.py', 'requirements.txt'):
        shutil.copy2(ROOT / 'website/cloud-studio' / name, out / name)
    shutil.copy2(ROOT / 'website/scripts/book_renderer.py', out / 'book_renderer.py')
    (out / 'source-manifest.json').write_text(json.dumps([p.relative_to(ROOT).as_posix() for p in files], indent=2))


if __name__ == '__main__': main()
