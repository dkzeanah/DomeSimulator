"""Container adapter for the existing studio; does not change the local server.

Only the private Worker service may reach this port. Production deployment must
provide durable workspace restore/checkpoint orchestration before accepting work.
"""
import json
import os
import re
import threading
import io
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit

PREFIX = '/admin/production'


def web_paths(data: bytes) -> bytes:
    # Retain external CDN imports. Rewrite root-relative studio URLs in source
    # literals and HTML attributes, including template-literal fetch paths.
    data = re.sub(rb'([\x22\x27`])/(api/|static/|director(?=[/?\x22\x27`])|season(?=[/?\x22\x27`])|lesson(?=[/?\x22\x27`])|index\.html)',
                  lambda m: m[1] + PREFIX.encode() + b'/' + m[2], data)
    return data.replace(b'href="/"', b'href="' + PREFIX.encode() + b'/"')


def make_handler(workspace=None):
    from sketch_claude.server import Handler
    from sketch_claude import server, episode_server
    book_busy = threading.Lock()

    class CloudHandler(Handler):
        def _file(self, path):
            import mimetypes
            content_type = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
            if path.suffix in ('.js','.html','.css','.json'):
                return super()._file(path)
            self.send_response(200)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(path.stat().st_size))
            self.send_header('Cache-Control','private, no-store')
            self.end_headers()
            with path.open('rb') as f:
                while chunk := f.read(65536): self.wfile.write(chunk)

        def _send(self, code, data, content_type):
            if workspace is not None and code < 400 and self.command in ('PUT', 'POST') and '/api/render/frame' not in self.path and not self.path.startswith('/internal/'):
                workspace.checkpoint()
            if content_type.startswith(('text/html', 'text/javascript', 'application/javascript')):
                data = web_paths(data)
            return super()._send(code, data, content_type)

        def dispatch(self, method):
            if self.path == '/health':
                return self._json({'ready': workspace is not None, 'edition': 'owner-cloud'})
            if self.path == '/internal/activity':
                busy = book_busy.locked() or any(j.get('state') == 'running' for j in server.JOBS.values()) or any(r['proc'].poll() is None for r in episode_server.RENDERS.values())
                return self._json({'busy': busy})
            if self.path == '/internal/checkpoint' and method == 'do_POST':
                if workspace is None: return self._err(503, 'Workspace is not connected')
                workspace.checkpoint()
                return self._json({'saved': True})
            # This header is supplied by the private gateway after owner auth;
            # never expose this container directly to the Internet.
            if not self.headers.get('X-Studio-Owner'):
                return self._err(403, 'Private studio service only')
            if workspace is None:
                return self._err(503, 'Durable cloud workspace is not connected')
            if self.headers.get('Transfer-Encoding','').lower() == 'chunked':
                data = bytearray()
                while True:
                    size = int(self.rfile.readline(128).split(b';',1)[0],16)
                    if size == 0:
                        while self.rfile.readline(8192) not in (b'\r\n',b''): pass
                        break
                    if size < 0 or len(data)+size > 95_000_000: return self._err(413,'Studio request is too large')
                    data.extend(self.rfile.read(size))
                    if self.rfile.read(2) != b'\r\n': return self._err(400,'Invalid request framing')
                self.rfile = io.BytesIO(data)
                del self.headers['Transfer-Encoding']
                self.headers['Content-Length'] = str(len(data))
            path = urlsplit(self.path).path
            if not (path == PREFIX or path.startswith(PREFIX + '/')):
                return self._err(404, 'No such studio route')
            if path == PREFIX + '/api/book-render-next' and method == 'do_POST':
                import importlib.util
                from pathlib import Path
                spec = importlib.util.spec_from_file_location('cloud_book_renderer', Path(__file__).parent / 'website/scripts/book_renderer.py')
                renderer = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(renderer)
                if not book_busy.acquire(blocking=False): return self._err(409,'A book build is already running')
                try: found = renderer.run_one(os.environ['STUDIO_SITE_URL'], os.environ['BOOK_BUILDER_TOKEN'])
                finally: book_busy.release()
                return self._json({'processed': found})
            self.path = self.path[len(PREFIX):] or '/'
            if method in ('do_PUT','do_POST'):
                with workspace.lock:
                    return getattr(super(), method)()
            return getattr(super(), method)()

        def do_GET(self): return self.dispatch('do_GET')
        def do_POST(self): return self.dispatch('do_POST')
        def do_PUT(self): return self.dispatch('do_PUT')
    return CloudHandler


if __name__ == '__main__':
    from pathlib import Path
    from cloud_workspace import connect
    workspace = connect(Path(__file__).parent)
    # Persist completed background renders even if the browser has closed.
    def checkpoint_outputs():
        while True:
            threading.Event().wait(30)
            try: workspace.checkpoint()
            except Exception as error: print('Workspace checkpoint failed:', type(error).__name__, flush=True)
    threading.Thread(target=checkpoint_outputs, daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0', 8080), make_handler(workspace)).serve_forever()
