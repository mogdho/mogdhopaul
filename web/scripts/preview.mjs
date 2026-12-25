// Local preview of the Astro build: serves web/dist first, then the repo root for the shared files
// (style.css, script.js, fonts, images) that step 2 will move into the Astro build.
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { join, extname, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const web = dirname(dirname(fileURLToPath(import.meta.url)));
const roots = [join(web, 'dist'), dirname(web)];
const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.json': 'application/json', '.txt': 'text/plain' };
http.createServer(async (req, res) => {
  let path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (path.endsWith('/')) path += 'index.html';
  for (const root of roots) {
    try {
      const file = join(root, path);
      if ((await stat(file)).isFile()) {
        res.writeHead(200, { 'Content-Type': types[extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
        return res.end(await readFile(file));
      }
    } catch {}
  }
  res.writeHead(404); res.end('Not found');
}).listen(4321, '127.0.0.1', () => console.log('Preview: http://127.0.0.1:4321/'));
