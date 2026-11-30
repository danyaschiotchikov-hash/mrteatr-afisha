"""Regression checks for local file disclosure. Run with python3."""
import http.client
from pathlib import Path
import subprocess
import time

repo = Path(__file__).resolve().parents[1]
marker = repo / 'audit-marker.txt'
link = repo / 'app/audit-link.txt'
assert not marker.exists() and not link.exists()
marker.write_text('PRIVATE TEST MARKER')
link.symlink_to(marker)
server = subprocess.Popen(['node', 'scripts/dev-server.mjs'], cwd=repo, stdout=subprocess.DEVNULL)
try:
    for attempt in range(50):
        try:
            c = http.client.HTTPConnection('127.0.0.1', 8098, timeout=2)
            c.request('GET', '/')
            c.getresponse().read()
            c.close()
            break
        except OSError:
            if server.poll() is not None:
                raise RuntimeError('server failed to start')
            time.sleep(.1)
    for url, host, status in [('/', None, 200), ('/../audit-marker.txt', None, 403),
                              ('/%2e%2e/audit-marker.txt', None, 403),
                              ('/audit-link.txt', None, 403), ('/%zz', None, 400),
                              ('/', 'evil.example', 403)]:
        c = http.client.HTTPConnection('127.0.0.1', 8098, timeout=2)
        c.request('GET', url, headers={'Host': host} if host else {})
        response = c.getresponse()
        assert response.status == status, (url, response.status)
        assert b'PRIVATE TEST MARKER' not in response.read()
        c.close()
    print('PASS: page, traversal, encoded traversal, symlink, malformed URL, hostile Host')
finally:
    server.terminate()
    server.wait()
    link.unlink()
    marker.unlink()
