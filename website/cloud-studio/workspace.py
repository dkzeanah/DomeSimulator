"""Durable private workspace checkpoints; large outputs use multipart S3 uploads.

The orchestrator must enforce one writer per workspace. Object keys are immutable;
the current pointer changes only after all files and the manifest are uploaded.
"""
import hashlib
import json
import os
from pathlib import Path
import threading
import uuid

ROOTS = ('books', 'assets', 'sketch_claude/episodes', 'deliverables')


class Workspace:
    def __init__(self, root, client, bucket, prefix):
        self.root = Path(root).resolve()
        self.client, self.bucket = client, bucket
        self.prefix = prefix.rstrip('/')
        self.index = {}
        self.lock = threading.RLock()
        self.baseline = {}
        for name in ROOTS:
            for p in (self.root / name).rglob('*'):
                if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts:
                    with p.open('rb') as f:
                        self.baseline[p.relative_to(self.root).as_posix()] = hashlib.file_digest(f, 'sha256').hexdigest()

    def path(self, relative):
        p = (self.root / relative).resolve()
        if not p.is_relative_to(self.root) or not any(relative.startswith(r + '/') for r in ROOTS):
            raise ValueError('Invalid workspace path')
        return p

    def restore(self):
        with self.lock:
            try:
                pointer = json.loads(self.client.get_object(Bucket=self.bucket, Key=self.prefix + '/current.json')['Body'].read())
            except self.client.exceptions.NoSuchKey:
                return
            data = self.client.get_object(Bucket=self.bucket, Key=pointer['manifest'])['Body'].read()
            if hashlib.sha256(data).hexdigest() != pointer['sha256']:
                raise ValueError('Workspace manifest checksum mismatch')
            index = json.loads(data)
            for relative, record in index.items():
                p = self.path(relative)
                if not record['object'].startswith(self.prefix + '/blobs/'):
                    raise ValueError('Invalid workspace object prefix')
                if p.exists():
                    with p.open('rb') as f:
                        if hashlib.file_digest(f, 'sha256').hexdigest() == record['sha256']: continue
                if p.exists() and relative.startswith('deliverables/'):
                    raise ValueError('Refusing to replace an existing deliverable: ' + relative)
                p.parent.mkdir(parents=True, exist_ok=True)
                tmp = p.with_name(p.name + '.restore-' + uuid.uuid4().hex)
                self.client.download_file(self.bucket, record['object'], str(tmp))
                with tmp.open('rb') as f:
                    if hashlib.file_digest(f, 'sha256').hexdigest() != record['sha256']:
                        raise ValueError('Workspace file checksum mismatch')
                os.replace(tmp, p)
            self.index = index

    def checkpoint(self):
        with self.lock:
            index = {}
            for name in ROOTS:
                for p in (self.root / name).rglob('*'):
                    if not p.is_file() or p.is_symlink() or '__pycache__' in p.parts or '.restore-' in p.name:
                        continue
                    relative = p.relative_to(self.root).as_posix()
                    with p.open('rb') as f:
                        digest = hashlib.file_digest(f, 'sha256').hexdigest()
                    if digest == self.baseline.get(relative):
                        continue
                    key = self.prefix + '/blobs/' + digest
                    if self.index.get(relative, {}).get('sha256') != digest:
                        self.client.upload_file(str(p), self.bucket, key)
                    index[relative] = {'sha256': digest, 'object': key}
            data = json.dumps(index, sort_keys=True).encode()
            manifest = self.prefix + '/manifests/' + uuid.uuid4().hex + '.json'
            self.client.put_object(Bucket=self.bucket, Key=manifest, Body=data)
            self.client.put_object(Bucket=self.bucket, Key=self.prefix + '/current.json', Body=json.dumps({'manifest': manifest, 'sha256': hashlib.sha256(data).hexdigest()}).encode())
            self.index = index


def connect(root):
    import boto3
    # These credentials must be restricted to the private workspace bucket.
    client = boto3.client('s3', endpoint_url=os.environ['STUDIO_R2_ENDPOINT'])
    workspace = Workspace(root, client, os.environ['STUDIO_R2_BUCKET'], os.environ['STUDIO_WORKSPACE_PREFIX'])
    workspace.restore()
    return workspace
