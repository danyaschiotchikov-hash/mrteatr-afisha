import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = fs.realpathSync(path.resolve('app'));
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json' };
const inside = file => file.startsWith(ROOT + path.sep);

http.createServer((req, res) => {
  const deny = code => { res.writeHead(code); res.end('request rejected'); };
  if (!['localhost:8098', '127.0.0.1:8098'].includes(req.headers.host)) return deny(403);
  if (!['GET', 'HEAD'].includes(req.method)) return deny(405);
  let p;
  try { p = decodeURIComponent(req.url.split('?')[0]); }
  catch { return deny(400); }
  if (p.includes('\0') || p.includes('\\')) return deny(400);
  if (p === '/') p = '/index.html';
  const file = path.resolve(ROOT, '.' + p);
  if (!inside(file)) return deny(403);
  fs.realpath(file, (err, real) => {
    if (err) return deny(404);
    if (!inside(real)) return deny(403);
    fs.readFile(real, (err, data) => {
      if (err) return deny(404);
      res.writeHead(200, { 'Content-Type': TYPES[path.extname(real)] || 'application/octet-stream', 'X-Content-Type-Options': 'nosniff' });
      res.end(req.method === 'HEAD' ? undefined : data);
    });
  });
}).listen(8098, '127.0.0.1', () => console.log('dev server on http://localhost:8098'));
