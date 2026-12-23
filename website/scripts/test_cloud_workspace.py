"""Test durable cloud drafts without any cloud account or compute."""
import importlib.util
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location('workspace', Path(__file__).parents[1] / 'cloud-studio/workspace.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Missing(Exception): pass


class Storage:
    exceptions = SimpleNamespace(NoSuchKey=Missing)
    def __init__(self): self.data = {}; self.fail_upload = False
    def get_object(self, Bucket, Key):
        if Key not in self.data: raise Missing()
        return {'Body': io.BytesIO(self.data[Key])}
    def put_object(self, Bucket, Key, Body): self.data[Key] = Body
    def upload_file(self, filename, bucket, key):
        if self.fail_upload: raise OSError('Fixture upload failure')
        self.data[key] = Path(filename).read_bytes()
    def download_file(self, bucket, key, filename): Path(filename).write_bytes(self.data[key])


with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
    storage = Storage()
    a = module.Workspace(first, storage, 'fixture', 'owner-fixture')
    a.restore()
    doc = Path(first) / 'books/fixture/chapter.md'
    doc.parent.mkdir(parents=True)
    doc.write_text('original')
    a.checkpoint()
    pointer = storage.data['owner-fixture/current.json']
    b = module.Workspace(second, storage, 'fixture', 'owner-fixture')
    b.restore()
    assert (Path(second) / 'books/fixture/chapter.md').read_text() == 'original'
    print('PASS drafts restore after replacing a working container')
    doc.write_text('revised')
    storage.fail_upload = True
    try: a.checkpoint(); raise AssertionError('Expected upload failure')
    except OSError: pass
    assert storage.data['owner-fixture/current.json'] == pointer
    print('PASS failed uploads cannot replace the last good checkpoint')
    storage.fail_upload = False
    a.checkpoint()
    assert len([k for k in storage.data if '/manifests/' in k]) == 2
    print('PASS prior checkpoints remain immutable')
    try: a.path('../private/secret.txt'); raise AssertionError('Expected path rejection')
    except ValueError: pass
    print('PASS restores cannot escape the controlled workspace')
    output = Path(first) / 'deliverables/fixture/proof.pdf'
    output.parent.mkdir(parents=True)
    output.write_bytes(b'%PDF-original')
    a.checkpoint()
    existing = Path(second) / 'deliverables/fixture/proof.pdf'
    existing.parent.mkdir(parents=True)
    existing.write_bytes(b'%PDF-existing')
    try: b.restore(); raise AssertionError('Expected deliverable conflict')
    except ValueError: pass
    assert existing.read_bytes() == b'%PDF-existing'
    print('PASS restoring cloud state cannot overwrite an existing deliverable')
